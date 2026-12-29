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

## A detailed example

```python
import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Detailed bars",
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

    def test_the_detailed_example_has_no_limit(self, checkout, tmp_path, fake):
        heights = iter([800, 5000])
        fake.picture = lambda vis, axes: picture(next(heights))
        assert run(checkout, tmp_path, fake, "--detailed") == 0


class TestDetailedExample:
    def test_follows_a_gallery_example_directive_to_its_file(
        self, checkout, tmp_path, fake
    ):
        page = checkout / "docs" / "user-guide" / "charts" / "tiny-bars.md"
        page.write_text(
            PAGE.split("## A detailed example")[0]
            + "## A detailed example\n\nProse.\n\n```{gallery-example} bar/tiny\n```\n"
        )
        example = checkout / "docs" / "gallery" / "examples" / "bar" / "tiny.py"
        example.parent.mkdir(parents=True)
        example.write_text(
            '''"""Tiny gallery bars"""

import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Bars from the file",
    data=pd.DataFrame({"Name": ["a"], "Value": [1]}),
)
chart.create()
'''
        )

        assert run(checkout, tmp_path, fake, "--detailed") == 0
        assert fake.titles["c0002"] == "Bars from the file (safe to delete)"

    def test_a_directive_naming_no_file_makes_no_request(
        self, checkout, tmp_path, fake, capsys
    ):
        page = checkout / "docs" / "user-guide" / "charts" / "tiny-bars.md"
        page.write_text(
            PAGE.split("## A detailed example")[0]
            + "## A detailed example\n\n```{gallery-example} bar/nope\n```\n"
        )

        assert run(checkout, tmp_path, fake, "--detailed") == 1
        assert "no gallery example bar/nope" in capsys.readouterr().out
        assert fake.calls == []

    def test_draws_a_throwaway_and_deletes_it(self, checkout, tmp_path, fake, capsys):
        assert run(checkout, tmp_path, fake, "--detailed") == 0
        out = capsys.readouterr().out
        assert (tmp_path / "pngs" / "tiny-bars-detailed.png").exists()
        # c0001 is the kept simple chart; c0002 is the throwaway.
        assert fake.titles["c0002"] == "Detailed bars (safe to delete)"
        assert list(fake.charts) == ["c0001"]
        assert "ID c0002" in out
        assert "Throwaway" in out

    def test_throwaway_is_deleted_even_when_the_picture_fails(
        self, checkout, tmp_path, fake, capsys
    ):
        calls = []

        def second_picture_fails(vis, axes):
            calls.append(1)
            if len(calls) > 1:
                raise RuntimeError("no picture today")
            return picture(800)

        fake.picture = second_picture_fails
        code = run(checkout, tmp_path, fake, "--detailed")
        assert code == 1
        assert "c0002" in fake.titles  # the throwaway was made
        assert list(fake.charts) == ["c0001"]  # and deleted again


class TestRefusals:
    def test_help_needs_no_token_and_no_network(self, monkeypatch, capsys):
        monkeypatch.delenv("DATAWRAPPER_ACCESS_TOKEN", raising=False)
        with pytest.raises(SystemExit) as stop:
            make_example_chart.main(["--help"])
        assert stop.value.code == 0
        assert "--detailed" in capsys.readouterr().out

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

    def test_a_page_without_a_detailed_example_makes_no_request(
        self, checkout, tmp_path, fake, capsys
    ):
        page = checkout / "docs/user-guide/charts/tiny-bars.md"
        page.write_text(PAGE.split("## A detailed example")[0])
        assert run(checkout, tmp_path, fake, "--detailed") == 1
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
            make_example_chart.prepare_code("x = 1", reuse_id=None, throwaway=False)

    def test_page_names_with_md_are_accepted(self, checkout):
        found = make_example_chart.page_path(checkout, "tiny-bars.md")
        assert found.name == "tiny-bars.md"
