"""LineChart reads and writes the label margin as Datawrapper's labelMargin object."""

import copy

import pytest

from datawrapper.charts import LineChart
from tests.utils.roundtrip import build_chart, load_sample


def _chart_with(visualize_changes: dict, remove: tuple[str, ...] = ()) -> LineChart:
    """Build a LineChart from a real sample after changing its visualize settings."""
    metadata, csv = load_sample("line", "covid")
    metadata = copy.deepcopy(metadata)
    visualize = metadata["metadata"]["visualize"]
    for key in remove:
        visualize.pop(key, None)
    visualize.update(visualize_changes)
    return build_chart(LineChart, metadata, csv)


def _visualize(chart: LineChart) -> dict:
    return chart.serialize_model()["metadata"]["visualize"]


def test_old_key_is_read_when_the_object_is_absent():
    """A chart saved long ago has only ``label-margin``; its size is loaded."""
    chart = _chart_with({"label-margin": 120}, remove=("labelMargin",))
    assert chart.label_margin == 120


def test_old_key_is_replaced_by_the_object_on_save():
    """An old chart is saved with ``labelMargin`` and without ``label-margin``."""
    chart = _chart_with({"label-margin": 120}, remove=("labelMargin",))
    visualize = _visualize(chart)
    assert "label-margin" not in visualize
    assert visualize["labelMargin"] == {
        "custom": True,
        "size": 120,
    }


def test_new_key_with_custom_size_is_read():
    """Datawrapper's object form sets the margin when custom is on."""
    chart = _chart_with(
        {"labelMargin": {"custom": True, "size": 150, "autoMobile": False}},
        remove=("label-margin",),
    )
    assert chart.label_margin == 150


def test_loaded_object_round_trips_unchanged():
    """custom, size and autoMobile of a loaded chart come back as they were."""
    margin = {"custom": True, "size": 200, "autoMobile": False}
    chart = _chart_with({"labelMargin": margin}, remove=("label-margin",))
    visualize = _visualize(chart)
    assert visualize["labelMargin"] == margin


def test_object_wins_over_old_key_when_both_are_saved():
    """The object is what Datawrapper uses, so it is read over the old number."""
    chart = _chart_with(
        {"label-margin": 80, "labelMargin": {"custom": True, "size": 150}}
    )
    assert chart.label_margin == 150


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
def test_object_without_custom_size_is_ignored(margin):
    """The object only counts when custom is on and the size is a number."""
    chart = _chart_with({"labelMargin": margin}, remove=("label-margin",))
    assert chart.label_margin == 0


def test_setting_a_margin_writes_the_object():
    """A margin set in code is saved as the object, never as ``label-margin``."""
    metadata, csv = load_sample("line", "covid")
    metadata = copy.deepcopy(metadata)
    metadata["metadata"]["visualize"].pop("labelMargin", None)
    metadata["metadata"]["visualize"].pop("label-margin", None)
    chart = build_chart(LineChart, metadata, csv)
    chart.label_margin = 200
    visualize = _visualize(chart)
    assert visualize["labelMargin"] == {
        "custom": True,
        "size": 200,
    }
    assert "label-margin" not in visualize


def test_changing_a_loaded_margin_keeps_the_other_fields():
    """Only custom and size change; a stored autoMobile of false stays."""
    chart = _chart_with(
        {"labelMargin": {"custom": True, "size": 200, "autoMobile": False}}
    )
    chart.label_margin = 90
    assert _visualize(chart)["labelMargin"] == {
        "custom": True,
        "size": 90,
        "autoMobile": False,
    }


def test_new_chart_without_a_margin_writes_nothing():
    """A chart that never set a margin leaves both keys out."""
    visualize = LineChart(title="t", data=_data()).serialize_model()["metadata"][
        "visualize"
    ]
    assert "labelMargin" not in visualize
    assert "label-margin" not in visualize


def test_resetting_a_margin_on_purpose_turns_custom_off():
    """Setting zero on purpose sends custom false (automatic sizing)."""
    chart = LineChart(title="t", data=_data(), label_margin=0)
    assert _visualize(chart)["labelMargin"]["custom"] is False


def _data():
    import pandas as pd

    return pd.DataFrame({"x": [1, 2], "y": [3, 4]})
