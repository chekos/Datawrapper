"""Check the extra stacked bar settings are written and read under Datawrapper's keys."""

from typing import Any

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import StackedBarChart

DATA = pd.DataFrame({"a": ["x", "y"], "b": [1, 2], "c": [3, 4]})

# (field name, Datawrapper key, Datawrapper's own default, a non-default value)
SETTINGS: list[tuple[str, str, Any, Any]] = [
    ("totals_labels", "totals-labels", False, True),
    ("totals_labels_position", "totals-labels-position", "before", "after"),
    ("show_value_labels", "show-value-labels", True, False),
    ("value_label_visibility", "value-label-visibility", "always", "hover"),
    ("stack_show_absolute", "stack-show-absolute", False, True),
    ("label_alignment", "label-alignment", "left", "right"),
    ("swap_labels", "swap-labels", False, True),
    ("show_group_labels", "show-group-labels", True, False),
    ("rules", "rules", False, True),
    ("stack_color_legend", "stack-color-legend", False, True),
    ("force_grid", "force-grid", False, True),
    ("tick_position", "tick-position", "top", "bottom"),
    ("axis_label_format", "axis-label-format", "", "0,0.0"),
]


def make(**kwargs: Any) -> StackedBarChart:
    """Build a small stacked bar chart.

    Args:
        **kwargs: Extra settings to set on the chart.

    Returns:
        A StackedBarChart with sample data.
    """
    return StackedBarChart(title="t", data=DATA, **kwargs)


@pytest.mark.parametrize(("field", "key", "default", "value"), SETTINGS)
def test_default_matches_datawrapper(
    field: str, key: str, default: Any, value: Any
) -> None:
    """The default is Datawrapper's own and is written under its key."""
    chart = make()
    assert getattr(chart, field) == default
    assert chart.serialize_model()["metadata"]["visualize"][key] == default


@pytest.mark.parametrize(("field", "key", "default", "value"), SETTINGS)
def test_roundtrip(field: str, key: str, default: Any, value: Any) -> None:
    """A changed value is written under the exact key and read back."""
    chart = make(**{field: value})
    model = chart.serialize_model()
    assert model["metadata"]["visualize"][key] == value
    restored = StackedBarChart.deserialize_model(model)
    assert restored[field] == value


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("totals_labels_position", "middle"),
        ("value_label_visibility", "never"),
        ("label_alignment", "center"),
        ("tick_position", "middle"),
        ("custom_range", [1]),
    ],
)
def test_rejects_unknown_choice(field: str, bad: str) -> None:
    """Fixed-choice settings refuse values Datawrapper does not offer."""
    with pytest.raises(ValidationError):
        make(**{field: bad})


def test_custom_range_roundtrip() -> None:
    """The custom range is written as a pair and read back."""
    chart = make(custom_range=[0, 100])
    model = chart.serialize_model()
    assert model["metadata"]["visualize"]["custom-range"] == [0, 100]
    assert StackedBarChart.deserialize_model(model)["custom_range"] == [0, 100]


def test_custom_range_default_is_blank_pair() -> None:
    """Without a custom range Datawrapper's blank pair is written."""
    model = make().serialize_model()
    assert model["metadata"]["visualize"]["custom-range"] == ["", ""]


def test_custom_grid_lines_roundtrip() -> None:
    """Custom grid lines are written as comma-separated text and read back."""
    model = make(custom_grid_lines=[20, 50]).serialize_model()
    assert model["metadata"]["visualize"]["custom-grid-lines"] == "20,50"
    assert StackedBarChart.deserialize_model(model)["custom_grid_lines"] == [20, 50]
    default = make().serialize_model()
    assert default["metadata"]["visualize"]["custom-grid-lines"] == ""


def test_null_axis_label_format_is_read_as_blank() -> None:
    """Datawrapper stores no axis format as null, which must still load."""
    model = make().serialize_model()
    model["metadata"]["visualize"]["axis-label-format"] = None
    assert "axis_label_format" not in StackedBarChart.deserialize_model(model)
    chart = StackedBarChart.model_validate(StackedBarChart.deserialize_model(model))
    assert chart.axis_label_format == ""


def test_annotations_roundtrip() -> None:
    """Text and range annotations are written and read back."""
    chart = make(
        text_annotations=[{"x": "30", "y": "x", "text": "Note"}],
        range_annotations=[{"x0": 10, "x1": 20, "y0": "x", "y1": "y"}],
    )
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["text-annotations"][0]["text"] == "Note"
    assert visualize["range-annotations"][0]["position"]["x0"] == 10
    restored = StackedBarChart.deserialize_model(chart.serialize_model())
    assert restored["text_annotations"][0]["text"] == "Note"
    assert restored["range_annotations"][0]["x1"] == 20
