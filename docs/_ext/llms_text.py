"""Write the documentation as plain text for AI tools.

After the website is built, this adds two things to it:

* ``llms.txt``, an index of the documentation that AI tools look for. Read the Docs
  serves it from the top of the site.
* A plain Markdown copy of each guide page and gallery example, next to the page, such
  as ``user-guide/charts/line-charts.md``. The blocks only Sphinx understands are
  replaced with what they show: the settings lists, the links to examples and the notes.

It does not import Sphinx when it runs, so its tests run where the documentation tools
are not installed.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic.fields import FieldInfo

sys.path.append(str(Path(__file__).resolve().parents[2] / "scripts"))

import gallery
from gallery_markdown import DATA_URL, credit, fenced
from parameter_format import format_default, format_type, split_fields

import datawrapper
from datawrapper.charts import models
from datawrapper.charts.base import BaseChart

if TYPE_CHECKING:
    from sphinx.application import Sphinx

SITE = "https://datawrapper.readthedocs.io/en/latest/"
CHANGELOG = "https://github.com/chekos/Datawrapper/blob/main/CHANGELOG.md"
SHARED_SETTINGS = "user-guide/charts/shared-settings.md"
AI_PAGE = "user-guide/ai-tools.md"
AI_GUIDE = Path(datawrapper.__file__).with_name("AI_GUIDE.md")
GUIDES = {
    "user-guide/quickstart.md": "install the library, set a token, make a chart",
    "user-guide/chart-operations.md": (
        "find, change, publish, move, copy and delete charts, live data, embed codes"
    ),
    "user-guide/data-and-formats.md": (
        "shape a table for a chart, write dates and numbers, hide or swap columns"
    ),
    "user-guide/annotations.md": (
        "notes, arrows, shaded areas and lines, and how to place them on each chart type"
    ),
    "user-guide/exporting.md": "save a chart as a PNG, SVG or PDF",
    "user-guide/account-and-organization.md": "folders, teams, workspaces and themes",
    "user-guide/troubleshooting.md": (
        "what each error means, and why a chart can save but look wrong"
    ),
    "user-guide/upgrading.md": "what changed between versions",
}
"""The guide pages in the index, with what each one covers."""


def settings_list(fields: dict[str, FieldInfo]) -> str:
    """List settings in Markdown, sorted by name.

    Args:
        fields: Field name to field.

    Returns:
        One line for each setting, with its type, default and description.

    Example:
        >>> field = FieldInfo(default=1, annotation=int, description="How many")
        >>> settings_list({"x": field})
        '- `x` (int, default `1`): How many'
    """
    lines = []
    for name, field in sorted(fields.items()):
        kind = format_type(field.annotation).replace("``", "`")
        default = format_default(field).replace("``", "`").strip("*").lower()
        if not field.is_required():
            default = f"default {format_default(field).replace('``', '`')}"
        lines.append(f"- `{name}` ({kind}, {default}): {field.description or ''}")
    return "\n".join(lines)


def plain_page(text: str) -> str:
    r"""Turn one guide page into plain Markdown.

    Args:
        text: The page's source.

    Returns:
        The page without embedded charts, and with Sphinx's blocks written out.

    Example:
        >>> plain_page("# A\n\n```{note}\nMind the gap.\n```\n")
        '# A\n\nNote: Mind the gap.\n'
    """
    text = re.sub(r"^The chart this code makes:\n\n(?=<iframe)", "", text, flags=re.M)
    text = re.sub(r"^<iframe.*</script>\n+", "", text, flags=re.M)
    text = re.sub(r"^<!-- skip-example:.*-->\n", "", text, flags=re.M)
    text = re.sub(
        r"^```\{(note|warning)\}\n(.*?)\n```$",
        lambda match: f"{match[1].capitalize()}: {match[2]}",
        text,
        flags=re.M | re.S,
    )
    text = re.sub(
        r"^```\{gallery-strip\} (\w+)\n```$",
        lambda match: "\n".join(
            f"- [{example.title}](../../gallery/{example.key}.md): {example.description}"
            for example in gallery.find_examples()
            if example.chart.name == match[1]
        ),
        text,
        flags=re.M,
    )
    text = re.sub(
        r"^```\{eval-rst\}\n\.\. parameter-table:: ([\w.]+)\n```$",
        lambda match: settings_block(match[1].rpartition(".")[2]),
        text,
        flags=re.M,
    )
    text = text.replace("(../changelog.md)", f"({CHANGELOG})")
    return re.sub(r"(\]\([^)\s]+)\.rst([#)])", r"\1.html\2", text)


def settings_block(name: str) -> str:
    """List the settings of one class, as a guide page's settings table does.

    Args:
        name: The class's name.

    Returns:
        The class's own settings, and a link to the ones every chart has.

    Example:
        >>> "`sort_bars`" in settings_block("BarChart")
        True
    """
    cls = getattr(datawrapper, name, None) or getattr(models, name)
    own, shared = split_fields(cls)
    block = settings_list(own)
    if shared:
        page = Path(SHARED_SETTINGS).name
        block += f"\n\nEvery chart also has [these settings]({page})."
    return block


def plain_example(example: gallery.GalleryExample) -> str:
    """Write one gallery example as plain Markdown.

    Args:
        example: The example.

    Returns:
        The page, with the whole code.

    Example:
        >>> "import datawrapper as dw" in plain_example(gallery.find_examples()[0])
        True
    """
    guide = f"../../user-guide/charts/{example.chart.docs_page.name}"
    parts = [f"# {example.title}\n", f"{example.description}\n"]
    if example.differs:
        parts.append(f"Differs from the original: {example.differs}\n")
    parts += [
        fenced("python", example.code),
        f"- Chart class: [{example.chart.name}]({guide})",
        f"- Shows: {', '.join(example.techniques)}",
        f"- Data: {DATA_URL}/{example.folder}/{example.data_path.name}",
        f"- Original chart: {example.original}",
        f"- {credit(example)}\n",
    ]
    return "\n".join(parts)


def index(site: str) -> str:
    """Write ``llms.txt``.

    The addresses are complete because Read the Docs serves the file from the top of
    the site, where a relative link would lead nowhere.

    Args:
        site: The address of this version of the documentation, ending in a slash.

    Returns:
        The index.

    Example:
        >>> index("https://example.com/").startswith("# datawrapper")
        True
    """
    entries = {entry.name: entry for entry in gallery.ENTRIES}
    examples = gallery.find_examples()
    lines = [
        "# datawrapper",
        "",
        "> A Python library for building, publishing and managing Datawrapper charts. "
        "Each chart type has a class that takes a pandas DataFrame and settings.",
        "",
        f"Start with the [guide for AI tools]({site}{AI_PAGE}). It is also in the "
        "installed package, as `datawrapper/AI_GUIDE.md`.",
        "",
        "## Guides",
        "",
    ]
    for page, covers in GUIDES.items():
        title = (gallery.ROOT / "docs" / page).read_text(encoding="utf-8")
        lines.append(f"- [{title.partition(chr(10))[0][2:]}]({site}{page}): {covers}")
    lines += ["", "## Chart types", ""]
    for names in gallery.FAMILIES.values():
        for name in names:
            entry = entries[name]
            summary = (entry.chart_class.__doc__ or "").partition("\n")[0]
            page = f"user-guide/charts/{entry.docs_page.name}"
            lines.append(f"- [{name}]({site}{page}): {summary}")
    lines.append(
        f"- [Settings every chart has]({site}{SHARED_SETTINGS}): "
        "title, source, data and the rest"
    )
    lines += ["", "## Optional", ""]
    lines.append(
        f"- [API reference]({site}user-guide/api/chart-classes.html): every class and method"
    )
    lines += [
        f"- [{example.title}]({site}gallery/{example.key}.md): "
        f"{example.chart.name} example. Shows {', '.join(example.techniques)}"
        for example in examples
    ]
    return "\n".join(lines) + "\n"


def write_files(outdir: Path, site: str = SITE) -> None:
    """Write the index and the plain pages.

    Args:
        outdir: The folder that holds the built website.
        site: The address of this version of the documentation, ending in a slash.

    Example:
        >>> write_files(Path("docs/_build/html"))  # doctest: +SKIP
    """
    docs = gallery.ROOT / "docs"
    pages = {"llms.txt": index(site), AI_PAGE: AI_GUIDE.read_text(encoding="utf-8")}
    charts = [f"user-guide/charts/{e.docs_page.name}" for e in gallery.ENTRIES]
    for page in [*GUIDES, *charts]:
        pages[page] = plain_page((docs / page).read_text(encoding="utf-8"))
    pages[SHARED_SETTINGS] = (
        "# Settings every chart has\n\n" + settings_list(BaseChart.model_fields) + "\n"
    )
    for example in gallery.find_examples():
        pages[f"gallery/{example.key}.md"] = plain_example(example)
    for page, text in pages.items():
        path = outdir / page
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def after_build(app: Sphinx, error: Exception | None) -> None:
    """Add the plain text to a finished website.

    Args:
        app: The Sphinx application.
        error: What stopped the build, if anything did.

    Example:
        Sphinx calls this at the end of each build.
    """
    if error is None and app.builder.format == "html":
        write_files(
            Path(app.outdir), os.environ.get("READTHEDOCS_CANONICAL_URL") or SITE
        )


def setup(app: Sphinx) -> dict[str, Any]:
    """Setup the Sphinx extension.

    Args:
        app: The Sphinx application.

    Returns:
        What Sphinx may do in parallel.

    Example:
        Listing ``"llms_text"`` in ``extensions`` in ``conf.py`` calls this.
    """
    app.connect("build-finished", after_build)
    return {"version": "0.1", "parallel_read_safe": True, "parallel_write_safe": True}
