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
    [("totals_labels_position", "middle"), ("value_label_visibility", "never")],
)
def test_rejects_unknown_choice(field: str, bad: str) -> None:
    """Fixed-choice settings refuse values Datawrapper does not offer."""
    with pytest.raises(ValidationError):
        make(**{field: bad})
