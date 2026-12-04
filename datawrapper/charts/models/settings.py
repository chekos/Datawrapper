"""A typed way to read the settings dictionaries Datawrapper sends.

Datawrapper saves a chart as nested JSON, and its data is not always what the
library expects: a number where text should be, ``null`` for "not set", a missing
section. :class:`SettingsReader` wraps one dictionary and answers "what is the
text (or true/false, or number, or list) under this key?" in a way the type
checker understands. A value of the wrong kind never raises. The reader hands back
the default instead, so one odd setting cannot stop a whole chart from loading.
"""

from __future__ import annotations

from typing import overload

from pydantic import JsonValue

JsonObject = dict[str, JsonValue]
"""A dictionary of settings as Datawrapper's API sends and receives them.

Every value is something JSON can hold: text, a number, true or false, ``None``,
a list, or another dictionary of the same kind. Reading a key gives back
"any JSON value", so check what it is before using it. :class:`SettingsReader`
does that checking for you.

Use this name in method signatures instead of ``dict[str, Any]``.
"""

InitData = dict[str, object]
"""The starting values a chart class is built from when it is read from Datawrapper.

Field names (``label_alignment``) map to the value for that field. Most values are
plain JSON, but some are already model objects (``transformations`` is a
``Transform``), so the values are typed ``object`` instead of ``JsonValue``.
"""


class SettingsReader:
    """A read-only view of one dictionary of Datawrapper settings.

    The getters never raise. Each one returns the value only when it is the right
    kind, and otherwise returns ``default`` (``None`` unless you pass another).
    A missing key, a ``null`` and a value of the wrong kind all count the same:
    "not usable". Use :meth:`has` when you need to tell a missing key from a
    ``null``.

    The reader does not copy the dictionary, so changing the original changes
    what the reader sees. Do not change what the getters hand back.

    Args:
        data: The dictionary to read. ``None``, or anything that is not a
            dictionary, is read as an empty dictionary.

    Examples:
        >>> visualize = SettingsReader(
        ...     {"rules": True, "base-color": "#ff0000", "sharing": {"enabled": True}}
        ... )
        >>> visualize.get_bool("rules")
        True
        >>> visualize.get_str("base-color")
        '#ff0000'
        >>> visualize.section("sharing").get_bool("enabled")
        True
        >>> visualize.get_str("missing", "left")
        'left'
    """

    def __init__(self, data: JsonValue = None) -> None:
        """Wrap a dictionary of settings.

        Args:
            data: The dictionary to read. ``None``, or anything that is not a
                dictionary, is read as an empty dictionary.

        Examples:
            >>> SettingsReader(None).as_dict()
            {}
            >>> SettingsReader("not a dictionary").as_dict()
            {}
            >>> SettingsReader({"a": 1}).as_dict()
            {'a': 1}
        """
        self._data: JsonObject = data if isinstance(data, dict) else {}

    def has(self, key: str) -> bool:
        """Say whether the key is there, even when its value is ``null``.

        Args:
            key: The setting's name in Datawrapper's JSON.

        Returns:
            ``True`` when the dictionary has the key, whatever its value.

        Examples:
            >>> reader = SettingsReader({"a": None})
            >>> reader.has("a"), reader.has("b")
            (True, False)
        """
        return key in self._data

    def get(self, key: str) -> JsonValue:
        """Give the raw value under a key, with no checking.

        Use this for a value that really can be anything, such as a map the
        library passes through untouched.

        Args:
            key: The setting's name in Datawrapper's JSON.

        Returns:
            The value, or ``None`` when the key is missing.

        Examples:
            >>> SettingsReader({"a": [1, 2]}).get("a")
            [1, 2]
            >>> SettingsReader({}).get("a") is None
            True
        """
        return self._data.get(key)

    @overload
    def get_str(self, key: str, default: None = None) -> str | None: ...

    @overload
    def get_str(self, key: str, default: str) -> str: ...

    def get_str(self, key: str, default: str | None = None) -> str | None:
        """Read text.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not
                text. A number is not text, so ``5`` gives the default.

        Returns:
            The text, or ``default``.

        Examples:
            >>> reader = SettingsReader({"a": "x", "n": 5})
            >>> reader.get_str("a")
            'x'
            >>> reader.get_str("n", "") == ""
            True
            >>> reader.get_str("missing") is None
            True
        """
        value = self._data.get(key)
        return value if isinstance(value, str) else default

    @overload
    def get_bool(self, key: str, default: None = None) -> bool | None: ...

    @overload
    def get_bool(self, key: str, default: bool) -> bool: ...

    def get_bool(self, key: str, default: bool | None = None) -> bool | None:
        """Read a true or false value.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not
                true or false. The text ``"true"`` and the number ``1`` are
                not true or false, so they give the default.

        Returns:
            ``True`` or ``False``, or ``default``.

        Examples:
            >>> reader = SettingsReader({"a": False, "b": "true", "c": 1})
            >>> reader.get_bool("a")
            False
            >>> reader.get_bool("b") is None
            True
            >>> reader.get_bool("c", True)
            True
        """
        value = self._data.get(key)
        return value if isinstance(value, bool) else default

    @overload
    def get_int(self, key: str, default: None = None) -> int | None: ...

    @overload
    def get_int(self, key: str, default: int) -> int: ...

    def get_int(self, key: str, default: int | None = None) -> int | None:
        """Read a whole number.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not a
                whole number. ``True`` and ``False`` are not numbers here, and a
                number with a fraction (``2.5``) or a written-out ``5.0`` is not
                a whole number either.

        Returns:
            The integer, or ``default``.

        Examples:
            >>> reader = SettingsReader({"a": 3, "b": 2.5, "c": True})
            >>> reader.get_int("a")
            3
            >>> reader.get_int("b") is None
            True
            >>> reader.get_int("c", 0)
            0
        """
        value = self._data.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        return default

    @overload
    def get_float(self, key: str, default: None = None) -> float | None: ...

    @overload
    def get_float(self, key: str, default: float) -> float: ...

    def get_float(self, key: str, default: float | None = None) -> float | None:
        """Read a number as a float.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not a
                number. ``True`` and ``False`` are not numbers here.

        Returns:
            The number as a float (a whole number such as ``3`` becomes ``3.0``),
            or ``default``.

        Examples:
            >>> reader = SettingsReader({"a": 3, "b": 2.5, "c": "2.5"})
            >>> reader.get_float("a")
            3.0
            >>> reader.get_float("b")
            2.5
            >>> reader.get_float("c") is None
            True
        """
        value = self._data.get(key)
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
        return default

    @overload
    def get_number(self, key: str, default: None = None) -> int | float | None: ...

    @overload
    def get_number(self, key: str, default: int | float) -> int | float: ...

    def get_number(
        self, key: str, default: int | float | None = None
    ) -> int | float | None:
        """Read a number and keep it as it was sent.

        Use this when a whole number should stay a whole number, so the setting is
        written back unchanged.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not a
                number. ``True`` and ``False`` are not numbers here.

        Returns:
            The number, still an ``int`` or a ``float`` as sent, or ``default``.

        Examples:
            >>> reader = SettingsReader({"a": 3, "b": 2.5, "c": False})
            >>> reader.get_number("a")
            3
            >>> reader.get_number("b")
            2.5
            >>> reader.get_number("c") is None
            True
        """
        value = self._data.get(key)
        if isinstance(value, int | float) and not isinstance(value, bool):
            return value
        return default

    @overload
    def get_list(self, key: str, default: None = None) -> list[JsonValue] | None: ...

    @overload
    def get_list(self, key: str, default: list[JsonValue]) -> list[JsonValue]: ...

    def get_list(
        self, key: str, default: list[JsonValue] | None = None
    ) -> list[JsonValue] | None:
        """Read a list.

        The items are not checked. Narrow each one yourself, or hand the list to
        a serializer that does.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not a
                list.

        Returns:
            The list itself (not a copy), or ``default``.

        Examples:
            >>> reader = SettingsReader({"a": [1, "b"], "n": "not a list"})
            >>> reader.get_list("a")
            [1, 'b']
            >>> reader.get_list("n", []) == []
            True
        """
        value = self._data.get(key)
        return value if isinstance(value, list) else default

    @overload
    def get_dict(self, key: str, default: None = None) -> JsonObject | None: ...

    @overload
    def get_dict(self, key: str, default: JsonObject) -> JsonObject: ...

    def get_dict(
        self, key: str, default: JsonObject | None = None
    ) -> JsonObject | None:
        """Read a nested dictionary as a plain dictionary.

        Use :meth:`section` to read inside the dictionary. Use this when the
        dictionary is a value in its own right, such as a map of colors that is
        handed on as it is.

        Args:
            key: The setting's name in Datawrapper's JSON.
            default: What to return when the value is missing, ``null`` or not a
                dictionary.

        Returns:
            The dictionary itself (not a copy), or ``default``.

        Examples:
            >>> reader = SettingsReader({"map": {"A": "#ff0000"}, "n": 5})
            >>> reader.get_dict("map")
            {'A': '#ff0000'}
            >>> reader.get_dict("n") is None
            True
        """
        value = self._data.get(key)
        return value if isinstance(value, dict) else default

    def get_entries(self, key: str) -> dict[str, JsonObject] | list[JsonObject] | None:
        """Read a setting that holds dictionaries, as a list or as a dictionary.

        Datawrapper stores annotations either as a dictionary keyed by an ID or
        as a plain list. Either way, each entry should be a dictionary.

        Args:
            key: The setting's name in Datawrapper's JSON.

        Returns:
            A new list or dictionary holding only the entries that are
            dictionaries (anything else is left out), or ``None`` when the
            setting is missing, ``null`` or neither a list nor a dictionary.

        Examples:
            >>> reader = SettingsReader(
            ...     {
            ...         "by_id": {"a1": {"text": "Hi"}, "a2": 5},
            ...         "plain": [{"x": 1}, "no"],
            ...     }
            ... )
            >>> reader.get_entries("by_id")
            {'a1': {'text': 'Hi'}}
            >>> reader.get_entries("plain")
            [{'x': 1}]
            >>> reader.get_entries("missing") is None
            True
        """
        value = self._data.get(key)
        if isinstance(value, dict):
            return {k: v for k, v in value.items() if isinstance(v, dict)}
        if isinstance(value, list):
            return [v for v in value if isinstance(v, dict)]
        return None

    def section(self, key: str) -> SettingsReader:
        """Read a nested dictionary of settings.

        Args:
            key: The setting's name in Datawrapper's JSON.

        Returns:
            A reader for the nested dictionary. When the key is missing, ``null``
            or not a dictionary, the reader is empty, so reads inside it give
            their defaults instead of failing.

        Examples:
            >>> reader = SettingsReader({"sharing": {"enabled": True}, "n": 5})
            >>> reader.section("sharing").get_bool("enabled")
            True
            >>> reader.section("missing").as_dict()
            {}
            >>> reader.section("n").as_dict()
            {}
        """
        value = self._data.get(key)
        return SettingsReader(value)

    def as_dict(self) -> JsonObject:
        """Give back the wrapped dictionary.

        Returns:
            The dictionary itself (not a copy), or an empty one.

        Examples:
            >>> SettingsReader({"a": 1}).as_dict()
            {'a': 1}
        """
        return self._data


def drop_none(values: dict[str, object]) -> dict[str, object]:
    """Keep only the entries that have a value.

    Used to build the starting values for a chart from a row of reads. Leaving a
    setting out (instead of passing ``None``) lets the field's own default apply,
    so each default is written down once, on the field.

    Args:
        values: Field names mapped to what was read. ``None`` means "not usable".

    Returns:
        A new dictionary without the ``None`` entries. ``False``, ``0`` and ``""``
        are kept.

    Examples:
        >>> drop_none({"a": 1, "b": None, "c": False, "d": ""})
        {'a': 1, 'c': False, 'd': ''}
    """
    return {key: value for key, value in values.items() if value is not None}


def writable_section(data: JsonObject, *path: str) -> JsonObject:
    """Give the dictionary at the end of a path, making it when it is missing.

    This is the writing side of :meth:`SettingsReader.section`. The dictionary
    that comes back is the real one inside ``data`` (not a copy), so what you
    put in it is saved. A key that is missing, or holds something that is not a
    dictionary, is replaced by a new empty dictionary.

    Args:
        data: The dictionary to start from, such as a serialized chart.
        *path: The keys to follow, such as ``"metadata", "visualize"``.

    Returns:
        The dictionary at the end of the path.

    Examples:
        >>> chart = {"metadata": {"visualize": {"rules": True}}}
        >>> writable_section(chart, "metadata", "visualize")["thick"] = False
        >>> chart
        {'metadata': {'visualize': {'rules': True, 'thick': False}}}
        >>> writable_section(chart, "metadata", "axes")
        {}
        >>> "axes" in chart["metadata"]
        True
    """
    current = data
    for key in path:
        child = current.get(key)
        if not isinstance(child, dict):
            child = JsonObject()
            current[key] = child
        current = child
    return current
