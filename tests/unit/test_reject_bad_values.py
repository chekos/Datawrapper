"""Settings with a fixed list of choices, or a numeric limit, reject bad values.

Each case builds a chart with one good value (which must be kept) and one bad
value (which must raise a clear error naming the setting).
"""

import re

import pytest
from pydantic import ValidationError

from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
    ColumnChart,
    GridDisplay,
    LineChart,
    MultipleColumnChart,
    ScatterPlot,
    StackedBarChart,
)
from datawrapper.charts.bar import BarOverlay
from datawrapper.charts.line import AreaFill, Line, LineSymbol, LineValueLabel
from datawrapper.charts.models import XRangeAnnotation, YRangeAnnotation
from datawrapper.charts.models.range_annotations import RangeAnnotation
from datawrapper.charts.models.validators import (
    check_choice,
    check_number_range,
    check_pair,
)
from datawrapper.charts.multiple_column import (
    MultipleColumnXLineAnnotation,
    MultipleColumnXRangeAnnotation,
    MultipleColumnYLineAnnotation,
    MultipleColumnYRangeAnnotation,
)

GRID_CHARTS = [AreaChart, ColumnChart, LineChart, MultipleColumnChart]
LABEL_CHARTS = [AreaChart, ColumnChart, LineChart, MultipleColumnChart]

# (chart class, setting, a good value, a bad value)
CHOICE_CASES = [
    *[(c, "x_grid", "ticks", "sideways") for c in GRID_CHARTS],
    *[(c, "y_grid", "off", "sideways") for c in GRID_CHARTS],
    *[(c, "x_grid", GridDisplay.LINES, "sideways") for c in GRID_CHARTS],
    *[(c, "y_grid", True, "sideways") for c in GRID_CHARTS],
    *[(c, "y_grid_labels", "inside", "middle") for c in LABEL_CHARTS],
    *[(c, "y_grid_label_align", "right", "middle") for c in LABEL_CHARTS],
    *[
        (c, "plot_height_mode", "ratio", "tall")
        for c in LABEL_CHARTS
        if c is not MultipleColumnChart
    ],
    (ScatterPlot, "plot_height_mode", "ratio", "tall"),
    (AreaChart, "interpolation", "step", "wobbly"),
    (LineChart, "interpolation", "monotone-x", "wobbly"),
    (MultipleColumnChart, "x_grid_all", "ticks", "sideways"),
    (BarChart, "value_label_alignment", "right", "middle"),
    (BarChart, "replace_flags", "4x3", "9x9"),
    (ArrowChart, "replace_flags", "4x3", "9x9"),
    (StackedBarChart, "replace_flags", "4x3", "9x9"),
    (StackedBarChart, "value_label_mode", "diverging", "top"),
    (ColumnChart, "show_value_labels", "always", "sometimes"),
    (MultipleColumnChart, "show_value_labels", "always", "sometimes"),
    (ColumnChart, "value_labels_placement", "below", "above"),
    (MultipleColumnChart, "value_labels_placement", "below", "above"),
    (ScatterPlot, "x_position", "zero", "middle"),
    (ScatterPlot, "y_position", "left", "middle"),
    (ScatterPlot, "x_grid_lines", "no-labels", "some"),
    (ScatterPlot, "y_grid_lines", "just-labels", "some"),
    (ScatterPlot, "size", "dynamic", "huge"),
    (ScatterPlot, "fixed_shape", "symbolStar", "star"),
    (ScatterPlot, "regression_method", "exponential", "magic"),
    # Datawrapper's own name for a quadratic trend line
    (ScatterPlot, "regression_method", "polynomial-2", "polynomial-9"),
]

NUMBER_CASES = [
    (ScatterPlot, "opacity", 0.5, 5),
    (ScatterPlot, "opacity", 1, -0.1),
    (AreaChart, "area_opacity", 0, 5),
    (AreaChart, "area_opacity", 1, -0.5),
    (ColumnChart, "bar_padding", 0, -5),
    (MultipleColumnChart, "bar_padding", 40, -5),
    (MultipleColumnChart, "grid_column", 1, 0),
    (MultipleColumnChart, "grid_column_mobile", 2, 0),
]

RANGE_CASES = [
    (ArrowChart, "custom_range"),
    (BarChart, "custom_range"),
    (ScatterPlot, "x_range"),
    (ScatterPlot, "y_range"),
    (AreaChart, "custom_range_x"),
    (ColumnChart, "custom_range_y"),
    (LineChart, "custom_range_x"),
    (MultipleColumnChart, "custom_range_y"),
]


def case_id(case: tuple) -> str:
    """Name a test after the chart class, setting and value."""
    return f"{case[0].__name__}-{case[1]}-{case[3]}"


@pytest.mark.parametrize(("chart_class", "name", "good", "bad"), CHOICE_CASES)
def test_choice_accepts_good_and_rejects_bad(chart_class, name, good, bad) -> None:
    """A listed choice is kept; anything else raises an error naming the setting."""
    assert getattr(chart_class(title="t", **{name: good}), name) == good
    with pytest.raises(ValidationError, match=f"Invalid {name}: {bad}"):
        chart_class(title="t", **{name: bad})


@pytest.mark.parametrize(("chart_class", "name", "good", "bad"), NUMBER_CASES)
def test_number_accepts_good_and_rejects_bad(chart_class, name, good, bad) -> None:
    """A number inside its limits is kept; one outside raises an error."""
    assert getattr(chart_class(title="t", **{name: good}), name) == good
    with pytest.raises(ValidationError, match=f"Invalid {name}: {bad}"):
        chart_class(title="t", **{name: bad})


@pytest.mark.parametrize(("chart_class", "name"), RANGE_CASES)
def test_range_needs_exactly_two_values(chart_class, name) -> None:
    """A range of two values (list or tuple) is kept; other lengths raise."""
    assert list(getattr(chart_class(title="t", **{name: [0, 10]}), name)) == [0, 10]
    assert list(getattr(chart_class(title="t", **{name: (0, 10)}), name)) == [0, 10]
    for bad in ([1, 2, 3], [1]):
        with pytest.raises(ValidationError, match=re.escape(f"Invalid {name}: {bad}")):
            chart_class(title="t", **{name: bad})


def test_scatter_range_is_saved_as_two_values() -> None:
    """A scatter plot range is written as a list of two values, tuple or not."""
    chart = ScatterPlot(title="t", x_range=(0, 10), y_range=[5, ""])
    axes = chart.serialize_model()["metadata"]["visualize"]
    assert axes["x-axis"]["range"] == [0, 10]
    assert axes["y-axis"]["range"] == [5, ""]


def test_default_values_are_still_valid() -> None:
    """Every chart class can still be built with no settings."""
    for chart_class in (
        AreaChart,
        ArrowChart,
        BarChart,
        ColumnChart,
        LineChart,
        MultipleColumnChart,
        ScatterPlot,
        StackedBarChart,
    ):
        assert chart_class(title="t").title == "t"


def test_stacked_bar_sort_by_takes_any_column_name() -> None:
    """Stacked bar charts sort by a column of the data, so any text is allowed."""
    assert StackedBarChart(title="t", sort_by="Low trust").sort_by == "Low trust"


# Helper functions


def test_check_choice() -> None:
    """The shared choice check keeps enum members and booleans when allowed."""
    assert check_choice("x_grid", GridDisplay.ON, GridDisplay) is GridDisplay.ON
    assert check_choice("x_grid", None, GridDisplay) is None
    assert check_choice("x_grid", False, GridDisplay, allow_bool=True) is False
    assert check_choice("fit", "polynomial-2", GridDisplay, extra=["polynomial-2"])
    with pytest.raises(ValueError, match=r"Invalid x_grid: no. Must be one of"):
        check_choice("x_grid", "no", GridDisplay)


def test_check_number_range() -> None:
    """The shared number check reports which limit was broken."""
    assert check_number_range("n", 3, 1, 5) == 3
    with pytest.raises(ValueError, match=r"Must be between 1 and 5 \(inclusive\)"):
        check_number_range("n", 9, 1, 5)
    with pytest.raises(ValueError, match="Must be at least 1"):
        check_number_range("n", 0, minimum=1)
    with pytest.raises(ValueError, match="Must be at most 5"):
        check_number_range("n", 9, maximum=5)


def test_check_pair() -> None:
    """The shared range check allows empty or missing ranges and two values."""
    assert check_pair("r", None) is None
    assert check_pair("r", []) == []
    assert check_pair("r", ["", ""]) == ["", ""]
    with pytest.raises(ValueError, match=r"Invalid r: \[1, 2, 3\]"):
        check_pair("r", [1, 2, 3])


# Rejections that already existed but had no test


@pytest.mark.parametrize("field", ["type", "display"])
def test_range_annotation_rejects_bad_type_and_display(field) -> None:
    """A range annotation's type must be x or y, and display line or range."""
    with pytest.raises(ValidationError, match=field):
        RangeAnnotation(**{field: "diagonal"})
    assert RangeAnnotation(type="y", display="line").display == "line"


def test_range_annotation_subclasses_need_their_positions() -> None:
    """Range and line annotations raise when a required position is missing."""
    with pytest.raises(ValidationError, match="requires both x0 and x1"):
        XRangeAnnotation(x0=1)
    with pytest.raises(ValidationError, match="requires both y0 and y1"):
        YRangeAnnotation(y1=1)
    assert XRangeAnnotation(x0=1, x1=2).x1 == 2


def test_multiple_column_annotations_need_their_positions() -> None:
    """The multiple column annotation classes raise when a position is missing."""
    with pytest.raises(ValidationError, match="requires both x0 and x1"):
        MultipleColumnXRangeAnnotation(x0="2019")
    with pytest.raises(ValidationError, match="requires both y0 and y1"):
        MultipleColumnYRangeAnnotation(y0=1)
    with pytest.raises(ValidationError, match="requires x0"):
        MultipleColumnXLineAnnotation()
    with pytest.raises(ValidationError, match="requires y0"):
        MultipleColumnYLineAnnotation()
    assert MultipleColumnXLineAnnotation(x0="2019").x0 == "2019"
    assert MultipleColumnYLineAnnotation(y0=3).y0 == 3


def test_line_symbol_and_value_label_cannot_be_disabled() -> None:
    """Leaving out the object is how to turn them off; enabled=False raises."""
    with pytest.raises(ValidationError, match=r"LineSymbol\.enabled cannot be False"):
        LineSymbol(enabled=False)
    with pytest.raises(
        ValidationError, match=r"LineValueLabel\.enabled cannot be False"
    ):
        LineValueLabel(enabled=False)
    assert LineSymbol(enabled=True).enabled is True
    assert LineValueLabel(enabled=True).enabled is True


def test_line_width_and_dash_reject_unknown_values() -> None:
    """A line's width and dash must be known styles."""
    with pytest.raises(ValidationError, match="Invalid width: thick"):
        Line(column="b", width="thick")
    with pytest.raises(ValidationError, match="Invalid dash: dotted"):
        Line(column="b", dash="dotted")
    assert Line(column="b", width="style2", dash="style3").dash == "style3"
    assert Line(column="b", dash=None).dash is None


def test_line_interpolation_rejected_everywhere() -> None:
    """Interpolation is checked on the chart, on each line and on each fill."""
    with pytest.raises(ValidationError, match="Invalid interpolation: wobbly"):
        Line(column="b", interpolation="wobbly")
    with pytest.raises(ValidationError, match="Invalid interpolation: wobbly"):
        AreaFill(from_column="a", to_column="b", interpolation="wobbly")
    assert Line(column="b", interpolation="step").interpolation == "step"


def test_line_symbol_opacity_is_between_zero_and_one() -> None:
    """Symbol opacity is documented as 0 to 1, so other values raise."""
    assert LineSymbol(opacity=0).opacity == 0
    with pytest.raises(ValidationError, match="Invalid opacity: 2"):
        LineSymbol(opacity=2)


def test_bar_overlay_opacity_is_between_zero_and_one() -> None:
    """Overlay opacity outside 0 to 1 raises; inside is kept."""
    assert BarOverlay(to="b", opacity=0.25).opacity == 0.25
    with pytest.raises(ValidationError, match="Invalid opacity: 3"):
        BarOverlay(to="b", opacity=3)


def test_bar_overlays_must_be_overlay_objects_or_dicts() -> None:
    """Overlays can be given as objects or dicts; anything else raises."""
    chart = BarChart(title="t", overlays=[{"to": "b"}, BarOverlay(to="c")])
    saved = chart.serialize_model()["metadata"]["visualize"]["overlays"]
    assert [overlay["to"] for overlay in saved] == ["b", "c"]
    with pytest.raises(ValidationError, match="valid dictionary or instance"):
        BarChart(title="t", overlays=["not an overlay"])


def test_bar_overlay_dict_with_bad_opacity_is_rejected_on_save() -> None:
    """A dict overlay is checked when the chart is saved."""
    chart = BarChart(title="t", overlays=[{"to": "b", "opacity": 9}])
    with pytest.raises(ValidationError, match="Invalid opacity: 9"):
        chart.serialize_model()


def test_arrow_sort_by_and_replace_flags() -> None:
    """Arrow's sort_by is a fixed list; replace_flags is checked."""
    assert ArrowChart(title="t", sort_by="difference").sort_by == "difference"
    with pytest.raises(ValidationError, match="sort_by"):
        ArrowChart(title="t", sort_by="alphabet")


def test_multiple_column_sort_by_and_layout() -> None:
    """MultipleColumnChart's fixed lists reject unknown values."""
    assert MultipleColumnChart(title="t", sort_by="title").sort_by == "title"
    with pytest.raises(ValidationError, match="sort_by"):
        MultipleColumnChart(title="t", sort_by="alphabet")
    with pytest.raises(ValidationError, match="grid_layout"):
        MultipleColumnChart(title="t", grid_layout="wide")


def test_scatter_axis_position_defaults_match_datawrapper() -> None:
    """Datawrapper puts a scatter plot's x axis at the bottom and y axis at the left."""
    visualize = ScatterPlot(title="t").serialize_model()["metadata"]["visualize"]
    assert visualize["x-pos"] == "bottom"
    assert visualize["y-pos"] == "left"
    chart = ScatterPlot(title="t", y_position="right")
    assert chart.serialize_model()["metadata"]["visualize"]["y-pos"] == "right"
