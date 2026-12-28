"""Offline tests for scripts/local_render.py (no network, no Chrome)."""

import doctest
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parent.parent.parent / "scripts"
spec = importlib.util.spec_from_file_location(
    "local_render", SCRIPTS / "local_render.py"
)
tool = importlib.util.module_from_spec(spec)
sys.modules["local_render"] = tool
spec.loader.exec_module(tool)

EXAMPLE = SCRIPTS / "examples" / "local_cases_table.json"
MAP_EXAMPLE = SCRIPTS / "examples" / "local_cases_map.json"
SYMBOL_EXAMPLE = SCRIPTS / "examples" / "local_cases_symbol_map.json"
BASEMAP_URL = "../../lib/basemaps/us-states.abc123.json"


def write_cases(tmp_path, **overrides):
    raw = {"chart_type": "tables", "csv": "a,b", "cases": {"one": {"striped": True}}}
    raw.update(overrides)
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({k: v for k, v in raw.items() if v is not None}))
    return path


def embed_page(chart_type="tables"):
    props = {
        "chart": {
            "type": chart_type,
            "title": "Theirs",
            "externalData": "https://example.com/x.csv",
            "metadata": {
                "visualize": {"perPage": 3},
                "describe": {"intro": "Theirs", "number-format": "-"},
            },
        }
    }
    text = json.dumps(json.dumps(props))
    return tool.EmbedPage(
        f"<script>window.__DW_SVELTE_PROPS__ = JSON.parse({text});</script><p>end</p>"
    )


def map_page(url=BASEMAP_URL):
    props = {
        "chart": {
            "type": "d3-maps-choropleth",
            "metadata": {"visualize": {"basemap": "us-states"}},
        },
        "assets": {
            "dataset.csv": {"load": True, "url": "dataset.csv"},
            "us-states.json": {"load": True, "url": url},
        },
    }
    text = json.dumps(json.dumps(props))
    return tool.EmbedPage(
        f"<script>window.__DW_SVELTE_PROPS__ = JSON.parse({text});</script>"
    )


class FakeChrome(tool.Chrome):
    """Gives the same HTML for every page; the "picture" is the fill setting."""

    def __init__(self):
        super().__init__("chrome")
        self.screenshots = []

    def dump_dom(self, url):
        return chart("<canvas></canvas><table><td>1</td></table>")

    def screenshot(self, url, path):
        with tool.urllib.request.urlopen(url) as response:
            html = response.read().decode()
        self.screenshots.append(path.name)
        visualize = props_of(html)["chart"]["metadata"]["visualize"]
        path.write_bytes(str(visualize.get("fill")).encode())


def fake_fetch(page):
    replies = {
        f"{tool.CDN}/ab1CD/": page.html.encode(),
        f"{tool.CDN}/lib/basemaps/us-states.abc123.json": b"{}",
    }
    return replies.__getitem__


def props_of(html):
    return json.loads(json.loads(tool.EmbedPage.PROPS.search(html).group(2)))


def chart(body, chart_id="a"):
    return (
        '<html><body><div class="dw-chart"><h3>Title</h3>'
        f'<div class="dw-chart-body" id="{chart_id}">{body}'
        "<noscript><p>no script</p></noscript></div></div>"
        "<script>var settings = 1;</script></body></html>"
    )


class TestCaseFile:
    def test_merges_case_over_baseline(self, tmp_path):
        path = write_cases(
            tmp_path,
            baseline={"columns": {"a": {"width": 1}}, "striped": False},
            cases={"one": {"columns": {"a": {"showAsBar": True}}}},
        )
        loaded = tool.CaseFile.from_path(path)
        assert loaded.settings("one") == {
            "columns": {"a": {"width": 1, "showAsBar": True}},
            "striped": False,
        }
        assert loaded.settings("baseline") == loaded.baseline

    def test_reads_csv_path_next_to_the_case_file(self, tmp_path):
        (tmp_path / "data.csv").write_text("x,y\n1,2\n")
        path = write_cases(tmp_path, csv=None, csv_path="data.csv")
        assert tool.CaseFile.from_path(path).csv == "x,y\n1,2\n"

    @pytest.mark.parametrize(
        ("overrides", "message"),
        [
            ({"chart_type": None}, "needs a 'chart_type'"),
            ({"csv": None}, "needs 'csv' or 'csv_path'"),
            ({"csv": None, "csv_path": "missing.csv"}, "Could not read"),
            ({"cases": {}}, "at least one entry"),
            ({"cases": {"one": 3}}, "must be a JSON object"),
            ({"cases": {"baseline": {}}}, "cannot be named"),
            ({"compare_with": {"one": "nope"}}, "does not exist"),
            ({"compare_with": {"one": ["baseline"]}}, "must be a case name"),
        ],
    )
    def test_rejects_bad_files(self, tmp_path, overrides, message):
        with pytest.raises(tool.RenderError, match=message):
            tool.CaseFile.from_path(write_cases(tmp_path, **overrides))

    def test_the_example_file_loads(self):
        loaded = tool.CaseFile.from_path(EXAMPLE)
        assert loaded.chart_type in tool.DEFAULT_EMBED_CHARTS
        assert loaded.compare_with == {"slim bars": "bars in Change"}

    def test_the_map_example_file_loads(self):
        loaded = tool.CaseFile.from_path(MAP_EXAMPLE)
        assert loaded.chart_type == "d3-maps-choropleth"
        assert loaded.axes == {"keys": "State", "values": "Rate"}
        assert loaded.column_format["Rate"] == {"type": "number"}
        assert loaded.settings("crop")["mapView"] == "crop"
        assert loaded.compare_with["crop, hide empty"] == "crop"

    def test_the_symbol_map_example_needs_no_embed_chart(self):
        loaded = tool.CaseFile.from_path(SYMBOL_EXAMPLE)
        assert tool.pick_embed_chart(None, loaded.chart_type) == "twPGo"
        assert loaded.axes == {
            "lat": "lat",
            "lon": "lon",
            "area": "Population",
            "values": "Change",
        }
        assert loaded.settings("arrows")["symbol-shape"] == "arrow"
        assert loaded.settings("clusters")["clustering"]["enabled"] is True

    @pytest.mark.parametrize(
        ("overrides", "message"),
        [
            ({"axes": ["State"]}, "'axes' must be"),
            ({"column_format": ["number"]}, "'column_format' must be"),
            ({"column_format": {"Rate": "number"}}, "'column_format' must be"),
        ],
    )
    def test_rejects_bad_axes_and_formats(self, tmp_path, overrides, message):
        with pytest.raises(tool.RenderError, match=message):
            tool.CaseFile.from_path(write_cases(tmp_path, **overrides))


class TestRewrite:
    def test_swaps_settings_and_blanks_text(self):
        html = embed_page().rewrite("tables", "a,b", {"striped": True})
        props = props_of(html)
        metadata = props["chart"]["metadata"]
        assert metadata["visualize"]["striped"] is True
        assert "perPage" not in metadata["visualize"]
        assert metadata["describe"]["intro"] == ""
        assert metadata["describe"]["number-format"] == "-"
        assert props["chart"]["title"] == "Local render"
        assert props["chart"]["externalData"] is None
        assert props["assets"]["dataset.csv"]["url"] == "dataset.csv"
        assert html.endswith("</script><p>end</p>")

    def test_settings_text_cannot_close_the_script(self):
        html = embed_page().rewrite("tables", "a", {"note": "</script>"})
        assert html.count("</script>") == 1
        assert props_of(html)["chart"]["metadata"]["visualize"]["note"] == "</script>"

    def test_rejects_another_chart_type(self):
        with pytest.raises(tool.RenderError, match="--embed-chart"):
            embed_page("d3-bars").rewrite("tables", "a", {})

    @pytest.mark.parametrize("props", ["{}", "[]", '{"chart": {}}', "not json"])
    def test_rejects_unreadable_settings(self, props):
        script = f"window.__DW_SVELTE_PROPS__ = JSON.parse({json.dumps(props)});\n"
        with pytest.raises(tool.RenderError, match="could not be read"):
            tool.EmbedPage(script).rewrite("tables", "a", {})

    @pytest.mark.parametrize("doctype", ["<!DOCTYPE html>", ""])
    def test_adds_the_content_policy_before_everything(self, doctype):
        page = tool.EmbedPage(doctype + embed_page().html)
        html = page.rewrite("tables", "a", {})
        assert html.startswith(
            f'{doctype}<meta http-equiv="Content-Security-Policy" content="'
        )
        assert "connect-src 'self';" in html

    def test_rejects_a_page_without_settings(self):
        with pytest.raises(tool.RenderError, match="no chart settings"):
            tool.EmbedPage("<p></p>").rewrite("tables", "a", {})

    def test_site_downloads_the_versioned_page_and_its_code(self, tmp_path):
        replies = {
            f"{tool.CDN}/ab1CD/": f'url={tool.CDN}/ab1CD/4/"'.encode(),
            f"{tool.CDN}/ab1CD/4/": b'<script src="../../lib/vis/t.js"></script>',
            f"{tool.CDN}/lib/vis/t.js": b"code",
        }
        page = tool.Site(tmp_path, fetch=replies.__getitem__).load_embed("ab1CD")
        assert page.libraries() == ["lib/vis/t.js"]
        assert (tmp_path / "lib" / "vis" / "t.js").read_bytes() == b"code"

    def test_download_refuses_other_hosts(self):
        with pytest.raises(tool.RenderError, match="Refusing"):
            tool.download("https://example.com/x.js")


class TestMaps:
    def test_keeps_the_base_map_and_passes_the_columns_on(self):
        props = props_of(
            map_page().rewrite(
                "d3-maps-choropleth",
                "a",
                {},
                {"keys": "State", "values": "Rate"},
                {"Rate": {"type": "number"}},
            )
        )
        metadata = props["chart"]["metadata"]
        assert metadata["visualize"]["basemap"] == "us-states"
        assert metadata["axes"] == {"keys": "State", "values": "Rate"}
        assert metadata["data"]["column-format"] == {"Rate": {"type": "number"}}
        assert props["assets"] == {
            "dataset.csv": {"load": True, "url": "dataset.csv"},
            "us-states.json": {"load": True, "url": BASEMAP_URL},
        }

    def test_axes_and_formats_are_empty_by_default(self):
        metadata = props_of(embed_page().rewrite("tables", "a", {}))["chart"][
            "metadata"
        ]
        assert metadata["axes"] == {}
        assert metadata["data"]["column-format"] == {}

    def test_rejects_another_base_map(self):
        with pytest.raises(tool.RenderError) as caught:
            map_page().rewrite("d3-maps-choropleth", "a", {"basemap": "world-2019"})
        message = str(caught.value)
        assert "'world-2019'" in message
        assert "'us-states'" in message
        assert "--embed-chart" in message

    def test_site_downloads_the_base_map(self, tmp_path):
        page = map_page()
        tool.Site(tmp_path, fetch=fake_fetch(page)).load_embed("ab1CD")
        saved = tmp_path / "lib" / "basemaps" / "us-states.abc123.json"
        assert saved.read_bytes() == b"{}"

    @pytest.mark.parametrize(
        "url",
        [
            "../../lib/../../secret.json",
            "https://example.com/us-states.json",
            "../../other/us-states.json",
            "../../lib/basemaps/us states.json",
            "../../lib/basemaps/us-states.json?x=1",
        ],
    )
    def test_refuses_an_unsafe_base_map_address(self, tmp_path, url):
        site = tool.Site(tmp_path, fetch=fake_fetch(map_page(url)))
        with pytest.raises(tool.RenderError, match="base map address"):
            site.load_embed("ab1CD")
        assert not (tmp_path / "lib").exists()

    def test_does_not_mistake_a_json_file_for_a_script(self):
        assert map_page().libraries() == []

    @pytest.mark.parametrize("png_dir", [None, "pngs"])
    def test_a_color_only_change_counts_for_a_map(self, tmp_path, png_dir):
        spec = tool.CaseFile(
            "d3-maps-choropleth",
            "a",
            {"fill": "red"},
            {"blue": {"fill": "blue"}, "red again": {"fill": "red"}},
        )
        chrome = FakeChrome()
        results = tool.render(
            spec,
            chrome,
            "ab1CD",
            tmp_path / png_dir if png_dir else None,
            fetch=fake_fetch(map_page()),
        )
        assert [r.verdict for r in results] == ["baseline", "CHANGES", "SAME"]
        # Saving and comparing share one screenshot per case.
        assert sorted(chrome.screenshots) == [
            "00-baseline.png",
            "01-blue.png",
            "02-red-again.png",
        ]

    def test_the_same_picture_with_other_html_is_a_change(self):
        spec = tool.CaseFile("d3-maps-choropleth", "a", cases={"one": {}})
        drawings = {
            "baseline": tool.Drawing("a", True, b"png"),
            "one": tool.Drawing("b", True, b"png"),
        }
        assert tool.compare(spec, drawings)[1].verdict == "CHANGES"

    def test_tables_take_no_screenshot(self, tmp_path):
        spec = tool.CaseFile("tables", "a", cases={"blue": {"fill": "blue"}})
        chrome = FakeChrome()
        results = tool.render(spec, chrome, "ab1CD", fetch=fake_fetch(embed_page()))
        assert [r.verdict for r in results] == ["baseline", "SAME"]
        assert chrome.screenshots == []


class FakeResponse:
    def __init__(self, url):
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def geturl(self):
        return self.url

    def read(self):
        return b"code"


class TestDownload:
    @pytest.mark.parametrize(
        "final",
        ["https://example.com/x.js", "https://datawrapper.dwcdn.net.example.com/x"],
    )
    def test_refuses_a_redirect_to_another_host(self, monkeypatch, final):
        monkeypatch.setattr(
            tool.urllib.request, "urlopen", lambda *a, **k: FakeResponse(final)
        )
        with pytest.raises(tool.RenderError, match="redirected outside"):
            tool.download(f"{tool.CDN}/lib/x.js")

    def test_returns_the_bytes(self, monkeypatch):
        monkeypatch.setattr(
            tool.urllib.request,
            "urlopen",
            lambda *a, **k: FakeResponse(f"{tool.CDN}/lib/x.js"),
        )
        assert tool.download(f"{tool.CDN}/lib/x.js") == b"code"


class TestChrome:
    def test_switches_that_limit_the_network(self, monkeypatch):
        seen = []

        def run(command, **kwargs):
            seen.extend(command)
            return tool.subprocess.CompletedProcess(command, 0, "dom", "")

        monkeypatch.setattr(tool.subprocess, "run", run)
        assert tool.Chrome("chrome").dump_dom("http://127.0.0.1:1/") == "dom"
        assert "--no-proxy-server" in seen
        assert "--force-webrtc-ip-handling-policy=disable_non_proxied_udp" in seen
        assert f"--host-resolver-rules={tool.Chrome.HOST_RULES}" in seen


class TestCompare:
    def draw(self, body, chart_id="a"):
        return tool.Drawing.from_dom(chart(body, chart_id), "tables")

    def test_ignores_generated_ids_scripts_and_noscript(self):
        one = self.draw('<table><td style="fill: url(#a1)">1</td></table>', "x")
        two = self.draw('<table><td style="fill: url(#b2)">1</td></table>', "y")
        assert one == two
        assert "settings" not in one.html
        assert "no script" not in one.html

    def test_verdicts_use_the_named_comparison(self):
        spec = tool.CaseFile(
            "tables",
            "a",
            cases={"same": {}, "bold": {}, "like bold": {}, "empty": {}},
            compare_with={"like bold": "bold"},
        )
        plain = self.draw("<table><td>1</td></table>")
        bold = self.draw("<table><td><b>1</b></td></table>")
        drawings = {
            "baseline": plain,
            "same": plain,
            "bold": bold,
            "like bold": bold,
            "empty": self.draw(""),
        }
        assert [r.verdict for r in tool.compare(spec, drawings)] == [
            "baseline",
            "SAME",
            "CHANGES",
            "SAME",
            "NOTHING DRAWN",
        ]

    def test_other_chart_types_count_a_picture_as_drawn(self):
        assert tool.Drawing.from_dom(chart("<svg></svg>"), "d3-lines").drawn
        assert not tool.Drawing.from_dom(chart("<div></div>"), "d3-lines").drawn
        assert not tool.Drawing.from_dom("<p>error</p>", "d3-lines").drawn


class TestMain:
    def test_needs_an_embed_chart_for_an_unknown_type(self, tmp_path, capsys):
        path = write_cases(tmp_path, chart_type="d3-lines")
        assert tool.main([str(path)]) == 1
        assert "--embed-chart" in capsys.readouterr().err

    def test_missing_chrome(self, tmp_path, capsys):
        path = write_cases(tmp_path)
        assert tool.main([str(path), "--chrome", str(tmp_path / "no")]) == 1
        assert "Chrome was not found" in capsys.readouterr().err

    @pytest.mark.parametrize(("verdict", "code"), [("SAME", 0), ("NOTHING DRAWN", 1)])
    def test_exit_code_follows_the_results(
        self, tmp_path, capsys, monkeypatch, verdict, code
    ):
        monkeypatch.setattr(tool.Chrome, "find", lambda *a: tool.Chrome("chrome"))
        monkeypatch.setattr(
            tool, "render", lambda *a: [tool.Result("one", verdict, "baseline")]
        )
        assert tool.main([str(write_cases(tmp_path))]) == code
        assert verdict in capsys.readouterr().out


def test_the_examples_in_the_docstrings_pass():
    result = doctest.testmod(tool)
    assert result.attempted > 0
    assert result.failed == 0
