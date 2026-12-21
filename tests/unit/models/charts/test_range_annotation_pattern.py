"""Tests for the stripe pattern on range annotations."""

import pytest
from pydantic import ValidationError

import datawrapper as dw
from datawrapper.charts.models import RangeAnnotation, RangePattern


class TestRangePattern:
    def test_defaults_are_solid_with_width_and_gap_three(self):
        pattern = RangePattern()
        assert (pattern.type, pattern.width, pattern.gap) == ("solid", 3, 3)

    def test_serializes_the_three_fields(self):
        pattern = RangePattern(type="diagonal-down", width=8, gap=2)
        assert pattern.serialize_model() == {
            "type": "diagonal-down",
            "width": 8,
            "gap": 2,
        }

    @pytest.mark.parametrize("field", ["width", "gap"])
    @pytest.mark.parametrize("value", [0, 21])
    def test_width_and_gap_stay_between_one_and_twenty(self, field, value):
        with pytest.raises(ValidationError):
            RangePattern(**{field: value})

    def test_unknown_type_is_rejected(self):
        with pytest.raises(ValidationError):
            RangePattern(type="dots")


class TestRangeAnnotationPattern:
    def test_left_out_unless_set(self):
        assert "pattern" not in RangeAnnotation(x0=1, x1=2).serialize_model()

    def test_written_when_set(self):
        note = RangeAnnotation(
            x0=1, x1=2, pattern=RangePattern(type="diagonal-up", width=2, gap=4)
        )
        assert note.serialize_model()["pattern"] == {
            "type": "diagonal-up",
            "width": 2,
            "gap": 4,
        }

    def test_a_dictionary_becomes_a_pattern(self):
        note = RangeAnnotation(x0=1, x1=2, pattern={"type": "diagonal-down", "gap": 5})
        assert note.pattern == RangePattern(type="diagonal-down", gap=5)

    def test_a_loaded_pattern_is_kept(self):
        loaded = RangeAnnotation.deserialize_model(
            [
                {
                    "id": "r1",
                    "pattern": {"type": "diagonal-up", "width": 6, "gap": 7},
                    "position": {"x0": 1, "x1": 2},
                }
            ]
        )
        note = RangeAnnotation.model_validate(loaded[0])
        assert note.serialize_model()["pattern"] == {
            "type": "diagonal-up",
            "width": 6,
            "gap": 7,
        }


@pytest.mark.parametrize(
    "chart_class", [dw.LineChart, dw.ColumnChart, dw.BarChart, dw.GroupedColumnChart]
)
def test_a_chart_writes_the_pattern_of_its_range_annotation(chart_class):
    chart = chart_class(
        title="t",
        range_annotations=[
            RangeAnnotation(x0="a", x1="b", pattern={"type": "diagonal-up"})
        ],
    )
    saved = chart.serialize_model()["metadata"]["visualize"]["range-annotations"]
    entries = saved if isinstance(saved, list) else list(saved.values())
    assert entries[0]["pattern"] == {"type": "diagonal-up", "width": 3, "gap": 3}
