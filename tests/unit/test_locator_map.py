"""Tests for LocatorMap: the view, the look and the marker file."""

import json
from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError

from datawrapper import LocatorMap, MapLayers, MapView, OtherMarker, get_chart
from datawrapper.charts.registry import CHART_CLASSES
from tests.utils.roundtrip import build_chart, load_sample, sample_names

SAMPLES = sample_names("locator")
TOKEN = "test-token"


def loaded(name: str) -> tuple[LocatorMap, Mock, str]:
    """Load a sample with a pretend client, which records what is sent."""
    metadata, text = load_sample("locator", name)
    chart = build_chart(LocatorMap, metadata, text)
    return chart, chart._client, text


def update(chart: LocatorMap, client: Mock) -> tuple[dict, str | None]:
    """Save a loaded map and give the settings and marker file sent."""
    client.update_chart.reset_mock()
    chart.update()
    sent = client.update_chart.call_args.kwargs
    return sent["metadata"], sent["data"]


def test_there_are_eleven_samples():
    assert len(SAMPLES) == 11
    assert CHART_CLASSES["locator-map"] is LocatorMap


@pytest.mark.parametrize("name", SAMPLES)
def test_saving_an_unchanged_map_sends_no_markers(name):
    chart, client, text = loaded(name)
    assert [m.to_json() for m in chart.markers] == json.loads(text)["markers"]
    assert chart.serialize_data() == text
    chart.title = "A new title"
    metadata, data = update(chart, client)
    assert data is None
    metadata_before, _ = load_sample("locator", name)
    before = metadata_before["metadata"]["visualize"]
    for key, value in before.items():
        if key != "sharing":
            assert metadata["visualize"][key] == value, key
    added = set(metadata["visualize"]) - set(before)
    assert added <= {"dark-mode-invert", "sharing"}


def test_changing_one_marker_leaves_the_others_alone():
    chart, client, text = loaded("mount-yotei")
    chart.markers[0].title = "Changed"
    _, data = update(chart, client)
    expected = json.loads(text)["markers"]
    expected[0]["title"] = "Changed"
    assert json.loads(data)["markers"] == expected
    # Saved now, so it is not sent again.
    assert update(chart, client)[1] is None


def test_removing_one_marker_and_then_all():
    chart, client, text = loaded("amsterdam-sights")
    del chart.markers[0]
    _, data = update(chart, client)
    assert json.loads(data)["markers"] == json.loads(text)["markers"][1:]
    chart.markers = []
    assert json.loads(update(chart, client)[1]) == {"markers": []}


def test_a_new_zoom_removes_fit():
    chart, client, _ = loaded("mount-yotei")
    assert chart.view is not None
    chart.view.fit = {"top": [13, 52.5]}
    chart.view.zoom = 3
    metadata, _ = update(chart, client)
    assert metadata["visualize"]["view"]["zoom"] == 3
    assert metadata["visualize"]["view"].get("fit") is None


def test_a_loaded_fit_is_sent_as_null_when_the_middle_moves():
    chart, client, _ = loaded("mount-yotei")
    assert chart.view is not None
    assert chart.view.fit is not None
    chart.view.longitude = 13.0
    metadata, _ = update(chart, client)
    assert metadata["visualize"]["view"]["fit"] is None


def test_a_new_map_uploads_an_empty_marker_file():
    chart = LocatorMap(title="t")
    client = Mock()
    client.create_chart.return_value = {"id": "abc12"}
    with patch("datawrapper.charts.base.Datawrapper", return_value=client):
        chart.create(access_token=TOKEN)
    sent = client.create_chart.call_args.kwargs
    assert sent["data"] == '{"markers":[]}'
    assert sent["metadata"]["data"]["json"] is True
    assert "view" not in sent["metadata"]["visualize"]


def test_a_hand_made_update_does_not_empty_a_map():
    chart = LocatorMap(title="t")
    chart.chart_id = "abc12"
    chart._client = client = Mock(_access_token=TOKEN)
    chart.update()
    assert client.update_chart.call_args.kwargs["data"] is None


def test_an_unreadable_marker_file_is_not_replaced():
    metadata, _ = load_sample("locator", "amsterdam-sights")
    with pytest.warns(UserWarning, match="could not be read"):
        chart = build_chart(LocatorMap, metadata, "not json")
    assert chart.markers == []
    assert chart.serialize_data() == "not json"
    chart.markers = [OtherMarker(settings={"type": "x"})]
    with pytest.raises(ValueError, match="could not be read"):
        chart.serialize_data()


def test_an_unknown_marker_survives():
    metadata, _ = load_sample("locator", "amsterdam-sights")
    entry = {"type": "sticker", "shine": [1, 2]}
    chart = build_chart(LocatorMap, metadata, json.dumps({"markers": [entry]}))
    assert [m.to_json() for m in chart.markers] == [entry]


@pytest.mark.parametrize("data", [[{"a": 1}], '{"markers": []}'])
def test_data_is_refused(data):
    with pytest.raises(ValidationError, match="markers"):
        LocatorMap(data=data)


def test_view_and_layers_are_written():
    chart = LocatorMap(
        view=MapView(longitude=1, latitude=2, zoom=3, pitch=30),
        layers=MapLayers(roads=False),
        style="dw-white",
        scale=True,
        upload_max_markers=100,
    )
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["view"] == {"zoom": 3, "pitch": 30, "center": [1, 2]}
    assert visualize["visibility"] == {"roads": False}
    assert visualize["style"] == "dw-white"
    assert visualize["upload"] == {"maxMarkers": 100}


@pytest.mark.parametrize(
    "arguments", [{"latitude": 100}, {"longitude": 200}, {"zoom": "close"}]
)
def test_a_view_is_checked(arguments):
    with pytest.raises(ValidationError):
        MapView(**arguments)


def test_get_chart_returns_a_locator_map():
    client = Mock()
    client._CHARTS_URL = "https://api.datawrapper.de/v3/charts"
    answer = {"type": "locator-map", "title": "t", "metadata": {}}
    client.get.return_value = answer
    client._get_chart.return_value = answer
    client._get_text.return_value = ""
    with (
        patch("datawrapper.Datawrapper", return_value=client),
        patch("datawrapper.charts.base.Datawrapper", return_value=client),
    ):
        chart = get_chart("abc12", access_token=TOKEN)
    assert isinstance(chart, LocatorMap)
    assert chart.markers == []
    assert chart.serialize_data() is None
