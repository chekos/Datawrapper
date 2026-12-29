"""The one list of chart classes that Datawrapper chart types map to.

``get_chart`` reads this list to pick a class for a chart it fetches. The test
suite reads it too, so a class added here is automatically held to every
guardrail described in ``docs/user-guide/design-notes.md``.
"""

from __future__ import annotations

from .area import AreaChart
from .arrow import ArrowChart
from .bar import BarChart
from .base import BaseChart
from .bullet_bar import BulletBarChart
from .choropleth import ChoroplethMap
from .column import ColumnChart
from .donut import DonutChart
from .dot import DotPlot
from .dual_axis import DualAxisChart
from .election_donut import ElectionDonutChart
from .grouped_bar import GroupedBarChart
from .grouped_column import GroupedColumnChart
from .line import LineChart
from .locator_map import LocatorMap
from .multiple_column import MultipleColumnChart
from .multiple_donut import MultipleDonutChart
from .multiple_line import MultipleLineChart
from .multiple_pie import MultiplePieChart
from .pie import PieChart
from .range_plot import RangePlot
from .scatter import ScatterPlot
from .split_bar import SplitBarChart
from .stacked_bar import StackedBarChart
from .stacked_column import StackedColumnChart
from .symbol_map import SymbolMap
from .table import TableChart
from .waterfall import WaterfallChart

CHART_CLASSES: dict[str, type[BaseChart]] = {
    "d3-lines": LineChart,
    "d3-bars": BarChart,
    "column-chart": ColumnChart,
    "d3-area": AreaChart,
    "d3-arrow-plot": ArrowChart,
    "multiple-columns": MultipleColumnChart,
    "multiple-lines": MultipleLineChart,
    "d3-scatter-plot": ScatterPlot,
    "d3-bars-stacked": StackedBarChart,
    "d3-bars-grouped": GroupedBarChart,
    "d3-dot-plot": DotPlot,
    "stacked-column-chart": StackedColumnChart,
    "d3-bars-split": SplitBarChart,
    "grouped-column-chart": GroupedColumnChart,
    "d3-bars-bullet": BulletBarChart,
    "d3-range-plot": RangePlot,
    "d3-pies": PieChart,
    "d3-donuts": DonutChart,
    "d3-multiple-pies": MultiplePieChart,
    "d3-multiple-donuts": MultipleDonutChart,
    "election-donut-chart": ElectionDonutChart,
    "dual-axis": DualAxisChart,
    "waterfall": WaterfallChart,
    "tables": TableChart,
    "d3-maps-choropleth": ChoroplethMap,
    "d3-maps-symbols": SymbolMap,
    "locator-map": LocatorMap,
}
"""Maps each Datawrapper chart type to the class that handles it.

Add a new chart class here, and nowhere else, to make ``get_chart`` return it.

For example, ``CHART_CLASSES["d3-bars"]`` is ``BarChart``.
"""
