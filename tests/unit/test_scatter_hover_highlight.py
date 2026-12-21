"""The legend hover highlight on a scatter plot."""

import json
from pathlib import Path

import pandas as pd

from datawrapper.charts import ScatterPlot

DATA = pd.DataFrame({"X": [1, 2, 3], "Y": [4, 5, 6]})
SAMPLES = Path(__file__).parent.parent / "samples" / "scatter"


def visualize(chart: ScatterPlot) -> dict:
    """The saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(chart: ScatterPlot) -> ScatterPlot:
    """Write a chart out and read it in again."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-scatter-plot",
        **chart.serialize_model(),
    }
    return ScatterPlot(**ScatterPlot.deserialize_model(response))


def test_default_is_true():
    chart = ScatterPlot(title="t", data=DATA)
    assert chart.hover_highlight is True
    # Left unsaved, so Datawrapper's own default (true) applies
    assert "hover-highlight" not in visualize(chart)


def test_turning_it_off_is_saved_and_read_back():
    chart = ScatterPlot(title="t", data=DATA, hover_highlight=False)
    assert visualize(chart)["hover-highlight"] is False
    assert read_back(chart).hover_highlight is False


def test_setting_true_on_purpose_is_saved():
    chart = ScatterPlot(title="t", data=DATA, hover_highlight=True)
    assert visualize(chart)["hover-highlight"] is True


def test_saved_value_is_kept_when_read_in():
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-scatter-plot",
        "metadata": {"visualize": {"hover-highlight": True}},
    }
    chart = ScatterPlot(**ScatterPlot.deserialize_model(response))
    assert chart.hover_highlight is True
    assert visualize(chart)["hover-highlight"] is True


def test_samples_read_as_true():
    paths = sorted(SAMPLES.glob("*.json"))
    assert len(paths) == 5
    for path in paths:
        sample = json.loads(path.read_text())
        chart = ScatterPlot(**ScatterPlot.deserialize_model(sample))
        assert chart.hover_highlight is True, path.name
