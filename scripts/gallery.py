"""The chart gallery's shared logic: find the examples and read what they say.

Each file in ``docs/gallery/examples/<folder>/<name>.py`` is the only copy of one
chart's code. The documentation site (``docs/_ext/gallery_pages.py``), the tests and
any publishing tool read that file. ``<folder>`` and ``<name>`` match a saved chart in
``tests/samples/``, and the folder names a chart class (see ``tests/registry.py``).

An example starts with a docstring in this form, followed by plain Python that ends
in ``chart.create()``::

    Title of the chart

    One or two sentences: what the chart shows and which feature it demonstrates.

    Original: https://datawrapper.dwcdn.net/HFvPh/
    Shows: notes, highlighted ranges, custom colors
    Differs: An optional sentence saying how it differs from the original.

Reading the examples only reads files. Running one (``fingerprint`` needs a chart)
is done with ``run_example`` here, which blocks the network.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
for _folder in (ROOT, ROOT / "scripts"):
    if str(_folder) not in sys.path:
        sys.path.append(str(_folder))

from datawrapper.charts.base import BaseChart  # noqa: E402
from tests.registry import ENTRIES, SAMPLES_DIR, ChartEntry  # noqa: E402

GALLERY = ROOT / "docs" / "gallery"
EXAMPLES = GALLERY / "examples"
THUMBNAILS = GALLERY / "thumbnails"
PUBLISHED = GALLERY / "published.json"

SAMPLE_URL = "https://raw.githubusercontent.com/chekos/Datawrapper/main/tests/samples"
"""Where the examples read their data from."""

TECHNIQUES = (
    "notes",
    "highlighted ranges",
    "custom colors",
    "color key",
    "value labels",
    "flags",
    "highlighting",
    "sorting",
    "custom axis",
    "small multiples",
    "shaded range",
    "bar overlay",
    "grouping",
    "tooltips",
    "symbols",
    "custom lines",
    "log scale",
    "totals",
    "heatmap",
    "mini charts",
    "search box",
    "place labels",
    "inset map",
    "clusters",
    "patterns",
)
"""The only values a ``Shows:`` line may hold."""

FILTERS = (
    "notes",
    "highlighting",
    "highlighted ranges",
    "value labels",
    "tooltips",
    "sorting",
    "grouping",
    "small multiples",
    "totals",
    "custom axis",
    "custom lines",
    "symbols",
    "flags",
    "heatmap",
)
"""The techniques that get a button on the gallery's front page.

Left out are those nearly every chart uses, such as custom colors, and those only a few use.
"""

RELATED_COUNT = 3
"""How many related charts an example's page shows."""

FAMILIES: dict[str, tuple[str, ...]] = {
    "Bars": (
        "BarChart",
        "SplitBarChart",
        "StackedBarChart",
        "GroupedBarChart",
        "BulletBarChart",
    ),
    "Columns": (
        "ColumnChart",
        "MultipleColumnChart",
        "StackedColumnChart",
        "GroupedColumnChart",
        "WaterfallChart",
    ),
    "Lines and areas": (
        "LineChart",
        "MultipleLineChart",
        "AreaChart",
        "DualAxisChart",
    ),
    "Dots and ranges": ("ScatterPlot", "DotPlot", "RangePlot", "ArrowChart"),
    "Pies and donuts": (
        "PieChart",
        "DonutChart",
        "MultiplePieChart",
        "MultipleDonutChart",
        "ElectionDonutChart",
    ),
    "Tables": ("TableChart",),
    "Maps": ("ChoroplethMap", "SymbolMap", "LocatorMap"),
}
"""Gallery groups in the order they are shown, with the chart classes in each."""


class GalleryError(Exception):
    """An example or ``published.json`` is wrong. The message says what to fix."""


@dataclass(frozen=True)
class PublishedChart:
    """The live chart made from one example.

    Attributes:
        id: The Datawrapper chart id.
        version: The published version number, or 0 if a run stopped before publishing.
        fingerprint: The fingerprint of the code that made it, or ``None``.
        out_of_date: True if the code has changed since the chart was published.

    Example:
        >>> PublishedChart("sBGlG", 1, None, True).url
        'https://datawrapper.dwcdn.net/sBGlG/1/'
    """

    id: str
    version: int
    fingerprint: str | None
    out_of_date: bool

    @property
    def url(self) -> str:
        """The address of the published chart."""
        return f"https://datawrapper.dwcdn.net/{self.id}/{self.version}/"


@dataclass(frozen=True)
class Header:
    """What the docstring at the top of an example says.

    Attributes:
        title: The first line.
        description: The sentences under the title.
        original: The address of the chart being recreated.
        techniques: The ``Shows:`` values.
        differs: The ``Differs:`` sentence, or an empty string.
    """

    title: str
    description: str
    original: str
    techniques: tuple[str, ...]
    differs: str = ""


@dataclass(frozen=True)
class GalleryExample:
    """One example file and everything the gallery knows about it.

    Attributes:
        name: The file name without ``.py``, such as ``"migration"``.
        folder: The sample folder, such as ``"area"``.
        path: The example's Python file.
        title: The chart's title in the gallery.
        description: What the chart shows.
        original: The address of the chart being recreated.
        techniques: What the example demonstrates.
        differs: How it differs from the original, or an empty string.
        code: The Python without the docstring.
        chart: The chart class entry for the folder.
        data_path: The sample's CSV file, or a locator map's marker file.
        thumbnail_path: The small picture used on cards.
        published: The live chart, or ``None`` if it has not been published.

    Example:
        >>> load_example(EXAMPLES / "area" / "migration.py").key
        'area/migration'
    """

    name: str
    folder: str
    path: Path
    title: str
    description: str
    original: str
    techniques: tuple[str, ...]
    differs: str
    code: str
    chart: ChartEntry
    data_path: Path
    thumbnail_path: Path
    published: PublishedChart | None = None

    @property
    def key(self) -> str:
        """The folder and name, such as ``"area/migration"``."""
        return f"{self.folder}/{self.name}"


def parse_header(docstring: str) -> Header:
    r"""Read an example's docstring.

    Args:
        docstring: The docstring, with its indentation removed.

    Returns:
        The parts of the header.

    Raises:
        GalleryError: If it is not in the form this module describes.

    Example:
        >>> text = "T\n\nD.\n\nOriginal: https://datawrapper.dwcdn.net/a/\nShows: notes"
        >>> parse_header(text).techniques
        ('notes',)
    """
    blocks = [block.strip() for block in re.split(r"\n\s*\n", docstring.strip())]
    if len(blocks) != 3 or "\n" in blocks[0]:
        raise GalleryError(
            "The docstring needs a one-line title, a description and the "
            "Original/Shows lines, separated by blank lines."
        )
    title, description, block = blocks
    fields: dict[str, str] = {}
    last = ""
    for line in block.splitlines():
        found = re.match(r"(Original|Shows|Differs):\s*(.*)", line)
        if found:
            last = found.group(1)
            if last in fields:
                raise GalleryError(f"The {last}: line appears twice.")
            fields[last] = found.group(2).strip()
        elif last:
            fields[last] = f"{fields[last]} {line.strip()}"
        else:
            raise GalleryError(f"Unexpected line in the docstring: {line!r}")
    for needed in ("Original", "Shows"):
        if not fields.get(needed):
            raise GalleryError(f"The docstring has no {needed}: line.")
    if not fields["Original"].startswith("https://"):
        raise GalleryError("The Original: line needs an https:// address.")
    techniques = tuple(t.strip() for t in fields["Shows"].split(",") if t.strip())
    unknown = [t for t in techniques if t not in TECHNIQUES]
    if unknown:
        raise GalleryError(
            f"Unknown Shows: values {unknown}. Use one of: {', '.join(TECHNIQUES)}."
        )
    return Header(
        title,
        " ".join(description.split()),
        fields["Original"],
        techniques,
        fields.get("Differs", ""),
    )


def load_published(path: Path = PUBLISHED) -> dict[str, PublishedChart]:
    """Read the list of published charts.

    Args:
        path: The ``published.json`` file.

    Returns:
        ``"folder/name"`` to the published chart.

    Raises:
        GalleryError: If an entry is missing a value or has an extra one.

    Example:
        >>> load_published()["area/migration"].id
        'sBGlG'
    """
    entries = json.loads(path.read_text(encoding="utf-8"))
    charts: dict[str, PublishedChart] = {}
    for key, entry in entries.items():
        try:
            charts[key] = PublishedChart(**entry)
        except TypeError as error:
            raise GalleryError(f"{path.name}, {key}: {error}") from None
    return charts


def load_example(
    path: Path, published: dict[str, PublishedChart] | None = None
) -> GalleryExample:
    """Read one example file.

    Args:
        path: The Python file, at ``<examples>/<folder>/<name>.py``.
        published: The published charts. Read from ``published.json`` when ``None``.

    Returns:
        The example.

    Raises:
        GalleryError: If the file, its folder or its docstring is wrong.

    Example:
        >>> load_example(EXAMPLES / "area" / "migration.py").chart.name
        'AreaChart'
    """
    if published is None:
        published = load_published()
    folder, name = path.parent.name, path.stem
    if not path.is_file():
        raise GalleryError(f"There is no example {folder}/{name}.")
    entry = next((e for e in ENTRIES if e.sample_folder == folder), None)
    if entry is None:
        raise GalleryError(f"{path}: no chart class uses the folder {folder!r}.")
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, str(path))
    docstring = ast.get_docstring(tree)
    if not docstring:
        raise GalleryError(f"{path}: the file does not start with a docstring.")
    try:
        header = parse_header(docstring)
    except GalleryError as error:
        raise GalleryError(f"{path}: {error}") from None
    lines = source.splitlines(keepends=True)
    code = "".join(lines[tree.body[0].end_lineno :]).lstrip("\n")
    data_type = ".markers" if entry.name == "LocatorMap" else ".csv"
    return GalleryExample(
        name=name,
        folder=folder,
        path=path,
        title=header.title,
        description=header.description,
        original=header.original,
        techniques=header.techniques,
        differs=header.differs,
        code=code,
        chart=entry,
        data_path=SAMPLES_DIR / folder / f"{name}{data_type}",
        thumbnail_path=THUMBNAILS / folder / f"{name}.png",
        published=published.get(f"{folder}/{name}"),
    )


def find_examples(folder: Path = EXAMPLES) -> list[GalleryExample]:
    """Read every example, sorted by folder and name.

    Args:
        folder: The folder that holds one folder per chart class.

    Returns:
        The examples.

    Raises:
        GalleryError: If any file is wrong.

    Example:
        >>> find_examples()[0].key
        'area/migration'
    """
    published = load_published()
    examples = [load_example(path, published) for path in folder.glob("*/*.py")]
    return sorted(examples, key=lambda example: example.key)


def related(
    example: GalleryExample, examples: list[GalleryExample]
) -> list[GalleryExample]:
    """Pick the charts to suggest at the bottom of an example's page.

    Charts score for each technique they share with the example, and a rare technique
    counts for more than a common one. The same chart class or family adds a little. At
    most two of the picks are of the same class as the example, so that a reader also
    sees another way to draw something similar.

    Args:
        example: The example whose page it is.
        examples: Every example. It may include ``example`` itself.

    Returns:
        Up to ``RELATED_COUNT`` examples, the closest first.

    Example:
        >>> everything = find_examples()
        >>> len(related(everything[0], everything))
        3
    """
    uses = Counter(name for each in examples for name in each.techniques)
    family = next(names for names in FAMILIES.values() if example.chart.name in names)

    def score(other: GalleryExample) -> float:
        """Say how close another example is to this one.

        Args:
            other: The other example.

        Returns:
            A number that is higher for a closer match.

        Example:
            >>> score(other)  # doctest: +SKIP
            2.3
        """
        shared = set(example.techniques) & set(other.techniques)
        points = sum(math.log(len(examples) / uses[name]) for name in sorted(shared))
        if other.chart.name == example.chart.name:
            return points + 1
        return points + (0.5 if other.chart.name in family else 0)

    others = [each for each in examples if each.key != example.key]
    picks: list[GalleryExample] = []
    for other in sorted(others, key=lambda each: (-score(each), each.key)):
        same = [each for each in picks if each.chart.name == example.chart.name]
        if other.chart.name == example.chart.name and len(same) == 2:
            continue
        picks.append(other)
        if len(picks) == RELATED_COUNT:
            break
    return picks


def run_example(example: GalleryExample) -> BaseChart:
    """Run an example with the network blocked and give back its chart.

    Args:
        example: The example.

    Returns:
        The chart the example builds.

    Example:
        >>> run_example(find_examples()[0]).title  # doctest: +SKIP
        'Migration to the US by world region, 1820-2009'
    """
    # Imported here so that building the docs does not load the drawing tools.
    from compare_gallery import run_example as run

    return run(example.path)


def fingerprint(chart: BaseChart) -> str:
    """Summarize what a chart would upload, in 12 characters.

    Two charts with the same settings and data get the same value. It is written in
    groups of four so that secret scanners do not mistake it for a key.

    Args:
        chart: The chart.

    Returns:
        The first 12 hex characters of a SHA-256 of its settings and data, such as
        ``"1d84-4e9e-df3b"``.

    Example:
        >>> from datawrapper.charts import BarChart
        >>> len(fingerprint(BarChart(title="A")).split("-"))
        3
    """
    model: Any = chart.serialize_model()
    text = json.dumps(model, sort_keys=True) + "\n" + (chart.serialize_data() or "")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return "-".join((digest[:4], digest[4:8], digest[8:12]))
