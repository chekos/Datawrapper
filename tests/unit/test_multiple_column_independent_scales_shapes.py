"""MultipleColumnChart reads independentYScales in both shapes Datawrapper saves."""

import copy

import pytest

from datawrapper.charts import MultipleColumnChart
from tests.utils.roundtrip import build_chart, load_sample, sample_names


def _chart_with(visualize_changes: dict) -> MultipleColumnChart:
    """Build a chart from a real sample after changing its visualize settings."""
    metadata, csv = load_sample("multiple_column", "jobs")
    metadata = copy.deepcopy(metadata)
    metadata["metadata"]["visualize"].update(visualize_changes)
    return build_chart(MultipleColumnChart, metadata, csv)


def _written(chart: MultipleColumnChart) -> dict:
    """The independentYScales setting the chart writes."""
    return chart.serialize_model()["metadata"]["visualize"]["independentYScales"]


@pytest.mark.parametrize("name", sample_names("multiple_column"))
def test_samples_keep_their_meaning(name):
    """Every sample (plain false, or nothing stored) is written as off and rounded."""
    metadata, csv = load_sample("multiple_column", name)
    chart = build_chart(MultipleColumnChart, metadata, csv)
    assert _written(chart) == {"enabled": False, "rounded": True}


def test_plain_true_reads_as_object_enabled():
    """A plain true gives the same chart as the object form with enabled."""
    plain = _chart_with({"independentYScales": True})
    obj = _chart_with({"independentYScales": {"enabled": True, "rounded": True}})
    assert _written(plain) == _written(obj) == {"enabled": True, "rounded": True}


def test_plain_boolean_uses_the_rounded_key_beside_it():
    """The old separate rounding key is not lost when the setting is a plain boolean."""
    chart = _chart_with(
        {"independentYScales": True, "independentYScalesRounded": False}
    )
    assert _written(chart) == {"enabled": True, "rounded": False}


def test_object_form_wins_over_the_rounded_key_beside_it():
    """When the setting is an object, its own rounded value is used."""
    chart = _chart_with(
        {
            "independentYScales": {"enabled": True, "rounded": True},
            "independentYScalesRounded": False,
        }
    )
    assert _written(chart) == {"enabled": True, "rounded": True}
