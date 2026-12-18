"""Tests for settings Datawrapper added to the pie, donut and election donut types.

Each one is saved only when set, so charts that do not use it save exactly as before.
"""

import pytest

from datawrapper.charts import (
    DonutChart,
    ElectionDonutChart,
    MultipleDonutChart,
    MultiplePieChart,
    PieChart,
)

GROUP_COLOR_CLASSES = [
    PieChart,
    DonutChart,
    MultiplePieChart,
    MultipleDonutChart,
    ElectionDonutChart,
]


def _visualize(chart) -> dict:
    """Return the visualize settings a chart saves."""
    return chart.serialize_model()["metadata"]["visualize"]


@pytest.mark.parametrize("cls", GROUP_COLOR_CLASSES, ids=lambda c: c.__name__)
def test_group_color_is_not_saved_unless_set(cls) -> None:
    """A new chart writes no color for the grouped slice (or a null, as Datawrapper does)."""
    assert _visualize(cls(title="t"))["group"].get("color") is None


@pytest.mark.parametrize("cls", GROUP_COLOR_CLASSES, ids=lambda c: c.__name__)
def test_group_color_round_trips(cls) -> None:
    """The grouped slice color is saved, then read back."""
    chart = cls(title="t", group_color="#cccccc")
    saved = chart.serialize_model()
    assert saved["metadata"]["visualize"]["group"]["color"] == "#cccccc"
    assert cls.deserialize_model(saved)["group_color"] == "#cccccc"


def test_election_donut_new_settings_are_not_saved_unless_set() -> None:
    """A new election donut writes none of the settings Datawrapper added."""
    visualize = _visualize(ElectionDonutChart(title="t"))
    for key in ("donut-shape", "color-by-column", "majorityLine"):
        assert key not in visualize


def test_election_donut_new_settings_round_trip() -> None:
    """The donut shape, color-by-column and majority line are saved, then read back."""
    chart = ElectionDonutChart(
        title="t",
        donut_shape="extended-arc",
        color_by_column=True,
        majority_line_enabled=True,
        majority_line_label="Majority",
        majority_line_show_label=True,
        majority_line_show_value=False,
    )
    saved = chart.serialize_model()
    visualize = saved["metadata"]["visualize"]
    assert visualize["donut-shape"] == "extended-arc"
    assert visualize["color-by-column"] is True
    assert visualize["majorityLine"] == {
        "enabled": True,
        "label": "Majority",
        "showLabel": True,
        "showValue": False,
    }
    data = ElectionDonutChart.deserialize_model(saved)
    assert data["donut_shape"] == "extended-arc"
    assert data["color_by_column"] is True
    assert data["majority_line_enabled"] is True
    assert data["majority_line_label"] == "Majority"
    assert data["majority_line_show_label"] is True
    assert data["majority_line_show_value"] is False


def test_election_donut_majority_line_saves_only_what_is_set() -> None:
    """Setting one majority line value does not write the others."""
    visualize = _visualize(ElectionDonutChart(title="t", majority_line_enabled=True))
    assert visualize["majorityLine"] == {"enabled": True}
