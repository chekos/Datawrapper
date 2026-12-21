"""The number format for percentage-change labels on a range plot."""

import pandas as pd

from datawrapper.charts import RangePlot

DATA = pd.DataFrame({"Name": ["A", "B"], "Start": [10, 20], "End": [15, 30]})


def visualize(chart: RangePlot) -> dict:
    """The saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(response_metadata: dict) -> RangePlot:
    """Read a chart from an API-style response."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-range-plot",
        "metadata": response_metadata,
    }
    return RangePlot(**RangePlot.deserialize_model(response))


def test_default_is_not_saved():
    chart = RangePlot(title="t", data=DATA)
    # Written only when changed, so a new chart looks like Datawrapper's own
    assert "valueLabelFormatPercentage" not in visualize(chart)


def test_custom_value_is_saved():
    chart = RangePlot(
        title="t",
        data=DATA,
        range_value_labels="change",
        value_label_format_percentage="0.000%",
    )
    assert visualize(chart)["valueLabelFormatPercentage"] == "0.000%"
    assert visualize(chart)["range-value-labels"] == "change"


def test_value_is_read_back():
    chart = read_back({"visualize": {"valueLabelFormatPercentage": "0.000%"}})
    assert chart.value_label_format_percentage == "0.000%"


def test_missing_key_keeps_default():
    chart = read_back({"visualize": {"range-value-labels": "change"}})
    assert chart.value_label_format_percentage == "0.[0]%"


def test_loaded_format_can_be_reset_to_the_default():
    """A chart loaded with "0.000%" sends the default after being set back."""
    chart = read_back({"visualize": {"valueLabelFormatPercentage": "0.000%"}})
    chart.value_label_format_percentage = "0.[0]%"
    assert visualize(chart)["valueLabelFormatPercentage"] == "0.[0]%"


def test_reset_to_the_default_on_a_new_chart_is_sent():
    """Set to "0.000%", saved, then set back: the reset must be sent too."""
    chart = RangePlot(title="t", data=DATA, value_label_format_percentage="0.000%")
    chart.value_label_format_percentage = "0.[0]%"
    assert visualize(chart)["valueLabelFormatPercentage"] == "0.[0]%"
