"""Saving a chart keeps the ``axes`` entries the library does not model.

Datawrapper stores which data column plays which role in ``metadata.axes``. A
chart read from Datawrapper can have entries the chart classes have no field
for (such as ``bars`` on a stacked bar chart). Saving the chart again used to
replace the whole section, so those entries were lost.
"""

from typing import Any

import pandas as pd
import pytest

from datawrapper.charts import (
    ArrowChart,
    BarChart,
    LineChart,
    ScatterPlot,
    StackedBarChart,
)
from datawrapper.charts.base import BaseChart

DATA = pd.DataFrame({"a": [1, 2]})

# chart class, axes as Datawrapper stores them (with one entry the class does
# not know about), the field to clear and the axes key it controls.
CASES = [
    pytest.param(
        StackedBarChart,
        {"labels": "Name", "bars": ["a", "b"], "groups": "g", "extra": "keep"},
        "groups_column",
        "groups",
        id="stacked_bar",
    ),
    pytest.param(
        LineChart,
        {"x": "year", "extra": "keep"},
        "x_column",
        "x",
        id="line",
    ),
    pytest.param(
        ScatterPlot,
        {"x": "a", "y": "b", "extra": "keep"},
        "y_column",
        "y",
        id="scatter",
    ),
    pytest.param(
        ArrowChart,
        {"start": "a", "end": "b", "labels": "n", "extra": "keep"},
        "end_column",
        "end",
        id="arrow",
    ),
    pytest.param(
        BarChart,
        {"labels": "Name", "bars": "v", "colors": "c", "extra": "keep"},
        "bar_column",
        "bars",
        id="bar",
    ),
]


def _read(chart_class: type[BaseChart], axes: dict[str, Any]) -> Any:
    """Build a chart from an API response that has the given axes."""
    response = {
        "type": chart_class.model_fields["chart_type"].default,
        "title": "t",
        "metadata": {"axes": axes, "visualize": {}},
    }
    return chart_class(**{**chart_class.deserialize_model(response), "data": DATA})


@pytest.mark.parametrize(("chart_class", "axes", "field", "key"), CASES)
def test_unmodelled_axes_key_survives(
    chart_class: type[BaseChart], axes: dict, field: str, key: str
) -> None:
    """An axes entry the class has no field for is still there after saving."""
    chart = _read(chart_class, axes)
    saved = chart.serialize_model()["metadata"]["axes"]
    assert saved["extra"] == "keep"
    assert saved == axes


@pytest.mark.parametrize(("chart_class", "axes", "field", "key"), CASES)
def test_changing_a_modelled_field_still_wins(
    chart_class: type[BaseChart], axes: dict, field: str, key: str
) -> None:
    """A field set in code replaces the value that was read, and the rest stays."""
    chart = _read(chart_class, axes)
    setattr(chart, field, "new_column")
    saved = chart.serialize_model()["metadata"]["axes"]
    assert saved[key] == "new_column"
    assert saved["extra"] == "keep"


@pytest.mark.parametrize(
    ("chart_class", "axes", "field", "key"),
    [c for c in CASES if c.id != "bar"],
)
def test_clearing_a_modelled_field_removes_its_entry(
    chart_class: type[BaseChart], axes: dict, field: str, key: str
) -> None:
    """Setting a field to None in code also clears it in the saved axes."""
    chart = _read(chart_class, axes)
    setattr(chart, field, None)
    saved = chart.serialize_model()["metadata"]["axes"]
    assert key not in saved
    assert saved["extra"] == "keep"


def test_stacked_bar_example_from_the_issue() -> None:
    """labels and bars are kept next to groups (they used to be dropped)."""
    chart = _read(
        StackedBarChart, {"labels": "Name", "bars": ["a", "b"], "groups": "g"}
    )
    assert chart.serialize_model()["metadata"]["axes"] == {
        "labels": "Name",
        "bars": ["a", "b"],
        "groups": "g",
    }


def test_new_chart_without_axes_writes_none_where_it_did_before() -> None:
    """A stacked bar chart with no grouping column still writes no axes."""
    chart = StackedBarChart(title="t", data=DATA)
    assert "axes" not in chart.serialize_model()["metadata"]
