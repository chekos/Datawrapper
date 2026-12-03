"""The typed settings reader returns the right kind of value, or the default."""

import pytest

from datawrapper.charts.models import SettingsReader
from datawrapper.charts.models.settings import drop_none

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
