"""The inset map of a locator map, and the older region highlight."""

import json
import math
from pathlib import Path
from typing import ClassVar, Literal

from pydantic import Field, field_validator

from .custom_basemap import CustomBasemap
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
from .settings import InitData, JsonObject, JsonValue, SettingsReader

#: What the inset shows: the globe, a region's outline, or an imported shape
InsetKind = Literal["globe", "boundary", "custom"]
#: The corner of the map the inset sits in
InsetPosition = Literal["top-left", "top-right", "bottom-left", "bottom-right"]


def _read_label(reader: SettingsReader, key: str) -> str | bool | None:
    """Read a label, which can be ``False`` for none.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The text, ``False``, or ``None``.

    Examples:
        >>> _read_label(SettingsReader({"a": False}), "a")
        False
    """
    if reader.get(key) is False:
        return False
    return reader.get_str(key)


class InsetBoundary(MarkerPart):
    """A region from OpenStreetMap, such as a country or a state.

    Datawrapper's editor finds these when you pick a region. These values alone do
    not draw it: the outline's shape is kept in a separate file. Give the shape
    as ``LocatorInset(outline=...)``, or choose the region in the editor.

    Examples:
        >>> InsetBoundary(osm_id=62422, name="Berlin").to_json()
        {'osm_id': 62422, 'name': 'Berlin'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "osm_id": setting(read_scalar, "osm_id"),
        "type": setting(read_text, "type"),
        "admin_level": setting(read_amount, "admin_level"),
        "level": setting(read_amount, "level"),
        "min_zoom": setting(read_amount, "min_zoom"),
        "land_area": setting(read_scalar, "land_area"),
        "name": setting(read_text, "name"),
        "name_en": setting(read_text, "name_en"),
        "name_de": setting(read_text, "name_de"),
        "localname": setting(read_text, "localname"),
        "label": setting(_read_label, "label"),
        "parent_id": setting(read_scalar, "parent_id"),
        "children": setting(read_text, "children"),
        "bbox": setting(read_json, "bbox"),
        "bbox2": setting(read_json, "bbox2"),
        "id": setting(read_scalar, "id"),
        "imported": setting(read_flag, "imported"),
        "customised_props": setting(read_json, "customisedProps"),
        "extra": setting(read_flag, "extra"),
        "has_inner_borders": setting(read_flag, "hasInnerBorders"),
    }

    #: OpenStreetMap's number for the region
    osm_id: float | str | None = Field(
        default=None, description="OpenStreetMap's number for the region"
    )
    #: The kind of boundary, such as ``"administrative"``
    type: str | None = Field(
        default=None, description="The kind of boundary, such as administrative"
    )
    #: OpenStreetMap's level:
    #: 2 for a country, 4 for a state
    admin_level: float | None = Field(
        default=None,
        description="OpenStreetMap's level: 2 for a country, 4 for a state",
    )
    #: How deep the region is under others
    level: float | None = Field(
        default=None, description="How deep the region is under others"
    )
    #: The closest zoom the outline is drawn from
    min_zoom: float | None = Field(
        default=None, description="The closest zoom the outline is drawn from"
    )
    #: An area measure or kind, as the source saved it
    land_area: float | str | None = Field(
        default=None, description="An area measure or kind, as the source saved it"
    )
    #: The name in the local language
    name: str | None = Field(default=None, description="The name in the local language")
    #: The English name
    name_en: str | None = Field(default=None, description="The English name")
    #: The German name
    name_de: str | None = Field(default=None, description="The German name")
    #: Another local name
    localname: str | None = Field(default=None, description="Another local name")
    #: The label drawn with the region, or ``False``
    label: str | Literal[False] | None = Field(
        default=None, description="The label drawn with the region. False draws none"
    )
    #: The ``osm_id`` of the region this one is in
    parent_id: float | str | None = Field(
        default=None, description="The osm_id of the region this one is in"
    )
    #: The regions inside, as saved
    children: str | None = Field(
        default=None, description="The regions inside, as saved"
    )
    #: The box around the region, or its outline as GeoJSON text
    bbox: JsonValue = Field(
        default=None,
        description="The box around the region, or its outline as GeoJSON text",
    )
    #: The box around the region as four numbers
    bbox2: JsonValue = Field(
        default=None, description="The box around the region as four numbers"
    )
    #: Another number for the region
    id: float | str | None = Field(
        default=None, description="Another number for the region"
    )
    #: Whether the shape was imported by hand
    imported: bool | None = Field(
        default=None, description="Whether the shape was imported by hand"
    )
    #: Which values Datawrapper set by hand
    customised_props: JsonValue = Field(
        default=None, description="Which values Datawrapper set by hand"
    )
    #: Whether the region was added by Datawrapper, not OpenStreetMap
    extra: bool | None = Field(
        default=None,
        description="Whether the region was added by Datawrapper, not OpenStreetMap",
    )
    #: Whether borders inside the region are drawn
    has_inner_borders: bool | None = Field(
        default=None, description="Whether borders inside the region are drawn"
    )


class HighlightedRegion(InsetBoundary):
    """The region of the older highlight setting. It has the same values.

    Examples:
        >>> HighlightedRegion(name="Berlin").to_json()
        {'name': 'Berlin'}
    """


class LocatorInset(SavedSection):
    """The small map in a corner that shows where the main map is.

    ``kind="globe"`` draws a globe. ``kind="boundary"`` draws the outline of a
    region: give its shape as ``outline``, GeoJSON or TopoJSON polygons, and it
    is uploaded when the map is saved. Giving ``outline`` sets ``kind`` to
    ``"boundary"``, turns the inset on unless ``enabled`` is given, and works
    out ``bounds``. Each polygon keeps its own border, so to outline a region
    made of several, such as a country's states, pass it already merged into
    one. Setting another ``kind`` drops the outline. Without ``outline``, a ``"boundary"`` inset only draws for a
    region chosen in Datawrapper's editor. ``kind="custom"`` draws a shape
    imported in the editor, which the library cannot upload.

    Examples:
        >>> section: JsonObject = {}
        >>> LocatorInset(enabled=True, kind="globe").write(section)
        >>> section
        {'enabled': True, 'opt': 'globe'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "kind": setting(read_one_of(InsetKind), "opt"),
        "position": setting(read_one_of(InsetPosition), "position"),
        "offset_x": setting(read_length, "offsetX"),
        "offset_y": setting(read_length, "offsetY"),
        "size": setting(read_length, "size"),
        "label": setting(read_text, "label"),
        "color": setting(read_text, "color"),
    }

    #: Whether the inset shows
    enabled: bool | None = Field(
        default=None, description="Whether to show the inset, a small overview map"
    )
    #: A globe, a region's outline or an imported shape
    kind: InsetKind | None = Field(
        default=None,
        description="What the inset shows: globe, boundary (the outline of a region) or custom (a shape you give in outline)",
    )
    #: The corner it sits in
    position: InsetPosition | None = Field(
        default=None,
        description="The corner the inset sits in: top-left, top-right, bottom-left or bottom-right",
    )
    #: How far in from the side, as a percentage of the map's width
    offset_x: float | None = Field(
        default=None,
        ge=0,
        description="How far in from the side, as a percentage of the map's width",
    )
    #: How far in from the top or bottom, as a percentage of the map's height
    offset_y: float | None = Field(
        default=None,
        ge=0,
        description="How far in from the top or bottom, as a percentage of the map's height",
    )
    #: The width in pixels
    size: float | None = Field(
        default=None, ge=0, description="The width of the inset, in pixels"
    )
    #: Text drawn on the inset
    label: str | None = Field(default=None, description="Text drawn on the inset")
    #: The inset's fill color
    color: str | None = Field(default=None, description="The inset's fill color")
    #: The region a ``"boundary"`` inset outlines, as chosen in the editor
    bounds: InsetBoundary | None = Field(
        default=None,
        description="The region a boundary inset outlines, as chosen in the editor",
    )
    #: The shape to outline:
    #: a ``CustomBasemap``, a dictionary or a file path. It is uploaded, and not read
    #: back from Datawrapper
    outline: CustomBasemap | None = Field(
        default=None,
        description="The shape to outline: a CustomBasemap, a dictionary or a file path. It is uploaded, and not read back from Datawrapper",
    )

    @field_validator("outline", mode="before")
    @classmethod
    def convert_outline(cls, value: object) -> object:
        """Read a dictionary or a file path as shapes.

        Args:
            value: A ``CustomBasemap``, a dictionary, a path or ``None``.

        Returns:
            The ``CustomBasemap``, or anything else unchanged.

        Raises:
            ValueError: If the shapes are not polygons in longitude and latitude.

        Examples:
            >>> LocatorInset.convert_outline(None) is None
            True
        """
        if isinstance(value, dict | str | Path):
            return CustomBasemap(value)
        return value

    def model_post_init(self, _context: object, /) -> None:
        """Set up the inset for an outline it was built with.

        Args:
            _context: What pydantic was given to check with. It is not used.

        Returns:
            None.

        Raises:
            ValueError: If ``kind`` is not ``"boundary"`` and there is an outline.

        Examples:
            >>> ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
            >>> inset = LocatorInset(outline={"type": "Polygon", "coordinates": [ring]})
            >>> inset.kind, inset.enabled, inset.bounds.bbox2
            ('boundary', True, [0, 0, 1, 1])
        """
        if self.outline is None:
            return
        if self.kind not in (None, "boundary"):
            raise ValueError(
                f'An outline is drawn by kind="boundary", not {self.kind!r}.'
            )
        self._use_outline(keep_bounds=True)

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field. A new outline brings new bounds.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> inset = LocatorInset(kind="globe")
            >>> ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
            >>> inset.outline = {"type": "Polygon", "coordinates": [ring]}
            >>> inset.kind
            'boundary'
        """
        super().__setattr__(name, value)
        if name == "outline" and self.outline is not None:
            self._use_outline(keep_bounds=False)
        elif name == "kind" and self.kind != "boundary" and self.outline:
            super().__setattr__("outline", None)

    def _use_outline(self, *, keep_bounds: bool) -> None:
        """Set the settings that make Datawrapper draw the outline.

        Args:
            keep_bounds: Whether to keep ``bounds`` that are already there.

        Returns:
            None.

        Examples:
            >>> ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
            >>> inset = LocatorInset(
            ...     outline={"type": "Polygon", "coordinates": [ring]},
            ...     bounds=InsetBoundary(name="Here"),
            ... )
            >>> inset.bounds.name
            'Here'
        """
        assert self.outline is not None
        self.kind = "boundary"
        if self.enabled is None:
            self.enabled = True
        if keep_bounds and self.bounds is not None:
            return
        west, south, east, north = self.outline.bounds()
        # West is greater than east across 180 degrees. A wide box gets points
        # along its top and bottom, so no edge is read the other way round.
        width = east - west + (360 if east < west else 0)
        steps = max(1, math.ceil(width / 90))
        across = [west + width * step / steps for step in range(1, steps)]
        longitudes = [west, *(x - 360 if x > 180 else x for x in across), east]
        ring = [
            [west, south],
            *([x, north] for x in longitudes),
            *([x, south] for x in reversed(longitudes)),
        ]
        names = self.outline.values("name")
        name = names[0] if len(names) == 1 else None
        self.bounds = InsetBoundary(
            bbox=json.dumps(
                {"type": "Polygon", "coordinates": [ring]}, separators=(",", ":")
            ),
            bbox2=[west, south, east, north],
            name=name if isinstance(name, str) else None,
        )

    def write(self, section: JsonObject) -> None:
        """Write the inset into the saved dictionary.

        Args:
            section: The saved ``miniMap``. It is changed in place.

        Returns:
            None.

        Examples:
            >>> section: JsonObject = {}
            >>> LocatorInset(bounds=InsetBoundary(name="Oslo")).write(section)
            >>> section
            {'bounds': {'name': 'Oslo'}}
        """
        super().write(section)
        if self.bounds is not None:
            section["bounds"] = self.bounds.to_json()

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved inset.

        Args:
            data: The saved ``miniMap``.

        Returns:
            The values to build the inset from.

        Examples:
            >>> LocatorInset.deserialize_model({})["bounds"] is None
            True
        """
        values = super().deserialize_model(data)
        bounds = data.get("bounds")
        values["bounds"] = (
            InsetBoundary.read_json(bounds) if isinstance(bounds, dict) else None
        )
        return values


class RegionHighlight(SavedSection):
    """The older way to color in a region, saved as ``highlight``.

    Datawrapper's editor turns it into an area marker. For a new map, use an
    ``AreaMarker``.

    Examples:
        >>> section: JsonObject = {}
        >>> RegionHighlight(enabled=True, color="#dddddd").write(section)
        >>> section
        {'enabled': True, 'color': '#dddddd'}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": setting(read_flag, "enabled"),
        "color": setting(read_text, "color"),
        "stroke": setting(read_text, "stroke"),
    }

    #: Whether the region is colored in
    enabled: bool | None = Field(
        default=None, description="Whether the region is colored in"
    )
    #: The fill color
    color: str | None = Field(
        default=None, description="The color that fills the region"
    )
    #: The outline color
    stroke: str | None = Field(
        default=None, description="The color of the region's outline"
    )
    #: The region
    region: HighlightedRegion | None = Field(
        default=None, description="The region to color in, as a HighlightedRegion"
    )

    def write(self, section: JsonObject) -> None:
        """Write the highlight into the saved dictionary.

        Args:
            section: The saved ``highlight``. It is changed in place.

        Returns:
            None.

        Examples:
            >>> section: JsonObject = {}
            >>> RegionHighlight(region=HighlightedRegion(name="Oslo")).write(section)
            >>> section
            {'region': {'name': 'Oslo'}}
        """
        super().write(section)
        if self.region is not None:
            section["region"] = self.region.to_json()

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved highlight.

        Args:
            data: The saved ``highlight``.

        Returns:
            The values to build the highlight from.

        Examples:
            >>> RegionHighlight.deserialize_model({})["region"] is None
            True
        """
        values = super().deserialize_model(data)
        region = data.get("region")
        values["region"] = (
            HighlightedRegion.read_json(region) if isinstance(region, dict) else None
        )
        return values


__all__ = [
    "HighlightedRegion",
    "InsetBoundary",
    "InsetKind",
    "InsetPosition",
    "LocatorInset",
    "RegionHighlight",
]
