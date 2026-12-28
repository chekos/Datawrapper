"""The settings that Datawrapper's maps are built from.

This module holds :class:`MapColorScale`, which controls how the values of a map
become colors, :class:`MapColorLegend`, the key that explains them,
:class:`MapPlaceLabel`, a place name on the map, and :class:`MapInset`, the small
map in a corner that shows where the map is.
"""

from typing import ClassVar, Literal, Self, get_args

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    PrivateAttr,
    ValidationInfo,
    field_validator,
    model_validator,
)

from .colors import (
    FROM_DATAWRAPPER,
    ColorInterpolation,
    ColorLegend,
    ColorScale,
    ColorValue,
    is_saved,
    read_choice,
    read_color_map,
    read_number,
    read_size,
    whole,
)
from .settings import InitData, JsonObject, SettingsReader

#: How a smooth map scale spreads its colors over the numbers. Saved maps can
#: also hold ``quantiles-3``, which the published list leaves out.
MapInterpolation = Literal[ColorInterpolation, "quantiles-3"]

#: Where a map's legend sits: outside the map, or on top of it.
MapLegendPosition = Literal[
    "above",
    "below",
    "inside-left-top",
    "inside-center-top",
    "inside-right-top",
    "inside-left-bottom",
    "inside-center-bottom",
    "inside-right-bottom",
]

#: Which way a map's legend runs
MapLegendOrientation = Literal["horizontal", "vertical"]

#: The kind of place a label names, which sets its symbol and text style
MapPlaceKind = Literal["point", "capital", "country", "region"]

#: Where a place label's text sits, seen from the place: top, middle or bottom,
#: then left, center or right.
MapPlaceAlignment = Literal["tl", "tc", "tr", "ml", "mc", "mr", "bl", "bc", "br"]

#: A flat inset map of the area around the map, or a globe
MapInsetKind = Literal["region", "globe"]

#: The corner of the map an inset sits in
MapInsetPosition = Literal["top-left", "top-right", "bottom-left", "bottom-right"]

#: The positions of the old ``legend`` setting, by their names in ``legends``.
_OLD_MAP_POSITIONS = {
    "mt": "above",
    "mb": "below",
    "tl": "inside-left-top",
    "tc": "inside-center-top",
    "tr": "inside-right-top",
    "bl": "inside-left-bottom",
    "bc": "inside-center-bottom",
    "br": "inside-right-bottom",
}


def convert_old_legend(visualize: JsonObject) -> JsonObject:
    """Turn a map's old ``legend`` setting into ``legends``, as Datawrapper does.

    Datawrapper converts an old map this way each time it draws it, but only when
    the map has no ``legends``. Anything it does not know about is carried over.

    Args:
        visualize: The map's ``visualize`` settings. They are not changed.

    Returns:
        New settings with ``legends`` in place of ``legend``, or ``visualize``
        itself when there is nothing to convert.

    Examples:
        >>> new = convert_old_legend({"legend": {"position": "tr", "title": "Rate"}})
        >>> new["legends"]["color"]
        {'position': 'inside-right-top', 'title': 'Rate', 'titleEnabled': True}
    """
    old = visualize.get("legend")
    if "legends" in visualize or not isinstance(old, dict):
        return visualize
    color = dict(old)
    position = color.get("position")
    if position:
        color["position"] = _OLD_MAP_POSITIONS.get(str(position), "above")
    for before, after in (("offsetLeft", "offsetX"), ("offsetTop", "offsetY")):
        if SettingsReader(color).get_number(before) is not None:
            color[after] = color.pop(before)
    if "titleEnabled" not in color:
        shown = color.pop("showTitle", None)
        title = bool(color.get("title"))
        color["titleEnabled"] = shown if isinstance(shown, bool) else title
    new = {name: value for name, value in visualize.items() if name != "legend"}
    new["legends"] = {"color": color}
    return new


class MapColorScale(ColorScale):
    """How the values of a map become colors.

    Give one to ``ChoroplethMap(color_scale=...)``. Every setting is optional.
    One that is left as ``None`` is not saved, so Datawrapper uses its own
    default.

    **Numbers.** ``colors`` is a list of colors, such as ``#c71e1d``, spread
    evenly from low to high, or a list of :class:`~datawrapper.ColorStop` to
    place each one. It needs at least two, and palette numbers cannot be given,
    because they draw as black. ``mode`` is ``continuous`` (smooth) or
    ``discrete`` (steps). ``interpolation`` and ``range_center`` work on smooth
    scales. ``stops``, ``stop_count`` and ``custom_stops`` work on stepped ones.
    ``custom_stops`` are the boundaries between the steps, so four boundaries
    make five steps; ``range_min`` and ``range_max`` do nothing with them. Give
    ``stop_count`` with the other kinds of ``stops``, as Datawrapper can draw many
    steps without it.

    **Categories.** A value column of text gets one color for each kind of text,
    whatever ``mode`` says. ``category_colors`` gives the color of each, as text
    or a palette number, ``category_order`` the order they are listed in, and
    ``category_labels`` the text shown for each.

    Some settings only work with another, so giving them fills it in, unless you
    give that one yourself: ``custom_stops`` sets ``mode``, ``stops`` and
    ``stop_count``, ``stops`` and ``stop_count`` set ``mode`` to ``discrete``,
    and ``interpolation`` sets it to ``continuous``.

    Change one color with ``scale.colors[0].color = "#000000"`` or one category
    with ``scale.category_colors["Yes"] = "#000000"``. To add or take away a
    color of the scale, assign the whole ``colors`` list.

    Examples:
        >>> scale = MapColorScale(colors=["#feebe2", "#7a0177"], custom_stops=[4, 8])
        >>> scale.mode, scale.stop_count
        ('discrete', 3)
    """

    _NAME: ClassVar[str] = "color_scale"

    #: How a smooth scale spreads its colors over the numbers
    # Maps save one more word than tables, which widens the shared field.
    interpolation: MapInterpolation | None = Field(  # ty: ignore[incompatible-attribute-override]
        default=None, description="How a smooth scale spreads its colors"
    )

    #: The color of each category
    category_colors: dict[str, ColorValue] | None = Field(
        default=None,
        description="The color of each category: text such as #c71e1d, or a number",
    )

    #: The order the categories are listed in
    category_order: list[str] | None = Field(
        default=None, description="The order the categories are listed in"
    )

    #: The text shown for each category
    category_labels: dict[str, str] | None = Field(
        default=None, description="The text shown for each category"
    )

    #: The boundary settings as read from Datawrapper, which are not checked
    _as_read: tuple[object, ...] | None = PrivateAttr(default=None)

    def _boundary_settings(self) -> tuple[object, ...]:
        """Give the settings that have to agree for custom boundaries.

        Returns:
            ``stops``, ``stop_count`` and a copy of ``custom_stops``.

        Examples:
            >>> MapColorScale(custom_stops=[1])._boundary_settings()
            ('custom', 2, (1.0,))
        """
        boundaries = self.custom_stops
        return (
            self.stops,
            self.stop_count,
            None if boundaries is None else tuple(boundaries),
        )

    @model_validator(mode="after")
    def _note_what_was_read(self, info: ValidationInfo) -> Self:
        """Remember the boundary settings of a scale read from Datawrapper.

        A saved map can hold settings that do not agree. It has to stay
        possible to save it, so only a change to them is checked.

        Args:
            info: What pydantic knows about the check.

        Returns:
            The scale.

        Examples:
            >>> MapColorScale()._as_read is None
            True
        """
        if is_saved(info):
            self._as_read = self._boundary_settings()
        return self

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Raises:
            ValueError: If a plain color was put into ``colors`` after it was
                assigned.

        Examples:
            >>> values = MapColorScale(category_order=["b", "a"])._saved_values()
            >>> values["categoryOrder"], values["colors"]
            (['b', 'a'], None)
        """
        values = super()._saved_values()
        # An emptied list draws white to black, so it is never written.
        values["colors"] = values["colors"] or None
        # Built one by one so that each is a new, plain JSON value.
        colors: dict[str, JsonValue] | None = None
        if self.category_colors is not None:
            colors = {name: color for name, color in self.category_colors.items()}
        order: list[JsonValue] | None = None
        if self.category_order is not None:
            order = [name for name in self.category_order]
        labels: dict[str, JsonValue] | None = None
        if self.category_labels is not None:
            labels = {name: label for name, label in self.category_labels.items()}
        return {
            **values,
            "map": colors,
            "categoryOrder": order,
            "categoryLabels": labels,
        }

    def write(self, section: JsonObject) -> None:
        """Write the scale into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.
        Category colors and labels are replaced whole, so a removed one is gone.

        Args:
            section: The chart's saved ``colorscale`` dictionary. It is changed
                in place.

        Returns:
            None.

        Raises:
            ValueError: If new class boundaries do not match ``stop_count``,
                ``stops="custom"`` has no boundaries or a plain color was put
                into ``colors``.

        Examples:
            >>> section = {"palette": 0, "map": {"a": "#000000", "b": "#ffffff"}}
            >>> MapColorScale(category_colors={"a": "#c71e1d"}).write(section)
            >>> section
            {'palette': 0, 'map': {'a': '#c71e1d'}}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        if self._boundary_settings() != self._as_read:
            self._check_boundaries(values, old)
        for key, value in values.items():
            if value is None or value == old[key]:
                continue
            # Nothing is saved and there is nothing to add.
            if old[key] is None and value in ({}, []):
                continue
            section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved map color scale.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``colorscale`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapColorScale` from.

        Examples:
            >>> read = MapColorScale.deserialize_model({"map": [], "colors": []})
            >>> read["category_colors"], read["colors"]
            (None, None)
        """
        scale = SettingsReader(data)
        order = [
            name
            for name in scale.get_list("categoryOrder") or []
            if isinstance(name, str)
        ]
        labels = {
            name: label
            for name, label in (scale.get_dict("categoryLabels") or {}).items()
            if isinstance(label, str)
        }
        return {
            **super().deserialize_model(data),
            "interpolation": read_choice(
                scale, "interpolation", get_args(MapInterpolation)
            ),
            "category_colors": read_color_map(scale, "map") or None,
            "category_order": order or None,
            "category_labels": labels or None,
        }


class MapColorLegend(ColorLegend):
    """The key that explains the colors of a map.

    Give one to ``ChoroplethMap(color_legend=...)``. Every setting is optional.
    One that is left as ``None`` is not saved, so Datawrapper uses its own
    default: a legend is shown, above the map (below it on a narrow screen).

    ``position`` puts the legend above, below or in a corner of the map,
    ``size`` sets how long it is in pixels and ``orientation`` which way it
    runs. ``enabled=False`` hides it.

    Numbers in the labels follow ``format``, such as ``0.0``. ``labels`` is
    ``ranges``, ``ruler`` (stepped scales only) or ``custom``. On a smooth scale,
    custom labels are ``label_min``, ``label_max`` and, when the scale has a
    ``range_center``, ``label_center``. On a stepped scale they are
    ``custom_labels``, **one for each step**: with too few, Datawrapper hides the
    legend without a word, so saving raises. ``hide_items`` leaves steps out,
    counting from 0, and only works with custom labels on a stepped scale.

    A text value column is labelled by
    :class:`~datawrapper.MapColorScale`'s ``category_labels`` instead, and listed
    in its ``category_order``.

    Giving ``title`` turns on ``show_title``, and giving any custom label sets
    ``labels`` to ``custom``, unless you give those yourself. A shown legend with
    no title is headed by the value column's name. To change a list, such as
    ``custom_labels``, assign the whole list.

    Examples:
        >>> legend = MapColorLegend(title="Percent", position="below", format="0.0")
        >>> legend.show_title
        True
    """

    #: Whether to show the legend
    enabled: bool | None = Field(default=None, description="Whether to show it")

    #: Where the legend sits
    position: MapLegendPosition | None = Field(
        default=None,
        description="above, below or a corner of the map, such as inside-left-top",
    )

    #: Which way the legend runs
    orientation: MapLegendOrientation | None = Field(
        default=None, description="horizontal or vertical"
    )

    #: Set on a legend read from Datawrapper
    _from_datawrapper: bool = PrivateAttr(default=False)

    @model_validator(mode="after")
    def _note_what_was_read(self, info: ValidationInfo) -> Self:
        """Remember that the legend was read from Datawrapper.

        Args:
            info: What pydantic knows about the check.

        Returns:
            The legend.

        Examples:
            >>> MapColorLegend()._from_datawrapper
            False
        """
        if is_saved(info):
            self._from_datawrapper = True
        return self

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> MapColorLegend(enabled=False)._saved_values()["enabled"]
            False
        """
        return {
            "enabled": self.enabled,
            "position": self.position,
            "orientation": self.orientation,
            **super()._saved_values(),
        }

    def write(self, section: JsonObject) -> None:
        """Write the legend into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.

        Args:
            section: The map's saved ``legends.color`` dictionary. It is changed
                in place.

        Returns:
            None.

        Examples:
            >>> section = {"interactive": True, "size": 170}
            >>> MapColorLegend(size=200).write(section)
            >>> section
            {'interactive': True, 'size': 200}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        for key, value in values.items():
            if value is not None and value != old[key]:
                section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved map legend.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``legends.color`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapColorLegend` from.

        Examples:
            >>> read = MapColorLegend.deserialize_model({"position": "below"})
            >>> read["position"], read["enabled"]
            ('below', None)
        """
        legend = SettingsReader(data)
        return {
            **super().deserialize_model(data),
            "enabled": legend.get_bool("enabled"),
            "position": read_choice(legend, "position", get_args(MapLegendPosition)),
            "orientation": read_choice(
                legend, "orientation", get_args(MapLegendOrientation)
            ),
        }


class MapPlaceLabel(BaseModel):
    """A place name on a map, such as a city, with a symbol at its location.

    Give a list of them to ``ChoroplethMap(place_labels=...)``. ``text``,
    ``longitude`` and ``latitude`` are required. A new label is a ``point`` with
    its text below and to the right of it. ``kind`` can also be ``capital``,
    ``country`` or ``region``. ``align`` says where the text sits: ``t``, ``m``
    or ``b`` for top, middle or bottom, then ``l``, ``c`` or ``r`` for left,
    center or right. Datawrapper draws a label only when ``visible`` is true and
    ``align`` is set. ``inverted`` asks for light text, for a dark background.

    Examples:
        >>> label = MapPlaceLabel(text="Oslo", longitude=10.75, latitude=59.91)
        >>> label.kind, label.align
        ('point', 'br')
    """

    model_config = ConfigDict(strict=True, validate_assignment=True, extra="forbid")

    #: The name to show. ``None`` only on a saved label that has none.
    text: str | None = Field(description="The name to show")

    #: The longitude of the place, from -180 to 180
    longitude: float | None = Field(
        ge=-180, le=180, allow_inf_nan=False, description="The place's longitude"
    )

    #: The latitude of the place, from -90 to 90
    latitude: float | None = Field(
        ge=-90, le=90, allow_inf_nan=False, description="The place's latitude"
    )

    #: The kind of place
    kind: MapPlaceKind | None = Field(
        default="point", description="point, capital, country or region"
    )

    #: Where the text sits, seen from the place
    align: MapPlaceAlignment | None = Field(
        default="br",
        description="Where the text sits, such as tr (top right) or mc (centered)",
    )

    #: Whether to show the label
    visible: bool | None = Field(default=True, description="Whether to show it")

    #: Whether to draw the text in a light color
    inverted: bool | None = Field(
        default=None, description="Whether to use light text, for dark backgrounds"
    )

    #: The label as Datawrapper saved it, or ``None`` for a new one
    _saved: JsonObject | None = PrivateAttr(default=None)

    @field_validator("text", "longitude", "latitude")
    @classmethod
    def _require(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a missing name or location, except on a saved label.

        Args:
            value: The value being checked.
            info: What pydantic knows about the check.

        Returns:
            The value.

        Raises:
            ValueError: If the user gives ``None``.

        Examples:
            >>> MapPlaceLabel(text=None, longitude=0, latitude=0)
            Traceback (most recent call last):
            ...
            pydantic_core._pydantic_core.ValidationError: 1 validation error for MapPlaceLabel
            text
              Value error, a place label needs text, longitude and latitude ...
        """
        if value is None and not is_saved(info):
            raise ValueError("a place label needs text, longitude and latitude")
        return value

    @classmethod
    def read(cls, data: JsonObject) -> Self:
        """Build a label from the way Datawrapper saves it, keeping every setting.

        Args:
            data: One entry of ``labels.places``.

        Returns:
            The label.

        Examples:
            >>> MapPlaceLabel.read({"text": "Oslo", "x": 10.75, "y": 59.91}).kind
        """
        label = cls.model_validate(
            cls.deserialize_model(data), context=FROM_DATAWRAPPER
        )
        label._saved = dict(data)
        return label

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved place label.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: One entry of ``labels.places``.

        Returns:
            The values to build a :class:`MapPlaceLabel` from.

        Examples:
            >>> read = MapPlaceLabel.deserialize_model({"x": 10.75, "align": "tr"})
            >>> read["longitude"], read["align"], read["kind"]
            (10.75, 'tr', None)
        """
        place = SettingsReader(data)
        longitude, latitude = read_number(place, "x"), read_number(place, "y")
        return {
            "text": place.get_str("text"),
            "longitude": longitude
            if longitude is not None and -180 <= longitude <= 180
            else None,
            "latitude": latitude
            if latitude is not None and -90 <= latitude <= 90
            else None,
            "kind": read_choice(place, "type", get_args(MapPlaceKind)),
            "align": read_choice(place, "align", get_args(MapPlaceAlignment)),
            "visible": place.get_bool("visible"),
            "inverted": place.get_bool("inverted"),
        }

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> label = MapPlaceLabel(text="Oslo", longitude=10, latitude=59.5)
            >>> label._saved_values()["x"], label._saved_values()["y"]
            (10, 59.5)
        """
        return {
            "text": self.text,
            "x": None if self.longitude is None else whole(self.longitude),
            "y": None if self.latitude is None else whole(self.latitude),
            "type": self.kind,
            "align": self.align,
            "visible": self.visible,
            "inverted": self.inverted,
        }

    def serialize_model(self) -> JsonObject:
        """Give the label as Datawrapper saves it.

        A loaded label keeps what was not changed, including settings this class
        has no field for. A new one is marked as added by hand (``custom``).

        Returns:
            One entry of ``labels.places``.

        Examples:
            >>> MapPlaceLabel(text="Oslo", longitude=10, latitude=59).serialize_model()
            {'text': 'Oslo', 'x': 10, 'y': 59, 'type': 'point', 'align': 'br', 'visible': True, 'custom': True}
        """
        values = self._saved_values()
        if self._saved is None:
            new = {key: value for key, value in values.items() if value is not None}
            return {**new, "custom": True}
        entry = dict(self._saved)
        old = self.read(self._saved)._saved_values()
        for key, value in values.items():
            if value == old[key]:
                continue
            if value is None:
                entry.pop(key, None)
            else:
                entry[key] = value
        return entry


class MapInset(BaseModel):
    """The small map in a corner that shows where the main map is.

    Give one to ``ChoroplethMap(inset_map=...)``. It is shown unless you set
    ``enabled=False``. A setting left as ``None`` is not saved, so Datawrapper
    uses its own default: a flat (``region``) inset at the bottom left.

    ``kind`` is ``region`` (a flat map of the area) or ``globe``. ``position`` is
    the corner, ``size`` its width in pixels, and ``offset_x`` and ``offset_y``
    move it in from that corner, as a percentage of the map. ``inner_borders``
    draws the region borders inside a flat inset.

    A flat inset is drawn only on a map that is cropped (``map_view="crop"``) or
    that readers can zoom (``zoomable=True``). If it can only be zoomed, the inset
    appears once a reader zooms in. A globe on a map that covers a small area is
    always drawn; on one covering a large area, such as the world or the United
    States, it follows the same rule as a flat inset.

    Examples:
        >>> inset = MapInset(kind="globe", position="top-right")
        >>> inset.enabled
        True
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Whether to show the inset
    enabled: bool | None = Field(default=True, description="Whether to show it")

    #: A flat map or a globe
    kind: MapInsetKind | None = Field(default=None, description="region or globe")

    #: The corner it sits in
    position: MapInsetPosition | None = Field(
        default=None,
        description="top-left, top-right, bottom-left or bottom-right",
    )

    #: Its width in pixels
    size: float | None = Field(
        default=None, gt=0, allow_inf_nan=False, description="Its width in pixels"
    )

    #: How far it sits from the side, as a percentage of the map
    offset_x: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The distance from the side, as a percentage of the map",
    )

    #: How far it sits from the top or bottom, as a percentage of the map
    offset_y: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The distance from the top or bottom, as a percentage of the map",
    )

    #: Whether a flat inset draws the borders between regions
    inner_borders: bool | None = Field(
        default=None, description="Whether a flat inset draws region borders"
    )

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> MapInset(size=100.0)._saved_values()["size"]
            100
        """
        return {
            "enabled": self.enabled,
            "type": self.kind,
            "position": self.position,
            "size": None if self.size is None else whole(self.size),
            "offsetX": None if self.offset_x is None else whole(self.offset_x),
            "offsetY": None if self.offset_y is None else whole(self.offset_y),
            "innerBorders": self.inner_borders,
        }

    def write(self, section: JsonObject) -> None:
        """Write the inset into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.

        Args:
            section: The map's saved ``miniMap`` dictionary. It is changed in
                place.

        Returns:
            None.

        Examples:
            >>> section = {"enabled": False, "size": "120"}
            >>> MapInset(size=120).write(section)
            >>> section
            {'enabled': True, 'size': '120'}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        for key, value in values.items():
            if value is not None and value != old[key]:
                section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved inset map.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``miniMap`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapInset` from.

        Examples:
            >>> read = MapInset.deserialize_model({"type": "globe"})
            >>> read["kind"], read["enabled"]
            ('globe', None)
        """
        inset = SettingsReader(data)
        return {
            "enabled": inset.get_bool("enabled"),
            "kind": read_choice(inset, "type", get_args(MapInsetKind)),
            "position": read_choice(inset, "position", get_args(MapInsetPosition)),
            "size": read_size(inset, "size"),
            "offset_x": read_number(inset, "offsetX"),
            "offset_y": read_number(inset, "offsetY"),
            "inner_borders": inset.get_bool("innerBorders"),
        }


def inset_is_hidden(visualize: JsonObject) -> bool:
    """Say whether a map's flat inset is switched on but would never be drawn.

    Datawrapper draws a flat inset only on a cropped or zoomable map. A globe is
    left alone, because whether it needs that depends on the size of the base map.

    Args:
        visualize: The map's ``visualize`` settings.

    Returns:
        ``True`` when there is a flat inset that cannot show.

    Examples:
        >>> inset_is_hidden({"miniMap": {"enabled": True}})
        True
        >>> inset_is_hidden({"miniMap": {"enabled": True}, "zoomable": True})
        False
    """
    inset = visualize.get("miniMap")
    if not isinstance(inset, dict) or not inset.get("enabled"):
        return False
    # An old map with no view is cropped when it hides empty regions.
    cropped = visualize.get("mapView") == "crop" or (
        "mapView" not in visualize and bool(visualize.get("hide-empty-regions"))
    )
    return (
        inset.get("type") != "globe" and not cropped and not visualize.get("zoomable")
    )
