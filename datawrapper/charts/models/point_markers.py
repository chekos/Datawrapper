"""Point markers of a locator map, and the groups that markers belong to.

A point marker is a place with an icon, a label, or both.
"""

from typing import ClassVar, Literal, Self

import pandas as pd
from pydantic import Field, field_validator, model_validator

from .kept_settings import KeptSetting, read_amount, read_flag, read_one_of, read_text
from .marker_base import (
    DetailedMarker,
    Marker,
    MarkerPart,
    MarkerTooltip,
    Position,
    read_json,
    read_scalar,
    setting,
)
from .settings import JsonObject, JsonValue, SettingsReader

#: Where a label sits around its point
LabelAnchor = Literal[
    "top-left",
    "top-center",
    "top-right",
    "middle-left",
    "middle-center",
    "middle-right",
    "bottom-left",
    "bottom-center",
    "bottom-right",
]
#: The look of a label: bare text, or text in a box
LabelStyle = Literal["plain", "box", "box-rounded"]
#: The way the line from a label to its point bends
ConnectorType = Literal["straight", "curveLeft", "curveRight"]

#: The size every built-in icon is drawn at
_ICON_SIZE: dict[str, int] = {"height": 700, "width": 1000, "horiz_adv_x": 1000}

#: The icons the library can draw by name: the path of each
ICON_PATHS: dict[str, str] = {
    "circle": (
        "M1000 350a500 500 0 0 0-500-500 500 500 0 0 0-500 500 500 500 0 0 0 "
        "500 500 500 500 0 0 0 500-500z"
    ),
    "square": "M0 850h1000v-1000h-1000z",
    "triangle-up": "M500 716l-500-866h1000z",
    "triangle-down": "M500-150l-500 866 1000 0z",
    "diamond": "M500 850l500-500-500-500-500 500z",
    "pin": ("M500-150c0 0-350 430-350 650a350 350 0 0 0 700 0c0-220-350-650-350-650z"),
}


def _read_string_or_false(reader: SettingsReader, key: str) -> str | bool | None:
    """Read a setting that is a name, or ``False`` for none.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The text, ``False``, or ``None``.

    Examples:
        >>> _read_string_or_false(SettingsReader({"a": False}), "a")
        False
    """
    value = reader.get(key)
    if value is False:
        return False
    return reader.get_str(key)


class MarkerIconText(MarkerPart):
    """The text Datawrapper draws on top of an icon, saved as ``icon.text``.

    Examples:
        >>> MarkerIconText(enabled=True, color="#ffffff").to_json()
        {'enabled': True, 'color': '#ffffff'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "color": setting(read_text, "color"),
        "max_scale": setting(read_json, "maxScale"),
        "offset": setting(read_json, "offset"),
    }

    #: Whether the icon carries text
    enabled: bool | None = Field(
        default=None, description="Whether the icon carries text"
    )
    #: The color of the text
    color: str | None = Field(default=None, description="The color of the text")
    #: The largest share of the icon the text may fill, as ``width`` and ``height``
    max_scale: JsonValue = Field(
        default=None,
        description="The largest share of the icon the text may fill, as width and height",
    )
    #: How far the text is moved from the middle of the icon, as ``x`` and ``y``
    offset: JsonValue = Field(
        default=None,
        description="How far the text is moved from the middle of the icon, as x and y",
    )


class MarkerIcon(MarkerPart):
    """The shape drawn for a point.

    Name one of the built-in icons (circle, square, triangle-up, triangle-down,
    diamond, pin), or give the ``path`` of your own. A path is what an SVG file
    holds in the ``d`` of a ``<path>``, drawn about 1000 units wide with the
    vertical axis pointing up. Datawrapper draws the path, not the name, so an
    icon needs one. ``MarkerIcon(enabled=False)`` draws no icon, only the label.

    Datawrapper draws no map at all if an icon has no name, so a new icon always
    gets one: ``"circle"``, or ``"custom"`` if you give only a path. An icon loaded
    from Datawrapper without a name gets one when the map is saved again.

    Examples:
        >>> MarkerIcon(id="square").path
        'M0 850h1000v-1000h-1000z'
        >>> icon = MarkerIcon(enabled=False)
        >>> icon.id, icon.enabled
        ('circle', False)
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "id": setting(read_text, "id"),
        "path": setting(read_json, "path"),
        "width": setting(read_amount, "width"),
        "height": setting(read_amount, "height"),
        "horiz_adv_x": setting(read_amount, "horiz-adv-x"),
        "scale": setting(read_amount, "scale"),
        "outline": setting(read_scalar, "outline"),
        "enabled": setting(read_flag, "enabled"),
        "old_empty_icon_dimensions": setting(read_json, "oldEmptyIconDimensions"),
        "default_colors": setting(read_json, "defaultColors"),
        "use_default_colors": setting(read_flag, "useDefaultColors"),
        "keep_true_stroke_size": setting(read_flag, "keepTrueStrokeSize"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        "text": (MarkerIconText, "text"),
    }

    #: The icon's name
    id: str | None = Field(
        default=None,
        description="The icon's name: circle, square, triangle-up, triangle-down, diamond, pin, or your own name for a custom path",
    )
    #: The shape, as an SVG path
    path: str | list[JsonObject] | None = Field(
        default=None,
        description=(
            "The shape, as an SVG path. An icon with several parts, or in several "
            "colors, gives a list of parts instead: each has the SVG path as data, "
            "a colorIndex into default_colors, an opacity and a fillRule"
        ),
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
    #: A size multiplier for this icon's shape
    scale: float | None = Field(
        default=None, ge=0, description="A size multiplier for this icon's shape"
    )
    #: The width or color of a line around the shape
    outline: float | str | None = Field(
        default=None, description="The width or color of a line around the shape"
    )
    #: ``False`` draws no icon
    enabled: bool | None = Field(
        default=None,
        description="Whether to draw the icon. When off, only the label shows",
    )
    #: The size an older editor kept for a turned off icon
    old_empty_icon_dimensions: JsonValue = Field(
        default=None, description="The size an older editor kept for a turned off icon"
    )
    #: The colors the icon's own artwork is drawn in, such as ``["#000000"]``
    default_colors: JsonValue = Field(
        default=None,
        description="The colors the icon's own artwork is drawn in, as a list of hex colors",
    )
    #: Whether the icon is drawn in its own colors instead of the marker's color
    use_default_colors: bool | None = Field(
        default=None,
        description="Whether the icon is drawn in its own colors instead of the marker's color",
    )
    #: Whether the icon's outline keeps its width when the icon is resized
    keep_true_stroke_size: bool | None = Field(
        default=None,
        description="Whether the icon's outline keeps its width when the icon is resized",
    )
    #: Text drawn on top of the icon
    text: MarkerIconText | None = Field(
        default=None, description="Text drawn on top of the icon"
    )

    @model_validator(mode="after")
    def _fill_in_named_icon(self) -> Self:
        """Give a new icon a name, and the shape that goes with a built-in name.

        Returns:
            The icon.

        Raises:
            ValueError: If the name is not built in and no path is given.

        Examples:
            >>> MarkerIcon(id="circle").width
            1000.0
            >>> MarkerIcon(path="M0 0h500v500z").id
            'custom'
        """
        if self._saved is not None:
            return self
        if self.id is None:
            self.__dict__["id"] = "circle" if self.path is None else "custom"
            self.__pydantic_fields_set__.add("id")
        if self.path is not None:
            return self
        if self.id not in ICON_PATHS:
            names = ", ".join(ICON_PATHS)
            raise ValueError(
                f"There is no built-in icon {self.id!r}. Use one of {names}, or give "
                "the icon's `path`; Datawrapper draws the path, not the name."
            )
        self._use_built_in(self.id)
        return self

    def _finish(self, out: JsonObject) -> None:
        """Name an icon that was loaded without a name, so that the map is drawn.

        Args:
            out: The dictionary about to be saved. It is changed in place.

        Returns:
            None.

        Examples:
            >>> MarkerIcon.read_json({"path": "M0 0h500v500z"}).to_json()["id"]
            'custom'
            >>> MarkerIcon.read_json({"enabled": False}).to_json()["id"]
            'circle'
        """
        if isinstance(out.get("id"), str):
            return
        if bool(out.get("path")):
            out["id"] = "custom"
        else:
            out.update({**MarkerIcon(id="circle").to_json(), **out, "id": "circle"})
            out["path"] = ICON_PATHS["circle"]

    def _use_built_in(self, name: str) -> None:
        """Take the shape and size of a built-in icon.

        Args:
            name: A key of ``ICON_PATHS``.

        Returns:
            None.

        Examples:
            >>> icon = MarkerIcon()
            >>> icon._use_built_in("square")
            >>> icon.height
            700.0
        """
        values: dict[str, object] = {"path": ICON_PATHS[name]}
        values.update({key: float(size) for key, size in _ICON_SIZE.items()})
        self.__dict__.update(values)
        self.__pydantic_fields_set__.update(values)

    def __setattr__(self, name: str, value: object) -> None:
        """Change a field. A new built-in name brings its shape with it.

        Another name cannot be assigned, because the old shape would still be
        drawn. Make a new ``MarkerIcon`` with that ``id`` and its ``path``.

        Args:
            name: The field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If ``id`` is given a name that is not built in.

        Examples:
            >>> icon = MarkerIcon(id="circle")
            >>> icon.id = "square"
            >>> icon.path
            'M0 850h1000v-1000h-1000z'
        """
        renamed = name == "id" and value != self.id
        if renamed and isinstance(value, str) and value not in ICON_PATHS:
            names = ", ".join(ICON_PATHS)
            raise ValueError(
                f"There is no built-in icon {value!r}. Use one of {names}, or make "
                "a new MarkerIcon with this `id` and its `path`."
            )
        super().__setattr__(name, value)
        if renamed and isinstance(value, str) and value in ICON_PATHS:
            self._use_built_in(value)


class MarkerText(MarkerPart):
    """The style of a point's label.

    Examples:
        >>> MarkerText(bold=True, font_size=14).to_json()
        {'bold': True, 'fontSize': 14}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "bold": setting(read_flag, "bold"),
        "italic": setting(read_flag, "italic"),
        "uppercase": setting(read_flag, "uppercase"),
        "space": setting(read_flag, "space"),
        "underline": setting(read_flag, "underline"),
        "color": setting(read_text, "color"),
        "font_size": setting(read_amount, "fontSize"),
        "halo": setting(read_text, "halo"),
        "enabled": setting(read_flag, "enabled"),
    }

    #: Bold letters
    bold: bool | None = Field(default=None, description="Whether the letters are bold")
    #: Slanted letters
    italic: bool | None = Field(
        default=None, description="Whether the letters are slanted"
    )
    #: Capital letters
    uppercase: bool | None = Field(
        default=None, description="Whether the text is in capital letters"
    )
    #: Wider space between letters
    space: bool | None = Field(
        default=None, description="Whether to put wider space between letters"
    )
    #: A line under the text
    underline: bool | None = Field(
        default=None, description="Whether to draw a line under the text"
    )
    #: The color of the letters
    color: str | None = Field(default=None, description="The color of the letters")
    #: The height of the letters in pixels
    font_size: float | None = Field(
        default=None, ge=0, description="The height of the letters in pixels"
    )
    #: The color of the glow around the letters
    halo: str | None = Field(
        default=None, description="The color of the glow around the letters"
    )
    #: ``False`` hides the label
    enabled: bool | None = Field(default=None, description="Whether to show the label")


class IconText(MarkerPart):
    """Text drawn inside an icon, as newer versions of Datawrapper save it.

    Datawrapper's published drawing code has not drawn this form yet. Use
    ``PointMarker.marker_symbol``.

    Examples:
        >>> IconText(content="7").to_json()
        {'content': '7'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "content": setting(read_text, "content"),
        "color": setting(read_text, "color"),
    }

    #: The text
    content: str | None = Field(
        default=None, description="The words, letter or number to draw"
    )
    #: The color of the text
    color: str | None = Field(default=None, description="The color of the text")


class MarkerIconBackground(MarkerPart):
    """The shape behind an icon, such as a colored circle.

    Examples:
        >>> MarkerIconBackground(
        ...     enabled=True, style="circle", color="#cbabc8"
        ... ).to_json()
        {'enabled': True, 'style': 'circle', 'color': '#cbabc8'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "style": setting(read_text, "style"),
        "color": setting(read_text, "color"),
    }

    #: Whether a shape is drawn behind the icon
    enabled: bool | None = Field(
        default=None, description="Whether a shape is drawn behind the icon"
    )
    #: The shape: circle or box-rounded
    style: str | None = Field(
        default=None, description="The shape behind the icon: circle or box-rounded"
    )
    #: The color of the shape
    color: str | None = Field(default=None, description="The color of the shape")


class MarkerIconStroke(MarkerPart):
    """The outline around an icon.

    Examples:
        >>> MarkerIconStroke(enabled=True, weight="style1", color="#ffffff").to_json()
        {'enabled': True, 'weight': 'style1', 'color': '#ffffff'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "opacity": setting(read_amount, "opacity"),
        "weight": setting(read_text, "weight"),
        "color": setting(read_text, "color"),
    }

    #: Whether the icon has an outline
    enabled: bool | None = Field(
        default=None, description="Whether the icon has an outline"
    )
    #: How see-through the outline is, from 0 to 1
    opacity: float | None = Field(
        default=None, ge=0, le=1, description="How see-through the outline is, 0 to 1"
    )
    #: How thick the outline is: style0, style1 and so on
    weight: str | None = Field(
        default=None, description="How thick the outline is: style0, style1 and so on"
    )
    #: The color of the outline
    color: str | None = Field(default=None, description="The color of the outline")


class MarkerConnectorLine(MarkerPart):
    """A line from a point to its label, for a label placed away from it.

    Examples:
        >>> MarkerConnectorLine(enabled=True, arrow_head=False, stroke=1).to_json()
        {'enabled': True, 'arrowHead': False, 'stroke': 1}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "arrow_head": setting(_read_string_or_false, "arrowHead"),
        "type": setting(read_one_of(ConnectorType), "type"),
        "target_padding": setting(read_amount, "targetPadding"),
        "stroke": setting(read_amount, "stroke"),
        "line_length": setting(read_amount, "lineLength"),
    }

    #: Whether there is a line
    enabled: bool | None = Field(
        default=None, description="Whether to draw a line from the label to its point"
    )
    #: ``"lines"`` or ``"triangle"`` for an arrow head, ``False`` for none
    arrow_head: str | Literal[False] | None = Field(
        default=None,
        description="The arrow head at the end of the line: lines or triangle. False draws none",
    )
    #: A straight line or a curve
    type: ConnectorType | None = Field(
        default=None,
        description="The way the line bends: straight, curveLeft or curveRight",
    )
    #: The gap between the line and the point, in pixels
    target_padding: float | None = Field(
        default=None, description="The gap between the line and the point, in pixels"
    )
    #: The width of the line in pixels
    stroke: float | None = Field(
        default=None, ge=0, description="The width of the line in pixels"
    )
    #: The length of the line in pixels
    line_length: float | None = Field(
        default=None, ge=0, description="The length of the line in pixels"
    )


class PointMarker(DetailedMarker):
    """A place on the map, with an icon, a label, or both.

    ``longitude`` and ``latitude`` are required. ``title`` is the label.
    Only what you set is saved, apart from the marker's kind, name, title and
    visibility.

    Examples:
        >>> marker = PointMarker(
        ...     title="Oslo", longitude=10.75, latitude=59.91, icon="circle"
        ... )
        >>> marker.to_json()["coordinates"]
        [10.75, 59.91]
    """

    KIND: ClassVar[str] = "point"

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **DetailedMarker._SETTINGS,
        "color": setting(read_text, "markerColor"),
        "scale": setting(read_amount, "scale"),
        "anchor": setting(read_one_of(LabelAnchor), "anchor"),
        "offset_x": setting(read_amount, "offsetX"),
        "offset_y": setting(read_amount, "offsetY"),
        "label_style": setting(read_one_of(LabelStyle), "labelStyle"),
        "text_position": setting(read_text, "textPosition"),
        "css_class": setting(read_text, "class"),
        "rotate": setting(read_amount, "rotate"),
        "marker_symbol": setting(read_text, "markerSymbol"),
        "marker_text_color": setting(read_text, "markerTextColor"),
        "preset": setting(read_text, "preset"),
        "name": setting(read_text, "name"),
        "wikidata": setting(read_text, "wikidata"),
        "original_coordinates": setting(read_json, "orgLatLng"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        **DetailedMarker._PARTS,
        "icon": (MarkerIcon, "icon"),
        "text": (MarkerText, "text"),
        "icon_text": (IconText, "iconText"),
        "icon_background": (MarkerIconBackground, "iconBackground"),
        "icon_stroke": (MarkerIconStroke, "iconStroke"),
        "connector_line": (MarkerConnectorLine, "connectorLine"),
    }

    #: Degrees east of Greenwich
    longitude: float | None = Field(
        default=None,
        ge=-180,
        le=180,
        description="The place's longitude, in degrees east of Greenwich",
    )
    #: Degrees north of the equator
    latitude: float | None = Field(
        default=None,
        ge=-90,
        le=90,
        description="The place's latitude, in degrees north of the equator",
    )
    #: The shape drawn at the place:
    #: a built-in name or a MarkerIcon
    icon: MarkerIcon | str | None = Field(
        default=None,
        description="The shape drawn at the place: a built-in name or a MarkerIcon",
    )
    #: The color of the icon
    color: str | None = Field(default=None, description="The color of the icon")
    #: The size of the icon
    scale: float | None = Field(
        default=None,
        ge=0,
        description="The size of the icon. A larger number draws a larger icon",
    )
    #: Where the label sits around the point
    anchor: LabelAnchor | None = Field(
        default=None,
        description="Where the label sits around the point, such as top-left, middle-right or bottom-center",
    )
    #: How far the label is moved right, in pixels
    offset_x: float | None = Field(
        default=None, description="How far the label is moved right, in pixels"
    )
    #: How far the label is moved down, in pixels
    offset_y: float | None = Field(
        default=None, description="How far the label is moved down, in pixels"
    )
    #: Bare text or a box
    label_style: LabelStyle | None = Field(
        default=None,
        description="How the label looks: plain (bare text), box or box-rounded",
    )
    #: The style of the label's text
    text: MarkerText | None = Field(
        default=None, description="The style of the label's text"
    )
    #: An older way to place the label. Use ``anchor``.
    text_position: str | None = Field(
        default=None, description="An older way to place the label. Use anchor instead"
    )
    #: A CSS class for the label, saved as ``class``
    css_class: str | None = Field(
        default=None, description="A CSS class for the label, saved as class"
    )
    #: The angle of the label in degrees
    rotate: float | None = Field(
        default=None, description="The angle of the label in degrees"
    )
    #: A letter or number drawn inside the icon
    marker_symbol: str | None = Field(
        default=None, description="A letter or number drawn inside the icon"
    )
    #: The color of ``marker_symbol``
    marker_text_color: str | None = Field(
        default=None, description="The color of the letter or number in marker_symbol"
    )
    #: The newer form of ``marker_symbol``
    icon_text: IconText | None = Field(
        default=None,
        description="A letter or number drawn inside the icon, with its own style. The newer form of marker_symbol",
    )
    #: The shape drawn behind the icon, such as a colored circle
    icon_background: MarkerIconBackground | None = Field(
        default=None, description="The shape drawn behind the icon, such as a circle"
    )
    #: The outline around the icon
    icon_stroke: MarkerIconStroke | None = Field(
        default=None, description="The outline around the icon"
    )
    #: A line from the point to a label placed away from it
    connector_line: MarkerConnectorLine | None = Field(
        default=None, description="A line from the point to a label placed away from it"
    )
    #: The ready-made style picked in the editor. It only records the choice.
    preset: str | None = Field(
        default=None,
        description="The ready-made style picked in the editor. It only records the choice",
    )
    #: A name the editor kept
    name: str | None = Field(default=None, description="A name the editor kept")
    #: The Wikidata id of a place found by the editor's search
    wikidata: str | None = Field(
        default=None,
        description="The Wikidata id of a place found by the editor's search",
    )
    #: The place an imported or searched marker started at, before it was moved
    original_coordinates: JsonValue = Field(
        default=None,
        description="The place an imported or searched marker started at, before it was moved",
    )

    def __setattr__(self, name: str, value: object) -> None:
        """Change a field, refusing to take a coordinate away.

        Args:
            name: The field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the value is not one the field takes, or it would
                leave the point without a place.

        Examples:
            >>> marker = PointMarker(longitude=1, latitude=2)
            >>> marker.latitude = 3
            >>> marker.latitude
            3.0
        """
        removed = name in ("longitude", "latitude") and value is None
        if removed and getattr(self, name) is not None:
            raise ValueError("A point marker needs both `longitude` and `latitude`.")
        super().__setattr__(name, value)

    @field_validator("icon")
    @classmethod
    def _name_the_icon(cls, icon: MarkerIcon | str | None) -> MarkerIcon | None:
        """Turn an icon's name into the icon.

        Args:
            icon: A built-in name, an icon or ``None``.

        Returns:
            The icon.

        Raises:
            ValueError: If the name is not built in.

        Examples:
            >>> PointMarker._name_the_icon("circle").id
            'circle'
        """
        return MarkerIcon(id=icon) if isinstance(icon, str) else icon

    @model_validator(mode="after")
    def _require_a_place(self) -> Self:
        """Require both coordinates of a new marker.

        Returns:
            The marker.

        Raises:
            ValueError: If one is missing.

        Examples:
            >>> PointMarker(longitude=1, latitude=2).latitude
            2.0
        """
        if self._saved is None and (self.longitude is None or self.latitude is None):
            raise ValueError("A point marker needs both `longitude` and `latitude`.")
        return self

    @classmethod
    def _read_values(cls, data: JsonObject) -> dict[str, object]:
        """Read the value of each field.

        Args:
            data: The saved marker.

        Returns:
            Field name to value.

        Examples:
            >>> PointMarker._read_values({"coordinates": [1, 2]})["latitude"]
            2
        """
        values = super()._read_values(data)
        place = _read_place(data.get("coordinates"))
        values["longitude"], values["latitude"] = place or (None, None)
        return values

    def _finish(self, out: JsonObject) -> None:
        """Write the place, when it is new or has moved.

        Args:
            out: The marker about to be saved. It is changed in place.

        Returns:
            None.

        Examples:
            >>> out: JsonObject = {"visibility": {}}
            >>> PointMarker(longitude=1, latitude=2)._finish(out)
            >>> out["coordinates"]
            [1.0, 2.0]
        """
        super()._finish(out)
        if self.longitude is None or self.latitude is None:
            return
        if _read_place(out.get("coordinates")) != (self.longitude, self.latitude):
            out["coordinates"] = [self.longitude, self.latitude]

    def positions(self) -> list[Position]:
        """Give the place of the marker.

        Returns:
            One longitude and latitude pair, or nothing.

        Examples:
            >>> PointMarker(longitude=1, latitude=2).positions()
            [(1.0, 2.0)]
        """
        if self.longitude is None or self.latitude is None:
            return []
        return [(self.longitude, self.latitude)]

    @classmethod
    def from_dataframe(
        cls,
        frame: pd.DataFrame,
        *,
        longitude: str = "longitude",
        latitude: str = "latitude",
        title: str | None = None,
        tooltip: str | None = None,
        color_column: str | None = None,
        **settings: object,
    ) -> list[Self]:
        """Make one point per row of a table.

        Args:
            frame: The table.
            longitude: The column of degrees east.
            latitude: The column of degrees north.
            title: The column of labels, when there is one.
            tooltip: The column of tooltip texts, when there is one. Tooltips are
                drawn as HTML, so do not take them from text you do not trust.
            color_column: The column of icon colors, when there is one.
            **settings: Settings every point gets, such as ``icon="circle"``.

        Returns:
            The markers, in the order of the rows.

        Raises:
            ValueError: If a column is missing or a row has no place.

        Examples:
            >>> table = pd.DataFrame({"longitude": [10.75], "latitude": [59.91]})
            >>> len(PointMarker.from_dataframe(table, icon="circle"))
            1
        """
        columns = [longitude, latitude, title, tooltip, color_column]
        missing = [
            name
            for name in columns
            if name not in (None, "") and name not in frame.columns
        ]
        if missing:
            raise ValueError(
                f"The table has no column {', '.join(map(repr, missing))}."
            )
        markers: list[Self] = []
        for number, row in enumerate(frame.to_dict("records")):
            if pd.isna(row[longitude]) or pd.isna(row[latitude]):
                raise ValueError(f"Row {number} has no longitude or latitude.")
            values: dict[str, object] = dict(settings)
            values["longitude"] = row[longitude]
            values["latitude"] = row[latitude]
            if title not in (None, "") and not pd.isna(row[title]):
                values["title"] = str(row[title])
            if tooltip not in (None, "") and not pd.isna(row[tooltip]):
                values["tooltip"] = MarkerTooltip(enabled=True, text=str(row[tooltip]))
            if color_column not in (None, "") and not pd.isna(row[color_column]):
                values["color"] = str(row[color_column])
            markers.append(cls.model_validate(values))
        return markers


class MarkerGroup(Marker):
    """A named group of markers, as in the editor's marker list.

    A marker is in the group when its ``group_id`` is the group's ``id``. Hiding
    a group hides its markers.

    Examples:
        >>> MarkerGroup(id="routes", title="Routes").to_json()["type"]
        'group'
    """

    KIND: ClassVar[str] = "group"

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **Marker._SETTINGS,
        "group_id": setting(read_text, "groupId"),
    }

    #: The ``id`` of the MarkerGroup this group is in
    group_id: str | None = Field(
        default=None, description="The id of the MarkerGroup this group is in"
    )


def _read_place(value: object) -> Position | None:
    """Read saved coordinates, which may hold numbers as text.

    Args:
        value: What the marker holds as its place.

    Returns:
        Longitude and latitude, or ``None``.

    Examples:
        >>> _read_place(["1.5", 2])
        (1.5, 2)
    """
    if not isinstance(value, list) or len(value) < 2:
        return None
    reader = SettingsReader({"x": value[0], "y": value[1]})
    longitude, latitude = read_amount(reader, "x"), read_amount(reader, "y")
    if longitude is None or latitude is None:
        return None
    return (longitude, latitude)


__all__ = [
    "ICON_PATHS",
    "ConnectorType",
    "IconText",
    "LabelAnchor",
    "LabelStyle",
    "MarkerConnectorLine",
    "MarkerGroup",
    "MarkerIcon",
    "MarkerIconBackground",
    "MarkerIconStroke",
    "MarkerIconText",
    "MarkerText",
    "PointMarker",
]
