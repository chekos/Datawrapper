"""Tests for the group and column of bar range annotations."""

import pytest

import datawrapper as dw

GROUP_CLASSES = [
    dw.BarChart,
    dw.StackedBarChart,
    dw.GroupedBarChart,
    dw.BulletBarChart,
]


class TestRowRangeAnnotation:
    def test_group_is_written_in_the_position(self):
        note = dw.RowRangeAnnotation(x0=2, x1=4, group="South")
        assert note.serialize_model()["position"] == {
            "x0": 2,
            "x1": 4,
            "group": "South",
        }

    def test_group_is_left_out_unless_set(self):
        note = dw.RowRangeAnnotation(x0=2, x1=4)
        assert note.serialize_model()["position"] == {"x0": 2, "x1": 4}

    def test_split_bar_adds_a_column(self):
        note = dw.SplitBarRangeAnnotation(x0=2, x1=4, group="g", column="Women")
        assert note.serialize_model()["position"] == {
            "x0": 2,
            "x1": 4,
            "group": "g",
            "column": "Women",
        }


@pytest.mark.parametrize("chart_class", GROUP_CLASSES)
def test_a_bar_chart_saves_and_reads_back_a_range_group(chart_class):
    chart = chart_class(
        title="t",
        range_annotations=[{"x0": "2", "x1": "4", "group": "South"}],
    )
    out = chart.serialize_model()
    saved = out["metadata"]["visualize"]["range-annotations"][0]["position"]
    assert saved == {"x0": "2", "x1": "4", "group": "South"}
    loaded = chart_class(
        **chart_class.deserialize_model(out | {"type": chart.chart_type})
    )
    assert loaded.range_annotations[0].group == "South"


def test_a_split_bar_chart_saves_and_reads_back_a_range_column():
    chart = dw.SplitBarChart(
        title="t",
        range_annotations=[{"x0": "2", "x1": "4", "group": "g", "column": "Men"}],
    )
    out = chart.serialize_model()
    saved = out["metadata"]["visualize"]["range-annotations"][0]["position"]
    assert saved == {"x0": "2", "x1": "4", "group": "g", "column": "Men"}
    loaded = dw.SplitBarChart(
        **dw.SplitBarChart.deserialize_model(out | {"type": chart.chart_type})
    )
    assert (loaded.range_annotations[0].group, loaded.range_annotations[0].column) == (
        "g",
        "Men",
    )
