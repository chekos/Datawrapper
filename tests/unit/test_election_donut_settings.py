"""ElectionDonutChart saves the label and color key settings only when they are set."""

from datawrapper.charts import ElectionDonutChart


def _visualize(chart: ElectionDonutChart) -> dict:
    """Give the visualize settings the chart writes."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_unset_settings_are_not_written():
    """A new chart writes none of the label or color key settings."""
    visualize = _visualize(ElectionDonutChart(title="t"))
    for key in ("label_text_slices", "label_values_slices", "color_key"):
        assert key not in visualize


def test_settings_are_written_under_the_names_datawrapper_uses():
    """Labels and the color key use Datawrapper's own key names."""
    chart = ElectionDonutChart(
        title="t",
        label_text_slices=False,
        label_values_slices=True,
        show_color_key=True,
        color_key_stack=True,
    )
    visualize = _visualize(chart)
    assert visualize["label_text_slices"] is False
    assert visualize["label_values_slices"] is True
    assert visualize["color_key"] == {"enabled": True, "stack": True}


def test_settings_round_trip():
    """What the chart writes is read back unchanged."""
    chart = ElectionDonutChart(
        title="t", show_color_key=True, color_key_label_values=True
    )
    init = ElectionDonutChart.deserialize_model(chart.serialize_model())
    assert init["show_color_key"] is True
    assert init["color_key_label_values"] is True
    assert "color_key_stack" not in init
