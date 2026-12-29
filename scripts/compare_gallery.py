"""Compare gallery examples with the original charts they recreate.

Each example in ``docs/gallery/examples/`` recreates a saved chart in
``tests/samples/`` with the same folder and file name. This tool runs the example with
the network blocked, lists the settings that differ from the original, and draws both
charts side by side so you can look at them.

Usage::

    uv run python scripts/compare_gallery.py area/migration
    uv run python scripts/compare_gallery.py area/migration --no-picture
    uv run python scripts/compare_gallery.py            # every example

The settings come from ``scripts/gallery_differences.py``, which a test also uses. A
setting is listed with the reason it may differ, if ``docs/gallery/differences.toml``
gives one. Every other difference has to be fixed or explained there.

The settings list needs no network. The pictures are drawn on this computer with
``scripts/local_render.py``, which needs Chrome and the network but no Datawrapper
account, token or credits. The tool never runs in CI.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "scripts"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import local_render  # noqa: E402
from check_doc_examples import NetworkBlockedError, network_blocked  # noqa: E402
from gallery_differences import (  # noqa: E402
    Differences,
    ExampleDifferences,
    load_accepted,
)

from datawrapper.charts import LocatorMap  # noqa: E402
from datawrapper.charts.base import BaseChart  # noqa: E402
from tests.utils.roundtrip import ID_KEYED_LISTS, load_sample  # noqa: E402

EXAMPLES = ROOT / "docs" / "gallery" / "examples"
MANIFEST = ROOT / "tests" / "samples" / "manifest.json"
DEFAULT_PNG_DIR = Path(tempfile.gettempdir()) / "gallery-pngs"

# Published charts to draw on instead of the original's own page, which is too old to
# read or cannot understand the way settings are saved today.
BORROWED_PAGES = {
    "column-chart": "r8CFr",
    "d3-arrow-plot": "B9EKi",
    "d3-lines": "XskMo",
    # Our own copy. It runs newer map code than the originals, which are not republished.
    # It has a small map in the corner, so its page loads the shape for one.
    "locator-map": "4Ndil",
    "multiple-columns": "qjyDH",
    "multiple-lines": "HUSuF",
}

# The parts of ``metadata.data`` that change the table before it is drawn.
DATA_STEPS = ("transpose", "column-order", "changes")

# Random names Datawrapper gives to parts of the drawing.
RANDOM_IDS = re.compile(
    r'\b(data-annotation-id|id|for|aria-describedby|aria-labelledby)="[^"]*"'
)


@dataclass
class Comparison:
    """How one example compares with its original.

    Attributes:
        name: The example, such as ``"area/migration"``.
        unexplained: Setting to ``(original, example)``, for differences without a
            reason.
        explained: Setting to the reason it may differ.
        picture: ``"same"``, ``"different"``, or why there is no picture.
        png: The side by side picture, if one was drawn.
    """

    name: str
    unexplained: Differences = field(default_factory=dict)
    explained: dict[str, str] = field(default_factory=dict)
    picture: str = "not drawn"
    png: Path | None = None


def run_example(path: Path) -> BaseChart:
    """Run an example with the network blocked and give back its chart.

    Args:
        path: The example's Python file.

    Returns:
        The chart left in the variable named ``chart``.

    Raises:
        ValueError: If the file leaves no chart in ``chart``.

    Example:
        >>> run_example(EXAMPLES / "area" / "migration.py").title  # doctest: +SKIP
        'Migration to the US by world region, 1820-2009'
    """
    names: dict[str, object] = {"__name__": "__gallery_example__"}
    with network_blocked():
        # chart.create() is where every example ends.
        with contextlib.suppress(NetworkBlockedError):
            exec(compile(path.read_text(), str(path), "exec"), names)  # noqa: S102
    chart = names.get("chart")
    if not isinstance(chart, BaseChart):
        raise ValueError(f"{path} leaves no chart in a variable named chart.")
    return chart


def compare_settings(name: str, chart: BaseChart) -> Comparison:
    """List the settings that differ between an example and its original.

    Args:
        name: The example, such as ``"area/migration"``.
        chart: The chart the example builds.

    Returns:
        The comparison, with no picture yet.

    Example:
        >>> compare_settings("area/tate", chart).unexplained  # doctest: +SKIP
        {'visualize.area-opacity': (1.0, 0.5)}
    """
    accepted = load_accepted()
    return Comparison(name, *ExampleDifferences(name, chart).explain(accepted))


def _annotations_as_lists(visualize: dict[str, object]) -> dict[str, object]:
    """Turn notes saved as ``{id: note}`` into the list a published chart holds.

    Args:
        visualize: The chart's ``visualize`` settings. Not changed.

    Returns:
        A copy with lists.

    Example:
        >>> _annotations_as_lists({"overlays": {"a": {"_index": 0, "color": "red"}}})
        {'overlays': [{'color': 'red'}]}
    """
    out = dict(visualize)
    for key in ID_KEYED_LISTS:
        value = out.get(key)
        if isinstance(value, dict):
            ordered = sorted(value.values(), key=lambda note: note.get("_index", 0))
            out[key] = [
                {k: v for k, v in note.items() if k != "_index"} for note in ordered
            ]
    return out


def original_id(name: str) -> str | None:
    """Find the published chart a sample came from.

    Args:
        name: The sample, such as ``"area/migration"``.

    Returns:
        The five-character chart id, or ``None`` if it is not known.

    Example:
        >>> original_id("range/pay-gap-custom-axis")
        'gnL2p'
    """
    for entry in json.loads(MANIFEST.read_text())["samples"]:
        if entry["path"] == f"{name}.json" and entry["source_url"]:
            return str(entry["source_url"].split("/")[3])
    forked = load_sample(*name.split("/"))[0].get("forkedFrom")
    return str(forked) if forked else None


def _with_data_and_text(html: str, model: dict[str, Any]) -> str:
    """Put a chart's data steps and written text back into a rewritten page.

    :meth:`local_render.EmbedPage.rewrite` empties them, because it only tests
    ``visualize`` settings. Without the data steps (swapping rows and columns,
    edited cells, column order) a picture would not show what the chart shows.

    Args:
        html: A page already rewritten by ``local_render``.
        model: The chart's settings, with ``title`` and ``metadata``.

    Returns:
        The page source with the chart's own data steps, title and text.

    Raises:
        ValueError: If the page has no chart settings.

    Example:
        >>> _with_data_and_text(rewritten, model)  # doctest: +SKIP
    """
    found = local_render.EmbedPage.PROPS.search(html)
    if not found:
        raise ValueError("The page has no chart settings.")
    props = json.loads(json.loads(found.group(2)))
    chart = props["chart"]
    chart["title"] = model.get("title", "")
    # Replaced, not merged: settings left over from the borrowed chart, such as its
    # computed columns, would otherwise show up in both pictures.
    for key in ("describe", "annotate"):
        chart["metadata"][key] = model["metadata"].get(key) or {}
    # Only the data steps: other keys can point the page away from the table
    # written next to it, which leaves the chart blank.
    data = model["metadata"].get("data") or {}
    steps = {k: data[k] for k in DATA_STEPS if data.get(k)}
    # Saved charts may hold edited cells as ``{id: edit}``; the page wants a list.
    if isinstance(steps.get("changes"), dict):
        steps["changes"] = sorted(
            steps["changes"].values(), key=lambda edit: edit.get("_index", 0)
        )
    chart["metadata"]["data"].update(steps)
    text = json.dumps(json.dumps(props)).replace("</", "<\\/")
    return html[: found.start(2)] + text + html[found.end(2) :]


def _draw_on_page(
    page_id: str,
    sides: tuple[tuple[str, dict[str, Any], str], ...],
    chrome: local_render.Chrome,
    png_dir: Path,
    stem: str,
    inset: str | None = None,
) -> tuple[list[str], list[Path]]:
    """Draw several charts on one borrowed page.

    Args:
        page_id: The published chart whose page is borrowed.
        sides: For each chart, a name, its settings and its table as CSV text, or a
            locator map's marker file as text.
        chrome: The browser to draw with.
        png_dir: Where to save the pictures.
        stem: The start of each picture's file name.
        inset: The shape for a locator map's small corner map, as TopoJSON text.

    Returns:
        The drawn HTML of each chart (empty text if it stayed blank), and the pictures.

    Raises:
        RenderError: If the page cannot be borrowed.

    Example:
        >>> _draw_on_page("gnL2p", sides, chrome, Path("/tmp"), "a")  # doctest: +SKIP
    """
    html = []
    shots = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
        is_locator = sides[0][1]["type"] == local_render.LOCATOR_MAP
        chrome.maps_3d = is_locator
        file = local_render.MARKER_FILE if is_locator else "dataset.csv"
        site = local_render.Site(Path(scratch), local_render.download)
        page = site.load_embed(page_id)
        site.inset = inset or site.inset
        for side, model, csv in sides:
            chart_type, metadata = str(model["type"]), model["metadata"]
            formats = (metadata.get("data") or {}).get("column-format") or {}
            rewritten = page.rewrite(
                chart_type,
                csv,
                _annotations_as_lists(metadata["visualize"]),
                metadata.get("axes") or {},
                formats if isinstance(formats, dict) else {},
            )
            path = site.add(side, _with_data_and_text(rewritten, model), csv, file)
            shot = png_dir / f"{stem}-{side}.png"
            with site.serve() as address:
                dom = chrome.dump_dom(address + path)
                chrome.screenshot(address + path, shot)
            drawing = local_render.Drawing.from_dom(dom, chart_type)
            html.append(RANDOM_IDS.sub("", drawing.html) if drawing.drawn else "")
            shots.append(shot)
    return html, shots


def _update_scales(chart: dict[str, Any]) -> None:
    """Save the older form of ``independentYScales`` the way Datawrapper does today.

    Datawrapper makes the same change itself when an older chart is published again.

    Args:
        chart: The saved chart, changed in place.

    Returns:
        None.

    Example:
        >>> chart = {"metadata": {"visualize": {"independentYScales": True}}}
        >>> _update_scales(chart)
        >>> chart["metadata"]["visualize"]["independentYScales"]
        {'enabled': True, 'rounded': True}
    """
    visualize = chart["metadata"]["visualize"]
    if isinstance(visualize.get("independentYScales"), bool):
        visualize["independentYScales"] = {
            "enabled": visualize["independentYScales"],
            "rounded": visualize.get("independentYScalesRounded", True),
        }


def looks_the_same(html: list[str], pictures: list[bytes], *, is_map: bool) -> bool:
    """Tell whether two drawn charts look the same.

    Args:
        html: The HTML of the original and of the example.
        pictures: Their screenshots.
        is_map: Whether the charts are maps. A map is painted on a canvas, so its HTML
            says nothing about the regions and symbols, and only the picture counts.

    Returns:
        Whether they look the same. Some chart types put random values in the HTML, so
        two charts with different HTML and the same picture are the same.

    Example:
        >>> looks_the_same(["<canvas>", "<canvas>"], [b"1", b"2"], is_map=True)
        False
        >>> looks_the_same(["<svg>", "<svg>"], [b"1", b"2"], is_map=False)
        True
    """
    return pictures[0] == pictures[1] or (not is_map and html[0] == html[1])


def draw(comparison: Comparison, chart: BaseChart, png_dir: Path, width: int) -> None:
    """Draw the original and the example, and say whether they look the same.

    Args:
        comparison: The comparison to complete. Its ``picture`` and ``png`` are set.
        chart: The chart the example builds.
        png_dir: Where to save the pictures.
        width: The width of each chart in pixels.

    Returns:
        None. The comparison is changed in place.

    Example:
        >>> draw(comparison, chart, Path("/tmp/pngs"), 600)  # doctest: +SKIP
    """
    folder, stem = comparison.name.split("/")
    original, table = load_sample(folder, stem)
    _update_scales(original)
    ours = chart.serialize_model()
    page_id = original_id(comparison.name) or ""
    chrome = local_render.Chrome.find(None, width)
    png_dir.mkdir(parents=True, exist_ok=True)
    html: list[str] = []
    shots: list[Path] = []
    outline = chart._outline() if isinstance(chart, LocatorMap) else None
    inset = outline.to_outline_bytes().decode() if outline else None
    sides = (
        ("original", original, table),
        ("example", ours, chart.serialize_data() or ""),
    )
    for candidate in (BORROWED_PAGES.get(str(original["type"]), ""), page_id):
        if not candidate:
            continue
        try:
            html, shots = _draw_on_page(
                candidate, sides, chrome, png_dir, f"{folder}-{stem}", inset
            )
        except local_render.RenderError as error:
            comparison.picture = f"not drawn ({error})"
            continue
        if all(html):
            break
    if not html or not all(html):
        if html:
            comparison.picture = "not drawn (blank on the borrowed page)"
        return
    is_map = original["type"] == local_render.LOCATOR_MAP or bool(
        original["metadata"].get("visualize", {}).get("basemap")
    )
    same = looks_the_same(html, [shot.read_bytes() for shot in shots], is_map=is_map)
    comparison.picture = "same" if same else "different"
    comparison.png = png_dir / f"{folder}-{stem}.html"
    comparison.png.write_text(
        "<body style='display:flex;gap:20px;margin:0'>"
        + "".join(f"<img src='{shot.name}' width='{width}'>" for shot in shots)
    )
    pair = png_dir / f"{folder}-{stem}.png"
    local_render.Chrome.find(None, width * 2 + 20).screenshot(
        comparison.png.as_uri(), pair
    )
    comparison.png = pair


def report(comparison: Comparison) -> str:
    """Describe a comparison in plain text.

    Args:
        comparison: The comparison.

    Returns:
        A few lines of text.

    Example:
        >>> print(report(Comparison("a/b", {"x": (1, 2)}, {"y": "Unused."}, "same")))
        a/b: picture same, 1 without a reason, 1 with a reason
          no reason  x: original 1, example 2
          fine       y: Unused.
    """
    lines = [
        f"{comparison.name}: picture {comparison.picture}, "
        f"{len(comparison.unexplained)} without a reason, "
        f"{len(comparison.explained)} with a reason"
    ]
    lines += [
        f"  no reason  {k}: original {str(a)[:80]}, example {str(b)[:80]}"
        for k, (a, b) in comparison.unexplained.items()
    ]
    lines += [f"  fine       {k}: {why}" for k, why in comparison.explained.items()]
    if comparison.png:
        lines.append(f"  look at    {comparison.png}")
    return "\n".join(lines)


def compare(name: str, picture: bool, png_dir: Path, width: int) -> Comparison:
    """Compare one example with its original.

    Args:
        name: The example, such as ``"area/migration"``.
        picture: Whether to draw the charts.
        png_dir: Where to save the pictures.
        width: The width of each chart in pixels.

    Returns:
        The comparison.

    Example:
        >>> compare("area/migration", False, Path("."), 600).name  # doctest: +SKIP
        'area/migration'
    """
    chart = run_example(EXAMPLES / f"{name}.py")
    comparison = compare_settings(name, chart)
    if picture:
        draw(comparison, chart, png_dir, width)
    return comparison


def main(argv: list[str] | None = None) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.

    Returns:
        Always 0. The tool reports; a person decides.
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("names", nargs="*", help="examples, such as area/migration")
    parser.add_argument("--no-picture", action="store_true", help="settings only")
    parser.add_argument("--png-dir", type=Path, default=DEFAULT_PNG_DIR)
    parser.add_argument("--width", type=int, default=600)
    args = parser.parse_args(argv)
    names = args.names or sorted(
        str(p.relative_to(EXAMPLES).with_suffix("")) for p in EXAMPLES.glob("*/*.py")
    )
    # Examples run one at a time, because blocking the network affects the whole program.
    charts = {name: run_example(EXAMPLES / f"{name}.py") for name in names}
    results = [compare_settings(name, chart) for name, chart in charts.items()]
    if not args.no_picture:
        with ThreadPoolExecutor(4) as pool:
            list(
                pool.map(
                    lambda r: draw(r, charts[r.name], args.png_dir, args.width), results
                )
            )
    print("\n".join(report(result) for result in results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
