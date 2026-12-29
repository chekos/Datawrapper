"""What AI tools read stays complete: class descriptions, the guide and ``llms.txt``."""

import inspect
import re
import sys
from pathlib import Path

import pytest

import datawrapper
from tests.registry import ENTRIES

ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT / "docs" / "_ext"), str(ROOT / "scripts")]

import gallery  # noqa: E402
import llms_text  # noqa: E402

GUIDE = Path(datawrapper.__file__).with_name("AI_GUIDE.md")
SITE = "https://example.com/en/latest/"


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry.name)
def test_a_chart_says_what_it_is_for_and_what_data_it_needs(entry):
    summary, use, data, *_ = inspect.cleandoc(entry.chart_class.__doc__).split("\n\n")
    assert re.match(r"An? [\w ]+: .+\.$", summary)
    assert use.startswith("Use it ")
    assert data.startswith("Data: ")


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry.name)
def test_a_description_names_only_real_charts_and_settings(entry):
    _, use, data, *_ = inspect.cleandoc(entry.chart_class.__doc__).split("\n\n")
    names = re.findall(r"``([A-Z]\w+)``", use)
    assert entry.name not in names
    assert [name for name in names if not hasattr(datawrapper, name)] == []
    settings = re.findall(r"``([a-z]\w+)(?:=.*?)?``", data)
    fields = entry.chart_class.model_fields
    assert [name for name in settings if name not in fields] == []


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry.name)
def test_the_schema_carries_the_description(entry):
    description = entry.chart_class.model_json_schema()["description"]
    assert description == inspect.cleandoc(entry.chart_class.__doc__)


def test_the_guide_lists_every_chart_with_its_own_summary():
    listed = re.findall(
        r"^- `(\w+)`: (An? .+)$", GUIDE.read_text(encoding="utf-8"), re.MULTILINE
    )
    expected = {e.name: e.chart_class.__doc__.partition("\n")[0] for e in ENTRIES}
    assert dict(listed) == expected
    assert len(listed) == len(expected)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """Write the plain text files once.

    Returns:
        The folder they are in.
    """
    folder = tmp_path_factory.mktemp("site")
    llms_text.write_files(folder, SITE)
    return folder


def test_every_address_in_the_index_has_a_page(site):
    text = (site / "llms.txt").read_text(encoding="utf-8")
    links = re.findall(r"\]\((\S+)\)", text)
    pages = [link.removeprefix(SITE) for link in links]
    assert all(link.startswith(SITE) for link in links)
    plain = [page for page in pages if page.endswith(".md")]
    assert [page for page in plain if not (site / page).is_file()] == []
    assert {f"user-guide/charts/{e.docs_page.name}" for e in ENTRIES} <= set(plain)
    assert {f"gallery/{e.key}.md" for e in gallery.find_examples()} <= set(plain)


def test_plain_pages_hold_nothing_only_a_website_can_show(site):
    for page in site.rglob("*.md"):
        text = page.read_text(encoding="utf-8")
        for leftover in (
            "```{",
            "{doc}",
            "<iframe",
            "<script",
            ".. parameter-table",
            "<!--",
        ):
            assert leftover not in text, f"{leftover} in {page.relative_to(site)}"


def test_links_between_plain_pages_lead_somewhere(site):
    broken = []
    for page in site.rglob("*.md"):
        for link in re.findall(r"\]\(([^)\s#]+)[^)]*\)", page.read_text("utf-8")):
            if link.startswith("http"):
                continue
            target = (page.parent / link).resolve()
            source = ROOT / "docs" / target.relative_to(site.resolve())
            if not target.is_file() and not source.with_suffix(".rst").is_file():
                broken.append(f"{page.relative_to(site)}: {link}")
    assert broken == []


def test_a_plain_chart_page_lists_its_settings_and_examples(site):
    text = (site / "user-guide/charts/bar-charts.md").read_text(encoding="utf-8")
    field = datawrapper.BarChart.model_fields["sort_bars"]
    assert f"- `sort_bars` (bool, default `False`): {field.description}" in text
    assert "(../../gallery/bar/european-turnout.md)" in text
    shared = (site / llms_text.SHARED_SETTINGS).read_text(encoding="utf-8")
    assert "- `source_name` (" in shared
