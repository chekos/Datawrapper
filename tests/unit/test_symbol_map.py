"""Tests for SymbolMap."""

import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

from datawrapper import Datawrapper
from datawrapper.charts import (
    MapClusterTooltip,
    MapColorScale,
    MapInset,
    MapPlaceLabel,
    MapSearch,
    MapSizeLegend,
    MapSymbolStroke,
    SymbolMap,
)
from datawrapper.charts.models.symbols import convert_old_symbol_settings

SAMPLES = Path(__file__).parent.parent / "samples" / "symbol"
NAMES = sorted(path.stem for path in SAMPLES.glob("*.json"))


def sample_metadata(name: str) -> dict:
    """Give the saved ``metadata`` of a sample map."""
    document = json.loads((SAMPLES / f"{name}.json").read_text(encoding="utf-8"))
    return document["chart"]["crdt"]["data"]["metadata"]


def load(name: str) -> SymbolMap:
    """Build a map from a sample, the way ``get`` does."""
    response = {
        "type": "d3-maps-symbols",
        "title": name,
        "metadata": sample_metadata(name),
    }
    values = SymbolMap.deserialize_model(response)
    values["data"] = SymbolMap.deserialize_data(
        (SAMPLES / f"{name}.csv").read_text(encoding="utf-8")
    )
    return SymbolMap(**values)


def saved(chart: SymbolMap) -> dict:
    """Give the ``visualize`` settings the map would save."""
    return chart.serialize_model()["metadata"]["visualize"]


def test_a_new_map_writes_only_what_was_set() -> None:
    """No default of the editor is written for a new map."""
    chart = SymbolMap(basemap="us-states")

    assert set(saved(chart)) == {"basemap", "dark-mode-invert", "sharing"}
    assert "axes" not in chart.serialize_model()["metadata"]


def test_only_the_given_columns_are_written() -> None:
    """A column that is not named is not saved."""
    chart = SymbolMap(latitude_column="y", longitude_column="x", address_column="a")

    assert chart.serialize_model()["metadata"]["axes"] == {
        "lat": "y",
        "lon": "x",
        "address": "a",
    }


def test_the_old_colors_column_is_read_and_kept() -> None:
    """The extra column choice some maps hold has its own field."""
    chart = load("german-students")

    assert chart.legacy_colors_column == sample_metadata("german-students")["axes"].get(
        "colors"
    )
    assert chart.legacy_colors_column is not None


def test_coordinates_keep_their_decimals_and_blanks() -> None:
    """The data is sent as written."""
    csv = "lat,lon\n40.700000,-74.0100\n,\n"
    chart = SymbolMap(data=SymbolMap.deserialize_data(csv))

    assert chart.serialize_data() == csv


@pytest.mark.parametrize("name", NAMES)
def test_changing_one_setting_leaves_the_rest(name: str) -> None:
    """Load a sample, change its tooltip title and compare everything else."""
    chart = load(name)
    before = chart.serialize_model()
    chart.tooltip_title = "A new title"
    after = chart.serialize_model()

    before["metadata"]["visualize"]["tooltip"]["title"] = "A new title"
    assert after == before


def test_text_annotations_are_read() -> None:
    """Annotations sit at a longitude and latitude."""
    chart = load("texas-population")

    assert len(chart.text_annotations) == 1
    assert chart.text_annotations[0].x == pytest.approx(-96.527, abs=0.001)


def loaded_from(visualize: dict) -> SymbolMap:
    """Load a map with these settings, as ``get`` does, and mark it as saved."""
    response = {
        "type": "d3-maps-symbols",
        "metadata": {"visualize": deepcopy(visualize)},
    }
    chart = SymbolMap(**SymbolMap.deserialize_model(response))
    chart.chart_id = "abc12"
    chart._note_written_settings()
    return chart


def sent_by_update(chart: SymbolMap) -> dict:
    """Give the ``visualize`` settings ``update()`` would send."""
    client = Mock()
    client._access_token = "test-token"
    chart._client = client
    chart.update()
    return client.update_chart.call_args.kwargs["metadata"]["visualize"]


@pytest.mark.parametrize(
    ("old", "expected"),
    [
        ({"max-radius": "15", "max-size": 3}, {"max-size": 30}),
        ({"fixed-radius": 4}, {"fixed-size": 8}),
        ({"symbol-shape": "marker", "max-radius": 10}, {"max-size": 15}),
        (
            {"clustering": {"radius": 9, "enabled": True}},
            {"clustering": {"enabled": True, "size": 18}},
        ),
    ],
)
def test_old_radii_become_sizes(old: dict, expected: dict) -> None:
    """A radius is doubled, over whatever size is saved."""
    new = convert_old_symbol_settings(old)

    assert {key: new[key] for key in expected} == expected
    assert "max-radius" not in new
    assert "fixed-radius" not in new


def test_old_cluster_settings_replace_clustering_without_a_size() -> None:
    """The old radius is dropped, as Datawrapper never turns it into a size."""
    old = {
        "cluster-symbols": "none",
        "cluster-count": True,
        "cluster-radius": 9,
        "iterations": "1",
        "clustering": {"size": 50},
    }

    new = convert_old_symbol_settings(old)

    assert new == {
        "clustering": {
            "enabled": False,
            "type": "noverlap",
            "showCount": True,
            "gridSize": 15,
            "aggregation": "none",
            "iterations": "1",
            "tolerance": 0,
            "color": 0,
        }
    }


@pytest.mark.parametrize(
    ("old", "expected"),
    [
        (
            {"title": "{{ A }}", "fields": {"A": "Total A"}},
            {
                "enabled": True,
                "sticky": True,
                "title": "{{ total_a }}",
                "body": "",
                "migrated": True,
            },
        ),
        (
            {"body": "x"},
            {"enabled": True, "sticky": True, "title": "", "body": "x"},
        ),
    ],
)
def test_old_cluster_tooltip(old: dict, expected: dict) -> None:
    """The old cluster tooltip becomes ``clusterTooltip``."""
    new = convert_old_symbol_settings({"cluster-tooltip": old})

    assert new == {"clusterTooltip": expected}


def test_a_converted_color_legend_gets_a_size_legend_that_is_off() -> None:
    """Datawrapper adds one when it builds ``legends`` for a symbol map."""
    new = convert_old_symbol_settings({"legend": {"position": "mb"}})

    assert new["legends"]["size"] == {"enabled": False}
    assert new["legends"]["color"]["position"] == "below"


def test_current_settings_are_left_alone() -> None:
    """A map without old settings is not touched."""
    visualize = sample_metadata("city-growth")["visualize"]

    assert convert_old_symbol_settings(visualize) is visualize


def test_the_oldest_sample_is_converted_and_the_old_keys_removed() -> None:
    """Each old key is sent as removed, once."""
    chart = loaded_from(sample_metadata("farmers-markets")["visualize"])

    first = sent_by_update(chart)

    assert (first["max-size"], first["fixed-size"]) == (30, 10)
    assert first["min-label-zoom"] == 1.5
    assert first["legends"]["color"]["enabled"] is False
    assert first["legends"]["size"] == {"enabled": False}
    assert first["clustering"]["enabled"] is False
    assert "size" not in first["clustering"]
    for key in ("max-radius", "fixed-radius", "cluster-symbols", "map-key-position"):
        assert first[key] is None
    assert first["tooltip"]["fields"] is None
    assert first["tooltip"]["title"] == "{{ title }}"
    assert first["cluster-color-aggr"] == "none"

    second = sent_by_update(chart)
    assert "max-radius" not in second
    assert "cluster-symbols" not in second


def test_nothing_about_symbols_is_written_unless_set() -> None:
    """A new map carries no symbol setting of its own."""
    visualize = SymbolMap().serialize_model()["metadata"]["visualize"]

    for key in ("symbol-shape", "max-size", "fixed-size", "symbol-stroke"):
        assert key not in visualize


def test_symbol_settings_are_saved_under_datawrappers_names() -> None:
    """Each symbol field writes its own setting."""
    chart = SymbolMap(
        symbol_shape="spike",
        symbol_color=0,
        symbol_color_negative="#c71e1d",
        symbol_opacity=0.5,
        blend_multiply=False,
        max_size=40,
        fixed_size=8,
        responsive_symbol_size=True,
        symbol_stroke=MapSymbolStroke(color="#ffffff", opacity=1),
    )

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert {
        key: visualize[key]
        for key in (
            "symbol-shape",
            "symbol-color",
            "symbol-color-negative",
            "symbol-opacity",
            "blend-multiply",
            "max-size",
            "fixed-size",
            "responsive-symbol-size",
            "symbol-stroke",
        )
    } == {
        "symbol-shape": "spike",
        "symbol-color": 0,
        "symbol-color-negative": "#c71e1d",
        "symbol-opacity": 0.5,
        "blend-multiply": False,
        "max-size": 40,
        "fixed-size": 8,
        "responsive-symbol-size": True,
        "symbol-stroke": {
            "enabled": True,
            "mode": "fixed",
            "color": "#ffffff",
            "opacity": 1,
        },
    }


@pytest.mark.parametrize(
    "name",
    ["symbol_shape", "symbol_opacity", "max_size", "fixed_size", "symbol_stroke"],
)
def test_removing_a_symbol_setting_sends_it_as_removed(name: str) -> None:
    """A field set back to ``None`` is sent as ``null``."""
    chart = loaded_from(sample_metadata("city-growth")["visualize"])
    setattr(chart, name, None)

    sent = sent_by_update(chart)

    assert sent[name.replace("_", "-")] is None


def test_changing_one_symbol_setting_leaves_the_rest() -> None:
    """Editing the outline's color keeps its other settings."""
    saved = sample_metadata("city-growth")["visualize"]
    chart = loaded_from(saved)
    assert chart.symbol_stroke is not None
    chart.symbol_stroke.color = "#123456"

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert visualize["symbol-stroke"] == {
        **saved["symbol-stroke"],
        "color": "#123456",
        "mode": "fixed",
    }
    assert visualize["max-size"] == saved["max-size"]


def test_a_saved_value_outside_the_limits_is_kept() -> None:
    """A loaded value the class would refuse stays as it was."""
    chart = loaded_from({"symbol-opacity": 3, "max-size": "20"})

    assert chart.symbol_opacity is None
    assert chart.max_size == 20
    assert sent_by_update(chart)["symbol-opacity"] == 3
    assert chart.serialize_model()["metadata"]["visualize"]["max-size"] == "20"


def test_a_category_color_can_be_removed() -> None:
    """Category colors are replaced whole, so a removed one is gone."""
    saved = sample_metadata("polling-stations")["visualize"]
    chart = loaded_from(saved)
    assert chart.color_scale is not None
    assert chart.color_scale.category_colors
    name, *_ = chart.color_scale.category_colors
    del chart.color_scale.category_colors[name]

    scale = sent_by_update(chart)["colorscale"]

    # ``null`` is how update() tells Datawrapper to drop one.
    assert scale["map"][name] is None
    assert scale["mode"] == saved["colorscale"]["mode"]


def test_an_emptied_color_list_is_not_written() -> None:
    """Datawrapper draws an empty list from white to black."""
    chart = SymbolMap(color_scale=MapColorScale(colors=["#000000", "#ffffff"]))
    assert chart.color_scale is not None and chart.color_scale.colors
    chart.color_scale.colors.clear()

    assert "colorscale" not in chart.serialize_model()["metadata"]["visualize"]


def test_categories_can_be_left_out_of_the_legend() -> None:
    """``exclude_from_key`` is saved, read back and removed."""
    chart = loaded_from({"colorscale": {"excludeFromKey": ["a"], "palette": 0}})
    assert chart.color_scale is not None
    assert chart.color_scale.exclude_from_key == ["a"]
    chart.color_scale.exclude_from_key = ["a", "b"]

    scale = sent_by_update(chart)["colorscale"]

    assert scale["excludeFromKey"] == ["a", "b"]
    assert scale["palette"] == 0


def test_a_size_legend_is_saved_and_fills_in_what_it_needs() -> None:
    """A title turns on the title, and values make the choice custom."""
    chart = SymbolMap(size_legend=MapSizeLegend(title="People", values=[1, 5.5]))

    legends = chart.serialize_model()["metadata"]["visualize"]["legends"]

    assert legends == {
        "size": {
            "enabled": True,
            "title": "People",
            "titleEnabled": True,
            "values": [1, 5.5],
            "valuesSetting": "custom",
        }
    }


def test_a_loaded_size_legend_is_not_filled_in() -> None:
    """A saved legend with a hidden title and no ``valuesSetting`` stays so."""
    saved = {"legends": {"size": {"title": "A", "titleEnabled": False, "values": [1]}}}

    chart = loaded_from(saved)

    assert (
        chart.serialize_model()["metadata"]["visualize"]["legends"] == saved["legends"]
    )


def test_saved_values_outside_the_usual_limits_are_kept() -> None:
    """A title width of 2000 is in the samples."""
    saved = {"legends": {"size": {"titleWidth": 2000}}}
    chart = loaded_from(saved)
    assert chart.size_legend is not None
    chart.size_legend.position = "above"

    size = sent_by_update(chart)["legends"]["size"]

    assert size == {"titleWidth": 2000, "position": "above"}


def test_removing_custom_values_removes_them() -> None:
    """The values are sent as removed and the choice goes back to automatic."""
    chart = loaded_from(
        {"legends": {"size": {"values": [1, 2], "valuesSetting": "custom"}}}
    )
    assert chart.size_legend is not None
    chart.size_legend.values = None

    size = sent_by_update(chart)["legends"]["size"]

    assert size == {"values": None, "valuesSetting": "auto"}


def test_adding_a_size_legend_keeps_an_old_color_legend() -> None:
    """The old ``legend`` is converted first, so writing ``legends`` keeps it."""
    chart = loaded_from({"legend": {"position": "br", "title": "Rate"}})
    chart.size_legend = MapSizeLegend(position="below")

    legends = sent_by_update(chart)["legends"]

    assert legends["color"]["title"] == "Rate"
    assert legends["size"] == {"enabled": True, "position": "below"}


def arrow_titles(visualize: dict) -> object:
    """Give the headings of the size legend in saved settings."""
    return visualize["legends"]["size"].get("divergingTitle")


def test_a_new_arrow_legend_gets_both_headings() -> None:
    """Without both, the newest maps draw no arrows."""
    chart = SymbolMap(
        symbol_shape="arrow",
        size_column="swing",
        size_legend=MapSizeLegend(positive_title="Gained"),
    )

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert arrow_titles(visualize) == {"positive": "Gained", "negative": ""}


def test_a_circle_map_never_gains_arrow_headings() -> None:
    """The headings are only added to arrow legends."""
    chart = SymbolMap(symbol_shape="circle", size_legend=MapSizeLegend())

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert "divergingTitle" not in visualize["legends"]["size"]


def test_an_untouched_arrow_map_is_not_given_headings() -> None:
    """A loaded map is saved as it was, even without them."""
    saved = {"symbol-shape": "arrow", "legends": {"size": {"enabled": True}}}

    chart = loaded_from(saved)

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert visualize["legends"] == saved["legends"]


def test_changing_an_arrow_legend_adds_the_headings() -> None:
    """Once the legend is written again, both headings go with it."""
    chart = loaded_from(
        {"symbol-shape": "arrow", "legends": {"size": {"enabled": True}}}
    )
    assert chart.size_legend is not None
    chart.size_legend.position = "above"

    assert arrow_titles(sent_by_update(chart)) == {"positive": "", "negative": ""}


def test_turning_a_circle_legend_into_arrows_adds_the_headings() -> None:
    """Only the shape changes, and the headings are still needed."""
    chart = loaded_from(
        {"symbol-shape": "circle", "legends": {"size": {"enabled": True}}}
    )
    chart.size_column = "swing"
    chart.symbol_shape = "arrow"

    assert arrow_titles(sent_by_update(chart)) == {"positive": "", "negative": ""}


@pytest.mark.parametrize("replace", [False, True])
def test_a_removed_arrow_heading_is_saved_as_empty_text(replace: bool) -> None:
    """Sending ``null`` would stop the arrows from drawing."""
    visualize = deepcopy(sample_metadata("us-unemployment")["visualize"])
    visualize["legends"]["size"]["enabled"] = True
    visualize["legends"]["size"]["divergingTitle"] = {"positive": "A", "negative": "B"}
    chart = loaded_from(visualize)
    assert chart.size_legend is not None
    if replace:
        chart.size_legend = MapSizeLegend()
    else:
        chart.size_legend.positive_title = None
        chart.size_legend.negative_title = None

    sent = sent_by_update(chart)

    assert arrow_titles(sent) == {"positive": "", "negative": ""}


def test_a_new_arrow_map_needs_a_size_column() -> None:
    """Datawrapper would otherwise pick a column by itself."""
    with pytest.raises(ValueError, match="size_column"):
        SymbolMap(symbol_shape="arrow").serialize_model()


def test_a_loaded_arrow_map_without_a_size_column_still_saves() -> None:
    """Only what you change is checked."""
    chart = loaded_from({"symbol-shape": "arrow"})
    chart.title = "New"

    assert sent_by_update(chart)["symbol-shape"] == "arrow"


def test_turning_a_loaded_map_into_arrows_needs_a_size_column() -> None:
    """Changing the shape is checked."""
    chart = loaded_from({"symbol-shape": "circle"})
    chart.symbol_shape = "arrow"

    with pytest.raises(ValueError, match="size_column"):
        chart.serialize_model()


@pytest.mark.parametrize("name", ["polling-stations", "marriage-age"])
def test_changing_clustering_keeps_the_rest_of_it(name: str) -> None:
    """Numbers saved as text stay as they were unless changed."""
    saved = sample_metadata(name)["visualize"]
    chart = loaded_from(saved)
    assert chart.clustering is not None
    chart.clustering.size = 55

    clustering = chart.serialize_model()["metadata"]["visualize"]["clustering"]

    assert clustering == {**saved["clustering"], "size": 55}


def test_removing_a_cluster_setting_sends_it_as_removed() -> None:
    """A field set back to ``None`` is sent as ``null``."""
    chart = loaded_from({"clustering": {"size": "30", "color": 0, "other": 1}})
    assert chart.clustering is not None
    chart.clustering.color = None

    assert sent_by_update(chart)["clustering"] == {
        "size": "30",
        "color": None,
        "other": 1,
    }


def test_a_cluster_tooltip_is_saved() -> None:
    """The tooltip goes under ``clusterTooltip``."""
    chart = SymbolMap(cluster_tooltip=MapClusterTooltip(body="x", sticky=False))

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert visualize["clusterTooltip"] == {
        "enabled": True,
        "sticky": False,
        "body": "x",
    }


def test_a_search_box_is_saved() -> None:
    """The columns go under ``search.columns``."""
    chart = SymbolMap(search=MapSearch(column="city", additional_columns=["state"]))

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert visualize["search"] == {
        "enabled": True,
        "columns": {"main": "city", "additional": ["state"]},
        "searchAdditional": True,
    }


def test_place_labels_can_be_added_edited_and_removed() -> None:
    """Labels of a loaded symbol map follow the list."""
    chart = loaded_from({"labels": {"places": []}})
    chart.place_labels = [MapPlaceLabel(text="Oslo", longitude=10, latitude=59)]

    added = sent_by_update(chart)["labels"]
    chart.place_labels = []
    removed = sent_by_update(chart)["labels"]

    assert (added["enabled"], added["type"]) == (True, "places")
    assert added["places"][0]["text"] == "Oslo"
    assert removed["places"] == []


def test_a_flat_inset_that_cannot_show_is_refused_only_when_changed() -> None:
    """A loaded map keeps a hidden inset until you change it."""
    chart = loaded_from({"miniMap": {"enabled": True, "type": "region"}})
    sent_by_update(chart)
    assert chart.inset_map is not None
    chart.inset_map.enabled = False
    sent_by_update(chart)

    new = SymbolMap(inset_map=MapInset(), map_view="full")
    with pytest.raises(ValueError, match="flat inset"):
        new.serialize_model()


POINTS = [
    {"lat": "59.9", "lon": "10.7", "size": "1,200"},
    {"lat": "", "lon": "5.3", "size": "3"},
    {"lat": "151.2", "lon": "-33.9", "size": "0"},
    {"lat": "40.7", "lon": "-74.0", "size": "-2"},
]


def point_map(**settings: object) -> SymbolMap:
    """Build a map of the test points."""
    return SymbolMap(
        data=POINTS, latitude_column="lat", longitude_column="lon", **settings
    )


def test_check_points_lists_the_rows_that_will_not_draw() -> None:
    """Rows are counted from 1."""
    report = point_map(size_column="size").check_points()

    assert report.unreadable_coordinates == [2]
    assert report.impossible_coordinates == [3]
    assert report.hidden_sizes == [3, 4]
    assert report.outside_basemap == []


def test_check_points_keeps_negative_numbers_of_arrows() -> None:
    """Arrow maps draw them, but not 0, as other maps do not."""
    report = point_map(size_column="size", symbol_shape="arrow").check_points()

    assert report.hidden_sizes == [3]


@pytest.mark.parametrize(
    ("bounds", "outside"),
    [
        ([[4, 57], [32, 72]], [4]),
        # A rectangle that runs across the line where longitude wraps.
        ([[170, 30], [-60, 72]], [1]),
    ],
)
def test_check_points_compares_with_the_base_map(
    bounds: list, outside: list, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The edges come from Datawrapper's answer about the base map."""
    get_basemap = Mock(return_value={"meta": {"bounds": bounds}})
    monkeypatch.setattr(Datawrapper, "get_basemap", get_basemap)

    report = point_map(basemap="norway").check_points(check_bounds=True)

    assert report.outside_basemap == outside
    get_basemap.assert_called_once_with("norway")


def test_check_points_cannot_compare_with_an_uploaded_base_map() -> None:
    """No row is flagged."""
    report = point_map(basemap="custom_upload").check_points(check_bounds=True)

    assert report.outside_basemap == []
    assert report.cannot_check_bounds


@pytest.mark.parametrize(
    "chart",
    [SymbolMap(), SymbolMap(latitude_column="a", longitude_column="b", data=POINTS)],
)
def test_check_points_needs_the_columns(chart: SymbolMap) -> None:
    """Both columns have to be named and in the data."""
    with pytest.raises(ValueError, match="column"):
        chart.check_points()
