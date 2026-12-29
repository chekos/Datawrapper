"""Every setting on every chart class survives a save and a read back.

For each chart class, the test walks the class's own list of fields (so a new
field is picked up automatically). It sets one field at a time to a value that
differs from its default, writes the chart with ``serialize_model()``, reads
that output back with ``deserialize_model()``, and checks the field still holds
the same value.

Fields that are known to fail are marked as expected failures that point at
their issue. They are "strict", so when a fix lands the test fails until the
marker is removed.

If a new field fails here, either the save and read code is missing it (fix
that), or the generic test value is wrong for it (add an entry to
``VALUE_OVERRIDES``).
"""

import enum
import types
import typing
from typing import Any

import pandas as pd
import pytest
from pydantic import BaseModel

from datawrapper import (
    ComputedColumn,
    MapArrowStyle,
    MapClustering,
    MapClusterTooltip,
    MapColorLegend,
    MapColorScale,
    MapInset,
    MapPattern,
    MapPatternLegend,
    MapPatterns,
    MapPlaceLabel,
    MapSearch,
    MapSizeLegend,
    MapSymbolStroke,
)
from datawrapper.charts import (
    AreaChart,
    CustomIcon,
    HighlightedRegion,
    InsetBoundary,
    LocatorInset,
    LocatorKey,
    LocatorKeyItem,
    LocatorMap,
    MapLayers,
    MapView,
    RegionHighlight,
    ScatterCustomLine,
)
from datawrapper.charts.arrow import (
    ArrowRangeAnnotation,
    ArrowTextAnnotation,
    StoredConnectorArrowTextAnnotation,
)
from datawrapper.charts.bar import BarOverlay
from datawrapper.charts.base import BaseChart
from datawrapper.charts.dual_axis import DualAxisTextAnnotation, DualAxisValueLabels
from datawrapper.charts.line import AreaFill, Line
from datawrapper.charts.models import (
    RangeAnnotation,
    RowRangeAnnotation,
    TextAnnotation,
)
from datawrapper.charts.models.text_annotations import RowTextAnnotation
from datawrapper.charts.multiple_column import (
    MultipleColumnPanel,
    MultipleColumnRangeAnnotation,
    MultipleColumnTextAnnotation,
)
from datawrapper.charts.multiple_line import (
    MultipleLineAreaFill,
    MultipleLineSymbols,
)
from datawrapper.charts.split_bar import (
    SplitBarRangeAnnotation,
    SplitBarTextAnnotation,
)
from datawrapper.charts.table import (
    MiniColumn,
    MiniLine,
    TableBar,
    TableColumn,
    TableHeader,
    TableHeatmap,
    TableLegend,
    TableRow,
    TableTextStyle,
)
from tests.registry import CLASSES

CHART_CLASSES: list[type[BaseChart]] = CLASSES

# A locator map has markers instead of a table.
NO_TABLE: set[type[BaseChart]] = {LocatorMap}

DATA = pd.DataFrame({"a": ["x", "y"], "b": [1, 2], "c": [3, 4]})

# Fields that are deliberately not part of what is saved as the chart's
# settings, with the reason.
SKIPPED_FIELDS = {
    "chart_type": "fixed by the chart class; it is the chart's identity, not a setting",
    "data": "uploaded and downloaded as a separate step, not in the settings",
    "transformations": "saved with the data, not in the visualize settings",
    "chart_id": "assigned by Datawrapper after the chart is created",
    "raw_metadata": "a copy of the response the chart was read from",
    "forkable": "decided by the account on Datawrapper, not saved from the chart",
    "markers": "uploaded and downloaded as the marker file, not in the settings",
    "custom_basemap": "uploaded as a file of its own, not in the settings",
}

# Fields that fail today, keyed by (chart class name, field name).
KNOWN_FAILURES = {}

# Test values for fields where a value made from the type alone would not be
# meaningful (for example a color, or text that has to look like a list).
VALUE_OVERRIDES: dict[str, Any] = {
    "computed_columns": [ComputedColumn(name="Total", formula="b + c")],
    "area_opacity": 0.3,
    "opacity": 0.5,
    "base_color": "#123456",
    "area_separator_color": "#654321",
    "color_outline": "#123456",
    "negative_color": "#aa0000",
    "language": "fr-FR",
    "overlays": [BarOverlay(to_column="b")],
    "custom_line": ScatterCustomLine(pt_from=(1, 2), pt_to=("a", 4), unlimited=True),
    "lines": [Line(column="b", title="Bee")],
    "area_fills": [AreaFill(from_column="b", to_column="c")],
    "custom_area_fills": [AreaFill(from_column="b", to_column="c")],
    "panels": [MultipleColumnPanel(column="b", title="Bee")],
    "category_order": ["p", "q"],
    "exclude_from_color_key": ["p", "q"],
    "highlighted_series": ["p", "q"],
    "symbol": {"p": 1},
}

# Test values that only apply to one chart class, keyed by (class name, field).
CLASS_VALUE_OVERRIDES: dict[tuple[str, str], Any] = {
    # Column charts read the y grid as on or off only (see test_y_grid_keys.py).
    ("ColumnChart", "y_grid"): False,
    # "on" is saved as full "lines", so it would read back as "lines".
    ("ColumnChart", "x_grid"): "ticks",
    ("StackedColumnChart", "y_grid"): False,
    ("StackedColumnChart", "x_grid"): "ticks",
    ("MultipleColumnChart", "highlights"): [
        {"element": {"key": "x", "column": "b"}, "settings": {"showValue": True}}
    ],
    ("MultipleColumnChart", "panel_sort_indexes"): {"b": 1, "c": 0},
    ("MultipleColumnChart", "text_annotations"): [
        MultipleColumnTextAnnotation(text="Note", x="2020", y=5)
    ],
    ("MultipleColumnChart", "range_annotations"): [
        # This class writes an id of "temp-<position>"; give it that id up front.
        MultipleColumnRangeAnnotation(id="temp-0", type="x", x0="2019", x1="2020")
    ],
}
# The sort column has to be one of DATA's columns.
CLASS_VALUE_OVERRIDES[("TableChart", "sort_by")] = "b"
CLASS_VALUE_OVERRIDES[("TableChart", "columns")] = [
    TableColumn(
        column="b",
        width=0.3,
        format="0.0",
        heatmap=True,
        background_colors={"1": 2},
        bar=TableBar(
            color=1,
            negative_color="#c71e1d",
            style="slim",
            range_min=-5.0,
            range_max=10.5,
            show_background=False,
            color_by="a",
            category_colors={"x": "#000000"},
        ),
        mini_chart=MiniLine(
            title="Trend",
            height=30,
            color=2,
            range_min=-5.0,
            range_max=10.5,
            line_width=1.5,
            area=True,
            first_dot=False,
            last_dot=False,
            label_difference=True,
            format="0.0",
        ),
    ),
    TableColumn(column="c", mini_chart=MiniColumn(negative_color="#c71e1d")),
]
CLASS_VALUE_OVERRIDES[("TableChart", "rows")] = [
    TableRow(row=0, format="0.0", move_to="bottom", border_top="1px", sticky=True)
]
CLASS_VALUE_OVERRIDES[("TableChart", "heatmap")] = TableHeatmap(
    colors=["#ffffff", "#c71e1d"],
    custom_stops=[1.0, 2.5],
    range_min=-5.0,
    range_max=10.5,
    range_center=0.0,
    interpolation="natural-9",
    mode="discrete",
    value_tooltips=True,
)
CLASS_VALUE_OVERRIDES[("ChoroplethMap", "color_scale")] = MapColorScale(
    colors=["#ffffff", "#c71e1d"],
    custom_stops=[1.0, 2.5],
    range_min=-5.0,
    range_max=10.5,
    range_center=0.0,
    interpolation="quantiles-3",
    mode="discrete",
    category_colors={"p": "#c71e1d", "q": 2},
    category_order=["q", "p"],
    category_labels={"p": "Pea"},
    exclude_from_key=["q"],
)
CLASS_VALUE_OVERRIDES[("ChoroplethMap", "color_legend")] = MapColorLegend(
    enabled=False,
    position="inside-left-top",
    orientation="vertical",
    size=200.0,
    # custom_labels need a stepped scale, so the map tests cover them.
    custom_labels=[],
    label_min="a",
    label_center="b",
    label_max="c",
    title="Percent",
    reverse=True,
    format="0.0",
    hide_items=[1],
)
CLASS_VALUE_OVERRIDES[("ChoroplethMap", "place_labels")] = [
    MapPlaceLabel(
        text="Oslo",
        longitude=10.5,
        latitude=59.5,
        kind="capital",
        align="tl",
        visible=False,
        inverted=True,
    )
]
# A globe is not checked for zoom or cropping.
CLASS_VALUE_OVERRIDES[("ChoroplethMap", "inset_map")] = MapInset(
    kind="globe",
    position="top-right",
    size=90.0,
    offset_x=2.0,
    offset_y=3.5,
    inner_borders=True,
)
CLASS_VALUE_OVERRIDES[("ChoroplethMap", "patterns")] = MapPatterns(
    # The map tests cover patterns that are switched on, which need a column.
    enabled=False,
    opacity=40.0,
    color="greyscale-2",
    styles={"a": MapPattern(direction="vertical", width=2.0, gap=4.0, label="A")},
    order=["a"],
)
CLASS_VALUE_OVERRIDES[("ChoroplethMap", "pattern_legend")] = MapPatternLegend(
    enabled=False,
    position="inside-right-top",
    follow_color_legend=False,
    size=120.0,
    orientation="vertical",
    title="Status",
    show_title=False,
)
# The settings that maps share take the same values on every map class.
for _name in ("color_scale", "color_legend", "place_labels", "inset_map"):
    CLASS_VALUE_OVERRIDES[("SymbolMap", _name)] = CLASS_VALUE_OVERRIDES[
        ("ChoroplethMap", _name)
    ]
CLASS_VALUE_OVERRIDES[("SymbolMap", "symbol_opacity")] = 0.5
CLASS_VALUE_OVERRIDES[("SymbolMap", "symbol_stroke")] = MapSymbolStroke(
    enabled=False, mode="same", color="#c71e1d", opacity=0.5
)
CLASS_VALUE_OVERRIDES[("SymbolMap", "size_legend")] = MapSizeLegend(
    enabled=False,
    position="inside-left-top",
    layout="nested",
    values=[1.0, 2.5],
    title="People",
    title_position="above",
    title_width=120.0,
    format="0a",
    label_position="below",
    offset_x=2.0,
    offset_y=3.0,
    show_values=False,
    positive_title="Up",
    negative_title="Down",
)
CLASS_VALUE_OVERRIDES[("SymbolMap", "arrows")] = MapArrowStyle(
    angle_type="opposite", opposed_angle=25.0, symmetric_angle=40.0
)
CLASS_VALUE_OVERRIDES[("SymbolMap", "clustering")] = MapClustering(
    enabled=False,
    kind="hexbin",
    aggregation="sum",
    color_aggregation="first",
    color="#c71e1d",
    size=30.0,
    grid_size=20.0,
    iterations=2.0,
    tolerance=-0.5,
    show_count=True,
)
CLASS_VALUE_OVERRIDES[("SymbolMap", "cluster_tooltip")] = MapClusterTooltip(
    sticky=True, title="A", body="B", migrated=True
)
CLASS_VALUE_OVERRIDES[("SymbolMap", "search")] = MapSearch(
    column="a",
    additional_columns=["b"],
    placeholder="Find",
    position="bottom-left",
)
CLASS_VALUE_OVERRIDES[("SymbolMap", "symbol_gradient")] = {"domain": [0, 1]}
CLASS_VALUE_OVERRIDES[("LocatorMap", "view")] = MapView(
    longitude=10.0, latitude=59.9, zoom=8
)
CLASS_VALUE_OVERRIDES[("LocatorMap", "layers")] = MapLayers(roads=False)
CLASS_VALUE_OVERRIDES[("LocatorMap", "key")] = LocatorKey(
    enabled=True,
    items=[
        LocatorKeyItem(
            id="k1",
            type="line",
            text="Route",
            color="#000000",
            pattern=False,
            icon_text="",
            stroke="none",
            fill_opacity=1,
            highlight=False,
        )
    ],
)
CLASS_VALUE_OVERRIDES[("LocatorMap", "inset")] = LocatorInset(
    enabled=True, bounds=InsetBoundary(name="Oslo")
)
CLASS_VALUE_OVERRIDES[("LocatorMap", "highlight")] = RegionHighlight(
    enabled=True, region=HighlightedRegion(name="Oslo")
)
CLASS_VALUE_OVERRIDES[("LocatorMap", "custom_icons")] = [CustomIcon(id="a", path="M0z")]
for _name in ("stored_markers", "highlighted_series", "highlighted_values"):
    CLASS_VALUE_OVERRIDES[("LocatorMap", _name)] = ["a"]
for _name in ("ChoroplethMap", "SymbolMap"):
    CLASS_VALUE_OVERRIDES[(_name, "uploaded_extent_exclude")] = {"a": True}
CLASS_VALUE_OVERRIDES[("TableChart", "legend")] = TableLegend(
    position="below",
    size=200.0,
    # custom_labels need a stepped heatmap, so the table tests cover them.
    custom_labels=[],
    label_min="a",
    label_center="b",
    label_max="c",
    title="Percent",
    reverse=True,
    format="0.0",
    hide_items=[1],
)
CLASS_VALUE_OVERRIDES[("TableChart", "header")] = TableHeader(
    style=TableTextStyle(
        bold=False,
        italic=True,
        underline=True,
        color="#123456",
        background="#eeeeee",
        font_size=1.5,
    ),
    border_top="1px",
    border_top_color="#654321",
    border_bottom="3px",
    border_bottom_color="#111111",
)
CLASS_VALUE_OVERRIDES[("MultipleLineChart", "panel_sort_indexes")] = {"b": 1, "c": 0}
CLASS_VALUE_OVERRIDES[("MultipleLineChart", "area_fill")] = MultipleLineAreaFill(
    enabled=True, to="c", color="#123456", opacity=0.5
)
CLASS_VALUE_OVERRIDES[("MultipleLineChart", "symbols")] = MultipleLineSymbols(
    enabled=True, shape="square", size=5
)
CLASS_VALUE_OVERRIDES[("MultipleLineChart", "lines")] = {"b": {"title": "Bee"}}
CLASS_VALUE_OVERRIDES[("MultipleLineChart", "text_annotations")] = [
    MultipleColumnTextAnnotation(text="Note", x="2020", y=5)
]
CLASS_VALUE_OVERRIDES[("MultipleLineChart", "range_annotations")] = [
    # Like the multiple column chart, a range annotation read from a list
    # without an id gets "temp-<position>"; give it that id up front.
    MultipleColumnRangeAnnotation(id="temp-0", type="x", x0="2019", x1="2020")
]
CLASS_VALUE_OVERRIDES[("DualAxisChart", "y_columns")] = ["b"]
CLASS_VALUE_OVERRIDES[("DualAxisChart", "y2_columns")] = ["c"]
CLASS_VALUE_OVERRIDES[("DualAxisChart", "lines")] = {"b": {"width": "style2"}}
CLASS_VALUE_OVERRIDES[("DualAxisChart", "value_labels")] = DualAxisValueLabels(
    enabled=True, placement="inside", prevent_overlap=False
)
CLASS_VALUE_OVERRIDES[("DualAxisChart", "text_annotations")] = [
    DualAxisTextAnnotation(text="Note", x="2020", y=5, y_axis="y2", use_axis_color=True)
]
CLASS_VALUE_OVERRIDES[("ArrowChart", "text_annotations")] = [
    ArrowTextAnnotation(text="Note", x="2020", group="g", row_index=1, row_offset=-2)
]
CLASS_VALUE_OVERRIDES[("ArrowChart", "range_annotations")] = [
    ArrowRangeAnnotation(type="x", x0="2019", x1="2020", group="g")
]
CLASS_VALUE_OVERRIDES[("DotPlot", "text_annotations")] = [
    StoredConnectorArrowTextAnnotation(
        text="Note", x="2020", y_axis="y", group="g", row_index=1, row_offset=-2
    )
]
CLASS_VALUE_OVERRIDES[("DotPlot", "range_annotations")] = [
    ArrowRangeAnnotation(type="x", x0="2019", x1="2020", group="g")
]
for _bar_class in (
    "BarChart",
    "StackedBarChart",
    "GroupedBarChart",
    "BulletBarChart",
):
    CLASS_VALUE_OVERRIDES[(_bar_class, "range_annotations")] = [
        RowRangeAnnotation(type="x", x0="2019", x1="2020", group="g")
    ]
CLASS_VALUE_OVERRIDES[("SplitBarChart", "range_annotations")] = [
    SplitBarRangeAnnotation(type="x", x0="2019", x1="2020", group="g", column="c")
]
for _bar_class in ("BarChart", "StackedBarChart"):
    CLASS_VALUE_OVERRIDES[(_bar_class, "text_annotations")] = [
        RowTextAnnotation(
            text="Note", x="2020", y_axis="y", group="g", row_index=1, row_offset=-2
        )
    ]
CLASS_VALUE_OVERRIDES[("GroupedBarChart", "text_annotations")] = [
    RowTextAnnotation(text="Note", x="2020", y_axis="y", row_index=1, row_offset=-2)
]
CLASS_VALUE_OVERRIDES[("SplitBarChart", "text_annotations")] = [
    SplitBarTextAnnotation(
        text="Note", x="2020", column="b", plot="b", row_index=1, row_offset=-2
    )
]
CLASS_VALUE_OVERRIDES[("GroupedColumnChart", "text_annotations")] = [
    TextAnnotation(text="Note", x="2020", y=5, y_axis="y")
]
CLASS_VALUE_OVERRIDES[("GroupedColumnChart", "range_annotations")] = [
    RangeAnnotation(
        type="x", x0="2019", x1="2020", y_axis="y", pattern={"type": "diagonal-up"}
    )
]
CLASS_VALUE_OVERRIDES[("BulletBarChart", "text_annotations")] = [
    RowTextAnnotation(text="Note", x="2020", y_axis="y", row_index=1, row_offset=-2)
]
CLASS_VALUE_OVERRIDES[("RangePlot", "text_annotations")] = [
    StoredConnectorArrowTextAnnotation(
        text="Note", x="2020", y_axis="y", group="g", row_index=1, row_offset=-2
    )
]
CLASS_VALUE_OVERRIDES[("RangePlot", "range_annotations")] = [
    ArrowRangeAnnotation(type="x", x0="2019", x1="2020", group="g")
]
for _class in CHART_CLASSES:
    if _class.__name__ not in (
        "GroupedBarChart",
        "BulletBarChart",
        "SplitBarChart",
    ) and _class.__name__ not in (
        "BarChart",
        "StackedBarChart",
        "GroupedColumnChart",
        "MultipleColumnChart",
        "MultipleLineChart",
        "ArrowChart",
        "DotPlot",
        "RangePlot",
        "DualAxisChart",
    ):
        CLASS_VALUE_OVERRIDES[(_class.__name__, "text_annotations")] = [
            TextAnnotation(text="Note", x="2020", y=5)
        ]
    if _class.__name__ not in (
        "GroupedColumnChart",
        "MultipleColumnChart",
        "MultipleLineChart",
        "ArrowChart",
        "DotPlot",
        "RangePlot",
        "BarChart",
        "StackedBarChart",
        "GroupedBarChart",
        "BulletBarChart",
        "SplitBarChart",
    ):
        CLASS_VALUE_OVERRIDES[(_class.__name__, "range_annotations")] = [
            RangeAnnotation(type="x", x0="2019", x1="2020")
        ]


def _members(annotation: Any) -> list[Any]:
    """Break a type hint such as ``A | B | None`` into its parts."""
    if typing.get_origin(annotation) in (typing.Union, types.UnionType):
        return [part for arg in typing.get_args(annotation) for part in _members(arg)]
    return [annotation]


def make_value(annotation: Any, default: Any) -> Any:
    """Make a test value of the right type that differs from the default.

    Args:
        annotation: The field's type hint.
        default: The field's default, which the result must differ from.

    Returns:
        A value the field accepts and that is not the default.
    """
    parts = _members(annotation)
    for part in parts:
        if isinstance(part, type) and issubclass(part, enum.Enum):
            for member in part:
                if member.value != getattr(default, "value", default):
                    return member.value
    for part in parts:
        if typing.get_origin(part) is typing.Literal:
            for choice in typing.get_args(part):
                if choice != default:
                    return choice
    if bool in parts:
        return not default
    if int in parts or float in parts:
        return (default if isinstance(default, int | float) else 0) + 7
    if str in parts:
        return "other"
    for part in parts:
        origin = typing.get_origin(part)
        if origin is dict:
            return {"a": "#112233"}
        if origin in (list, tuple):
            return [1, 2]
    raise AssertionError(f"Add a VALUE_OVERRIDES entry for type {annotation!r}")


def _plain(value: Any) -> Any:
    """Reduce a value to plain types so equal meanings compare equal."""
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, BaseModel):
        return _plain(value.model_dump())
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    return value


def field_cases() -> list:
    """List one test case per chart class and field."""
    cases = []
    for chart_class in CHART_CLASSES:
        for name in chart_class.model_fields:
            if name in SKIPPED_FIELDS:
                continue
            # A locator map refuses live data (see tests/unit/test_live_data.py).
            if chart_class is LocatorMap and name == "live_data_url":
                continue
            marks = []
            reason = KNOWN_FAILURES.get((chart_class.__name__, name))
            if reason:
                marks.append(pytest.mark.xfail(reason=reason, strict=True))
            cases.append(
                pytest.param(
                    chart_class, name, marks=marks, id=f"{chart_class.__name__}-{name}"
                )
            )
    return cases


@pytest.mark.parametrize(("chart_class", "name"), field_cases())
def test_field_survives_round_trip(chart_class: type[BaseChart], name: str) -> None:
    """A field set to a non-default value reads back unchanged."""
    field = chart_class.model_fields[name]
    value = CLASS_VALUE_OVERRIDES.get(
        (chart_class.__name__, name), VALUE_OVERRIDES.get(name)
    )
    if value is None:
        value = make_value(field.annotation, field.default)
    assert_round_trip(chart_class, name, value)


@pytest.mark.parametrize(
    ("chart_class", "name", "value"),
    [
        pytest.param(AreaChart, "area_opacity", 0, id="AreaChart-area_opacity-zero"),
    ],
)
def test_edge_value_survives_round_trip(
    chart_class: type[BaseChart], name: str, value: Any
) -> None:
    """Values that are easy to mistake for "not set" (such as 0) read back unchanged."""
    assert_round_trip(chart_class, name, value)


def assert_round_trip(chart_class: type[BaseChart], name: str, value: Any) -> None:
    """Save a chart with one field set, read it back, and compare that field.

    Args:
        chart_class: The chart class to test.
        name: The field to set.
        value: The value to set it to.
    """
    data = {} if chart_class in NO_TABLE else {"data": DATA}
    chart = chart_class(**{"title": "t", **data, name: value})
    expected = getattr(chart, name)

    saved = chart.serialize_model()
    restored = chart_class(**{**chart_class.deserialize_model(saved), **data})

    assert _plain(getattr(restored, name)) == _plain(expected)


def test_skipped_fields_exist() -> None:
    """Every skipped field is a real field, so the list cannot go stale."""
    all_fields = {n for c in CHART_CLASSES for n in c.model_fields}
    assert set(SKIPPED_FIELDS) <= all_fields
