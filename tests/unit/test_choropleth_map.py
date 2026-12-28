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
    assert lost(original, chart.serialize_model()["metadata"]) == []


@pytest.mark.parametrize("name", SAMPLES)
def test_no_visualize_setting_is_added(name: str) -> None:
    """A loaded map gains no new map setting."""
    chart, original = load(name)
    assert set(saved(chart)) - set(original["visualize"]) <= {
        # Written by every chart class in this library.
        "dark-mode-invert",
        "sharing",
    }


def test_get_chart_returns_the_map_class() -> None:
    """The registry maps the Datawrapper type to the class."""
    from datawrapper.charts.registry import CHART_CLASSES

    assert CHART_CLASSES["d3-maps-choropleth"] is dw.ChoroplethMap


def test_old_map_keeps_its_legend_and_cropping() -> None:
    """An old map gets no ``legends`` and no ``mapView``."""
    chart, _ = load("thuringia-unemployment")
    visualize = saved(chart)
    assert "legend" in visualize
    assert "legends" not in visualize
    assert "mapView" not in visualize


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
    chart, _ = load("voter-turnout")
    chart.color_scale = None
    sent = mocked_update(chart)["visualize"]["colorscale"]
    assert sent["colors"] is None
    assert sent["mode"] is None
    assert sent["palette"] == 0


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
