"""Functional tests for the get_chart factory function with mocked API calls."""

import json
import warnings
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from datawrapper import Datawrapper, get_chart
from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
    BaseChart,
    BulletBarChart,
    ColumnChart,
    DonutChart,
    DotPlot,
    DualAxisChart,
    ElectionDonutChart,
    GroupedBarChart,
    GroupedColumnChart,
    LineChart,
    MultipleColumnChart,
    MultipleDonutChart,
    MultipleLineChart,
    MultiplePieChart,
    PieChart,
    RangePlot,
    ScatterPlot,
    SplitBarChart,
    StackedBarChart,
    StackedColumnChart,
    SymbolMap,
    TableChart,
    WaterfallChart,
)
from datawrapper.charts.registry import CHART_CLASSES


def test_get_chart_line_chart():
    """Test get_chart returns LineChart for d3-lines type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with line chart metadata
    mock_metadata = {
        "id": "line123",
        "title": "Temperature Trends",
        "type": "d3-lines",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch.dict("os.environ", {}, clear=True),  # Clear environment variables
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(LineChart, "get") as mock_line_get,
    ):
        # Configure mock_line_get to return a LineChart instance
        mock_line_chart = LineChart(title="Temperature Trends")
        mock_line_chart.chart_id = "line123"
        mock_line_get.return_value = mock_line_chart

        # Call get_chart
        result = get_chart(chart_id="line123")

        # Verify Datawrapper client was created
        mock_client._get_chart.assert_called_once_with("line123")

        # Verify LineChart.get was called
        mock_line_get.assert_called_once_with(chart_id="line123", access_token=None)

        # Verify result is a LineChart instance
        assert isinstance(result, LineChart)
        assert result.chart_id == "line123"


def test_get_chart_bar_chart():
    """Test get_chart returns BarChart for d3-bars type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with bar chart metadata
    mock_metadata = {
        "id": "bar456",
        "title": "Sales by Region",
        "type": "d3-bars",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(BarChart, "get") as mock_bar_get,
    ):
        # Configure mock_bar_get to return a BarChart instance
        mock_bar_chart = BarChart(title="Sales by Region")
        mock_bar_chart.chart_id = "bar456"
        mock_bar_get.return_value = mock_bar_chart

        # Call get_chart
        result = get_chart(chart_id="bar456")

        # Verify result is a BarChart instance
        assert isinstance(result, BarChart)
        assert result.chart_id == "bar456"


def test_get_chart_column_chart():
    """Test get_chart returns ColumnChart for column-chart type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with column chart metadata
    mock_metadata = {
        "id": "col789",
        "title": "Monthly Revenue",
        "type": "column-chart",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(ColumnChart, "get") as mock_col_get,
    ):
        # Configure mock_col_get to return a ColumnChart instance
        mock_col_chart = ColumnChart(title="Monthly Revenue")
        mock_col_chart.chart_id = "col789"
        mock_col_get.return_value = mock_col_chart

        # Call get_chart
        result = get_chart(chart_id="col789")

        # Verify result is a ColumnChart instance
        assert isinstance(result, ColumnChart)
        assert result.chart_id == "col789"


def test_get_chart_area_chart():
    """Test get_chart returns AreaChart for d3-area type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with area chart metadata
    mock_metadata = {
        "id": "area111",
        "title": "Population Growth",
        "type": "d3-area",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(AreaChart, "get") as mock_area_get,
    ):
        # Configure mock_area_get to return an AreaChart instance
        mock_area_chart = AreaChart(title="Population Growth")
        mock_area_chart.chart_id = "area111"
        mock_area_get.return_value = mock_area_chart

        # Call get_chart
        result = get_chart(chart_id="area111")

        # Verify result is an AreaChart instance
        assert isinstance(result, AreaChart)
        assert result.chart_id == "area111"


def test_get_chart_arrow_chart():
    """Test get_chart returns ArrowChart for d3-arrow-plot type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with arrow chart metadata
    mock_metadata = {
        "id": "arrow222",
        "title": "Change Over Time",
        "type": "d3-arrow-plot",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(ArrowChart, "get") as mock_arrow_get,
    ):
        # Configure mock_arrow_get to return an ArrowChart instance
        mock_arrow_chart = ArrowChart(title="Change Over Time")
        mock_arrow_chart.chart_id = "arrow222"
        mock_arrow_get.return_value = mock_arrow_chart

        # Call get_chart
        result = get_chart(chart_id="arrow222")

        # Verify result is an ArrowChart instance
        assert isinstance(result, ArrowChart)
        assert result.chart_id == "arrow222"


def test_get_chart_multiple_column_chart():
    """Test get_chart returns MultipleColumnChart for multiple-columns type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with multiple column chart metadata
    mock_metadata = {
        "id": "multi333",
        "title": "Grouped Data",
        "type": "multiple-columns",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(MultipleColumnChart, "get") as mock_multi_get,
    ):
        # Configure mock_multi_get to return a MultipleColumnChart instance
        mock_multi_chart = MultipleColumnChart(title="Grouped Data")
        mock_multi_chart.chart_id = "multi333"
        mock_multi_get.return_value = mock_multi_chart

        # Call get_chart
        result = get_chart(chart_id="multi333")

        # Verify result is a MultipleColumnChart instance
        assert isinstance(result, MultipleColumnChart)
        assert result.chart_id == "multi333"


def test_get_chart_scatter_plot():
    """Test get_chart returns ScatterPlot for d3-scatter-plot type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with scatter plot metadata
    mock_metadata = {
        "id": "scatter444",
        "title": "Correlation Analysis",
        "type": "d3-scatter-plot",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(ScatterPlot, "get") as mock_scatter_get,
    ):
        # Configure mock_scatter_get to return a ScatterPlot instance
        mock_scatter_chart = ScatterPlot(title="Correlation Analysis")
        mock_scatter_chart.chart_id = "scatter444"
        mock_scatter_get.return_value = mock_scatter_chart

        # Call get_chart
        result = get_chart(chart_id="scatter444")

        # Verify result is a ScatterPlot instance
        assert isinstance(result, ScatterPlot)
        assert result.chart_id == "scatter444"


def test_get_chart_stacked_bar_chart():
    """Test get_chart returns StackedBarChart for d3-bars-stacked type."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with stacked bar chart metadata
    mock_metadata = {
        "id": "stacked555",
        "title": "Market Share",
        "type": "d3-bars-stacked",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(StackedBarChart, "get") as mock_stacked_get,
    ):
        # Configure mock_stacked_get to return a StackedBarChart instance
        mock_stacked_chart = StackedBarChart(title="Market Share")
        mock_stacked_chart.chart_id = "stacked555"
        mock_stacked_get.return_value = mock_stacked_chart

        # Call get_chart
        result = get_chart(chart_id="stacked555")

        # Verify result is a StackedBarChart instance
        assert isinstance(result, StackedBarChart)
        assert result.chart_id == "stacked555"


def test_get_chart_grouped_bar_chart():
    """Test get_chart returns GroupedBarChart (not BarChart) for d3-bars-grouped."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "group1",
        "title": "Meat eaten",
        "type": "d3-bars-grouped",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(GroupedBarChart, "get") as mock_grouped_get,
    ):
        mock_grouped_chart = GroupedBarChart(title="Meat eaten")
        mock_grouped_chart.chart_id = "group1"
        mock_grouped_get.return_value = mock_grouped_chart

        result = get_chart(chart_id="group1")

        assert isinstance(result, GroupedBarChart)
        assert not isinstance(result, BarChart)
        assert result.chart_id == "group1"


def test_get_chart_dual_axis_chart():
    """Test get_chart returns DualAxisChart for dual-axis."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "dual1",
        "title": "Rainfall and temperature",
        "type": "dual-axis",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(DualAxisChart, "get") as mock_dual_get,
    ):
        mock_dual_chart = DualAxisChart(title="Rainfall and temperature")
        mock_dual_chart.chart_id = "dual1"
        mock_dual_get.return_value = mock_dual_chart

        result = get_chart(chart_id="dual1")

        assert isinstance(result, DualAxisChart)
        assert result.chart_id == "dual1"


def test_get_chart_waterfall_chart():
    """Test get_chart returns WaterfallChart for waterfall."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "water1",
        "title": "Stock",
        "type": "waterfall",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(WaterfallChart, "get") as mock_waterfall_get,
    ):
        mock_chart = WaterfallChart(title="Stock")
        mock_chart.chart_id = "water1"
        mock_waterfall_get.return_value = mock_chart

        result = get_chart(chart_id="water1")

        assert isinstance(result, WaterfallChart)
        assert result.chart_id == "water1"


def test_get_chart_dot_plot():
    """Test get_chart returns DotPlot for d3-dot-plot."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "dots1",
        "title": "Median age",
        "type": "d3-dot-plot",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(DotPlot, "get") as mock_dot_get,
    ):
        mock_dot_chart = DotPlot(title="Median age")
        mock_dot_chart.chart_id = "dots1"
        mock_dot_get.return_value = mock_dot_chart

        result = get_chart(chart_id="dots1")

        assert isinstance(result, DotPlot)
        assert result.chart_id == "dots1"


def test_get_chart_stacked_column_chart():
    """Test get_chart returns StackedColumnChart (not ColumnChart) for stacked-column-chart."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "stkc1",
        "title": "Spending",
        "type": "stacked-column-chart",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(StackedColumnChart, "get") as mock_stacked_get,
    ):
        mock_stacked_chart = StackedColumnChart(title="Spending")
        mock_stacked_chart.chart_id = "stkc1"
        mock_stacked_get.return_value = mock_stacked_chart

        result = get_chart(chart_id="stkc1")

        assert isinstance(result, StackedColumnChart)
        assert not isinstance(result, ColumnChart)
        assert result.chart_id == "stkc1"


def test_get_chart_split_bar_chart():
    """Test get_chart returns SplitBarChart (not BarChart) for d3-bars-split."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "split1",
        "title": "Population",
        "type": "d3-bars-split",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(SplitBarChart, "get") as mock_split_get,
    ):
        mock_split_chart = SplitBarChart(title="Population")
        mock_split_chart.chart_id = "split1"
        mock_split_get.return_value = mock_split_chart

        result = get_chart(chart_id="split1")

        assert isinstance(result, SplitBarChart)
        assert not isinstance(result, BarChart)
        assert result.chart_id == "split1"


def test_get_chart_grouped_column_chart():
    """Test get_chart returns GroupedColumnChart (not ColumnChart) for grouped-column-chart."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "gcol1",
        "title": "Gold medals",
        "type": "grouped-column-chart",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(GroupedColumnChart, "get") as mock_grouped_get,
    ):
        mock_grouped_chart = GroupedColumnChart(title="Gold medals")
        mock_grouped_chart.chart_id = "gcol1"
        mock_grouped_get.return_value = mock_grouped_chart

        result = get_chart(chart_id="gcol1")

        assert isinstance(result, GroupedColumnChart)
        assert not isinstance(result, ColumnChart)
        assert result.chart_id == "gcol1"


def test_get_chart_bullet_bar_chart():
    """Test get_chart returns BulletBarChart (not BarChart) for d3-bars-bullet."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "bullet1",
        "title": "Planned and actual costs",
        "type": "d3-bars-bullet",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(BulletBarChart, "get") as mock_bullet_get,
    ):
        mock_bullet_chart = BulletBarChart(title="Planned and actual costs")
        mock_bullet_chart.chart_id = "bullet1"
        mock_bullet_get.return_value = mock_bullet_chart

        result = get_chart(chart_id="bullet1")

        assert isinstance(result, BulletBarChart)
        assert not isinstance(result, BarChart)
        assert result.chart_id == "bullet1"


def test_get_chart_pie_chart():
    """Test get_chart returns PieChart for d3-pies."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "pie01",
        "title": "Land use",
        "type": "d3-pies",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(PieChart, "get") as mock_pie_get,
    ):
        mock_pie_chart = PieChart(title="Land use")
        mock_pie_chart.chart_id = "pie01"
        mock_pie_get.return_value = mock_pie_chart

        result = get_chart(chart_id="pie01")

        assert isinstance(result, PieChart)
        assert result.chart_id == "pie01"


def test_get_chart_donut_chart():
    """Test get_chart returns DonutChart for d3-donuts."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "donut1",
        "title": "Land use in Germany",
        "type": "d3-donuts",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(DonutChart, "get") as mock_donut_get,
    ):
        mock_donut_chart = DonutChart(title="Land use in Germany")
        mock_donut_chart.chart_id = "donut1"
        mock_donut_get.return_value = mock_donut_chart

        result = get_chart(chart_id="donut1")

        assert isinstance(result, DonutChart)
        assert result.chart_id == "donut1"


def test_get_chart_election_donut_chart():
    """Test get_chart returns ElectionDonutChart for election-donut-chart."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "elect1",
        "title": "Seats won",
        "type": "election-donut-chart",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(ElectionDonutChart, "get") as mock_get,
    ):
        mock_chart = ElectionDonutChart(title="Seats won")
        mock_chart.chart_id = "elect1"
        mock_get.return_value = mock_chart

        result = get_chart(chart_id="elect1")

        assert isinstance(result, ElectionDonutChart)
        assert result.chart_id == "elect1"


def test_get_chart_range_plot():
    """Test get_chart returns RangePlot for d3-range-plot."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "range1",
        "title": "Pay gap",
        "type": "d3-range-plot",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(RangePlot, "get") as mock_range_get,
    ):
        mock_range_chart = RangePlot(title="Pay gap")
        mock_range_chart.chart_id = "range1"
        mock_range_get.return_value = mock_range_chart

        result = get_chart(chart_id="range1")

        assert isinstance(result, RangePlot)
        assert result.chart_id == "range1"


def test_get_chart_with_access_token():
    """Test get_chart passes access_token to both Datawrapper and chart class."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response
    mock_metadata = {
        "id": "token666",
        "title": "Test Chart",
        "type": "d3-lines",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client) as mock_dw_class,
        patch.object(LineChart, "get") as mock_line_get,
    ):
        # Configure mock_line_get to return a LineChart instance
        mock_line_chart = LineChart(title="Test Chart")
        mock_line_chart.chart_id = "token666"
        mock_line_get.return_value = mock_line_chart

        # Call get_chart with custom access token
        result = get_chart(chart_id="token666", access_token="custom_token")

        # Verify Datawrapper was initialized with access token
        mock_dw_class.assert_called_once_with(access_token="custom_token")

        # Verify LineChart.get was called with access token
        mock_line_get.assert_called_once_with(
            chart_id="token666", access_token="custom_token"
        )

        # Verify result
        assert isinstance(result, LineChart)
        assert result.chart_id == "token666"


def test_get_chart_missing_type():
    """Test get_chart raises ValueError when chart has no type field."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response without type field
    mock_metadata = {
        "id": "notype777",
        "title": "Test Chart",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with patch("datawrapper.Datawrapper", return_value=mock_client):
        # Call get_chart should raise ValueError
        with pytest.raises(ValueError, match="has no type field in metadata"):
            get_chart(chart_id="notype777")


def test_get_chart_unsupported_type_returns_base_chart():
    """Test get_chart returns BaseChart for unsupported but valid chart types."""
    # Create a mock Datawrapper client
    mock_client = MagicMock(spec=Datawrapper)

    # Mock get_chart response with an unsupported type
    mock_metadata = {
        "id": "unsupported888",
        "title": "Test Chart",
        "type": "d3-maps",
        "metadata": {"visualize": {}},
    }
    mock_client._get_chart.return_value = mock_metadata

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(BaseChart, "get") as mock_base_get,
    ):
        mock_chart = BaseChart(chart_type="d3-maps", title="Test Chart")
        mock_chart.chart_id = "unsupported888"
        mock_base_get.return_value = mock_chart

        with pytest.warns(
            UserWarning, match="does not have a dedicated datawrapper class"
        ):
            result = get_chart(chart_id="unsupported888")

    assert isinstance(result, BaseChart)
    assert result.chart_id == "unsupported888"
    mock_base_get.assert_called_once_with(chart_id="unsupported888", access_token=None)


def test_get_chart_all_supported_types():
    """Test that all supported chart types are correctly mapped."""
    supported_types = CHART_CLASSES

    for chart_type, expected_class in supported_types.items():
        # The mapped class must accept the API type, or its real .get() raises
        # a chart type mismatch that the mocked .get() below would hide.
        expected_class._validate_chart_type(chart_type)

        # Create a mock Datawrapper client
        mock_client = MagicMock(spec=Datawrapper)

        # Mock get_chart response
        mock_metadata = {
            "id": f"test_{chart_type}",
            "title": f"Test {chart_type}",
            "type": chart_type,
            "metadata": {"visualize": {}},
        }
        mock_client._get_chart.return_value = mock_metadata

        with (
            patch("datawrapper.Datawrapper", return_value=mock_client),
            patch.object(expected_class, "get") as mock_get,
        ):
            # Configure mock_get to return an instance of the expected class
            mock_chart = expected_class(title=f"Test {chart_type}")
            mock_chart.chart_id = f"test_{chart_type}"
            mock_get.return_value = mock_chart

            # Call get_chart
            result = get_chart(chart_id=f"test_{chart_type}")

            # Verify result is an instance of the expected class
            assert isinstance(result, expected_class)
            assert result.chart_id == f"test_{chart_type}"


def _mock_api_client(chart_metadata: dict, csv: str) -> MagicMock:
    """Build a client that serves one chart's metadata and data."""
    mock_client = MagicMock()
    mock_client._CHARTS_URL = "https://api.datawrapper.de/v3/charts"
    mock_client._get_chart.return_value = chart_metadata
    mock_client.get.side_effect = lambda url: (
        csv if url.endswith("/data") else chart_metadata
    )
    return mock_client


def test_get_chart_multiple_column_sample_without_mocked_get():
    """A real multiple-columns chart resolves to MultipleColumnChart end to end."""
    samples = Path(__file__).parent.parent / "samples" / "multiple_column"
    with Path(samples / "jobs.json").open(encoding="utf-8") as f:
        chart_metadata = json.load(f)["chart"]["crdt"]["data"]
    with Path(samples / "jobs.csv").open(encoding="utf-8") as f:
        csv = f.read()
    mock_client = _mock_api_client(chart_metadata, csv)

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch("datawrapper.charts.base.Datawrapper", return_value=mock_client),
        warnings.catch_warnings(),
    ):
        warnings.simplefilter("error", UserWarning)
        result = get_chart(chart_id="test-id", access_token="test-token")

    assert type(result) is MultipleColumnChart
    assert result.chart_type == "multiple-columns"


def test_get_chart_multiple_line_sample_without_mocked_get():
    """A real multiple-lines chart resolves to MultipleLineChart end to end."""
    samples = Path(__file__).parent.parent / "samples" / "multiple_line"
    with Path(samples / "bike-sales.json").open(encoding="utf-8") as f:
        chart_metadata = json.load(f)["chart"]["crdt"]["data"]
    with Path(samples / "bike-sales.csv").open(encoding="utf-8") as f:
        csv = f.read()
    mock_client = _mock_api_client(chart_metadata, csv)

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch("datawrapper.charts.base.Datawrapper", return_value=mock_client),
        warnings.catch_warnings(),
    ):
        warnings.simplefilter("error", UserWarning)
        result = get_chart(chart_id="test-id", access_token="test-token")

    assert type(result) is MultipleLineChart
    assert result.chart_type == "multiple-lines"


def test_get_chart_multiple_pie_sample_without_mocked_get():
    """A real multiple-pies chart resolves to MultiplePieChart end to end."""
    samples = Path(__file__).parent.parent / "samples" / "multiple_pie"
    with Path(samples / "women-mps-europe.json").open(encoding="utf-8") as f:
        chart_metadata = json.load(f)["chart"]["crdt"]["data"]
    with Path(samples / "women-mps-europe.csv").open(encoding="utf-8") as f:
        csv = f.read()
    mock_client = _mock_api_client(chart_metadata, csv)

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch("datawrapper.charts.base.Datawrapper", return_value=mock_client),
        warnings.catch_warnings(),
    ):
        warnings.simplefilter("error", UserWarning)
        result = get_chart(chart_id="test-id", access_token="test-token")

    assert type(result) is MultiplePieChart
    assert result.chart_type == "d3-multiple-pies"


def test_get_chart_table():
    """Test get_chart returns TableChart for tables."""
    chart_metadata = {
        "id": "tabl1",
        "type": "tables",
        "title": "A table",
        "metadata": {"visualize": {"striped": True}},
    }
    mock_client = _mock_api_client(chart_metadata, "label,a,b\nx,1,2\n")

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch("datawrapper.charts.base.Datawrapper", return_value=mock_client),
    ):
        result = get_chart(chart_id="tabl1", access_token="test-token")

    assert type(result) is TableChart
    assert result.striped is True


def test_get_chart_symbol_map():
    """Test get_chart returns SymbolMap for symbol maps."""
    chart_metadata = {
        "id": "symb1",
        "type": "d3-maps-symbols",
        "title": "A map",
        "metadata": {
            "axes": {"lat": "a", "lon": "b"},
            "visualize": {"basemap": "us-states"},
        },
    }
    mock_client = _mock_api_client(chart_metadata, "a,b\n40.70,-74.00\n")

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch("datawrapper.charts.base.Datawrapper", return_value=mock_client),
    ):
        result = get_chart(chart_id="symb1", access_token="test-token")

    assert type(result) is SymbolMap
    assert (result.latitude_column, result.longitude_column) == ("a", "b")


def test_get_chart_unknown_type_falls_back_to_base_chart():
    """A type with no dedicated class must not raise a type mismatch."""
    chart_metadata = {
        "id": "split123",
        "type": "made-up-map",
        "title": "A map",
        "metadata": {"visualize": {}},
    }
    mock_client = _mock_api_client(chart_metadata, "a,b\n1,2\n")

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch("datawrapper.charts.base.Datawrapper", return_value=mock_client),
        pytest.warns(UserWarning, match="does not have a dedicated datawrapper class"),
    ):
        result = get_chart(chart_id="split123", access_token="test-token")

    assert type(result) is BaseChart
    assert result.chart_type == "made-up-map"
    assert list(result.data.columns) == ["a", "b"]


def test_get_chart_multiple_donut_chart():
    """Test get_chart returns MultipleDonutChart for d3-multiple-donuts."""
    mock_client = MagicMock(spec=Datawrapper)
    mock_client._get_chart.return_value = {
        "id": "mdon1",
        "title": "Wealth shares",
        "type": "d3-multiple-donuts",
        "metadata": {"visualize": {}},
    }

    with (
        patch("datawrapper.Datawrapper", return_value=mock_client),
        patch.object(MultipleDonutChart, "get") as mock_donut_get,
    ):
        mock_donut_chart = MultipleDonutChart(title="Wealth shares")
        mock_donut_chart.chart_id = "mdon1"
        mock_donut_get.return_value = mock_donut_chart

        result = get_chart(chart_id="mdon1")

        assert isinstance(result, MultipleDonutChart)
        assert result.chart_id == "mdon1"
