"""Column charts draw the x grid from ``grid-lines-x``, not from ``x-grid``.

Checked against the live Datawrapper API in December 2026, by rendering a
throwaway column chart and changing each setting on its own (the picture was
compared with the picture without the setting):

- ``x-grid`` ("ticks", "on" or "lines"): no change. Datawrapper ignores it.
- ``grid-lines-x`` of ``{"type": "ticks", "enabled": true}``: ticks drawn.
- ``grid-lines-x`` of ``{"type": "lines", "enabled": true}``: full lines drawn.
- ``grid-lines-x`` with ``enabled`` false, an empty type, or the type "on":
  no change from the default.
- A response with only ``y-grid`` and no ``grid-lines``: the same picture as no
  setting at all, so ``y_grid`` is correctly left unset when reading it.

The class used to write only ``x-grid``, so the setting was never drawn and
could not be read back. These tests keep save and read on the key that works.
"""

import pandas as pd
import pytest

from datawrapper.charts import ColumnChart, GridDisplay

DATA = pd.DataFrame({"year": ["2019", "2020"], "value": [10, 40]})


def _read(visualize: dict) -> dict:
    """Read an API response that has only the given visualize settings."""
    return ColumnChart.deserialize_model(
        {"type": "column-chart", "title": "t", "metadata": {"visualize": visualize}}
    )


def _written(x_grid: object) -> dict:
    """Save a chart with the given x_grid and return its visualize section."""
    chart = ColumnChart(title="t", data=DATA, x_grid=x_grid)
    return chart.serialize_model()["metadata"]["visualize"]


@pytest.mark.parametrize(
    ("x_grid", "expected"),
    [
        ("ticks", {"type": "ticks", "enabled": True}),
        ("lines", {"type": "lines", "enabled": True}),
        ("on", {"type": "lines", "enabled": True}),
        (True, {"type": "lines", "enabled": True}),
        (GridDisplay.TICKS, {"type": "ticks", "enabled": True}),
        ("off", {"type": "", "enabled": False}),
        (False, {"type": "", "enabled": False}),
    ],
)
def test_x_grid_is_written_to_grid_lines_x(x_grid: object, expected: dict) -> None:
    """grid-lines-x is the key Datawrapper draws from."""
    assert _written(x_grid)["grid-lines-x"] == expected


def test_x_grid_unset_writes_nothing() -> None:
    """With x_grid set to None, grid-lines-x is not written."""
    assert "grid-lines-x" not in _written(None)


@pytest.mark.parametrize(
    ("grid_lines_x", "expected"),
    [
        ({"type": "ticks", "enabled": True}, "ticks"),
        ({"type": "lines", "enabled": True}, "lines"),
        ({"type": "ticks", "enabled": False}, "off"),
        ({"type": "", "enabled": True}, "off"),
        ({"type": "", "enabled": False}, "off"),
    ],
)
def test_x_grid_is_read_from_grid_lines_x(grid_lines_x: dict, expected: str) -> None:
    """The x grid comes from grid-lines-x."""
    assert _read({"grid-lines-x": grid_lines_x})["x_grid"] == expected


def test_x_grid_key_is_ignored_when_reading() -> None:
    """Datawrapper ignores x-grid for column charts, so reading must too."""
    assert "x_grid" not in _read({"x-grid": "ticks"})
    assert (
        _read({"x-grid": "ticks", "grid-lines-x": {"type": "", "enabled": False}})[
            "x_grid"
        ]
        == "off"
    )


def test_y_grid_key_alone_leaves_y_grid_unset() -> None:
    """A response with only y-grid draws the same as none, so y_grid stays unset."""
    assert "y_grid" not in _read({"y-grid": "off"})


@pytest.mark.parametrize("x_grid", ["ticks", "lines"])
def test_x_grid_survives_a_save_and_read(x_grid: str) -> None:
    """ticks and lines come back unchanged."""
    chart = ColumnChart(title="t", data=DATA, x_grid=x_grid)
    assert ColumnChart.deserialize_model(chart.serialize_model())["x_grid"] == x_grid


def test_x_grid_on_reads_back_as_lines() -> None:
    """ "on" is drawn as full lines, so it is read back under that name."""
    chart = ColumnChart(title="t", data=DATA, x_grid="on")
    assert ColumnChart.deserialize_model(chart.serialize_model())["x_grid"] == "lines"
