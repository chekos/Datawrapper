"""Tests for details that no other test noticed when ``make break-the-code`` broke them.

Each one checks something a user of the library could see.
"""

import json
from unittest.mock import Mock, patch

import pytest

import datawrapper as dw
from datawrapper.charts.checks import ChartTable
from datawrapper.charts.models.custom_basemap import _longitude_span
from datawrapper.charts.models.locator import MapView
from datawrapper.charts.models.maps import convert_old_map_settings
from datawrapper.charts.models.points import PointCheck
from datawrapper.charts.models.regions import RegionCheck
from datawrapper.charts.models.symbols import convert_old_symbol_settings

YEARS = [{"Year": 2024, "Bus": 50}, {"Year": 2025, "Bus": 60}]


def problems(chart: dw.BaseChart) -> dict[str, str]:
    """Give the message for each setting that ``check()`` finds fault with."""
    return {problem.setting: problem.message for problem in chart.check()}


def visualize(chart: dw.BaseChart) -> dict:
    """Give the ``visualize`` settings the chart would save."""
    return chart.serialize_model()["metadata"]["visualize"]


def read(chart_class: type[dw.BaseChart], settings: dict) -> dw.BaseChart:
    """Read a chart with some saved ``visualize`` settings, as ``get()`` does."""
    response = {
        "type": chart_class.model_fields["chart_type"].default,
        "title": "t",
        "metadata": {"visualize": settings},
    }
    return chart_class(**chart_class.deserialize_model(response))


# Creating and copying charts


@pytest.mark.parametrize("bad_id", [123, "", None])
@pytest.mark.parametrize(
    ("action", "method"), [("duplicate", "copy_chart"), ("fork", "fork_chart")]
)
def test_a_copy_with_an_id_that_is_not_text_is_refused(action, method, bad_id):
    client = Mock()
    getattr(client, method).return_value = {"id": bad_id}
    chart = dw.BarChart(title="t")
    chart.chart_id = "abc12"
    with (
        patch.object(dw.BarChart, "_get_client", return_value=client),
        pytest.raises(ValueError, match="Invalid chart ID received from API"),
    ):
        getattr(chart, action)()


@pytest.mark.parametrize("bad_id", [123, "", None])
def test_a_new_chart_with_an_id_that_is_not_text_is_refused(bad_id):
    client = Mock()
    client.create_chart.return_value = {"id": bad_id}
    with (
        patch.object(dw.BarChart, "_get_client", return_value=client),
        pytest.raises(ValueError, match="Invalid chart ID received from API"),
    ):
        dw.BarChart(title="t").create()


# Settings that are saved or read


def test_axis_labels_saved_without_a_switch_are_on():
    chart = read(dw.ColumnChart, {"yAxisLabels": {"placement": "inside"}})
    assert chart.y_grid_labels == "inside"


def test_independent_scales_are_rounded_unless_switched_off():
    chart = read(dw.MultipleLineChart, {"independentYScales": {"enabled": True}})
    assert chart.independent_y_scales is True
    assert chart.independent_y_scales_rounded is True


@pytest.mark.parametrize(
    ("given", "saved"), [(True, "on"), (False, "off"), (dw.GridDisplay.TICKS, "ticks")]
)
def test_the_grid_can_be_true_false_or_a_named_style(given, saved):
    settings = visualize(dw.LineChart(title="t", x_grid=given, y_grid=given))
    assert (settings["x-grid"], settings["y-grid"]) == (saved, saved)


def test_a_connector_line_assigned_as_a_dictionary_is_saved():
    note = dw.TextAnnotation(text="Peak", x=1, y=2)
    note.connector_line = {"type": "curveRight"}
    line = note.serialize_model()["connectorLine"]
    assert (line["type"], line["enabled"]) == ("curveRight", True)


def test_category_colors_turn_their_switch_back_on():
    bar = dw.TableBar(use_category_colors=True)
    bar.use_category_colors = False
    assert bar.use_category_colors is False
    bar.category_colors = {"Asia": 1}
    assert bar.use_category_colors is True


def test_a_heatmap_given_to_a_new_table_is_not_looked_up():
    table = dw.TableChart(title="t", heatmap=dw.TableHeatmap(range_max=5))
    assert table._needs_saved_heatmap() is False


# Maps


def test_an_old_color_scale_becomes_the_current_one():
    old = {
        "gradient": {
            "colors": [{"c": "#fff", "p": 0}, {"c": "#000", "p": 1}],
            "stops": [{"p": part / 5, "v": part * 10} for part in range(6)],
        },
        "map-key-position": "br",
    }
    new = convert_old_map_settings(old, "d3-maps-choropleth")
    assert new["colorscale"] == {
        "mode": "continuous",
        "stops": "quantiles",
        "interpolation": "quantiles-6",
        "colors": [
            {"color": "#fff", "position": 0},
            {"color": "#000", "position": 1},
        ],
        "rangeMin": 0,
        "rangeMax": 50,
        "rangeCenter": "",
        "stopCount": 5,
        "palette": 0,
        "categoryOrder": [],
        "categoryLabels": {},
        "map": {},
    }
    assert new["legends"]["color"]["labels"] == "ranges"


def test_old_symbol_groups_keep_the_old_defaults():
    old = {"cluster-symbols": "noverlap"}
    clustering = convert_old_symbol_settings(old)["clustering"]
    assert (clustering["iterations"], clustering["tolerance"]) == (1, 0)


def test_shapes_that_circle_the_world_fill_the_whole_map():
    thirds = [[[-180, 0], [-60, 0]], [[-60, 0], [60, 0]], [[60, 0], [180, 0]]]
    assert _longitude_span(thirds) == (-180, 180)


def test_points_on_the_edge_of_the_world_are_possible():
    rows = [("90", "180", "0.5"), ("-90", "-180", "0"), ("0", "180.5", "1")]
    report = PointCheck(rows).run()
    assert report.impossible_coordinates == [3]
    assert report.hidden_sizes == [2]


def test_a_wrong_kind_of_key_lists_the_right_ones():
    check = RegionCheck("us-states", None, [("Ohio", None)])
    report = check._cannot("fips", "no such key", "fips", ["name", "code"])
    assert report.available_keys == ["name", "code"]


# Locator maps


def test_other_content_of_a_marker_file_is_kept():
    file = {"version": 7, "markers": [{"type": "point", "coordinates": [1, 2]}]}
    chart = dw.LocatorMap._build({}, json.dumps(file))
    chart.markers = [dw.PointMarker(longitude=3, latitude=4)]
    saved = json.loads(chart.serialize_data())
    assert saved["version"] == 7
    assert [marker["coordinates"] for marker in saved["markers"]] == [[3, 4]]


@pytest.mark.parametrize("center", [[-180, -90], [180, 90]])
def test_a_view_can_be_centered_on_the_edge_of_the_world(center):
    view = MapView.deserialize_model({"center": center})
    assert [view["longitude"], view["latitude"]] == center


def test_only_moving_the_view_drops_its_fit():
    fit = {"top": [0, 1]}
    view = MapView(longitude=1, latitude=2, zoom=3, fit=fit)
    view.pitch = 30
    view.zoom = 3
    assert view.fit == fit
    view.zoom = 4
    assert view.fit is None


def test_only_the_shape_of_a_marker_cannot_be_taken_away():
    route = dw.LineMarker(coordinates=[(1, 2), (3, 4)], color="#ff0000")
    route.color = None
    assert route.color is None
    with pytest.raises(ValueError, match="A shape needs"):
        route.feature = None


# chart.check()


def test_only_the_eight_first_names_are_listed():
    for count, end in [(8, '"c6" and "c7".'), (9, '"c7" and 1 more.')]:
        data = [{f"c{number}": number for number in range(count)}]
        chart = dw.LineChart(title="t", data=data, x_column="z")
        assert problems(chart)["x_column"].endswith(end)


def test_a_locator_map_is_not_checked_as_a_table():
    marker = dw.PointMarker(longitude=1, latitude=2)
    assert dw.LocatorMap(title="t", markers=[marker]).check() == []


def test_a_share_of_exactly_one_is_still_a_share():
    percent = dw.NumberFormat.PERCENT_INTEGER
    for last, found in [(1, ["value_label_format"]), (1.5, [])]:
        data = [{"City": "Rome", "Share": 0.4}, {"City": "Oslo", "Share": last}]
        chart = dw.BarChart(title="t", data=data, value_label_format=percent)
        assert list(problems(chart)) == found


@pytest.mark.parametrize(
    ("y", "found"), [(120, []), (121, ["text_annotations[0].y"]), (-60, [])]
)
def test_a_note_may_be_as_far_out_as_the_data_is_tall(y, found):
    # The data is drawn from 0 to 60.
    note = dw.TextAnnotation(text="n", x=2025, y=y)
    chart = dw.LineChart(title="t", data=YEARS, text_annotations=[note])
    assert list(problems(chart)) == found


def test_a_range_makes_room_for_notes_below_the_data():
    note = dw.TextAnnotation(text="n", x=2025, y=-300)
    chart = dw.LineChart(title="t", data=YEARS, text_annotations=[note])
    assert list(problems(chart)) == ["text_annotations[0].y"]
    chart.custom_range_y = [-200, 60]
    assert chart.check() == []


def test_only_stacked_charts_reach_one_hundred():
    note = dw.TextAnnotation(text="n", x=2025, y=190)
    found = {
        chart_class: list(
            problems(chart_class(title="t", data=YEARS, text_annotations=[note]))
        )
        for chart_class in (dw.LineChart, dw.AreaChart)
    }
    assert found == {dw.LineChart: ["text_annotations[0].y"], dw.AreaChart: []}


def test_a_chart_with_live_data_needs_no_data_of_its_own():
    chart = dw.LineChart(title="t", live_data_url="https://example.com/a.csv")
    assert chart.check() == []


def test_shares_are_fine_where_datawrapper_works_out_the_percentages():
    data = [{"City": "Rome", "Share": 0.4}, {"City": "Oslo", "Share": 0.6}]
    settings = {
        "title": "t",
        "data": data,
        "value_label_format": dw.NumberFormat.PERCENT_INTEGER,
    }
    assert dw.PieChart(**settings).check() == []
    assert dw.StackedBarChart(stack_percentages=True, **settings).check() == []


def test_rows_shorter_than_the_header_can_be_read():
    assert ChartTable(["a", "b"], [["1"], ["2", "3"]]).column(1) == ["3"]
