"""Check that ``chart.check()`` finds real mistakes and leaves good charts alone."""

import pandas as pd
import pytest

import datawrapper as dw
from tests.registry import SAMPLE_CLASSES
from tests.utils.roundtrip import build_chart, load_sample, sample_names

TRIPS = [
    {"Year": 2024, "Bus": 5, "Train": 7},
    {"Year": 2025, "Bus": 6, "Train": 9},
]

SAMPLES = [(folder, name) for folder in SAMPLE_CLASSES for name in sample_names(folder)]

#: What is reported about real charts, and why that is fair
REPORTED = {
    ("scatter", "elements"): ["y_range"],  # turned around on purpose
    ("range", "uk-student-subjects"): ["data", "data"],  # "289,575"
    ("choropleth", "unemployment"): ["map_key_format"],  # an old, unused ".0%"
}


def problems(chart: dw.BaseChart) -> dict[str, str]:
    """Give the message for each setting with a problem."""
    return {problem.setting: problem.message for problem in chart.check()}


def line(**settings: object) -> dw.LineChart:
    """Make a line chart of the trips with some settings."""
    return dw.LineChart(**{"title": "Trips", "data": TRIPS, **settings})


def bar(values: list[object], **settings: object) -> dw.BarChart:
    """Make a bar chart with one bar for each value."""
    data = pd.DataFrame({"City": ["Rome", "Oslo", "Lima"][: len(values)]})
    data["Value"] = values
    return dw.BarChart(**{"title": "Cities", "data": data, **settings})


@pytest.mark.parametrize(("folder", "name"), SAMPLES)
def test_real_charts_are_left_alone(folder, name):
    chart = build_chart(SAMPLE_CLASSES[folder], *load_sample(folder, name))
    found = [problem.setting for problem in chart.check()]
    assert found == REPORTED.get((folder, name), [])


def test_a_good_chart_has_no_problems():
    chart = line(
        lines=[dw.Line(column="Bus", color="#c71e1d")],
        color_category={"Train": 3},
        y_grid_format=dw.NumberFormat.ONE_DECIMAL,
        custom_range_y=[0, 10],
        text_annotations=[dw.TextAnnotation(text="Peak", x=2025, y=9)],
    )
    assert chart.check() == []


def test_checking_changes_nothing():
    chart = line(color_category={"bus": "blurple"})
    before = chart.serialize_model()
    assert len(chart.check()) == 2
    assert chart.serialize_model() == before


@pytest.mark.parametrize(
    ("chart", "setting", "words"),
    [
        (
            line(lines=[dw.Line(column="bus")]),
            "lines[0].column",
            'Did you mean "Bus"?',
        ),
        (line(x_column="Month"), "x_column", '"Year", "Bus" and "Train"'),
        (
            dw.MultipleLineChart(title="Trips", data=TRIPS, lines={"Tram": {}}),
            "lines",
            '"Tram" is not a column',
        ),
        (
            dw.DualAxisChart(title="Trips", data=TRIPS, y2_columns=["Tram"]),
            "y2_columns",
            '"Tram" is not a column',
        ),
        (
            line(transformations={"column_format": [{"column": "bus"}]}),
            "transformations.column_format.formats[0].column",
            'Did you mean "Bus"?',
        ),
    ],
)
def test_missing_columns(chart, setting, words):
    assert words in problems(chart)[setting]


def test_other_names_for_no_column():
    chart = line(area_fills=[{"from": "--zero-baseline--", "to": "Bus"}])
    assert chart.check() == []


def test_columns_that_are_computed_exist():
    total = dw.ComputedColumn(name="Total", formula="Bus + Train")
    chart = line(computed_columns=[total], color_category={"Total": "red"})
    assert chart.check() == []


def test_columns_of_live_or_turned_data_are_not_guessed():
    names = {"color_category": {"Tram": "red"}}
    live = line(live_data_url="https://example.com/a.csv", **names)
    turned = line(transformations={"transpose": True}, **names)
    assert live.check() == turned.check() == []


def test_color_names_can_be_rows_or_columns():
    pie = dw.PieChart(
        title="Trips",
        data=[{"Kind": "Bus", "Trips": 5}],
        color_category={"Bus": "red", "Trips": "blue", "Tram": "teal"},
    )
    assert list(problems(pie)) == ["color_category"]
    assert '"Tram" is not in the data' in problems(pie)["color_category"]


@pytest.mark.parametrize(
    "color",
    [
        *("#c00", "#C71E1D", "#c71e1d80", "red", "Red", " red ", "rebeccapurple", "3"),
        *("rgb(200,0,0)", "rgba(200, 0, 0, 0.5)", "hsl(0,100%,40%)", "transparent", ""),
        4,
    ],
)
def test_colors_datawrapper_draws(color):
    assert line(base_color=color).check() == []


@pytest.mark.parametrize("color", ["blurple", "c71e1d", "#12345", "var(--red)"])
def test_text_that_is_not_a_color(color):
    assert "is not a color" in problems(line(base_color=color))["base_color"]


def test_colors_are_checked_inside_other_settings():
    chart = line(
        lines=[dw.Line(column="Bus", color="c71e1d")],
        color_category={"Bus": "blurple"},
        range_annotations=[dw.YLineAnnotation(y0=5, color="gray90")],
    )
    found = problems(chart)
    assert set(found) == {
        "lines[0].color",
        "color_category",
        "range_annotations[0].color",
    }
    assert 'Did you mean "#c71e1d"?' in found["lines[0].color"]


@pytest.mark.parametrize(
    "values",
    [[30, 10], ["30%", "10%"], ["3 000", "1 000"], ["30", "n/a"], ["1,234.5", "9"]],
)
def test_numbers_datawrapper_reads(values):
    assert bar(values).check() == []


@pytest.mark.parametrize(
    "values", [["$30", "$1,000"], ["30\u20ac", "10\u20ac"], ["3m", "1m"], ["$5", "7"]]
)
def test_numbers_with_a_sign_or_unit(values):
    assert "are not drawn" in problems(bar(values))["data"]


def test_a_comma_can_be_read_as_a_decimal_sign():
    assert "start of the decimals" in problems(bar(["3,000", "500"]))["data"]


def test_text_columns_and_tables_can_hold_prices():
    text = {"column_format": [{"column": "Value", "type": "text"}]}
    assert bar(["$30", "$10"], transformations=text).check() == []
    table = dw.TableChart(title="Prices", data=[{"Item": "Desk", "Price": "$30"}])
    assert table.check() == []


def test_no_data():
    assert problems(dw.BarChart(title="Trips")) == {"data": "The chart has no data."}


def test_a_lost_index():
    data = pd.DataFrame(TRIPS).set_index("Year")
    assert 'index of the DataFrame ("Year")' in problems(line(data=data))["data"]
    kept = pd.DataFrame(TRIPS)
    assert line(data=kept[kept["Bus"] > 5]).check() == []


@pytest.mark.parametrize("text", [",.0f", ".1f", "{:.1f}", "$,.2f", ".0%", "%Y", ",d"])
def test_formats_from_other_tools(text):
    assert "Python or D3" in problems(line(y_grid_format=text))["y_grid_format"]


@pytest.mark.parametrize("style", [*dw.NumberFormat, *dw.DateFormat, "auto", "-", ""])
def test_datawrapper_formats(style):
    assert line(y_grid_format=style).check() == []


def test_shares_with_a_percent_format():
    percent = {"value_label_format": dw.NumberFormat.PERCENT_INTEGER}
    assert "multiply" in problems(bar([0.35, 0.9], **percent))["value_label_format"]
    assert bar([35, 90], **percent).check() == []
    multiplied = {"column_format": [{"column": "Value", "number_divisor": -2}]}
    assert bar([0.35, 0.9], transformations=multiplied, **percent).check() == []


def test_ranges():
    assert "down to 0" in problems(line(custom_range_y=[10, 0]))["custom_range_y"]
    assert "starts and ends at 5" in str(line(custom_range_y=[5, 5]).check()[0])
    assert line(custom_range_x=["2024-01-01", ""]).check() == []


def test_notes_far_outside_the_data():
    chart = line(
        text_annotations=[
            dw.TextAnnotation(text="too high", x=2025, y=900),
            dw.TextAnnotation(text="a slip", x=20250, y=6),
            dw.TextAnnotation(text="just above", x=2025, y=20),
        ]
    )
    assert set(problems(chart)) == {"text_annotations[0].y", "text_annotations[1].x"}
    chart.custom_range_y = [0, 1000]
    assert set(problems(chart)) == {"text_annotations[1].x"}


def test_base_maps():
    assert dw.SymbolMap(title="x", data=TRIPS, basemap="us-states").check() == []
    chart = dw.ChoroplethMap(title="x", data=TRIPS, basemap="us-state")
    assert "Did you mean" in problems(chart)["basemap"]


@pytest.mark.parametrize("in_place", [True, False])
def test_data_changed_after_opening(in_place):
    """Names that stopped matching since the chart was opened are reported."""
    metadata, csv = load_sample("line", "cigarettes")
    chart = build_chart(dw.LineChart, metadata, csv)
    assert chart.check() == []
    used = next(name for name in chart.color_category if name in chart.data.columns)
    if in_place:
        chart.data.rename(columns={used: "A new name"}, inplace=True)
    else:
        chart.data = chart.data.rename(columns={used: "A new name"})
    assert f'"{used}" is not in the data' in problems(chart)["color_category"]


def test_long_lists_of_columns_are_cut_short():
    data = [{f"c{number}": number for number in range(12)}]
    chart = dw.LineChart(title="x", data=data, x_column="z")
    assert problems(chart)["x_column"].endswith('"c7" and 4 more.')


def test_grouped_multiple_line_data_names_its_panels():
    """A panel named in the second column of grouped data is not a mistake."""
    import datawrapper as dw

    data = [
        {"Year": 2020, "Panel": "Rain", "Rome": 3},
        {"Year": 2021, "Panel": "Rain", "Rome": 4},
    ]
    chart = dw.MultipleLineChart(
        title="Weather",
        data=data,
        panels=[dw.MultipleColumnPanel(column="Rain", title="Rain, in mm")],
    )
    assert chart.check() == []

    chart.panels = [dw.MultipleColumnPanel(column="Snow", title="Snow")]
    assert [problem.setting for problem in chart.check()] == ["panels[0].column"]


def test_panel_names_only_count_for_panel_settings():
    """A panel name is not a series, so it is still a mistake as a sort column."""
    import datawrapper as dw

    data = [{"Year": 2020, "Panel": "Rain", "Rome": 3}]
    chart = dw.MultipleLineChart(
        title="Weather", data=data, sort=True, sort_column="Rain"
    )
    assert [problem.setting for problem in chart.check()] == ["sort_column"]
