"""Chart defaults match the ones Datawrapper uses for a new chart (issue 632)."""

import pandas as pd
import pytest

from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    LineChart,
    MultipleColumnChart,
    ScatterPlot,
)

# (chart class, field name, Datawrapper's default, a different value that must still save)
CASES = [
    (MultipleColumnChart, "bar_padding", 60, 20),
    (MultipleColumnChart, "grid_column", 4, 3),
    (MultipleColumnChart, "sync_multiple_tooltips", True, False),
    (AreaChart, "area_opacity", 0.5, 0.8),
    (AreaChart, "show_color_key", True, False),
    (AreaChart, "stack_areas", True, False),
    (AreaChart, "area_separator_color", 0, "#4682b4"),
    (LineChart, "connector_lines", True, False),
    (LineChart, "value_label_colors", True, False),
    (ArrowChart, "range_value_labels", "start", ""),
    (ArrowChart, "sort_by", "start", "end"),
    (ArrowChart, "thick_arrows", False, True),
    (ScatterPlot, "max_size", 10, 25),
    (ScatterPlot, "color_outline", "#fff", "#000000"),
    (ScatterPlot, "size_legend_title_enabled", True, False),
    (ScatterPlot, "size_legend_label_position", "right", "below"),
]


@pytest.mark.parametrize(("cls", "field", "default", "other"), CASES)
def test_default_matches_datawrapper(cls, field, default, other) -> None:
    """A new chart starts with the value Datawrapper itself uses."""
    chart = cls(title="t", data=pd.DataFrame({"a": [1]}))
    assert getattr(chart, field) == default


@pytest.mark.parametrize(("cls", "field", "default", "other"), CASES)
def test_explicit_value_still_saves(cls, field, default, other) -> None:
    """Passing a value other than the default still reaches the saved settings."""
    chart = cls(title="t", data=pd.DataFrame({"a": [1]}), **{field: other})
    assert getattr(chart, field) == other
    saved = chart.serialize_model()["metadata"]["visualize"]
    alias = cls.model_fields[field].alias or field
    default_saved = cls(title="t", data=pd.DataFrame({"a": [1]})).serialize_model()[
        "metadata"
    ]["visualize"]
    # The saved settings must differ from a default chart somewhere.
    assert saved != default_saved, alias
