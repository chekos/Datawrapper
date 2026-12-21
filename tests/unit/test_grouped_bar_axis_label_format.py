"""The axis label format of grouped bar charts."""

import pandas as pd

from datawrapper.charts import GroupedBarChart

DATA = pd.DataFrame({"Item": ["a", "b"], "A": [1, 2], "B": [3, 4]})


def _visualize(chart) -> dict:
    """Return the saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_axis_label_format_is_not_written_on_a_new_chart():
    """A new chart leaves the setting out, like Datawrapper's own charts."""
    chart = GroupedBarChart(title="t", data=DATA)
    assert chart.axis_label_format is None
    assert "axis-label-format" not in _visualize(chart)


def test_axis_label_format_custom_value_is_written():
    """A format you set is saved under Datawrapper's key."""
    chart = GroupedBarChart(title="t", data=DATA, axis_label_format="0,0.0")
    assert _visualize(chart)["axis-label-format"] == "0,0.0"


def test_axis_label_format_loaded_value_round_trips():
    """A chart read with a saved format keeps it and writes it back."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-bars-grouped",
        "metadata": {"visualize": {"axis-label-format": "$0,0"}},
    }
    chart = GroupedBarChart(**GroupedBarChart.deserialize_model(response))
    assert chart.axis_label_format == "$0,0"
    assert _visualize(chart)["axis-label-format"] == "$0,0"


def test_axis_label_format_saved_null_stays_null():
    """Datawrapper saves "no format" as null: it is kept, not dropped."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-bars-grouped",
        "metadata": {"visualize": {"axis-label-format": None}},
    }
    chart = GroupedBarChart(**GroupedBarChart.deserialize_model(response))
    assert chart.axis_label_format is None
    assert _visualize(chart)["axis-label-format"] is None


def test_axis_label_format_reset_is_sent():
    """Set, then set back to None: the reset is sent as null."""
    chart = GroupedBarChart(title="t", data=DATA, axis_label_format="0.0a")
    chart.axis_label_format = None
    assert _visualize(chart)["axis-label-format"] is None
    chart = GroupedBarChart(title="t", data=DATA, axis_label_format=None)
    assert _visualize(chart)["axis-label-format"] is None
