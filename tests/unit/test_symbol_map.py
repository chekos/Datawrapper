"""Tests for SymbolMap."""

import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

from datawrapper.charts import SymbolMap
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
