"""Area and scatter charts keep a stored connector line exactly as Datawrapper saved it."""

import pytest

from datawrapper.charts import AreaChart, ScatterPlot, TextAnnotation
from datawrapper.charts.models.text_annotations import (
    StoredConnectorLine,
    StoredConnectorTextAnnotation,
)
from tests.utils.roundtrip import build_chart, load_sample, sample_names

CASES = [
    (folder, chart_class, name)
    for folder, chart_class in (("area", AreaChart), ("scatter", ScatterPlot))
    for name in sample_names(folder)
]


@pytest.mark.parametrize(
    ("folder", "chart_class", "name"), CASES, ids=[f"{c[0]}-{c[2]}" for c in CASES]
)
def test_every_sample_annotation_keeps_its_connector_line(folder, chart_class, name):
    """Each stored connector line is written back with the same values."""
    metadata, csv = load_sample(folder, name)
    original = metadata["metadata"]["visualize"]["text-annotations"]
    saved = build_chart(chart_class, metadata, csv).serialize_model()
    written = saved["metadata"]["visualize"]["text-annotations"]
    assert len(written) == len(original)
    by_text = {a["text"]: a for a in written}
    for stored in original.values():
        line = stored.get("connectorLine")
        if line:
            assert by_text[stored["text"]]["connectorLine"] == line
        else:
            assert "connectorLine" not in by_text[stored["text"]]


def test_switched_off_line_reads_as_a_disabled_line():
    """The stored block is kept, with enabled set to False."""
    metadata, csv = load_sample("scatter", "policy-poll")
    chart = build_chart(ScatterPlot, metadata, csv)
    crime = next(a for a in chart.text_annotations if a.text == "Crime")
    assert isinstance(crime, StoredConnectorTextAnnotation)
    assert isinstance(crime.connector_line, StoredConnectorLine)
    assert crime.connector_line.enabled is False
    assert crime.connector_line.arrow_head == "lines"
    assert crime.connector_line.circle_radius == 15


def test_empty_connector_block_is_left_out():
    """An empty connectorLine block carries nothing, so it reads as None and is not written."""
    metadata, csv = load_sample("area", "plastic")
    chart = build_chart(AreaChart, metadata, csv)
    empty = [a for a in chart.text_annotations if a.connector_line is None]
    assert len(empty) == 5
    written = chart.serialize_model()["metadata"]["visualize"]["text-annotations"]
    assert sum("connectorLine" in a for a in written) == 1


def test_enabled_line_is_still_written():
    """A switched-on line is written as before."""
    chart = ScatterPlot.model_validate(
        {
            "title": "t",
            "text_annotations": [
                {"text": "A", "x": 1, "y": 2, "connectorLine": {"type": "curveRight"}}
            ],
        }
    )
    line = chart.serialize_model()["metadata"]["visualize"]["text-annotations"][0][
        "connectorLine"
    ]
    assert line["enabled"] is True
    assert line["type"] == "curveRight"


def test_annotation_without_a_line_writes_none():
    """No connector line in, none out."""
    chart = AreaChart(title="t", text_annotations=[TextAnnotation(text="A", x=1, y=2)])
    written = chart.serialize_model()["metadata"]["visualize"]["text-annotations"]
    assert "connectorLine" not in written[0]


def test_plain_text_annotation_still_drops_a_disabled_line():
    """Other chart types keep their behavior: a disabled line reads as None."""
    [item] = TextAnnotation.deserialize_model(
        [
            {
                "text": "A",
                "position": {"x": 1, "y": 2},
                "connectorLine": {"enabled": False},
            }
        ]
    )
    assert item["connectorLine"] is None
