"""Column charts keep the schema's "outside" placement while y axis labels are off."""

import pytest

import datawrapper as dw


@pytest.mark.parametrize(
    "chart_class", [dw.ColumnChart, dw.StackedColumnChart, dw.GroupedColumnChart]
)
def test_labels_off_keeps_outside_placement(chart_class):
    chart = chart_class(title="t", y_grid_labels="off")
    labels = chart.serialize_model()["metadata"]["visualize"]["yAxisLabels"]
    assert labels["enabled"] is False
    assert labels["placement"] == "outside"


@pytest.mark.parametrize(
    "chart_class", [dw.ColumnChart, dw.StackedColumnChart, dw.GroupedColumnChart]
)
def test_labels_inside_is_written_as_inside(chart_class):
    chart = chart_class(title="t", y_grid_labels="inside")
    labels = chart.serialize_model()["metadata"]["visualize"]["yAxisLabels"]
    assert labels["enabled"] is True
    assert labels["placement"] == "inside"
