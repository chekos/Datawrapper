"""Offline tests for scripts/publish_gallery.py, using the pretend Datawrapper."""

import json
from unittest.mock import Mock

import pytest
import requests

import datawrapper as dw
import datawrapper.__main__ as client_module
from datawrapper.exceptions import FailedRequestError
from tests.unit.live_fakes import FakeRequests, FakeTransport, publish_gallery

gallery = publish_gallery.gallery

EXAMPLE = '''"""Tiny bars

Two bars.

Original: https://datawrapper.dwcdn.net/abc12/
Shows: custom colors
"""

import pandas as pd
import datawrapper as dw

chart = dw.BarChart(
    title="Tiny bars",
    data=pd.DataFrame({"Name": ["A", "B"], "Value": [1, 2]}),
    base_color="#336699",
)
chart.create()
'''


def pretend_datawrapper(monkeypatch, transport):
    """Send the tool's requests to the fake, but run the example itself as in real life."""
    run_for_real = gallery.run_example

    def run_example(example):
        with monkeypatch.context() as patch:
            patch.setattr(client_module, "r", requests)
            return run_for_real(example)

    monkeypatch.setattr(gallery, "run_example", run_example)
    monkeypatch.setattr(client_module, "r", FakeRequests(transport))


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-token")
    transport = FakeTransport(picture=lambda vis, axes: b"\x89PNG fake picture")
    pretend_datawrapper(monkeypatch, transport)
    return transport


@pytest.fixture
def folder(monkeypatch, tmp_path):
    """A gallery with one example and no live charts."""
    (tmp_path / "examples" / "bar").mkdir(parents=True)
    (tmp_path / "examples" / "bar" / "tiny.py").write_text(EXAMPLE)
    (tmp_path / "published.json").write_text("{}")
    read = gallery.load_published
    monkeypatch.setattr(gallery, "EXAMPLES", tmp_path / "examples")
    monkeypatch.setattr(gallery, "THUMBNAILS", tmp_path / "thumbnails")
    monkeypatch.setattr(gallery, "PUBLISHED", tmp_path / "published.json")
    monkeypatch.setattr(
        gallery, "load_published", lambda: read(tmp_path / "published.json")
    )
    return tmp_path


def run(folder, fake, *extra):
    return publish_gallery.main(
        ["bar/tiny", "--yes", "--backup-dir", str(folder / "backups"), *extra],
        transport=fake,
    )


def published(folder):
    return json.loads((folder / "published.json").read_text())


def creates(fake):
    return sum(1 for call in fake.calls if call == ("POST", "/charts"))


def test_an_example_without_a_live_chart_needs_new(folder, fake, capsys):
    assert run(folder, fake) == 1
    assert "No live chart yet: bar/tiny. Add --new" in capsys.readouterr().out
    assert fake.calls == []


def test_new_makes_one_chart_and_records_it(folder, fake):
    assert run(folder, fake, "--new") == 0
    assert creates(fake) == 1
    chart = gallery.run_example(gallery.load_example(gallery.EXAMPLES / "bar/tiny.py"))
    assert published(folder) == {
        "bar/tiny": {
            "id": "c0001",
            "version": 1,
            "fingerprint": gallery.fingerprint(chart),
            "out_of_date": False,
        }
    }
    assert "c0001" in fake.charts  # it stays in the account
    thumbnail = folder / "thumbnails" / "bar" / "tiny.png"
    assert thumbnail.read_bytes() == b"\x89PNG fake picture"


def test_running_twice_updates_the_same_chart(folder, fake):
    run(folder, fake, "--new")
    assert run(folder, fake, "--new") == 0
    assert creates(fake) == 1
    assert published(folder)["bar/tiny"]["id"] == "c0001"
    assert published(folder)["bar/tiny"]["version"] == 2


def test_settings_the_example_no_longer_has_are_cleared(folder, fake):
    run(folder, fake, "--new")
    fake.charts["c0001"]["visualize"]["left-over"] = "from an older version"
    assert run(folder, fake) == 0
    assert fake.charts["c0001"]["visualize"]["left-over"] is None
    assert fake.charts["c0001"]["visualize"]["base-color"] == "#336699"


def test_updating_a_table_keeps_the_settings_the_example_has(folder, fake):
    table = EXAMPLE.replace("BarChart", "TableChart").replace(
        '    base_color="#336699",\n', "    markdown=True,\n    striped=True,\n"
    )
    (folder / "examples" / "bar" / "tiny.py").write_text(table)
    run(folder, fake, "--new")
    first = dict(fake.charts["c0001"]["visualize"])
    fake.charts["c0001"]["visualize"]["left-over"] = "from an older version"
    assert run(folder, fake) == 0
    assert first["markdown"] is True
    assert fake.charts["c0001"]["visualize"] == first | {"left-over": None}


@pytest.mark.parametrize(
    "edits",
    [
        [{"row": 1, "column": 0, "value": "C"}],
        {"abc": {"row": 1, "column": 0, "value": "C"}},
    ],
    ids=["list", "by id"],
)
def test_cell_edits_the_example_no_longer_has_are_cleared(folder, fake, edits):
    run(folder, fake, "--new")
    fake.charts["c0001"]["data"]["changes"] = edits
    assert run(folder, fake) == 0
    assert fake.charts["c0001"]["data"]["changes"] is None


def test_custom_values_the_example_no_longer_has_are_cleared(folder, fake):
    run(folder, fake, "--new")
    fake.charts["c0001"]["custom"] = {"left-over": True}
    assert run(folder, fake) == 0
    assert fake.charts["c0001"]["custom"] == {"left-over": None}


def test_a_new_chart_is_recorded_even_if_its_thumbnail_fails(folder, fake, monkeypatch):
    def no_picture(self, **options):
        response = requests.Response()
        response.status_code = 500
        raise FailedRequestError(response)

    with monkeypatch.context() as patch:
        patch.setattr(publish_gallery.BaseChart, "export_png", no_picture)
        assert run(folder, fake, "--new") == 1
    assert published(folder)["bar/tiny"] == {
        "id": "c0001",
        "version": 0,
        "fingerprint": None,
        "out_of_date": True,
    }

    # Trying again finishes the same chart instead of making a second one.
    assert run(folder, fake, "--new") == 0
    assert creates(fake) == 1
    assert published(folder)["bar/tiny"]["id"] == "c0001"
    assert published(folder)["bar/tiny"]["out_of_date"] is False


def test_the_old_chart_is_saved_before_it_is_changed(folder, fake):
    run(folder, fake, "--new")
    fake.titles["c0001"] = "What it said before"
    assert run(folder, fake) == 0
    before = json.loads((folder / "backups" / "c0001.json").read_text())
    assert before["title"] == "What it said before"
    assert (folder / "backups" / "c0001.csv").read_text().startswith("Name,Value")
    assert fake.titles["c0001"] == "Tiny bars"


def test_updating_a_locator_map_sends_the_shape_of_its_inset(monkeypatch):
    """The shape is a file of its own, which the settings do not carry."""
    ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
    shape = {"type": "Polygon", "coordinates": [ring]}
    chart = dw.LocatorMap(inset=dw.LocatorInset(outline=shape))
    client = Mock()
    monkeypatch.setattr(chart, "_client", client)
    sent = []
    monkeypatch.setattr(
        dw.LocatorMap, "_upload_outline", lambda self, *to: sent.append(to)
    )

    publish_gallery.replace_chart(chart, "abc12", {})

    assert sent == [(client, "abc12")]


def test_running_out_of_credits_stops_with_2(folder, monkeypatch, capsys):
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-token")
    broke = FakeTransport(credits_left=0)
    pretend_datawrapper(monkeypatch, broke)
    assert run(folder, broke, "--new") == 2
    assert published(folder) == {}
    captured = capsys.readouterr()
    assert "test-token" not in captured.out + captured.err


def test_with_no_names_only_out_of_date_charts_are_chosen(folder):
    entry = {"id": "c0001", "version": 1, "fingerprint": None, "out_of_date": True}
    path = folder / "published.json"
    path.write_text(json.dumps({"bar/tiny": entry}))
    assert [e.key for e in publish_gallery.choose([], allow_new=False)] == ["bar/tiny"]
    path.write_text(json.dumps({"bar/tiny": {**entry, "out_of_date": False}}))
    assert publish_gallery.choose([], allow_new=False) == []
