"""GroupedColumnChart accepts the grid values the other column charts accept."""

import pytest
from pydantic import ValidationError

from datawrapper.charts import ColumnChart, GridDisplay, GroupedColumnChart


@pytest.mark.parametrize(
    ("given", "x_grid", "grid_lines_x"),
    [
        (True, "lines", {"type": "lines", "enabled": True}),
        ("on", "lines", {"type": "lines", "enabled": True}),
        (GridDisplay.ON, "lines", {"type": "lines", "enabled": True}),
        (False, "off", {"type": "ticks", "enabled": False}),
        ("off", "off", {"type": "ticks", "enabled": False}),
        ("ticks", "ticks", {"type": "ticks", "enabled": True}),
        ("lines", "lines", {"type": "lines", "enabled": True}),
    ],
)
def test_x_grid_takes_the_usual_values(given, x_grid, grid_lines_x):
    chart = GroupedColumnChart(title="t", x_grid=given)
    assert chart.x_grid == x_grid
    assert chart.serialize_model()["metadata"]["visualize"]["grid-lines-x"] == (
        grid_lines_x
    )


@pytest.mark.parametrize(
    ("given", "y_grid", "grid_lines"),
    [
        (True, True, "show"),
        ("on", True, "show"),
        ("show", True, "show"),
        (GridDisplay.ON, True, "show"),
        (False, False, False),
        ("off", False, False),
        (GridDisplay.OFF, False, False),
    ],
)
def test_y_grid_takes_the_usual_values(given, y_grid, grid_lines):
    chart = GroupedColumnChart(title="t", y_grid=given)
    assert chart.y_grid is y_grid
    assert chart.serialize_model()["metadata"]["visualize"]["grid-lines"] == grid_lines


def test_the_same_values_work_on_a_column_chart():
    """What the issue promises: one set of values works on both charts."""
    for chart_class in (ColumnChart, GroupedColumnChart):
        chart = chart_class(title="t", x_grid="on", y_grid="off")
        visualize = chart.serialize_model()["metadata"]["visualize"]
        assert visualize["grid-lines-x"] == {"type": "lines", "enabled": True}
        assert visualize["grid-lines"] is False


@pytest.mark.parametrize("field", ["x_grid", "y_grid"])
def test_a_nonsense_grid_value_is_still_rejected(field):
    with pytest.raises(ValidationError):
        GroupedColumnChart(title="t", **{field: "sideways"})
