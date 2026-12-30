"""Grid lines and ticks that Datawrapper wrote as text come back as written.

Datawrapper accepts short forms such as ``150e3`` and saves them as typed.
Reading one as the number 150000 would change what is saved, so a chart read
from Datawrapper and saved again must write the same text. Numbers a person
passes in still work and are written as before.
"""

import pytest

from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
    BulletBarChart,
    ColumnChart,
    DotPlot,
    GroupedBarChart,
    GroupedColumnChart,
    LineChart,
    MultipleColumnChart,
    MultipleLineChart,
    RangePlot,
    SplitBarChart,
    StackedBarChart,
    StackedColumnChart,
)

GRID_LINE_CLASSES = [
    ArrowChart,
    BarChart,
    BulletBarChart,
    DotPlot,
    GroupedBarChart,
    RangePlot,
    SplitBarChart,
    StackedBarChart,
]
TICK_CLASSES = [
    AreaChart,
    ColumnChart,
    GroupedColumnChart,
    LineChart,
    MultipleColumnChart,
    MultipleLineChart,
    StackedColumnChart,
]
COLUMN_FAMILY = (ColumnChart, GroupedColumnChart, StackedColumnChart)
TEXTS = ["0,150e3,200000", "-20e3,-10e3,0", "1e6,0.5e2", "0, 150e3"]


def tick_key(chart_class, axis: str) -> str:
    """The saved name of a tick setting (column charts call y ``custom-ticks``)."""
    if axis == "y" and chart_class in COLUMN_FAMILY:
        return "custom-ticks"
    return f"custom-ticks-{axis}"


def chart_type(chart_class) -> str:
    """The Datawrapper type name of a chart class."""
    return chart_class.model_fields["chart_type"].default


def read(chart_class, visualize: dict):
    """Read an API response the way get() does."""
    response = {
        "type": chart_type(chart_class),
        "title": "t",
        "metadata": {"visualize": visualize, "axes": {}},
    }
    return chart_class(**chart_class.deserialize_model(response))


def written(chart) -> dict:
    """The visualize settings the chart would save."""
    return chart.serialize_model()["metadata"]["visualize"]


@pytest.mark.parametrize("chart_class", GRID_LINE_CLASSES)
@pytest.mark.parametrize("text", TEXTS)
def test_grid_lines_keep_text(chart_class, text: str) -> None:
    """A grid line written as text is saved exactly as it was read."""
    chart = read(chart_class, {"custom-grid-lines": text})
    expected = ",".join(part.strip() for part in text.split(","))
    assert written(chart)["custom-grid-lines"] == expected


@pytest.mark.parametrize("chart_class", TICK_CLASSES)
@pytest.mark.parametrize("axis", ["x", "y"])
@pytest.mark.parametrize("text", TEXTS)
def test_ticks_keep_text(chart_class, axis: str, text: str) -> None:
    """A tick written as text is saved exactly as it was read."""
    key = tick_key(chart_class, axis)
    chart = read(chart_class, {key: text})
    expected = ",".join(part.strip() for part in text.split(","))
    assert written(chart)[key] == expected


@pytest.mark.parametrize("chart_class", GRID_LINE_CLASSES)
def test_numbers_passed_in_still_work(chart_class) -> None:
    """Numbers, mixed lists and an empty list are written as before."""
    chart = chart_class(title="t", custom_grid_lines=[0, 50, 100])
    assert written(chart)["custom-grid-lines"] == "0,50,100"
    chart = chart_class(title="t", custom_grid_lines=[1.5, 2])
    assert written(chart)["custom-grid-lines"] == "1.5,2"
    chart = chart_class(title="t", custom_grid_lines=[0, "150e3", 1.5])
    assert written(chart)["custom-grid-lines"] == "0,150e3,1.5"
    chart = chart_class(title="t", custom_grid_lines=[])
    assert written(chart)["custom-grid-lines"] == ""


def test_plain_numbers_are_read_as_numbers() -> None:
    """A chart read from Datawrapper still gives numbers for plain numbers."""
    chart = read(BarChart, {"custom-grid-lines": "0,1.5,150e3"})
    assert chart.custom_grid_lines == [0, 1.5, "150e3"]


@pytest.mark.parametrize("chart_class", TICK_CLASSES)
def test_ticks_empty_and_numbers(chart_class) -> None:
    """Empty ticks, numbers and an unset value behave as before."""
    chart = chart_class(title="t", custom_ticks_x=[0, 50.5], custom_ticks_y=[])
    out = written(chart)
    assert out["custom-ticks-x"] == "0,50.5"
    assert out[tick_key(chart_class, "y")] == ""
    assert "custom-ticks-x" not in written(chart_class(title="t"))


@pytest.mark.parametrize("chart_class", GRID_LINE_CLASSES)
def test_a_lone_grid_line_at_zero_is_kept(chart_class) -> None:
    """A grid line at 0 saved as a number is read and saved, not dropped."""
    chart = read(chart_class, {"custom-grid-lines": 0})
    assert chart.custom_grid_lines == [0]
    assert written(chart)["custom-grid-lines"] == "0"
