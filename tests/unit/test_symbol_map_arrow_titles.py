"""A removed arrow legend heading stays removed."""

from unittest.mock import Mock

import pytest

from datawrapper import MapSizeLegend, SymbolMap


def loaded() -> SymbolMap:
    """Load an arrow map with both headings, and mark it as saved."""
    visualize = {
        "symbol-shape": "arrow",
        "legends": {
            "size": {
                "enabled": True,
                "divergingTitle": {"positive": "Up", "negative": "Down"},
            }
        },
    }
    response = {"type": "d3-maps-symbols", "metadata": {"visualize": visualize}}
    chart = SymbolMap(**SymbolMap.deserialize_model(response))
    chart.chart_id = "abc12"
    chart._note_written_settings()
    client = Mock()
    client._access_token = "test-token"
    chart._client = client
    return chart


def headings(chart: SymbolMap) -> dict:
    """Run ``update()`` and give the headings it sent."""
    chart.update()
    sent = chart._client.update_chart.call_args.kwargs["metadata"]["visualize"]
    return sent["legends"]["size"]["divergingTitle"]


@pytest.mark.parametrize("replace", [False, True])
def test_a_removed_heading_does_not_come_back(replace: bool) -> None:
    """The second ``update()`` sends the empty text, not the old heading."""
    chart = loaded()
    assert chart.size_legend is not None
    if replace:
        chart.size_legend = MapSizeLegend(negative_title="Down")
    else:
        chart.size_legend.positive_title = None

    first = headings(chart)
    chart.title = "New"
    second = headings(chart)

    assert first == {"positive": "", "negative": "Down"}
    assert second == {"positive": "", "negative": "Down"}
