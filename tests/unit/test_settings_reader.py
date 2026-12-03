"""The typed settings reader returns the right kind of value, or the default."""

import pytest

from datawrapper.charts import BarChart, GroupedBarChart
from datawrapper.charts.models import SettingsReader
from datawrapper.charts.models.settings import drop_none, writable_section
from datawrapper.charts.serializers import (
    ColorCategory,
    CustomRange,
    NegativeColor,
    ReplaceFlags,
    ValueLabels,
)

DATA = {
    "text": "hello",
    "flag": False,
    "whole": 3,
    "fraction": 2.5,
    "nothing": None,
    "items": [1, "two"],
    "nested": {"enabled": True, "deeper": {"x": 1}},
}


@pytest.fixture
def reader() -> SettingsReader:
    """Give a reader over a mix of every kind of value."""
    return SettingsReader(DATA)


@pytest.mark.parametrize(
    ("getter", "key", "expected"),
    [
        ("get_str", "text", "hello"),
        ("get_bool", "flag", False),
        ("get_int", "whole", 3),
        ("get_float", "whole", 3.0),
        ("get_float", "fraction", 2.5),
        ("get_number", "whole", 3),
        ("get_number", "fraction", 2.5),
        ("get_list", "items", [1, "two"]),
    ],
)
def test_getter_returns_a_value_of_the_right_kind(
    reader: SettingsReader, getter: str, key: str, expected: object
) -> None:
    """Each getter returns the value when it is the kind asked for."""
    result = getattr(reader, getter)(key)
    assert result == expected
    assert type(result) is type(expected)


@pytest.mark.parametrize(
    ("getter", "key"),
    [
        ("get_str", "whole"),
        ("get_str", "nothing"),
        ("get_str", "missing"),
        ("get_bool", "text"),
        ("get_bool", "whole"),
        ("get_int", "fraction"),
        ("get_int", "flag"),
        ("get_int", "text"),
        ("get_float", "flag"),
        ("get_float", "text"),
        ("get_number", "flag"),
        ("get_number", "items"),
        ("get_list", "nested"),
        ("get_list", "text"),
        ("get_list", "missing"),
    ],
)
def test_getter_gives_the_default_for_the_wrong_kind(
    reader: SettingsReader, getter: str, key: str
) -> None:
    """A missing key, a null or the wrong kind all give the default and never raise."""
    assert getattr(reader, getter)(key) is None
    assert getattr(reader, getter)(key, "fallback") == "fallback"


def test_a_false_or_zero_value_is_not_replaced_by_the_default() -> None:
    """Falsy values that are the right kind are returned, not the default."""
    reader = SettingsReader({"flag": False, "zero": 0, "blank": "", "empty": []})
    assert reader.get_bool("flag", True) is False
    assert reader.get_int("zero", 9) == 0
    assert reader.get_number("zero", 9) == 0
    assert reader.get_str("blank", "x") == ""
    assert reader.get_list("empty", [1]) == []


def test_booleans_are_not_numbers() -> None:
    """``True`` is an ``int`` in Python, but it is not a number setting."""
    reader = SettingsReader({"flag": True})
    assert reader.get_int("flag") is None
    assert reader.get_float("flag") is None
    assert reader.get_number("flag") is None


def test_has_tells_a_null_from_a_missing_key(reader: SettingsReader) -> None:
    """``has`` is true for a null and false for a missing key."""
    assert reader.has("nothing") is True
    assert reader.has("missing") is False
    assert reader.get("nothing") is None
    assert reader.get("items") == [1, "two"]


def test_section_reads_a_nested_dictionary(reader: SettingsReader) -> None:
    """A section is a reader over the nested dictionary."""
    nested = reader.section("nested")
    assert nested.get_bool("enabled") is True
    assert nested.section("deeper").get_int("x") == 1
    assert nested.as_dict() is DATA["nested"]


@pytest.mark.parametrize("key", ["missing", "nothing", "text", "items"])
def test_section_is_empty_when_there_is_no_dictionary(
    reader: SettingsReader, key: str
) -> None:
    """A missing, null or non-dictionary section reads as empty."""
    section = reader.section(key)
    assert section.as_dict() == {}
    assert section.get_str("anything", "default") == "default"
    assert section.section("more").as_dict() == {}


@pytest.mark.parametrize("data", [None, {}, "text", [1]])
def test_reader_accepts_anything_and_reads_it_as_empty(data: object) -> None:
    """A reader built on something that is not a non-empty dict is empty."""
    reader = SettingsReader(data)  # ty: ignore[invalid-argument-type]
    assert reader.as_dict() == {}
    assert reader.has("a") is False


def test_reader_sees_changes_to_the_original() -> None:
    """The reader is a view, not a copy."""
    data: dict = {}
    reader = SettingsReader(data)
    data["a"] = "x"
    assert reader.get_str("a") == "x"


def test_drop_none_keeps_falsy_values() -> None:
    """Only ``None`` is dropped."""
    assert drop_none({"a": None, "b": False, "c": 0, "d": "", "e": []}) == {
        "b": False,
        "c": 0,
        "d": "",
        "e": [],
    }


def test_get_dict_reads_a_nested_dictionary_as_it_is(reader: SettingsReader) -> None:
    """``get_dict`` gives the dictionary itself, or the default."""
    assert reader.get_dict("nested") is DATA["nested"]
    assert reader.get_dict("text") is None
    assert reader.get_dict("nothing", {"a": 1}) == {"a": 1}


def test_get_entries_keeps_only_dictionary_entries() -> None:
    """Annotations come as a list or as a dictionary of dictionaries."""
    reader = SettingsReader(
        {
            "by_id": {"a": {"text": "x"}, "b": 5},
            "plain": [{"x": 1}, None, "no"],
            "text": "no",
        }
    )
    assert reader.get_entries("by_id") == {"a": {"text": "x"}}
    assert reader.get_entries("plain") == [{"x": 1}]
    assert reader.get_entries("text") is None
    assert reader.get_entries("missing") is None


def test_writable_section_returns_the_live_dictionary() -> None:
    """What is put in the returned dictionary lands in the original."""
    chart: dict = {"metadata": {"visualize": {"a": 1}}}
    writable_section(chart, "metadata", "visualize")["b"] = 2
    assert chart == {"metadata": {"visualize": {"a": 1, "b": 2}}}


def test_writable_section_makes_missing_or_wrong_sections() -> None:
    """A missing key, a null and a non-dictionary are replaced by a new dictionary."""
    chart: dict = {"metadata": {"visualize": None, "axes": "x"}}
    writable_section(chart, "metadata", "visualize")["a"] = 1
    writable_section(chart, "metadata", "axes")["b"] = 2
    writable_section(chart, "other")["c"] = 3
    assert chart == {
        "metadata": {"visualize": {"a": 1}, "axes": {"b": 2}},
        "other": {"c": 3},
    }


def test_chart_reads_settings_of_the_wrong_kind_without_failing() -> None:
    """A number where text goes, or a null section, leaves the default in place."""
    response = {
        "type": "d3-bars",
        "title": 42,
        "metadata": {
            "describe": {"intro": 7, "byline": "By me", "hide-title": "yes"},
            "publish": None,
            "visualize": {"sharing": {"enabled": "maybe", "url": None}},
            "custom": "not a dict",
        },
    }
    init_data = BarChart.deserialize_model(response)
    assert init_data["chart_type"] == "d3-bars"
    assert init_data["byline"] == "By me"
    for left_out in ("title", "intro", "hide_title", "share_buttons", "share_url"):
        assert left_out not in init_data
    assert "custom" not in init_data


def test_serializers_read_the_wrong_kind_as_empty() -> None:
    """The one-setting readers fall back to their usual empty answer."""
    assert CustomRange.deserialize("0,100") == ["", ""]
    assert CustomRange.deserialize([None, "5"]) == [None, 5]
    assert ColorCategory.deserialize({"map": "red", "categoryOrder": 3}) == {
        "color_category": {},
        "category_labels": {},
        "category_order": [],
        "exclude_from_color_key": [],
    }
    assert NegativeColor.deserialize(["x"]) is None
    assert ReplaceFlags.deserialize("on") == "off"
    labels = ValueLabels.deserialize(
        {"valueLabels": {"show": "hover", "format": None, "placement": 3}},
        chart_type="column",
    )
    assert labels["value_labels_format"] == ""
    assert labels["value_labels_placement"] == "outside"


def test_grouped_bar_reads_settings_of_the_wrong_kind_without_failing() -> None:
    """The grouped bar chart ignores a setting of the wrong kind and keeps the default."""
    response = {
        "type": "d3-bars-grouped",
        "title": "t",
        "metadata": {
            "visualize": {
                "label-alignment": 5,
                "block-labels": "yes",
                "rules": True,
                "base-color": 3,
                "custom-grid-lines": 5,
                "color-by-column": None,
            },
            "axes": {"groups": None},
        },
    }
    init_data = GroupedBarChart.deserialize_model(response)
    assert "label_alignment" not in init_data
    assert "block_labels" not in init_data
    assert "groups_column" not in init_data
    assert init_data["rules"] is True
    assert init_data["base_color"] == 3
    assert init_data["custom_grid_lines"] == [5]
    chart = GroupedBarChart(**init_data)
    assert chart.label_alignment == "left"
