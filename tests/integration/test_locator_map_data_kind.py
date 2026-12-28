"""A locator map's data is a JSON file, never a table."""

import pandas as pd
import pytest

from datawrapper import BaseChart

MARKERS = '{"markers": []}'


@pytest.mark.parametrize("table", [pd.DataFrame({"a": [1]}), [{"a": 1}]])
def test_table_is_refused(table: object) -> None:
    """A table with rows cannot replace the marker file."""
    chart = BaseChart(chart_type="locator-map", data=MARKERS)
    with pytest.raises(ValueError, match="JSON text"):
        chart.data = table


def test_locator_map_says_its_data_is_json() -> None:
    """The setting Datawrapper reads to take the upload as JSON is sent."""
    chart = BaseChart(chart_type="locator-map", title="x", data=MARKERS)
    assert chart.serialize_model()["metadata"]["data"]["json"] is True


def test_table_chart_types_do_not_say_json() -> None:
    """Other chart types are left as they were."""
    chart = BaseChart(chart_type="d3-lines", title="x")
    assert "json" not in chart.serialize_model()["metadata"]["data"]
