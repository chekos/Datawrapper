"""Settings of the column-type charts that Datawrapper lists in its schema.

``xGridAlignment`` (four classes), ``absolute-scale`` (column) and
``yGridLabelAllColumns`` (multiple column).
"""

from typing import Any

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import (
    ColumnChart,
    GroupedColumnChart,
    MultipleColumnChart,
    StackedColumnChart,
)

DATA = pd.DataFrame({"Year": ["2020", "2021"], "A": [1, -2], "B": [3, -4]})

# (class, Datawrapper's type name)
X_GRID_CLASSES = [
    (ColumnChart, "column-chart"),
    (StackedColumnChart, "stacked-column-chart"),
    (MultipleColumnChart, "multiple-columns"),
    (GroupedColumnChart, "grouped-column-chart"),
]

# (class, type name, field, key in the visualize section, default, non-default)
BOOL_SETTINGS = [
    (ColumnChart, "column-chart", "absolute_scale", "absolute-scale"),
    (
        MultipleColumnChart,
        "multiple-columns",
        "y_grid_label_all_columns",
        "yGridLabelAllColumns",
    ),
]


def visualize(chart: Any) -> dict:
    """The saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(cls: Any, type_name: str, chart: Any) -> Any:
    """Write a chart out and read it in again as an API response."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": type_name,
        **chart.serialize_model(),
    }
    return cls(**cls.deserialize_model(response))


@pytest.mark.parametrize(("cls", "type_name"), X_GRID_CLASSES)
class TestXGridAlignment:
    def test_default_is_baseline(self, cls, type_name):
        chart = cls(title="t", data=DATA)
        assert chart.x_grid_alignment == "baseline"
        if cls.__name__ == "MultipleColumnChart":
            # Written only when changed, so a new chart looks like Datawrapper's own
            assert "xGridAlignment" not in visualize(chart)
        else:
            assert visualize(chart)["xGridAlignment"] == "baseline"

    def test_bottom_is_saved_and_read_back(self, cls, type_name):
        chart = cls(title="t", data=DATA, x_grid_alignment="bottom")
        assert visualize(chart)["xGridAlignment"] == "bottom"
        assert read_back(cls, type_name, chart).x_grid_alignment == "bottom"

    def test_baseline_is_read_back(self, cls, type_name):
        chart = cls(title="t", data=DATA, x_grid_alignment="baseline")
        assert read_back(cls, type_name, chart).x_grid_alignment == "baseline"

    def test_reads_from_an_api_response(self, cls, type_name):
        response = {
            "id": "abc12",
            "title": "t",
            "type": type_name,
            "metadata": {"visualize": {"xGridAlignment": "bottom"}},
        }
        init = cls.deserialize_model(response)
        assert init["x_grid_alignment"] == "bottom"
        assert cls(**init).x_grid_alignment == "bottom"

    def test_other_values_are_refused(self, cls, type_name):
        with pytest.raises(ValidationError):
            cls(title="t", data=DATA, x_grid_alignment="sideways")


@pytest.mark.parametrize(("cls", "type_name", "field", "key"), BOOL_SETTINGS)
class TestBoolSettings:
    def test_default_is_off(self, cls, type_name, field, key):
        chart = cls(title="t", data=DATA)
        assert getattr(chart, field) is False
        assert visualize(chart)[key] is False

    def test_on_is_saved_and_read_back(self, cls, type_name, field, key):
        chart = cls(title="t", data=DATA, **{field: True})
        assert visualize(chart)[key] is True
        assert getattr(read_back(cls, type_name, chart), field) is True

    def test_reads_from_an_api_response(self, cls, type_name, field, key):
        response = {
            "id": "abc12",
            "title": "t",
            "type": type_name,
            "metadata": {"visualize": {key: True}},
        }
        init = cls.deserialize_model(response)
        assert init[field] is True
        assert getattr(cls(**init), field) is True

    def test_other_values_are_refused(self, cls, type_name, field, key):
        with pytest.raises(ValidationError):
            cls(title="t", data=DATA, **{field: "sideways"})


def test_multiple_column_loaded_alignment_can_be_reset_to_baseline():
    """A chart loaded with "bottom" sends "baseline" after being set back."""
    cls, type_name = MultipleColumnChart, "multiple-columns"
    response = {
        "id": "abc12",
        "title": "t",
        "type": type_name,
        "metadata": {"visualize": {"xGridAlignment": "bottom"}},
    }
    chart = cls(**cls.deserialize_model(response))
    assert chart.x_grid_alignment == "bottom"
    chart.x_grid_alignment = "baseline"
    assert visualize(chart)["xGridAlignment"] == "baseline"


def test_multiple_column_alignment_reset_on_a_new_chart_is_sent():
    """Set to "bottom", saved, then set back: the reset must be sent too."""
    chart = MultipleColumnChart(title="t", data=DATA, x_grid_alignment="bottom")
    assert visualize(chart)["xGridAlignment"] == "bottom"
    chart.x_grid_alignment = "baseline"
    assert visualize(chart)["xGridAlignment"] == "baseline"
