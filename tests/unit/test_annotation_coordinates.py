"""Annotation positions accept numbers and text such as dates, and nothing else."""

import datetime

import pytest
from pydantic import ValidationError

from datawrapper import RangeAnnotation, TextAnnotation


@pytest.mark.parametrize("value", [0, -3, 2.5, "2020-01-01", "2020"])
def test_text_annotation_keeps_numbers_and_text(value):
    annotation = TextAnnotation(x=value, y=value, text="Label")

    assert annotation.x == value
    assert annotation.y == value
    assert annotation.serialize_model()["position"] == {"x": value, "y": value}


@pytest.mark.parametrize("value", [0, 2.5, "2020-01-01"])
def test_range_annotation_keeps_numbers_and_text(value):
    annotation = RangeAnnotation(type="x", x0=value, x1=value)

    assert annotation.serialize_model()["position"] == {"x0": value, "x1": value}


def test_range_annotation_positions_may_be_left_out():
    assert RangeAnnotation(type="y", y0=1).serialize_model()["position"] == {"y0": 1}


@pytest.mark.parametrize("value", [datetime.date(2020, 1, 1), [1, 2], {"a": 1}])
def test_positions_that_cannot_be_sent_as_json_are_rejected(value):
    with pytest.raises(ValidationError):
        TextAnnotation(x=value, y=0, text="Label")
    with pytest.raises(ValidationError):
        RangeAnnotation(type="x", x0=value, x1=1)
