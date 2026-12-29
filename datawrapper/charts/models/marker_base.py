"""The parts every locator map marker is built from.

A locator map saves its markers as a JSON list, one object per marker. A marker
that was read from Datawrapper keeps the object it was read from. Saving writes
that object back as it was, changed only where a field was changed, so settings
the library has no field for, old forms and numbers saved as text all survive.
"""

from collections.abc import Callable
from copy import deepcopy
from typing import Any, ClassVar, Literal, Self, cast

from pydantic import ConfigDict, Field, PrivateAttr

from datawrapper.charts.models.known_settings import KnownSettings

from .kept_settings import (
    KeptSetting,
    read_amount,
    read_flag,
    read_object,
    read_text,
    saved_form,
)
from .settings import JsonObject, JsonValue, SettingsReader, writable_section

#: A place as Datawrapper saves it: longitude first, then latitude
Position = tuple[float, float]


def plain_values(value: object) -> object:
    """Turn tuples and numpy values into the plain lists and numbers JSON has.

    Args:
        value: A number, a list, a dictionary or a numpy value.

    Returns:
        The same content with tuples and arrays as lists and numpy numbers as
        plain numbers.

    Examples:
        >>> plain_values({"coordinates": ((1, 2), (3, 4))})
        {'coordinates': [[1, 2], [3, 4]]}
    """
    if isinstance(value, dict):
        return {key: plain_values(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [plain_values(item) for item in value]
    # numpy arrays and numbers, without importing numpy
    to_list = getattr(value, "tolist", None)
    return value if to_list is None else plain_values(to_list())


def check_position(position: object) -> Position:
    """Check a place on a line, arrow or area, given as longitude and latitude.

    A shape that crosses 180 degrees keeps counting past it: from Hong Kong at 114
    to a place in the Pacific at 200, which is also -160.

    Args:
        position: Two numbers, longitude first.

    Returns:
        The two numbers.

    Raises:
        ValueError: If there are not two numbers or one is out of range.

    Examples:
        >>> check_position([-73.98, 40.77])
        (-73.98, 40.77)
    """
    position = plain_values(position)
    if (
        not isinstance(position, list)
        or len(position) < 2
        or not all(isinstance(number, int | float) for number in position[:2])
    ):
        raise ValueError(f"A place is [longitude, latitude], not {position!r}.")
    longitude, latitude = position[0], position[1]
    if not -360 <= longitude <= 360:
        raise ValueError(
            "A longitude is from -180 to 180, or up to 360 for a shape that crosses "
            f"180 degrees, not {longitude}."
        )
    check_latitude(latitude)
    return cast("Position", (longitude, latitude))


def check_longitude(value: float | None) -> float | None:
    """Check that a longitude is one.

    Args:
        value: Degrees east of Greenwich, or ``None``.

    Returns:
        The value.

    Raises:
        ValueError: If it is not from -180 to 180.

    Examples:
        >>> check_longitude(10.7)
        10.7
    """
    if value is not None and not -180 <= value <= 180:
        raise ValueError(f"A longitude is from -180 to 180, not {value}.")
    return value


def check_latitude(value: float | None) -> float | None:
    """Check that a latitude is one.

    Args:
        value: Degrees north of the equator, or ``None``.

    Returns:
        The value.

    Raises:
        ValueError: If it is not from -90 to 90. Swapped longitude and latitude
            often show up here.

    Examples:
        >>> check_latitude(59.9)
        59.9
    """
    if value is not None and not -90 <= value <= 90:
        raise ValueError(
            f"A latitude is from -90 to 90, not {value}. "
            "Are longitude and latitude the right way round?"
        )
    return value


def read_scalar(reader: SettingsReader, key: str) -> str | float | None:
    """Read a setting that some maps save as text and others as a number.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The text or number as saved, or ``None`` when it is neither.

    Examples:
        >>> read_scalar(SettingsReader({"a": "2px"}), "a")
        '2px'
    """
    value = reader.get(key)
    if isinstance(value, bool) or not isinstance(value, str | int | float):
        return None
    return value


def read_json(reader: SettingsReader, key: str) -> JsonValue:
    """Read any saved value as it is.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        A copy of the value.

    Examples:
        >>> read_json(SettingsReader({"a": [1]}), "a")
        [1]
    """
    return deepcopy(reader.get(key))


def read_viewport(reader: SettingsReader, key: str) -> str | bool | None:
    """Read the screens a marker is shown on.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        ``False``, ``"desktop"``, ``"mobile"`` or ``None``.

    Examples:
        >>> read_viewport(SettingsReader({"v": False}), "v")
        False
    """
    value = reader.get(key)
    if value is False:
        return False
    if value in ("desktop", "mobile"):
        return str(value)
    return None


def setting(read: Callable[[SettingsReader, str], object], *path: str) -> KeptSetting:
    """Say where a field is saved and how it is read.

    Args:
        read: Reads the value from the dictionary that holds it.
        *path: The names that lead to it.

    Returns:
        The description of the setting.

    Examples:
        >>> setting(read_text, "title").path
        ('title',)
    """
    return KeptSetting(read, path)


class MarkerPart(KnownSettings):
    """A dictionary in the marker file, with a field for each of its settings.

    A class built on this lists where its fields are saved in ``_SETTINGS`` and
    the fields that are dictionaries of their own in ``_PARTS``. A field left as
    ``None`` is not saved. Taking a value away from something read from
    Datawrapper removes it.

    Examples:
        >>> part = MarkerTooltip.read_json({"text": "Hi", "extra": 1})
        >>> part.enabled = True
        >>> part.to_json()
        {'text': 'Hi', 'extra': 1, 'enabled': True}
    """

    model_config = ConfigDict(
        validate_assignment=True, extra="forbid", allow_inf_nan=False
    )

    #: Where each field is saved, and how it is read
    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {}

    #: Fields that are dictionaries of their own:
    #: the class, and its name
    _PARTS: ClassVar[dict[str, tuple[type["MarkerPart"], str]]] = {}

    #: The dictionary this was read from, when it came from Datawrapper
    _saved: JsonObject | None = PrivateAttr(default=None)

    def __setattr__(self, name: str, value: object) -> None:
        """Change a field, keeping the old value when the new one is refused.

        Pydantic keeps a value that a check of the whole object turns down, so
        the old values are put back.

        Args:
            name: The field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the value is not one the field takes.

        Examples:
            >>> tooltip = MarkerTooltip(text="Hi")
            >>> tooltip.text = "Bye"
            >>> tooltip.text
            'Bye'
        """
        if name.startswith("_"):
            super().__setattr__(name, value)
            return
        before = dict(self.__dict__)
        fields_set = set(self.__pydantic_fields_set__)
        try:
            super().__setattr__(name, value)
        except ValueError:
            self.__dict__.clear()
            self.__dict__.update(before)
            self.__pydantic_fields_set__.clear()
            self.__pydantic_fields_set__.update(fields_set)
            raise

    @classmethod
    def read_json(cls, data: JsonObject) -> Self:
        """Build from what Datawrapper saved, without checking or filling in.

        Args:
            data: The saved dictionary.

        Returns:
            The object, which writes ``data`` back until a field is changed.

        Examples:
            >>> MarkerTooltip.read_json({"enabled": "true"}).enabled
            True
        """
        part = cls.model_construct(**cast("dict[str, Any]", cls._read_values(data)))
        part._saved = deepcopy(data)
        return part

    @classmethod
    def _read_values(cls, data: JsonObject) -> dict[str, object]:
        """Read the value of each field.

        Args:
            data: The saved dictionary.

        Returns:
            Field name to value, ``None`` when missing or unreadable.

        Examples:
            >>> MarkerTooltip._read_values({})
            {'enabled': None, 'text': None}
        """
        reader = SettingsReader(data)
        values = {name: item.read(reader) for name, item in cls._SETTINGS.items()}
        for name, (part_class, key) in cls._PARTS.items():
            inner = data.get(key)
            values[name] = (
                part_class.read_json(inner) if isinstance(inner, dict) else None
            )
        return values

    def _new_json(self) -> JsonObject:
        """Start the dictionary of something that was not read from Datawrapper.

        Returns:
            The names that are always written.

        Examples:
            >>> MarkerTooltip()._new_json()
            {}
        """
        return {}

    def to_json(self) -> JsonObject:
        """Give the dictionary to save.

        Returns:
            What was read, with the changed fields written into it.

        Examples:
            >>> MarkerTooltip(text="Hello").to_json()
            {'text': 'Hello'}
        """
        saved = self._saved
        out = deepcopy(saved) if saved is not None else self._new_json()
        for name, item in self._SETTINGS.items():
            value = getattr(self, name)
            if value is not None:
                item.write(out, deepcopy(saved_form(value)))
            elif saved is not None and item.read(SettingsReader(out)) is not None:
                parents = out
                if item.path[:-1]:
                    parents = writable_section(out, *item.path[:-1])
                parents.pop(item.path[-1], None)
        for name, (_, key) in self._PARTS.items():
            part = getattr(self, name)
            if part is not None:
                out[key] = part.to_json()
            elif saved is not None and isinstance(saved.get(key), dict):
                out.pop(key, None)
        self._finish(out)
        return out

    def _finish(self, out: JsonObject) -> None:
        """Add to the dictionary what the fields cannot say on their own.

        Args:
            out: The dictionary about to be saved. It is changed in place.

        Returns:
            None.

        Examples:
            >>> MarkerTooltip()._finish({})
        """


class MarkerTooltip(MarkerPart):
    """The box of text that shows when a reader points at a marker.

    Examples:
        >>> MarkerTooltip(enabled=True, text="<b>City hall</b>").to_json()
        {'enabled': True, 'text': '<b>City hall</b>'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "text": setting(read_text, "text"),
    }

    #: Whether the tooltip shows
    enabled: bool | None = Field(default=None, description="Whether the tooltip shows")
    #: The text, which Datawrapper draws as HTML
    text: str | None = Field(
        default=None, description="The text, which Datawrapper draws as HTML"
    )


class MarkerVisibility(MarkerPart):
    """When a marker is shown.

    Examples:
        >>> MarkerVisibility(enabled=True, viewport="mobile").to_json()
        {'enabled': True, 'viewport': 'mobile'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "viewport": setting(read_viewport, "viewport"),
        "mobile": setting(read_flag, "mobile"),
        "desktop": setting(read_flag, "desktop"),
    }

    #: Whether the marker is drawn at all
    enabled: bool | None = Field(
        default=None, description="Whether the marker is drawn at all"
    )
    #: ``False`` for every screen, or only ``"desktop"`` or ``"mobile"``
    viewport: Literal[False, "desktop", "mobile"] | None = Field(
        default=None,
        description="Which screens show the marker: desktop, mobile, or False for all of them",
    )
    #: The older way to show or hide on phones
    mobile: bool | None = Field(
        default=None, description="The older way to show or hide on phones"
    )
    #: The older way to show or hide on wide screens
    desktop: bool | None = Field(
        default=None, description="The older way to show or hide on wide screens"
    )


class Marker(MarkerPart):
    """One entry of a locator map's marker list.

    Every kind of marker has these settings. ``type``, ``id``, ``title`` and
    ``visibility.enabled`` are always written for a new marker.
    """

    #: The name Datawrapper gives this kind of marker
    KIND: ClassVar[str] = ""

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "id": setting(read_text, "id"),
        "title": setting(read_text, "title"),
        "locked": setting(read_flag, "locked"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        "visibility": (MarkerVisibility, "visibility"),
    }

    #: A name no other marker has. One is made up when the map is saved.
    id: str | None = Field(
        default=None,
        description="A name no other marker has. One is made up when the map is saved",
    )
    #: The marker's name, and for a point the label on the map (HTML allowed)
    title: str | None = Field(
        default=None,
        description="The marker's name, and for a point the label on the map (HTML allowed)",
    )
    #: Whether the marker is locked in Datawrapper's editor
    locked: bool | None = Field(
        default=None, description="Whether the marker is locked in Datawrapper's editor"
    )
    #: When the marker is shown
    visibility: MarkerVisibility | None = Field(
        default=None, description="When the marker is shown"
    )

    @property
    def type(self) -> str:
        """The kind of marker, as Datawrapper names it."""
        return self.KIND

    @property
    def is_new(self) -> bool:
        """Whether this marker was made here rather than read from Datawrapper."""
        return self._saved is None

    @property
    def needs_name(self) -> bool:
        """Whether an ``id`` has to be made up when the map is saved.

        That is a new marker without one, or a loaded marker whose ``id`` was
        set to ``None``. A marker that was saved without one is left alone.
        """
        if self.id is not None:
            return False
        return self._saved is None or isinstance(self._saved.get("id"), str)

    def positions(self) -> list[Position]:
        """Give the places the marker covers, for working out a view.

        Returns:
            Longitude and latitude pairs. Empty when the marker has no place.

        Examples:
            >>> Marker().positions()
            []
        """
        return []

    def _new_json(self) -> JsonObject:
        """Start a new marker with its kind, name and title.

        Returns:
            The first names of the marker.

        Examples:
            >>> Marker()._new_json()
            {'type': '', 'title': ''}
        """
        out: JsonObject = {"type": self.KIND}
        if self.id is not None:
            out["id"] = self.id
        out["title"] = ""
        return out

    def _finish(self, out: JsonObject) -> None:
        """Say that a new marker is visible, unless it says otherwise.

        Args:
            out: The marker about to be saved. It is changed in place.

        Returns:
            None.

        Examples:
            >>> out: JsonObject = {}
            >>> Marker()._finish(out)
            >>> out
            {'visibility': {'enabled': True}}
        """
        if self._saved is None:
            writable_section(out, "visibility").setdefault("enabled", True)
        elif self.title is None and isinstance(self._saved.get("title"), str):
            # Datawrapper shows a "MISSING" label for a point with no title.
            out["title"] = ""


class DetailedMarker(Marker):
    """A marker that can carry a tooltip, imported data and a group."""

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **Marker._SETTINGS,
        "group_id": setting(read_text, "groupId"),
        "data": setting(read_json, "data"),
        "visible": setting(read_flag, "visible"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        **Marker._PARTS,
        "tooltip": (MarkerTooltip, "tooltip"),
    }

    #: The ``id`` of the MarkerGroup the marker is in
    group_id: str | None = Field(
        default=None, description="The id of the MarkerGroup the marker is in"
    )
    #: What a file the marker was imported from said about it. It is public.
    data: JsonValue = Field(
        default=None,
        description="What a file the marker was imported from said about it. It is public",
    )
    #: The older way to show or hide a marker
    visible: bool | None = Field(
        default=None, description="The older way to show or hide a marker"
    )
    #: The box of text for a reader who points at the marker
    tooltip: MarkerTooltip | None = Field(
        default=None,
        description="The box of text for a reader who points at the marker",
    )


class OtherMarker(Marker):
    """A marker of a kind the library does not know, kept as it is.

    ``settings`` is the whole marker. ``id``, ``title``, ``locked`` and
    ``visibility`` are written over it when set.

    Examples:
        >>> OtherMarker(settings={"type": "sticker", "size": 3}).to_json()
        {'type': 'sticker', 'size': 3}
    """

    #: The whole marker, as it is saved
    settings: JsonObject = Field(description="The whole marker, as it is saved")

    def model_post_init(self, context: object) -> None:
        """Use the ``id`` in ``settings`` for a new marker given no other.

        Without this a made up name would be written over it. It runs only when
        the marker is built, so setting ``id`` to ``None`` later asks for a new
        name.

        Args:
            context: Pydantic's validation context.

        Returns:
            None.

        Examples:
            >>> marker = OtherMarker(settings={"type": "x", "id": "a"})
            >>> marker.id
            'a'
            >>> marker.id = None
            >>> marker.id is None
            True
        """
        super().model_post_init(context)
        given = self.settings.get("id")
        if self.id is None and isinstance(given, str):
            self.__dict__["id"] = given

    @property
    def type(self) -> str:
        """The kind of marker, when the entry names one."""
        return SettingsReader(self.settings).get_str("type", "")

    @classmethod
    def read_json(cls, data: JsonObject) -> Self:
        """Keep a marker of an unknown kind.

        Args:
            data: The saved marker.

        Returns:
            The marker.

        Examples:
            >>> OtherMarker.read_json({"type": "x", "id": "a"}).id
            'a'
        """
        values = cast("dict[str, Any]", cls._read_values(data))
        marker = cls.model_construct(settings=deepcopy(data), **values)
        marker._saved = deepcopy(data)
        return marker

    def to_json(self) -> JsonObject:
        """Give the marker as it is, with the fields that are set.

        Returns:
            A copy of ``settings``.

        Examples:
            >>> OtherMarker(settings={"type": "x"}, id="m9").to_json()
            {'type': 'x', 'id': 'm9'}
        """
        out = deepcopy(self.settings)
        saved = SettingsReader(self._saved or {})
        for name, item in self._SETTINGS.items():
            value = getattr(self, name)
            if value is not None:
                item.write(out, saved_form(value))
            elif item.read(saved) is not None:
                # It was loaded with this setting and it has been cleared.
                out.pop(item.path[0], None)
        if self.visibility is not None:
            out["visibility"] = self.visibility.to_json()
        elif saved.get_dict("visibility") is not None:
            out.pop("visibility", None)
        return out


__all__ = [
    "DetailedMarker",
    "Marker",
    "MarkerPart",
    "MarkerTooltip",
    "MarkerVisibility",
    "OtherMarker",
    "Position",
    "plain_values",
    "read_amount",
    "read_object",
]
