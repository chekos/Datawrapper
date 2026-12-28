"""Tests for :class:`datawrapper.ChoroplethMap`."""

import csv
import io
from copy import deepcopy
from unittest.mock import Mock

import pandas as pd
import pytest
from pydantic import ValidationError

import datawrapper as dw
from datawrapper.chart_data import ChartDataReader
from datawrapper.charts.models.maps import convert_old_legend
from datawrapper.charts.models.settings import JsonObject
from tests.utils.roundtrip import build_chart, load_sample, round_trip, sample_names

SAMPLES = sample_names("choropleth")

#: The uploaded base maps among the samples.
UPLOADED = ("life-expectancy", "swedish-spring")


def lost(before: object, after: object, path: str = "") -> list[str]:
    """List the settings in ``before`` that ``after`` lacks or holds differently.

    A format or annotation the library writes with more detail is not a loss,
    so only what was there is compared. Empty containers count as equal, and
    a number saved as text equals the number.

    Args:
        before: A value from the original chart.
        after: The same value as saved.
        path: Where the values sit, used in the report.

    Returns:
        One line for each lost or changed value.

    Examples:
        >>> lost({"a": 1, "b": []}, {"a": 2})
        ['a: 1 -> 2']
    """
    if before in ([], {}, "") and after in (None, [], {}, ""):
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        return [
            line
            for key, value in before.items()
            for line in lost(value, after.get(key), f"{path}.{key}".lstrip("."))
        ]
    if isinstance(before, list) and isinstance(after, list):
        if len(before) != len(after):
            return [f"{path}: length {len(before)} -> {len(after)}"]
        return [
            line
            for i, (old, new) in enumerate(zip(before, after, strict=True))
            for line in lost(old, new, f"{path}[{i}]")
        ]
    return [] if before == after else [f"{path}: {before!r} -> {after!r}"]


def load(name: str) -> tuple[dw.ChoroplethMap, JsonObject]:
    """Build a sample map the way ``get()`` does.

    Args:
        name: The sample name.

    Returns:
        The map and the sample's metadata.

    Examples:
        >>> chart, original = load("unemployment")  # doctest: +SKIP
    """
    response, csv = load_sample("choropleth", name)
    chart = build_chart(dw.ChoroplethMap, response, csv)
    assert isinstance(chart, dw.ChoroplethMap)
    return chart, response["metadata"]


def saved(chart: dw.ChoroplethMap, section: str = "visualize") -> dict:
    """Give one section of the settings a map would save.

    Args:
        chart: The map.
        section: The section of ``metadata``.

    Returns:
        The section.

    Examples:
        >>> saved(dw.ChoroplethMap(zoomable=True))["zoomable"]
        True
    """
    return chart.serialize_model()["metadata"][section]


def mocked_update(chart: dw.ChoroplethMap) -> dict:
    """Run ``update()`` against a mock client.

    Args:
        chart: A loaded map.

    Returns:
        The ``metadata`` that was sent.

    Examples:
        >>> mocked_update(load("unemployment")[0])  # doctest: +SKIP
    """
    client = Mock()
    client._access_token = "test-token"
    chart._client = client
    chart.update()
    return client.update_chart.call_args.kwargs["metadata"]


def test_there_are_twelve_samples() -> None:
    """The twelve approved samples are all present."""
    assert len(SAMPLES) == 12


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_loses_nothing(name: str) -> None:
    """Every setting in every sample is saved as it was."""
    chart, original = load(name)
    original = {
        **original,
        "visualize": convert_old_legend(original["visualize"]),
    }
    assert lost(original, chart.serialize_model()["metadata"]) == []


@pytest.mark.parametrize("name", SAMPLES)
def test_no_visualize_setting_is_added(name: str) -> None:
    """A loaded map gains no new map setting."""
    chart, original = load(name)
    assert set(saved(chart)) - set(convert_old_legend(original["visualize"])) <= {
        # Written by every chart class in this library.
        "dark-mode-invert",
        "sharing",
    }


def test_get_chart_returns_the_map_class() -> None:
    """The registry maps the Datawrapper type to the class."""
    from datawrapper.charts.registry import CHART_CLASSES

    assert CHART_CLASSES["d3-maps-choropleth"] is dw.ChoroplethMap


def test_old_map_keeps_its_cropping() -> None:
    """An old map gets no ``mapView``."""
    chart, _ = load("thuringia-unemployment")
    assert "mapView" not in saved(chart)


@pytest.mark.parametrize("name", UPLOADED)
def test_uploaded_base_map_survives(name: str) -> None:
    """The settings of an uploaded base map are saved as they were."""
    chart, original = load(name)
    chart.title = "New title"
    sent = mocked_update(chart)["visualize"]
    assert chart.basemap == "custom_upload"
    for key in ("basemap", "basemapFilename", "basemapProjection", "basemapRegions"):
        assert sent[key] == original["visualize"][key]


def test_changing_one_setting_leaves_the_rest() -> None:
    """Only the changed setting differs after a load and save."""
    chart, _ = load("australian-ages")
    before = chart.serialize_model()
    chart.hide_region_borders = True
    after = chart.serialize_model()
    assert lost(before, after) == [
        "metadata.visualize.hide-region-borders: False -> True"
    ]


def test_loaded_columns_and_tooltip() -> None:
    """The columns and tooltip are read into fields."""
    chart, _ = load("minimum-wage")
    assert chart.basemap == "us-states"
    assert chart.basemap_key == "NAME"
    assert chart.key_column == "State"
    assert chart.value_column == "Minimum wage"
    assert chart.pattern_column == "Conditions"
    assert chart.label_column is None
    assert chart.tooltip_title == "{{ state }}"
    assert chart.tooltip_enabled is True


def test_new_map_writes_only_what_was_set() -> None:
    """A new map with nothing set saves no map settings of its own."""
    model = dw.ChoroplethMap(title="Map").serialize_model()["metadata"]
    assert set(model["visualize"]) == {"dark-mode-invert", "sharing"}
    assert "axes" not in model


def test_new_map_settings_are_saved_under_datawrappers_names() -> None:
    """Each field is written under its Datawrapper name."""
    chart = dw.ChoroplethMap(
        basemap="us-states",
        basemap_key="NAME",
        key_column="state",
        value_column="rate",
        label_column="name",
        pattern_column="note",
        tooltip_enabled=False,
        tooltip_title="{{ state }}",
        tooltip_body="{{ rate }}",
        tooltip_sticky=True,
        map_view="crop",
        crop_padding=0,
        hide_empty_regions=False,
        zoomable=False,
        zoom_button_position="tr",
        max_map_height=500,
        map_padding=0,
        map_align="left",
        hide_region_borders=True,
        text_annotations=[{"text": "Oslo", "x": 10.7, "y": 59.9}],
    )
    visualize = saved(chart)
    assert saved(chart, "axes") == {
        "keys": "state",
        "values": "rate",
        "labels": "name",
        "pattern": "note",
    }
    assert visualize["tooltip"] == {
        "enabled": False,
        "title": "{{ state }}",
        "body": "{{ rate }}",
        "sticky": True,
    }
    expected = {
        "basemap": "us-states",
        "map-key-attr": "NAME",
        "mapView": "crop",
        "mapViewCropPadding": 0,
        "hide-empty-regions": False,
        "zoomable": False,
        "zoom-button-pos": "tr",
        "max-map-height": 500,
        "map-padding": 0,
        "map-align": "left",
        "hide-region-borders": True,
    }
    assert {key: visualize[key] for key in expected} == expected
    [note] = visualize["text-annotations"]
    assert note["position"] == {"x": 10.7, "y": 59.9}


@pytest.mark.parametrize(
    ("settings", "view"),
    [
        ({"hide_empty_regions": True}, "crop"),
        ({"hide_empty_regions": True, "map_view": "full"}, "full"),
        ({"hide_empty_regions": False}, None),
        ({}, None),
    ],
)
def test_hiding_empty_regions_crops_a_new_map(settings: dict, view: str | None) -> None:
    """Hiding empty regions turns cropping on unless a view was chosen."""
    assert saved(dw.ChoroplethMap(**settings)).get("mapView") == view


def test_hiding_empty_regions_crops_a_loaded_map() -> None:
    """Turning it on for a full map crops it."""
    chart, _ = load("unemployment")
    assert chart.map_view == "full"
    chart.hide_empty_regions = True
    assert saved(chart)["mapView"] == "crop"


def test_leading_zeros_survive_on_a_new_map() -> None:
    """The key column is uploaded and saved as text."""
    chart = dw.ChoroplethMap(
        data=pd.DataFrame({"fips": ["01001"], "rate": [1.5]}),
        key_column="fips",
        value_column="rate",
    )
    assert chart.serialize_data() == "fips,rate\n01001,1.5\n"
    assert saved(chart, "data")["column-format"] == {"fips": {"type": "text"}}


def test_key_column_format_can_be_chosen() -> None:
    """A format given in ``transformations`` wins over text."""
    chart = dw.ChoroplethMap(
        key_column="fips",
        transformations={"column_format": [{"column": "fips", "type": "number"}]},
    )
    assert saved(chart, "data")["column-format"] == {"fips": {"type": "number"}}


def test_loaded_map_gets_no_new_key_format() -> None:
    """A loaded map's columns are not given a format."""
    chart, original = load("australian-ages")
    assert original["data"]["column-format"]["LGA name"] == []
    assert saved(chart, "data")["column-format"].get("LGA name") in (None, {})


def test_created_map_keeps_sending_the_key_as_text() -> None:
    """A map made by this object stays a new map after ``create()``."""
    chart = dw.ChoroplethMap(key_column="fips")
    client = Mock()
    client._access_token = "test-token"
    client.create_chart.return_value = {"id": "abc12"}
    chart._client = client
    chart.create()
    sent = mocked_update(chart)
    assert sent["data"]["column-format"] == {"fips": {"type": "text"}}


def test_removing_a_setting_sends_null() -> None:
    """A setting set back to ``None`` is removed in Datawrapper."""
    chart, _ = load("minimum-wage")
    assert chart.patterns is not None
    chart.patterns.enabled = False
    chart.pattern_column = None
    chart.tooltip_body = None
    sent = mocked_update(chart)
    assert sent["axes"]["pattern"] is None
    assert sent["visualize"]["tooltip"]["body"] is None
    assert sent["visualize"]["tooltip"]["title"] == "{{ state }}"


def test_removing_every_annotation_saves_an_empty_list() -> None:
    """Clearing the list replaces the saved one."""
    chart, _ = load("internet-use")
    chart.text_annotations = []
    assert saved(chart)["text-annotations"] == []


@pytest.mark.parametrize(
    ("field", "value"),
    [("map_view", "zoom"), ("zoom_button_position", "top"), ("map_align", "up")],
)
def test_unknown_choice_is_refused(field: str, value: str) -> None:
    """A value Datawrapper does not have raises an error."""
    with pytest.raises(ValidationError):
        dw.ChoroplethMap(**{field: value})


def test_unknown_stored_choice_is_kept() -> None:
    """A loaded value outside the choices is not read, and is saved as it was."""
    response, csv = load_sample("choropleth", "unemployment")
    response["metadata"]["visualize"]["map-align"] = "justify"
    chart = build_chart(dw.ChoroplethMap, response, csv)
    assert isinstance(chart, dw.ChoroplethMap)
    assert chart.map_align is None
    assert saved(chart)["map-align"] == "justify"


@pytest.mark.parametrize("name", SAMPLES)
def test_second_save_of_data_is_the_same(name: str) -> None:
    """Reading a saved map and saving again changes nothing."""
    assert round_trip(dw.ChoroplethMap, "choropleth", name).unstable() == {}


def cells(text: str) -> list[list[str]]:
    """Split chart data into rows of cells, whatever its delimiter.

    A blank line counts as a row of empty cells.

    Args:
        text: The chart data.

    Returns:
        The rows, with the header first.

    Examples:
        >>> cells("a;b\\n\\n1;2\\n")
        [['a', 'b'], ['', ''], ['1', '2']]
    """
    delimiter = ChartDataReader().guess_delimiter(text)
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
    return [row or [""] * len(rows[0]) for row in rows]


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_data_is_saved_as_written(name: str) -> None:
    """Every row and cell of a loaded map is uploaded as it was."""
    chart, _ = load(name)
    _, original = load_sample("choropleth", name)
    data = chart.serialize_data()
    assert data is not None
    assert cells(data) == cells(original)


def test_loaded_numeric_keys_survive_an_empty_cell() -> None:
    """A row without a key does not turn ``36061`` into ``36061.0``."""
    response, _ = load_sample("choropleth", "unemployment")
    chart = build_chart(dw.ChoroplethMap, response, "fips,rate\n36061,1\n,2\n")
    assert chart.serialize_data() == "fips,rate\n36061,1\n,2\n"


@pytest.mark.parametrize("stored", ["full", None])
def test_chosen_view_wins_on_a_loaded_map(stored: str | None) -> None:
    """Asking for the full map is obeyed, even when it was the saved view."""
    response, csv_data = load_sample("choropleth", "unemployment")
    if stored is None:
        del response["metadata"]["visualize"]["mapView"]
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.hide_empty_regions = True
    chart.map_view = "full"
    assert saved(chart)["mapView"] == "full"


#
# Colors
#

#: The samples that save a color scale with category colors.
CATEGORY_SAMPLES = ("antarctic-claims", "books-read", "unemployment")


def scale_of(chart: dw.ChoroplethMap) -> dw.MapColorScale:
    """Give the color scale of a map that has one.

    Args:
        chart: The map.

    Returns:
        Its color scale.

    Examples:
        >>> scale_of(load("unemployment")[0])  # doctest: +SKIP
    """
    assert chart.color_scale is not None
    return chart.color_scale


def written_scale(scale: dw.MapColorScale) -> JsonObject:
    """Give the ``colorscale`` a new map with this scale would save.

    Args:
        scale: The color scale.

    Returns:
        The saved settings.

    Examples:
        >>> written_scale(dw.MapColorScale(range_max=5))
        {'rangeMax': '5'}
    """
    return saved(dw.ChoroplethMap(color_scale=scale))["colorscale"]


def test_a_new_map_writes_only_what_was_set() -> None:
    """No setting, and no color list, is made up."""
    assert "colorscale" not in saved(dw.ChoroplethMap())
    assert "colorscale" not in saved(dw.ChoroplethMap(color_scale=dw.MapColorScale()))
    assert written_scale(dw.MapColorScale(mode="discrete")) == {"mode": "discrete"}


def test_colors_are_spread_evenly() -> None:
    """Plain colors get their places on the scale."""
    scale = dw.MapColorScale(colors=["#ffffff", "#999999", "#000000"])
    assert written_scale(scale) == {
        "colors": [
            {"color": "#ffffff", "position": 0.0},
            {"color": "#999999", "position": 0.5},
            {"color": "#000000", "position": 1.0},
        ]
    }


def test_colors_can_be_placed() -> None:
    """A ``ColorStop`` says where its color sits."""
    scale = dw.MapColorScale(
        colors=[
            dw.ColorStop(color="#ffffff", position=0.0),
            dw.ColorStop(color="#000000", position=0.8),
        ]
    )
    assert [stop["position"] for stop in written_scale(scale)["colors"]] == [0.0, 0.8]


@pytest.mark.parametrize("colors", [[], ["#ffffff"], [0, 1]])
def test_unusable_colors_are_refused(colors: list) -> None:
    """An empty list draws white to black, and palette numbers draw black."""
    with pytest.raises(ValidationError):
        dw.MapColorScale(colors=colors)


def test_an_emptied_color_list_is_not_written() -> None:
    """Emptying the list in place never saves an empty list."""
    scale = dw.MapColorScale(colors=["#ffffff", "#000000"], mode="continuous")
    assert scale.colors is not None
    scale.colors.clear()
    assert written_scale(scale) == {"mode": "continuous"}


def test_custom_boundaries_are_saved_with_blank_ends() -> None:
    """The plain list is padded, and the number of steps is worked out."""
    assert written_scale(dw.MapColorScale(custom_stops=[7, 10, 13, 16])) == {
        "mode": "discrete",
        "stops": "custom",
        "stopCount": 5,
        "customStops": [None, 7, 10, 13, 16, None],
    }


def test_custom_boundaries_come_back_as_given() -> None:
    """Loading a saved map gives the plain list again."""
    chart = dw.ChoroplethMap(color_scale=dw.MapColorScale(custom_stops=[7, 10.5, 16]))
    loaded = build_chart(dw.ChoroplethMap, chart.serialize_model(), "a\n1\n")
    assert isinstance(loaded, dw.ChoroplethMap)
    assert scale_of(loaded).custom_stops == [7, 10.5, 16]


def test_a_wrong_number_of_steps_is_refused() -> None:
    """A step count that does not match the boundaries draws a false class."""
    scale = dw.MapColorScale(custom_stops=[1, 2])
    scale.stop_count = 7
    with pytest.raises(ValueError, match="color_scale has 2 custom_stops"):
        written_scale(scale)
    with pytest.raises(ValueError, match="needs custom_stops"):
        written_scale(dw.MapColorScale(stops="custom"))


def test_a_loaded_map_with_disagreeing_boundaries_can_be_saved() -> None:
    """Only a change to the boundary settings is checked."""
    stored = {"stops": "custom", "stopCount": 5, "customStops": [None, 1, 2]}
    chart = build_chart(
        dw.ChoroplethMap,
        {
            "id": "abc12",
            "type": "d3-maps-choropleth",
            "metadata": {"visualize": {"colorscale": stored}},
        },
        "a\n1\n",
    )
    assert isinstance(chart, dw.ChoroplethMap)
    assert saved(chart)["colorscale"] == stored


@pytest.mark.parametrize(
    ("name", "expected"),
    [("minimum-wage", [7, 10, 13, 16]), ("swedish-spring", [148, 150, 159])],
)
def test_sample_boundaries(name: str, expected: list[float]) -> None:
    """Only the boundaries Datawrapper uses are read."""
    assert scale_of(load(name)[0]).custom_stops == expected


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_color_scale_is_saved_unchanged(name: str) -> None:
    """Every sample keeps its color scale exactly."""
    chart, original = load(name)
    assert scale_of(chart)
    assert saved(chart)["colorscale"] == original["visualize"]["colorscale"]


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_update_removes_nothing(name: str) -> None:
    """Saving an untouched sample sends its color scale and no ``null`` of ours."""
    chart, original = load(name)
    sent = mocked_update(chart)["visualize"]["colorscale"]
    assert sent == original["visualize"]["colorscale"]


@pytest.mark.parametrize("name", SAMPLES)
def test_changing_one_color_changes_nothing_else(name: str) -> None:
    """Every other setting stays the same."""
    chart, original = load(name)
    scale = scale_of(chart)
    expected = deepcopy(original["visualize"]["colorscale"])
    if scale.colors:
        stop = scale.colors[0]
        assert isinstance(stop, dw.ColorStop)
        stop.color = "#123456"
        expected["colors"][0]["color"] = "#123456"
    else:
        assert scale.category_colors
        first = next(iter(scale.category_colors))
        scale.category_colors[first] = "#123456"
        expected["map"][first] = "#123456"
    assert saved(chart)["colorscale"] == expected
    untouched, _ = load(name)
    before, after = saved(untouched), saved(chart)
    assert {k: v for k, v in after.items() if k != "colorscale"} == {
        k: v for k, v in before.items() if k != "colorscale"
    }


@pytest.mark.parametrize("name", CATEGORY_SAMPLES)
def test_removing_a_category_color_sends_null(name: str) -> None:
    """Datawrapper keeps what a save leaves out, so ``null`` is sent."""
    chart, _ = load(name)
    colors = scale_of(chart).category_colors
    assert colors
    gone, *kept = colors
    del colors[gone]
    assert list(saved(chart)["colorscale"]["map"]) == kept
    sent = mocked_update(chart)["visualize"]["colorscale"]["map"]
    assert sent[gone] is None
    assert [key for key, value in sent.items() if value is not None] == kept
    # The next save does not bring it back.
    assert list(mocked_update(chart)["visualize"]["colorscale"]["map"]) == kept


@pytest.mark.parametrize("empty", [None, {}])
def test_removing_every_category_color(empty: dict | None) -> None:
    """Clearing the field removes all the colors."""
    chart, _ = load("unemployment")
    colors = scale_of(chart).category_colors
    assert colors
    scale_of(chart).category_colors = empty
    sent = mocked_update(chart)["visualize"]["colorscale"]["map"]
    assert sent is None or sent == dict.fromkeys(colors)


def test_removing_a_category_label_sends_null() -> None:
    """A removed legend text goes too."""
    chart, _ = load("books-read")
    labels = scale_of(chart).category_labels
    assert labels
    del labels["Read"]
    assert (
        mocked_update(chart)["visualize"]["colorscale"]["categoryLabels"]["Read"]
        is None
    )


def test_clearing_a_setting_sends_null() -> None:
    """A setting set back to ``None`` is removed, and the others stay."""
    chart, _ = load("voter-turnout")
    scale_of(chart).range_center = None
    sent = mocked_update(chart)["visualize"]["colorscale"]
    assert sent["rangeCenter"] is None
    assert sent["rangeMax"] == "90"
    assert sent["palette"] == 0


def test_removing_the_scale_keeps_settings_without_a_field() -> None:
    """Only what the class knows is removed."""
    response, csv_data = load_sample("choropleth", "voter-turnout")
    response["metadata"]["visualize"]["colorscale"]["madeUp"] = 1
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.color_scale = None
    sent = mocked_update(chart)["visualize"]["colorscale"]
    assert sent["colors"] is None
    assert sent["mode"] is None
    assert sent["palette"] is None
    assert sent["madeUp"] == 1


def test_an_old_word_for_interpolation_is_read() -> None:
    """Maps save ``quantiles-3``."""
    assert scale_of(load("voter-turnout")[0]).interpolation == "quantiles-3"


def test_a_category_map_loads_without_colors() -> None:
    """An empty saved color list is read as no colors."""
    assert scale_of(load("books-read")[0]).colors is None


def test_color_scale_can_be_a_dictionary() -> None:
    """A dictionary is checked like a ``MapColorScale``."""
    chart = dw.ChoroplethMap(color_scale={"custom_stops": [1]})
    assert scale_of(chart).stop_count == 2
    with pytest.raises(ValidationError):
        dw.ChoroplethMap(color_scale={"colours": []})


#
# Legend
#


def legend_of(chart: dw.ChoroplethMap) -> dw.MapColorLegend:
    """Give the color legend of a map that has one.

    Args:
        chart: The map.

    Returns:
        Its color legend.

    Examples:
        >>> legend_of(load("unemployment")[0])  # doctest: +SKIP
    """
    assert chart.color_legend is not None
    return chart.color_legend


def written_legend(legend: dw.MapColorLegend) -> JsonObject:
    """Give the ``legends.color`` a new stepped map with this legend would save.

    Args:
        legend: The legend.

    Returns:
        The saved settings.

    Examples:
        >>> written_legend(dw.MapColorLegend(size=200))
        {'size': 200}
    """
    chart = dw.ChoroplethMap(
        color_scale=dw.MapColorScale(custom_stops=[5]), color_legend=legend
    )
    return saved(chart)["legends"]["color"]


def test_a_new_map_writes_no_legend_unless_set() -> None:
    """No legend is made up, even for an empty one."""
    assert "legends" not in saved(dw.ChoroplethMap())
    assert "legends" not in saved(dw.ChoroplethMap(color_legend=dw.MapColorLegend()))


def test_legend_settings_are_saved_under_datawrappers_names() -> None:
    """Each field is written under its Datawrapper name."""
    legend = dw.MapColorLegend(
        enabled=True,
        position="inside-left-top",
        orientation="vertical",
        size=170.0,
        title="Percent",
        custom_labels=["Low", "High"],
        reverse=True,
        format="0.0",
        hide_items=[1],
    )
    assert written_legend(legend) == {
        "enabled": True,
        "position": "inside-left-top",
        "orientation": "vertical",
        "size": 170,
        "title": "Percent",
        "titleEnabled": True,
        "labels": "custom",
        "customLabels": ["Low", "High"],
        "reverse": True,
        "labelFormat": "0.0",
        "hideItems": [1],
    }


@pytest.mark.parametrize("hidden", [["0"], [0.5]])
def test_hidden_items_are_whole_numbers(hidden: list) -> None:
    """Text and fractions are refused."""
    with pytest.raises(ValidationError):
        dw.MapColorLegend(hide_items=hidden)


@pytest.mark.parametrize("texts", [["a"], ["a", "b", "c"], []])
def test_a_stepped_map_needs_one_label_per_step(texts: list[str]) -> None:
    """With too few, Datawrapper hides the legend."""
    chart = dw.ChoroplethMap(
        color_scale=dw.MapColorScale(custom_stops=[5]),
        color_legend=dw.MapColorLegend(labels="custom", custom_labels=texts),
    )
    with pytest.raises(ValueError, match="2 steps"):
        chart.serialize_model()


def test_five_steps_are_expected_when_the_number_is_not_given() -> None:
    """Datawrapper draws five."""
    chart = dw.ChoroplethMap(
        color_scale=dw.MapColorScale(mode="discrete"),
        color_legend=dw.MapColorLegend(custom_labels=list("abcde")),
    )
    assert saved(chart)["legends"]["color"]["customLabels"] == list("abcde")


@pytest.mark.parametrize("scale", [None, dw.MapColorScale(mode="continuous")])
def test_step_labels_are_refused_on_a_smooth_scale(
    scale: dw.MapColorScale | None,
) -> None:
    """A smooth scale has no steps to label."""
    chart = dw.ChoroplethMap(
        color_scale=scale, color_legend=dw.MapColorLegend(custom_labels=["a"])
    )
    with pytest.raises(ValueError, match="stepped"):
        chart.serialize_model()


def test_a_loaded_map_with_too_few_labels_can_be_saved_until_changed() -> None:
    """Only what the user changes is checked."""
    response, csv_data = load_sample("choropleth", "swedish-spring")
    response["metadata"]["visualize"]["legends"]["color"]["customLabels"] = ["a"]
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.title = "New"
    assert mocked_update(chart)["visualize"]["legends"]["color"]["customLabels"] == [
        "a"
    ]
    legend_of(chart).custom_labels = ["a", "b"]
    with pytest.raises(ValueError, match="4 steps"):
        chart.serialize_model()


def test_changing_the_steps_of_a_loaded_map_checks_the_labels() -> None:
    """A new number of steps needs new labels."""
    chart, _ = load("swedish-spring")
    scale_of(chart).custom_stops = [150]
    with pytest.raises(ValueError, match="2 steps"):
        mocked_update(chart)


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_legend_survives_repeated_updates(name: str) -> None:
    """Two saves of an untouched map send the same legends, with no removal."""
    chart, original = load(name)
    expected = convert_old_legend(original["visualize"])["legends"]
    first = mocked_update(chart)["visualize"]
    second = mocked_update(chart)["visualize"]
    assert first["legends"] == second["legends"] == expected


def test_old_legend_is_read_and_converted() -> None:
    """The old setting is saved as ``legends``, and removed once."""
    chart, original = load("thuringia-unemployment")
    legend = legend_of(chart)
    assert legend.position == "inside-right-top"
    assert legend.show_title is True
    assert legend.title == original["visualize"]["legend"]["title"]

    first = mocked_update(chart)["visualize"]
    color = first["legends"]["color"]
    assert first["legend"] is None
    assert (color["offsetX"], color["offsetY"]) == (0, 0)
    assert "offsetTop" not in color
    assert "legend" not in mocked_update(chart)["visualize"]


def test_a_failed_save_removes_the_old_legend_next_time() -> None:
    """The removal is not forgotten."""
    chart, _ = load("thuringia-unemployment")
    client = Mock()
    client._access_token = "test-token"
    client.update_chart.side_effect = [RuntimeError("timeout"), None]
    chart._client = client
    with pytest.raises(RuntimeError):
        chart.update()
    chart.update()
    assert client.update_chart.call_args.kwargs["metadata"]["visualize"]["legend"] is (
        None
    )


@pytest.mark.parametrize(
    ("old", "expected"),
    [
        ({"position": "mt"}, "above"),
        ({"position": "mb"}, "below"),
        ({"position": "br"}, "inside-right-bottom"),
        ({"position": "elsewhere"}, "above"),
        ({}, None),
    ],
)
def test_old_positions(old: JsonObject, expected: str | None) -> None:
    """Old position names become the new ones."""
    new = convert_old_legend({"legend": old})
    assert new["legends"]["color"].get("position") == expected


def test_current_legends_win_over_an_old_one() -> None:
    """Datawrapper converts only when ``legends`` is missing."""
    visualize: JsonObject = {"legend": {"position": "mb"}, "legends": {}}
    assert convert_old_legend(visualize) is visualize


def test_a_legend_that_is_off_is_read_and_kept() -> None:
    """``enabled: false`` survives, and can be turned on."""
    response, csv_data = load_sample("choropleth", "unemployment")
    response["metadata"]["visualize"]["legends"]["color"]["enabled"] = False
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    assert legend_of(chart).enabled is False
    assert saved(chart)["legends"]["color"]["enabled"] is False
    legend_of(chart).enabled = True
    assert mocked_update(chart)["visualize"]["legends"]["color"]["enabled"] is True


def test_clearing_a_legend_setting_sends_null() -> None:
    """The others stay."""
    chart, _ = load("unemployment")
    legend_of(chart).size = None
    color = mocked_update(chart)["visualize"]["legends"]["color"]
    assert color["size"] is None
    assert color["position"] == "inside-right-top"
    assert "size" not in mocked_update(chart)["visualize"]["legends"]["color"]


@pytest.mark.parametrize("new", [None, dw.MapColorLegend(position="below")])
def test_replacing_the_legend_removes_what_is_left_out(
    new: dw.MapColorLegend | None,
) -> None:
    """Settings without a field stay, and settings with one do not."""
    response, csv_data = load_sample("choropleth", "unemployment")
    response["metadata"]["visualize"]["legends"]["color"]["madeUp"] = 1
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.color_legend = new
    legends = mocked_update(chart)["visualize"]["legends"]
    assert legends["color"]["title"] is None
    assert legends["color"]["position"] == (None if new is None else "below")
    assert legends["color"]["offsetX"] is None
    assert legends["color"]["madeUp"] == 1
    assert legends["combined"] == {"orientation": "horizontal"}


def test_a_legend_taken_from_a_loaded_map_is_checked_on_a_new_one() -> None:
    """Only a map's own saved labels are left unchecked."""
    loaded, _ = load("swedish-spring")
    chart = dw.ChoroplethMap(
        color_scale=dw.MapColorScale(mode="discrete"),
        color_legend=legend_of(loaded),
    )
    with pytest.raises(ValueError, match="5 steps"):
        chart.serialize_model()


def test_saved_step_labels_do_not_block_a_map_turned_smooth() -> None:
    """Datawrapper keeps step labels on a smooth scale, where they go unused."""
    chart, _ = load("internet-use")
    scale_of(chart).mode = "continuous"
    legend_of(chart).label_max = "All"
    color = mocked_update(chart)["visualize"]["legends"]["color"]
    assert color["labels"] == "custom"
    assert color["labelMax"] == "All"


#
# Place labels and inset map
#


def place(text: str = "Oslo", **settings: object) -> dw.MapPlaceLabel:
    """Make a place label.

    Args:
        text: The name shown.
        **settings: Other fields of the label.

    Returns:
        The label.

    Examples:
        >>> place("Bergen").text
        'Bergen'
    """
    return dw.MapPlaceLabel.model_validate(
        {"text": text, "longitude": 10.75, "latitude": 59.9, **settings}
    )


def test_sample_places_and_inset_are_read() -> None:
    """The saved labels and inset become objects."""
    chart, _ = load("australian-ages")
    first = chart.place_labels[0]
    assert (first.text, first.kind, first.align) == ("Sydney", "point", "tr")
    assert chart.inset_map is not None
    assert (chart.inset_map.enabled, chart.inset_map.position) == (True, "top-right")


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_labels_and_inset_survive_repeated_updates(name: str) -> None:
    """Two saves of an untouched map send the saved labels and inset."""
    chart, original = load(name)
    visualize = original["visualize"]
    for _ in range(2):
        sent = mocked_update(chart)["visualize"]
        assert sent.get("labels") == visualize.get("labels")
        assert sent.get("miniMap") == visualize.get("miniMap")


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_settings_can_be_copied_into_a_new_map(name: str) -> None:
    """A real map's own settings pass the checks on a new one."""
    loaded, _ = load(name)
    copied = {
        field: getattr(loaded, field)
        for field in (
            "basemap",
            "label_column",
            "map_view",
            "zoomable",
            "hide_empty_regions",
            "place_labels",
            "inset_map",
        )
    }
    new = dw.ChoroplethMap(**copied)
    sent = saved(new)
    assert sent.get("labels", {}).get("places", []) == [
        label.serialize_model() for label in loaded.place_labels
    ]


def test_a_new_place_label_is_saved_and_turned_on() -> None:
    """A label gets what Datawrapper needs to draw it."""
    chart = dw.ChoroplethMap(place_labels=[place(kind="capital")])
    assert saved(chart)["labels"] == {
        "enabled": True,
        "type": "places",
        "places": [
            {
                "text": "Oslo",
                "x": 10.75,
                "y": 59.9,
                "type": "capital",
                "align": "br",
                "visible": True,
                "custom": True,
            }
        ],
    }


def test_place_labels_can_be_dictionaries() -> None:
    """Dictionaries use the field names."""
    chart = dw.ChoroplethMap(
        place_labels=[{"text": "Oslo", "longitude": 10, "latitude": 59}]
    )
    assert chart.place_labels[0].align == "br"
    chart.place_labels.append({"text": "Bergen", "longitude": 5, "latitude": 60})
    assert len(saved(chart)["labels"]["places"]) == 2


@pytest.mark.parametrize(
    "settings",
    [
        {"text": None},
        {"longitude": 200},
        {"latitude": 91},
        {"longitude": float("nan")},
        {"align": "br "},
        {"kind": "village"},
    ],
)
def test_unusable_place_labels_are_refused(settings: dict) -> None:
    """A wrong value raises."""
    with pytest.raises(ValidationError):
        place(**settings)


def test_a_saved_label_without_a_name_is_kept() -> None:
    """Only the user's values are checked."""
    saved_place: JsonObject = {"x": 1, "y": 2, "extra": True}
    label = dw.MapPlaceLabel.read(saved_place)
    assert label.serialize_model() == saved_place
    label.align = "tl"
    assert label.serialize_model() == {**saved_place, "align": "tl"}


def test_changing_one_place_label_changes_nothing_else() -> None:
    """Unknown settings and the other labels stay."""
    chart, original = load("minimum-wage")
    chart.place_labels[1].text = "Washington"
    places = mocked_update(chart)["visualize"]["labels"]["places"]
    expected = deepcopy(original["visualize"]["labels"]["places"])
    expected[1]["text"] = "Washington"
    assert places == expected


def test_a_removed_place_label_is_gone() -> None:
    """The list is sent without it, also after a failed save."""
    chart, original = load("minimum-wage")
    del chart.place_labels[0]
    client = Mock()
    client._access_token = "test-token"
    client.update_chart.side_effect = [RuntimeError("timeout"), None, None]
    chart._client = client
    with pytest.raises(RuntimeError):
        chart.update()
    expected = original["visualize"]["labels"]["places"][1:]
    for _ in range(2):
        chart.update()
        sent = client.update_chart.call_args.kwargs["metadata"]["visualize"]
        assert sent["labels"]["places"] == expected


@pytest.mark.parametrize("empty", [[], ()])
def test_removing_every_place_label_sends_an_empty_list(empty: object) -> None:
    """The labels are replaced, and the other label settings stay."""
    chart, original = load("minimum-wage")
    chart.place_labels = empty  # ty: ignore[invalid-assignment]
    for _ in range(2):
        labels = mocked_update(chart)["visualize"]["labels"]
        assert labels == {**original["visualize"]["labels"], "places": []}


def test_a_created_map_can_remove_every_place_label() -> None:
    """The list this object saved is emptied, even if a save fails."""
    chart = dw.ChoroplethMap(title="Map", place_labels=[place()])
    client = Mock()
    client._access_token = "test-token"
    client.create_chart.return_value = {"id": "abc12"}
    client.update_chart.side_effect = [RuntimeError("timeout"), None]
    chart._client = client
    chart.create()
    chart.place_labels = []
    with pytest.raises(RuntimeError):
        chart.update()
    chart.update()
    sent = client.update_chart.call_args.kwargs["metadata"]["visualize"]
    assert sent["labels"] == {"places": []}


def test_label_column_turns_column_labels_on() -> None:
    """On a new map, and when newly given to a loaded one."""
    new = dw.ChoroplethMap(label_column="name")
    assert saved(new)["labels"] == {"enabled": True, "type": "column"}

    chart, _ = load("thuringia-unemployment")
    assert "labels" not in saved(chart)
    chart.label_column = "Kreis"
    assert mocked_update(chart)["visualize"]["labels"] == {
        "enabled": True,
        "type": "column",
    }


def test_an_unchanged_label_column_turns_nothing_on() -> None:
    """A map with labels switched off stays off."""
    response, csv_data = load_sample("choropleth", "unemployment")
    response["metadata"]["visualize"]["labels"]["enabled"] = False
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    assert mocked_update(chart)["visualize"]["labels"]["enabled"] is False


def test_clearing_the_label_column_keeps_the_label_settings() -> None:
    """Only the column choice is removed."""
    chart, _ = load("unemployment")
    chart.label_column = None
    metadata = mocked_update(chart)
    assert metadata["axes"]["labels"] is None
    assert metadata["visualize"]["labels"]["type"] == "column"


def test_hiding_a_place_label_turns_nothing_on() -> None:
    """A switched-off label does not count as one asked for."""
    response, csv_data = load_sample("choropleth", "minimum-wage")
    response["metadata"]["visualize"]["labels"]["enabled"] = False
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.place_labels[0].visible = False
    assert saved(chart)["labels"]["enabled"] is False
    chart.place_labels = [*chart.place_labels, place()]
    assert saved(chart)["labels"]["enabled"] is True


def test_both_kinds_of_label_are_refused() -> None:
    """Datawrapper would draw only one."""
    with pytest.raises(ValueError, match="not both"):
        dw.ChoroplethMap(label_column="name", place_labels=[place()]).serialize_model()

    column, _ = load("unemployment")
    column.place_labels = [place()]
    with pytest.raises(ValueError, match="not both"):
        column.serialize_model()

    places, _ = load("minimum-wage")
    places.label_column = "State"
    with pytest.raises(ValueError, match="not both"):
        places.serialize_model()
    places.place_labels = []
    assert saved(places)["labels"]["type"] == "column"


def test_editing_a_shown_label_turns_nothing_on() -> None:
    """A typo fixed on a map with labels off leaves them off."""
    response, csv_data = load_sample("choropleth", "minimum-wage")
    response["metadata"]["visualize"]["labels"]["enabled"] = False
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.place_labels[0].text = "Seattle, Wash."
    assert saved(chart)["labels"]["enabled"] is False


def test_editing_a_leftover_label_keeps_column_labels() -> None:
    """An unused place on a column map can be changed."""
    response, csv_data = load_sample("choropleth", "unemployment")
    response["metadata"]["visualize"]["labels"]["places"] = [place().serialize_model()]
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.place_labels[0].text = "Bergen"
    labels = mocked_update(chart)["visualize"]["labels"]
    assert (labels["type"], labels["places"][0]["text"]) == ("column", "Bergen")


def test_a_leftover_label_column_does_not_block_a_new_place() -> None:
    """A map that draws places can get another one."""
    response, csv_data = load_sample("choropleth", "minimum-wage")
    axes = response["metadata"]["axes"]
    axes["labels"] = axes["keys"]
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.place_labels = [*chart.place_labels, place()]
    for _ in range(2):
        assert mocked_update(chart)["visualize"]["labels"]["type"] == "places"


def test_leftover_places_do_not_block_a_column_map() -> None:
    """A loaded column map with unused places can be saved and changed."""
    response, csv_data = load_sample("choropleth", "unemployment")
    response["metadata"]["visualize"]["labels"]["places"] = [place().serialize_model()]
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    mocked_update(chart)
    chart.label_column = "state"
    assert mocked_update(chart)["visualize"]["labels"]["type"] == "column"


@pytest.mark.parametrize(
    "view",
    [{"zoomable": True}, {"map_view": "crop"}, {"hide_empty_regions": True}],
)
def test_a_flat_inset_on_a_map_that_shows_it(view: dict) -> None:
    """Zooming or cropping is enough."""
    chart = dw.ChoroplethMap(inset_map=dw.MapInset(size=100.0), **view)
    assert saved(chart)["miniMap"] == {"enabled": True, "size": 100}


@pytest.mark.parametrize(
    "view",
    [
        {},
        {"zoomable": False},
        {"map_view": "full", "hide_empty_regions": True},
    ],
)
def test_a_flat_inset_that_would_not_show_is_refused(view: dict) -> None:
    """A clear error, for a new map."""
    chart = dw.ChoroplethMap(inset_map=dw.MapInset(), **view)
    with pytest.raises(ValueError, match="cropped or zoomable"):
        chart.serialize_model()


@pytest.mark.parametrize(
    "inset", [dw.MapInset(kind="globe"), dw.MapInset(enabled=False)]
)
def test_other_insets_need_no_zoom_or_cropping(inset: dw.MapInset) -> None:
    """A globe depends on the base map, and a switched-off inset draws nothing."""
    assert "miniMap" in saved(dw.ChoroplethMap(inset_map=inset))


def test_an_inset_copied_from_a_loaded_map_is_checked() -> None:
    """The copy does not carry the loaded map's zoom."""
    loaded, _ = load("australian-ages")
    with pytest.raises(ValueError, match="cropped or zoomable"):
        dw.ChoroplethMap(inset_map=loaded.inset_map).serialize_model()


def test_turning_zoom_off_under_a_loaded_inset_is_refused() -> None:
    """The user's change is what stops it showing."""
    chart, _ = load("australian-ages")
    chart.zoomable = False
    with pytest.raises(ValueError, match="cropped or zoomable"):
        mocked_update(chart)
    chart.map_view = "crop"
    assert mocked_update(chart)["visualize"]["miniMap"]["enabled"] is True


def test_a_loaded_map_with_a_hidden_inset_can_be_saved_until_changed() -> None:
    """Saved settings are not checked."""
    response, csv_data = load_sample("choropleth", "australian-ages")
    response["metadata"]["visualize"]["zoomable"] = False
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    chart.title = "New"
    mocked_update(chart)
    mocked_update(chart)
    assert chart.inset_map is not None
    chart.inset_map.position = "top-left"
    with pytest.raises(ValueError, match="cropped or zoomable"):
        mocked_update(chart)


def test_removing_the_inset_sends_null() -> None:
    """The setting is dropped in Datawrapper."""
    chart, _ = load("australian-ages")
    chart.inset_map = None
    sent = mocked_update(chart)["visualize"]["miniMap"]
    assert sent is None or set(sent.values()) == {None}
    assert "miniMap" not in mocked_update(chart)["visualize"]


def test_clearing_an_inset_setting_sends_null() -> None:
    """The others stay."""
    chart, _ = load("australian-ages")
    assert chart.inset_map is not None
    chart.inset_map.size = None
    inset = mocked_update(chart)["visualize"]["miniMap"]
    assert inset["size"] is None
    assert inset["position"] == "top-right"


#: The samples that have patterns of their own.
PATTERNED = ("australian-ages", "books-read", "minimum-wage", "passport-power")


def striped(**settings: object) -> dw.ChoroplethMap:
    """Build a new map with a pattern column that holds ``a``, ``b`` and a blank.

    Args:
        **settings: Other settings of the map.

    Returns:
        The map.

    Examples:
        >>> striped().pattern_column
        'kind'
    """
    data = pd.DataFrame({"state": ["TX", "OH", "ME"], "kind": ["a", "b", None]})
    values = {"data": data, "key_column": "state", "pattern_column": "kind"}
    return dw.ChoroplethMap(**{**values, **settings})


def connected(chart: dw.ChoroplethMap) -> Mock:
    """Give a new map a mock client that can create and update it.

    Args:
        chart: A new map.

    Returns:
        The mock client.

    Examples:
        >>> connected(dw.ChoroplethMap())  # doctest: +SKIP
    """
    client = Mock()
    client._access_token = "test-token"
    client.create_chart.return_value = {"id": "abc12"}
    chart._client = client
    return client


def patterns_of(chart: dw.ChoroplethMap) -> dw.MapPatterns:
    """Give a map's patterns, which must be there.

    Args:
        chart: The map.

    Returns:
        The patterns.

    Examples:
        >>> patterns_of(load("passport-power")[0]).opacity
        50.0
    """
    assert chart.patterns is not None
    return chart.patterns


def test_patterns_are_saved_under_datawrappers_names() -> None:
    """Each pattern setting is written under its Datawrapper name."""
    chart = striped(
        patterns=dw.MapPatterns(
            opacity=40,
            color="greyscale-2",
            styles={
                "a": dw.MapPattern(direction="vertical", width=2, gap=4, label="A"),
                "b": None,
            },
            order=["a"],
        ),
        pattern_legend=dw.MapPatternLegend(
            position="below", size=200, orientation="vertical", title="Status"
        ),
    )
    visualize = saved(chart)
    assert visualize["patterns"] == {
        "enabled": True,
        "opacity": 40,
        "colorType": "greyscale-2",
        "map": {"a": {"type": "vertical", "width": 2, "gap": 4, "label": "A"}},
        "order": ["a"],
    }
    assert visualize["legends"] == {
        "pattern": {
            "position": "below",
            "useColorLegendPosition": False,
            "size": 200,
            "orientation": "vertical",
            "title": "Status",
            "titleEnabled": True,
        }
    }


def test_both_legends_are_saved_together() -> None:
    """Neither legend replaces the other."""
    chart = striped(
        color_legend=dw.MapColorLegend(position="below"),
        pattern_legend=dw.MapPatternLegend(enabled=False),
    )
    assert saved(chart)["legends"] == {
        "color": {"position": "below"},
        "pattern": {"enabled": False},
    }


@pytest.mark.parametrize(
    ("model", "settings"),
    [
        (dw.MapPattern, {"direction": "solid"}),
        (dw.MapPattern, {"width": 11}),
        (dw.MapPattern, {"gap": 0}),
        (dw.MapPatterns, {"opacity": 9}),
        (dw.MapPatterns, {"color": "#000000"}),
        (dw.MapPatternLegend, {"position": "left"}),
        (dw.MapPatternLegend, {"size": 0}),
    ],
)
def test_unusable_pattern_settings_are_refused(model: type, settings: dict) -> None:
    """A value Datawrapper does not take is refused."""
    with pytest.raises(ValidationError):
        model(**settings)


@pytest.mark.parametrize("column", [None, ""])
def test_patterns_need_a_pattern_column(column: str | None) -> None:
    """Without a column there is nothing to draw them on."""
    chart = striped(
        pattern_column=column, patterns=dw.MapPatterns(styles={"a": dw.MapPattern()})
    )
    with pytest.raises(ValueError, match="pattern_column"):
        chart.serialize_model()


def test_every_value_needs_a_pattern_or_none() -> None:
    """A value left out is named in the error; a blank cell needs no entry."""
    chart = striped(patterns=dw.MapPatterns(styles={"a": dw.MapPattern()}))
    with pytest.raises(ValueError, match="no pattern: 'b'"):
        chart.serialize_model()
    patterns_of(chart).styles["b"] = None
    assert saved(chart)["patterns"]["map"] == {"a": {}}


def test_whole_decimals_match_their_pattern() -> None:
    """A column of numbers is matched as Datawrapper reads it."""
    chart = striped(
        data=[{"state": "TX", "kind": 1.0}, {"state": "OH", "kind": float("nan")}],
        patterns=dw.MapPatterns(styles={"1": dw.MapPattern()}),
    )
    assert saved(chart)["patterns"]["map"] == {"1": {}}


def test_switched_off_patterns_are_not_checked() -> None:
    """Stripes that are not drawn need no column."""
    chart = dw.ChoroplethMap(
        patterns=dw.MapPatterns(enabled=False, styles={"a": dw.MapPattern()})
    )
    assert saved(chart)["patterns"]["enabled"] is False


def test_a_dictionary_put_into_the_styles_is_checked() -> None:
    """In-place edits are checked when saving."""
    chart = striped(patterns=dw.MapPatterns(styles={"a": None, "b": None}))
    patterns_of(chart).styles["a"] = {"gap": 4}  # ty: ignore[invalid-assignment]
    assert saved(chart)["patterns"]["map"] == {"a": {"gap": 4}}
    patterns_of(chart).styles["a"] = {"gap": 40}  # ty: ignore[invalid-assignment]
    with pytest.raises(ValueError, match="less than or equal to 10"):
        chart.serialize_model()


def test_a_pattern_can_be_removed_from_a_created_map() -> None:
    """The values a map was saved with no longer need an entry."""
    chart = striped(
        patterns=dw.MapPatterns(styles={"a": dw.MapPattern(), "b": dw.MapPattern()})
    )
    client = connected(chart)
    chart.create()
    del patterns_of(chart).styles["b"]
    for expected in ({"a": {}, "b": None}, {"a": {}}):
        chart.update()
        sent = client.update_chart.call_args.kwargs["metadata"]["visualize"]
        assert sent["patterns"]["map"] == expected
    chart.data = pd.DataFrame({"state": ["TX"], "kind": ["new"]})
    with pytest.raises(ValueError, match="'new'"):
        chart.update()


def test_a_failed_save_is_checked_again() -> None:
    """Nothing is accepted until Datawrapper has saved it."""
    chart = striped(patterns=dw.MapPatterns(styles={"a": dw.MapPattern(), "b": None}))
    client = connected(chart)
    client.create_chart.side_effect = RuntimeError("down")
    with pytest.raises(RuntimeError):
        chart.create()
    del patterns_of(chart).styles["b"]
    with pytest.raises(ValueError, match="'b'"):
        chart.serialize_model()


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_patterns_survive_repeated_updates(name: str) -> None:
    """Two saves of an untouched map send the saved patterns and legends."""
    chart, original = load(name)
    visualize = convert_old_legend(original["visualize"])
    for _ in range(2):
        sent = mocked_update(chart)["visualize"]
        assert sent.get("patterns") == visualize.get("patterns")
        assert sent.get("legends") == visualize.get("legends")


@pytest.mark.parametrize("name", PATTERNED)
def test_changing_one_pattern_changes_nothing_else(name: str) -> None:
    """Every other setting is saved as it was."""
    chart, _ = load(name)
    before = chart.serialize_model()
    key, style = next(
        (key, style) for key, style in patterns_of(chart).styles.items() if style
    )
    style.gap = 9
    after = chart.serialize_model()
    path = f"metadata.visualize.patterns.map.{key}"
    old_gap = before["metadata"]["visualize"]["patterns"]["map"][key].get("gap")
    assert after["metadata"]["visualize"]["patterns"]["map"][key]["gap"] == 9
    assert lost(before, after) == (
        [] if old_gap is None else [f"{path}.gap: {old_gap} -> 9"]
    )
    assert lost(after, before) == [
        f"{path}.gap: 9 -> {old_gap}",
    ]


def test_removing_a_pattern_sends_null() -> None:
    """The pattern goes, and stays gone."""
    chart, original = load("minimum-wage")
    del patterns_of(chart).styles["Number of employees"]
    sent = mocked_update(chart)["visualize"]["patterns"]
    assert sent["map"]["Number of employees"] is None
    assert sent["opacity"] == original["visualize"]["patterns"]["opacity"]
    again = mocked_update(chart)["visualize"]["patterns"]["map"]
    assert "Number of employees" not in again


@pytest.mark.parametrize("empty", [True, False])
def test_removing_every_pattern(empty: bool) -> None:
    """Emptying the styles, or setting each to None, removes them in Datawrapper."""
    chart, _ = load("passport-power")
    patterns = patterns_of(chart)
    patterns.styles = {} if empty else dict.fromkeys(patterns.styles)
    sent = mocked_update(chart)["visualize"]["patterns"]["map"]
    assert not sent or set(sent.values()) == {None}


def test_removing_a_category_color_a_pattern_and_a_place_label() -> None:
    """All three are gone after one save."""
    chart, _ = load("books-read")
    chart.place_labels = [place()]
    mocked_update(chart)
    assert chart.color_scale is not None
    assert chart.color_scale.category_colors is not None
    color = next(iter(chart.color_scale.category_colors))
    del chart.color_scale.category_colors[color]
    del patterns_of(chart).styles["true"]
    chart.place_labels = []
    sent = mocked_update(chart)["visualize"]
    assert sent["colorscale"]["map"][color] is None
    assert sent["patterns"]["map"]["true"] is None
    assert sent["labels"]["places"] == []


def test_loaded_unstyled_values_are_listed_as_none() -> None:
    """A loaded map says which values of its data had no stripes."""
    chart, _ = load("passport-power")
    assert patterns_of(chart).styles["No"] is None
    assert patterns_of(chart).styles["Yes"] is not None


def test_a_loaded_map_takes_new_data_without_new_patterns() -> None:
    """The patterns a map came with are not checked against its data."""
    chart, _ = load("passport-power")
    chart.data = chart.data.assign(**{"Schengen Area": "Unknown"})
    mocked_update(chart)


def test_a_new_pattern_column_on_a_loaded_map_is_checked() -> None:
    """Loaded patterns have to fit a column the user picks."""
    chart, _ = load("passport-power")
    chart.pattern_column = "Country"
    with pytest.raises(ValueError, match="'AFG'"):
        mocked_update(chart)


def test_new_patterns_on_a_loaded_map_are_checked() -> None:
    """Patterns the user passes in are checked."""
    chart, _ = load("passport-power")
    chart.patterns = dw.MapPatterns(styles={"Shengen Area": dw.MapPattern()})
    with pytest.raises(ValueError, match="'Schengen Area'"):
        mocked_update(chart)


@pytest.mark.parametrize("name", PATTERNED)
def test_sample_patterns_can_be_copied_into_a_new_map(name: str) -> None:
    """A real map's own patterns pass the checks on a new one."""
    loaded, original = load(name)
    new = dw.ChoroplethMap(
        data=loaded.data,
        pattern_column=loaded.pattern_column,
        patterns=loaded.patterns,
        pattern_legend=loaded.pattern_legend,
    )
    visualize = saved(new)
    assert lost(original["visualize"]["patterns"], visualize["patterns"]) == []
    legend = dict(original["visualize"]["legends"]["pattern"])
    del legend["offsetX"], legend["offsetY"], legend["interactive"]
    assert lost(legend, visualize["legends"]["pattern"]) == []
    new.pattern_column = None
    with pytest.raises(ValueError, match="pattern_column"):
        new.serialize_model()


@pytest.mark.parametrize("enabled", [False, None])
def test_editing_switched_off_patterns_keeps_them_off(enabled: bool | None) -> None:
    """Changing a pattern or the legend does not switch patterns on."""
    response, csv_data = load_sample("choropleth", "passport-power")
    patterns = response["metadata"]["visualize"]["patterns"]
    del patterns["enabled"]
    if enabled is False:
        patterns["enabled"] = False
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    patterns_of(chart).opacity = 80
    chart.pattern_column = None
    sent = saved(chart)["patterns"]
    assert sent.get("enabled") is enabled
    patterns_of(chart).enabled = True
    with pytest.raises(ValueError, match="pattern_column"):
        chart.serialize_model()


def test_a_loaded_map_without_a_pattern_column_can_be_saved() -> None:
    """Saved settings are not checked."""
    response, csv_data = load_sample("choropleth", "passport-power")
    del response["metadata"]["axes"]["pattern"]
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    patterns_of(chart).opacity = 80
    mocked_update(chart)
    mocked_update(chart)


def test_odd_saved_patterns_are_kept() -> None:
    """Empty lists and values outside the limits are saved as they were."""
    stored = {
        "enabled": True,
        "opacity": 0,
        "map": {"a": [], "b": {"width": 20, "excludeFromLegend": True}},
    }
    response, csv_data = load_sample("choropleth", "passport-power")
    response["metadata"]["visualize"]["patterns"] = deepcopy(stored)
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    assert saved(chart)["patterns"] == stored
    style = patterns_of(chart).styles["b"]
    assert style is not None
    style.gap = 2
    assert saved(chart)["patterns"]["map"]["b"] == {
        "width": 20,
        "excludeFromLegend": True,
        "gap": 2,
    }


def test_moving_the_pattern_legend_stops_it_following() -> None:
    """A chosen position takes effect, and an unchanged one switches nothing."""
    chart, _ = load("minimum-wage")
    legend = chart.pattern_legend
    assert legend is not None
    legend.position = legend.position
    assert legend.follow_color_legend is True
    legend.position = "above"
    sent = mocked_update(chart)["visualize"]["legends"]
    assert sent["pattern"]["useColorLegendPosition"] is False
    assert sent["pattern"]["position"] == "above"
    assert sent["color"]["position"] == "below"


def test_removing_the_pattern_legend_leaves_the_color_legend() -> None:
    """Only the pattern legend is dropped."""
    chart, original = load("minimum-wage")
    chart.pattern_legend = None
    sent = mocked_update(chart)["visualize"]["legends"]
    assert sent["pattern"] is None or sent["pattern"]["size"] is None
    assert sent["color"] == original["visualize"]["legends"]["color"]


def test_a_pattern_column_missing_from_the_data_is_refused() -> None:
    """A misspelled column draws no stripes, so it is named."""
    chart = striped(
        pattern_column="knd", patterns=dw.MapPatterns(styles={"a": dw.MapPattern()})
    )
    with pytest.raises(ValueError, match="'knd' is not a column"):
        chart.serialize_model()


def test_patterns_switched_on_after_saving_are_checked() -> None:
    """Values saved while the stripes were off were never checked."""
    chart = striped(patterns=dw.MapPatterns(enabled=False))
    connected(chart)
    chart.create()
    patterns_of(chart).enabled = True
    with pytest.raises(ValueError, match="'a', 'b'"):
        chart.update()


def test_switching_patterns_off_and_on_keeps_a_removal() -> None:
    """A removed pattern stays removable while the stripes are off."""
    chart = striped(
        patterns=dw.MapPatterns(styles={"a": dw.MapPattern(), "b": dw.MapPattern()})
    )
    connected(chart)
    chart.create()
    del patterns_of(chart).styles["b"]
    for enabled in (True, False, True):
        patterns_of(chart).enabled = enabled
        chart.update()


def test_replaced_patterns_are_checked_after_saving() -> None:
    """New patterns have to fit, even for values saved before."""
    chart = striped(patterns=dw.MapPatterns(styles={"a": dw.MapPattern(), "b": None}))
    connected(chart)
    chart.create()
    chart.patterns = dw.MapPatterns(styles={"A": dw.MapPattern()})
    with pytest.raises(ValueError, match="'a', 'b'"):
        chart.update()


def test_patterns_borrowed_from_another_map_are_checked() -> None:
    """Another map's patterns are not this map's own."""
    chart, _ = load("passport-power")
    chart.patterns = patterns_of(load("australian-ages")[0])
    with pytest.raises(ValueError, match="'No'"):
        mocked_update(chart)


def test_patterns_passed_with_saved_settings_are_left_alone() -> None:
    """Only patterns read from Datawrapper get the unstyled values listed."""
    patterns = dw.MapPatterns(styles={"a": dw.MapPattern()})
    chart = striped(
        patterns=patterns, metadata={"visualize": {"patterns": {"enabled": True}}}
    )
    assert list(patterns.styles) == ["a"]
    with pytest.raises(ValueError, match="'b'"):
        chart.serialize_model()


def zoomable_inset_map() -> dw.ChoroplethMap:
    """Build a loaded map whose flat inset shows because the map is zoomable.

    Args:
        None.

    Returns:
        The map.

    Examples:
        >>> zoomable_inset_map().zoomable
        True
    """
    response, csv_data = load_sample("choropleth", "australian-ages")
    visualize = response["metadata"]["visualize"]
    visualize.pop("hide-empty-regions", None)
    visualize.update({"mapView": "full", "zoomable": True})
    visualize["miniMap"] = {**visualize["miniMap"], "enabled": True, "type": "region"}
    chart = build_chart(dw.ChoroplethMap, response, csv_data)
    assert isinstance(chart, dw.ChoroplethMap)
    return chart


def test_removing_the_inset_and_zoom_together_is_saved() -> None:
    """The check does not count an inset that this save removes."""
    chart = zoomable_inset_map()
    chart.inset_map = None
    chart.zoomable = False
    visualize = mocked_update(chart)["visualize"]
    assert visualize["zoomable"] is False
    assert not (visualize["miniMap"] or {}).get("enabled")


def test_clearing_zoom_under_a_flat_inset_is_refused() -> None:
    """The check does not count a zoom setting that this save removes."""
    chart = zoomable_inset_map()
    chart.zoomable = None
    with pytest.raises(ValueError, match="flat inset"):
        mocked_update(chart)


def test_switching_patterns_off_and_dropping_the_column_is_saved() -> None:
    """The check does not count an "enabled" that this save removes."""
    chart, _ = load("passport-power")
    patterns_of(chart).enabled = None
    chart.pattern_column = None
    metadata = mocked_update(chart)
    assert metadata["visualize"]["patterns"]["enabled"] is None
    assert metadata["axes"]["pattern"] is None


@pytest.mark.parametrize(
    ("layout", "table"),
    [
        ({"transpose": True}, {"state": ["rate"], "Ohio": [1], "Iowa": [2]}),
        ({"horizontal-header": False}, {"a": ["state", "Ohio"], "b": ["rate", 1]}),
    ],
)
def test_check_regions_says_it_cannot_read_a_rearranged_table(
    layout: JsonObject, table: dict[str, list[object]]
) -> None:
    """The column names are not in the CSV's first row, so nothing is compared."""
    chart = dw.ChoroplethMap(
        basemap="us-states",
        key_column="state",
        data=pd.DataFrame(table),
        transformations=layout,
    )
    report = chart.check_regions()
    assert report.cannot_check is not None
    assert "first row" in report.cannot_check
    assert (report.unmatched_rows, report.empty_regions) == ([], [])


#: Each setting that keeps the way it was saved: the field, its sample, where it is
#: saved and the value the field reads.
OTHER_SETTINGS = [
    ("avoid_label_overlap", "voter-turnout", "avoid-label-overlap", True),
    ("label_format", "voter-turnout", "map-label-format", "0,0.[00]"),
    ("min_label_zoom", "internet-use", "min-label-zoom", 1.9),
    ("max_labels", "minimum-wage", "labels.max", 22),
    ("combined_legend_orientation", "books-read", "legends.combined.orientation", "vertical"),
    ("tooltip_migrated", "unemployment", "tooltip.migrated", True),
    ("basemap_filename", "swedish-spring", "basemapFilename", "varen.geojson"),
    ("basemap_projection", "swedish-spring", "basemapProjection", "geoAzimuthalEqualArea"),
    ("basemap_regions", "swedish-spring", "basemapRegions", "all"),
    ("basemap_show_extra_options", "swedish-spring", "basemapShowExtraOptions", False),
    ("uploaded_extent_padding", "swedish-spring", "layers.extent.padding", False),
    ("uploaded_inner_borders", "swedish-spring", "layers.innerborders", ""),
    ("chart_type_set", "swedish-spring", "chart-type-set", True),
    ("map_type_set", "unemployment", "map-type-set", True),
    ("max_height", "swedish-spring", "max-height", 650),
    ("x_grid", "voter-turnout", "x-grid", "off"),
    ("map_key_auto", "internet-use", "map-key-auto", False),
    ("map_key_format", "unemployment", "map-key-format", ".0%"),
    ("map_key_stops", "antarctic-claims", "map-key-stops", "1, "),
    ("map_key_title", "unemployment", "map-key-title", " "),
]  # fmt: skip


def at(settings: dict, path: str) -> object:
    """Give the setting at a dotted path.

    Args:
        settings: The ``visualize`` settings.
        path: Names joined with dots.

    Returns:
        The value.

    Examples:
        >>> at({"labels": {"max": 1}}, "labels.max")
        1
    """
    value: object = settings
    for name in path.split("."):
        assert isinstance(value, dict)
        value = value[name]
    return value


@pytest.mark.parametrize(("field", "sample", "path", "value"), OTHER_SETTINGS)
def test_other_settings_are_read_kept_and_removed(
    field: str, sample: str, path: str, value: object
) -> None:
    """A loaded value is read, saved as it was, and removed when cleared."""
    response, _ = load_sample("choropleth", sample)
    stored = at(response["metadata"]["visualize"], path)
    chart, _ = load(sample)
    assert getattr(chart, field) == value
    assert at(saved(chart), path) == stored

    new = dw.ChoroplethMap.model_validate({field: value})
    assert at(new.serialize_model()["metadata"]["visualize"], path) == value

    setattr(chart, field, None)
    sent: object = mocked_update(chart)["visualize"]
    for name in path.split("."):
        assert isinstance(sent, dict)
        sent = sent[name]
        if sent is None:
            break
    assert sent is None


@pytest.mark.parametrize(
    ("legend", "name"),
    [("color", "color_legend"), ("pattern", "pattern_legend")],
)
def test_legend_offsets_and_pointing_are_read_and_saved(legend: str, name: str) -> None:
    """``offsetX``, ``offsetY`` and ``interactive`` have fields on both legends."""
    chart, _ = load("passport-power")
    stored = saved(chart)["legends"][legend]
    read = getattr(chart, name)
    assert (read.offset_x, read.offset_y, read.interactive) == (
        stored["offsetX"],
        stored["offsetY"],
        stored["interactive"],
    )
    read.offset_x, read.offset_y, read.interactive = 5.0, 7.5, False
    sent = mocked_update(chart)["visualize"]["legends"][legend]
    assert (sent["offsetX"], sent["offsetY"], sent["interactive"]) == (5, 7.5, False)


def test_the_category_palette_is_read_and_saved() -> None:
    """``category_palette`` is ``colorscale.palette``."""
    chart, _ = load("books-read")
    assert scale_of(chart).category_palette == 0
    scale_of(chart).category_palette = 2
    assert mocked_update(chart)["visualize"]["colorscale"]["palette"] == 2


@pytest.mark.parametrize(
    "transform", [{"transpose": True}, {"horizontal-header": False}]
)
def test_patterns_are_not_checked_when_column_names_are_elsewhere(
    transform: dict[str, bool],
) -> None:
    """The first row of the data does not name Datawrapper's columns then."""
    chart = dw.ChoroplethMap(
        data=[{"state": "x", "a": "Alabama"}],
        pattern_column="kind",
        patterns=dw.MapPatterns(styles={"y": dw.MapPattern()}),
        transformations=transform,
    )
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["patterns"]["map"] == {"y": {}}


def test_clearing_the_label_count_keeps_the_other_label_settings() -> None:
    """``labels`` also holds what turns labels on, so it is never removed whole."""
    chart = dw.ChoroplethMap(
        title="Map", data=[{"name": "a"}], label_column="name", max_labels=5
    )
    chart.chart_id = "abc12"
    chart._note_written_settings()
    chart.max_labels = None
    assert mocked_update(chart)["visualize"]["labels"] == {
        "enabled": True,
        "type": "column",
        "max": None,
    }


OLD_MAP_KEY: JsonObject = {
    "basemap": "us-states",
    "map-key-position": "br",
    "map-key-title": "Rate",
    "map-key-format": ".1f",
    "tooltip": {
        "title": "{{ State_name }}",
        "body": "{{ Rate }}%",
        "fields": {"State_name": "State name", "Rate": "Rate"},
    },
}


def old_key_map() -> dw.ChoroplethMap:
    """Build a loaded map that still uses the oldest saved forms."""
    response = {
        "type": "d3-maps-choropleth",
        "metadata": {"visualize": deepcopy(OLD_MAP_KEY)},
    }
    chart = dw.ChoroplethMap(**dw.ChoroplethMap.deserialize_model(response))
    chart.chart_id = "abc12"
    chart._note_written_settings()
    return chart


def test_the_old_map_key_and_tooltip_are_converted_on_load() -> None:
    """Both are read the way Datawrapper draws them."""
    chart = old_key_map()

    assert chart.tooltip_enabled is True
    assert chart.tooltip_sticky is True
    assert chart.tooltip_title == "{{ state_name }}"
    assert chart.tooltip_body == "{{ rate }}%"
    legend = chart.color_legend
    assert legend is not None
    assert (legend.position, legend.title, legend.format) == (
        "inside-right-bottom",
        "Rate",
        "0.0",
    )


def test_changing_an_old_legend_takes_effect_and_keeps_the_rest() -> None:
    """The old keys are removed, so that Datawrapper does not use them."""
    chart = old_key_map()
    assert chart.color_legend is not None
    chart.color_legend.title = "New title"

    sent = mocked_update(chart)["visualize"]

    assert sent["legends"]["color"]["title"] == "New title"
    assert sent["legends"]["color"]["position"] == "inside-right-bottom"
    assert sent["zoom-button-pos"] == "br"
    assert sent["map-key-position"] is None
    assert sent["map-key-title"] is None
    assert sent["map-key-format"] is None
    assert sent["tooltip"]["fields"] is None


def test_a_second_save_of_an_old_map_removes_nothing_more() -> None:
    """The old keys are only sent as removed once."""
    chart = old_key_map()
    mocked_update(chart)

    again = mocked_update(chart)["visualize"]

    assert "map-key-position" not in again
    assert "fields" not in again["tooltip"]


@pytest.mark.parametrize(
    ("extra", "shown"),
    [
        ({"map-key-position": "hidden"}, False),
        (
            {"map-key-position": "hidden", "map-key-auto": False, "map-key-stops": ""},
            True,
        ),
        ({"map-key-position": "tl"}, True),
    ],
)
def test_a_hidden_old_map_key_stays_hidden(extra: JsonObject, shown: bool) -> None:
    """Datawrapper hides an old choropleth legend only when it was set to hidden."""
    chart = dw.ChoroplethMap(metadata={"visualize": extra})

    assert chart.raw_metadata["visualize"]["legends"]["color"]["enabled"] is shown


def test_an_old_map_key_next_to_legends_is_only_dropped() -> None:
    """Datawrapper ignores the old key when ``legends`` exists."""
    chart = dw.ChoroplethMap(
        metadata={"visualize": {"map-key-position": "tl", "legends": {"color": {}}}}
    )

    assert chart.raw_metadata["visualize"] == {
        "legends": {"color": {}},
        "min-label-zoom": 1.5,
    }


def test_an_old_gradient_becomes_the_color_scale() -> None:
    """A new color scale would otherwise be overwritten by the old gradient."""
    gradient = {
        "colors": [{"c": "#000000", "p": 0}, {"c": "#ffffff", "p": 1}],
        "stops": [{"p": 0, "v": 1}, {"p": 0.5, "v": 5}, {"p": 1, "v": 9}],
    }
    chart = dw.ChoroplethMap(metadata={"visualize": {"gradient": gradient}})

    scale = chart.raw_metadata["visualize"]["colorscale"]
    assert (scale["rangeMin"], scale["rangeCenter"], scale["rangeMax"]) == (1, 5, 9)
    assert scale["interpolation"] == "quantiles-3"
    assert "gradient" not in chart.raw_metadata["visualize"]


def test_a_tooltip_without_old_fields_is_not_rewritten() -> None:
    """A tooltip this library wrote without ``enabled`` loads as it was saved."""
    visualize: JsonObject = {"tooltip": {"title": "{{ a }}", "sticky": False}}
    chart = dw.ChoroplethMap(metadata={"visualize": visualize})

    assert chart.raw_metadata["visualize"] == visualize


def test_a_tooltip_that_must_not_stay_open_is_switched_on_by_name() -> None:
    """Without ``enabled`` Datawrapper would make it stay open again."""
    chart = dw.ChoroplethMap(tooltip_title="{{ a }}", tooltip_sticky=False)

    tooltip = chart.serialize_model()["metadata"]["visualize"]["tooltip"]

    assert tooltip == {"title": "{{ a }}", "sticky": False, "enabled": True}
