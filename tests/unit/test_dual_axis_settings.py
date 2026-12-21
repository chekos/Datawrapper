"""Stacking, totals, label turning, area lines and area opacity on a dual axis chart."""

import json
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import DualAxisChart

SAMPLES = Path(__file__).parent.parent / "samples" / "dual_axis"
DATA = pd.DataFrame({"Year": ["2020", "2021"], "A": [1, 2], "B": [3, 4]})

# field, Datawrapper key, default, a non-default value
SETTINGS = [
    ("stack", "stack", True, False),
    ("stack_to_100", "stack-to-100", False, True),
    ("totals_labels", "totalsLabels", False, True),
    ("rotate_labels", "rotate-labels", "auto", "on"),
    ("rotate_labels", "rotate-labels", "auto", "off"),
    ("area_separator_lines", "area-separator-lines", False, True),
    ("area_opacity", "area-opacity", 0.5, 0.2),
]


def visualize(chart: DualAxisChart) -> dict:
    """The saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(chart: DualAxisChart) -> DualAxisChart:
    """Write a chart out and read it in again, as an API response would."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "dual-axis",
        **chart.serialize_model(),
    }
    return DualAxisChart(**DualAxisChart.deserialize_model(response))


@pytest.mark.parametrize(("field", "key", "default", "value"), SETTINGS)
def test_default_is_saved(field, key, default, value):
    chart = DualAxisChart(title="t", data=DATA)
    assert getattr(chart, field) == default
    assert visualize(chart)[key] == default


@pytest.mark.parametrize(("field", "key", "default", "value"), SETTINGS)
def test_value_is_saved_and_read_back(field, key, default, value):
    chart = DualAxisChart(title="t", data=DATA, **{field: value})
    assert visualize(chart)[key] == value
    assert getattr(read_back(chart), field) == value


@pytest.mark.parametrize(("field", "key", "default", "value"), SETTINGS)
def test_reads_from_api_style_response(field, key, default, value):
    response = {
        "id": "abc12",
        "title": "t",
        "type": "dual-axis",
        "metadata": {"visualize": {key: value}},
    }
    init = DualAxisChart.deserialize_model(response)
    assert getattr(DualAxisChart(**init), field) == value


def test_rotate_labels_refuses_other_values():
    with pytest.raises(ValidationError):
        DualAxisChart(title="t", data=DATA, rotate_labels="sideways")


@pytest.mark.parametrize("value", [-0.1, 1.5])
def test_area_opacity_outside_zero_to_one_is_refused(value):
    with pytest.raises(ValidationError):
        DualAxisChart(title="t", data=DATA, area_opacity=value)


@pytest.mark.parametrize("value", [0, 1])
def test_area_opacity_edges_are_allowed(value):
    assert (
        visualize(DualAxisChart(title="t", data=DATA, area_opacity=value))[
            "area-opacity"
        ]
        == value
    )


@pytest.mark.parametrize("color", ["#ff0000", 0, 3])
def test_area_separator_color_is_saved_and_read_back(color):
    chart = DualAxisChart(title="t", data=DATA, area_separator_color=color)
    assert visualize(chart)["area-separator-color"] == color
    assert read_back(chart).area_separator_color == color


def test_area_separator_color_reads_hex_and_number_from_a_response():
    for color in ("#00ff00", 5):
        response = {
            "id": "abc12",
            "title": "t",
            "type": "dual-axis",
            "metadata": {"visualize": {"area-separator-color": color}},
        }
        chart = DualAxisChart(**DualAxisChart.deserialize_model(response))
        assert chart.area_separator_color == color


def test_area_separator_color_default_is_not_added_to_a_chart_without_it():
    assert "area-separator-color" not in visualize(DualAxisChart(title="t", data=DATA))


def test_area_separator_color_set_to_zero_on_purpose_is_saved():
    chart = DualAxisChart(title="t", data=DATA, area_separator_color=0)
    assert visualize(chart)["area-separator-color"] == 0


@pytest.mark.parametrize("path", sorted(SAMPLES.glob("*.json")), ids=lambda p: p.stem)
def test_sample_area_separator_color_round_trips(path):
    saved = json.loads(path.read_text())["chart"]["crdt"]["data"]
    chart = DualAxisChart(**DualAxisChart.deserialize_model(saved))
    assert chart.area_separator_color == 0
    assert visualize(read_back(chart))["area-separator-color"] == 0


class TestTooltipNumberFormats:
    def visualize(self, chart):
        return chart.serialize_model()["metadata"]["visualize"]

    def test_left_out_unless_set(self):
        from datawrapper.charts import DualAxisChart

        visualize = self.visualize(DualAxisChart(title="t"))
        assert "tooltip-number-format" not in visualize
        assert "tooltip-number-format-y2" not in visualize

    def test_written_and_read_back(self):
        from datawrapper.charts import DualAxisChart

        chart = DualAxisChart(
            title="t", tooltip_number_format="0,0.0", tooltip_number_format_y2="$0,0"
        )
        out = chart.serialize_model()
        visualize = out["metadata"]["visualize"]
        assert visualize["tooltip-number-format"] == "0,0.0"
        assert visualize["tooltip-number-format-y2"] == "$0,0"
        loaded = DualAxisChart.deserialize_model(out | {"type": "dual-axis"})
        assert loaded["tooltip_number_format"] == "0,0.0"
        assert loaded["tooltip_number_format_y2"] == "$0,0"
