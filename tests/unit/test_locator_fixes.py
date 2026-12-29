"""Tests for faults found when the locator map classes were reviewed."""

import json
import warnings
from unittest.mock import Mock, patch

import numpy as np
import pytest
from pydantic import ValidationError

from datawrapper import (
    AreaMarker,
    ArrowMarker,
    InsetBoundary,
    LineMarker,
    LocatorInset,
    LocatorKey,
    LocatorKeyItem,
    LocatorMap,
    MapView,
    MarkerIcon,
    MarkerVisibility,
    OtherMarker,
    PointMarker,
    get_chart,
)
from tests.utils.roundtrip import build_chart, load_sample

TOKEN = "test-token"


def loaded(*entries: dict) -> LocatorMap:
    """Load a map that holds the given markers, with a pretend client."""
    metadata, _ = load_sample("locator", "amsterdam-sights")
    text = json.dumps({"markers": list(entries)})
    return build_chart(LocatorMap, metadata, text)


def sent_data(chart: LocatorMap) -> str | None:
    """Save a loaded map and give the marker file sent."""
    client = chart._client
    client.update_chart.reset_mock()
    chart.update()
    return client.update_chart.call_args.kwargs["data"]


def saved_point(marker_id: str = "a") -> dict:
    """A saved point marker."""
    return {"type": "point", "id": marker_id, "title": "t", "coordinates": [1, 2]}


@pytest.mark.parametrize("how", ["combine", "copy", "same object"])
def test_new_duplicates_of_loaded_markers_are_refused(how):
    chart = loaded(saved_point())
    if how == "combine":
        chart.markers += loaded(saved_point()).markers
    elif how == "copy":
        chart.markers.append(chart.markers[0].model_copy(deep=True))
    else:
        chart.markers.append(chart.markers[0])
    with pytest.raises(ValueError, match="Two markers have the id 'a'"):
        chart.update()


def test_duplicates_already_in_the_file_are_left_alone():
    chart = loaded(saved_point(), saved_point())
    assert sent_data(chart) is None
    chart.markers[0].title = "Changed"
    assert [m["id"] for m in json.loads(sent_data(chart))["markers"]] == ["a", "a"]
    chart.markers.append(chart.markers[0].model_copy(deep=True))
    with pytest.raises(ValueError, match="Two markers"):
        chart.update()


@pytest.mark.parametrize("kind", ["point", "sticker"])
def test_a_loaded_marker_with_its_id_cleared_gets_a_name(kind):
    chart = loaded({**saved_point(), "type": kind})
    chart.markers += loaded({**saved_point(), "type": kind}).markers
    chart.markers[1].id = None
    ids = [m["id"] for m in json.loads(sent_data(chart))["markers"]]
    assert ids == ["a", "m1"]


def test_a_marker_saved_without_an_id_is_not_given_one():
    chart = loaded({"type": "point", "coordinates": [1, 2]})
    assert sent_data(chart) is None


def test_a_view_is_made_around_longitudes_that_went_round_the_world():
    view = MapView.around([(-346.0, 1.0), (16.0, 1.0)])
    assert view is not None
    assert view.longitude == 15.0

    metadata, text = load_sample("locator", "circles")
    chart = build_chart(LocatorMap, metadata, text)
    places = [p for marker in chart.markers for p in marker.positions()]
    assert min(p[0] for p in places) < -180
    around = MapView.around(places)
    assert around is not None
    assert -180 <= around.longitude <= 180


def test_from_geojson_takes_tuples():
    ring = (((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 0.0)),)
    area = AreaMarker.from_geojson({"type": "Polygon", "coordinates": ring})
    assert area.feature["geometry"]["coordinates"] == [
        [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 0.0]]
    ]


@pytest.mark.parametrize("number", [np.float32, np.float64, np.int64])
def test_numpy_numbers_are_places(number):
    start, end = (number(1), number(2)), (number(3), number(4))
    line = LineMarker(coordinates=[start, end])
    assert json.dumps(line.feature["geometry"]["coordinates"])
    assert line.positions() == [(1, 2), (3, 4)]
    assert ArrowMarker(tail=start, tip=end).tip == (3.0, 4.0)
    point = PointMarker(longitude=number(1), latitude=number(2))
    assert point.to_json()["coordinates"] == [1, 2]


@pytest.mark.parametrize("as_rows", [True, False])
def test_numpy_arrays_are_places(as_rows):
    array = np.array([[0, 0], [1, 0], [1, 1], [0, 0]])
    places = list(array) if as_rows else array
    ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
    area = AreaMarker(coordinates=places)
    assert area.feature["geometry"]["coordinates"] == [ring]
    line = LineMarker(coordinates=places)
    assert line.feature["geometry"]["coordinates"] == ring
    assert ArrowMarker(tail=array[0], tip=array[1]).tip == (1.0, 0.0)


@pytest.mark.parametrize(
    ("marker", "field", "value"),
    [
        (LineMarker(coordinates=[(1, 2), (3, 4)]), "coordinates", [(0, 0)]),
        (LineMarker(coordinates=[(1, 2), (3, 4)]), "feature", None),
        (ArrowMarker(tail=(0, 0), tip=(1, 1)), "tail", None),
        (ArrowMarker.read_json({"coordinates": {"tip": [1, 2]}}), "tip", None),
        (PointMarker(longitude=1, latitude=2), "latitude", None),
        (PointMarker.read_json(saved_point()), "latitude", None),
        (LocatorKeyItem(type="line"), "type", None),
    ],
)
def test_a_refused_value_leaves_the_old_one(marker, field, value):
    before, saved = getattr(marker, field), marker.to_json()
    with pytest.raises(ValueError):
        setattr(marker, field, value)
    assert getattr(marker, field) == before
    assert marker.to_json() == saved


def test_other_marker_settings_can_be_cleared():
    chart = loaded(
        {
            "type": "sticker",
            "id": "a",
            "title": "t",
            "locked": True,
            "visibility": {"enabled": False},
        }
    )
    marker = chart.markers[0]
    marker.title = marker.locked = marker.visibility = None
    assert json.loads(sent_data(chart))["markers"] == [{"type": "sticker", "id": "a"}]


def test_other_marker_keeps_the_id_it_is_given():
    chart = LocatorMap(markers=[OtherMarker(settings={"type": "x", "id": "mine"})])
    assert json.loads(chart.serialize_data())["markers"][0]["id"] == "mine"


def test_an_icon_is_not_renamed_to_a_shape_it_does_not_have():
    icon = MarkerIcon(id="circle")
    path = icon.path
    with pytest.raises(ValueError, match="no built-in icon 'tent'"):
        icon.id = "tent"
    assert (icon.id, icon.path) == ("circle", path)


def test_impossible_saved_sizes_do_not_stop_a_map_loading():
    metadata = {
        "type": "locator-map",
        "title": "t",
        "metadata": {
            "visualize": {
                "defaultMapSize": -1,
                "miniMap": {"size": -1, "offsetX": -2, "offsetY": -3},
                "key": {"columnWidth": -4},
            }
        },
    }
    client = Mock()
    client._CHARTS_URL = "https://api.datawrapper.de/v3/charts"
    client.get.return_value = metadata
    client._get_chart.return_value = metadata
    client._get_text.return_value = '{"markers": []}'
    with (
        patch("datawrapper.Datawrapper", return_value=client),
        patch("datawrapper.charts.base.Datawrapper", return_value=client),
    ):
        chart = get_chart("abc12", access_token=TOKEN)
    assert chart.default_map_size is None
    assert chart.inset.size is chart.inset.offset_x is chart.inset.offset_y is None
    assert chart.key.column_width is None
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["defaultMapSize"] == -1
    assert visualize["miniMap"]["size"] == -1
    assert visualize["key"]["columnWidth"] == -4


@pytest.mark.parametrize("text", ["not json", '{"markers": 1}'])
def test_an_unreadable_marker_file_warns_and_can_be_emptied(text):
    metadata, _ = load_sample("locator", "amsterdam-sights")
    with pytest.warns(UserWarning, match="could not be read"):
        chart = build_chart(LocatorMap, metadata, text)
    assert sent_data(chart) is None
    chart.markers += []
    assert sent_data(chart) is None
    chart.markers = []
    assert json.loads(sent_data(chart)) == {"markers": []}
    assert sent_data(chart) is None


def test_settings_of_a_point_and_a_key_survive_a_save():
    """Made up values for settings no sample map has."""
    item = {
        "id": "k",
        "type": "area",
        "text": "Area",
        "markerColor": "#ffffff",
        "markerPattern": "diagonal-down",
        "stroke": "#005800",
        "strokeDasharray": "1,2.2",
        "fillOpacity": 0.5,
        "highlight": False,
    }
    key = LocatorKey.read({"items": [item]})
    assert key.items is not None
    assert (key.items[0].pattern, key.items[0].fill_opacity) == ("diagonal-down", 0.5)
    section: dict = {}
    key.write(section)
    assert section["items"] == [item]

    point = {
        **saved_point(),
        "markerColor": "#727272",
        "visibility": {"enabled": True, "viewport": "mobile"},
    }
    marker = loaded(point).markers[0]
    assert marker.visibility == MarkerVisibility.read_json(point["visibility"])
    assert marker.to_json() == point

    inset = LocatorInset.read(
        {"label": "Somewhere", "bounds": {"name": "A", "children": "2,3"}}
    )
    assert inset.label == "Somewhere"
    assert inset.bounds == InsetBoundary.read_json({"name": "A", "children": "2,3"})


def test_a_cleared_id_on_a_new_unknown_marker_is_not_restored():
    marker = OtherMarker(settings={"type": "x", "id": "a"})
    twin = marker.model_copy(deep=True)
    twin.id = None
    assert twin.id is None

    chart = LocatorMap(title="t", markers=[marker, twin])
    saved = json.loads(chart.serialize_data())["markers"]

    assert saved[0]["id"] == "a"
    assert saved[1]["id"] != "a"


HONG_KONG, PACIFIC = (114.0, 22.0), (200.0, 10.0)


def test_an_arrow_can_cross_180_degrees():
    arrow = ArrowMarker(tail=HONG_KONG, tip=PACIFIC)
    assert arrow.to_json()["coordinates"]["tip"] == [200.0, 10.0]


def test_a_line_can_cross_180_degrees():
    line = LineMarker(coordinates=[HONG_KONG, PACIFIC])
    assert line.positions() == [HONG_KONG, PACIFIC]


@pytest.mark.parametrize("longitude", [-361, 361, 1_000_000])
def test_a_longitude_more_than_once_around_the_world_is_refused(longitude):
    with pytest.raises(ValidationError, match="A longitude is from"):
        ArrowMarker(tail=HONG_KONG, tip=(longitude, 10.0))


def test_a_view_keeps_a_shape_across_180_degrees_together():
    view = MapView.around([(170.0, 0.0), (200.0, 10.0)])
    assert view is not None and view.fit is not None
    assert view.longitude == -175.0
    assert view.fit["left"] == [167.0, 5.0]
    assert view.fit["right"] == [203.0, 5.0]


SQUARE = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}


def test_an_inset_with_no_shape_is_warned_about():
    chart = LocatorMap(inset=LocatorInset(enabled=True, kind="boundary"))
    with pytest.warns(UserWarning, match="was not given its shape"):
        chart.serialize_data()


@pytest.mark.parametrize(
    "inset",
    [
        LocatorInset(outline=SQUARE),
        LocatorInset(enabled=True, kind="globe"),
        LocatorInset(enabled=False, kind="boundary"),
    ],
)
def test_other_insets_are_not_warned_about(inset):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert LocatorMap(inset=inset).serialize_data() == '{"markers":[]}'


def test_a_loaded_inset_is_not_warned_about():
    """Its shape was saved by Datawrapper's editor."""
    metadata, text = load_sample("locator", "camp-fire")
    chart = build_chart(LocatorMap, metadata, text)
    chart.markers[0].title = "Changed"
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert '"Changed"' in str(chart.serialize_data())
