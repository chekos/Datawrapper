"""Arrow legend and percent-label settings, and the stacked column sort setting."""

import pandas as pd
import pytest

from datawrapper.charts import ArrowChart, StackedColumnChart

ARROW_DATA = pd.DataFrame({"Name": ["A", "B"], "Start": [10, 20], "End": [15, 30]})
STACK_DATA = pd.DataFrame({"Name": ["A", "B"], "One": [1, 2], "Two": [2, 1]})


def arrow(**kwargs) -> ArrowChart:
    return ArrowChart(
        title="t",
        data=ARROW_DATA,
        start_column="Start",
        end_column="End",
        label_column="Name",
        **kwargs,
    )


def visualize(chart) -> dict:
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(cls, type_name: str, chart):
    response = {
        "id": "abc12",
        "title": "t",
        "type": type_name,
        **chart.serialize_model(),
    }
    return cls(**cls.deserialize_model(response))


def test_arrow_percentage_format_default_is_not_saved():
    chart = arrow()
    assert chart.value_label_format_percentage == "0.[0]%"
    # Written only when changed, so a new chart looks like Datawrapper's own
    assert "valueLabelFormatPercentage" not in visualize(chart)


def test_arrow_percentage_format_is_saved_and_read_back():
    chart = arrow(value_label_format_percentage="0.000%")
    assert visualize(chart)["valueLabelFormatPercentage"] == "0.000%"
    back = read_back(ArrowChart, "d3-arrow-plot", chart)
    assert back.value_label_format_percentage == "0.000%"


@pytest.mark.parametrize(
    ("field", "key"),
    [
        ("show_color_key", "show-color-key"),
        ("stack_color_legend", "stack-color-legend"),
    ],
)
def test_arrow_legend_settings_are_saved_and_read_back(field, key):
    default = arrow()
    assert getattr(default, field) is False
    assert visualize(default)[key] is False
    chart = arrow(**{field: True})
    assert visualize(chart)[key] is True
    assert getattr(read_back(ArrowChart, "d3-arrow-plot", chart), field) is True


def test_stacked_column_sort_by_default_and_last():
    default = StackedColumnChart(title="t", data=STACK_DATA)
    assert visualize(default)["sort-by"] == "first"
    chart = StackedColumnChart(title="t", data=STACK_DATA, sort_by="last")
    assert visualize(chart)["sort-by"] == "last"
    back = read_back(StackedColumnChart, "stacked-column-chart", chart)
    assert back.sort_by == "last"


def test_stacked_column_sort_by_rejects_other_values():
    with pytest.raises(ValueError):
        StackedColumnChart(title="t", data=STACK_DATA, sort_by="middle")


def test_arrow_loaded_percentage_format_can_be_reset_to_the_default():
    """A chart loaded with "0.000%" sends the default after being set back."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-arrow-plot",
        "metadata": {"visualize": {"valueLabelFormatPercentage": "0.000%"}},
    }
    chart = ArrowChart(**ArrowChart.deserialize_model(response))
    chart.value_label_format_percentage = "0.[0]%"
    assert visualize(chart)["valueLabelFormatPercentage"] == "0.[0]%"


def test_arrow_reset_to_the_default_on_a_new_chart_is_sent():
    """Set to "0.000%", saved, then set back: the reset must be sent too."""
    chart = arrow(value_label_format_percentage="0.000%")
    chart.value_label_format_percentage = "0.[0]%"
    assert visualize(chart)["valueLabelFormatPercentage"] == "0.[0]%"
