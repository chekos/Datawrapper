"""Check that each class's JSON Schema says exactly what the class accepts."""

from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

import datawrapper as dw
from datawrapper.charts.models.exact_schema import ExactSchema
from datawrapper.charts.models.known_settings import KnownSettings


def every_model(base: type[BaseModel] = KnownSettings) -> list[type[BaseModel]]:
    """List every class in the package that refuses unknown settings."""
    found = []
    for model in base.__subclasses__():
        if model.__module__.startswith("datawrapper"):
            found.append(model)
        found += every_model(model)
    return sorted(set(found), key=lambda model: model.__name__)


MODELS = every_model()


def own_schema(model: type[BaseModel]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Give a class's own part of its schema, and the parts it points to."""
    schema = model.model_json_schema(by_alias=False)
    parts = schema.get("$defs", {})
    return (schema if "properties" in schema else parts[model.__name__]), parts


def choices_of(part: dict[str, Any], parts: dict[str, Any]) -> tuple[list[Any], set]:
    """Give the listed values of a setting, and the kinds of value it takes."""
    values, kinds = [], set()
    for choice in part.get("anyOf", [part]):
        found = parts.get(choice.get("$ref", "").rsplit("/", 1)[-1], choice)
        values += found.get("enum", [])
        if "enum" not in found and "const" not in found:
            kinds.add(found.get("type"))
    return values, kinds


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__name__)
def test_schema_matches_what_the_class_accepts(model):
    schema, parts = own_schema(model)
    refuses = ExactSchema(model).refuses
    assert schema["additionalProperties"] is False
    for field, part in schema["properties"].items():
        values, kinds = choices_of(part, parts)
        if not values:
            continue
        assert [v for v in values if refuses(field, v)] == [], field
        if "string" in kinds:
            assert not refuses(field, "not-a-choice"), field


def test_fixed_choices_do_not_allow_any_text():
    parts = dw.LineChart.model_json_schema(by_alias=False)["$defs"]
    assert parts["Line"]["properties"]["dash"]["anyOf"] == [
        {"$ref": "#/$defs/LineDash"},
        {"type": "null"},
    ]


def test_each_choice_is_listed_once():
    parts = dw.LineChart.model_json_schema()["$defs"]
    values = parts["LineInterpolation"]["enum"]
    assert values.count("monotone-x") == 1


def test_formats_still_allow_any_text():
    schema = dw.LineChart.model_json_schema(by_alias=False)
    assert {"type": "string"} in schema["properties"]["y_grid_format"]["anyOf"]


def test_values_outside_the_enum_are_listed():
    schema = dw.ScatterPlot.model_json_schema(by_alias=False)
    assert {"enum": ["polynomial-2", "polynomial-3"]} in schema["properties"][
        "regression_method"
    ]["anyOf"]


def test_numbers_a_setting_takes_are_listed_too():
    part = dw.ColumnFormat.model_json_schema(by_alias=False)["properties"]
    choices = part["number_divisor"]["anyOf"]
    assert {"enum": [0, 3, 6, 9, -2, -3, -6, -9, -12]} in choices


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__name__)
def test_every_default_is_one_of_the_choices(model):
    schema, parts = own_schema(model)
    for field, part in schema["properties"].items():
        values, kinds = choices_of(part, parts)
        if "default" in part and values and "string" not in kinds:
            allowed = [None] if "null" in kinds else []
            if isinstance(part["default"], bool) and "boolean" in kinds:
                continue
            assert part["default"] in [*values, *allowed], field


def test_enum_values_the_setting_refuses_are_left_out():
    connector = dw.BarChart.model_json_schema(by_alias=False)["$defs"]["ConnectorLine"]
    assert connector["properties"]["circle_style"]["enum"] == ["solid", "dashed"]


def test_objects_are_not_described_as_any_dictionary():
    lines = dw.LineChart.model_json_schema(by_alias=False)["properties"]["lines"]
    assert lines["items"] == {"$ref": "#/$defs/Line"}


def test_dictionaries_are_still_accepted():
    chart = dw.LineChart(title="x", lines=[{"column": "a", "dash": "style1"}])
    saved = chart.serialize_model()["metadata"]["visualize"]["lines"]
    assert saved["a"]["dash"] == "style1"


def test_unknown_settings_are_refused_as_the_schema_says():
    with pytest.raises(ValidationError, match="no setting"):
        dw.Line(column="a", colour="red")
