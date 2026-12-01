"""color-by-column and group-by-column are kept as Datawrapper stores them.

Datawrapper stores whether colors come from a column (``color-by-column``) and
whether data is grouped (``group-by-column``) separately from the color map and
the grouping column. A chart can have a color map and a grouping column chosen
with both flags off, and turning a flag on changes how the chart is drawn
(checked on the live API, December 2026), so reading and saving a chart must not
switch them on.
"""

import pandas as pd
import pytest

from datawrapper.charts import (
    ArrowChart,
    BarChart,
    ColumnChart,
    MultipleColumnChart,
    ScatterPlot,
    StackedBarChart,
)

DATA = pd.DataFrame({"label": ["A", "B"], "value": [1, 2], "Region": ["N", "S"]})
COLOR_MAP = {"map": {"A": "#ff0000"}, "excludeFromKey": []}

COLOR_CLASSES = [
    ("d3-bars", BarChart),
    ("column-chart", ColumnChart),
    ("d3-scatter-plot", ScatterPlot),
    ("d3-arrow-plot", ArrowChart),
    ("d3-bars-stacked", StackedBarChart),
    ("multiple-columns", MultipleColumnChart),
]
GROUP_CLASSES = [
    ("d3-bars", BarChart),
    ("d3-arrow-plot", ArrowChart),
    ("d3-bars-stacked", StackedBarChart),
]


def response(chart_type: str, visualize: dict, axes: dict | None = None) -> dict:
    """An API response with the given visualize settings and axes."""
    return {
        "type": chart_type,
        "title": "t",
        "metadata": {"visualize": visualize, "axes": axes or {}},
    }


def read(chart_class, api_response: dict):
    """Read a response as get() does and return the chart."""
    return chart_class(**chart_class.deserialize_model(api_response))


def written(chart) -> dict:
    """The visualize settings the chart would save."""
    return chart.serialize_model()["metadata"]["visualize"]


@pytest.mark.parametrize(("chart_type", "chart_class"), COLOR_CLASSES)
class TestColorByColumn:
    """color-by-column, for every chart class that has it."""

    def test_off_with_a_color_map_stays_off(self, chart_type, chart_class):
        """A color map with the flag off must not switch the flag on."""
        visualize = {"color-by-column": False, "color-category": COLOR_MAP}
        chart = read(chart_class, response(chart_type, visualize))
        assert chart.color_category
        assert chart.color_by_column is False
        assert written(chart)["color-by-column"] is False

    def test_on_stays_on(self, chart_type, chart_class):
        visualize = {"color-by-column": True, "color-category": COLOR_MAP}
        chart = read(chart_class, response(chart_type, visualize))
        assert written(chart)["color-by-column"] is True

    def test_not_stored_is_on_only_with_a_color_map(self, chart_type, chart_class):
        """Without the setting, the old rule applies, so new charts are unchanged."""
        with_map = read(
            chart_class, response(chart_type, {"color-category": COLOR_MAP})
        )
        without_map = read(chart_class, response(chart_type, {}))
        assert with_map.color_by_column is None
        assert written(with_map)["color-by-column"] is True
        assert written(without_map)["color-by-column"] is False

    def test_you_can_set_it_yourself(self, chart_type, chart_class):
        chart = read(chart_class, response(chart_type, {"color-category": COLOR_MAP}))
        chart.color_by_column = False
        assert written(chart)["color-by-column"] is False


@pytest.mark.parametrize(("chart_type", "chart_class"), GROUP_CLASSES)
class TestGroupByColumn:
    """group-by-column, for every chart class that has it."""

    def test_off_with_a_grouping_column_stays_off(self, chart_type, chart_class):
        """A chosen grouping column with grouping off must not switch it on."""
        chart = read(
            chart_class,
            response(chart_type, {"group-by-column": False}, {"groups": "Region"}),
        )
        assert chart.groups_column == "Region"
        assert chart.group_by_column is False
        assert written(chart)["group-by-column"] is False
        assert chart.serialize_model()["metadata"]["axes"]["groups"] == "Region"

    def test_on_stays_on(self, chart_type, chart_class):
        chart = read(
            chart_class,
            response(chart_type, {"group-by-column": True}, {"groups": "Region"}),
        )
        assert written(chart)["group-by-column"] is True

    def test_not_stored_is_on_only_with_a_grouping_column(
        self, chart_type, chart_class
    ):
        with_column = read(chart_class, response(chart_type, {}, {"groups": "Region"}))
        without_column = read(chart_class, response(chart_type, {}))
        assert with_column.group_by_column is None
        assert written(with_column)["group-by-column"] is True
        assert written(without_column)["group-by-column"] is False

    def test_you_can_set_it_yourself(self, chart_type, chart_class):
        chart = read(chart_class, response(chart_type, {}, {"groups": "Region"}))
        chart.group_by_column = False
        assert written(chart)["group-by-column"] is False


def test_new_charts_are_unchanged():
    """A chart built in code still turns the flags on from the color map and column."""
    chart = BarChart(
        title="t", data=DATA, groups_column="Region", color_category={"A": "#ff0000"}
    )
    visualize = written(chart)
    assert visualize["group-by-column"] is True
    assert visualize["color-by-column"] is True


def test_setting_the_flags_in_code():
    chart = BarChart(
        title="t",
        data=DATA,
        groups_column="Region",
        color_category={"A": "#ff0000"},
        group_by_column=False,
        color_by_column=False,
    )
    visualize = written(chart)
    assert visualize["group-by-column"] is False
    assert visualize["color-by-column"] is False
