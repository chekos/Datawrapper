"""Write the text of the gallery's pages.

One Markdown page is written for each example. This file only reads and writes text. It
does not import Sphinx, so its tests run where the documentation tools are not installed.
"""

import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[2] / "scripts"))

import gallery  # noqa: E402
from gallery_markers import read_markers  # noqa: E402

DATA_URL = "https://github.com/chekos/Datawrapper/blob/main/tests/samples"
OUT_OF_DATE = (
    "This live chart was made with an earlier version of the code below "
    "and will be refreshed soon."
)
DATA_ROWS = 5
# Datawrapper's own script, which sets each frame to the height its chart needs.
RESIZE_SCRIPT = (
    '<script type="text/javascript">window.addEventListener("message",function(a)'
    '{if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll'
    '("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)'
    'if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";'
    "r.style.height=d}}});</script>"
)


def chart_frame(title: str, label: str, url: str, chart_id: str) -> str:
    """Write the HTML that embeds a live chart at any width.

    Args:
        title: The frame's title, read out by screen readers.
        label: The kind of chart.
        url: The published chart's address.
        chart_id: The chart id.

    Returns:
        An iframe followed by the script that sets its height.

    Example:
        >>> 'title="A &amp; B"' in chart_frame("A & B", "Bar chart", "https://x/", "x")
        True
    """
    return (
        f'<iframe title="{html.escape(title)}" aria-label="{html.escape(label)}" '
        f'id="datawrapper-chart-{html.escape(chart_id)}" src="{html.escape(url)}" '
        'scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; '
        'border: none; margin-bottom: 20px" height="400" data-external="1"></iframe>'
        + RESIZE_SCRIPT
    )


def original_frame(example: gallery.GalleryExample) -> str:
    """Write the closed panel that shows Datawrapper's own chart.

    The chart is only loaded once the reader opens the panel.

    Args:
        example: The example.

    Returns:
        The HTML.

    Example:
        >>> "data-src=" in original_frame(gallery.find_examples()[0])
        True
    """
    url = html.escape(example.original)
    title = html.escape(f"Datawrapper's original: {example.title}")
    return (
        '<details class="gallery-original" ontoggle="if(this.open){var f=this.'
        "querySelector('iframe');if(!f.getAttribute('src'))f.src=f.dataset.src}\">"
        "<summary>Show Datawrapper's own chart</summary>"
        f'<iframe title="{title}" data-src="{url}" scrolling="no" frameborder="0" '
        'style="width: 0; min-width: 100% !important; border: none" height="400">'
        "</iframe></details>"
        f'<p><a href="{url}">Open the original chart</a></p>'
    )


def marker_frame(text: str) -> pd.DataFrame:
    """List a locator map's markers as a table.

    Args:
        text: The marker file's text.

    Returns:
        One row for each marker that shows, with its kind and its label without any
        formatting. Points and arrows also have a place: an arrow's is where it starts.

    Example:
        >>> marker_frame(
        ...     '{"markers": [{"type": "point", "title": "<b>Rome</b>", '
        ...     '"coordinates": [12.5, 41.9]}]}'
        ... ).to_dict("records")
        [{'Kind': 'point', 'Label': 'Rome', 'Longitude': 12.5, 'Latitude': 41.9}]
    """
    rows = []
    for marker in read_markers(text):
        place = marker.get("coordinates") or [None, None]
        if isinstance(place, dict):
            place = place["tail"]
        label = re.sub(r"<[^>]*>", " ", marker.get("title") or "")
        rows.append([marker["type"], label, *(place)])
    return pd.DataFrame(rows, columns=["Kind", "Label", "Longitude", "Latitude"])


def data_table(example: gallery.GalleryExample) -> tuple[str, int]:
    """Write the first rows of an example's data as an HTML table.

    A locator map has no table, so its first markers are listed.

    Args:
        example: The example.

    Returns:
        The table, and the number of rows or markers in the whole file.

    Example:
        >>> data_table(
        ...     gallery.load_example(gallery.EXAMPLES / "pie" / "land-use-germany.py")
        ... )[1]
        5
    """
    text = example.data_path.read_text(encoding="utf-8")
    if example.data_path.suffix == ".markers":
        frame = marker_frame(text)
    else:
        frame = example.chart.chart_class.data_reader.read(text)

    def cell(tag: str, value: object) -> str:
        shown = "" if pd.isna(value) else str(value)
        return f"<{tag}>{html.escape(' '.join(shown.split()))}</{tag}>"

    head = "".join(cell("th", column) for column in frame.columns)
    rows = "".join(
        "<tr>" + "".join(cell("td", value) for value in row) + "</tr>"
        for row in frame.head(DATA_ROWS).itertuples(index=False, name=None)
    )
    table = (
        '<div class="gallery-data" tabindex="0" role="region" aria-label="Data preview">'
        f'<table class="docutils"><thead><tr>{head}</tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
    )
    return table, len(frame)


def escape_markdown(text: str) -> str:
    """Make plain text safe to put in a Markdown page.

    Args:
        text: Plain text.

    Returns:
        The text with Markdown's and HTML's special characters escaped.

    Example:
        >>> escape_markdown("<b> *x*")
        '\\\\<b\\\\> \\\\*x\\\\*'
    """
    return re.sub(r"([\\`*_{}\[\]<>#&|~$])", r"\\\1", text)


def fenced(language: str, body: str) -> str:
    """Wrap text in a Markdown code fence that the text cannot close early.

    Args:
        language: The word after the opening fence.
        body: The text.

    Returns:
        The fenced block.

    Example:
        >>> fenced("python", "x = 1\\n")
        '```python\\nx = 1\\n```\\n'
    """
    longest = max((len(run) for run in re.findall(r"`+", body)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}{language}\n{body.rstrip(chr(10))}\n{fence}\n"


def technique_class(name: str) -> str:
    """Name the style class that marks a card as using a technique.

    Args:
        name: The technique, such as ``"small multiples"``.

    Returns:
        The class name.

    Example:
        >>> technique_class("small multiples")
        'shows-small-multiples'
    """
    return f"shows-{name.replace(' ', '-')}"


def filter_buttons(examples: list[gallery.GalleryExample]) -> str:
    """Write the buttons that show only the charts using one technique.

    They start hidden, because they do nothing until the page's script runs.

    Args:
        examples: Every example in the gallery.

    Returns:
        The HTML.

    Example:
        >>> 'data-shows="shows-flags"' in filter_buttons(gallery.find_examples())
        True
    """
    buttons = [
        '<button type="button" data-shows="" aria-pressed="true">'
        f"All <span>{len(examples)}</span></button>"
    ]
    for name in gallery.FILTERS:
        count = sum(name in example.techniques for example in examples)
        buttons.append(
            f'<button type="button" data-shows="{technique_class(name)}" '
            f'aria-pressed="false">{name.capitalize()} <span>{count}</span></button>'
        )
    return (
        '<div class="gallery-filter" role="group" '
        f'aria-label="Show charts with" hidden>{"".join(buttons)}</div>'
        '<p class="gallery-filter-status" role="status"></p>'
    )


def credit(example: gallery.GalleryExample) -> str:
    """Say where an example and its data came from.

    Args:
        example: The example.

    Returns:
        One or more plain sentences, using the sample's own settings.

    Example:
        >>> "Data source:" in credit(gallery.find_examples()[0])
        True
    """
    sample = json.loads(example.data_path.with_suffix(".json").read_text("utf-8"))
    describe = sample["chart"]["crdt"]["data"]["metadata"].get("describe") or {}
    parts = ["Recreated from an example published by Datawrapper."]
    for label, key in (("Data source", "source-name"), ("Byline", "byline")):
        value = str(describe.get(key) or "").strip().rstrip(".")
        if value:
            parts.append(f"{label}: {value}.")
    parts.append("The data is as first published and is not updated.")
    return " ".join(parts)


def render_page(
    example: gallery.GalleryExample, related: list[gallery.GalleryExample] | None = None
) -> str:
    """Write the Markdown page for one example.

    Args:
        example: The example.
        related: Charts to suggest at the bottom of the page. None shows no suggestions.

    Returns:
        The page.

    Example:
        >>> render_page(gallery.find_examples()[0]).startswith("# ")
        True
    """
    kind = example.chart.name
    parts = [
        f"# {escape_markdown(example.title)}\n",
        f"{escape_markdown(example.description)}\n",
    ]
    published = example.published
    if published:
        frame = chart_frame(example.title, kind, published.url, published.id)
        parts.append(fenced("{raw} html", frame))
        if published.out_of_date:
            parts.append(f"*{OUT_OF_DATE}*\n")
    if example.differs:
        parts.append(
            f"**Differs from the original:** {escape_markdown(example.differs)}\n"
        )
    parts.append(fenced("python", example.code))
    table, count = data_table(example)
    url = f"{DATA_URL}/{example.folder}/{example.data_path.name}"
    is_table = example.data_path.suffix == ".csv"
    rows, file = ("rows", "CSV file") if is_table else ("markers", "marker file")
    parts += [
        "## The data\n",
        fenced("{raw} html", table),
        f"{count} {rows} in all. [Get the whole {file}]({url}).\n",
        "## Compare with the original\n",
        fenced("{raw} html", original_frame(example)),
        "## About this example\n",
        f"{escape_markdown(credit(example))}\n",
        f"Shows: {', '.join(example.techniques)}.\n",
        f"Read more in the [{kind} guide]"
        f"(../../user-guide/charts/{example.chart.docs_page.name}).\n",
    ]
    if related:
        cards = " ".join(each.key for each in related)
        parts += ["## Related charts\n", fenced(f"{{gallery-cards}} {cards}", "")]
    return "\n".join(parts)


def write_pages(folder: Path, examples: list[gallery.GalleryExample]) -> None:
    """Write every example's page, and remove pages that have no example.

    A file is only written when its text changes, so that a live preview does not
    rebuild forever.

    Args:
        folder: The gallery folder in the documentation source.
        examples: Every example.

    Example:
        >>> write_pages(Path("docs/gallery"), gallery.find_examples())  # doctest: +SKIP
    """
    wanted = set()
    for example in examples:
        path = folder / example.folder / f"{example.name}.md"
        wanted.add(path)
        text = render_page(example, gallery.related(example, examples))
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    for stale in set(folder.glob("*/*.md")) - wanted:
        stale.unlink()
