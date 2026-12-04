"""Which setting Datawrapper draws the grids of a stacked column chart from.

Checked against the live Datawrapper API in December 2026, by rendering one
throwaway chart and changing each setting on its own: the picture changed when
``grid-lines`` went from true to false, and did not change for ``y-grid`` set to
"off" or ``x-grid`` set to "lines". So the class writes ``grid-lines`` and
``grid-lines-x`` and leaves the older ``y-grid`` and ``x-grid`` out.
"""

import pandas as pd
import pytest

from datawrapper.charts import StackedColumnChart

DATA = pd.DataFrame({"Layer": ["a", "b"], "2020": [1, 2], "2021": [3, 4]})


def _visualize(**settings: object) -> dict:
    """Save a chart with the given settings and return its visualize section."""
    chart = StackedColumnChart(title="t", data=DATA, **settings)
    return chart.serialize_model()["metadata"]["visualize"]


def test_the_older_grid_keys_are_not_written() -> None:
    """Datawrapper ignores y-grid and x-grid here, so they are not saved."""
    visualize = _visualize(y_grid="off", x_grid="lines")
    assert "y-grid" not in visualize
    assert "x-grid" not in visualize


@pytest.mark.parametrize(
    ("y_grid", "written"),
    [
        ("on", "show"),
        (True, True),
        (False, False),
        ("off", False),
        ("show", "show"),
    ],
)
def test_the_y_grid_is_written_to_grid_lines(y_grid: object, written: object) -> None:
    """A new chart saves "show" like Datawrapper; true and false are kept."""
    assert _visualize(y_grid=y_grid)["grid-lines"] == written


@pytest.mark.parametrize("value", [True, False, "show"])
def test_grid_lines_are_read_as_they_were_saved(value: object) -> None:
    """True, false and "show" survive reading and saving."""
    init = StackedColumnChart.deserialize_model(
        {"metadata": {"visualize": {"grid-lines": value}}}
    )
    assert init["y_grid"] == value


def test_the_x_grid_is_written_to_grid_lines_x() -> None:
    """A switched-off x grid keeps Datawrapper's own "ticks" type."""
    assert _visualize(x_grid="off")["grid-lines-x"] == {
        "type": "ticks",
        "enabled": False,
    }
    assert _visualize(x_grid="lines")["grid-lines-x"] == {
        "type": "lines",
        "enabled": True,
    }
