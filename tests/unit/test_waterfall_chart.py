"""Tests for the WaterfallChart settings that only some samples use."""

from datawrapper import WaterfallChart
from datawrapper.charts.base import JsonObject


def _visualize(chart: WaterfallChart) -> JsonObject:
    """Serialize a chart and return its visualize section."""
    metadata = chart.serialize_model()["metadata"]
    assert isinstance(metadata, dict)
    visualize = metadata["visualize"]
    assert isinstance(visualize, dict)
    return visualize


def test_nothing_waterfall_specific_is_written_until_it_is_set() -> None:
    """A new chart leaves the waterfall settings to Datawrapper."""
    visualize = _visualize(WaterfallChart(title="T"))
    for key in ("sort", "subtotals", "dataFormat", "colorTotal", "valueLabels"):
        assert key not in visualize


def test_a_setting_inside_a_section_keeps_the_other_keys_of_that_section() -> None:
    """Keys the class does not model survive when one setting in a section is set."""
    raw = {
        "metadata": {
            "visualize": {
                "valueLabelsDifferences": {"enabled": True, "somethingNew": 7}
            }
        }
    }
    chart = WaterfallChart(
        title="T", raw_metadata=raw["metadata"], difference_labels_placement="inside"
    )
    assert _visualize(chart)["valueLabelsDifferences"] == {
        "enabled": True,
        "somethingNew": 7,
        "placement": "inside",
    }


def test_color_categories_are_read_and_written() -> None:
    """The color category lists go to and from waterfall-color-category."""
    api = {
        "metadata": {
            "visualize": {
                "waterfall-color-category": {
                    "categoryOrder": ["total", "decrease", "increase"],
                    "categoryLabels": {"total": "Totals"},
                    "excludeFromKey": ["total"],
                }
            }
        }
    }
    init = WaterfallChart.deserialize_model(api)
    assert init["category_order"] == ["total", "decrease", "increase"]
    assert init["category_labels"] == {"total": "Totals"}
    assert init["exclude_from_color_key"] == ["total"]
    chart = WaterfallChart(title="T", **init)
    assert _visualize(chart)["waterfall-color-category"] == {
        "categoryOrder": ["total", "decrease", "increase"],
        "categoryLabels": {"total": "Totals"},
        "excludeFromKey": ["total"],
    }


def test_groups_column_goes_to_axes_and_keeps_other_axes() -> None:
    """The grouping column is saved in axes.groups next to axes the class ignores."""
    chart = WaterfallChart(
        title="T",
        groups_column="category",
        raw_metadata={"axes": {"labels": "what"}},
    )
    metadata = chart.serialize_model()["metadata"]
    assert isinstance(metadata, dict)
    assert metadata["axes"] == {"labels": "what", "groups": "category"}
    init = WaterfallChart.deserialize_model({"metadata": {"axes": {"groups": "g"}}})
    assert init["groups_column"] == "g"


def test_a_wrong_kind_of_value_is_ignored() -> None:
    """A list where a color goes leaves the field unset instead of raising."""
    api = {"metadata": {"visualize": {"colorTotal": ["red"], "subtotals": "yes"}}}
    init = WaterfallChart.deserialize_model(api)
    assert "color_total" not in init
    assert "subtotals" not in init
