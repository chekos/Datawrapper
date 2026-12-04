"""Axis limits, ticks and labels accept numpy numbers and dates.

These fields stay typed ``Any`` on purpose: a JSON-only type would reject the
values below, which the constructors accept today.
"""

import datetime

import numpy as np

from datawrapper.charts import LineChart, ScatterPlot


def test_line_chart_range_and_ticks_accept_numpy_and_dates():
    """A line chart keeps numpy numbers and dates given as limits and ticks."""
    chart = LineChart(
        title="t",
        custom_range_x=[datetime.date(2020, 1, 1), np.int64(5)],
        custom_ticks_y=[np.float64(1.5), datetime.datetime(2020, 1, 1)],
    )
    assert chart.custom_range_x == [datetime.date(2020, 1, 1), np.int64(5)]
    assert chart.custom_ticks_y is not None
    assert len(chart.custom_ticks_y) == 2


def test_scatter_range_ticks_and_labels_accept_numpy_and_dates():
    """A scatter plot keeps numpy numbers and dates in ranges, ticks and labels."""
    chart = ScatterPlot(
        title="t",
        x_range=(np.int64(0), np.int64(10)),
        y_range=[datetime.date(2020, 1, 1), datetime.date(2021, 1, 1)],
        x_ticks=[np.int32(1), np.int32(2)],
        y_ticks=[datetime.date(2020, 6, 1)],
        add_labels=[np.int64(3), datetime.date(2020, 1, 1)],
    )
    assert chart.x_range == (np.int64(0), np.int64(10))
    assert len(chart.add_labels) == 2
