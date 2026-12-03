"""Which setting Datawrapper draws the y grid from depends on the chart type.

Checked against the live Datawrapper API in November 2026, by rendering a
throwaway chart and changing each setting on its own:

- Multiple columns draw the grid from ``y-grid`` ("on", "off", "ticks"). The
  ``grid-lines`` key is ignored there.
- Column charts draw the grid from ``grid-lines`` (true or false). ``y-grid`` is
  ignored there, so "ticks" has no visible meaning.

The two chart classes read and write the matching key. These tests keep it that
way, so a tidy-up that makes them "consistent" cannot quietly turn grids off.
Other chart types were not checked.
"""

import pandas as pd
import pytest

from datawrapper.charts import ColumnChart, MultipleColumnChart

DATA = pd.DataFrame({"year": ["2019", "2020"], "value": [10, 40]})
MULTIPLE_DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4]})


def _read(chart_class: type, visualize: dict) -> dict:
    """Read an API response that has only the given visualize settings."""
    return chart_class.deserialize_model(
        {"type": "x", "title": "t", "metadata": {"visualize": visualize}}
    )


class TestColumnChartYGrid:
    """ColumnChart draws its y grid from the true or false ``grid-lines`` key."""

    @pytest.mark.parametrize(
        ("y_grid", "y_grid_written", "grid_lines_written"),
        [
            (True, "on", True),
            (False, "off", False),
            ("on", "on", True),
            ("off", "off", False),
            ("ticks", "ticks", False),
        ],
    )
    def test_both_keys_are_written(
        self, y_grid: object, y_grid_written: str, grid_lines_written: bool
    ) -> None:
        """grid-lines gets a plain true or false that matches on or off."""
        chart = ColumnChart(title="t", data=DATA, y_grid=y_grid)
        visualize = chart.serialize_model()["metadata"]["visualize"]
        assert visualize["y-grid"] == y_grid_written
        assert visualize["grid-lines"] is grid_lines_written

    @pytest.mark.parametrize("value", [True, False])
    def test_y_grid_is_read_from_grid_lines(self, value: bool) -> None:
        """The y grid comes from grid-lines."""
        assert _read(ColumnChart, {"grid-lines": value})["y_grid"] is value

    @pytest.mark.parametrize("value", ["show", "hide", "off", "on", "none", "ticks"])
    def test_text_grid_lines_read_as_drawn(self, value: str) -> None:
        """Datawrapper draws the grid for any grid-lines value except false.

        Its own default is the text "show". A live render showed that "show",
        "hide", "off", "on", "none" and "ticks" all draw the same picture as true,
        and only false removes the grid. Reading them as True also means a
        fetched chart can be built, since the text values are not accepted as
        a ``y_grid`` setting.
        """
        init = _read(ColumnChart, {"grid-lines": value})
        assert init["y_grid"] is True
        ColumnChart(title="t", data=DATA, y_grid=init["y_grid"])

    def test_y_grid_key_is_ignored_when_reading(self) -> None:
        """Datawrapper ignores y-grid for column charts, so reading must too."""
        assert (
            _read(ColumnChart, {"y-grid": "on", "grid-lines": False})["y_grid"] is False
        )
        assert (
            _read(ColumnChart, {"y-grid": "off", "grid-lines": True})["y_grid"] is True
        )
        assert "y_grid" not in _read(ColumnChart, {"y-grid": "on"})

    @pytest.mark.parametrize(
        ("y_grid", "read_back"),
        [(True, True), (False, False), ("on", True), ("off", False), ("ticks", False)],
    )
    def test_grid_survives_a_save_and_read(
        self, y_grid: object, read_back: bool
    ) -> None:
        """Whether the grid is drawn is kept; "ticks" reads back as off (no grid)."""
        chart = ColumnChart(title="t", data=DATA, y_grid=y_grid)
        init = ColumnChart.deserialize_model(chart.serialize_model())
        assert init["y_grid"] is read_back


class TestYGridKeysDifferByChartType:
    """The same API response means different things for the two chart classes."""

    def test_same_response_reads_differently(self) -> None:
        """y-grid decides for multiple columns, grid-lines decides for columns."""
        visualize = {"y-grid": "off", "grid-lines": True}
        assert _read(MultipleColumnChart, visualize)["y_grid"] == "off"
        assert _read(ColumnChart, visualize)["y_grid"] is True

    def test_only_column_charts_write_grid_lines(self) -> None:
        """Multiple columns do not write grid-lines; column charts do."""
        multiple = MultipleColumnChart(title="t", data=MULTIPLE_DATA, y_grid="on")
        column = ColumnChart(title="t", data=DATA, y_grid="on")
        assert "grid-lines" not in multiple.serialize_model()["metadata"]["visualize"]
        assert "grid-lines" in column.serialize_model()["metadata"]["visualize"]
