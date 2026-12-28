"""Each sample symbol map, loaded and saved, against the original."""

import pytest

from datawrapper import SymbolMap
from datawrapper.charts.models.symbols import convert_old_symbol_settings
from tests.unit.test_choropleth_map import lost
from tests.utils.roundtrip import (
    build_chart,
    fold_map_spellings,
    load_sample,
    sample_names,
)

SAMPLES = sample_names("symbol")


def load(name: str) -> tuple[SymbolMap, dict]:
    """Build a sample map the way ``get()`` does.

    Args:
        name: The sample name.

    Returns:
        The map, and the sample's metadata with old settings converted.

    Examples:
        >>> chart, original = load("city-growth")  # doctest: +SKIP
    """
    response, csv = load_sample("symbol", name)
    chart = build_chart(SymbolMap, response, csv)
    assert isinstance(chart, SymbolMap)
    metadata = response["metadata"]
    visualize = convert_old_symbol_settings(metadata["visualize"])
    return chart, {**metadata, "visualize": visualize}


@pytest.mark.parametrize("name", SAMPLES)
def test_sample_loses_nothing(name: str) -> None:
    """Every setting in every sample is saved as it was."""
    chart, original = load(name)

    assert lost(original, chart.serialize_model()["metadata"]) == []


@pytest.mark.parametrize("name", SAMPLES)
def test_no_visualize_setting_is_added(name: str) -> None:
    """A loaded map gains no new map setting."""
    chart, original = load(name)
    saved = chart.serialize_model()["metadata"]["visualize"]

    assert set(saved) - set(original["visualize"]) <= {
        # Written by every chart class in this library.
        "dark-mode-invert",
        "sharing",
    }


def test_a_symbol_map_without_a_shape_uses_the_symbol_conversion() -> None:
    """The round-trip helper goes by the chart type, not by ``symbol-shape``."""
    chart = {
        "type": "d3-maps-symbols",
        "metadata": {"visualize": {"basemap": "x", "max-radius": 5}},
    }

    assert fold_map_spellings(chart)["metadata"]["visualize"] == {
        "basemap": "x",
        "max-size": 10,
    }
