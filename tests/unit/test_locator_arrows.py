"""Tests for the arrow markers of a locator map."""

import json

import pytest
from pydantic import ValidationError

from datawrapper import ArrowCurve, ArrowMarker, ArrowTaper, LocatorMap
from tests.utils.roundtrip import build_chart, load_sample, sample_names

SAMPLES = sample_names("locator")
ENDS = {"tail": (10.7, 59.9), "tip": (10.8, 60.0)}


def arrow(**values: object) -> ArrowMarker:
    """Make an arrow in Oslo, with other settings."""
    return ArrowMarker.model_validate({**ENDS, **values})


def test_a_bare_arrow_writes_only_what_it_needs():
    assert arrow().to_json() == {
        "type": "arrow",
        "title": "",
        "coordinates": {"tail": [10.7, 59.9], "tip": [10.8, 60.0]},
        "visibility": {"enabled": True},
    }


def test_settings_are_written_under_datawrappers_names():
    sent = arrow(
        color="#c71e1d",
        opacity=0.7,
        arrow_type="flow",
        head="triangle",
        gradient=True,
        bidirectional=False,
        line_weight="style2",
        flow_weight=12,
        taper=ArrowTaper(direction="tail", head_strength=1.5, tail_strength=0),
        curve=ArrowCurve(angle=-90, offset=0.4),
    ).to_json()
    assert sent["arrowType"] == "flow"
    assert sent["lineWeight"] == "style2"
    assert sent["flowWeight"] == 12
    assert sent["taper"] == {
        "direction": "tail",
        "headStrength": 1.5,
        "tailStrength": 0,
    }
    assert sent["curve"] == {"angle": -90, "offset": 0.4}


@pytest.mark.parametrize(
    "values",
    [{"tail": (0, 0)}, {"tail": (0, 100), "tip": (1, 1)}, {}],
)
def test_a_new_arrow_needs_two_real_places(values):
    with pytest.raises(ValidationError):
        ArrowMarker(**values)


@pytest.mark.parametrize("name", SAMPLES)
def test_every_saved_arrow_is_read(name):
    metadata, text = load_sample("locator", name)
    chart = build_chart(LocatorMap, metadata, text)
    for marker, saved in zip(chart.markers, json.loads(text)["markers"], strict=True):
        if saved["type"] == "arrow":
            assert isinstance(marker, ArrowMarker)
            assert marker.tail == tuple(saved["coordinates"]["tail"])
            assert marker.to_json() == saved


def test_moving_one_end_of_a_loaded_arrow():
    saved = {
        "type": "arrow",
        "coordinates": {"tail": [0, 0], "tip": [1, 1], "extra": 1},
        "lineWeight": 3,
    }
    marker = ArrowMarker.read_json(saved)
    assert marker.to_json() == saved
    marker.tip = (2, 2)
    assert marker.to_json() == {
        **saved,
        "coordinates": {"tail": [0, 0], "tip": [2.0, 2.0], "extra": 1},
    }
