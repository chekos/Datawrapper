import datawrapper
from tests.utils import assert_examples_round_trip


def test_bar_overlay():
    assert_examples_round_trip(datawrapper.BarOverlay)


def test_bar_chart():
    assert_examples_round_trip(datawrapper.BarChart)
