"""The documented example of every chart class builds a chart and round-trips."""

import warnings

import pytest

from tests.registry import CLASSES
from tests.utils import assert_examples_round_trip

CHART_CLASSES = CLASSES


@pytest.mark.parametrize("chart_class", CHART_CLASSES, ids=lambda c: c.__name__)
def test_chart_examples_round_trip(chart_class):
    """Each example validates, writes out and reads back without a warning."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        charts = assert_examples_round_trip(chart_class)

    assert charts
    for chart in charts:
        assert isinstance(chart, chart_class)
        assert chart.serialize_model()["type"] == chart.chart_type


@pytest.mark.parametrize("chart_class", CHART_CLASSES, ids=lambda c: c.__name__)
def test_chart_examples_are_plain_json(chart_class):
    """The examples hold only JSON-compatible data (no DataFrames)."""
    import json

    examples = chart_class.model_config["json_schema_extra"]["examples"]

    assert json.loads(json.dumps(examples)) == examples
    assert all(example["chart-type"] or example["chart_type"] for example in examples)
