"""Check that a scatter plot's default size settings match Datawrapper's."""

from typing import Any

import pandas as pd
import pytest

from datawrapper.charts import ScatterPlot

DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4], "c": [5, 6]})


def _viz(chart: ScatterPlot) -> dict:
    """Return the saved visualize section."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_shape_size_version_is_saved() -> None:
    """Datawrapper draws a different picture when this setting is left out."""
    assert _viz(ScatterPlot(title="t", data=DATA))["shape-size-version"] == 1


def _read_with(saved: dict[str, Any]) -> ScatterPlot:
    """Read a scatter plot whose saved point size scale is replaced.

    Args:
        saved: What the saved chart holds for ``shape-size-version``. Empty when
            the setting is missing.

    Returns:
        The chart as the library reads it.

    Examples:
        >>> _read_with({}).shape_size_version
    """
    response = ScatterPlot(title="t", data=DATA, fixed_size=6.5).serialize_model()
    del response["metadata"]["visualize"]["shape-size-version"]
    response["metadata"]["visualize"].update(saved)
    return ScatterPlot(**ScatterPlot.deserialize_model(response))


@pytest.mark.parametrize(
    "saved",
    [{}, {"shape-size-version": None}],
    ids=["missing", "null"],
)
def test_a_chart_with_no_scale_is_not_given_one(saved: dict[str, Any]) -> None:
    """Older charts have no scale. Adding one makes their points smaller (#1051)."""
    chart = _read_with(saved)
    assert chart.shape_size_version is None
    assert _viz(chart).get("shape-size-version") is None
    assert _viz(chart)["fixed-size"] == 6.5


@pytest.mark.parametrize("version", [0, 1, 2])
def test_a_saved_scale_is_kept(version: int) -> None:
    """A chart that has a scale keeps it when it is saved again."""
    chart = _read_with({"shape-size-version": version})
    assert _viz(chart)["shape-size-version"] == version


def test_none_leaves_the_scale_out() -> None:
    """None means the setting is not saved."""
    chart = ScatterPlot(title="t", data=DATA, shape_size_version=None)
    assert "shape-size-version" not in _viz(chart)


def test_no_size_column_saves_fixed() -> None:
    """Without a size column the size mode stays fixed."""
    assert _viz(ScatterPlot(title="t", data=DATA))["size"] == "fixed"


def test_size_column_alone_saves_dynamic() -> None:
    """A size column with no chosen mode is saved as dynamic, as Datawrapper does."""
    chart = ScatterPlot(title="t", data=DATA, size_column="c")
    assert _viz(chart)["size"] == "dynamic"
    assert _viz(chart)["max-size"] == 10


def test_explicit_fixed_is_kept_with_size_column() -> None:
    """Choosing fixed on purpose is respected."""
    chart = ScatterPlot(title="t", data=DATA, size_column="c", size="fixed")
    assert _viz(chart)["size"] == "fixed"


def test_size_column_set_later_saves_dynamic() -> None:
    """Setting the size column after creating the chart behaves the same."""
    chart = ScatterPlot(title="t", data=DATA)
    chart.size_column = "c"
    assert _viz(chart)["size"] == "dynamic"


def test_round_trip_keeps_version_and_size() -> None:
    """Saved values are read back."""
    chart = ScatterPlot(title="t", data=DATA, size_column="c", shape_size_version=2)
    rebuilt = ScatterPlot(**ScatterPlot.deserialize_model(chart.serialize_model()))
    assert rebuilt.shape_size_version == 2
    assert rebuilt.size == "dynamic"
