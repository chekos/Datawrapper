"""``sort_by`` on a column chart is saved only when the chart uses it."""

import pytest
from pydantic import ValidationError

from datawrapper.charts import ColumnChart


def saved(chart: ColumnChart) -> dict:
    """Give the chart's saved ``visualize`` settings."""
    return chart.serialize_model()["metadata"]["visualize"]


def loaded(value: object) -> ColumnChart:
    """Build a chart as if Datawrapper had saved ``value`` as its ``sort-by``."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "column-chart",
        "metadata": {"visualize": {"sort-by": value}},
    }
    return ColumnChart(**ColumnChart.deserialize_model(response))


def test_a_new_chart_leaves_it_out():
    assert "sort-by" not in saved(ColumnChart(title="t"))


def test_it_is_saved_and_read_back():
    assert saved(ColumnChart(title="t", sort_by="last"))["sort-by"] == "last"
    chart = loaded("last")
    assert chart.sort_by == "last"
    assert saved(chart)["sort-by"] == "last"


def test_a_saved_value_it_cannot_read_does_not_stop_a_chart_loading():
    assert loaded("middle").sort_by == "first"


def test_other_values_are_refused():
    with pytest.raises(ValidationError):
        ColumnChart(title="t", sort_by="middle")
