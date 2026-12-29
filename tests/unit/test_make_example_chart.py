"""Offline tests for scripts/make_example_chart.py (a fake Datawrapper, no network).

The page's own example code runs for real against the library's chart classes. Only
the web layer is replaced by a pretend Datawrapper.
"""

import struct
from pathlib import Path

import pytest

import datawrapper.__main__ as client_module
from tests.unit.live_fakes import (
    FakeRequests,
    FakeTransport,
    make_example_chart,
)

REPO = Path(__file__).parent.parent.parent

PAGE = """# BarChart

## A simple example

Three bars.

```python
import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Tiny bars",
    data=pd.DataFrame({"Name": ["a", "b"], "Value": [1, 2]}),
)
chart.create()
```

## The data

```python
import nothing_real
```
"""


def picture(height: int, width: int = 1400) -> bytes:
    """Write the start of a PNG file, which is where its size is stored.

    Args:
        height: The picture's height in pixels.
        width: The picture's width in pixels. 1400 is what the real service sends
            for a chart 700 wide, because it zooms 2 times.

    Returns:
        The bytes.

    Example:
        >>> picture(400)[:4]
        b'\x89PNG'
    """
    header = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    return header + struct.pack(">II", width, height)


@pytest.fixture
def checkout(tmp_path):
    folder = tmp_path / "checkout" / "docs" / "user-guide" / "charts"
    folder.mkdir(parents=True)
    (folder / "tiny-bars.md").write_text(PAGE)
    return tmp_path / "checkout"


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-token")
    transport = FakeTransport(picture=lambda vis, axes: picture(800))
    monkeypatch.setattr(client_module, "r", FakeRequests(transport))
    return transport


def run(checkout, tmp_path, fake, *extra):
    return make_example_chart.main(
        [
            "tiny-bars",
            "--checkout",
            str(checkout),
            "--png-dir",
            str(tmp_path / "pngs"),
            "--yes",
            *extra,
        ],
        transport=fake,
    )


class TestSimpleExample:
    def test_makes_publishes_and_keeps_one_chart(
        self, checkout, tmp_path, fake, capsys
    ):
        assert run(checkout, tmp_path, fake) == 0
        out = capsys.readouterr().out
        assert "ID c0001" in out
        assert "URL https://datawrapper.dwcdn.net/c0001/" in out
        assert f"PNG {tmp_path / 'pngs' / 'tiny-bars.png'}" in out
        assert "EMBED <iframe" in out
        assert "<script>" in out
        assert fake.titles["c0001"] == "Tiny bars"
        assert "c0001" in fake.charts  # it stays in the account
        assert "c0001" in fake.published
        assert (tmp_path / "pngs" / "tiny-bars.png").read_bytes()

    def test_reuse_id_updates_the_chart_and_makes_no_new_one(
        self, checkout, tmp_path, fake, capsys
    ):
        run(checkout, tmp_path, fake)
        before = fake.count("POST")
        creates = sum(1 for m, p in fake.calls if (m, p) == ("POST", "/charts"))
        assert run(checkout, tmp_path, fake, "--reuse-id", "c0001") == 0
        after_creates = sum(1 for m, p in fake.calls if (m, p) == ("POST", "/charts"))
        assert after_creates == creates == 1
        assert fake.count("POST") > before  # publish again
        assert list(fake.charts) == ["c0001"]

    def test_reuse_id_clears_the_settings_the_chart_had_before(
        self, checkout, tmp_path, fake
    ):
        run(checkout, tmp_path, fake)
        fresh = dict(fake.charts["c0001"]["visualize"])
        fake.charts["c0001"]["visualize"]["mapView"] = "crop"
        fake.charts["c0001"]["axes"]["old"] = "Gone"
        assert run(checkout, tmp_path, fake, "--reuse-id", "c0001") == 0
        after = fake.charts["c0001"]
        # Datawrapper drops a setting that is sent as null.
        assert after["visualize"] == {**fresh, "mapView": None}
        assert after["axes"]["old"] is None
        assert (tmp_path / "pngs" / "backups" / "c0001.json").exists()

    def test_reuse_id_saves_a_map_key_column_as_text_like_a_new_map(
        self, checkout, tmp_path, fake
    ):
        page = checkout / "docs" / "user-guide" / "charts" / "tiny-map.md"
        page.write_text(
            """## A simple example

```python
import pandas as pd
import datawrapper as dw

chart = dw.ChoroplethMap(
    title="Tiny map",
    data=pd.DataFrame({"FIPS": [19001], "Rate": [1]}),
    basemap="iowa-counties",
    key_column="FIPS",
    value_column="Rate",
)
chart.create()
```
"""
        )
        options = ["--checkout", str(checkout), "--png-dir", str(tmp_path), "--yes"]
        for extra in ([], ["--reuse-id", "c0001"]):
            code = make_example_chart.main(
                ["tiny-map", *options, *extra], transport=fake
            )
            assert code == 0
            formats = fake.charts["c0001"]["data"].pop("column-format")
            assert formats["FIPS"] == {"type": "text"}

    def test_the_token_is_never_printed(self, checkout, tmp_path, fake, capsys):
        run(checkout, tmp_path, fake)
        captured = capsys.readouterr()
        assert "test-token" not in captured.out + captured.err


class TestHeightLimit:
    def test_a_chart_at_the_limit_passes(self, checkout, tmp_path, fake, capsys):
        limit = make_example_chart.MAX_HEIGHT
        fake.picture = lambda vis, axes: picture(limit * 2)
        assert run(checkout, tmp_path, fake) == 0
        assert "pixels tall" not in capsys.readouterr().out

    def test_a_chart_just_over_the_limit_fails(self, checkout, tmp_path, fake, capsys):
        limit = make_example_chart.MAX_HEIGHT
        fake.picture = lambda vis, axes: picture(limit * 2 + 2)
        assert run(checkout, tmp_path, fake) == 1
        out = capsys.readouterr().out
        assert "ID c0001" in out  # the result is still printed
        assert "601 pixels tall" in out
        assert "limit is 600" in out
        assert "per_page" in out
        assert out.index("ID c0001") < out.index("601 pixels tall")


class TestRefusals:
    def test_help_needs_no_token_and_no_network(self, monkeypatch, capsys):
        monkeypatch.delenv("DATAWRAPPER_ACCESS_TOKEN", raising=False)
        with pytest.raises(SystemExit) as stop:
            make_example_chart.main(["--help"])
        assert stop.value.code == 0
        assert "--reuse-id" in capsys.readouterr().out

    def test_a_bad_option_is_refused_before_any_request(self, fake):
        with pytest.raises(SystemExit) as stop:
            make_example_chart.main(["tiny-bars", "--surprise"], transport=fake)
        assert stop.value.code == 2
        assert fake.calls == []

    def test_an_unknown_page_makes_no_request(self, checkout, tmp_path, fake, capsys):
        code = make_example_chart.main(
            ["no-such-page", "--checkout", str(checkout), "--yes"], transport=fake
        )
        assert code == 1
        assert "no-such-page" in capsys.readouterr().out
        assert fake.calls == []

    def test_out_of_credits_stops_with_exit_code_2(
        self, checkout, tmp_path, fake, capsys
    ):
        fake.credits_left = 0
        assert run(checkout, tmp_path, fake) == 2
        assert "Insufficient API credits" in capsys.readouterr().out
        assert fake.count("POST") == 1  # nothing was retried


class TestPageHandling:
    def test_the_repository_pages_all_have_a_simple_example(self):
        pages = sorted((REPO / make_example_chart.CHARTS_FOLDER).glob("*.md"))
        assert pages
        for page in pages:
            code = make_example_chart.extract_example(
                page.read_text(), make_example_chart.SIMPLE
            )
            assert code.count("chart.create()") == 1, page.name

    def test_prepare_code_wants_exactly_one_create_call(self):
        with pytest.raises(make_example_chart.ExampleError, match="exactly once"):
            make_example_chart.prepare_code("x = 1", reuse_id=None)

    def test_page_names_with_md_are_accepted(self, checkout):
        found = make_example_chart.page_path(checkout, "tiny-bars.md")
        assert found.name == "tiny-bars.md"
