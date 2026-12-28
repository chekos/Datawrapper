"""Tests for the inset map and region highlight of a locator map."""

from unittest.mock import Mock

import pytest

from datawrapper import (
    InsetBoundary,
    LocatorInset,
    LocatorMap,
    RegionHighlight,
)
from tests.utils.roundtrip import build_chart, load_sample, sample_names

SAMPLES = sample_names("locator")


def load(name: str) -> tuple[LocatorMap, Mock]:
    """Load a sample with a pretend client."""
    metadata, text = load_sample("locator", name)
    chart = build_chart(LocatorMap, metadata, text)
    return chart, chart._client


def visualize_sent(chart: LocatorMap, client: Mock) -> dict:
    """Save a loaded map and give the ``visualize`` settings sent."""
    client.update_chart.reset_mock()
    chart.update()
    return client.update_chart.call_args.kwargs["metadata"]["visualize"]


@pytest.mark.parametrize("name", SAMPLES)
def test_a_loaded_inset_and_highlight_are_saved_as_they_were(name):
    chart, client = load(name)
    before = load_sample("locator", name)[0]["metadata"]["visualize"]
    sent = visualize_sent(chart, client)
    for key in ("miniMap", "highlight"):
        assert sent.get(key) == before.get(key)


def test_choosing_another_region_drops_the_old_values():
    chart, client = load("mount-yotei")
    assert chart.inset is not None and chart.inset.bounds is not None
    old = chart.inset.bounds.to_json()
    chart.inset.bounds = InsetBoundary(osm_id=1, name="Elsewhere")
    bounds = visualize_sent(chart, client)["miniMap"]["bounds"]
    assert bounds["name"] == "Elsewhere"
    for key in set(old) - {"osm_id", "name"}:
        assert bounds[key] is None, key


def test_choosing_another_highlighted_region_drops_the_old_values():
    chart, client = load("belgium")
    assert chart.highlight is not None and chart.highlight.region is not None
    old = chart.highlight.region.to_json()
    chart.highlight = RegionHighlight(enabled=True)
    highlight = visualize_sent(chart, client)["highlight"]
    assert old
    assert highlight["region"] is None


def test_the_inset_settings_are_written():
    inset = LocatorInset(
        enabled=True,
        kind="globe",
        position="top-left",
        offset_x=8,
        offset_y=17,
        size=150,
        label="Here",
        color="#ffffff",
    )
    sent = LocatorMap(inset=inset).serialize_model()["metadata"]["visualize"]
    assert sent["miniMap"] == {
        "enabled": True,
        "opt": "globe",
        "position": "top-left",
        "offsetX": 8,
        "offsetY": 17,
        "size": 150,
        "label": "Here",
        "color": "#ffffff",
    }
