"""Old map settings next to current ones, and assigning one of the old ones."""

from unittest.mock import Mock

import pytest

from datawrapper import ChoroplethMap
from datawrapper.charts.models.maps import convert_old_map_settings


def loaded(visualize: dict) -> ChoroplethMap:
    """Load a map with these settings, as ``get`` does, and mark it as saved."""
    response = {"type": "d3-maps-choropleth", "metadata": {"visualize": visualize}}
    chart = ChoroplethMap(**ChoroplethMap.deserialize_model(response))
    chart.chart_id = "abc12"
    chart._note_written_settings()
    return chart


def sent_by_update(chart: ChoroplethMap) -> dict:
    """Give the ``visualize`` settings ``update()`` would send."""
    client = Mock()
    client._access_token = "test-token"
    chart._client = client
    chart.update()
    return client.update_chart.call_args.kwargs["metadata"]["visualize"]


@pytest.mark.parametrize(
    ("field", "key", "value"),
    [
        ("map_key_title", "map-key-title", "New"),
        ("map_key_format", "map-key-format", "0%"),
    ],
)
def test_an_assigned_old_setting_is_sent(field: str, key: str, value: str) -> None:
    """Assigning it wins over removing the converted old setting."""
    chart = loaded(
        {"map-key-position": "br", "map-key-title": "Old", "map-key-format": ".1f"}
    )
    setattr(chart, field, value)

    assert sent_by_update(chart)[key] == value
    assert sent_by_update(chart)[key] == value


def test_an_untouched_old_setting_is_still_removed() -> None:
    """Without an assignment the converted keys are sent as ``null``."""
    chart = loaded({"map-key-position": "br", "map-key-title": "Old"})

    sent = sent_by_update(chart)

    assert sent["map-key-position"] is None
    assert sent["map-key-title"] is None


@pytest.mark.parametrize("categories", [{"a": "#000000"}, {}, []])
def test_old_categories_replace_a_current_color_scale(categories: object) -> None:
    """Datawrapper's drawing code does the same, even for an empty value."""
    new = convert_old_map_settings(
        {"categories": categories, "colorscale": {"mode": "discrete"}},
        "d3-maps-choropleth",
    )

    assert new["colorscale"]["mode"] == "continuous"
    assert "categories" not in new


def test_map_key_position_replaces_an_old_legend() -> None:
    """Datawrapper builds the legend again from ``map-key-position``."""
    new = convert_old_map_settings(
        {"map-key-position": "tr", "legend": {"position": "bl", "title": "Other"}},
        "d3-maps-choropleth",
    )

    color = new["legends"]["color"]
    assert (color["position"], color["title"]) == ("inside-right-top", "")
