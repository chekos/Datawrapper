"""Check the bar and arrow label settings are written and read under Datawrapper's keys."""

from typing import Any

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import ArrowChart, BarChart

DATA = pd.DataFrame({"a": ["x", "y"], "b": [1, 2], "c": [3, 4]})

# (chart class, field name, Datawrapper key, Datawrapper's default, a new value)
SETTINGS: list[tuple[type, str, str, Any, Any]] = [
    (BarChart, "date_label_format", "date-label-format", "YYYY", "MMM YYYY"),
    (ArrowChart, "date_label_format", "date-label-format", "YYYY", "MMM YYYY"),
    (ArrowChart, "axis_label_format", "axis-label-format", "", "0,0.0"),
    (ArrowChart, "tick_position", "tick-position", "bottom", "top"),
    (ArrowChart, "label_alignment", "label-alignment", "left", "right"),
    (ArrowChart, "show_value_labels", "show-value-labels", True, False),
    (ArrowChart, "show_group_labels", "show-group-labels", True, False),
]


@pytest.mark.parametrize(("cls", "field", "key", "default", "value"), SETTINGS)
def test_default_matches_datawrapper(
    cls: Any, field: str, key: str, default: Any, value: Any
) -> None:
    """The default is Datawrapper's own and is written under its key."""
    chart = cls(title="t", data=DATA)
    assert getattr(chart, field) == default
    assert chart.serialize_model()["metadata"]["visualize"][key] == default


@pytest.mark.parametrize(("cls", "field", "key", "default", "value"), SETTINGS)
def test_roundtrip(cls: Any, field: str, key: str, default: Any, value: Any) -> None:
    """A changed value is written under the exact key and read back."""
    model = cls(title="t", data=DATA, **{field: value}).serialize_model()
    assert model["metadata"]["visualize"][key] == value
    assert cls.deserialize_model(model)[field] == value


@pytest.mark.parametrize(
    ("field", "bad"), [("tick_position", "middle"), ("label_alignment", "center")]
)
def test_arrow_rejects_unknown_choice(field: str, bad: str) -> None:
    """Fixed-choice settings refuse values Datawrapper does not offer."""
    with pytest.raises(ValidationError):
        ArrowChart(title="t", data=DATA, **{field: bad})


def test_arrow_custom_grid_lines_roundtrip() -> None:
    """Custom grid lines are written as comma-separated text and read back."""
    model = ArrowChart(title="t", data=DATA, custom_grid_lines=[2, 5]).serialize_model()
    assert model["metadata"]["visualize"]["custom-grid-lines"] == "2,5"
    assert ArrowChart.deserialize_model(model)["custom_grid_lines"] == [2, 5]
    default = ArrowChart(title="t", data=DATA).serialize_model()
    assert default["metadata"]["visualize"]["custom-grid-lines"] == ""


def test_arrow_null_axis_label_format_loads() -> None:
    """Datawrapper stores no axis format as null, which must still load."""
    model = ArrowChart(title="t", data=DATA).serialize_model()
    model["metadata"]["visualize"]["axis-label-format"] = None
    init = ArrowChart.deserialize_model(model)
    assert ArrowChart.model_validate(init).axis_label_format == ""


@pytest.mark.parametrize(
    ("key", "field", "default"),
    [
        ("axis-label-format", "axis_label_format", ""),
        ("value-label-format", "value_label_format", ""),
        ("date-label-format", "date_label_format", "YYYY"),
        ("label-alignment", "label_alignment", "left"),
        ("value-label-alignment", "value_label_alignment", "left"),
        ("tick-position", "tick_position", "top"),
        ("base-color", "base_color", 0),
    ],
)
def test_bar_null_text_setting_loads(key: str, field: str, default: Any) -> None:
    """Datawrapper stores an unset text setting as null, which must still load."""
    model = BarChart(title="t", data=DATA).serialize_model()
    model["metadata"]["visualize"][key] = None
    init = BarChart.deserialize_model(model)
    assert field not in init
    assert getattr(BarChart.model_validate(init), field) == default


def test_bar_null_custom_grid_lines_loads() -> None:
    """A null for the custom grid lines reads back as no grid lines."""
    model = BarChart(title="t", data=DATA).serialize_model()
    model["metadata"]["visualize"]["custom-grid-lines"] = None
    init = BarChart.deserialize_model(model)
    assert BarChart.model_validate(init).custom_grid_lines == []


def test_bar_overlay_check_is_reachable() -> None:
    """A bad overlay slipped in after creation is still caught when saving.

    Pydantic checks overlays when they are given to the chart, but not when one
    is added to the list afterwards, so the check in ``serialize_model`` is live.
    """
    chart = BarChart(title="t", data=DATA)
    chart.overlays.append(5)  # ty: ignore[invalid-argument-type]
    with pytest.raises(ValueError, match="Overlays must be BarOverlay objects"):
        chart.serialize_model()
