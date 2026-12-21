"""Tests for the group, row index and row offset of bar text annotations."""

import pytest

import datawrapper as dw
from datawrapper.charts.models.text_annotations import RowTextAnnotation

BAR_CLASSES = [
    dw.BarChart,
    dw.StackedBarChart,
    dw.GroupedBarChart,
    dw.BulletBarChart,
    dw.SplitBarChart,
]


class TestRowTextAnnotationGroup:
    def test_group_is_written_in_the_position(self):
        note = RowTextAnnotation(text="Hi", x=1, group="South", row_index=0)
        assert note.serialize_model()["position"] == {
            "x": 1,
            "rowIndex": 0,
            "group": "South",
        }

    def test_group_is_left_out_unless_set(self):
        note = RowTextAnnotation(text="Hi", x=1, row_index=0)
        assert "group" not in note.serialize_model()["position"]

    def test_arrow_text_annotation_still_takes_a_group(self):
        note = dw.ArrowTextAnnotation(text="Hi", x=1, group="A", row_index=2)
        assert note.serialize_model()["position"] == {
            "x": 1,
            "rowIndex": 2,
            "group": "A",
        }


@pytest.mark.parametrize("chart_class", BAR_CLASSES)
def test_a_bar_chart_saves_and_reads_back_the_row_position(chart_class):
    chart = chart_class(
        title="t",
        text_annotations=[
            {"text": "Note", "x": "4", "group": "South", "rowIndex": 2, "rowOffset": -3}
        ],
    )
    out = chart.serialize_model()
    saved = out["metadata"]["visualize"]["text-annotations"][0]["position"]
    assert saved == {"x": "4", "rowIndex": 2, "rowOffset": -3, "group": "South"}
    loaded = chart_class(
        **chart_class.deserialize_model(out | {"type": chart.chart_type})
    )
    note = loaded.text_annotations[0]
    assert (note.group, note.row_index, note.row_offset) == ("South", 2, -3)
