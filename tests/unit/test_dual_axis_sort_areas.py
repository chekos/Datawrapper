"""The stacking order of areas on a dual axis chart."""

import json
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import DualAxisChart

DATA = pd.DataFrame({"Year": ["2020", "2021"], "A": [1, 2], "B": [3, 4]})
SAMPLE = (
    Path(__file__).parent.parent / "samples" / "dual_axis" / "nyc-summer-cooling.json"
)


def visualize(chart: DualAxisChart) -> dict:
    """The saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(chart: DualAxisChart) -> DualAxisChart:
    """Write a chart out and read it in again."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "dual-axis",
        **chart.serialize_model(),
    }
    return DualAxisChart(**DualAxisChart.deserialize_model(response))


def test_default_is_keep():
    assert visualize(DualAxisChart(title="t", data=DATA))["sort-areas"] == "keep"


@pytest.mark.parametrize("value", ["asc", "desc"])
def test_value_is_saved_and_read_back(value):
    chart = DualAxisChart(title="t", data=DATA, sort_areas=value)
    assert visualize(chart)["sort-areas"] == value
    assert read_back(chart).sort_areas == value


def test_other_values_are_refused():
    with pytest.raises(ValidationError):
        DualAxisChart(title="t", data=DATA, sort_areas="sideways")


def test_published_sample_reads_as_ascending():
    """The NYC summer cooling chart Datawrapper published stacks smallest first."""
    saved = json.loads(SAMPLE.read_text())["chart"]["crdt"]["data"]
    chart = DualAxisChart(**DualAxisChart.deserialize_model(saved))
    assert chart.sort_areas == "asc"
