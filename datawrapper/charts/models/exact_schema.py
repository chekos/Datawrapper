"""Make a model's JSON Schema say exactly what the model accepts.

Many settings are typed as "one of these choices, or text", because text is how
Datawrapper saves a choice. A validator then refuses any other text. Pydantic cannot
see that, so its schema says that any text will do. AI tools read these schemas, so
:class:`ExactSchema` takes out what the model would refuse.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import ClassVar

from pydantic import BaseModel, ValidationError
from pydantic.annotated_handlers import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue


@dataclass(frozen=True)
class ExactSchema:
    """Tightens the JSON Schema of one model.

    It asks the model what it refuses, so there is no second list to keep up to date.

    Attributes:
        model: The class the schema describes.

    Examples:
        >>> from datawrapper.charts import Line
        >>> Line.model_json_schema()["properties"]["dash"]["anyOf"]
        [{'$ref': '#/$defs/LineDash'}, {'type': 'null'}]
    """

    model: type[BaseModel]

    #: Values no list of choices has. If a setting takes one, it takes any of its kind.
    NOT_A_CHOICE: ClassVar[dict[str, object]] = {
        "string": "not-a-choice",
        "integer": -987654321,
    }

    def tighten(
        self,
        schema: JsonSchemaValue,
        handler: GetJsonSchemaHandler,
        object_settings: Iterable[str],
    ) -> JsonSchemaValue:
        """Take out of the schema everything the model would refuse.

        Args:
            schema: What pydantic wrote. It is changed in place.
            handler: Pydantic's helper, which looks up what a schema points to.
            object_settings: The Python names of the settings that take either an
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
        objects = set(object_settings)
        for field, info in self.model.model_fields.items():
            for name in {field, info.alias} & described["properties"].keys():
                part = described["properties"][name]
                self._narrow_choices(field, part, handler)
                if field in objects:
                    self._drop_open_objects(part)
        return schema

    def refuses(self, field: str, value: object) -> bool:
        """Tell whether the model refuses a value for one of its settings.

        Args:
            field: The Python name of the setting.
            value: The value to try.

        Returns:
            Whether the model reports an error for that setting.

        Examples:
            >>> from datawrapper.charts import Line
            >>> line = ExactSchema(Line)
            >>> line.refuses("dash", "style9"), line.refuses("dash", "style1")
            (True, False)
        """
        name = self.model.model_fields[field].alias or field
        try:
            self.model.model_validate({name: value})
        except ValidationError as error:
            return any(e["loc"][:1] in ((name,), (field,)) for e in error.errors())
        return False

    def _extra_choices(self, field: str) -> list[object]:
        """List the values a setting takes besides those of its enum.

        They are the ``extra`` values given to ``choice_validator``.

        Args:
            field: The Python name of the setting.

        Returns:
            The values, or an empty list.

        Examples:
            >>> from datawrapper.charts import ScatterPlot
            >>> ExactSchema(ScatterPlot)._extra_choices("regression_method")
            ['polynomial-2', 'polynomial-3']
        """
        found: list[object] = []
        for validator in self.model.__pydantic_decorators__.field_validators.values():
            if field in validator.info.fields:
                found += getattr(validator.func, "extra_choices", ())
        return found

    def _narrow_choices(
        self, field: str, part: JsonSchemaValue, handler: GetJsonSchemaHandler
    ) -> None:
        """Take "or any text" out of a setting that only takes listed values.

        Args:
            field: The Python name of the setting.
            part: The setting's schema. It is changed in place.
            handler: Pydantic's helper, which looks up the enum a schema points to.

        Returns:
            None.

        Examples:
            >>> from datawrapper.charts import ConnectorLine
            >>> schema = ConnectorLine.model_json_schema(by_alias=False)
            >>> schema["properties"]["circle_style"]["enum"]
            ['solid', 'dashed']
        """
        choices: list[JsonSchemaValue] = part.get("anyOf", [])
        kept: list[JsonSchemaValue] = []
        listed: list[object] = []
        refused_kinds: set[object] = set()
        for choice in choices:
            target = handler.resolve_ref_schema(choice)
            kind = choice.get("type")
            if "$ref" in choice and "enum" in target:
                # Two names for one choice, as in LineInterpolation, list it twice.
                target["enum"] = list(dict.fromkeys(target["enum"]))
                taken = [v for v in target["enum"] if not self.refuses(field, v)]
                listed += taken
                kept.append(choice if taken == target["enum"] else {"enum": taken})
            elif kind not in self.NOT_A_CHOICE or not self.refuses(
                field, self.NOT_A_CHOICE[kind]
            ):
                kept.append(choice)
            else:
                refused_kinds.add(kind)
        if not listed:
            return
        if "integer" in refused_kinds:
            numbers = self._as_numbers(field, listed)
            if numbers:
                kept.append({"enum": numbers})
        extra = self._extra_choices(field)
        if extra and {"type": "string"} not in kept:
            kept.append({"enum": extra})
        self._set_choices(part, kept)

    def _as_numbers(self, field: str, values: Iterable[object]) -> list[int]:
        """List the choices a setting also takes as numbers instead of text.

        Args:
            field: The Python name of the setting.
            values: The choices as text.

        Returns:
            The whole numbers the setting accepts, in the same order.

        Examples:
            >>> from datawrapper.charts import ColumnFormat
            >>> ExactSchema(ColumnFormat)._as_numbers(
            ...     "number_divisor", ["auto", "3", "-2"]
            ... )
            [3, -2]
        """
        texts = [str(value) for value in values]
        numbers = [int(text) for text in texts if text.lstrip("-").isdigit()]
        return [number for number in numbers if not self.refuses(field, number)]

    @classmethod
    def _drop_open_objects(cls, part: object) -> None:
        """Take out "or any dictionary" wherever a model is listed beside it.

        The dictionary has to have the model's own settings, so the model describes it.

        Args:
            part: A piece of a schema. It is changed in place.

        Returns:
            None.

        Examples:
            >>> items = {"anyOf": [{"$ref": "#/$defs/Line"}, {"type": "object"}]}
            >>> ExactSchema._drop_open_objects({"type": "array", "items": items})
            >>> items
            {'$ref': '#/$defs/Line'}
        """
        if isinstance(part, list):
            for item in part:
                cls._drop_open_objects(item)
        if not isinstance(part, dict):
            return
        choices = part.get("anyOf", [])
        if any("$ref" in choice for choice in choices):
            kept = [choice for choice in choices if not cls._is_open_object(choice)]
            cls._set_choices(part, kept)
        for item in list(part.values()):
            cls._drop_open_objects(item)

    @staticmethod
    def _is_open_object(part: JsonSchemaValue) -> bool:
        """Tell whether part of a schema is a dictionary that can hold anything.

        Args:
            part: One of a setting's alternatives.

        Returns:
            Whether it allows any key with any value.

        Examples:
            >>> ExactSchema._is_open_object({"type": "object"})
            True
            >>> values = {"type": "string"}
            >>> ExactSchema._is_open_object(
            ...     {"type": "object", "additionalProperties": values}
            ... )
            False
        """
        values = part.get("additionalProperties", True)
        if part.get("type") != "object" or "properties" in part:
            return False
        if isinstance(values, dict) and "$ref" in values:
            return "JsonValue" in str(values["$ref"])
        return bool(values is True or values == {})

    @staticmethod
    def _set_choices(part: JsonSchemaValue, choices: list[JsonSchemaValue]) -> None:
        """Write a setting's alternatives, without a list when there is only one.

        Args:
            part: The setting's schema. It is changed in place.
            choices: The alternatives.

        Returns:
            None.

        Examples:
            >>> part = {"anyOf": [], "default": 1}
            >>> ExactSchema._set_choices(part, [{"type": "integer"}])
            >>> part
            {'default': 1, 'type': 'integer'}
        """
        part.pop("anyOf", None)
        if len(choices) == 1:
            part.update(choices[0])
        else:
            part["anyOf"] = choices
