"""A saved ColumnChart writes its ``valueLabels`` back the way it was stored."""

from datawrapper.charts import ColumnChart
from tests.utils.roundtrip import build_chart, load_sample


def saved_value_labels(name: str) -> tuple[dict, dict]:
    metadata, csv = load_sample("column", name)
    chart = build_chart(ColumnChart, metadata, csv)
    written = chart.serialize_model()["metadata"]["visualize"]["valueLabels"]
    return metadata["metadata"]["visualize"]["valueLabels"], written


def test_hover_labels_that_are_switched_off_keep_show_hover():
    stored, written = saved_value_labels("claims")
    assert stored["show"] == "hover"
    assert written == stored


def test_value_labels_without_a_format_do_not_gain_an_empty_format():
    stored, written = saved_value_labels("working-hours")
    assert "format" not in stored
    assert written == stored


def test_value_labels_with_a_format_are_unchanged():
    stored, written = saved_value_labels("payrolls")
    assert written == stored


def test_labels_switched_off_write_a_show_value_datawrapper_accepts():
    chart = ColumnChart(show_value_labels="off")
    labels = chart.serialize_model()["metadata"]["visualize"]["valueLabels"]
    assert labels["enabled"] is False
    assert labels["show"] == "hover"


def test_a_format_cleared_on_purpose_is_written_as_empty():
    chart = ColumnChart(title="t", value_labels_format="")
    labels = chart.serialize_model()["metadata"]["visualize"]["valueLabels"]
    assert labels["format"] == ""


def test_a_format_never_set_is_left_out():
    chart = ColumnChart(title="t")
    labels = chart.serialize_model()["metadata"]["visualize"]["valueLabels"]
    assert "format" not in labels
