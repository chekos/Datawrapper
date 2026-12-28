"""Settings every sample map saves, though no effect on a map is known."""

from unittest.mock import Mock

import pytest

from datawrapper import ChoroplethMap, SymbolMap


@pytest.mark.parametrize("map_class", [ChoroplethMap, SymbolMap])
def test_the_lists_are_saved_read_and_removed(map_class: type) -> None:
    """Each has a named field."""
    visualize = {
        "highlighted-series": ["a"],
        "highlighted-values": [1],
        "range-annotations": [{"type": "x", "position": {"x0": 1, "x1": 2}}],
    }
    response = {"metadata": {"visualize": visualize}}
    chart = map_class(**map_class.deserialize_model(response))
    chart.chart_id = "abc12"
    chart._note_written_settings()
    assert chart.highlighted_series == ["a"]
    assert chart.highlighted_values == [1]
    assert len(chart.range_annotations) == 1
    client = Mock()
    client._access_token = "test-token"
    chart._client = client

    chart.highlighted_series = []
    chart.highlighted_values = []
    chart.range_annotations = []
    chart.update()

    sent = client.update_chart.call_args.kwargs["metadata"]["visualize"]
    for key in visualize:
        assert sent[key] is None


@pytest.mark.parametrize("map_class", [ChoroplethMap, SymbolMap])
def test_a_new_map_writes_none_of_them(map_class: type) -> None:
    """Nothing is added unless set."""
    saved = map_class().serialize_model()["metadata"]["visualize"]

    for key in ("highlighted-series", "highlighted-values", "range-annotations"):
        assert key not in saved
