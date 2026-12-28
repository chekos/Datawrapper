"""Custom Sphinx extension for the chart gallery.

Before Sphinx reads the sources, it writes one Markdown page for each example in
``docs/gallery/examples/`` to ``docs/gallery/<folder>/<name>.md`` (those pages are
ignored by git). It also adds three directives:

* ``gallery-index``: every example as a grid of cards, grouped by chart family.
* ``gallery-example area/migration``: one example's live chart and code.
* ``gallery-strip AreaChart``: a small row of cards for one chart class.

It only reads files. It never runs an example and never uses the network.
"""

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective

sys.path.append(str(Path(__file__).resolve().parents[2] / "scripts"))

import gallery  # noqa: E402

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


def data_table(example: gallery.GalleryExample) -> tuple[str, int]:
    """Write the first rows of an example's data as an HTML table.

    Args:
        example: The example.

    Returns:
        The table, and the number of rows in the whole file.

    Example:
        >>> data_table(gallery.load_example(gallery.EXAMPLES / "pie" / "land-use-germany.py"))[1]
        5
    """
    text = example.data_path.read_text(encoding="utf-8")
    frame = example.chart.chart_class.data_reader.read(text)

    def cell(tag: str, value: object) -> str:
        shown = "" if value != value else str(value)  # NaN is not equal to itself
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


def render_page(example: gallery.GalleryExample) -> str:
    """Write the Markdown page for one example.

    Args:
        example: The example.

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
    url = f"{DATA_URL}/{example.folder}/{example.name}.csv"
    parts += [
        "## The data\n",
        fenced("{raw} html", table),
        f"{count} rows in all. [Get the whole CSV file]({url}).\n",
        "## Compare with the original\n",
        fenced("{raw} html", original_frame(example)),
        "## About this example\n",
        f"{escape_markdown(credit(example))}\n",
        f"Shows: {', '.join(example.techniques)}.\n",
        f"Read more in the [{kind} guide]"
        f"(../../user-guide/charts/{example.chart.docs_page.name}).\n",
    ]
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
        text = render_page(example)
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    for stale in set(folder.glob("*/*.md")) - wanted:
        stale.unlink()


class GalleryDirective(SphinxDirective):
    """Shared helpers for the gallery directives."""

    def note_files(self, example: gallery.GalleryExample) -> None:
        """Tell Sphinx to rebuild this page when an example changes.

        Args:
            example: An example shown on the page.
        """
        self.env.note_dependency(str(example.path))
        self.env.note_dependency(str(gallery.PUBLISHED))

    def link(self, example: gallery.GalleryExample) -> nodes.reference:
        """Make an empty link to an example's gallery page.

        Args:
            example: The example.

        Returns:
            The link, with no content yet.
        """
        uri = self.env.app.builder.get_relative_uri(
            self.env.docname, f"gallery/{example.key}"
        )
        return nodes.reference("", "", internal=True, refuri=uri)

    def grid(
        self, examples: list[gallery.GalleryExample], extra: str
    ) -> nodes.container:
        """Make a grid of cards.

        Args:
            examples: The examples to show.
            extra: One more style class for the grid.

        Returns:
            The grid.
        """
        grid = nodes.container(classes=["gallery-grid", extra])
        for example in examples:
            self.note_files(example)
            link = self.link(example)
            picture = f"/gallery/thumbnails/{example.key}.png"
            link += nodes.image(
                uri=picture,
                alt=f"Preview of the chart: {example.title}",
                loading="lazy",
            )
            link += nodes.inline("", example.title, classes=["gallery-card-title"])
            card = nodes.paragraph(classes=["gallery-card"])
            card += link
            grid += card
        return grid


class GalleryIndexDirective(GalleryDirective):
    """Every example as cards, grouped by chart family."""

    def run(self) -> list[nodes.Node]:
        """Build one section of cards for each family that has examples.

        Returns:
            The sections.
        """
        examples = gallery.find_examples()
        sections: list[nodes.Node] = []
        for family, classes in gallery.FAMILIES.items():
            chosen = sorted(
                (e for e in examples if e.chart.name in classes),
                key=lambda e: (classes.index(e.chart.name), e.title),
            )
            if not chosen:
                continue
            section = nodes.section(ids=[nodes.make_id(family)])
            section["names"].append(nodes.fully_normalize_name(family))
            section += nodes.title(family, family)
            section += self.grid(chosen, "gallery-index")
            section += self.contents(chosen)
            self.state.document.note_implicit_target(section, section)
            sections.append(section)
        return sections


    def contents(self, examples: list[gallery.GalleryExample]) -> nodes.compound:
        """List pages in the site's menu without showing the list on this page.

        Args:
            examples: The examples in one family.

        Returns:
            A hidden table of contents, so the menu groups the pages by family.
        """
        pages = [f"gallery/{e.key}" for e in examples]
        tree = addnodes.toctree(
            parent=self.env.docname,
            entries=[(None, page) for page in pages],
            includefiles=pages,
            maxdepth=1,
            caption=None,
            glob=False,
            hidden=True,
            includehidden=False,
            numbered=0,
            titlesonly=True,
        )
        return nodes.compound("", tree, classes=["toctree-wrapper"])


class GalleryStripDirective(GalleryDirective):
    """A small row of cards for one chart class."""

    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        """Build the row.

        Returns:
            The row of cards.
        """
        name = self.arguments[0]
        chosen = [e for e in gallery.find_examples() if e.chart.name == name]
        if not chosen:
            raise self.error(f"There are no gallery examples for {name!r}.")
        return [self.grid(chosen, "gallery-strip")]


class GalleryExampleDirective(GalleryDirective):
    """One example's live chart and code, for the guide pages."""

    required_arguments = 1

    def run(self) -> list[nodes.Node]:
        """Build the chart, the code and a link to the gallery page.

        Returns:
            The content.
        """
        folder, _, name = self.arguments[0].partition("/")
        try:
            example = gallery.load_example(gallery.EXAMPLES / folder / f"{name}.py")
        except gallery.GalleryError as error:
            raise self.error(str(error)) from error
        self.note_files(example)
        content: list[nodes.Node] = []
        published = example.published
        if published:
            frame = chart_frame(
                example.title, example.chart.name, published.url, published.id
            )
            content.append(nodes.raw("", frame, format="html"))
            if published.out_of_date:
                note = nodes.paragraph()
                note += nodes.emphasis(OUT_OF_DATE, OUT_OF_DATE)
                content.append(note)
        code = nodes.literal_block(example.code, example.code)
        code["language"] = "python"
        content.append(code)
        more = nodes.paragraph()
        link = self.link(example)
        link += nodes.inline("", "See this example in the gallery")
        more += link
        content.append(more)
        return content


def build_pages(app: Sphinx) -> None:
    """Write the example pages before Sphinx looks for source files.

    Args:
        app: The Sphinx application.
    """
    write_pages(Path(app.srcdir) / "gallery", gallery.find_examples())


def setup(app: Sphinx) -> dict[str, Any]:
    """Setup the Sphinx extension.

    Args:
        app: The Sphinx application.

    Returns:
        What Sphinx may do in parallel.
    """
    app.connect("builder-inited", build_pages)
    app.add_directive("gallery-index", GalleryIndexDirective)
    app.add_directive("gallery-strip", GalleryStripDirective)
    app.add_directive("gallery-example", GalleryExampleDirective)
    app.add_css_file("gallery.css")

    return {
        "version": "0.1",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
