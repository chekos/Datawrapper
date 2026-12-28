"""Read saved settings that have to stay as they were written until changed.

Real maps hold some numbers and some yes-or-no settings as text. Rewriting them
would change a saved map that nobody touched, so :class:`KeptSetting` writes a
value only when it means something different from what is saved.
"""

from collections.abc import Callable
from dataclasses import dataclass

from .colors import read_number, whole
from .settings import JsonObject, JsonValue, SettingsReader, writable_section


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
