"""Make a model's JSON Schema say exactly what the model accepts.

Many settings are typed as "one of these choices, or text", because text is how
Datawrapper saves a choice. A validator then refuses any other text. Pydantic cannot
see that, so its schema says that any text will do. AI tools read these schemas, so
the functions here take out what the model would refuse.
"""

from collections.abc import Iterable

from pydantic import BaseModel, ValidationError
from pydantic.annotated_handlers import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue

#: Values no list of choices has. If a setting takes one, it takes any of its kind.
_NOT_A_CHOICE: dict[str, object] = {"string": "not-a-choice", "integer": -987654321}


def refuses(model: type[BaseModel], field: str, value: object) -> bool:
    """Tell whether a model refuses a value for one of its settings.

    Args:
        model: The class the setting belongs to.
        field: The Python name of the setting.
        value: The value to try.

    Returns:
        Whether the model reports an error for that setting.

    Examples:
        >>> from datawrapper.charts import Line
        >>> refuses(Line, "dash", "style9"), refuses(Line, "dash", "style1")
        (True, False)
    """
    name = model.model_fields[field].alias or field
    try:
        model.model_validate({name: value})
    except ValidationError as error:
        return any(e["loc"][:1] in ((name,), (field,)) for e in error.errors())
    return False


def extra_choices(model: type[BaseModel], field: str) -> list[object]:
    """List the values a setting takes besides those of its enum.

    They are the ``extra`` values given to ``choice_validator``.

    Args:
        model: The class the setting belongs to.
        field: The Python name of the setting.

    Returns:
        The values, or an empty list.

    Examples:
        >>> from datawrapper.charts import ScatterPlot
        >>> extra_choices(ScatterPlot, "regression_method")
        ['polynomial-2', 'polynomial-3']
    """
    found: list[object] = []
    for validator in model.__pydantic_decorators__.field_validators.values():
        if field in validator.info.fields:
            found += getattr(validator.func, "extra_choices", ())
    return found


def _is_open_object(part: JsonSchemaValue) -> bool:
    """Tell whether part of a schema describes a dictionary that can hold anything.

    Args:
        part: One of a setting's alternatives.

    Returns:
        Whether it allows any key with any value.

    Examples:
        >>> _is_open_object({"type": "object", "additionalProperties": True})
        True
        >>> _is_open_object(
        ...     {"type": "object", "additionalProperties": {"type": "string"}}
        ... )
        False
    """
    values = part.get("additionalProperties", True)
    if part.get("type") != "object" or "properties" in part:
        return False
    if isinstance(values, dict) and "$ref" in values:
        return "JsonValue" in str(values["$ref"])
    return bool(values is True or values == {})


def _drop_open_objects(part: object) -> None:
    """Take out "or any dictionary" wherever a model is listed beside it.

    The dictionary has to have the model's own settings, so the model describes it.

    Args:
        part: A piece of a schema. It is changed in place.

    Returns:
        None.

    Examples:
        >>> items = {"anyOf": [{"$ref": "#/$defs/Line"}, {"type": "object"}]}
        >>> _drop_open_objects({"type": "array", "items": items})
        >>> items
        {'$ref': '#/$defs/Line'}
    """
    if isinstance(part, list):
        for item in part:
            _drop_open_objects(item)
    if not isinstance(part, dict):
        return
    choices = part.get("anyOf", [])
    if any("$ref" in choice for choice in choices):
        kept = [choice for choice in choices if not _is_open_object(choice)]
        _set_choices(part, kept)
    for item in list(part.values()):
        _drop_open_objects(item)


def _set_choices(part: JsonSchemaValue, choices: list[JsonSchemaValue]) -> None:
    """Write a setting's alternatives, without a list when there is only one.

    Args:
        part: The setting's schema. It is changed in place.
        choices: The alternatives.

    Returns:
        None.

    Examples:
        >>> part = {"anyOf": [], "default": 1}
        >>> _set_choices(part, [{"type": "integer"}])
        >>> part
        {'default': 1, 'type': 'integer'}
    """
    part.pop("anyOf", None)
    if len(choices) == 1:
        part.update(choices[0])
    else:
        part["anyOf"] = choices


def _narrow_choices(
    model: type[BaseModel],
    field: str,
    part: JsonSchemaValue,
    handler: GetJsonSchemaHandler,
) -> None:
    """Take "or any text" out of a setting that only takes listed values.

    Args:
        model: The class the setting belongs to.
        field: The Python name of the setting.
        part: The setting's schema. It is changed in place.
        handler: Pydantic's helper, which looks up the enum a schema points to.

    Returns:
        None.

    Examples:
        >>> from datawrapper.charts import Line
        >>> schema = Line.model_json_schema()["properties"]["dash"]
        >>> schema["anyOf"]
        [{'$ref': '#/$defs/LineDash'}, {'type': 'null'}]
    """
    choices: list[JsonSchemaValue] = part.get("anyOf", [])
    enums = {
        index: handler.resolve_ref_schema(choice)
        for index, choice in enumerate(choices)
        if "$ref" in choice and "enum" in handler.resolve_ref_schema(choice)
    }
    if not enums:
        return
    kept: list[JsonSchemaValue] = []
    for index, choice in enumerate(choices):
        kind = choice.get("type")
        if index in enums:
            enum = enums[index]
            # Two names for one choice, as in LineInterpolation, list it twice.
            enum["enum"] = list(dict.fromkeys(enum["enum"]))
            taken = [v for v in enum["enum"] if not refuses(model, field, v)]
            kept.append(choice if taken == enum["enum"] else {"enum": taken})
        elif kind not in _NOT_A_CHOICE or not refuses(
            model, field, _NOT_A_CHOICE[kind]
        ):
            kept.append(choice)
    extra = extra_choices(model, field)
    if extra and {"type": "string"} not in kept:
        kept.append({"enum": extra})
    _set_choices(part, kept)


def make_exact(
    model: type[BaseModel],
    schema: JsonSchemaValue,
    handler: GetJsonSchemaHandler,
    models_or_dictionaries: Iterable[str],
) -> JsonSchemaValue:
    """Make the schema of a model that refuses unknown settings exact.

    Args:
        model: The class the schema describes.
        schema: What pydantic wrote. It is changed in place.
        handler: Pydantic's helper, which looks up what a schema points to.
        models_or_dictionaries: The Python names of the settings that take either an
            object or a dictionary with the object's settings.

    Returns:
        The same schema.

    Examples:
        >>> from datawrapper.charts import Line
        >>> Line.model_json_schema()["additionalProperties"]
        False
    """
    described = handler.resolve_ref_schema(schema)
    if "properties" not in described:
        return schema
    described["additionalProperties"] = False
    objects = set(models_or_dictionaries)
    for field, info in model.model_fields.items():
        for name in {field, info.alias} & described["properties"].keys():
            part = described["properties"][name]
            _narrow_choices(model, field, part, handler)
            if field in objects:
                _drop_open_objects(part)
    return schema
