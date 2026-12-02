"""Check the scatter plot size legend type setting."""

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import ScatterPlot

DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4]})


def test_default_is_stacked() -> None:
    """A new chart saves the value Datawrapper itself uses."""
    chart = ScatterPlot(title="t", data=DATA)
    assert chart.size_legend_type == "stacked"
    assert chart.serialize_model()["metadata"]["visualize"]["size-legend-type"] == (
        "stacked"
    )


def test_saved_under_datawrapper_key_and_round_trips() -> None:
    """The nested choice is saved under size-legend-type and read back."""
    chart = ScatterPlot(title="t", data=DATA, size_legend_type="nested")
    saved = chart.serialize_model()
    assert saved["metadata"]["visualize"]["size-legend-type"] == "nested"
    rebuilt = ScatterPlot(**ScatterPlot.deserialize_model(saved))
    assert rebuilt.size_legend_type == "nested"


def test_rejects_unknown_choice() -> None:
    """A value Datawrapper does not know is refused."""
    with pytest.raises(ValidationError):
        ScatterPlot(title="t", data=DATA, size_legend_type="sideways")  # ty: ignore[invalid-argument-type]
