"""Tests for the sizes_own_height flag on chart classes."""

import pytest

from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
    BulletBarChart,
    ColumnChart,
    DotPlot,
    DualAxisChart,
    ElectionDonutChart,
    GroupedBarChart,
    LineChart,
    MultipleColumnChart,
    MultipleDonutChart,
    MultiplePieChart,
    PieChart,
    RangePlot,
    ScatterPlot,
    SplitBarChart,
    StackedBarChart,
)
from datawrapper.charts.base import BaseChart


@pytest.mark.parametrize(
    "chart_class",
    [
        BarChart,
        BulletBarChart,
        GroupedBarChart,
        RangePlot,
        SplitBarChart,
        StackedBarChart,
        ArrowChart,
        DotPlot,
        ElectionDonutChart,
    ],
)
def test_self_sizing_charts(chart_class):
    """Charts that size their own height report True, on class and instance."""
    assert chart_class.sizes_own_height is True
    assert chart_class(title="T").sizes_own_height is True


@pytest.mark.parametrize(
    "chart_class",
    [
        AreaChart,
        ColumnChart,
        LineChart,
        MultipleColumnChart,
        MultiplePieChart,
        PieChart,
        MultipleDonutChart,
        ScatterPlot,
        # Not verified: whether Datawrapper's definition of 'dual-axis' has
        # supportsFitHeight needs GET /v3/visualizations/dual-axis with a token.
        # False is the safe answer (the base class default): exports keep the
        # height asked for instead of "auto". A maintainer should confirm it.
        DualAxisChart,
    ],
)
def test_fixed_height_charts(chart_class):
    """Charts with a fixed height report False."""
    assert chart_class.sizes_own_height is False
    assert chart_class(title="T").sizes_own_height is False


def test_base_chart_default_is_false():
    """The base class defaults to False."""
    assert BaseChart.sizes_own_height is False
