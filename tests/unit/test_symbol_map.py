"""Tests for SymbolMap."""

import json
from pathlib import Path

import pytest

from datawrapper.charts import SymbolMap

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
