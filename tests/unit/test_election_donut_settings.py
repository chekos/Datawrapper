"""ElectionDonutChart saves the slice label settings only when they are set."""

from datawrapper.charts import ElectionDonutChart


def _visualize(chart: ElectionDonutChart) -> dict:
    """Give the visualize settings the chart writes."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_unset_settings_are_not_written():
    """A new chart writes neither slice label setting."""
    visualize = _visualize(ElectionDonutChart(title="t"))
    for key in ("label_text_slices", "label_values_slices"):
        assert key not in visualize


def test_settings_are_written_under_the_names_datawrapper_uses():
    """The slice labels use Datawrapper's own key names."""
    chart = ElectionDonutChart(
        title="t", label_text_slices=False, label_values_slices=True
    )
    visualize = _visualize(chart)
    assert visualize["label_text_slices"] is False
    assert visualize["label_values_slices"] is True


def test_settings_round_trip():
    """What the chart writes is read back unchanged."""
    chart = ElectionDonutChart(title="t", label_values_slices=True)
    init = ElectionDonutChart.deserialize_model(chart.serialize_model())
    assert init["label_values_slices"] is True
    assert "label_text_slices" not in init
