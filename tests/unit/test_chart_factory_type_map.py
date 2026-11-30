"""get_chart picks the right chart class for every Datawrapper type it knows."""

import pytest

from datawrapper import Datawrapper, get_chart
from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
    BaseChart,
    ColumnChart,
    LineChart,
    MultipleColumnChart,
    ScatterPlot,
    StackedBarChart,
)

TYPE_MAP = {
    "d3-lines": LineChart,
    "d3-bars": BarChart,
    "column-chart": ColumnChart,
    "d3-area": AreaChart,
    "d3-arrow-plot": ArrowChart,
    "d3-bars-split": MultipleColumnChart,
    "d3-scatter-plot": ScatterPlot,
    "d3-bars-stacked": StackedBarChart,
}


@pytest.fixture
def served_type(monkeypatch):
    """Make the client report a chart type and make every class's get() return itself."""
    served = {}
    monkeypatch.setattr(
        Datawrapper, "get_chart", lambda self, chart_id: {"type": served["type"]}
    )
    for cls in [*TYPE_MAP.values(), BaseChart]:
        monkeypatch.setattr(
            cls, "get", classmethod(lambda klass, chart_id, access_token=None: klass)
        )
    return served


@pytest.mark.parametrize(("chart_type", "expected"), TYPE_MAP.items())
def test_known_type_returns_its_class(served_type, chart_type, expected):
    """Each known type is handed to exactly its own class."""
    served_type["type"] = chart_type
    assert get_chart("abc12", access_token="t") is expected


def test_unknown_type_falls_back_to_base_chart_with_warning(served_type):
    """A type without its own class warns and falls back to BaseChart."""
    served_type["type"] = "d3-maps-choropleth"
    with pytest.warns(UserWarning, match="d3-maps-choropleth"):
        assert get_chart("abc12", access_token="t") is BaseChart
