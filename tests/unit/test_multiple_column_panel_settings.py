"""Panel layout, titles, order, scales and highlights on multiple column charts."""

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import MultipleColumnChart

DATA = pd.DataFrame({"Year": ["2019", "2020"], "A": [1, 2], "B": [3, 4]})
HIGHLIGHT = {"element": {"key": "2020", "column": "A"}, "settings": {"showValue": True}}


def _visualize(chart) -> dict:
    """Return the saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def _read_back(chart) -> dict:
    """Read a chart's saved output back into constructor values."""
    return MultipleColumnChart.deserialize_model(
        {"id": "abc12", "title": "t", "type": "x", **chart.serialize_model()}
    )


def test_defaults_match_datawrapper():
    """A new chart saves the values Datawrapper itself starts with."""
    saved = _visualize(MultipleColumnChart(title="t", data=DATA))
    assert saved["independentYScales"] == {"enabled": False, "rounded": True}
    assert saved["colorPanelTitles"] is False
    assert saved["panelSortIndexes"] == {}
    assert saved["highlights"] == []
    assert saved["gridRowHeightMode"] == "fixed"
    assert saved["gridRowHeightRatio"] == 1


def test_settings_are_saved_under_datawrappers_keys():
    """Each setting is written under the key Datawrapper reads."""
    chart = MultipleColumnChart(
        title="t",
        data=DATA,
        independent_y_scales=True,
        independent_y_scales_rounded=False,
        color_panel_titles=True,
        panel_sort_indexes={"A": 1, "B": 0},
        highlights=[HIGHLIGHT],
        grid_row_height_mode="ratio",
        grid_row_height_ratio=0.5,
    )
    saved = _visualize(chart)
    assert saved["independentYScales"] == {"enabled": True, "rounded": False}
    assert saved["colorPanelTitles"] is True
    assert saved["panelSortIndexes"] == {"A": 1, "B": 0}
    assert saved["highlights"] == [HIGHLIGHT]
    assert saved["gridRowHeightMode"] == "ratio"
    assert saved["gridRowHeightRatio"] == 0.5


def test_settings_round_trip():
    """The settings read back to the values that were saved."""
    chart = MultipleColumnChart(
        title="t",
        data=DATA,
        independent_y_scales=True,
        independent_y_scales_rounded=False,
        color_panel_titles=True,
        panel_sort_indexes={"A": 1, "B": 0},
        highlights=[HIGHLIGHT],
        grid_row_height_mode="ratio",
        grid_row_height_ratio=2,
    )
    back = _read_back(chart)
    assert back["independent_y_scales"] is True
    assert back["independent_y_scales_rounded"] is False
    assert back["color_panel_titles"] is True
    assert back["panel_sort_indexes"] == {"A": 1, "B": 0}
    assert back["highlights"] == [HIGHLIGHT]
    assert back["grid_row_height_mode"] == "ratio"
    assert back["grid_row_height_ratio"] == 2


@pytest.mark.parametrize("flag", [True, False])
def test_plain_true_or_false_is_read(flag):
    """Charts that saved independentYScales as a plain true or false still load."""
    saved = MultipleColumnChart(title="t", data=DATA).serialize_model()
    saved["metadata"]["visualize"]["independentYScales"] = flag
    back = MultipleColumnChart.deserialize_model(
        {"id": "abc12", "title": "t", "type": "x", **saved}
    )
    assert back["independent_y_scales"] is flag


def test_row_height_mode_rejects_other_values():
    """Only "fixed" and "ratio" are accepted."""
    with pytest.raises(ValidationError):
        MultipleColumnChart(title="t", data=DATA, grid_row_height_mode="tall")
