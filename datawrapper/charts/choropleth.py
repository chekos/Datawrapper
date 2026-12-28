"""Datawrapper's choropleth map: the chart type ``d3-maps-choropleth``.

This module holds :class:`ChoroplethMap`, which colors the regions of a
Datawrapper base map from a table.
"""

import csv
import io
import os
from collections.abc import Callable, Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import ClassVar, Literal, Self, get_args

import pandas as pd
from pydantic import ConfigDict, Field, PrivateAttr, field_validator

from datawrapper.__main__ import Datawrapper
from datawrapper.chart_data import ChartDataReader

from .base import BaseChart
from .models.colors import FROM_DATAWRAPPER, read_number, whole
from .models.maps import (
    MapColorLegend,
    MapColorScale,
    MapInset,
    MapLegendOrientation,
    MapPatternLegend,
    MapPatterns,
    MapPlaceLabel,
    convert_old_legend,
    inset_is_hidden,
)
from .models.regions import RegionCheck, RegionReport
from .models.settings import (
    InitData,
    JsonObject,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import StoredConnectorTextAnnotation, TextAnnotation
from .models.transforms import Transform
from .removals import SavedSettings
from .serializers import ModelListSerializer

#: Whether the map shows the whole base map or is cut to the regions with data.
MapView = Literal["full", "crop"]

#: The corner the zoom buttons sit in: top or bottom, then left or right.
ZoomButtonPosition = Literal["tl", "tr", "bl", "br"]

#: Where a map that is narrower than its space sits.
MapAlignment = Literal["left", "center", "right"]

#: The names of the column choices in ``axes``, by field name.
_COLUMN_AXES = {
    "key_column": "keys",
    "value_column": "values",
    "label_column": "labels",
    "pattern_column": "pattern",
}

#: The names of the tooltip settings, by field name.
_TOOLTIP_KEYS = {
    "tooltip_enabled": "enabled",
    "tooltip_title": "title",
    "tooltip_body": "body",
    "tooltip_sticky": "sticky",
}

#: The names of the plain ``visualize`` settings, by field name.
_VISUALIZE_KEYS = {
    "basemap": "basemap",
    "basemap_key": "map-key-attr",
    "map_view": "mapView",
    "crop_padding": "mapViewCropPadding",
    "hide_empty_regions": "hide-empty-regions",
    "zoomable": "zoomable",
    "zoom_button_position": "zoom-button-pos",
    "max_map_height": "max-map-height",
    "map_padding": "map-padding",
    "map_align": "map-align",
    "hide_region_borders": "hide-region-borders",
}


def _read_text(reader: SettingsReader, key: str) -> str | None:
    """Read a saved setting that holds text.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The text, or ``None`` when the value is not text.

    Examples:
        >>> _read_text(SettingsReader({"a": "x"}), "a")
        'x'
    """
    return reader.get_str(key)


def _read_flag(reader: SettingsReader, key: str) -> bool | None:
    """Read a saved yes or no, which some maps hold as text.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        ``True`` or ``False``, or ``None`` when the value is neither.

    Examples:
        >>> _read_flag(SettingsReader({"a": "true"}), "a")
        True
    """
    text = reader.get_str(key)
    if text in ("true", "false"):
        return text == "true"
    return reader.get_bool(key)


def _read_amount(reader: SettingsReader, key: str) -> int | float | None:
    """Read a saved number, which some maps hold as text.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The number, or ``None`` when there is none.

    Examples:
        >>> _read_amount(SettingsReader({"a": "1.9", "b": 2.0}), "a")
        1.9
    """
    number = read_number(reader, key)
    return None if number is None else whole(number)


def _read_orientation(reader: SettingsReader, key: str) -> str | None:
    """Read which way legends run.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        ``"horizontal"`` or ``"vertical"``, or ``None``.

    Examples:
        >>> _read_orientation(SettingsReader({"a": "vertical"}), "a")
        'vertical'
    """
    value = reader.get_str(key)
    return value if value in get_args(MapLegendOrientation) else None


@dataclass(frozen=True)
class _Setting:
    """Where a setting is saved in ``visualize``, and how it is read.

    Attributes:
        read_value: Reads the value from the dictionary that holds it.
        path: The names that lead to it.

    Examples:
        >>> setting = _Setting(_read_amount, ("labels", "max"))
        >>> setting.read(SettingsReader({"labels": {"max": "3"}}))
        3
    """

    read_value: Callable[[SettingsReader, str], object]
    path: tuple[str, ...]

    def read(self, visualize: SettingsReader) -> object:
        """Read the setting.

        Args:
            visualize: The ``visualize`` settings.

        Returns:
            The value, or ``None`` when it is missing or cannot be read.

        Examples:
            >>> _Setting(_read_text, ("x-grid",)).read(SettingsReader({}))
        """
        for name in self.path[:-1]:
            visualize = visualize.section(name)
        return self.read_value(visualize, self.path[-1])

    def write(self, visualize: JsonObject, value: JsonValue) -> None:
        """Write the setting, unless what is saved already means the same.

        Args:
            visualize: The ``visualize`` settings. They are changed in place.
            value: The value to save.

        Returns:
            None.

        Examples:
            >>> visualize: JsonObject = {"min-label-zoom": "1.9"}
            >>> _Setting(_read_amount, ("min-label-zoom",)).write(visualize, 1.9)
            >>> visualize
            {'min-label-zoom': '1.9'}
        """
        if self.read(SettingsReader(visualize)) != value:
            writable_section(visualize, *self.path[:-1])[self.path[-1]] = value


#: Settings that keep the way they were saved until they are changed, by field name
_OTHER_SETTINGS = {
    "avoid_label_overlap": _Setting(_read_flag, ("avoid-label-overlap",)),
    "label_format": _Setting(_read_text, ("map-label-format",)),
    "min_label_zoom": _Setting(_read_amount, ("min-label-zoom",)),
    "max_labels": _Setting(_read_amount, ("labels", "max")),
    "combined_legend_orientation": _Setting(
        _read_orientation, ("legends", "combined", "orientation")
    ),
    "tooltip_migrated": _Setting(_read_flag, ("tooltip", "migrated")),
    "basemap_filename": _Setting(_read_text, ("basemapFilename",)),
    "basemap_projection": _Setting(_read_text, ("basemapProjection",)),
    "basemap_regions": _Setting(_read_text, ("basemapRegions",)),
    "basemap_show_extra_options": _Setting(_read_flag, ("basemapShowExtraOptions",)),
    "uploaded_extent_padding": _Setting(_read_flag, ("layers", "extent", "padding")),
    "uploaded_inner_borders": _Setting(_read_text, ("layers", "innerborders")),
    "chart_type_set": _Setting(_read_flag, ("chart-type-set",)),
    "map_type_set": _Setting(_read_flag, ("map-type-set",)),
    "max_height": _Setting(_read_amount, ("max-height",)),
    "x_grid": _Setting(_read_text, ("x-grid",)),
    "map_key_auto": _Setting(_read_flag, ("map-key-auto",)),
    "map_key_format": _Setting(_read_text, ("map-key-format",)),
    "map_key_stops": _Setting(_read_text, ("map-key-stops",)),
    "map_key_title": _Setting(_read_text, ("map-key-title",)),
}

#: The values that mean "no format was chosen" for each column format setting.
_DEFAULT_FORMATS: dict[str, tuple[str | int, ...]] = {
    "type": ("auto",),
    "number-format": ("auto", "-"),
    "number-divisor": (0,),
    "number-prepend": ("",),
    "number-append": ("",),
}


def _inset_settings(visualize: JsonObject) -> tuple[object, ...]:
    """Copy the settings that decide whether an inset map is drawn.

    Args:
        visualize: The map's ``visualize`` settings.

    Returns:
        The inset, and the settings for zoom and cropping.

    Examples:
        >>> _inset_settings({"zoomable": True})
        (None, True, None, None)
    """
    names = ("miniMap", "zoomable", "mapView", "hide-empty-regions")
    return tuple(deepcopy(visualize.get(name)) for name in names)


def _pattern_values(data: object, column: str) -> list[tuple[str, ...]]:
    """Give each value of the pattern column, leaving out blank cells.

    A whole number held as a decimal, such as ``1.0``, is also given without the
    ``.0``, because Datawrapper reads it that way from a column of numbers.

    Args:
        data: The map's data: a DataFrame or a list of rows.
        column: The pattern column.

    Returns:
        The ways of writing each value, the one in the data first. Empty when
        there is no such column.

    Examples:
        >>> _pattern_values([{"a": 1.0}, {"a": ""}, {"a": "x"}, {"a": 1.0}], "a")
        [('1.0', '1'), ('x',)]
    """
    frame = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    if column not in frame.columns:
        return []
    values: dict[tuple[str, ...], None] = {}
    for value in frame[column].dropna().tolist():
        text = str(value)
        if not text:
            continue
        if isinstance(value, float) and value.is_integer():
            values[(text, str(int(value)))] = None
        else:
            values[(text,)] = None
    return list(values)


class ChoroplethMap(BaseChart):
    """Datawrapper's choropleth map.

    A choropleth map colors the regions of a base map, such as the states of
    a country, from a table. Each row names a region with its key and gives it
    a value. Name the base map with ``basemap``, the column of region keys with
    ``key_column`` and the column of values with ``value_column``.

    A setting left as ``None`` is not saved, so Datawrapper uses its own
    default. ``color_scale`` takes a :class:`~datawrapper.MapColorScale` that
    says how values become colors, and ``color_legend`` a
    :class:`~datawrapper.MapColorLegend` for the key that explains them.
    ``place_labels`` takes a :class:`~datawrapper.MapPlaceLabel` for each place
    name, and ``inset_map`` a :class:`~datawrapper.MapInset` for the small map in
    a corner. ``patterns`` takes a :class:`~datawrapper.MapPatterns` for stripes
    over the regions named in ``pattern_column``, and ``pattern_legend`` a
    :class:`~datawrapper.MapPatternLegend` for the key to them. Settings the class
    has no field for are kept as they are when a map is loaded and saved.

    A key that does not match the base map leaves its region gray, without any
    message. :meth:`check_regions` lists what did not match.

    Datawrapper draws one kind of label: text from ``label_column``, or place
    labels. Giving either one turns it on.

    A map that still uses Datawrapper's old ``legend`` setting has it turned into
    ``legends`` when it is loaded, as Datawrapper does when it draws it.

    The data of a loaded map is kept as written, row by row and cell by cell, so
    a column of numbers such as ``"20.50"`` is read as text.

    On a new map the key column is saved as text, so that leading zeros (as in
    ``01001``) are kept. Give the column another format in ``transformations``
    to change that.

    Examples:
        >>> chart = ChoroplethMap(
        ...     basemap="us-states",
        ...     basemap_key="NAME",
        ...     key_column="state",
        ...     value_column="rate",
        ... )
        >>> saved = chart.serialize_model()["metadata"]
        >>> saved["axes"]
        {'keys': 'state', 'values': 'rate'}
        >>> saved["data"]["column-format"]
        {'state': {'type': 'text'}}
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        arbitrary_types_allowed=True,
        validate_assignment=True,
        validate_default=True,
        use_enum_values=True,
        json_schema_extra={
            "examples": [
                {
                    "chart-type": "d3-maps-choropleth",
                    "title": "Unemployment by state",
                    "data": [{"state": "Alabama", "rate": 3.5}],
                    "basemap": "us-states",
                    "basemap-key": "NAME",
                    "key-column": "state",
                    "value-column": "rate",
                }
            ]
        },
    )

    #: Keeps every row and cell, so that saving a loaded map never rewrites a
    #: region key (a number column with an empty cell would turn "36061" into
    #: "36061.0") or moves the rows that data corrections point at
    data_reader: ClassVar[ChartDataReader] = ChartDataReader(exact=True)

    #: Set once ``map_view`` is assigned, so a view you asked for is never changed
    _view_assigned: bool = PrivateAttr(default=False)

    #: Set once this object has created its map, which stays a new map
    _created_here: bool = PrivateAttr(default=False)

    #: Set while Datawrapper still holds the old ``legend`` setting of this map
    _old_legend: bool = PrivateAttr(default=False)

    #: The settings that decide whether the inset draws, as read from Datawrapper
    _inset_as_read: tuple[object, ...] | None = PrivateAttr(default=None)

    #: Set while noting what the fields write, when nothing is checked
    _noting: bool = PrivateAttr(default=False)

    #: The settings that decide the step labels, as read from Datawrapper
    _labels_as_read: tuple[object, ...] | None = PrivateAttr(default=None)

    #: The pattern column of a map that was read with patterns of its own, which
    #: is ``""`` when it had none, or ``None`` for a map without patterns
    _column_as_read: str | None = PrivateAttr(default=None)

    #: Set when the map was read with patterns switched on and no column for them
    _no_column_as_read: bool = PrivateAttr(default=False)

    #: The patterns that came with a map read from Datawrapper
    _patterns_as_read: MapPatterns | None = PrivateAttr(default=None)

    #: The patterns, their column and its values when they were last saved
    #: switched on
    _patterns_saved: tuple[MapPatterns, str, frozenset[tuple[str, ...]]] | None = (
        PrivateAttr(default=None)
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-maps-choropleth"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-maps-choropleth",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Base map and columns
    #

    #: Datawrapper's name for the base map, such as ``"us-states"``
    basemap: str | None = Field(
        default=None,
        description="Datawrapper's name for the base map, such as 'us-states'",
    )

    #: The kind of region key the base map is matched on, such as ``"NAME"``
    basemap_key: str | None = Field(
        default=None,
        alias="basemap-key",
        description=(
            "The kind of region key the base map is matched on, such as 'NAME'. "
            "The names differ from one base map to the next"
        ),
    )

    #: The column with each region's key
    key_column: str | None = Field(
        default=None,
        alias="key-column",
        description="The column with each region's key",
    )

    #: The column with the values that color the regions
    value_column: str | None = Field(
        default=None,
        alias="value-column",
        description="The column with the values that color the regions",
    )

    #: The column with the text to label regions with
    label_column: str | None = Field(
        default=None,
        alias="label-column",
        description="The column with the text to label regions with",
    )

    #: The column that says which regions get a pattern
    pattern_column: str | None = Field(
        default=None,
        alias="pattern-column",
        description="The column that says which regions get a pattern",
    )

    #
    # Colors
    #

    #: How values become colors
    color_scale: MapColorScale | None = Field(
        default=None,
        alias="color-scale",
        description=(
            "How values become colors. None leaves Datawrapper's own colors, or "
            "those the map already has"
        ),
    )

    #: The key that explains the colors
    color_legend: MapColorLegend | None = Field(
        default=None,
        alias="color-legend",
        description=(
            "The key that explains the colors. None leaves Datawrapper's own, or "
            "the one the map already has"
        ),
    )

    #
    # Patterns
    #

    #: The stripes drawn over some regions
    patterns: MapPatterns | None = Field(
        default=None,
        description=(
            "Stripes over some regions, chosen by pattern_column. None leaves "
            "those the map already has, or none"
        ),
    )

    #: The key that explains the patterns
    pattern_legend: MapPatternLegend | None = Field(
        default=None,
        alias="pattern-legend",
        description=(
            "The key that explains the patterns. None leaves Datawrapper's own, or "
            "the one the map already has"
        ),
    )

    #
    # Place labels and inset map
    #

    #: Place names drawn on the map
    # Dictionaries are turned into label objects by the validator below.
    place_labels: Sequence[MapPlaceLabel] = Field(
        default_factory=list,
        alias="place-labels",
        description=(
            "Place names drawn on the map. An empty list removes the saved ones. "
            "Not to be used with label_column"
        ),
    )

    #: The small map in a corner that shows where the map is
    inset_map: MapInset | None = Field(
        default=None,
        alias="inset-map",
        description=(
            "The small map in a corner. None leaves the one the map already has, "
            "or none"
        ),
    )

    #
    # Tooltips
    #

    #: Whether a box of details shows over a region
    tooltip_enabled: bool | None = Field(
        default=None,
        alias="tooltip-enabled",
        description="Whether to show tooltips",
    )

    #: The tooltip's title, such as ``"{{ state }}"``
    tooltip_title: str | None = Field(
        default=None,
        alias="tooltip-title",
        description="Tooltip title format",
    )

    #: The tooltip's text, such as ``"{{ rate }}%"``
    tooltip_body: str | None = Field(
        default=None,
        alias="tooltip-body",
        description="Tooltip body format",
    )

    #: Whether the tooltip stays open after a click
    tooltip_sticky: bool | None = Field(
        default=None,
        alias="tooltip-sticky",
        description="Whether the tooltip is sticky on click",
    )

    #
    # Cropping and zoom
    #

    #: Whether to show the whole base map or cut it to the regions with data
    map_view: MapView | None = Field(
        default=None,
        alias="map-view",
        description="Show the whole base map ('full') or cut it to the data ('crop')",
    )

    #: The space around a cropped map
    crop_padding: int | float | None = Field(
        default=None,
        alias="crop-padding",
        description="The space around a cropped map",
    )

    #: Whether to leave out regions that have no value
    hide_empty_regions: bool | None = Field(
        default=None,
        alias="hide-empty-regions",
        description=(
            "Whether to leave out regions with no data. Turning it on also crops "
            "the map, unless you set map_view yourself"
        ),
    )

    #: Whether readers can zoom the map
    zoomable: bool | None = Field(
        default=None,
        description="Whether readers can zoom the map",
    )

    #: The corner the zoom buttons sit in
    zoom_button_position: ZoomButtonPosition | None = Field(
        default=None,
        alias="zoom-button-position",
        description="The corner of the zoom buttons: 'tl', 'tr', 'bl' or 'br'",
    )

    #
    # Size and borders
    #

    #: The tallest the map may be, in pixels
    max_map_height: int | float | None = Field(
        default=None,
        alias="max-map-height",
        description="The tallest the map may be, in pixels",
    )

    #: The space around the map
    map_padding: int | float | None = Field(
        default=None,
        alias="map-padding",
        description="The space around the map",
    )

    #: Where the map sits when it is narrower than its space
    map_align: MapAlignment | None = Field(
        default=None,
        alias="map-align",
        description="Where the map sits: 'left', 'center' or 'right'",
    )

    #: Whether to hide the lines between regions
    hide_region_borders: bool | None = Field(
        default=None,
        alias="hide-region-borders",
        description="Whether to hide the lines between regions",
    )

    #
    # Labels and legends
    #

    #: Whether to leave out labels that would cover one another
    avoid_label_overlap: bool | None = Field(
        default=None,
        alias="avoid-label-overlap",
        description=(
            "Whether to leave out column labels that would overlap. Datawrapper's "
            "own is True"
        ),
    )

    #: The number format of labels from a column of numbers, such as ``"0.0"``
    label_format: str | None = Field(
        default=None,
        alias="label-format",
        description="The number format of labels from a column of numbers",
    )

    #: How far a reader has to zoom in before column labels show
    min_label_zoom: int | float | None = Field(
        default=None,
        alias="min-label-zoom",
        allow_inf_nan=False,
        description="The zoom level from which a zoomable map shows column labels",
    )

    #: A label count that maps save, with no known effect
    max_labels: int | float | None = Field(
        default=None,
        alias="max-labels",
        allow_inf_nan=False,
        description="Saved as labels.max. No effect is known",
    )

    #: How the color and pattern legends are placed when they share a position
    combined_legend_orientation: MapLegendOrientation | None = Field(
        default=None,
        alias="combined-legend-orientation",
        description=(
            "Side by side ('horizontal') or stacked ('vertical'), for color and "
            "pattern legends in the same position"
        ),
    )

    #: Saved on tooltips converted from an older form, with no known effect
    tooltip_migrated: bool | None = Field(
        default=None,
        alias="tooltip-migrated",
        description="Saved as tooltip.migrated. No effect is known",
    )

    #
    # Uploaded base maps
    #

    #: A file name saved with an uploaded base map
    basemap_filename: str | None = Field(
        default=None,
        alias="basemap-filename",
        description="A file name saved with uploaded base maps. No effect is known",
    )

    #: A projection name saved with an uploaded base map
    basemap_projection: str | None = Field(
        default=None,
        alias="basemap-projection",
        description="A projection name saved with uploaded maps. No effect is known",
    )

    #: A word saved with an uploaded base map, such as ``"all"``
    basemap_regions: str | None = Field(
        default=None,
        alias="basemap-regions",
        description="Saved as basemapRegions. No effect is known",
    )

    #: A yes or no saved with some maps, with no known effect
    basemap_show_extra_options: bool | None = Field(
        default=None,
        alias="basemap-show-extra-options",
        description="Saved as basemapShowExtraOptions. No effect is known",
    )

    #: A yes or no saved with an uploaded base map, with no known effect
    uploaded_extent_padding: bool | None = Field(
        default=None,
        alias="uploaded-extent-padding",
        description="Saved as layers.extent.padding. No effect is known",
    )

    #: The layer of an uploaded base map to draw as borders inside it
    uploaded_inner_borders: str | None = Field(
        default=None,
        alias="uploaded-inner-borders",
        description="The layer of an uploaded base map to draw as inner borders",
    )

    #
    # Editor notes and older settings
    #

    #: A note that a chart type was chosen in Datawrapper's editor
    chart_type_set: bool | None = Field(
        default=None,
        alias="chart-type-set",
        description="Saved as chart-type-set. No effect is known",
    )

    #: A note that a map type was chosen in Datawrapper's editor
    map_type_set: bool | None = Field(
        default=None,
        alias="map-type-set",
        description="Saved as map-type-set. No effect is known",
    )

    #: A height that maps save besides ``max_map_height``
    max_height: int | float | None = Field(
        default=None,
        alias="max-height",
        allow_inf_nan=False,
        description="Not max_map_height. No effect is known",
    )

    #: A grid setting that some maps hold
    x_grid: str | None = Field(
        default=None,
        alias="x-grid",
        description="Saved as x-grid, such as 'off'. No effect is known",
    )

    #: Part of the old legend settings
    map_key_auto: bool | None = Field(
        default=None,
        alias="map-key-auto",
        description="Part of the old legend settings. No effect is known on its own",
    )

    #: The number format of the old legend
    map_key_format: str | None = Field(
        default=None,
        alias="map-key-format",
        description="The old legend's number format. No effect is known on its own",
    )

    #: Lines of ``value,name`` that turn numbers into named categories
    map_key_stops: str | None = Field(
        default=None,
        alias="map-key-stops",
        description=(
            "Lines of 'value,name'. When they name every value of a number column, "
            "the map is drawn by category"
        ),
    )

    #: The title of the old legend
    map_key_title: str | None = Field(
        default=None,
        alias="map-key-title",
        description="The old legend's title. No effect is known on its own",
    )

    #
    # Annotations
    #

    #: Text placed on the map, with the longitude as ``x`` and latitude as ``y``
    # Dictionaries are turned into annotation objects by the validator below.
    text_annotations: Sequence[TextAnnotation | JsonObject] = Field(
        default_factory=list,
        alias="text-annotations",
        description="Text placed on the map: x is the longitude, y the latitude",
    )

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(cls, value: object) -> object:
        """Turn dictionary annotations into annotation objects.

        Args:
            value: A list of annotation objects or dictionaries.

        Returns:
            The list with each dictionary turned into a
            ``StoredConnectorTextAnnotation``, which keeps a switched-off
            connector line. Anything that is not a list is returned unchanged.

        Examples:
            >>> [note] = ChoroplethMap.convert_text_annotations(
            ...     [{"text": "Oslo", "x": 10.7, "y": 59.9}]
            ... )
            >>> note.x
            10.7
        """
        if not isinstance(value, list | tuple):
            return value
        return [
            StoredConnectorTextAnnotation(**item) if isinstance(item, dict) else item
            for item in value
        ]

    @field_validator("place_labels", mode="before")
    @classmethod
    def convert_place_labels(cls, value: object) -> object:
        """Turn dictionary place labels into label objects.

        Args:
            value: A list of labels or dictionaries with their field names.

        Returns:
            The list with each dictionary turned into a ``MapPlaceLabel``.
            Anything that is not a list is returned unchanged.

        Examples:
            >>> [label] = ChoroplethMap.convert_place_labels(
            ...     [{"text": "Oslo", "longitude": 10.7, "latitude": 59.9}]
            ... )
            >>> label.kind
            'point'
        """
        if not isinstance(value, list | tuple):
            return value
        return [
            MapPlaceLabel.model_validate(item) if isinstance(item, dict) else item
            for item in value
        ]

    def __setattr__(self, name: str, value: object) -> None:
        """Set a value, noting when ``map_view`` is chosen.

        Args:
            name: The name of the attribute.
            value: The new value.

        Returns:
            None.

        Examples:
            >>> chart = ChoroplethMap()
            >>> chart.map_view = "full"
            >>> chart._view_assigned
            True
        """
        super().__setattr__(name, value)
        if name == "map_view":
            self._view_assigned = True

    def model_post_init(self, context: object, /) -> None:
        """Convert an old legend and note the step labels of a loaded map.

        Args:
            context: What pydantic was given to check with. It is not used.

        Returns:
            None.

        Examples:
            >>> chart = ChoroplethMap(metadata={"visualize": {"legend": {}}})
            >>> list(chart.raw_metadata["visualize"])
            ['legends']
        """
        stored = SettingsReader(self.raw_metadata).section("visualize").as_dict()
        if "miniMap" in stored:
            self._inset_as_read = _inset_settings(stored)
        visualize = convert_old_legend(stored)
        if visualize is not stored:
            self.raw_metadata = {**self.raw_metadata, "visualize": visualize}
            self._old_legend = True
        patterns = SettingsReader(visualize).section("patterns")
        if patterns.as_dict():
            axes = SettingsReader(self.raw_metadata).section("axes")
            self._column_as_read = axes.get_str("pattern", "")
            self._no_column_as_read = bool(
                patterns.get_bool("enabled")
                and patterns.get_dict("map")
                and not self._column_as_read
            )
            if self.patterns is not None and self.patterns._from_datawrapper:
                self._patterns_as_read = self.patterns
                self._list_unstyled_values()
        # A legend borrowed from another map is not this map's own, so check it.
        legends = SettingsReader(visualize).section("legends")
        if legends.has("color") and getattr(
            self.color_legend, "_from_datawrapper", False
        ):
            self._labels_as_read = self._label_settings()

    def _list_unstyled_values(self) -> None:
        """Add ``None`` to loaded patterns for each value that had no stripes.

        It says out loud what the map already does, so that its patterns can be
        copied to a new map. Nothing about it is saved.

        Returns:
            None.

        Examples:
            >>> chart = ChoroplethMap(
            ...     patterns=MapPatterns(), pattern_column="a", data=[{"a": "x"}]
            ... )
            >>> chart._list_unstyled_values()
            >>> chart.patterns.styles
            {'x': None}
        """
        patterns = self.patterns
        if patterns is None or not self.pattern_column:
            return
        for names in _pattern_values(self.data, self.pattern_column):
            if not any(name in patterns.styles for name in names):
                patterns.styles[names[0]] = None

    def _removed_settings(self) -> list[tuple[str, ...]]:
        """Name the saved settings to remove, with the old legend of a loaded map.

        Returns:
            Their paths inside ``metadata``.

        Examples:
            >>> ChoroplethMap()._removed_settings()
            []
        """
        removed = super()._removed_settings()
        saved = self._saved_settings
        if self._old_legend and saved is not None and saved.chart_id == self.chart_id:
            removed.append(("visualize", "legend"))
        return removed

    def _send_update(
        self, client: Datawrapper, chart_id: str, data: str | None
    ) -> None:
        """Send the map's settings, then its data.

        Args:
            client: The API client to send with.
            chart_id: The map to update.
            data: The CSV text to upload, or ``None`` to send only the settings.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers a request with an error.

        Examples:
            >>> chart._send_update(client, "abc12", None)  # doctest: +SKIP
        """
        super()._send_update(client, chart_id, data)
        # Datawrapper has dropped the old legend now.
        self._old_legend = False
        self._note_pattern_values()

    def create(
        self, access_token: str | None = None, folder_id: int | None = None
    ) -> Self:
        """Create a new map via the Datawrapper API.

        Args:
            access_token: Optional Datawrapper API access token.
            folder_id: Optional folder ID to create the map in.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no access token is available or the API returns an
                invalid response.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> ChoroplethMap(title="Map").create()  # doctest: +SKIP
        """
        super().create(access_token=access_token, folder_id=folder_id)
        self._created_here = True
        self._old_legend = False
        self._note_pattern_values()
        return self

    def check_regions(self, access_token: str | None = None) -> RegionReport:
        """List what does not match between the data and the base map.

        This asks Datawrapper for the keys of this map's base map, so it uses
        the network. Nothing else about a map does so until you create, save or
        load it. No access token is needed for Datawrapper's own base maps; one
        is sent if you have it, the one the map was loaded with first.

        Keys are compared the way Datawrapper compares them, with any
        corrections made in its editor applied. A mismatch is not an error:
        many maps have extra rows on purpose.

        Args:
            access_token: Optional Datawrapper API access token. If not given,
                the token the map was loaded or saved with is used, or else
                ``DATAWRAPPER_ACCESS_TOKEN`` when it is set.

        Returns:
            The rows that are not on the map, the regions with no data and the
            repeated keys. ``cannot_check`` says why when the keys could not be
            compared, as for an uploaded base map. It also does, without asking
            Datawrapper, when the chart swaps the data's rows and columns or does
            not read its first row as column names.

        Raises:
            ValueError: If ``basemap`` or ``key_column`` is not set, or the data
                has no such column.
            FailedRequestError: If Datawrapper answers with an error other than
                not found.

        Examples:
            >>> chart = ChoroplethMap(basemap="us-states", key_column="state")
            >>> chart.check_regions().unmatched_rows  # doctest: +SKIP
            ['Narnia']
        """
        if not self.basemap:
            raise ValueError("Set basemap to check the regions of a map.")
        if not self.key_column:
            raise ValueError("Set key_column to check the regions of a map.")
        if not self._first_row_names_columns():
            return RegionReport(
                basemap=self.basemap,
                basemap_key=None,
                cannot_check=(
                    "The column names of this map are not the first row of its data: "
                    "rows and columns are swapped, or the first row is not read as "
                    "names (the transpose and horizontal-header data settings)."
                ),
            )
        check = RegionCheck(
            basemap=self.basemap,
            basemap_key=self.basemap_key,
            rows=self._region_rows(),
            numbers=self._key_column_type() != "text",
        )
        kept = self._client._access_token if self._client else None
        token = access_token or kept or os.getenv("DATAWRAPPER_ACCESS_TOKEN")
        return check.run(Datawrapper(access_token=token))

    def _first_row_names_columns(self) -> bool:
        """Say whether the data's column names are the ones Datawrapper will use.

        Returns:
            ``False`` when rows and columns are swapped, or the first row is not
            read as column names.

        Examples:
            >>> ChoroplethMap()._first_row_names_columns()
            True
            >>> ChoroplethMap(
            ...     transformations={"transpose": True}
            ... )._first_row_names_columns()
            False
        """
        transforms = Transform.model_validate(self.transformations)
        return not transforms.transpose and transforms.horizontal_header

    def _region_rows(self) -> list[tuple[str, str | None]]:
        """Give each row's key and value, as Datawrapper receives them.

        Corrections made to cells in Datawrapper's editor are applied.

        Returns:
            The key and value of each row. The value is ``None`` without a value
            column.

        Raises:
            ValueError: If the data has no ``key_column``.

        Examples:
            >>> ChoroplethMap(key_column="a", data=[{"a": "x"}])._region_rows()
            [('x', None)]
        """
        table = list(csv.reader(io.StringIO(self.serialize_data() or ""))) or [[]]
        # A correction names a cell of this table. Row 0 holds the column names.
        for change in Transform.model_validate(self.transformations).changes:
            if change.ignored:
                continue
            if change.row < len(table) and change.column < len(table[change.row]):
                row = table[change.row]
                if change.previous in (None, "", "undefined", row[change.column]):
                    row[change.column] = change.value
        header, *rows = table
        if self.key_column not in header:
            raise ValueError(
                f"The key_column {self.key_column!r} is not a column of the data."
            )
        key = header.index(self.key_column)
        value = header.index(self.value_column) if self.value_column in header else None
        return [(row[key], None if value is None else row[value]) for row in rows]

    def _key_column_type(self) -> str:
        """Give the type Datawrapper will read the key column as.

        Returns:
            The column's saved format, ``"text"`` for a new map without one, or
            ``"auto"``.

        Examples:
            >>> ChoroplethMap(key_column="a")._key_column_type()
            'text'
        """
        formats = Transform.model_validate(self.transformations).column_format
        for entry in formats:
            if entry.column == self.key_column:
                return entry.type
        return "text" if not self.chart_id or self._created_here else "auto"

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary for the Datawrapper API.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> ChoroplethMap(zoomable=True).serialize_model()["metadata"]["visualize"][
            ...     "zoomable"
            ... ]
            True
        """
        model = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")
        stored = SettingsReader(self.raw_metadata).section("visualize")

        axes: JsonObject = {}
        for field, name in _COLUMN_AXES.items():
            column = getattr(self, field)
            if column:
                axes[name] = column
        self._merge_axes(model, axes, modelled=tuple(_COLUMN_AXES.values()))
        self._keep_key_column_as_text(model)
        self._keep_default_formats(model)

        for field, name in _VISUALIZE_KEYS.items():
            value = getattr(self, field)
            if value is not None:
                visualize[name] = value

        # Hiding empty regions does nothing on a full map, so crop when it is
        # newly turned on and the user has not chosen a view.
        turned_on = self.hide_empty_regions and not stored.get_bool(
            "hide-empty-regions"
        )
        chosen = self._view_assigned and self.map_view is not None
        if turned_on and not chosen and self.map_view == stored.get("mapView"):
            visualize["mapView"] = "crop"

        if self.color_scale is not None:
            saved_scale = visualize.get("colorscale")
            scale = saved_scale if isinstance(saved_scale, dict) else {}
            self.color_scale.write(scale)
            if scale:
                visualize["colorscale"] = scale

        if self.color_legend is not None:
            self._check_step_labels()
            saved_legends = visualize.get("legends")
            legends = saved_legends if isinstance(saved_legends, dict) else {}
            saved_color = legends.get("color")
            color = saved_color if isinstance(saved_color, dict) else {}
            self.color_legend.write(color)
            if color:
                legends["color"] = color
                visualize["legends"] = legends

        if self.patterns is not None:
            saved_patterns = visualize.get("patterns")
            patterns = saved_patterns if isinstance(saved_patterns, dict) else {}
            self.patterns.write(patterns)
            if patterns:
                visualize["patterns"] = patterns
            if not self._noting:
                remaining = SettingsReader(self._after_removals(visualize))
                self._check_patterns(remaining.section("patterns").as_dict())

        if self.pattern_legend is not None:
            saved_legends = visualize.get("legends")
            legends = saved_legends if isinstance(saved_legends, dict) else {}
            saved_key = legends.get("pattern")
            key = saved_key if isinstance(saved_key, dict) else {}
            self.pattern_legend.write(key)
            if key:
                legends["pattern"] = key
                visualize["legends"] = legends

        if self.inset_map is not None:
            saved_inset = visualize.get("miniMap")
            inset = saved_inset if isinstance(saved_inset, dict) else {}
            self.inset_map.write(inset)
            if inset:
                visualize["miniMap"] = inset
        self._write_labels(visualize, stored)
        if not self._noting:
            self._check_inset(self._after_removals(visualize))

        for field, setting in _OTHER_SETTINGS.items():
            value = getattr(self, field)
            if value is not None:
                setting.write(visualize, value)

        tooltip: JsonObject = {
            name: getattr(self, field)
            for field, name in _TOOLTIP_KEYS.items()
            if getattr(self, field) is not None
        }
        if tooltip:
            writable_section(visualize, "tooltip").update(tooltip)

        # Written when there is some, or to empty a list that was saved.
        if self.text_annotations or stored.has("text-annotations"):
            visualize["text-annotations"] = ModelListSerializer.serialize(
                self.text_annotations, StoredConnectorTextAnnotation
            )

        return model

    def _written_by_fields(self) -> JsonObject:
        """Give the ``metadata`` this map's fields write on their own.

        Nothing is checked, and the settings that only turn labels on are left
        out: they are not a field's, so they are never removed.

        Returns:
            A copy of the settings, without anything from ``raw_metadata``.

        Raises:
            ValueError: If a field holds a value that cannot be saved.

        Examples:
            >>> ChoroplethMap(zoomable=True)._written_by_fields()["visualize"][
            ...     "zoomable"
            ... ]
            True
        """
        self._noting = True
        try:
            return super()._written_by_fields()
        finally:
            self._noting = False

    def _write_labels(self, visualize: JsonObject, stored: SettingsReader) -> None:
        """Write the place labels, and turn on the kind of label that was asked for.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.
            stored: The ``visualize`` settings as read from Datawrapper.

        Returns:
            None.

        Raises:
            ValueError: If place labels and a label column would both be needed,
                or a place label is not usable.

        Examples:
            >>> visualize: JsonObject = {}
            >>> chart = ChoroplethMap(label_column="name")
            >>> chart._write_labels(visualize, SettingsReader({}))
            >>> visualize["labels"]
            {'enabled': True, 'type': 'column'}
        """
        labels_given = [
            MapPlaceLabel.model_validate(label) if isinstance(label, dict) else label
            for label in self.place_labels
        ]
        places = [label.serialize_model() for label in labels_given]
        read = stored.section("labels")
        saved = self._saved_settings
        noted = SettingsReader({} if saved is None else saved.written)
        # An emptied list is sent as one, so that the saved labels are replaced.
        if (
            places
            or read.has("places")
            or noted.section("visualize").section("labels").has("places")
        ):
            entries: list[JsonValue] = []
            entries.extend(places)
            writable_section(visualize, "labels")["places"] = entries
        if self._noting:
            return

        read_places = read.get_list("places") or []
        was_shown = [
            place
            for place in read_places
            if isinstance(place, dict) and place.get("visible")
        ]
        shown = [place for place in places if place.get("visible")]
        # Editing a label the map already shows does not ask for place labels.
        new_places = any(
            entry.get("visible")
            and entry not in read_places
            and label._saved not in was_shown
            for label, entry in zip(labels_given, places, strict=True)
        )
        axes = SettingsReader(self.raw_metadata).section("axes")
        new_column = bool(self.label_column) and self.label_column != (
            axes.get_str("labels")
        )
        drawn = read.get_str("type") if read.get_bool("enabled") else None
        # A column choice left over on a map that draws places is not asked for.
        if (
            self.label_column
            and shown
            and (
                (new_places and (new_column or drawn == "column"))
                or (new_column and drawn == "places")
            )
        ):
            raise ValueError(
                "Datawrapper draws labels from label_column or place_labels, not "
                "both. Set label_column to None, or place_labels to []."
            )
        if new_places or new_column:
            labels = writable_section(visualize, "labels")
            labels["enabled"] = True
            labels["type"] = "places" if new_places else "column"

    def _after_removals(self, visualize: JsonObject) -> JsonObject:
        """Give the settings as they will be once this save's removals are sent.

        ``update()`` sends ``null`` for removed settings after the chart is
        serialized, so ``visualize`` still holds their old values. Checks have to
        look past them.

        Args:
            visualize: The ``visualize`` settings being built. It is not changed.

        Returns:
            A copy without the settings that are about to be removed.

        Examples:
            >>> ChoroplethMap()._after_removals({"zoomable": True})
            {'zoomable': True}
        """
        remaining = SavedSettings.forget(
            {"visualize": visualize}, self._removed_settings()
        )
        return SettingsReader(remaining).section("visualize").as_dict()

    def _check_inset(self, visualize: JsonObject) -> None:
        """Refuse a flat inset map that Datawrapper would not draw.

        A loaded map whose inset, zoom and cropping are unchanged is left alone.

        Args:
            visualize: The ``visualize`` settings about to be saved.

        Returns:
            None.

        Raises:
            ValueError: If the map has a flat inset and is neither cropped nor
                zoomable.

        Examples:
            >>> ChoroplethMap()._check_inset({"miniMap": {"enabled": False}})
        """
        if (
            inset_is_hidden(visualize)
            and _inset_settings(visualize) != self._inset_as_read
        ):
            raise ValueError(
                "A flat inset map only shows on a cropped or zoomable map. Set "
                'map_view="crop" or zoomable=True, or turn the inset off with '
                "enabled=False."
            )

    def _check_patterns(self, saved: JsonObject) -> None:
        """Refuse patterns that Datawrapper would not draw.

        Two mistakes draw no stripes and no message: patterns without a pattern
        column in the data, and a value of that column that has no pattern.
        Neither a missing column nor a missing value is checked while a loaded
        map keeps its own patterns and pattern column, or when rows and columns
        are swapped or the first row is not read as column names. A value the column already
        held when these patterns were last saved is not checked either, so that
        removing a pattern works.

        Args:
            saved: The ``patterns`` settings about to be saved.

        Returns:
            None.

        Raises:
            ValueError: If patterns are switched on with no ``pattern_column``,
                the data has no such column, or a value of the column is not named
                in ``patterns.styles``.

        Examples:
            >>> ChoroplethMap(patterns=MapPatterns())._check_patterns({})
        """
        patterns = self.patterns
        if patterns is None or not saved.get("enabled"):
            return
        loaded = patterns is self._patterns_as_read
        column = self.pattern_column
        if not column:
            if saved.get("map") and not (loaded and self._no_column_as_read):
                raise ValueError(
                    "patterns need a pattern_column that says which regions get "
                    "which pattern. Set pattern_column, or patterns.enabled to False."
                )
            return
        if loaded and column == self._column_as_read:
            return
        # The data's column names are not Datawrapper's, so nothing can be checked.
        if not self._first_row_names_columns():
            return
        frame = pd.DataFrame(self.data)
        if saved.get("map") and len(frame.columns) and column not in frame.columns:
            raise ValueError(
                f"The pattern_column {column!r} is not a column of the data, so no "
                "stripes would be drawn."
            )
        accepted: frozenset[tuple[str, ...]] = frozenset()
        before = self._patterns_saved
        if before and before[0] is patterns and before[1] == column:
            accepted = before[2]
        missing = [
            names[0]
            for names in _pattern_values(self.data, column)
            if names not in accepted and not any(n in patterns.styles for n in names)
        ]
        if missing:
            listed = ", ".join(repr(name) for name in missing[:10])
            if len(missing) > 10:
                listed += f" and {len(missing) - 10} more"
            raise ValueError(
                f"The pattern_column {column!r} has values with no pattern: {listed}. "
                "Give each a MapPattern in patterns.styles, or None for no stripes."
            )

    def _note_pattern_values(self) -> None:
        """Remember the values of the pattern column that were just saved.

        Stripes saved switched off were not checked, so an earlier note is kept.

        Returns:
            None.

        Examples:
            >>> chart = ChoroplethMap(
            ...     patterns=MapPatterns(), pattern_column="a", data=[{"a": "x"}]
            ... )
            >>> chart._note_pattern_values()
            >>> chart._patterns_saved[1:]
            ('a', frozenset({('x',)}))
        """
        patterns, column = self.patterns, self.pattern_column
        if patterns is not None and patterns.enabled and column:
            values = _pattern_values(self.data, column)
            self._patterns_saved = (patterns, column, frozenset(values))

    def _label_settings(self) -> tuple[object, ...]:
        """Give the settings that decide which step labels a legend needs.

        Returns:
            The legend's ``labels`` and ``custom_labels``, and the scale's
            ``mode`` and ``stop_count``.

        Examples:
            >>> ChoroplethMap()._label_settings()
            (None, None, None, None)
        """
        legend, scale = self.color_legend, self.color_scale
        texts = None if legend is None else legend.custom_labels
        return (
            None if legend is None else legend.labels,
            None if texts is None else tuple(texts),
            None if scale is None else scale.mode,
            None if scale is None else scale.stop_count,
        )

    def _check_step_labels(self) -> None:
        """Refuse custom labels that would hide the legend or go unused.

        A loaded map whose labels and steps have not changed is left alone, and so
        are step labels it saved, when the scale is smooth.

        Returns:
            None.

        Raises:
            ValueError: If a stepped scale does not get one label for each step,
                or a smooth scale gets ``custom_labels``.

        Examples:
            >>> ChoroplethMap(
            ...     color_scale=MapColorScale(custom_stops=[5]),
            ...     color_legend=MapColorLegend(custom_labels=["Low", "High"]),
            ... )._check_step_labels()
        """
        legend, scale = self.color_legend, self.color_scale
        if (
            legend is None
            or legend.labels != "custom"
            or legend.enabled is False
            or self._label_settings() == self._labels_as_read
        ):
            return
        texts = legend.custom_labels or []
        if scale is None or scale.mode != "discrete":
            # Datawrapper keeps old step labels on a smooth scale, unused.
            read = None if self._labels_as_read is None else self._labels_as_read[1]
            if texts and tuple(texts) != read:
                raise ValueError(
                    "color_legend custom_labels are only for a stepped color_scale. "
                    "On a smooth one use label_min, label_center and label_max."
                )
            return
        # Datawrapper draws five steps when the number is not saved.
        steps = scale.stop_count or 5
        if len(texts) != steps:
            raise ValueError(
                f"color_legend needs custom_labels with one label for each step: "
                f"the scale has {steps} steps and there are {len(texts)} labels. "
                "Without them Datawrapper hides the legend."
            )

    def _keep_key_column_as_text(self, model: JsonObject) -> None:
        """Save the key column of a new map as text, so leading zeros survive.

        A map loaded from Datawrapper is left as it is. So is a column that
        already has a format.

        Args:
            model: The serialized chart; its ``metadata["data"]`` may be updated
                in place.

        Returns:
            None.

        Examples:
            >>> model: JsonObject = {}
            >>> ChoroplethMap(key_column="fips")._keep_key_column_as_text(model)
            >>> model
            {'metadata': {'data': {'column-format': {'fips': {'type': 'text'}}}}}
        """
        if not self.key_column or (self.chart_id and not self._created_here):
            return
        formats = writable_section(model, "metadata", "data", "column-format")
        formats.setdefault(self.key_column, {"type": "text"})

    def _keep_default_formats(self, model: JsonObject) -> None:
        """Keep the column formats a loaded map saved with their default values.

        ``transformations`` leaves a default out, such as a type of ``"auto"``.
        Real maps save them, so they are written back as they were.

        Args:
            model: The serialized chart; its ``metadata["data"]`` may be updated
                in place.

        Returns:
            None.

        Examples:
            >>> stored = {"data": {"column-format": {"a": {"type": "auto"}}}}
            >>> model: JsonObject = {"metadata": {"data": {"column-format": {"a": {}}}}}
            >>> ChoroplethMap(metadata=stored)._keep_default_formats(model)
            >>> model["metadata"]["data"]["column-format"]["a"]
            {'type': 'auto'}
        """
        saved = SettingsReader(self.raw_metadata).section("data")
        stored = saved.section("column-format")
        formats = writable_section(model, "metadata", "data", "column-format")
        for name, config in formats.items():
            if not isinstance(config, dict):
                continue
            for key, value in stored.section(name).as_dict().items():
                if value in _DEFAULT_FORMATS.get(key, ()):
                    config.setdefault(key, value)

    @staticmethod
    def _read_choice(
        visualize: SettingsReader, key: str, choices: object
    ) -> str | None:
        """Read a setting that has a fixed set of values.

        Args:
            visualize: The ``visualize`` settings.
            key: The setting's name in Datawrapper's JSON.
            choices: The ``Literal`` type that lists the values.

        Returns:
            The value if it is one of them, otherwise ``None``.

        Examples:
            >>> stored = SettingsReader({"mapView": "crop", "map-align": "up"})
            >>> ChoroplethMap._read_choice(stored, "mapView", MapView)
            'crop'
            >>> ChoroplethMap._read_choice(stored, "map-align", MapAlignment) is None
            True
        """
        value = visualize.get_str(key)
        return value if value in get_args(choices) else None

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response into choropleth map settings.

        A setting that is missing, ``null`` or not a value the field takes is
        left out. It stays in ``raw_metadata``, so saving keeps it.

        Args:
            api_response: The JSON response from the chart metadata endpoint.

        Returns:
            Dictionary that can be used to initialize the model.

        Examples:
            >>> ChoroplethMap.deserialize_model(
            ...     {
            ...         "type": "d3-maps-choropleth",
            ...         "metadata": {"visualize": {"basemap": "us-states"}},
            ...     }
            ... )["basemap"]
            'us-states'
        """
        init_data = super().deserialize_model(api_response)
        metadata = SettingsReader(api_response).section("metadata")
        visualize = SettingsReader(
            convert_old_legend(metadata.section("visualize").as_dict())
        )
        axes = metadata.section("axes")
        tooltip = visualize.section("tooltip")

        settings: dict[str, object] = {
            field: axes.get_str(name) for field, name in _COLUMN_AXES.items()
        }
        settings.update(
            {
                "basemap": visualize.get_str("basemap"),
                "basemap_key": visualize.get_str("map-key-attr"),
                "tooltip_enabled": tooltip.get_bool("enabled"),
                "tooltip_title": tooltip.get_str("title"),
                "tooltip_body": tooltip.get_str("body"),
                "tooltip_sticky": tooltip.get_bool("sticky"),
                "map_view": cls._read_choice(visualize, "mapView", MapView),
                "crop_padding": visualize.get_number("mapViewCropPadding"),
                "hide_empty_regions": visualize.get_bool("hide-empty-regions"),
                "zoomable": visualize.get_bool("zoomable"),
                "zoom_button_position": cls._read_choice(
                    visualize, "zoom-button-pos", ZoomButtonPosition
                ),
                "max_map_height": visualize.get_number("max-map-height"),
                "map_padding": visualize.get_number("map-padding"),
                "map_align": cls._read_choice(visualize, "map-align", MapAlignment),
                "hide_region_borders": visualize.get_bool("hide-region-borders"),
            }
        )
        for field, setting in _OTHER_SETTINGS.items():
            settings[field] = setting.read(visualize)
        init_data.update(drop_none(settings))

        scale = visualize.get_dict("colorscale")
        if scale:
            init_data["color_scale"] = MapColorScale.model_validate(
                MapColorScale.deserialize_model(scale), context=FROM_DATAWRAPPER
            )

        legend = visualize.section("legends").get_dict("color")
        if legend:
            init_data["color_legend"] = MapColorLegend.model_validate(
                MapColorLegend.deserialize_model(legend), context=FROM_DATAWRAPPER
            )

        patterns = visualize.get_dict("patterns")
        if patterns:
            init_data["patterns"] = MapPatterns.model_validate(
                MapPatterns.deserialize_model(patterns), context=FROM_DATAWRAPPER
            )

        pattern_legend = visualize.section("legends").get_dict("pattern")
        if pattern_legend:
            init_data["pattern_legend"] = MapPatternLegend.model_validate(
                MapPatternLegend.deserialize_model(pattern_legend),
                context=FROM_DATAWRAPPER,
            )

        inset = visualize.get_dict("miniMap")
        if inset:
            init_data["inset_map"] = MapInset.model_validate(
                MapInset.deserialize_model(inset), context=FROM_DATAWRAPPER
            )

        places = visualize.section("labels").get_list("places")
        if places:
            init_data["place_labels"] = [
                MapPlaceLabel.read(place) for place in places if isinstance(place, dict)
            ]

        if visualize.has("text-annotations"):
            init_data["text_annotations"] = (
                StoredConnectorTextAnnotation.deserialize_model(
                    visualize.get_entries("text-annotations")
                )
            )

        return init_data
