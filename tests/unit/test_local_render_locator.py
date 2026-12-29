"""Offline tests for how scripts/local_render.py draws locator maps."""

import json
import urllib.request

import pytest

from tests.unit.test_local_render import SCRIPTS, FakeChrome, fake_fetch, tool

LOCATOR_EXAMPLE = SCRIPTS / "examples" / "local_cases_locator_map.json"
MARKER = {"type": "point", "coordinates": [0, 0]}


def locator_page(inset: bool = False):
    """Give a small stand-in for a published locator map's page."""
    assets = {"dataset.json": {"load": True, "url": "dataset.json"}}
    if inset:
        assets["minimap-geometry.json"] = {"url": "minimap-geometry.json"}
    props = {"chart": {"type": "locator-map", "metadata": {}}, "assets": assets}
    text = json.dumps(json.dumps(props))
    return tool.EmbedPage(
        f"<!DOCTYPE html><script>window.__DW_SVELTE_PROPS__ = JSON.parse({text});"
        "</script>"
    )


def spec(**extra):
    """Give a case file for a locator map with one marker."""
    return tool.CaseFile("locator-map", "", markers=[MARKER], **extra)


class LocatorChrome(FakeChrome):
    """The "picture" of a page is its marker file and its settings."""

    def screenshot(self, url, path):
        with urllib.request.urlopen(url + "dataset.json") as response:  # noqa: S310
            markers = response.read()
        with urllib.request.urlopen(url) as response:  # noqa: S310
            html = response.read().decode()
        flag = b"compass" if '\\"compass\\": true' in html else b""
        path.write_bytes(markers + flag)


def test_the_locator_example_file_loads():
    loaded = tool.CaseFile.from_path(LOCATOR_EXAMPLE)
    assert [m["type"] for m in loaded.markers] == ["point", "area", "line", "arrow"]
    assert tool.pick_embed_chart(None, loaded.chart_type) == "Kye5S"


def test_markers_can_come_from_a_marker_file(tmp_path):
    (tmp_path / "m.markers").write_text(json.dumps({"markers": [MARKER]}))
    path = tmp_path / "cases.json"
    path.write_text(
        json.dumps(
            {
                "chart_type": "locator-map",
                "markers_path": "m.markers",
                "cases": {"one": {}},
                "case_markers": {"one": []},
            }
        )
    )
    loaded = tool.CaseFile.from_path(path)
    assert json.loads(loaded.marker_file("baseline")) == {"markers": [MARKER]}
    assert json.loads(loaded.marker_file("one")) == {"markers": []}


@pytest.mark.parametrize(
    "extra",
    [{}, {"markers": {}}, {"markers": [], "case_markers": {"two": []}}],
)
def test_rejects_bad_markers(tmp_path, extra):
    path = tmp_path / "cases.json"
    raw = {"chart_type": "locator-map", "cases": {"one": {}}, **extra}
    path.write_text(json.dumps(raw))
    with pytest.raises(tool.RenderError, match="markers"):
        tool.CaseFile.from_path(path)


def test_only_a_locator_map_may_reach_the_map_server():
    html = locator_page().rewrite("locator-map", "", {})
    assert tool.LOCATOR_CONTENT_POLICY in html
    assert tool.CONTENT_POLICY not in html
    assert tool.SLOW_PICTURE in html
    assert '\\"json\\": true' in html


def test_the_inset_shapes_are_borrowed_with_the_page(tmp_path):
    page = locator_page(inset=True)

    shapes = '{"type":"Topology","arcs":[[[1,2],[3,4]]]}'

    def fetch(url):
        return shapes.encode() if url.endswith(".json") else page.html.encode()

    site = tool.Site(tmp_path, fetch=fetch)
    site.load_embed("ab1CD")
    assert site.inset == shapes
    site.add("0", "<p>", "{}", tool.MARKER_FILE)
    assert (tmp_path / "t" / "0" / "minimap-geometry.json").read_text() == shapes


@pytest.mark.parametrize(
    ("markers", "verdicts"),
    [
        (None, ["baseline", "CHANGES"]),
        ([], ["baseline", "NOTHING DRAWN"]),
    ],
)
def test_an_empty_map_is_not_reported_as_drawn(markers, verdicts):
    case = spec(
        cases={"one": {"compass": True}},
        case_markers={} if markers is None else {"one": markers},
    )
    results = tool.render(
        case, LocatorChrome(), "ab1CD", fetch=fake_fetch(locator_page())
    )
    assert [r.verdict for r in results] == verdicts
