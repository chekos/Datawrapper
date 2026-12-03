"""LineChart reads the label margin from both of Datawrapper's keys."""

import copy

import pytest

from datawrapper.charts import LineChart
from tests.utils.roundtrip import build_chart, load_sample


def _chart_with(visualize_changes: dict) -> LineChart:
    """Build a LineChart from a real sample after changing its visualize settings."""
    metadata, csv = load_sample("line", "covid")
    metadata = copy.deepcopy(metadata)
    metadata["metadata"]["visualize"].update(visualize_changes)
    return build_chart(LineChart, metadata, csv)


def test_old_key_is_read():
    """The older ``label-margin`` number still sets the margin."""
    chart = _chart_with({"label-margin": 120})
    assert chart.label_margin == 120


def test_new_key_with_custom_size_is_read():
    """Datawrapper's object form sets the margin when custom is on."""
    chart = _chart_with(
        {
            "label-margin": 0,
            "labelMargin": {"custom": True, "size": 150, "autoMobile": False},
        }
    )
    assert chart.label_margin == 150
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["label-margin"] == 150


@pytest.mark.parametrize(
    "margin",
    [
        {"custom": False, "size": 150, "autoMobile": True},
        {"size": 150},
        {"custom": True, "size": "wide"},
        {"custom": True, "size": True},
        "150",
    ],
)
def test_new_key_without_custom_size_is_ignored(margin):
    """The object form only counts when custom is on and the size is a number."""
    chart = _chart_with({"label-margin": 0, "labelMargin": margin})
    assert chart.label_margin == 0


def test_old_key_wins_when_both_are_set():
    """A non-zero ``label-margin`` is kept over the object form."""
    chart = _chart_with(
        {"label-margin": 80, "labelMargin": {"custom": True, "size": 150}}
    )
    assert chart.label_margin == 80
