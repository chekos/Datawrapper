"""The inset map of a locator map, and the older region highlight."""

from typing import ClassVar, Literal

from pydantic import Field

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
    not draw it: the editor also saves the outline's shape in a separate file,
    which the library cannot write. Choose the region in the editor.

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
    osm_id: float | str | None = None
    #: The kind of boundary, such as ``"administrative"``
    type: str | None = None
    #: OpenStreetMap's level: 2 for a country, 4 for a state
    admin_level: float | None = None
    #: How deep the region is under others
    level: float | None = None
    #: The closest zoom the outline is drawn from
    min_zoom: float | None = None
    #: An area measure or kind, as the source saved it
    land_area: float | str | None = None
    #: The name in the local language
    name: str | None = None
    #: The English name
    name_en: str | None = None
    #: The German name
    name_de: str | None = None
    #: Another local name
    localname: str | None = None
    #: The label drawn with the region, or ``False``
    label: str | Literal[False] | None = None
    #: The ``osm_id`` of the region this one is in
    parent_id: float | str | None = None
    #: The regions inside, as saved
    children: str | None = None
    #: The box around the region, or its outline as GeoJSON text
    bbox: JsonValue = None
    #: The box around the region as four numbers
    bbox2: JsonValue = None
    #: Another number for the region
    id: float | str | None = None
    #: Whether the shape was imported by hand
    imported: bool | None = None
    #: Which values Datawrapper set by hand
    customised_props: JsonValue = None
    #: Whether the region was added by Datawrapper, not OpenStreetMap
    extra: bool | None = None
    #: Whether borders inside the region are drawn
    has_inner_borders: bool | None = None


class HighlightedRegion(InsetBoundary):
    """The region of the older highlight setting. It has the same values.

    Examples:
        >>> HighlightedRegion(name="Berlin").to_json()
        {'name': 'Berlin'}
    """


class LocatorInset(SavedSection):
    """The small map in a corner that shows where the main map is.

    ``kind="globe"`` draws a globe and works from the library. ``kind="boundary"``
    draws the outline of ``bounds``, but only for a region chosen in Datawrapper's
    editor: setting it through the API publishes the map without the outline,
    because the editor keeps the shape in a separate file. ``kind="custom"`` draws
    a shape imported in the editor, which the library cannot upload.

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
    enabled: bool | None = None
    #: A globe, a region's outline or an imported shape
    kind: InsetKind | None = None
    #: The corner it sits in
    position: InsetPosition | None = None
    #: How far in from the side, as a percentage of the map's width
    offset_x: float | None = Field(default=None, ge=0)
    #: How far in from the top or bottom, as a percentage of the map's height
    offset_y: float | None = Field(default=None, ge=0)
    #: The width in pixels
    size: float | None = Field(default=None, ge=0)
    #: Text drawn on the inset
    label: str | None = None
    #: The inset's fill color
    color: str | None = None
    #: The region a ``"boundary"`` inset outlines, as chosen in the editor
    bounds: InsetBoundary | None = None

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
    enabled: bool | None = None
    #: The fill color
    color: str | None = None
    #: The outline color
    stroke: str | None = None
    #: The region
    region: HighlightedRegion | None = None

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
