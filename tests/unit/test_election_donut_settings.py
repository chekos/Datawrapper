"""ElectionDonutChart saves the slice label and color key settings only when needed."""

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


def test_color_key_defaults_and_is_not_written_on_a_new_chart():
    """A new chart leaves the color key out, like Datawrapper's own charts."""
    chart = ElectionDonutChart(title="t")
    assert chart.show_color_key is False
    assert chart.stack_color_key is False
    assert chart.color_key_values is False
    assert "color_key" not in _visualize(chart)


def test_color_key_enabled_is_written_when_on():
    """Turning the legend on writes only that flag."""
    chart = ElectionDonutChart(title="t", show_color_key=True)
    assert _visualize(chart)["color_key"] == {"enabled": True}


def test_color_key_stack_and_label_values_are_written():
    """The stack and label_values flags use Datawrapper's key names."""
    chart = ElectionDonutChart(
        title="t", show_color_key=True, stack_color_key=True, color_key_values=True
    )
    assert _visualize(chart)["color_key"] == {
        "enabled": True,
        "stack": True,
        "label_values": True,
    }


def test_color_key_reset_is_sent_after_being_saved():
    """Set on, saved, then set back off: the reset must be sent too."""
    chart = ElectionDonutChart(title="t", show_color_key=True, stack_color_key=True)
    chart.stack_color_key = False
    chart.show_color_key = False
    assert _visualize(chart)["color_key"] == {"enabled": False, "stack": False}
    chart = ElectionDonutChart(title="t", show_color_key=False)
    assert _visualize(chart)["color_key"] == {"enabled": False}


def test_loaded_color_key_round_trips():
    """A chart read with a saved color key keeps and writes it."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "election-donut-chart",
        "metadata": {
            "visualize": {
                "color_key": {"enabled": True, "stack": False, "label_values": True}
            }
        },
    }
    chart = ElectionDonutChart(**ElectionDonutChart.deserialize_model(response))
    assert chart.show_color_key is True
    assert chart.stack_color_key is False
    assert chart.color_key_values is True
    assert _visualize(chart)["color_key"] == {
        "enabled": True,
        "stack": False,
        "label_values": True,
    }
