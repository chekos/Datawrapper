"""Tests for the area and line markers of a locator map."""

import json

import pytest
from pydantic import ValidationError

from datawrapper import AreaMarker, LineMarker, LocatorMap
from tests.utils.roundtrip import build_chart, load_sample, sample_names

SAMPLES = sample_names("locator")
RING = [(0, 0), (1, 0), (1, 1), (0, 0)]
LINE = [(10.7, 59.9), (10.8, 60.0)]


def test_a_bare_area_writes_only_what_it_needs():
    assert AreaMarker(coordinates=RING).to_json() == {
        "type": "area",
        "title": "",
        "feature": {
            "type": "Feature",
            "properties": {},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]],
            },
        },
        "visibility": {"enabled": True},
    }


def test_rings_make_holes():
    hole = [(0.5, 0.2), (0.8, 0.2), (0.8, 0.4), (0.5, 0.2)]
    marker = AreaMarker(coordinates=[RING, hole])
    assert marker.feature is not None
    assert len(marker.feature["geometry"]["coordinates"]) == 2


def test_area_settings_are_written_under_datawrappers_names():
    sent = AreaMarker(
        coordinates=RING,
        fill="#000000",
        fill_opacity=0.5,
        stroke_width=2,
        stroke_dasharray="1,2",
        pattern="diagonal-up",
        pattern_line_gap=4,
        show_fill=False,
    ).to_json()
    assert sent["properties"] == {
        "fill": "#000000",
        "fill-opacity": 0.5,
        "stroke-width": 2,
        "stroke-dasharray": "1,2",
        "pattern": "diagonal-up",
        "pattern-line-gap": 4,
    }
    assert sent["fill"] is False


def test_line_settings_are_written_under_datawrappers_names():
    sent = LineMarker(
        coordinates=LINE, color="#c71e1d", width=3, opacity=0.5, dasharray="none"
    ).to_json()
    assert sent["properties"] == {
        "stroke": "#c71e1d",
        "stroke-width": 3,
        "stroke-opacity": 0.5,
        "stroke-dasharray": "none",
    }
    assert sent["feature"]["geometry"]["type"] == "LineString"


@pytest.mark.parametrize(
    "geometry",
    [
        {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
        {"type": "MultiPolygon", "coordinates": [[[[0, 0], [1, 0], [1, 1], [0, 0]]]]},
    ],
)
def test_geojson_is_wrapped_in_a_feature(geometry):
    assert AreaMarker.from_geojson(geometry).feature == {
        "type": "Feature",
        "properties": {},
        "geometry": geometry,
    }
    collection = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "geometry": geometry}],
    }
    assert AreaMarker.from_geojson(collection).feature == collection


@pytest.mark.parametrize(
    ("cls", "values", "message"),
    [
        (AreaMarker, {}, "needs `coordinates`"),
        (AreaMarker, {"coordinates": RING[:3]}, "at least 4"),
        (AreaMarker, {"coordinates": [(0, 0), (1, 0), (1, 1), (0, 1)]}, "end at"),
        (LineMarker, {"coordinates": [(0, 0)]}, "at least 2"),
        (LineMarker, {"coordinates": [(59.9, 100), (0, 0)]}, "latitude"),
        (LineMarker, {"feature": {"type": "Point", "coordinates": [0, 0]}}, "draws a"),
        (LineMarker, {"feature": {"type": "FeatureCollection"}}, "at least one"),
        (LineMarker, {"coordinates": LINE, "dasharray": "5,5"}, "dasharray"),
    ],
)
def test_a_bad_shape_is_refused(cls, values, message):
    with pytest.raises(ValidationError, match=message):
        cls(**values)


def test_places_of_a_shape():
    assert LineMarker(coordinates=LINE).positions() == LINE


def test_a_copy_with_the_same_id_is_refused():
    chart = LocatorMap(
        markers=[
            LineMarker(id="a", coordinates=LINE),
            LineMarker(id="a", coordinates=LINE),
        ]
    )
    with pytest.raises(ValueError, match="Two markers"):
        chart.serialize_data()


@pytest.mark.parametrize("name", SAMPLES)
def test_every_saved_shape_is_read(name):
    metadata, text = load_sample("locator", name)
    chart = build_chart(LocatorMap, metadata, text)
    for marker, saved in zip(chart.markers, json.loads(text)["markers"], strict=True):
        if saved["type"] in ("area", "line"):
            assert isinstance(
                marker, AreaMarker if saved["type"] == "area" else LineMarker
            )
            assert marker.to_json() == saved


def test_changing_a_loaded_shape_changes_only_that():
    saved = {
        "type": "line",
        "id": "a",
        "feature": {"type": "FeatureCollection", "features": []},
        "properties": {"stroke-dasharray": "100000", "stroke-width": "2", "x": 1},
    }
    marker = LineMarker.read_json(saved)
    assert marker.to_json() == saved
    marker.color = "#000000"
    assert marker.to_json()["properties"] == {
        **saved["properties"],
        "stroke": "#000000",
    }
    marker.coordinates = LINE
    assert marker.to_json()["feature"]["geometry"]["type"] == "LineString"
