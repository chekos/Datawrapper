"""Write the settings lists shown on the chart pages.

This file only turns a Pydantic model into lines of text. It does not import Sphinx,
so its tests run where the documentation tools are not installed. The
``parameter-table`` directive in ``parameter_table.py`` puts the text on a page.
"""

from __future__ import annotations

import inspect
import re
from enum import Enum
from types import UnionType
from typing import Annotated, Any, Literal, Union, get_args, get_origin

from pydantic import BaseModel
from pydantic.fields import FieldInfo

from datawrapper.charts.base import BaseChart


def format_type(annotation: Any) -> str:
    """Write a type hint in words a reader can follow.

    Args:
        annotation: The type hint of a model field.

    Returns:
        The type as text. Choices are joined with "or", ``Literal`` types show their
        values as code, and an enum shows only its name (the Enums page lists its values).

    Example:
        >>> format_type(list[int | float | str] | None)
        'list[int or float or str] or None'
    """
    if annotation is None:
        return ""
    if annotation is type(None):
        return "None"
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Annotated:
        return format_type(args[0])
    if origin is Union or origin is UnionType:
        return " or ".join(format_type(arg) for arg in args)
    if origin is Literal:
        return " or ".join(f"``{format_value(value)}``" for value in args)
    if origin is not None:
        name = getattr(origin, "__name__", str(origin))
        if not args:
            return name
        return f"{name}[{', '.join(format_type(arg) for arg in args)}]"
    return getattr(annotation, "__name__", str(annotation))


def format_value(value: Any) -> str:
    """Write a default value as it would look in code.

    Args:
        value: The default value of a model field.

    Returns:
        The value as text, without any markup. Long text and long lists are cut
        short, and a model shows only its class name.

    Example:
        >>> format_value([])
        '[]'
    """
    if isinstance(value, Enum):
        return f"{type(value).__name__}.{value.name}"
    if isinstance(value, str):
        text = value.replace("\n", "\\n")
        if len(text) > 30:
            text = f"{text[:27]}..."
        return f'"{text}"'
    if isinstance(value, BaseModel):
        return f"{type(value).__name__}()"
    if isinstance(value, (list, tuple)) and len(value) > 3:
        return f"[...{len(value)} items]"
    if isinstance(value, dict):
        return "{...}" if value else "{}"
    return repr(value)


def format_default(field_info: FieldInfo) -> str:
    """Write the default of a field as reStructuredText.

    Args:
        field_info: The Pydantic description of the field.

    Returns:
        ``**Required**`` for a field with no default. Otherwise the default in
        double backticks, so the page shows it as code with straight quotes.

    Example:
        >>> format_default(FieldInfo(default_factory=dict))
        '``{}``'
    """
    if field_info.is_required():
        return "**Required**"
    value = field_info.get_default(call_default_factory=True, validated_data={})
    return f"``{format_value(value)}``"


def choice_notes(enum_cls: type[Enum]) -> dict[str, str]:
    """Read what each choice of an enum does from its docstring.

    Args:
        enum_cls: An enum whose docstring has an ``Attributes:`` section.

    Returns:
        The name of each choice, and the text after it.

    Example:
        >>> from datawrapper import NumberFormat
        >>> choice_notes(NumberFormat)["ABBREVIATED"]
        '1234567.891 becomes 1M'
    """
    text = inspect.cleandoc(enum_cls.__doc__ or "")
    section = re.search(r"^Attributes:\n((?:[ ].*\n?)+)", text, re.M)
    found = re.findall(
        r"^    (\w+): (.+(?:\n     +.+)*)", section[1] if section else "", re.M
    )
    return {name: " ".join(note.split()) for name, note in found}


def split_fields(
    cls: type[BaseModel],
) -> tuple[dict[str, FieldInfo], dict[str, FieldInfo]]:
    """Separate a chart's own settings from those every chart has.

    Args:
        cls: A Pydantic model class.

    Returns:
        Two dictionaries of field name to field. The first holds the settings
        beyond ``BaseChart``, the second those every chart has. For a class that
        is not a chart, all fields are in the first and the second is empty.

    Example:
        >>> from datawrapper.charts import BarChart
        >>> own, shared = split_fields(BarChart)
        >>> "sort_bars" in own, "title" in shared
        (True, True)
    """
    fields = dict(cls.model_fields)
    if cls is BaseChart or not issubclass(cls, BaseChart):
        return fields, {}
    shared = {n: f for n, f in fields.items() if n in BaseChart.model_fields}
    own = {n: f for n, f in fields.items() if n not in shared}
    return own, shared


def table_lines(fields: dict[str, FieldInfo]) -> list[str]:
    """Write a reStructuredText table of settings, sorted by name.

    The type goes under the name, in small text, so the description has room.

    Args:
        fields: Field name to field.

    Returns:
        The lines of a ``list-table``.

    Example:
        >>> print("\\n".join(table_lines({"x": FieldInfo(default=1, annotation=int)})[7:]))
           * - ``x``
        <BLANKLINE>
               .. rst-class:: parameter-type
        <BLANKLINE>
                  int
             -
             - ``1``
        <BLANKLINE>
    """
    lines = [
        ".. list-table::",
        "   :header-rows: 1",
        "   :widths: 35 50 15",
        "",
        "   * - Setting",
        "     - What it does",
        "     - Default",
    ]
    for name, field_info in sorted(fields.items()):
        lines += [
            f"   * - ``{name}``",
            "",
            "       .. rst-class:: parameter-type",
            "",
            f"          {format_type(field_info.annotation)}",
            f"     - {field_info.description or ''}".rstrip(),
            f"     - {format_default(field_info)}",
        ]
    lines.append("")
    return lines
