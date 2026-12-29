"""The gallery's links to other pages, in a tiny documentation site built by Sphinx."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("sphinx") is None,
    reason="sphinx is not installed (docs group)",
)

CONF = f"""
import sys

sys.path.insert(0, {str(ROOT / "docs" / "_ext")!r})

import gallery_pages

gallery_pages.gallery.find_examples = lambda: []
extensions = ["gallery_pages", "tiny"]
"""

TINY = """
from docutils import nodes
from gallery_pages import GalleryDirective


class Link(GalleryDirective):
    required_arguments = 1

    def run(self):
        link = self.link(self.arguments[0])
        link += nodes.inline("", "A card")
        return [nodes.paragraph("", "", link)]


def setup(app):
    app.add_directive("link", Link)
"""


def write_site(folder: Path, page: str) -> None:
    """Write a site whose home page links to one page.

    Args:
        folder: The folder for the site.
        page: The page the link names.
    """
    (folder / "guide").mkdir()
    (folder / "conf.py").write_text(
        CONF + f"sys.path.insert(0, {str(folder)!r})\n", encoding="utf-8"
    )
    (folder / "tiny.py").write_text(TINY, encoding="utf-8")
    (folder / "index.rst").write_text(
        f"Home\n====\n\n.. link:: {page}\n\n.. toctree::\n\n   guide/bars\n",
        encoding="utf-8",
    )
    (folder / "guide" / "bars.rst").write_text("Bars\n====\n", encoding="utf-8")


def build(folder: Path, builder: str) -> subprocess.CompletedProcess[str]:
    """Build the site, sharing saved pages between kinds of build as the Makefile does.

    Args:
        folder: The folder of the site.
        builder: The kind of build, such as ``"html"``.

    Returns:
        The finished command.
    """
    command = [sys.executable, "-m", "sphinx", "-M", builder, str(folder)]
    return subprocess.run(  # noqa: S603 (no shell; our own arguments)
        [*command, str(folder / "_build"), "-W", "--keep-going"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@pytest.mark.parametrize("order", [("html", "linkcheck"), ("linkcheck", "html")])
def test_links_work_whichever_build_runs_first(tmp_path, order):
    write_site(tmp_path, "guide/bars")

    for builder in order:
        result = build(tmp_path, builder)
        assert result.returncode == 0, result.stdout + result.stderr

    home = (tmp_path / "_build" / "html" / "index.html").read_text(encoding="utf-8")
    assert 'href="guide/bars.html"><span>A card' in home


def test_a_link_to_a_missing_page_fails_the_build(tmp_path):
    write_site(tmp_path, "guide/gone")

    result = build(tmp_path, "html")

    assert result.returncode != 0
    assert "links to a page that does not exist: guide/gone" in result.stderr
