"""The chart gallery: its examples, its list of published charts and its pages."""

import ast
import dataclasses
import json
import re
import struct
import sys
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "scripts", ROOT / "docs" / "_ext"):
    sys.path.append(str(folder))

import gallery  # noqa: E402
import gallery_markdown  # noqa: E402

from tests.registry import CLASS_NAMES, ENTRIES  # noqa: E402

CHART_TYPE_PICTURES = ROOT / "docs" / "chart-types"
EXAMPLES = gallery.find_examples()
each_example = pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e.key)

HEADER = """A title

What it shows,
on two lines.

Original: https://datawrapper.dwcdn.net/abcde/
Shows: notes, log scale
Differs: One thing is not the same."""


@cache
def build(example):
    """Run an example once for all the tests that need its chart."""
    return gallery.run_example(example)


class TestHeader:
    def test_reads_every_part(self):
        header = gallery.parse_header(HEADER)

        assert header == gallery.Header(
            title="A title",
            description="What it shows, on two lines.",
            original="https://datawrapper.dwcdn.net/abcde/",
            techniques=("notes", "log scale"),
            differs="One thing is not the same.",
        )

    @pytest.mark.parametrize(
        ("change", "message"),
        [
            (("Shows: notes, log scale\n", ""), "no Shows: line"),
            (("log scale", "sparkles"), "Unknown Shows: values ['sparkles']"),
            (("A title\n\n", "A title\n"), "one-line title"),
            (("https://datawrapper", "datawrapper"), "https://"),
        ],
    )
    def test_says_what_is_wrong(self, change, message):
        with pytest.raises(gallery.GalleryError) as error:
            gallery.parse_header(HEADER.replace(*change))

        assert message in str(error.value)

    def test_a_missing_example_is_named(self):
        with pytest.raises(gallery.GalleryError, match="no example area/nothing"):
            gallery.load_example(gallery.EXAMPLES / "area" / "nothing.py")


class TestExamples:
    def test_there_are_examples(self):
        assert "area/migration" in [e.key for e in EXAMPLES]

    @each_example
    def test_the_matching_sample_exists(self, example):
        assert example.data_path.is_file()
        assert example.data_path.with_suffix(".json").is_file()

    @each_example
    def test_original_is_the_chart_the_sample_came_from(self, example):
        path = ROOT / "tests" / "samples" / "manifest.json"
        samples = json.loads(path.read_text(encoding="utf-8"))["samples"]
        (sample,) = (s for s in samples if s["path"] == f"{example.key}.json")

        if sample["source_url"]:
            host_and_id = sample["source_url"].split("/")[2:4]
            assert example.original.split("/")[2:4] == host_and_id

    @each_example
    def test_runs_offline_and_builds_the_class_of_its_folder(self, example):
        assert type(build(example)) is example.chart.chart_class

    @each_example
    def test_has_no_likely_mistakes(self, example):
        known = {
            # A panel setting left over from the original chart. It does nothing.
            "multiple_line/tv-season-wait-times": ["panels[1].column"],
            # The axis is turned around on purpose.
            "scatter/elements": ["y_range"],
        }
        found = [problem.setting for problem in build(example).check()]

        assert found == known.get(example.key, [])

    @each_example
    def test_calls_create_once_and_last(self, example):
        tree = ast.parse(example.code)
        calls = [
            ast.unparse(node)
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "create"
        ]

        assert calls == ["chart.create()"]
        assert ast.unparse(tree.body[-1]) == "chart.create()"

    @each_example
    def test_reads_its_own_sample_from_github(self, example):
        """A locator map may spell out its markers instead of reading them."""
        is_map = example.data_path.suffix == ".markers"
        reader = "requests.get" if is_map else "pd.read_csv"
        addresses = [
            node.args[0].value
            for node in ast.walk(ast.parse(example.code))
            if isinstance(node, ast.Call)
            and ast.unparse(node.func) == reader
            and isinstance(node.args[0], ast.Constant)
        ]

        own = f"{gallery.SAMPLE_URL}/{example.folder}/{example.data_path.name}"
        if is_map:
            assert set(addresses) <= {own, own.replace(".markers", ".outline")}
        else:
            assert addresses == [own]

    @each_example
    def test_thumbnail_is_small_and_600_wide(self, example):
        picture = example.thumbnail_path.read_bytes()

        assert picture[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">I", picture[16:20])[0] == 600
        # Streets and hills do not shrink as well as bars and lines.
        limit = 250_000 if example.folder == "locator" else 120_000
        assert len(picture) < limit


class TestPublished:
    def test_lists_the_same_names_as_the_examples(self):
        assert sorted(gallery.load_published()) == [e.key for e in EXAMPLES]

    @each_example
    def test_out_of_date_is_truthful(self, example):
        published = example.published
        current = gallery.fingerprint(build(example))

        assert published.out_of_date is (published.fingerprint != current), (
            f"{example.key}: the code no longer matches the published chart, or "
            "out_of_date is wrong. If you changed the example, set out_of_date to "
            "true in docs/gallery/published.json; a maintainer republishes it later."
        )

    def test_fingerprint_is_the_same_on_two_runs(self):
        example = EXAMPLES[0]
        first = gallery.fingerprint(gallery.run_example(example))
        second = gallery.fingerprint(gallery.run_example(example))

        assert first == second
        assert re.fullmatch(r"[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}", first)

    def test_fingerprint_changes_with_settings_and_data(self):
        chart = gallery.run_example(EXAMPLES[0])
        before = gallery.fingerprint(chart)
        chart.title = "Another title"
        retitled = gallery.fingerprint(chart)
        chart.data = chart.data.head(1)

        assert len({before, retitled, gallery.fingerprint(chart)}) == 3


class TestFamilies:
    def test_every_chart_class_is_in_exactly_one_family(self):
        listed = [name for names in gallery.FAMILIES.values() for name in names]

        assert sorted(listed) == sorted(CLASS_NAMES)

    def test_every_chart_class_has_an_example(self):
        """A new chart class has to bring at least one gallery example."""
        missing = set(CLASS_NAMES) - {example.chart.name for example in EXAMPLES}

        assert missing == set(), (
            "Add a gallery example for each new chart class. Step 8 of "
            "docs/agents/new-chart-types.md explains how."
        )


class TestTechniques:
    def test_buttons_are_for_known_techniques_that_charts_use(self):
        used = {name for example in EXAMPLES for name in example.techniques}

        assert set(gallery.FILTERS) <= set(gallery.TECHNIQUES)
        assert set(gallery.FILTERS) <= used

    def test_buttons_count_their_charts_and_start_hidden(self):
        html = gallery_markdown.filter_buttons(EXAMPLES)
        flags = sum("flags" in example.techniques for example in EXAMPLES)

        assert f">All <span>{len(EXAMPLES)}</span>" in html
        assert (
            f'data-shows="shows-flags" aria-pressed="false">Flags <span>{flags}<'
            in html
        )
        assert " hidden>" in html


class TestRelated:
    @each_example
    def test_suggests_three_other_charts(self, example):
        picks = gallery.related(example, EXAMPLES)
        same_class = [p for p in picks if p.chart.name == example.chart.name]

        assert len({pick.key for pick in picks} - {example.key}) == 3
        assert len(same_class) <= 2

    def test_a_rare_technique_counts_for_more(self):
        """A chart with flags suggests another with flags, not one more bar chart."""
        flags = [e for e in EXAMPLES if "flags" in e.techniques]

        assert "flags" in gallery.related(flags[0], EXAMPLES)[0].techniques

    def test_page_lists_them(self):
        example, *others = EXAMPLES[:3]
        keys = " ".join(other.key for other in others)

        assert f"{{gallery-cards}} {keys}\n" in gallery_markdown.render_page(
            example, others
        )
        assert "Related charts" not in gallery_markdown.render_page(example)


class TestHomePage:
    def test_there_is_one_picture_for_each_chart_class(self):
        pictures = {path.name for path in CHART_TYPE_PICTURES.glob("*.png")}

        assert pictures == {f"{entry.stem}.png" for entry in ENTRIES}, (
            "The home page needs exactly one picture for each chart class. Add a "
            "missing one as docs/chart-types/<name>.png (512x320), and delete any "
            "picture whose class no longer exists."
        )

    @pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e.stem)
    def test_picture_is_small_and_512_by_320(self, entry):
        picture = (CHART_TYPE_PICTURES / f"{entry.stem}.png").read_bytes()

        assert picture[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", picture[16:24]) == (512, 320)
        assert len(picture) < 120_000

    def test_menu_lists_every_guide_page(self):
        index = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
        menus = re.findall(
            r"^```\{toctree\}\n(.*?)^```$", index, re.MULTILINE | re.DOTALL
        )
        listed = {line for menu in menus for line in menu.splitlines()}
        pages = {f"user-guide/charts/{e.docs_page.name}" for e in ENTRIES}

        assert pages - listed == set(), "Add these pages to a toctree in docs/index.md"


class TestPages:
    @each_example
    def test_page_holds_the_code_exactly(self, example):
        page = gallery_markdown.render_page(example)

        assert f"```python\n{example.code.rstrip(chr(10))}\n```\n" in page
        assert f"# {gallery_markdown.escape_markdown(example.title)}\n" in page
        assert example.published.url in page
        assert (gallery_markdown.OUT_OF_DATE in page) is example.published.out_of_date

    def test_frame_escapes_its_text(self):
        frame = gallery_markdown.chart_frame(
            'A "quoted" <b>', "BarChart", "https://x/?a=1&b=2", "abc"
        )

        assert 'title="A &quot;quoted&quot; &lt;b&gt;"' in frame
        assert 'src="https://x/?a=1&amp;b=2"' in frame

    def test_data_cells_are_escaped(self, tmp_path):
        data = tmp_path / "data.csv"
        data.write_text("Name\tValue\n<script>x</script>\t1\n")
        example = gallery.load_example(gallery.EXAMPLES / "pie" / "land-use-germany.py")
        example = dataclasses.replace(example, data_path=data)

        table, rows = gallery_markdown.data_table(example)

        assert rows == 1
        assert "<td>&lt;script&gt;x&lt;/script&gt;</td>" in table
        assert "<script>" not in table

    def test_an_empty_text_cell_is_left_blank(self, tmp_path):
        data = tmp_path / "data.csv"
        data.write_text("Name\tValue\nA\t\n\t2\n")
        example = gallery.load_example(gallery.EXAMPLES / "table" / "art-museums.py")
        example = dataclasses.replace(example, data_path=data)

        table, _ = gallery_markdown.data_table(example)

        assert "<tr><td>A</td><td></td></tr><tr><td></td><td>2</td></tr>" in table

    def test_a_locator_map_lists_its_markers(self):
        path = gallery.EXAMPLES / "locator" / "belgium.py"
        example = gallery.load_example(path)

        table, count = gallery_markdown.data_table(example)
        page = gallery_markdown.render_page(example)

        # Four more are switched off, so they are not counted.
        assert count == 6
        assert "<td>point</td><td>Border passes through building</td>" in table
        assert "6 markers in all. [Get the whole marker file]" in page
        assert "locator/belgium.markers)" in page

    def test_original_chart_is_not_loaded_until_opened(self):
        panel = gallery_markdown.original_frame(EXAMPLES[0])

        assert f'data-src="{EXAMPLES[0].original}"' in panel
        assert f' src="{EXAMPLES[0].original}"' not in panel

    def test_writes_only_changes_and_removes_stale_pages(self, tmp_path):
        stale = tmp_path / "area" / "gone.md"
        stale.parent.mkdir()
        stale.write_text("old")

        gallery_markdown.write_pages(tmp_path, EXAMPLES[:1])
        page = tmp_path / f"{EXAMPLES[0].key}.md"
        written = page.stat().st_mtime_ns
        gallery_markdown.write_pages(tmp_path, EXAMPLES[:1])

        assert page.stat().st_mtime_ns == written
        assert not stale.exists()


def test_published_json_rejects_an_unknown_value(tmp_path):
    path = tmp_path / "published.json"
    path.write_text(json.dumps({"a/b": {"id": "x", "surprise": 1}}))

    with pytest.raises(gallery.GalleryError, match=r"published\.json, a/b"):
        gallery.load_published(path)
