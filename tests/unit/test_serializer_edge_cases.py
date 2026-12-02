"""Edge cases for small serializers and the settings readers that use them."""

import pandas as pd
import pytest

from datawrapper.charts import MultipleColumnChart, ScatterPlot, StackedBarChart
from datawrapper.charts.enums import PlotHeightMode, ReplaceFlagsType, ValueLabelMode
from datawrapper.charts.serializers import CustomRange, CustomTicks

DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4]})


class TestCustomTicks:
    """Reading and writing tick lists."""

    def test_write_joins_with_commas(self) -> None:
        """Ticks are written as one comma-separated text."""
        assert CustomTicks.serialize([0, 10.5, "x"]) == "0,10.5,x"

    def test_read_keeps_blanks_whole_numbers_decimals_and_text(self) -> None:
        """Blank entries stay blank, whole numbers become ints, text stays text."""
        assert CustomTicks.deserialize("1, ,2.5,abc,3.0") == [1, "", 2.5, "abc", 3]

    def test_read_empty_is_empty_list(self) -> None:
        """No text means no ticks."""
        assert CustomTicks.deserialize("") == []


class TestCustomRange:
    """Reading and writing axis ranges."""

    @pytest.mark.parametrize("empty", [None, []])
    def test_write_nothing_gives_blank_pair(self, empty: list | None) -> None:
        """No range at all is written as a blank pair."""
        assert CustomRange.serialize(empty) == ["", ""]

    @pytest.mark.parametrize("bad", [[1], [1, 2, 3], (1,)])
    def test_write_wrong_length_raises(self, bad: list | tuple) -> None:
        """A range with some values, but not exactly two, is an error."""
        with pytest.raises(ValueError, match="exactly two values"):
            CustomRange.serialize(bad)

    @pytest.mark.parametrize("word", ["nan", "NaN", "inf", "-inf", "Infinity"])
    def test_read_keeps_float_words_as_text(self, word: str) -> None:
        """Text that Python reads as a special float stays text."""
        assert CustomRange.deserialize([word, "5"]) == [word, 5]

    def test_read_converts_numeric_text(self) -> None:
        """Numeric text becomes numbers and blanks stay blank."""
        assert CustomRange.deserialize(["0", "100"]) == [0, 100]
        assert CustomRange.deserialize(["", "2.5"]) == ["", 2.5]
        assert CustomRange.deserialize(None) == ["", ""]


class TestEnumMembersAreAccepted:
    """Settings given as enum members are kept, not just plain text."""

    def test_scatter_plot_height_mode(self) -> None:
        """A PlotHeightMode member passes the check unchanged."""
        chart = ScatterPlot(title="t", data=DATA, plot_height_mode=PlotHeightMode.FIXED)
        assert chart.plot_height_mode == PlotHeightMode.FIXED
        assert chart.serialize_model()["metadata"]["visualize"]["plotHeightMode"] == (
            "fixed"
        )

    def test_stacked_bar_flags_and_label_mode(self) -> None:
        """ReplaceFlagsType and ValueLabelMode members pass the check unchanged."""
        flags = next(iter(ReplaceFlagsType))
        chart = StackedBarChart(
            title="t",
            data=DATA,
            replace_flags=flags,
            value_label_mode=ValueLabelMode.DIVERGING,
        )
        assert chart.replace_flags == flags
        viz = chart.serialize_model()["metadata"]["visualize"]
        assert viz["value-label-mode"] == "diverging"


class TestMultipleColumnReaders:
    """MultipleColumnChart reads odd shapes of grid, sort and annotation data."""

    @staticmethod
    def _read(visualize: dict) -> dict:
        """Read a response that has only the given visualize section."""
        return MultipleColumnChart.deserialize_model(
            {
                "type": "multiple-columns",
                "title": "t",
                "metadata": {"visualize": visualize},
            }
        )

    def test_sort_that_is_not_a_dict_uses_defaults(self) -> None:
        """A bad sort value reads as no sorting."""
        init = self._read({"sort": "bad"})
        assert (init["sort"], init["sort_reverse"], init["sort_by"]) == (
            False,
            False,
            "end",
        )

    def test_sort_dict_is_read(self) -> None:
        """A sort dict is read field by field."""
        init = self._read({"sort": {"enabled": True, "reverse": True, "by": "start"}})
        assert (init["sort"], init["sort_reverse"], init["sort_by"]) == (
            True,
            True,
            "start",
        )

    def test_x_grid_lines_enabled_uses_type(self) -> None:
        """Enabled x grid lines read their type; disabled or odd ones read as off."""
        assert (
            self._read({"grid-lines-x": {"enabled": True, "type": "line"}})["x_grid"]
            == "line"
        )
        assert self._read({"grid-lines-x": {"enabled": True}})["x_grid"] == "ticks"
        assert self._read({"grid-lines-x": {"enabled": False}})["x_grid"] == "off"
        assert self._read({"grid-lines-x": "bad"})["x_grid"] == "off"

    @pytest.mark.parametrize("value", ["on", "off", "ticks"])
    def test_y_grid_is_read_from_the_y_grid_setting(self, value: str) -> None:
        """The y grid comes from "y-grid", the setting Datawrapper draws it from."""
        assert self._read({"y-grid": value})["y_grid"] == value

    @pytest.mark.parametrize("old", ["show", "on", "off", "hide", True, False])
    def test_old_grid_lines_key_is_ignored(self, old: object) -> None:
        """Datawrapper ignores "grid-lines" for this chart type, so reading must too."""
        assert self._read({"y-grid": "off", "grid-lines": old})["y_grid"] == "off"
        assert self._read({"y-grid": "on", "grid-lines": old})["y_grid"] == "on"
        assert "y_grid" not in self._read({"grid-lines": old})

    def test_y_axis_labels_object_and_fallback(self) -> None:
        """The yAxisLabels object wins; otherwise the plain fields are used."""
        enabled = self._read(
            {
                "yAxisLabels": {
                    "enabled": True,
                    "placement": "inside",
                    "alignment": "right",
                }
            }
        )
        assert enabled["y_grid_labels"] == "inside"
        assert enabled["y_grid_label_align"] == "right"
        disabled = self._read({"yAxisLabels": {"enabled": False}})
        assert disabled["y_grid_labels"] == "off"
        plain = self._read({"y-grid-labels": "outside", "y-grid-label-align": "right"})
        assert plain["y_grid_labels"] == "outside"
        assert plain["y_grid_label_align"] == "right"

    def test_list_annotations_get_temporary_ids(self) -> None:
        """Range annotations given as a list get temp ids and keep their plot."""
        from datawrapper.charts import MultipleColumnRangeAnnotation

        read = MultipleColumnRangeAnnotation.deserialize_model(
            [{"type": "x", "position": {"x0": 1, "x1": 2}, "plot": "A"}]
        )
        assert read[0]["id"] == "temp-0"
        assert (read[0]["x0"], read[0]["x1"], read[0]["plot"]) == (1, 2, "A")
        assert read[0]["show_in_all_plots"] is True

    @pytest.mark.parametrize("value", ["on", "off", "ticks"])
    def test_y_grid_survives_a_save_and_read(self, value: str) -> None:
        """A chart keeps its y grid when it is saved and read back."""
        chart = MultipleColumnChart(title="t", data=DATA, y_grid=value)
        init = MultipleColumnChart.deserialize_model(chart.serialize_model())
        assert init["y_grid"] == value

    @pytest.mark.parametrize("value", ["on", "off", "ticks"])
    def test_y_grid_is_written_only_as_y_grid(self, value: str) -> None:
        """The y grid is saved as "y-grid"; the ignored "grid-lines" key is not written."""
        chart = MultipleColumnChart(title="t", data=DATA, y_grid=value)
        visualize = chart.serialize_model()["metadata"]["visualize"]
        assert visualize["y-grid"] == value
        assert "grid-lines" not in visualize
