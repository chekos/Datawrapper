"""Check scatter plot and stacked bar settings survive being written and read."""

from typing import Any

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import ScatterPlot, StackedBarChart

DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4]})

# Every scatter setting set away from its default.
SCATTER_SETTINGS: dict[str, Any] = {
    "x_column": "a",
    "y_column": "b",
    "size_column": "a",
    "shape_column": "b",
    "label_column": "a",
    "color_column": "b",
    "x_log": True,
    "x_range": [0, 10],
    "x_ticks": [0, 5, 10],
    "x_format": "0.0",
    "x_position": "top",
    "x_grid_lines": "off",
    "y_log": True,
    "y_range": [1, 100],
    "y_ticks": [1, 10],
    "y_format": "0.00",
    "y_position": "right",
    "y_grid_lines": "no-labels",
    "base_color": "#112233",
    "opacity": 0.5,
    "outlines": False,
    "color_outline": "#445566",
    "show_color_key": False,
    "color_category": {"x": "#ff0000"},
    "size": "dynamic",
    "fixed_size": 7,
    "max_size": 40,
    "responsive_symbol_size": True,
    "show_size_legend": True,
    "size_legend_position": "inside-left-top",
    "legend_offset_x": 5,
    "legend_offset_y": 6,
    "size_legend_type": "nested",
    "label_format": "YYYY",
    "symbol": {"a": 1},
    "stack_color_legend": True,
    "size_legend_values_format": "custom",
    "size_legend_values": [1, 5],
    "size_legend_label_position": "right",
    "size_legend_label_format": "0.0",
    "size_legend_title_enabled": True,
    "size_legend_title": "Size",
    "size_legend_title_position": "left",
    "size_legend_title_width": 80,
    "shape": "symbolSquare",
    "fixed_shape": "symbolStar",
    "regression": True,
    "regression_method": "linear",
    "plot_height_mode": "fixed",
    "plot_height_fixed": 300,
    "custom_lines": "x: 1",
    "auto_labels": False,
    "add_labels": ["a"],
    "highlight_labeled": False,
    "tooltip_enabled": False,
    "tooltip_title": "T",
    "tooltip_body": "B",
    "tooltip_sticky": True,
}

# Every stacked bar setting set away from its default.
STACKED_BAR_SETTINGS: dict[str, Any] = {
    "reverse_order": True,
    "color_category": {"a": "#ff0000"},
    "range_value_labels": "all",
    "show_color_key": False,
    "value_label_format": "0.0a",
    "date_label_format": "YYYY",
    "thick_bars": True,
    "replace_flags": "4x3",
    "value_label_mode": "diverging",
    "stack_percentages": True,
    "sort_bars": True,
    "sort_by": "a",
    "base_color": "#abcdef",
    "block_labels": True,
    "negative_color": "#00ff00",
    "groups_column": "b",
}


class TestScatterPlotSettings:
    """Scatter plot settings through serialize_model and deserialize_model."""

    def test_every_setting_survives(self) -> None:
        """Each non-default setting is written, read back and rebuilt the same."""
        chart = ScatterPlot(title="t", data=DATA, **SCATTER_SETTINGS)
        saved = chart.serialize_model()
        rebuilt = ScatterPlot(**ScatterPlot.deserialize_model(saved))
        for name, expected in SCATTER_SETTINGS.items():
            assert getattr(rebuilt, name) == expected, name

    def test_written_keys_and_values(self) -> None:
        """The written chart uses the API's key names and nested layout."""
        chart = ScatterPlot(title="t", data=DATA, **SCATTER_SETTINGS)
        meta = chart.serialize_model()["metadata"]
        assert meta["axes"] == {
            "x": "a",
            "y": "b",
            "size": "a",
            "shape": "b",
            "labels": "a",
            "color": "b",
        }
        viz = meta["visualize"]
        assert viz["x-axis"] == {"log": True, "range": [0, 10], "ticks": [0, 5, 10]}
        assert viz["y-axis"] == {"log": True, "range": [1, 100], "ticks": [1, 10]}
        assert viz["x-pos"] == "top"
        assert viz["y-grid-lines"] == "no-labels"
        assert viz["size-legend-values-setting"] == "custom"
        assert viz["size-legend-title-width"] == 80
        assert viz["size-legend-type"] == "nested"
        assert viz["regression-method"] == "linear"
        assert viz["tooltip"] == {
            "body": "B",
            "title": "T",
            "sticky": True,
            "enabled": False,
            "migrated": True,
        }

    def test_empty_response_gives_defaults(self) -> None:
        """A bare response leaves optional settings out and fills the rest."""
        init = ScatterPlot.deserialize_model({"type": "d3-scatter-plot", "title": "t"})
        assert init["x_column"] is None
        assert init["x_log"] is False
        assert init["x_range"] == ["", ""]
        assert init["x_ticks"] == []
        assert init["tooltip_enabled"] is True
        assert init["tooltip_sticky"] is False
        for absent in ("color_column", "x_format", "opacity", "regression", "size"):
            assert absent not in init

    def test_odd_axis_and_tooltip_values_fall_back(self) -> None:
        """Axis and tooltip values that are not dicts are replaced by defaults."""
        response = {
            "type": "d3-scatter-plot",
            "title": "t",
            "metadata": {
                "visualize": {"x-axis": "bad", "y-axis": None, "tooltip": "bad"}
            },
        }
        init = ScatterPlot.deserialize_model(response)
        for axis in ("x", "y"):
            assert init[f"{axis}_log"] is False
            assert init[f"{axis}_range"] == ["", ""]
            assert init[f"{axis}_ticks"] == []
        assert init["tooltip_enabled"] is True
        assert init["tooltip_title"] == ""
        assert init["tooltip_body"] == ""
        assert init["tooltip_sticky"] is False

    def test_missing_axis_ranges_use_blank_pair(self) -> None:
        """Axis dicts without a range read as a blank pair."""
        response = {
            "type": "d3-scatter-plot",
            "title": "t",
            "metadata": {"visualize": {"x-axis": {"log": True}, "y-axis": {}}},
        }
        init = ScatterPlot.deserialize_model(response)
        assert init["x_log"] is True
        assert init["x_range"] == ["", ""]
        assert init["y_log"] is False

    def test_invalid_plot_height_mode_is_rejected(self) -> None:
        """A plot height mode that does not exist raises a clear error."""
        with pytest.raises(ValidationError, match="Invalid plot_height_mode: tall"):
            ScatterPlot(title="t", data=DATA, plot_height_mode="tall")


class TestStackedBarChartSettings:
    """Stacked bar settings through serialize_model and deserialize_model."""

    def test_every_setting_survives(self) -> None:
        """Each non-default setting is written, read back and rebuilt the same."""
        chart = StackedBarChart(title="t", data=DATA, **STACKED_BAR_SETTINGS)
        saved = chart.serialize_model()
        rebuilt = StackedBarChart(**StackedBarChart.deserialize_model(saved))
        for name, expected in STACKED_BAR_SETTINGS.items():
            assert getattr(rebuilt, name) == expected, name

    def test_written_keys_and_values(self) -> None:
        """The written chart uses the API's key names."""
        chart = StackedBarChart(title="t", data=DATA, **STACKED_BAR_SETTINGS)
        meta = chart.serialize_model()["metadata"]
        viz = meta["visualize"]
        assert meta["axes"] == {"groups": "b"}
        assert viz["thick"] is True
        assert viz["sort-by"] == "a"
        assert viz["value-label-mode"] == "diverging"
        assert viz["stack-percentages"] is True
        assert viz["group-by-column"] is True
        assert viz["color-by-column"] is True
        assert viz["negativeColor"]["value"] == "#00ff00"
        assert viz["negativeColor"]["enabled"] is True

    def test_empty_response_gives_defaults(self) -> None:
        """A bare response leaves every stacked bar setting out."""
        init = StackedBarChart.deserialize_model(
            {"type": "d3-bars-stacked", "title": "t"}
        )
        assert init["color_category"] == {}
        for absent in (
            "reverse_order",
            "range_value_labels",
            "thick_bars",
            "replace_flags",
            "sort_by",
            "negative_color",
            "groups_column",
        ):
            assert absent not in init

    def test_groups_column_only_read_from_a_dict(self) -> None:
        """An axes value that is not a dict is ignored."""
        init = StackedBarChart.deserialize_model(
            {"type": "d3-bars-stacked", "title": "t", "metadata": {"axes": []}}
        )
        assert "groups_column" not in init

    def test_no_groups_column_means_no_axes_and_no_group_flag(self) -> None:
        """Without a groups column the axes section is empty and grouping is off."""
        saved = StackedBarChart(title="t", data=DATA).serialize_model()
        assert saved["metadata"].get("axes", {}).get("groups") is None
        assert saved["metadata"]["visualize"]["group-by-column"] is False

    def test_invalid_replace_flags_is_rejected(self) -> None:
        """A flag style that does not exist raises a clear error."""
        with pytest.raises(ValidationError, match="Invalid replace_flags: 9x9"):
            StackedBarChart(title="t", data=DATA, replace_flags="9x9")

    def test_invalid_value_label_mode_is_rejected(self) -> None:
        """A value label mode that does not exist raises a clear error."""
        with pytest.raises(ValidationError, match="Invalid value_label_mode: top"):
            StackedBarChart(title="t", data=DATA, value_label_mode="top")
