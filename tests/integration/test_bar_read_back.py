"""BarChart reads back the color column and custom grid lines as they were saved."""

import pandas as pd
import pytest

from datawrapper.charts import BarChart

DATA = pd.DataFrame({"Name": ["a", "b"], "v": [1, 2], "c": ["x", "y"]})


def _read(axes: dict | None = None, visualize: dict | None = None) -> dict:
    """Read an API response with the given axes and visualize settings."""
    return BarChart.deserialize_model(
        {
            "type": "d3-bars",
            "title": "t",
            "metadata": {"axes": axes or {}, "visualize": visualize or {}},
        }
    )


class TestColorColumn:
    """color_column must not appear on read when the chart never had one."""

    def test_chart_without_color_column_stays_without(self) -> None:
        """Saving writes colors = labels; reading must not turn that into a color column."""
        chart = BarChart(title="t", data=DATA, label_column="Name", bar_column="v")
        saved = chart.serialize_model()
        assert saved["metadata"]["axes"]["colors"] == "Name"
        again = BarChart(**{**BarChart.deserialize_model(saved), "data": DATA})
        assert again.color_column == ""
        assert again.serialize_model()["metadata"]["axes"] == saved["metadata"]["axes"]

    def test_real_color_column_is_kept(self) -> None:
        """A colors entry that differs from the labels is a real color column."""
        init = _read({"labels": "Name", "bars": "v", "colors": "c"})
        assert init["color_column"] == "c"

    def test_colors_without_labels_is_kept(self) -> None:
        """With no labels entry to compare to, colors is read as given."""
        assert _read({"colors": "c"})["color_column"] == "c"

    def test_color_column_survives_a_save_and_read(self) -> None:
        """A color column set in code comes back."""
        chart = BarChart(
            title="t", data=DATA, label_column="Name", bar_column="v", color_column="c"
        )
        init = BarChart.deserialize_model(chart.serialize_model())
        assert init["color_column"] == "c"


class TestCustomGridLines:
    """custom-grid-lines is read like custom ticks: numbers as numbers, text kept."""

    def test_whole_numbers_stay_ints(self) -> None:
        """[10, 20] comes back as ints, not [10.0, 20.0]."""
        init = _read(visualize={"custom-grid-lines": "10,20"})
        assert init["custom_grid_lines"] == [10, 20]
        assert [type(x) for x in init["custom_grid_lines"]] == [int, int]

    def test_decimals_become_floats(self) -> None:
        """A decimal is a float."""
        init = _read(visualize={"custom-grid-lines": "0.5, 1"})
        assert init["custom_grid_lines"] == [0.5, 1]
        assert [type(x) for x in init["custom_grid_lines"]] == [float, int]

    def test_text_does_not_raise(self) -> None:
        """ "10, abc" used to raise ValueError; the text is kept."""
        init = _read(visualize={"custom-grid-lines": "10, abc"})
        assert init["custom_grid_lines"] == [10, "abc"]

    def test_empty_is_left_unset(self) -> None:
        """An empty string leaves the default."""
        assert "custom_grid_lines" not in _read(visualize={"custom-grid-lines": ""})

    @pytest.mark.parametrize("lines", [[10, 20], [0.5, 1.5], [0, 25, 50]])
    def test_survives_a_save_and_read(self, lines: list) -> None:
        """Lines set in code come back with the same types."""
        chart = BarChart(title="t", data=DATA, custom_grid_lines=lines)
        init = BarChart.deserialize_model(chart.serialize_model())
        assert init["custom_grid_lines"] == lines
        assert [type(x) for x in init["custom_grid_lines"]] == [type(x) for x in lines]
