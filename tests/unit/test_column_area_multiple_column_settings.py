"""Legend, order, label turning and label overlap settings on column, area and multiple column charts."""

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import (
    AreaChart,
    ColumnChart,
    GroupedColumnChart,
    MultipleColumnChart,
    StackedColumnChart,
    WaterfallChart,
)

DATA = pd.DataFrame({"Name": ["a", "b"], "Start": [1, 2], "End": [3, 4]})


def _visualize(chart) -> dict:
    """Return the saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def _read_back(cls, chart):
    """Read a chart's saved output back into constructor values."""
    return cls.deserialize_model(
        {"id": "abc12", "title": "t", "type": "x", **chart.serialize_model()}
    )


# (class, field name, saved key, default, a different value)
SIMPLE_SETTINGS = [
    (AreaChart, "stack_color_legend", "stack-color-legend", False, True),
    (AreaChart, "reverse_color_legend", "reverse-color-legend", False, True),
    (ColumnChart, "stack_color_legend", "stack-color-legend", False, True),
    (ColumnChart, "reverse_order", "reverse-order", False, True),
    (ColumnChart, "rotate_labels", "rotate-labels", "auto", "off"),
    (MultipleColumnChart, "reverse_order", "reverse-order", False, True),
    (MultipleColumnChart, "rotate_labels", "rotate-labels", "auto", "off"),
]


@pytest.mark.parametrize(("cls", "field", "key", "default", "value"), SIMPLE_SETTINGS)
def test_default_is_datawrappers_own(cls, field, key, default, value):
    """A new chart saves the value Datawrapper itself starts with."""
    assert _visualize(cls(title="t", data=DATA))[key] == default


@pytest.mark.parametrize(("cls", "field", "key", "default", "value"), SIMPLE_SETTINGS)
def test_setting_is_saved(cls, field, key, default, value):
    """The setting is saved under the key Datawrapper reads."""
    chart = cls(title="t", data=DATA, **{field: value})
    assert _visualize(chart)[key] == value


@pytest.mark.parametrize(("cls", "field", "key", "default", "value"), SIMPLE_SETTINGS)
def test_setting_round_trips(cls, field, key, default, value):
    """The setting reads back to the value that was saved."""
    chart = cls(title="t", data=DATA, **{field: value})
    assert _read_back(cls, chart)[field] == value


@pytest.mark.parametrize("cls", [ColumnChart, MultipleColumnChart])
def test_rotate_labels_rejects_other_values(cls):
    """Only "auto", "on" and "off" are accepted for turning labels."""
    with pytest.raises(ValidationError):
        cls(title="t", data=DATA, rotate_labels="sideways")


def test_prevent_overlap_is_saved_inside_value_labels():
    """The overlap setting joins the value labels block the chart already writes."""
    chart = MultipleColumnChart(
        title="t",
        data=DATA,
        show_value_labels="always",
        value_labels_prevent_overlap=False,
    )
    block = _visualize(chart)["valueLabels"]
    assert block["preventOverlap"] is False
    assert block["show"] == "always"
    assert block["enabled"] is True


def test_prevent_overlap_default_and_round_trip():
    """Hiding colliding labels is on by default and reads back."""
    chart = MultipleColumnChart(title="t", data=DATA)
    assert _visualize(chart)["valueLabels"]["preventOverlap"] is True
    off = MultipleColumnChart(title="t", data=DATA, value_labels_prevent_overlap=False)
    assert _read_back(MultipleColumnChart, off)["value_labels_prevent_overlap"] is False


@pytest.mark.parametrize(
    "cls",
    [
        ColumnChart,
        MultipleColumnChart,
        StackedColumnChart,
        GroupedColumnChart,
        WaterfallChart,
    ],
)
def test_rotate_labels_on_loads_and_is_saved(cls):
    """A chart saved in Datawrapper with the labels turned on loads and saves "on".

    Datawrapper accepts "auto", "on" and "off"; the classes used to refuse "on".
    """
    response = {
        "type": cls.model_fields["chart_type"].default,
        "title": "t",
        "metadata": {"visualize": {"rotate-labels": "on"}},
    }
    chart = cls(**cls.deserialize_model(response))
    assert chart.rotate_labels == "on"
    assert _visualize(chart)["rotate-labels"] == "on"


class TestTooltipXFormat:
    def test_left_out_unless_set(self):
        from datawrapper.charts import MultipleColumnChart

        visualize = MultipleColumnChart(title="t").serialize_model()["metadata"][
            "visualize"
        ]
        assert "tooltip-x-format" not in visualize

    def test_written_and_read_back(self):
        from datawrapper.charts import MultipleColumnChart

        out = MultipleColumnChart(title="t", tooltip_x_format="YYYY").serialize_model()
        assert out["metadata"]["visualize"]["tooltip-x-format"] == "YYYY"
        loaded = MultipleColumnChart.deserialize_model(
            out | {"type": "multiple-columns"}
        )
        assert loaded["tooltip_x_format"] == "YYYY"
