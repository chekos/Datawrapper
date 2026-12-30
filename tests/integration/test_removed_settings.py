"""Removing a setting and calling ``update()`` should remove it in Datawrapper.

Each test here saves a chart to a stand-in for Datawrapper, reads it back with
``get()``, removes something, calls ``update()`` and reads it again. The stand-in
follows what live checks showed about ``PATCH /charts/{id}``: it merges at every
depth, so a name left out of the request keeps its old value and ``{}`` clears
nothing. A ``null`` removes the name, at any depth. Lists are replaced whole.
"""

import json
from copy import deepcopy
from typing import Any

import pytest

from datawrapper import ComputedColumn, Datawrapper
from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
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
    TableChart,
    WaterfallChart,
)
from datawrapper.charts.base import BaseChart
from datawrapper.charts.registry import CHART_CLASSES
from tests.registry import SAMPLE_CLASSES
from tests.utils.roundtrip import build_chart, load_sample, sample_names

CHART_ID = "abc12"
TOKEN = "test-token"


def _merge(stored: dict[str, Any], sent: dict[str, Any]) -> None:
    """Merge a request into the stored chart the way Datawrapper's PATCH does.

    Args:
        stored: The chart the stand-in holds. It is changed in place.
        sent: The body of the request.

    Returns:
        None.

    Examples:
        >>> stored = {"a": {"x": 1}}
        >>> _merge(stored, {"a": {}})
        >>> stored
        {'a': {'x': 1}}
    """
    for key, value in sent.items():
        if value is None:
            stored.pop(key, None)
        elif isinstance(value, dict) and isinstance(stored.get(key), dict):
            _merge(stored[key], value)
        else:
            stored[key] = deepcopy(value)


class FakeDatawrapper:
    """A stand-in for one chart saved in Datawrapper."""

    def __init__(self) -> None:
        """Start with no chart saved.

        Returns:
            None.

        Examples:
            >>> FakeDatawrapper().chart
            {}
        """
        self.chart: dict[str, Any] = {}

    def save_new(self, chart: BaseChart) -> None:
        """Keep what ``create()`` would send.

        Args:
            chart: The chart to save.

        Returns:
            None.

        Examples:
            >>> fake = FakeDatawrapper()
            >>> fake.save_new(BarChart(title="T"))
            >>> fake.chart["title"]
            'T'
        """
        self.chart = json.loads(json.dumps(chart.serialize_model()))

    def get(self, url: str) -> str | dict[str, Any]:
        """Answer a read of the chart or its data.

        Args:
            url: The address being read.

        Returns:
            The data as CSV text, or a copy of the chart.

        Examples:
            >>> FakeDatawrapper().get("charts/abc12/data")
            'a,b\\n1,2\\n'
        """
        return "a,b\n1,2\n" if url.endswith("/data") else deepcopy(self.chart)

    def patch(self, data: dict[str, Any]) -> dict[str, str]:
        """Merge a change into the chart.

        Args:
            data: The body of the request.

        Returns:
            The chart's id, as Datawrapper's answer holds it.

        Examples:
            >>> FakeDatawrapper().patch({"title": "T"})
            {'id': 'abc12'}
        """
        _merge(self.chart, json.loads(json.dumps(data)))
        return {"id": CHART_ID}


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeDatawrapper:
    """Point the API client at a ``FakeDatawrapper``.

    Args:
        monkeypatch: Pytest's patching helper.

    Returns:
        The stand-in.

    Examples:
        >>> def test_it(fake): ...
    """
    server = FakeDatawrapper()
    monkeypatch.setattr(Datawrapper, "get", lambda self, url, **_: server.get(url))
    # A locator map reads its data as text.
    monkeypatch.setattr(Datawrapper, "_get_text", lambda self, url: '{"markers": []}')
    monkeypatch.setattr(
        Datawrapper, "patch", lambda self, url, data=None, **_: server.patch(data)
    )
    monkeypatch.setattr(Datawrapper, "put", lambda self, *args, **_: True)
    return server


def _round_trip(
    fake: FakeDatawrapper, chart: BaseChart, changes: dict[str, Any]
) -> BaseChart:
    """Save a chart, read it, change it, update it and read it again.

    Args:
        fake: The stand-in for Datawrapper.
        chart: The chart as first saved.
        changes: New values by field name.

    Returns:
        The chart as read after the update.

    Examples:
        >>> _round_trip(fake, BarChart(title="T"), {"intro": "x"})
    """
    fake.save_new(chart)
    read = type(chart).get(CHART_ID, access_token=TOKEN)
    for name, value in changes.items():
        setattr(read, name, value)
    read.update(access_token=TOKEN)
    return type(chart).get(CHART_ID, access_token=TOKEN)


def test_a_shorter_list_replaces_the_saved_one(fake: FakeDatawrapper) -> None:
    """A control: removing from a list works, because lists are replaced."""
    chart = BarChart(title="T", custom_range=[0, 10], highlighted_series=["a", "b"])

    after = _round_trip(fake, chart, {"highlighted_series": ["a"]})

    assert isinstance(after, BarChart)
    assert after.highlighted_series == ["a"]


# ---------------------------------------------------------------------------
# 1. Entries in a dictionary: the the request has no sign of the entry
# ---------------------------------------------------------------------------


def _classes_with(field: str) -> list[type[BaseChart]]:
    """List the chart classes that have a field.

    Args:
        field: The field's name.

    Returns:
        The classes, in registry order.

    Examples:
        >>> BarChart in _classes_with("color_category")
        True
    """
    return [cls for cls in CHART_CLASSES.values() if field in cls.model_fields]


ENTRY_CASES = [
    pytest.param(cls, field, value, id=f"{cls.__name__}-{field}")
    for field, value in (
        ("color_category", {"a": "#111111", "b": "#222222"}),
        ("category_labels", {"a": "A", "b": "B"}),
        ("custom", {"a": 1, "b": 2}),
    )
    # WaterfallChart keeps its labels elsewhere; see the unset settings below.
    for cls in _classes_with(field)
    if not (cls is WaterfallChart and field == "category_labels")
] + [
    pytest.param(ScatterPlot, "symbol", {"a": 1, "b": 2}, id="ScatterPlot-symbol"),
    pytest.param(
        MultipleColumnChart,
        "panel_sort_indexes",
        {"a": 1, "b": 2},
        id="MultipleColumnChart-panel_sort_indexes",
    ),
    pytest.param(
        MultipleLineChart,
        "panel_sort_indexes",
        {"a": 1, "b": 2},
        id="MultipleLineChart-panel_sort_indexes",
    ),
    pytest.param(
        DualAxisChart,
        "lines",
        {"a": {"width": "style1"}, "b": {"width": "style1"}},
        id="DualAxisChart-lines",
    ),
    pytest.param(
        MultipleLineChart,
        "lines",
        {"a": {"width": "style1"}, "b": {"width": "style1"}},
        id="MultipleLineChart-lines",
    ),
    pytest.param(
        LineChart, "lines", [{"column": "a"}, {"column": "b"}], id="LineChart-lines"
    ),
    pytest.param(
        MultipleColumnChart,
        "panels",
        [{"column": "a"}, {"column": "b"}],
        id="MultipleColumnChart-panels",
    ),
    pytest.param(
        MultipleLineChart,
        "panels",
        [{"column": "a"}, {"column": "b"}],
        id="MultipleLineChart-panels",
    ),
]


@pytest.mark.parametrize(("chart_class", "field", "value"), ENTRY_CASES)
def test_one_removed_entry_stays_removed(
    fake: FakeDatawrapper, chart_class: type[BaseChart], field: str, value: Any
) -> None:
    """Remove one of two entries and keep the other."""
    chart = chart_class(title="T", **{field: value})
    fake.save_new(chart)
    read = chart_class.get(CHART_ID, access_token=TOKEN)
    kept = getattr(read, field)
    if isinstance(kept, dict):
        kept = {name: entry for name, entry in kept.items() if name != "b"}
    else:
        kept = [entry for entry in kept if entry.column != "b"]
    setattr(read, field, kept)

    read.update(access_token=TOKEN)

    after = chart_class.get(CHART_ID, access_token=TOKEN)
    assert getattr(after, field) == kept


def test_a_removed_column_format_stays_removed(fake: FakeDatawrapper) -> None:
    """``transformations.column_format`` is a dictionary keyed by column."""
    chart = BarChart(
        title="T",
        transformations={
            "column-format": [
                {"column": "a", "type": "text"},
                {"column": "b", "type": "text"},
            ]
        },
    )
    fake.save_new(chart)
    read = BarChart.get(CHART_ID, access_token=TOKEN)
    read.transformations = {"column-format": [{"column": "a", "type": "text"}]}

    read.update(access_token=TOKEN)

    assert list(fake.chart["metadata"]["data"]["column-format"]) == ["a"]


# ---------------------------------------------------------------------------
# 2. A whole setting cleared
# ---------------------------------------------------------------------------

AXIS_CASES = [
    (ScatterPlot, "x_column", "x"),
    (ScatterPlot, "y_column", "y"),
    (ScatterPlot, "size_column", "size"),
    (ScatterPlot, "shape_column", "shape"),
    (ScatterPlot, "label_column", "labels"),
    (ScatterPlot, "color_column", "color"),
    (LineChart, "x_column", "x"),
    (ArrowChart, "start_column", "start"),
    (ArrowChart, "end_column", "end"),
    (ArrowChart, "color_column", "colors"),
    (ArrowChart, "label_column", "labels"),
    (ArrowChart, "groups_column", "groups"),
    (DotPlot, "start_column", "start"),
    (DotPlot, "end_column", "end"),
    (DotPlot, "label_column", "labels"),
    (DotPlot, "groups_column", "groups"),
    (RangePlot, "start_column", "start"),
    (RangePlot, "end_column", "end"),
    (RangePlot, "label_column", "labels"),
    (RangePlot, "groups_column", "groups"),
    (BarChart, "groups_column", "groups"),
    (StackedBarChart, "groups_column", "groups"),
    (GroupedBarChart, "groups_column", "groups"),
    (SplitBarChart, "groups_column", "groups"),
    (BulletBarChart, "groups_column", "groups"),
    (WaterfallChart, "groups_column", "groups"),
    (PieChart, "slices_column", "slices"),
    (DualAxisChart, "y_columns", "y"),
    (DualAxisChart, "y2_columns", "y2"),
]


@pytest.mark.parametrize(
    ("chart_class", "field", "axis"),
    AXIS_CASES,
    ids=[f"{cls.__name__}-{field}" for cls, field, _ in AXIS_CASES],
)
def test_a_cleared_column_choice_stays_cleared(
    fake: FakeDatawrapper, chart_class: type[BaseChart], field: str, axis: str
) -> None:
    """Set a column field back to its default."""
    value: Any = ["a"] if field.endswith("_columns") else "a"

    empty = getattr(chart_class(title="T"), field)

    _round_trip(fake, chart_class(title="T", **{field: value}), {field: empty})

    assert not fake.chart["metadata"]["axes"].get(axis)


LIST_CASES = [
    pytest.param(cls, "category_order", id=f"{cls.__name__}-category_order")
    for cls in _classes_with("category_order")
    if cls is not WaterfallChart
] + [
    pytest.param(cls, "exclude_from_color_key", id=f"{cls.__name__}-exclude")
    for cls in (DonutChart, DualAxisChart, MultipleColumnChart, MultipleLineChart)
]


@pytest.mark.parametrize(("chart_class", "field"), LIST_CASES)
def test_an_emptied_list_stays_empty(
    fake: FakeDatawrapper, chart_class: type[BaseChart], field: str
) -> None:
    """Empty a list the library only sends when it has something in it."""
    chart = chart_class(title="T", **{field: ["a", "b"]})

    after = _round_trip(fake, chart, {field: []})

    assert not getattr(after, field)


# ---------------------------------------------------------------------------
# 3. A setting set back to None, which the chart had read
# ---------------------------------------------------------------------------

_WATERFALL = (WaterfallChart,)
_GRID = (
    LineChart,
    ColumnChart,
    AreaChart,
    MultipleColumnChart,
    MultipleLineChart,
    StackedColumnChart,
    GroupedColumnChart,
    DualAxisChart,
    WaterfallChart,
)
_DONUTS = (MultiplePieChart, MultipleDonutChart, ElectionDonutChart)
_SIDE_BARS = (GroupedBarChart, SplitBarChart, BulletBarChart)

# field, a value to save first, the chart classes where None does not stick
UNSET_CASES: list[tuple[str, Any, tuple[type[BaseChart], ...]]] = [
    ("x_grid_format", "0.0", _GRID),
    ("y_grid_format", "0.0", _GRID),
    ("custom_range_x", [1, 5], _GRID),
    ("custom_range_y", [1, 5], _GRID),
    ("custom_range_y2", [1, 5], (DualAxisChart,)),
    ("custom_ticks_x", [1, 2], _GRID),
    ("custom_ticks_y", [1, 2], _GRID),
    ("custom_ticks_y2", [1, 2], (DualAxisChart,)),
    ("y2_grid_format", "0.0", (DualAxisChart,)),
    ("base_color", "#111111", (PieChart, WaterfallChart)),
    ("base_color2", "#111111", (RangePlot,)),
    ("base_color_y2", "#111111", (DualAxisChart,)),
    ("axis_label_format", "0.0", (DotPlot,)),
    ("sort_bars", True, (DotPlot,)),
    ("sort_by", "a", (DotPlot, WaterfallChart)),
    ("value_label_visibility", "hover", (DotPlot,)),
    ("group_color", "#111111", (PieChart, DonutChart, MultipleDonutChart)),
    ("group_text", "Other", (DonutChart, MultipleDonutChart)),
    ("center_label_custom_text", "Text", (DonutChart,)),
    ("center_label_row", 1, (DonutChart,)),
    ("center_label_total_text", "Total", (DonutChart,)),
    ("donut_center_label_custom_text", "Text", (MultipleDonutChart,)),
    ("donut_center_label_row", 1, (MultipleDonutChart,)),
    ("donut_center_label_total_text", "Total", (MultipleDonutChart,)),
    ("group_value_label_row", 1, (MultipleDonutChart,)),
    ("group_value_label_total_text", "Total", (MultipleDonutChart,)),
    ("color_key_label_values", True, (MultipleDonutChart,)),
    ("pie_size_outside_labels", 50, (MultipleDonutChart,)),
    ("rotation_angle", 45, (MultiplePieChart, MultipleDonutChart)),
    ("label_text_slices", True, _DONUTS),
    ("label_values_slices", True, _DONUTS),
    ("outside_labels", True, (MultiplePieChart,)),
    ("outside_labels_color", True, (MultiplePieChart,)),
    ("outside_labels_edge", True, (MultiplePieChart,)),
    ("donut_shape", "half", (ElectionDonutChart,)),
    ("majority_line_enabled", True, (ElectionDonutChart,)),
    ("majority_line_label", "Half", (ElectionDonutChart,)),
    ("majority_line_show_label", True, (ElectionDonutChart,)),
    ("majority_line_show_value", True, (ElectionDonutChart,)),
    ("range_end_color", "#111111", (RangePlot,)),
    ("custom_line", {"pt_from": (0, 0), "pt_to": (1, 1)}, (ScatterPlot,)),
    ("show_category_labels", True, _SIDE_BARS),
    ("swap_labels", True, _SIDE_BARS),
    ("tooltip_number_format", "0.0", (DualAxisChart,)),
    ("tooltip_number_format_y2", "0.0", (DualAxisChart,)),
    ("tooltip_x_format", "YYYY", (MultipleColumnChart, DualAxisChart)),
    ("value_labels_format", "0.0", (DualAxisChart,)),
    ("value_labels_format_y2", "0.0", (DualAxisChart,)),
    ("plot_height_fixed", 500, (DualAxisChart, WaterfallChart)),
    ("plot_height_ratio", 0.5, _WATERFALL),
    ("stack_color_legend", True, (DualAxisChart, WaterfallChart)),
    ("dataset_type", "wide", (MultipleLineChart,)),
    ("bar_padding", 20, _WATERFALL),
    ("category_labels", {"a": "A"}, _WATERFALL),
    ("category_order", ["a", "b"], _WATERFALL),
    ("exclude_from_color_key", ["a"], _WATERFALL),
    ("color_negative", "#111111", _WATERFALL),
    ("color_positive", "#111111", _WATERFALL),
    ("color_total", "#111111", _WATERFALL),
    ("connecting_lines", "solid", _WATERFALL),
    ("difference_labels_enabled", True, _WATERFALL),
    ("difference_labels_format_percentage", "0%", _WATERFALL),
    ("difference_labels_placement", "outside", _WATERFALL),
    ("difference_labels_type", "percentage", _WATERFALL),
    ("difference_labels_use_column_color", True, _WATERFALL),
    ("end_column_enabled", True, _WATERFALL),
    ("end_column_label", "End", _WATERFALL),
    ("start_column_enabled", True, _WATERFALL),
    ("start_column_label", "Start", _WATERFALL),
    ("start_column_type", "first", _WATERFALL),
    ("show_color_key", True, _WATERFALL),
    ("show_tooltips", True, _WATERFALL),
    ("sort_enabled", True, _WATERFALL),
    ("subtotals", True, _WATERFALL),
    ("tooltips_differences_enabled", True, _WATERFALL),
    ("tooltips_totals_enabled", True, _WATERFALL),
    ("tooltips_totals_show_on_columns", "hover", _WATERFALL),
    ("value_label_colors", True, _WATERFALL),
    ("value_labels_enabled", True, _WATERFALL),
    ("value_labels_prevent_overlap", True, _WATERFALL),
    ("value_labels_show_on_columns", "hover", _WATERFALL),
    ("y_grid_label_align", "left", _WATERFALL),
    ("y_grid_labels", "inside", _WATERFALL),
    ("y_grid_subdivide", True, _WATERFALL),
    ("zoom_to_differences_enabled", True, _WATERFALL),
    ("zoom_to_differences_total_style", "broken", _WATERFALL),
]


@pytest.mark.parametrize(
    ("chart_class", "field", "value"),
    [
        pytest.param(cls, field, value, id=f"{cls.__name__}-{field}")
        for field, value, classes in UNSET_CASES
        for cls in classes
    ],
)
def test_a_setting_set_to_none_is_no_longer_saved(
    fake: FakeDatawrapper, chart_class: type[BaseChart], field: str, value: Any
) -> None:
    """Set an optional setting back to ``None``."""
    chart = chart_class(title="T", **{field: value})

    after = _round_trip(fake, chart, {field: None})

    assert getattr(after, field) is None


def test_a_removed_line_dash_stays_removed(fake: FakeDatawrapper) -> None:
    """A per-line setting on LineChart."""
    chart = LineChart(title="T", lines=[{"column": "a", "dash": "style1"}])
    fake.save_new(chart)
    read = LineChart.get(CHART_ID, access_token=TOKEN)
    read.lines[0].dash = None

    read.update(access_token=TOKEN)

    after = LineChart.get(CHART_ID, access_token=TOKEN)
    assert after.lines[0].dash is None


# ---------------------------------------------------------------------------
# What must not be removed, and later saves
# ---------------------------------------------------------------------------


def _record_requests(
    fake: FakeDatawrapper, monkeypatch: pytest.MonkeyPatch
) -> list[dict[str, Any]]:
    """Keep the body of every ``PATCH`` sent to the stand-in.

    Args:
        fake: The stand-in for Datawrapper.
        monkeypatch: Pytest's patching helper.

    Returns:
        The list the bodies are added to.

    Examples:
        >>> sent = _record_requests(fake, monkeypatch)
    """
    sent: list[dict[str, Any]] = []

    def patch(client: Datawrapper, url: str, data: Any = None, **_: Any) -> object:
        sent.append(deepcopy(data))
        return fake.patch(data)

    monkeypatch.setattr(Datawrapper, "patch", patch)
    return sent


def test_updating_an_older_scatter_plot_adds_no_point_scale(
    fake: FakeDatawrapper,
) -> None:
    """A chart saved without a point size scale is updated without one (#1051)."""
    fake.save_new(ScatterPlot(title="Old", shape_size_version=None))

    ScatterPlot.get(CHART_ID, access_token=TOKEN).update(access_token=TOKEN)

    assert "shape-size-version" not in fake.chart["metadata"]["visualize"]


def test_setting_the_point_scale_to_none_removes_it(fake: FakeDatawrapper) -> None:
    """Setting None on a chart that was read takes the saved scale away."""
    after = _round_trip(
        fake, ScatterPlot(title="T", shape_size_version=1), {"shape_size_version": None}
    )

    assert isinstance(after, ScatterPlot)
    assert after.shape_size_version is None
    assert "shape-size-version" not in fake.chart["metadata"]["visualize"]


def test_settings_with_no_field_are_kept(fake: FakeDatawrapper) -> None:
    """Only what the chart's fields wrote can be removed."""
    fake.save_new(
        WaterfallChart(title="T", category_order=["a", "b"], groups_column="g")
    )
    visualize = fake.chart["metadata"]["visualize"]
    visualize["waterfall-color-category"]["map"] = {"total": "#111111"}
    visualize["unknown"] = {"setting": 1}
    fake.chart["metadata"]["axes"]["extra"] = "keep"
    read = WaterfallChart.get(CHART_ID, access_token=TOKEN)
    read.category_order = None
    read.groups_column = None

    read.update(access_token=TOKEN)

    visualize = fake.chart["metadata"]["visualize"]
    assert visualize["waterfall-color-category"] == {"map": {"total": "#111111"}}
    assert visualize["unknown"] == {"setting": 1}
    assert fake.chart["metadata"]["axes"] == {"extra": "keep"}


def test_a_removed_entry_goes_with_the_settings_that_have_no_field(
    fake: FakeDatawrapper,
) -> None:
    """A removed line takes everything saved under its name with it."""
    fake.save_new(LineChart(title="T", lines=[{"column": "a"}, {"column": "b"}]))
    fake.chart["metadata"]["visualize"]["lines"]["b"]["unknown"] = 1
    read = LineChart.get(CHART_ID, access_token=TOKEN)
    read.lines = read.lines[:1]

    read.update(access_token=TOKEN)

    assert list(fake.chart["metadata"]["visualize"]["lines"]) == ["a"]


def test_a_later_save_does_not_bring_a_removed_setting_back(
    fake: FakeDatawrapper,
) -> None:
    """The old value is dropped from the chart object after the first save."""
    fake.save_new(ScatterPlot(title="T", size_column="a", custom={"k": 1}))
    read = ScatterPlot.get(CHART_ID, access_token=TOKEN)
    read.size_column = None
    read.custom = {}
    read.update(access_token=TOKEN)

    read.title = "New"
    read.update(access_token=TOKEN)

    assert "size" not in fake.chart["metadata"]["axes"]
    assert fake.chart["metadata"]["custom"] == {}


def test_a_created_chart_can_remove_a_setting(
    fake: FakeDatawrapper, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``create()`` also leaves the object knowing what was saved."""
    chart = BarChart(title="T", color_category={"a": "#111111", "b": "#222222"})
    fake.save_new(chart)
    monkeypatch.setattr(Datawrapper, "create_chart", lambda self, **_: {"id": CHART_ID})
    chart.create(access_token=TOKEN)
    chart.color_category = {"a": "#111111"}

    chart.update(access_token=TOKEN)

    saved = fake.chart["metadata"]["visualize"]["color-category"]["map"]
    assert saved == {"a": "#111111"}


def test_a_failed_save_sends_the_removal_again(
    fake: FakeDatawrapper, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing is forgotten until Datawrapper has accepted the save."""
    fake.save_new(BarChart(title="T", custom={"a": 1, "b": 2}))
    read = BarChart.get(CHART_ID, access_token=TOKEN)
    read.custom = {"a": 1}

    def refuse(client: Datawrapper, url: str, **_: Any) -> None:
        raise ConnectionError("no")

    with monkeypatch.context() as patched:
        patched.setattr(Datawrapper, "patch", refuse)
        with pytest.raises(ConnectionError):
            read.update(access_token=TOKEN)

    read.update(access_token=TOKEN)

    assert fake.chart["metadata"]["custom"] == {"a": 1}


@pytest.mark.parametrize("change_id", [False, True], ids=["never-read", "new-id"])
def test_a_chart_that_was_not_read_removes_nothing(
    fake: FakeDatawrapper, monkeypatch: pytest.MonkeyPatch, change_id: bool
) -> None:
    """Without knowing what is saved there, ``update()`` sends no ``null``."""
    fake.save_new(BarChart(title="T", custom={"a": 1}))
    if change_id:
        chart = BarChart.get(CHART_ID, access_token=TOKEN)
        chart.chart_id = "other"
        chart.custom = {}
    else:
        chart = BarChart(title="T")
        chart.chart_id = CHART_ID
    sent = _record_requests(fake, monkeypatch)

    chart.update(access_token=TOKEN)

    assert "null" not in json.dumps(sent[0]["metadata"])


#: The old settings that loading a sample converts, so that a save removes them
OLD_SETTINGS = {
    ("choropleth", "thuringia-unemployment"): [("visualize", "legend")],
    ("symbol", "farmers-markets"): [
        ("visualize", "tooltip", "fields"),
        ("visualize", "tolerance"),
        ("visualize", "iterations"),
        ("visualize", "max-radius"),
        ("visualize", "fixed-radius"),
        ("visualize", "cluster-count"),
        ("visualize", "cluster-radius"),
        ("visualize", "map-key-format"),
        ("visualize", "cluster-symbols"),
        ("visualize", "hexbin-gridsize"),
        ("visualize", "map-key-position"),
        ("visualize", "cluster-aggregation"),
    ],
}


@pytest.mark.parametrize(
    ("chart_dir", "name"),
    [(d, n) for d in SAMPLE_CLASSES for n in sample_names(d)],
)
def test_saving_an_unchanged_sample_removes_nothing(chart_dir: str, name: str) -> None:
    """Every sample chart, read and saved as it is, has nothing to remove.

    An old map is the exception: its old settings are saved the current way, so
    the old ones are removed.
    """
    chart = build_chart(SAMPLE_CLASSES[chart_dir], *load_sample(chart_dir, name))

    assert chart._saved_settings is not None
    assert chart._removed_settings() == OLD_SETTINGS.get((chart_dir, name), [])


def test_a_table_removes_a_shared_setting_without_touching_its_own(
    fake: FakeDatawrapper,
) -> None:
    """``TableChart`` uses ``null`` only for the settings every chart shares."""
    fake.save_new(TableChart(title="T", custom={"a": 1, "b": 2}))
    fake.chart["metadata"]["visualize"]["unknown"] = 1
    read = TableChart.get(CHART_ID, access_token=TOKEN)
    read.custom = {"a": 1}

    read.update(access_token=TOKEN)

    assert fake.chart["metadata"]["custom"] == {"a": 1}
    assert fake.chart["metadata"]["visualize"]["unknown"] == 1


@pytest.mark.parametrize("chart_class", list(CHART_CLASSES.values()))
@pytest.mark.parametrize("older_form", [False, True])
def test_computed_columns_through_several_saves(
    fake: FakeDatawrapper, chart_class: type[BaseChart], older_form: bool
) -> None:
    """Each save leaves Datawrapper with just the columns the chart has now."""
    fake.save_new(chart_class(title="T"))
    before = {"One": "a", "Two": "b"}
    rows = [{"name": name, "formula": before[name]} for name in before]
    fake.chart["metadata"]["describe"]["computed-columns"] = (
        dict(before) if older_form else rows
    )
    chart = chart_class.get(CHART_ID, access_token=TOKEN)

    def saved() -> dict[str, str]:
        """Update the chart and give the columns Datawrapper then holds."""
        chart.update(access_token=TOKEN)
        again = chart_class.get(CHART_ID, access_token=TOKEN)
        return {column.name: column.formula for column in again.computed_columns}

    assert saved() == before
    chart.computed_columns[0].formula = "a * 2"
    assert saved() == {"One": "a * 2", "Two": "b"}
    chart.computed_columns.pop(0)
    assert saved() == {"Two": "b"}
    chart.computed_columns = [
        ComputedColumn(name=name, formula=before[name]) for name in before
    ]
    assert saved() == before
    chart.computed_columns = []
    assert saved() == {}
    assert "computed-columns" not in fake.chart["metadata"]["describe"]
    chart.computed_columns.append(ComputedColumn(name="Three", formula="1"))
    assert saved() == {"Three": "1"}
    chart.computed_columns.clear()
    chart.title = "New"
    assert saved() == {}
    chart.computed_columns = [ComputedColumn(name="One", formula="a")]
    assert saved() == {"One": "a"}
