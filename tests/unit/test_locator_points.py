"""Tests for point markers and groups of a locator map."""

import json
import warnings
from unittest.mock import Mock, patch

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper import (
    LocatorMap,
    MarkerGroup,
    MarkerIcon,
    MarkerText,
    PointMarker,
)
from datawrapper.charts.models.point_markers import ICON_PATHS
from tests.utils.roundtrip import build_chart, load_sample, sample_names

SAMPLES = sample_names("locator")


def point(**values: object) -> PointMarker:
    """Make a point in Oslo, with other settings."""
    return PointMarker.model_validate({"longitude": 10.75, "latitude": 59.91, **values})


def test_a_bare_point_writes_only_what_it_needs():
    assert point().to_json() == {
        "type": "point",
        "title": "",
        "coordinates": [10.75, 59.91],
        "visibility": {"enabled": True},
    }


@pytest.mark.parametrize("name", list(ICON_PATHS))
def test_a_named_icon_writes_its_path(name):
    icon = point(icon=name).to_json()["icon"]
    assert icon == {
        "id": name,
        "path": ICON_PATHS[name],
        "width": 1000,
        "height": 700,
        "horiz-adv-x": 1000,
    }


def test_an_unknown_icon_name_needs_a_path():
    with pytest.raises(ValidationError, match="no built-in icon"):
        point(icon="rocket")
    icon = MarkerIcon(id="rocket", path="M0 0h10v10z")
    assert point(icon=icon).to_json()["icon"] == {
        "id": "rocket",
        "path": "M0 0h10v10z",
    }


def test_no_icon_is_said_with_enabled():
    icon = point(icon=MarkerIcon(enabled=False)).to_json()["icon"]

    assert icon["enabled"] is False
    assert icon["id"] == "circle"


@pytest.mark.parametrize(
    ("settings", "name"),
    [
        ({}, "circle"),
        ({"scale": 2}, "circle"),
        ({"enabled": False}, "circle"),
        ({"path": "M0 0h10v10z"}, "custom"),
        ({"path": "M0 0h10v10z", "id": "rocket"}, "rocket"),
    ],
)
def test_a_new_icon_always_has_a_name(settings, name):
    """Datawrapper draws no map at all if one icon has no name."""
    assert point(icon=MarkerIcon(**settings)).to_json()["icon"]["id"] == name


@pytest.mark.parametrize(
    ("saved", "name"),
    [({"enabled": False}, "circle"), ({"path": "M0 0h10v10z", "scale": 2}, "custom")],
)
def test_a_loaded_icon_without_a_name_gets_one_when_saved(saved, name):
    marker = point(icon="circle").to_json() | {"icon": saved}

    icon = PointMarker.read_json(marker).to_json()["icon"]

    assert icon["id"] == name
    assert icon["path"]
    assert saved.items() <= icon.items()


@pytest.mark.parametrize(
    "values",
    [{"longitude": 200, "latitude": 1}, {"longitude": 1, "latitude": 100}, {}],
)
def test_a_new_point_needs_a_real_place(values):
    with pytest.raises(ValidationError):
        PointMarker(**values)


def test_new_points_get_ids_that_are_free():
    chart = LocatorMap(markers=[point(id="m1"), point(), point()])
    sent = json.loads(chart.serialize_data() or "")["markers"]
    assert [marker["id"] for marker in sent] == ["m1", "m2", "m3"]


def test_a_new_map_shows_its_points():
    client = Mock()
    client.create_chart.return_value = {"id": "abc12"}
    chart = LocatorMap(title="t", markers=[point()])
    with patch("datawrapper.charts.base.Datawrapper", return_value=client):
        chart.create(access_token="test-token")
    assert chart.view is not None
    assert (chart.view.longitude, chart.view.latitude) == (10.75, 59.91)


def test_groups_are_read_and_written():
    group = MarkerGroup(id="g", title="Stops")
    chart = LocatorMap(markers=[group, point(group_id="g")])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        sent = json.loads(chart.serialize_data() or "")["markers"]
    assert sent[0]["type"] == "group"
    assert sent[1]["groupId"] == "g"


def test_a_group_that_is_not_there_is_warned_about():
    chart = LocatorMap(markers=[point(group_id="nowhere")])
    with pytest.warns(UserWarning, match="no MarkerGroup"):
        chart.serialize_data()


@pytest.mark.parametrize("name", SAMPLES)
def test_every_saved_point_and_group_is_read(name):
    metadata, text = load_sample("locator", name)
    chart = build_chart(LocatorMap, metadata, text)
    for marker, saved in zip(chart.markers, json.loads(text)["markers"], strict=True):
        if saved["type"] == "point":
            assert isinstance(marker, PointMarker)
            assert marker.longitude == saved["coordinates"][0]
        elif saved["type"] == "group":
            assert isinstance(marker, MarkerGroup)
        assert marker.to_json() == saved


def test_changing_parts_of_a_loaded_point_changes_only_them():
    saved = {
        "type": "point",
        "id": "a",
        "title": "A",
        "coordinates": [1, 2],
        "scale": "1.5",
        "somethingNew": True,
        "text": {"bold": True, "somethingElse": 1},
        "textPosition": None,
    }
    marker = PointMarker.read_json(saved)
    assert marker.to_json() == saved
    marker.longitude = 3
    assert marker.text is not None
    marker.text.bold = False
    assert marker.to_json() == {
        **saved,
        "coordinates": [3, 2],
        "text": {"bold": False, "somethingElse": 1},
    }


def test_a_new_icon_replaces_the_old_one():
    marker = PointMarker.read_json(
        {"type": "point", "coordinates": [1, 2], "icon": {"id": "x", "path": "M0"}}
    )
    marker.icon = "square"
    assert marker.to_json()["icon"]["path"] == ICON_PATHS["square"]
    assert isinstance(marker.icon, MarkerIcon)
    marker.icon.id = "circle"
    assert marker.to_json()["icon"]["path"] == ICON_PATHS["circle"]


def test_a_loaded_point_keeps_a_title():
    marker = PointMarker.read_json(
        {"type": "point", "coordinates": [1, 2], "title": "A"}
    )
    marker.title = None
    assert marker.to_json()["title"] == ""


def test_text_is_written_under_datawrappers_names():
    marker = point(text=MarkerText(font_size=12), color="#000000", offset_x=4)
    sent = marker.to_json()
    assert sent["text"] == {"fontSize": 12}
    assert sent["markerColor"] == "#000000"
    assert sent["offsetX"] == 4


def test_points_from_a_table():
    table = pd.DataFrame(
        {
            "lon": [1.0, 2.0],
            "lat": [3.0, 4.0],
            "name": ["A", None],
            "note": ["<b>a</b>", None],
            "shade": ["#111111", None],
        }
    )
    first, second = PointMarker.from_dataframe(
        table,
        longitude="lon",
        latitude="lat",
        title="name",
        tooltip="note",
        color_column="shade",
        icon="circle",
    )
    assert first.to_json()["tooltip"] == {"enabled": True, "text": "<b>a</b>"}
    assert (first.title, first.color) == ("A", "#111111")
    assert (second.title, second.color, second.tooltip) == (None, None, None)
    assert second.to_json()["icon"]["id"] == "circle"


@pytest.mark.parametrize(
    ("table", "message"),
    [
        (pd.DataFrame({"longitude": [1]}), "no column 'latitude'"),
        (pd.DataFrame({"longitude": [1], "latitude": [None]}), "Row 0"),
    ],
)
def test_a_bad_table_is_refused(table, message):
    with pytest.raises(ValueError, match=message):
        PointMarker.from_dataframe(table)


def test_text_in_an_icon_is_written_the_way_datawrapper_draws_it():
    sent = point(icon="circle", marker_symbol="7").to_json()
    assert sent["markerSymbol"] == "7"
    assert "iconText" not in sent


def test_the_gray_style_the_schema_names_is_refused():
    with pytest.raises(ValidationError):
        LocatorMap.model_validate({"style": "dw-gray"})
