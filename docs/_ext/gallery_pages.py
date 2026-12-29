"""Custom Sphinx extension for the chart gallery.

Before Sphinx reads the sources, it writes one Markdown page for each example in
``docs/gallery/examples/`` to ``docs/gallery/<folder>/<name>.md`` (those pages are
ignored by git). It also adds five directives:

* ``gallery-index``: every example as a grid of cards, grouped by chart family, with
  buttons that show only the charts using one technique. ``docs/static/gallery.js`` runs
  the buttons. Without JavaScript they stay hidden and every chart shows.
* ``gallery-cards area/migration area/tate``: a small row of cards for named examples.
* ``gallery-example area/migration``: one example's live chart and code.
* ``gallery-strip AreaChart``: a small row of cards for one chart class, four at most.
* ``chart-picker``: one picture card for each chart class, grouped by family,
  linking to the class's guide page. It is used on the home page.

It only reads files. It never runs an example and never uses the network.
"""

import sys
from pathlib import Path
from typing import Any

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.transforms.post_transforms import SphinxPostTransform
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective

sys.path.append(str(Path(__file__).resolve().parents[2] / "scripts"))

import gallery  # noqa: E402
from gallery_markdown import (  # noqa: E402
    OUT_OF_DATE,
    chart_frame,
    filter_buttons,
    technique_class,
    write_pages,
)


logger = logging.getLogger(__name__)


HOME_HEADINGS = {"Tables": "Tables and maps", "Maps": "Tables and maps"}
"""Families shown under a shared heading on the home page, as they are small."""


STRIP_LENGTH = 4
"""The most cards in a ``gallery-strip``, which is one row on a wide screen."""


class GalleryDirective(SphinxDirective):
    """Shared helpers for the gallery directives."""

    def note_files(self, example: gallery.GalleryExample) -> None:
        """Tell Sphinx to rebuild this page when an example changes.

        Args:
            example: An example shown on the page.
        """
        self.env.note_dependency(str(example.path))
        self.env.note_dependency(str(gallery.PUBLISHED))

    def link(self, page: str) -> nodes.reference:
        """Make an empty link to a page of the documentation.

        ``PageLinks`` fills in the address later. Sphinx saves what a directive returns
        and uses it again for other kinds of build, which need a different address.

        Args:
            page: The page, such as ``"gallery/area/migration"``.

        Returns:
            The link, with no content yet.
        """
        return nodes.reference("", "", internal=True, refuri="", gallery_page=page)

    def card(self, page: str, picture: str, alt: str, title: str) -> nodes.paragraph:
        """Make a card: a picture and a title that link to a page.

        Args:
            page: The page to link to.
            picture: The picture, as a path from the documentation folder.
            alt: Words that describe the picture.
            title: The text under the picture.

        Returns:
            The card.
        """
        link = self.link(page)
        link += nodes.image(uri=picture, alt=alt, loading="lazy")
        link += nodes.inline("", title, classes=["gallery-card-title"])
        card = nodes.paragraph(classes=["gallery-card"])
        card += link
        return card

    def grid(
        self, examples: list[gallery.GalleryExample], extra: str
    ) -> nodes.container:
        """Make a grid of cards for gallery examples.

        Args:
            examples: The examples to show.
            extra: One more style class for the grid.

        Returns:
            The grid.
        """
        grid = nodes.container(classes=["gallery-grid", extra])
        for example in examples:
            self.note_files(example)
            card = self.card(
                f"gallery/{example.key}",
                f"/gallery/thumbnails/{example.key}.png",
                f"Preview of the chart: {example.title}",
                example.title,
            )
            # The buttons on the front page find a chart's techniques in its classes.
            card["classes"] += [technique_class(name) for name in example.techniques]
            grid += card
        return grid

    def section(self, title: str) -> nodes.section:
        """Start a section with a heading that can be linked to.

        Args:
            title: The heading.

        Returns:
            The section, holding only its heading.
        """
        section = nodes.section(ids=[nodes.make_id(title)])
        section["names"].append(nodes.fully_normalize_name(title))
        section += nodes.title(title, title)
        return section


class GalleryIndexDirective(GalleryDirective):
    """Every example as cards, grouped by chart family."""

    def run(self) -> list[nodes.Node]:
        """Build one section of cards for each family that has examples.

        Returns:
            The sections.
        """
        examples = gallery.find_examples()
        sections: list[nodes.Node] = [
            nodes.raw("", filter_buttons(examples), format="html")
        ]
        for family, classes in gallery.FAMILIES.items():
            chosen = sorted(
                (e for e in examples if e.chart.name in classes),
                key=lambda e: (classes.index(e.chart.name), e.title),
            )
            if not chosen:
                continue
            section = self.section(family)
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
        """Build the row, with the first ``STRIP_LENGTH`` examples.

        Returns:
            The row of cards.
        """
        name = self.arguments[0]
        chosen = [e for e in gallery.find_examples() if e.chart.name == name]
        if not chosen:
            raise self.error(f"There are no gallery examples for {name!r}.")
        return [self.grid(chosen[:STRIP_LENGTH], "gallery-strip")]


class GalleryCardsDirective(GalleryDirective):
    """A small row of cards for the examples it names."""

    required_arguments = 1
    final_argument_whitespace = True

    def run(self) -> list[nodes.Node]:
        """Build the row, in the order the examples are named.

        Returns:
            The row of cards.
        """
        examples = {example.key: example for example in gallery.find_examples()}
        names = self.arguments[0].split()
        unknown = [name for name in names if name not in examples]
        if unknown:
            raise self.error(f"There are no gallery examples named {unknown}.")
        return [self.grid([examples[name] for name in names], "gallery-related")]


class ChartPickerDirective(GalleryDirective):
    """One picture card for each chart class, grouped by chart family."""

    def run(self) -> list[nodes.Node]:
        """Build one section of cards for each heading on the home page.

        Returns:
            The sections.
        """
        entries = {entry.name: entry for entry in gallery.ENTRIES}
        headings: dict[str, list[str]] = {}
        for family, classes in gallery.FAMILIES.items():
            headings.setdefault(HOME_HEADINGS.get(family, family), []).extend(classes)
        sections: list[nodes.Node] = []
        for heading, classes in headings.items():
            grid = nodes.container(classes=["gallery-grid", "chart-picker"])
            for name in classes:
                entry = entries[name]
                picture = f"/chart-types/{entry.stem}.png"
                self.env.note_dependency(picture.lstrip("/"))
                grid += self.card(
                    f"user-guide/charts/{entry.docs_page.stem}",
                    picture,
                    f"Example of {'an' if name[0] in 'AEIOU' else 'a'} {name}",
                    name,
                )
            section = self.section(heading)
            section += grid
            self.state.document.note_implicit_target(section, section)
            sections.append(section)
        return sections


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
        link = self.link(f"gallery/{example.key}")
        link += nodes.inline("", "See this example in the gallery")
        more += link
        content.append(more)
        return content


class PageLinks(SphinxPostTransform):
    """Fill in the addresses of the links made by ``GalleryDirective.link``.

    This runs each time a page is written, so a website build and a link check that share
    saved pages each get the address they need.
    """

    default_priority = 500

    def run(self, **kwargs: Any) -> None:
        """Set each link's address, and warn about a page that does not exist.

        Args:
            **kwargs: Not used. Sphinx passes them to every transform.
        """
        for link in self.document.findall(nodes.reference):
            page = link.get("gallery_page")
            if page is None:
                continue
            if page not in self.env.found_docs:
                logger.warning(
                    "The gallery links to a page that does not exist: %s",
                    page,
                    location=self.env.docname,
                )
                continue
            link["refuri"] = self.app.builder.get_relative_uri(self.env.docname, page)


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
    app.add_post_transform(PageLinks)
    app.add_directive("gallery-index", GalleryIndexDirective)
    app.add_directive("gallery-strip", GalleryStripDirective)
    app.add_directive("gallery-cards", GalleryCardsDirective)
    app.add_directive("gallery-example", GalleryExampleDirective)
    app.add_directive("chart-picker", ChartPickerDirective)
    app.add_css_file("gallery.css")
    app.add_js_file("gallery.js", loading_method="defer")

    return {
        "version": "0.1",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
