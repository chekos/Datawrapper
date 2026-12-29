"""The map key of a locator map, and its own icons."""

from typing import ClassVar, Literal, Self

from pydantic import Field, model_validator

from .kept_settings import (
    KeptSetting,
    SavedSection,
    read_amount,
    read_flag,
    read_length,
    read_one_of,
    read_text,
)
from .marker_base import MarkerPart, read_json, read_scalar, setting
from .point_markers import MarkerIcon
from .settings import InitData, JsonObject, JsonValue, SettingsReader

#: What a key entry stands for
KeyItemType = Literal["point", "line", "area", "arrow", "none"]
#: Entries in columns, or one after another
KeyStyle = Literal["grid", "list"]
#: Above or below the map
KeyPosition = Literal["top", "bottom"]
#: The symbol of a new arrow entry: a thin line arrow. An entry without one shows
#: no symbol.
ARROW_SYMBOL = "vis-options/arrow-marker-list-item-line-open-1"


def _read_name_or_false(reader: SettingsReader, key: str) -> str | bool | None:
    """Read a setting that is a name, or ``False`` for none.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The text, ``False``, or ``None``.

    Examples:
        >>> _read_name_or_false(SettingsReader({"a": False}), "a")
        False
    """
    if reader.get(key) is False:
        return False
    return reader.get_str(key)


class LocatorKeyItem(MarkerPart):
    """One entry of a locator map's key: a symbol and its label.

    Only ``type`` is required of a new entry. The settings Datawrapper asks every
    entry to have are filled in with plain values when the entry is saved.

    Examples:
        >>> entry = LocatorKeyItem(type="line", text="Route", color="#c71e1d")
        >>> entry.to_json()["markerColor"]
        '#c71e1d'
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "id": setting(read_text, "id"),
        "type": setting(read_one_of(KeyItemType), "type"),
        "text": setting(read_text, "text"),
        "color": setting(read_json, "markerColor"),
        "text_color": setting(read_text, "markerTextColor"),
        "symbol": setting(read_text, "markerSymbol"),
        "pattern": setting(_read_name_or_false, "markerPattern"),
        "stroke": setting(read_text, "stroke"),
        "stroke_width": setting(read_amount, "strokeWidth"),
        "stroke_dasharray": setting(read_text, "strokeDasharray"),
        "stroke_opacity": setting(read_amount, "strokeOpacity"),
        "fill_opacity": setting(read_amount, "fillOpacity"),
        "highlight": setting(read_flag, "highlight"),
        "background_color": setting(read_scalar, "backgroundColor"),
        "background_style": setting(read_text, "backgroundStyle"),
        "icon_name": setting(read_text, "iconName"),
        "icon_text": setting(read_text, "iconText"),
        "icon_text_color": setting(read_text, "iconTextColor"),
        "disabled_styles": setting(read_json, "disabledStyles"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        "icon": (MarkerIcon, "icon"),
    }

    #: A name no other entry has. One is made up when the map is saved.
    id: str | None = Field(
        default=None,
        description="A name no other entry has. One is made up when the map is saved",
    )
    #: The kind of marker the entry stands for
    type: KeyItemType | None = Field(
        default=None,
        description="The kind of marker the entry stands for: point, line, area, arrow or none",
    )
    #: The label (HTML allowed)
    text: str | None = Field(default=None, description="The label (HTML allowed)")
    #: The color of the symbol:
    #: one color, or a list for icons with several
    color: JsonValue = Field(
        default=None,
        description="The color of the symbol: one color, or a list for icons with several",
    )
    #: The color of ``symbol``
    text_color: str | None = Field(
        default=None, description="The color of the letter or number in symbol"
    )
    #: A letter or number drawn in the symbol, as older maps save it
    symbol: str | None = Field(
        default=None,
        description="A letter or number drawn in the symbol, as older maps save it",
    )
    #: An area's pattern, or ``False`` for none
    pattern: str | Literal[False] | None = Field(
        default=None, description="An area's pattern, or False for none"
    )
    #: The color of an area's outline, or ``"none"``
    stroke: str | None = Field(
        default=None,
        description="The color of an area's outline. The word none draws no outline",
    )
    #: The width of a line, or of an area's outline
    stroke_width: float | None = Field(
        default=None, ge=0, description="The width of a line, or of an area's outline"
    )
    #: The dashes of a line
    stroke_dasharray: str | None = Field(
        default=None, description="The pattern of dashes in a line, such as 1,2"
    )
    #: How solid the outline is, from 0 to 1
    stroke_opacity: float | None = Field(
        default=None, ge=0, le=1, description="How solid the outline is, from 0 to 1"
    )
    #: How solid the symbol is, from 0 to 1
    fill_opacity: float | None = Field(
        default=None, ge=0, le=1, description="How solid the symbol is, from 0 to 1"
    )
    #: Whether the area highlights a region
    highlight: bool | None = Field(
        default=None, description="Whether the area highlights a region"
    )
    #: The color behind a point's icon
    background_color: float | str | None = Field(
        default=None, description="The color behind a point's icon"
    )
    #: The shape behind a point's icon
    background_style: str | None = Field(
        default=None, description="The shape behind a point's icon"
    )
    #: The symbol drawn for an arrow, a name of Datawrapper's such as
    #: ``ARROW_SYMBOL``. A new arrow entry with none gets that one.
    icon_name: str | None = Field(
        default=None,
        description="The symbol drawn for an arrow, by Datawrapper's name, such as vis-options/arrow-marker-list-item-line-open-1. A new arrow entry without one gets that one",
    )
    #: A letter or number drawn in the icon
    icon_text: str | None = Field(
        default=None, description="A letter or number drawn in the icon"
    )
    #: The color of ``icon_text``
    icon_text_color: str | None = Field(
        default=None, description="The color of the letter or number in icon_text"
    )
    #: Settings of the symbol the editor has turned off
    disabled_styles: JsonValue = Field(
        default=None, description="Settings of the symbol the editor has turned off"
    )
    #: The icon of a point entry. A new point entry with none gets a circle.
    icon: MarkerIcon | None = Field(
        default=None,
        description="The icon of a point entry. A new point entry with none gets a circle",
    )

    @model_validator(mode="after")
    def _require_a_type(self) -> Self:
        """Require the kind of a new entry.

        Returns:
            The entry.

        Raises:
            ValueError: If ``type`` is missing.

        Examples:
            >>> LocatorKeyItem(type="area").type
            'area'
        """
        if self._saved is None and self.type is None:
            raise ValueError("A key entry needs a `type`.")
        return self

    def _finish(self, out: JsonObject) -> None:
        """Fill in what Datawrapper asks every entry to have.

        Args:
            out: The entry about to be saved. It is changed in place.

        Returns:
            None.

        Examples:
            >>> out: JsonObject = {}
            >>> LocatorKeyItem(type="point")._finish(out)
            >>> out["icon"]["id"]
            'circle'
        """
        if self._saved is not None:
            return
        for name, value in (
            ("text", ""),
            ("markerColor", "#333333"),
            ("markerPattern", False),
            ("iconText", ""),
            ("stroke", "none"),
            ("fillOpacity", 1),
            ("highlight", False),
        ):
            out.setdefault(name, value)
        if self.type == "point" and self.icon is None:
            out["icon"] = MarkerIcon(id="circle").to_json()
        if self.type == "arrow":
            out.setdefault("iconName", ARROW_SYMBOL)


class LocatorKey(SavedSection):
    """The key of a locator map, which explains its symbols.

    Examples:
        >>> key = LocatorKey(
        ...     enabled=True,
        ...     items=[LocatorKeyItem(type="line", text="Route", color="#c71e1d")],
        ... )
        >>> section: JsonObject = {}
        >>> key.write(section)
        >>> section["items"][0]["id"]
        'k1'
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "title": setting(read_text, "title"),
        "style": setting(read_one_of(KeyStyle), "style"),
        "position": setting(read_one_of(KeyPosition), "position"),
        "column_width": setting(read_length, "columnWidth"),
    }

    #: Whether the key shows
    enabled: bool | None = Field(default=None, description="Whether the key shows")
    #: The heading of the key
    title: str | None = Field(default=None, description="The heading of the key")
    #: Entries in columns, or one after another
    style: KeyStyle | None = Field(
        default=None,
        description="How the entries are arranged: grid (in columns) or list (one after another)",
    )
    #: Above or below the map
    position: KeyPosition | None = Field(
        default=None,
        description="Where the key sits: top (above the map) or bottom (below it)",
    )
    #: The width of a column in pixels
    column_width: float | None = Field(
        default=None, ge=0, description="The width of a column in pixels"
    )
    #: The entries, in order
    items: list[LocatorKeyItem] | None = Field(
        default=None, description="The entries, in order"
    )

    def write(self, section: JsonObject) -> None:
        """Write the key into the saved dictionary, naming new entries.

        Args:
            section: The saved ``key``. It is changed in place.

        Returns:
            None.

        Examples:
            >>> section: JsonObject = {}
            >>> LocatorKey(items=[]).write(section)
            >>> section
            {'items': []}
        """
        super().write(section)
        if self.items is None:
            return
        used = {item.id for item in self.items if item.id is not None}
        number = 0
        for item in self.items:
            if item.id is None and item._saved is None:
                number += 1
                while f"k{number}" in used:
                    number += 1
                item.id = f"k{number}"
        section["items"] = [item.to_json() for item in self.items]

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved key.

        Args:
            data: The saved ``key``.

        Returns:
            The values to build the key from.

        Examples:
            >>> LocatorKey.deserialize_model({"items": []})["items"]
            []
        """
        values = super().deserialize_model(data)
        items = data.get("items")
        if isinstance(items, list) and all(isinstance(item, dict) for item in items):
            values["items"] = [
                LocatorKeyItem.read_json(item)
                for item in items
                if isinstance(item, dict)
            ]
        else:
            values["items"] = None
        return values


class CustomIcon(MarkerPart):
    """An icon of your own, listed with the map for the editor to offer.

    Give the same ``id`` and ``path`` to a marker's ``MarkerIcon`` to use it.

    Examples:
        >>> CustomIcon(id="tent", path="M0 0h10v10z").to_json()
        {'id': 'tent', 'path': 'M0 0h10v10z'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "id": setting(read_text, "id"),
        "path": setting(read_json, "path"),
        "width": setting(read_amount, "width"),
        "height": setting(read_amount, "height"),
        "horiz_adv_x": setting(read_amount, "horiz-adv-x"),
        "scale": setting(read_amount, "scale"),
        "outline": setting(read_amount, "outline"),
        "v_center": setting(read_amount, "vCenter"),
        "text_baseline": setting(read_amount, "textBaseline"),
        "anchor": setting(read_json, "anchor"),
        "text": setting(read_json, "text"),
        "default_colors": setting(read_json, "defaultColors"),
        "use_default_colors": setting(read_flag, "useDefaultColors"),
        "disable_color_invert": setting(read_flag, "disableColorInvert"),
        "keep_true_stroke_size": setting(read_flag, "keepTrueStrokeSize"),
    }

    #: The icon's name
    id: str | None = Field(default=None, description="The icon's name")
    #: An SVG path, or a list of shapes each with ``data`` and more
    path: JsonValue = Field(
        default=None,
        description="An SVG path, or a list of shapes each with data and more",
    )
    #: The width of the shape
    width: float | None = Field(
        default=None, ge=0, description="The width of the shape"
    )
    #: The height of the shape
    height: float | None = Field(
        default=None, ge=0, description="The height of the shape"
    )
    #: How far the shape reaches to the right
    horiz_adv_x: float | None = Field(
        default=None, ge=0, description="How far the shape reaches to the right"
    )
    #: A size multiplier
    scale: float | None = Field(
        default=None, ge=0, description="How much larger or smaller to draw the shape"
    )
    #: The width of a line around the shape
    outline: float | None = Field(
        default=None, ge=0, description="The width of a line around the shape"
    )
    #: Where the icon sits up and down on its place
    v_center: float | None = Field(
        default=None, description="Where the icon sits up and down on its place"
    )
    #: Where text inside the icon sits
    text_baseline: float | None = Field(
        default=None, description="Where text inside the icon sits"
    )
    #: The point of the icon that sits on the place, as ``x`` and ``y``
    anchor: JsonValue = Field(
        default=None,
        description="The point of the icon that sits on the place, as x and y",
    )
    #: Text the editor offers inside the icon
    text: JsonValue = Field(
        default=None, description="Text the editor offers inside the icon"
    )
    #: The colors the shapes are drawn in
    default_colors: JsonValue = Field(
        default=None, description="The colors the shapes are drawn in"
    )
    #: Whether to draw in ``default_colors``
    use_default_colors: bool | None = Field(
        default=None, description="Whether to draw in default_colors"
    )
    #: Keep the colors on dark maps
    disable_color_invert: bool | None = Field(
        default=None, description="Whether to keep the icon's colors on dark maps"
    )
    #: Keep the outline's width when the icon is small
    keep_true_stroke_size: bool | None = Field(
        default=None,
        description="Whether to keep the outline's width when the icon is small",
    )

    @model_validator(mode="after")
    def _require_a_shape(self) -> Self:
        """Require the name and shape of a new icon.

        Returns:
            The icon.

        Raises:
            ValueError: If either is missing.

        Examples:
            >>> CustomIcon(id="a", path="M0z").id
            'a'
        """
        if self._saved is None and (self.id is None or self.path is None):
            raise ValueError("A custom icon needs both `id` and `path`.")
        return self


__all__ = [
    "CustomIcon",
    "KeyItemType",
    "KeyPosition",
    "KeyStyle",
    "LocatorKey",
    "LocatorKeyItem",
]
