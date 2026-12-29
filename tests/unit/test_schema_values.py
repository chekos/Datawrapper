"""Values Datawrapper's published settings list allows, loaded and saved again (#1014)."""

import pytest
from pydantic import ValidationError

import datawrapper as dw
from tests.registry import CHART_CLASSES


def load(type_id: str, visualize: dict, *, forget: bool = False):
    """Load a chart as the API would send it.

    Args:
        type_id: The Datawrapper chart type.
        visualize: Its ``visualize`` settings.
        forget: Drop the copy of the original settings, so only what the class itself
            understood is written back.

    Returns:
        The chart.
    """
    chart_class = CHART_CLASSES[type_id]
    response = {
        "id": "abcde",
        "type": type_id,
        "title": "t",
        "metadata": {"visualize": visualize},
    }
    values = chart_class.deserialize_model(response)
    if forget:
        values.pop("raw_metadata", None)
    return chart_class(**values)


def saved(chart) -> dict:
    """Give the ``visualize`` settings a chart would send."""
    return chart.serialize_model()["metadata"]["visualize"]


WITH_COLOR_MAP = [
    type_id
    for type_id, chart_class in CHART_CLASSES.items()
    if "color_category" in chart_class.model_fields
]


@pytest.mark.parametrize("type_id", WITH_COLOR_MAP)
def test_a_category_color_can_be_a_palette_number(type_id):
    chart = load(type_id, {"color-category": {"map": {"a": 3, "b": "#ff0000"}}})
    assert chart.color_category == {"a": 3, "b": "#ff0000"}
    assert saved(chart)["color-category"]["map"] == {"a": 3, "b": "#ff0000"}


@pytest.mark.parametrize("number", [0, 3])
@pytest.mark.parametrize(
    "type_id",
    ["column-chart", "multiple-columns", "d3-bars-stacked", "stacked-column-chart"],
)
def test_a_negative_color_can_be_a_palette_number(type_id, number):
    setting = {"enabled": True, "value": number}
    chart = load(type_id, {"negativeColor": setting})
    assert chart.negative_color == number
    assert saved(chart)["negativeColor"] == setting


@pytest.mark.parametrize(
    ("type_id", "key", "value"),
    [
        ("d3-scatter-plot", "color-outline", 0),
        ("d3-range-plot", "range-end-color", 2),
        ("waterfall", "colorTotal", 0),
        ("waterfall", "colorPositive", 1),
        ("waterfall", "colorNegative", 2),
        ("d3-arrow-plot", "label-alignment", "direct"),
        ("d3-bars", "value-label-alignment", "diverging"),
        ("d3-bars-split", "value-label-alignment", "diverging"),
        ("d3-bars-grouped", "value-label-alignment", "diverging"),
        ("locator-map", "style", "newsroom-light"),
    ],
)
def test_a_value_is_read_and_written_back(type_id, key, value):
    assert saved(load(type_id, {key: value}, forget=True))[key] == value


@pytest.mark.parametrize(
    ("type_id", "section", "key", "value"),
    [
        ("d3-pies", "group", "color", 0),
        ("d3-donuts", "group", "color", 1),
        ("d3-multiple-pies", "group", "color", 1),
        ("d3-multiple-donuts", "group", "color", 1),
        ("election-donut-chart", "group", "color", 1),
        ("d3-arrow-plot", "sort-range", "by", "diff"),
        ("d3-range-plot", "sort-range", "by", "change"),
        ("waterfall", "valueLabels", "format", "0.00"),
        ("waterfall", "valueLabelsDifferences", "format", "0.0"),
        ("multiple-lines", "sort", "series", "rank"),
    ],
)
def test_a_value_in_a_section_is_read_and_written_back(type_id, section, key, value):
    chart = load(type_id, {section: {key: value}}, forget=True)
    assert saved(chart)[section][key] == value


@pytest.mark.parametrize("type_id", ["column-chart", "multiple-columns"])
def test_an_overlay_color_can_be_a_palette_number(type_id):
    overlay = {"type": "value", "from": "--zero-baseline--", "to": "a", "color": 1}
    chart = load(type_id, {"overlays": [overlay]})
    assert chart.overlays[0].color == 1
    assert saved(chart)["overlays"][0]["color"] == 1


def test_a_line_color_can_be_a_palette_number():
    line = dw.Line(column="a", color=0)
    assert saved(dw.LineChart(lines=[line]))["color-category"]["map"] == {"a": 0}


def test_a_size_legend_title_can_go_on_the_right():
    size = {"enabled": True, "titleEnabled": True, "titlePosition": "right"}
    chart = load("d3-maps-symbols", {"legends": {"size": size}}, forget=True)
    assert saved(chart)["legends"]["size"]["titlePosition"] == "right"


def test_waterfall_formats_and_panel_sort_column_are_left_out_unless_set():
    waterfall = saved(dw.WaterfallChart(value_labels_enabled=True))
    assert "format" not in waterfall["valueLabels"]
    assert "valueLabelsDifferences" not in waterfall
    assert "series" not in saved(dw.MultipleLineChart())["sort"]


def test_the_word_arrow_charts_used_to_save_loads_as_datawrapper_draws_it():
    chart = load("d3-arrow-plot", {"sort-range": {"enabled": True, "by": "difference"}})
    assert chart.sort_by == "start"
    with pytest.raises(ValidationError):
        dw.ArrowChart.model_validate({"sort_by": "difference"})
