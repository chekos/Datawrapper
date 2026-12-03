"""Check that a scatter plot's default size settings match Datawrapper's."""

import pandas as pd

from datawrapper.charts import ScatterPlot

DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4], "c": [5, 6]})


def _viz(chart: ScatterPlot) -> dict:
    """Return the saved visualize section."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_shape_size_version_is_saved() -> None:
    """Datawrapper draws a different picture when this setting is left out."""
    assert _viz(ScatterPlot(title="t", data=DATA))["shape-size-version"] == 1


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
