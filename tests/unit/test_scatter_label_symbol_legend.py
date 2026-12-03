"""Check the scatter plot label format, shape map and stacked legend settings."""

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import ScatterPlot

DATA = pd.DataFrame({"a": [1, 2], "b": [3, 4]})


def _viz(chart: ScatterPlot) -> dict:
    """Return the saved visualize section."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_defaults_match_datawrapper() -> None:
    """A new chart saves the values Datawrapper itself uses."""
    viz = _viz(ScatterPlot(title="t", data=DATA))
    assert viz["label-format"] == "auto"
    assert viz["symbol"] == {}
    assert viz["stack-color-legend"] is False


def test_saved_under_datawrapper_keys_and_round_trip() -> None:
    """Each setting is saved under its own key and read back."""
    chart = ScatterPlot(
        title="t",
        data=DATA,
        label_format="YYYY",
        symbol={"a": 1, "b": 2},
        stack_color_legend=True,
    )
    saved = chart.serialize_model()
    viz = saved["metadata"]["visualize"]
    assert viz["label-format"] == "YYYY"
    assert viz["symbol"] == {"a": 1, "b": 2}
    assert viz["stack-color-legend"] is True
    rebuilt = ScatterPlot(**ScatterPlot.deserialize_model(saved))
    assert rebuilt.label_format == "YYYY"
    assert rebuilt.symbol == {"a": 1, "b": 2}
    assert rebuilt.stack_color_legend is True


def test_empty_symbol_list_is_read_as_empty_map() -> None:
    """Datawrapper saves an empty shape map as a list."""
    saved = ScatterPlot(title="t", data=DATA).serialize_model()
    saved["metadata"]["visualize"]["symbol"] = []
    assert ScatterPlot.deserialize_model(saved)["symbol"] == {}


def test_symbol_rejects_text_numbers() -> None:
    """Shape numbers must be whole numbers."""
    with pytest.raises(ValidationError):
        ScatterPlot(title="t", data=DATA, symbol={"a": "square"})  # ty: ignore[invalid-argument-type]
