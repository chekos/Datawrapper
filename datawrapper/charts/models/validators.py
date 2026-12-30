"""Shared checks that reject bad values when a chart is built.

Each function here builds a pydantic field validator. A chart class assigns the
result to a class attribute, for example::

    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay)

Every check reports the name of the field it was applied to, so the error
tells the user which setting was wrong.
"""

from collections.abc import Callable, Sequence
from enum import Enum
from typing import cast

from pydantic import ValidationInfo, field_validator


def check_choice(
    name: str,
    value: object,
    enum: type[Enum],
    extra: Sequence[str] = (),
    allow_bool: bool = False,
) -> object:
    """Check that a text value is one of the values of an enum.

    Values that are not text (enum members, ``None``, and booleans when
    ``allow_bool`` is true) pass through untouched.

    Args:
        name: The field name, used in the error message.
        value: The value to check.
        enum: The enum whose values are the allowed text.
        extra: More allowed text that the enum does not list.
        allow_bool: Whether ``True`` and ``False`` are allowed.

    Returns:
        The value, unchanged.

    Raises:
        ValueError: If the value is text that is not allowed.

    Examples:
        >>> from datawrapper.charts import GridDisplay
        >>> check_choice("x_grid", "ticks", GridDisplay)
        'ticks'
        >>> check_choice("x_grid", GridDisplay.ON, GridDisplay) is GridDisplay.ON
        True
        >>> check_choice("x_grid", True, GridDisplay, allow_bool=True)
        True
        >>> check_choice("x_grid", "sideways", GridDisplay)
        Traceback (most recent call last):
        ...
        ValueError: Invalid x_grid: sideways. Must be one of ['off', 'on', 'ticks', 'lines']
    """
    if isinstance(value, bool) and allow_bool:
        return value
    if isinstance(value, str):
        valid = [member.value for member in enum] + list(extra)
        if value not in valid:
            raise ValueError(f"Invalid {name}: {value}. Must be one of {valid}")
    return value


def check_number_range(
    name: str,
    value: float,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    """Check that a number is not below a minimum or above a maximum.

    Args:
        name: The field name, used in the error message.
        value: The number to check.
        minimum: The lowest allowed value, or ``None`` for no lower limit.
        maximum: The highest allowed value, or ``None`` for no upper limit.

    Returns:
        The value, unchanged.

    Raises:
        ValueError: If the number is outside the allowed range.

    Examples:
        >>> check_number_range("opacity", 0.5, 0, 1)
        0.5
        >>> check_number_range("bar_padding", 0, minimum=0)
        0
        >>> check_number_range("opacity", 5, 0, 1)
        Traceback (most recent call last):
        ...
        ValueError: Invalid opacity: 5. Must be between 0 and 1 (inclusive)
        >>> check_number_range("bar_padding", -5, minimum=0)
        Traceback (most recent call last):
        ...
        ValueError: Invalid bar_padding: -5. Must be at least 0
    """
    too_low = minimum is not None and value < minimum
    too_high = maximum is not None and value > maximum
    if too_low or too_high:
        if minimum is not None and maximum is not None:
            rule = f"between {minimum:g} and {maximum:g} (inclusive)"
        elif minimum is not None:
            rule = f"at least {minimum:g}"
        else:
            rule = f"at most {maximum:g}"
        raise ValueError(f"Invalid {name}: {value}. Must be {rule}")
    return value


def check_pair(name: str, value: Sequence[object] | None) -> Sequence[object] | None:
    """Check that a range has exactly two values (a minimum and a maximum).

    An empty or missing range is allowed, since it means "no custom range".

    Args:
        name: The field name, used in the error message.
        value: The list or tuple to check, or ``None``.

    Returns:
        The value, unchanged.

    Raises:
        ValueError: If the range has values but not exactly two.

    Examples:
        >>> check_pair("custom_range", [0, 100])
        [0, 100]
        >>> check_pair("custom_range", ("", ""))
        ('', '')
        >>> check_pair("custom_range", [1, 2, 3])
        Traceback (most recent call last):
        ...
        ValueError: Invalid custom_range: [1, 2, 3]. Must have exactly two values (a minimum and a maximum)
    """
    if value is not None and len(value) not in (0, 2):
        raise ValueError(
            f"Invalid {name}: {list(value)}. "
            "Must have exactly two values (a minimum and a maximum)"
        )
    return value


def choice_validator(
    *fields: str,
    enum: type[Enum],
    extra: Sequence[str] = (),
    allow_bool: bool = False,
) -> Callable[..., object]:
    """Build a field validator that accepts only the values of an enum.

    Args:
        *fields: The names of the fields to check.
        enum: The enum whose values are the allowed text.
        extra: More allowed text that the enum does not list.
        allow_bool: Whether ``True`` and ``False`` are allowed.

    Returns:
        A pydantic field validator to assign to a class attribute.

    Examples:
        >>> from pydantic import BaseModel
        >>> from datawrapper.charts import GridDisplay
        >>> class Demo(BaseModel):
        ...     grid: str = "on"
        ...     _check = choice_validator("grid", enum=GridDisplay)
        >>> Demo(grid="ticks").grid
        'ticks'
        >>> try:
        ...     Demo(grid="sideways")
        ... except ValueError as error:
        ...     print("rejected:", "Invalid grid: sideways" in str(error))
        rejected: True
    """

    def _validate(_cls: type, value: object, info: ValidationInfo) -> object:
        return check_choice(str(info.field_name), value, enum, extra, allow_bool)

    # The JSON Schema lists these next to the enum's own values.
    vars(_validate)["extra_choices"] = tuple(extra)
    return field_validator(*fields)(
        cast("Callable[..., object]", classmethod(_validate))
    )


def range_validator(
    *fields: str, minimum: float | None = None, maximum: float | None = None
) -> Callable[..., object]:
    """Build a field validator that limits a number to a range.

    Args:
        *fields: The names of the fields to check.
        minimum: The lowest allowed value, or ``None`` for no lower limit.
        maximum: The highest allowed value, or ``None`` for no upper limit.

    Returns:
        A pydantic field validator to assign to a class attribute.

    Examples:
        >>> from pydantic import BaseModel
        >>> class Demo(BaseModel):
        ...     opacity: float = 1
        ...     _check = range_validator("opacity", minimum=0, maximum=1)
        >>> Demo(opacity=0.5).opacity
        0.5
        >>> try:
        ...     Demo(opacity=5)
        ... except ValueError as error:
        ...     print("rejected:", "Invalid opacity: 5" in str(error))
        rejected: True
    """

    @field_validator(*fields)
    @classmethod
    def _validate(_cls: type, value: float, info: ValidationInfo) -> float:
        return check_number_range(str(info.field_name), value, minimum, maximum)

    return _validate


def pair_validator(*fields: str) -> Callable[..., object]:
    """Build a field validator that requires a range to have two values.

    Args:
        *fields: The names of the fields to check.

    Returns:
        A pydantic field validator to assign to a class attribute.

    Examples:
        >>> from pydantic import BaseModel
        >>> class Demo(BaseModel):
        ...     span: list = ["", ""]
        ...     _check = pair_validator("span")
        >>> Demo(span=[0, 10]).span
        [0, 10]
        >>> try:
        ...     Demo(span=[1, 2, 3])
        ... except ValueError as error:
        ...     print("rejected:", "exactly two values" in str(error))
        rejected: True
    """

    @field_validator(*fields)
    @classmethod
    def _validate(
        _cls: type, value: Sequence[object] | None, info: ValidationInfo
    ) -> Sequence[object] | None:
        return check_pair(str(info.field_name), value)

    return _validate
