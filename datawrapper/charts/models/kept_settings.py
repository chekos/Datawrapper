"""Read saved settings that have to stay as they were written until changed.

Real maps hold some numbers and some yes-or-no settings as text. Rewriting them
would change a saved map that nobody touched, so :class:`KeptSetting` writes a
value only when it means something different from what is saved.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import ClassVar, Self, cast, get_args

from pydantic import BaseModel, ConfigDict

from .colors import FROM_DATAWRAPPER, read_choice, read_number, whole
from .settings import (
    InitData,
    JsonObject,
    JsonValue,
    SettingsReader,
    writable_section,
)


def read_text(reader: SettingsReader, key: str) -> str | None:
    """Read a saved setting that holds text.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The text, or ``None`` when the value is not text.

    Examples:
        >>> read_text(SettingsReader({"a": "x"}), "a")
        'x'
    """
    return reader.get_str(key)


def read_flag(reader: SettingsReader, key: str) -> bool | None:
    """Read a saved yes or no, which some maps hold as text.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        ``True`` or ``False``, or ``None`` when the value is neither.

    Examples:
        >>> read_flag(SettingsReader({"a": "true"}), "a")
        True
    """
    text = reader.get_str(key)
    if text in ("true", "false"):
        return text == "true"
    return reader.get_bool(key)


def read_amount(reader: SettingsReader, key: str) -> int | float | None:
    """Read a saved number, which some maps hold as text.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The number, or ``None`` when there is none.

    Examples:
        >>> read_amount(SettingsReader({"a": "1.9", "b": 2.0}), "a")
        1.9
    """
    number = read_number(reader, key)
    return None if number is None else whole(number)


def read_share(reader: SettingsReader, key: str) -> int | float | None:
    """Read a saved share of a whole, from 0 to 1.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The number, or ``None`` when it is not one from 0 to 1.

    Examples:
        >>> read_share(SettingsReader({"a": "0.5"}), "a")
        0.5
        >>> read_share(SettingsReader({"a": 3}), "a") is None
        True
    """
    number = read_amount(reader, key)
    return number if number is not None and 0 <= number <= 1 else None


def read_length(reader: SettingsReader, key: str) -> int | float | None:
    """Read a saved number that cannot be below zero.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The number, or ``None`` when it is missing or below zero.

    Examples:
        >>> read_length(SettingsReader({"a": -1}), "a") is None
        True
    """
    number = read_amount(reader, key)
    return number if number is not None and number >= 0 else None


def read_one_of(choices: object) -> Callable[[SettingsReader, str], str | None]:
    """Make a reader for a setting with a fixed set of values.

    Args:
        choices: The ``Literal`` type that lists the values.

    Returns:
        A function that reads the value, or ``None`` when it is not one of them.

    Examples:
        >>> from typing import Literal
        >>> read = read_one_of(Literal["a", "b"])
        >>> read(SettingsReader({"k": "a"}), "k")
        'a'
    """

    def read(reader: SettingsReader, key: str) -> str | None:
        """Read the setting.

        Args:
            reader: The settings that hold the value.
            key: The setting's name in Datawrapper's JSON.

        Returns:
            The value, or ``None``.

        Examples:
            >>> from typing import Literal
            >>> read_one_of(Literal["a"])(SettingsReader({}), "k")
        """
        return read_choice(reader, key, get_args(choices))

    return read


@dataclass(frozen=True)
class KeptSetting:
    """Where a setting is saved, and how it is read.

    Attributes:
        read_value: Reads the value from the dictionary that holds it.
        path: The names that lead to it.

    Examples:
        >>> setting = KeptSetting(read_amount, ("labels", "max"))
        >>> setting.read(SettingsReader({"labels": {"max": "3"}}))
        3
    """

    read_value: Callable[[SettingsReader, str], object]
    path: tuple[str, ...]

    def read(self, settings: SettingsReader) -> object:
        """Read the setting.

        Args:
            settings: The dictionary the path starts at, such as ``visualize``.

        Returns:
            The value, or ``None`` when it is missing or cannot be read.

        Examples:
            >>> KeptSetting(read_text, ("x-grid",)).read(SettingsReader({}))
        """
        for name in self.path[:-1]:
            settings = settings.section(name)
        return self.read_value(settings, self.path[-1])

    def write(self, settings: JsonObject, value: JsonValue) -> None:
        """Write the setting, unless what is saved already means the same.

        Args:
            settings: The dictionary the path starts at. It is changed in place.
            value: The value to save.

        Returns:
            None.

        Examples:
            >>> visualize: JsonObject = {"min-label-zoom": "1.9"}
            >>> KeptSetting(read_amount, ("min-label-zoom",)).write(visualize, 1.9)
            >>> visualize
            {'min-label-zoom': '1.9'}
        """
        if self.read(SettingsReader(settings)) != value:
            writable_section(settings, *self.path[:-1])[self.path[-1]] = value


def saved_form(value: object) -> JsonValue:
    """Give a field's value the way Datawrapper saves it.

    Args:
        value: The value of a field.

    Returns:
        A new plain value: a whole number loses a needless ``.0`` and a list is
        copied.

    Examples:
        >>> saved_form([1.0, 2.5])
        [1, 2.5]
    """
    if isinstance(value, float):
        return whole(value)
    if isinstance(value, list | tuple):
        return [saved_form(item) for item in value]
    return cast(JsonValue, value)


class SavedSection(BaseModel):
    """A group of map settings that Datawrapper saves in one dictionary.

    A class built on this one lists where each of its fields is saved in
    ``_SETTINGS``. A field left as ``None`` is not saved. A loaded dictionary
    keeps the settings the class has no field for, and a value that already means
    the same is not rewritten.

    Examples:
        >>> class Search(SavedSection):
        ...     _SETTINGS = {"enabled": KeptSetting(read_flag, ("enabled",))}
        ...     enabled: bool | None = None
        >>> section = {"other": 1}
        >>> Search(enabled=True).write(section)
        >>> section
        {'other': 1, 'enabled': True}
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Where each field is saved, and how it is read
    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {}

    def write(self, section: JsonObject) -> None:
        """Write the settings into the saved dictionary.

        Args:
            section: The saved dictionary. It is changed in place.

        Returns:
            None.

        Examples:
            >>> section: JsonObject = {}
            >>> SavedSection().write(section)
            >>> section
            {}
        """
        for field, setting in self._SETTINGS.items():
            value = getattr(self, field)
            if value is not None:
                setting.write(section, saved_form(value))

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read the saved settings.

        Every field is in the answer, as ``None`` when it is missing or cannot be
        read, so that loading a map fills nothing in.

        Args:
            data: The saved dictionary.

        Returns:
            The values to build the group from.

        Examples:
            >>> SavedSection.deserialize_model({"other": 1})
            {}
        """
        reader = SettingsReader(data)
        return {field: setting.read(reader) for field, setting in cls._SETTINGS.items()}

    @classmethod
    def read(cls, data: JsonObject) -> Self:
        """Build the group from what Datawrapper saved, checking nothing further.

        Args:
            data: The saved dictionary.

        Returns:
            The group of settings.

        Examples:
            >>> SavedSection.read({})
            SavedSection()
        """
        return cls.model_validate(cls.deserialize_model(data), context=FROM_DATAWRAPPER)
