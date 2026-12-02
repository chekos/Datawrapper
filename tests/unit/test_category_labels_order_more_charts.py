"""Category labels, order and color key exclusions on more chart types."""

import pandas as pd
import pytest

from datawrapper.charts import ArrowChart, MultipleColumnChart, StackedBarChart

DATA = pd.DataFrame({"Name": ["a", "b"], "Start": [1, 2], "End": [3, 4]})
LABELS = {"Start": "The start", "End": "The end"}
ORDER = ["End", "Start"]
CHARTS = [StackedBarChart, ArrowChart, MultipleColumnChart]


def _color_category(chart) -> dict:
    """Return the saved color-category block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]["color-category"]


def _read_back(cls, chart):
    """Read a chart's saved output back into constructor values."""
    return cls.deserialize_model(
        {"id": "abc12", "title": "t", "type": "x", **chart.serialize_model()}
    )


@pytest.mark.parametrize("cls", CHARTS)
def test_labels_and_order_are_saved(cls):
    """Labels and order are saved under the keys Datawrapper reads."""
    chart = cls(title="t", data=DATA, category_labels=LABELS, category_order=ORDER)
    block = _color_category(chart)
    assert block["categoryLabels"] == LABELS
    assert block["categoryOrder"] == ORDER


@pytest.mark.parametrize("cls", CHARTS)
def test_labels_and_order_round_trip(cls):
    """Labels and order read back to the values that were saved."""
    chart = cls(title="t", data=DATA, category_labels=LABELS, category_order=ORDER)
    restored = _read_back(cls, chart)
    assert restored["category_labels"] == LABELS
    assert restored["category_order"] == ORDER


@pytest.mark.parametrize("cls", CHARTS)
def test_unset_fields_leave_saved_block_unchanged(cls):
    """With nothing set, the block holds only the color map, as before."""
    assert _color_category(cls(title="t", data=DATA)) == {"map": {}}
    colored = cls(title="t", data=DATA, color_category={"a": "#ff0000"})
    assert _color_category(colored) == {"map": {"a": "#ff0000"}}


def test_multiple_column_exclude_from_color_key():
    """MultipleColumnChart saves and reads back excludeFromKey."""
    chart = MultipleColumnChart(title="t", data=DATA, exclude_from_color_key=["End"])
    assert _color_category(chart)["excludeFromKey"] == ["End"]
    restored = _read_back(MultipleColumnChart, chart)
    assert restored["exclude_from_color_key"] == ["End"]
