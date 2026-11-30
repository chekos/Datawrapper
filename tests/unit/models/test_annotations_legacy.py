import datawrapper
from tests.utils import assert_examples_round_trip


def test_range_annotation():
    assert_examples_round_trip(datawrapper.RangeAnnotation)


def test_text_annotation():
    assert_examples_round_trip(datawrapper.TextAnnotation)
