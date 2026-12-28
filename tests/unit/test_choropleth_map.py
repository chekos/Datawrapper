"""Tests for :class:`datawrapper.ChoroplethMap`."""

import csv
import io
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
