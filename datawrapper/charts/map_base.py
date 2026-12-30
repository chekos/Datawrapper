"""What Datawrapper's maps of a base map have in common.

This module holds :class:`MapBase`, the parent of
:class:`~datawrapper.ChoroplethMap` and the other map classes that draw on one of
Datawrapper's base maps. It reads and writes the settings they share: the base
map, the color scale and its key, place labels, the inset map, tooltips,
cropping and zoom, size and borders, and text annotations.

It is not a chart type of its own, so it is not exported.

A map class built on it names its own settings in three class attributes,
``_COLUMN_AXES``, ``_VISUALIZE_KEYS`` and ``_OTHER_SETTINGS``, and overrides the
methods whose names start with ``_write_`` to add settings of its own.
"""

import csv
import io
from collections.abc import Sequence
from copy import deepcopy
from pathlib import Path
from typing import ClassVar, Literal, Self, get_args

from pydantic import ConfigDict, Field, PrivateAttr, field_validator

from datawrapper.__main__ import Datawrapper
from datawrapper.chart_data import ChartDataReader

from .base import BaseChart
from .models.colors import FROM_DATAWRAPPER, read_number
from .models.custom_basemap import CustomBasemap, ShapeUpload
from .models.kept_settings import (
    KeptSetting,
    read_amount,
    read_flag,
    read_object,
    read_text,
)
from .models.maps import (
    MapColorLegend,
    MapColorScale,
    MapInset,
    MapPlaceLabel,
    convert_old_map_settings,
    inset_is_hidden,
)
from .models.range_annotations import RangeAnnotation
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

#: Whether the map shows the whole base map or is cut to the data.
MapView = Literal["full", "crop"]

#: The corner the zoom buttons sit in: top or bottom, then left or right.
ZoomButtonPosition = Literal["tl", "tr", "bl", "br"]

#: Where a map that is narrower than its space sits.
MapAlignment = Literal["left", "center", "right"]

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


def _dropped_paths(
    before: JsonObject, after: JsonObject, path: tuple[str, ...]
) -> list[tuple[str, ...]]:
    """Name the settings that a conversion of old settings took away.

    Args:
        before: The saved settings.
        after: The same settings converted.
        path: The names that lead to both dictionaries.

    Returns:
        The path of each setting that ``before`` has and ``after`` does not.

    Examples:
        >>> _dropped_paths({"a": {"b": 1, "c": 2}, "d": 3}, {"a": {"c": 2}}, ("v",))
        [('v', 'a', 'b'), ('v', 'd')]
    """
    dropped: list[tuple[str, ...]] = []
    for name, value in before.items():
        new = after.get(name)
        if name not in after:
            dropped.append((*path, name))
        elif isinstance(value, dict) and isinstance(new, dict):
            dropped.extend(_dropped_paths(value, new, (*path, name)))
    return dropped


def _holds(settings: JsonObject, path: tuple[str, ...]) -> bool:
    """Say whether nested settings have a value at a path.

    Args:
        settings: The settings.
        path: The names that lead to the value.

    Returns:
        ``True`` when every name is there.

    Examples:
        >>> _holds({"a": {"b": 1}}, ("a", "b")), _holds({}, ("a",))
        (True, False)
    """
    value: JsonValue = settings
    for name in path:
        if not isinstance(value, dict) or name not in value:
            return False
        value = value[name]
    return True


class MapBase(BaseChart):
    """The settings that maps of a Datawrapper base map share.

    Use :class:`~datawrapper.ChoroplethMap` or another map class built on this
    one. A setting left as ``None`` is not saved, so Datawrapper uses its own
    default. Settings the class has no field for are kept as they are when a map
    is loaded and saved.

    A map that still uses one of Datawrapper's old settings has it turned into
    the new one when it is loaded, as Datawrapper does when it draws it.

    The data of a loaded map is kept as written, row by row and cell by cell, so
    a column of numbers such as ``"20.50"`` is read as text.

    Examples:
        >>> from datawrapper import ChoroplethMap
        >>> issubclass(ChoroplethMap, MapBase)
        True
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        arbitrary_types_allowed=True,
        validate_assignment=True,
        validate_default=True,
        use_enum_values=True,
    )

    #: Keeps every row and cell, so that saving a loaded map never rewrites a
    #: key (a number column with an empty cell would turn "36061" into
    #: "36061.0") or moves the rows that data corrections point at
    data_reader: ClassVar[ChartDataReader] = ChartDataReader(exact=True)

    #: Whether a custom base map with no ``basemap_key`` uses its first property
    _FIRST_KEY: ClassVar[bool] = False

    #: The names of the column choices in ``axes``, by field name
    _COLUMN_AXES: ClassVar[dict[str, str]] = {}

    #: The names of the plain ``visualize`` settings, by field name
    _VISUALIZE_KEYS: ClassVar[dict[str, str]] = {
        "basemap": "basemap",
        "basemap_key": "map-key-attr",
        "map_view": "mapView",
        "crop_padding": "mapViewCropPadding",
        "zoomable": "zoomable",
        "zoom_button_position": "zoom-button-pos",
        "max_map_height": "max-map-height",
        "map_align": "map-align",
        "hide_region_borders": "hide-region-borders",
    }

    #: Settings that keep the way they were saved until they are changed
    _OTHER_SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "min_label_zoom": KeptSetting(read_amount, ("min-label-zoom",)),
        "max_labels": KeptSetting(read_amount, ("labels", "max")),
        "map_padding": KeptSetting(read_amount, ("map-padding",)),
        "tooltip_migrated": KeptSetting(read_flag, ("tooltip", "migrated")),
        "basemap_filename": KeptSetting(read_text, ("basemapFilename",)),
        "basemap_projection": KeptSetting(read_text, ("basemapProjection",)),
        "basemap_regions": KeptSetting(read_text, ("basemapRegions",)),
        "basemap_show_extra_options": KeptSetting(
            read_flag, ("basemapShowExtraOptions",)
        ),
        "uploaded_extent_padding": KeptSetting(
            read_flag, ("layers", "extent", "padding")
        ),
        "uploaded_extent_exclude": KeptSetting(
            read_object, ("layers", "extent", "exclude")
        ),
        "uploaded_inner_borders": KeptSetting(read_text, ("layers", "innerborders")),
        "chart_type_set": KeptSetting(read_flag, ("chart-type-set",)),
        "map_type_set": KeptSetting(read_flag, ("map-type-set",)),
        "max_height": KeptSetting(read_amount, ("max-height",)),
        "x_grid": KeptSetting(read_text, ("x-grid",)),
        "map_key_auto": KeptSetting(read_flag, ("map-key-auto",)),
        "map_key_format": KeptSetting(read_text, ("map-key-format",)),
        "map_key_stops": KeptSetting(read_text, ("map-key-stops",)),
        "map_key_title": KeptSetting(read_text, ("map-key-title",)),
    }

    #: The names of the tooltip settings, by field name
    _TOOLTIP_KEYS: ClassVar[dict[str, str]] = {
        "tooltip_enabled": "enabled",
        "tooltip_title": "title",
        "tooltip_body": "body",
        "tooltip_sticky": "sticky",
    }

    #: Set once this object has created its map, which stays a new map
    _created_here: bool = PrivateAttr(default=False)

    #: The upload of the custom base map
    _basemap_upload: ShapeUpload = PrivateAttr(
        default_factory=lambda: ShapeUpload("map")
    )

    #: The old settings of a loaded map that Datawrapper still holds
    _old_paths: list[tuple[str, ...]] = PrivateAttr(default_factory=list)

    #: The settings that decide whether the inset draws, as read from Datawrapper
    _inset_as_read: tuple[object, ...] | None = PrivateAttr(default=None)

    #: Set while noting what the fields write, when nothing is checked
    _noting: bool = PrivateAttr(default=False)

    #: The mode and middle value of a color scale read from Datawrapper
    _scale_as_read: tuple[str | None, float | None] = PrivateAttr(default=(None, None))

    #: Whether ``show_labels`` holds what was read, and not the user's own choice
    _show_labels_as_read: bool = PrivateAttr(default=False)

    #: The settings that decide the step labels, as read from Datawrapper
    _labels_as_read: tuple[object, ...] | None = PrivateAttr(default=None)

    #
    # Base map
    #

    #: Datawrapper's name for the base map, such as 'us-states'. A choropleth map
    #: colors only the regions whose keys match your data, and a symbol map draws
    #: only the places inside the map
    basemap: str | None = Field(
        default=None,
        description="Datawrapper's name for the base map, such as 'us-states'. A choropleth map colors only the regions whose keys match your data, and a symbol map draws only the places inside the map",
    )
    #: The kind of region key the base map is matched on, such as ``"NAME"``
    basemap_key: str | None = Field(
        default=None,
        alias="basemap-key",
        description=(
            "The kind of region key the base map is matched on, such as 'NAME'. "
            "The names differ from one base map to the next. For a custom_basemap, "
            "the property of its shapes that names each one"
        ),
    )
    #: Shapes of your own to draw in place of one of Datawrapper's base maps
    custom_basemap: CustomBasemap | None = Field(
        default=None,
        alias="custom-basemap",
        description=(
            "Your own map: a CustomBasemap, or GeoJSON or TopoJSON as a dictionary "
            "or file path. It is uploaded when the map is saved. It is not read "
            "back from Datawrapper"
        ),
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
    # Place labels and inset map
    #

    #: Place names drawn on the map
    # Dictionaries are turned into label objects by the validator below.
    #: Place names drawn on the map. An empty list removes the saved ones
    place_labels: Sequence[MapPlaceLabel] = Field(
        default_factory=list,
        alias="place-labels",
        description="Place names drawn on the map. An empty list removes the saved ones",
    )
    #: Whether the labels are drawn
    show_labels: bool | None = Field(
        default=None,
        alias="show-labels",
        description=(
            "Whether to draw the map's labels. False keeps them but draws none. "
            "None leaves this as it is, and adding labels turns them on"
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

    #: Whether to show a box of details when a reader points at the map
    tooltip_enabled: bool | None = Field(
        default=None,
        alias="tooltip-enabled",
        description="Whether to show a box of details when a reader points at the map",
    )
    #: The heading of the tooltip. Put a column name in double braces to fill in its
    #: value, in lower case with underscores for spaces, such as
    #: ``{{ minimum_wage }}`` for ``Minimum wage``
    tooltip_title: str | None = Field(
        default=None,
        alias="tooltip-title",
        description="The heading of the tooltip. Put a column name in double braces to fill in its value, in lower case with underscores for spaces, such as {{ minimum_wage }} for Minimum wage",
    )
    #: The text of the tooltip. Put a column name in double braces to fill in its
    #: value, in lower case with underscores for spaces, such as
    #: ``{{ minimum_wage }}`` for ``Minimum wage``
    tooltip_body: str | None = Field(
        default=None,
        alias="tooltip-body",
        description="The text of the tooltip. Put a column name in double braces to fill in its value, in lower case with underscores for spaces, such as {{ minimum_wage }} for Minimum wage",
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

    #: The tallest the map may be, in pixels. The map still shrinks to fit a
    #: narrower page
    max_map_height: int | float | None = Field(
        default=None,
        alias="max-map-height",
        description="The tallest the map may be, in pixels. The map still shrinks to fit a narrower page",
    )
    #: The empty space around the map, as a percentage of the map's size.
    #: Datawrapper lists 0 to 15 as the limits
    map_padding: int | float | None = Field(
        default=None,
        alias="map-padding",
        description="The empty space around the map, as a percentage of the map's size. Datawrapper lists 0 to 15 as the limits",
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
    # Labels
    #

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
    #: The projection an uploaded base map is drawn with
    basemap_projection: str | None = Field(
        default=None,
        alias="basemap-projection",
        description="The projection, such as 'geoMercator'. Uploaded maps need one",
    )
    #: The layer of an uploaded base map that holds its shapes
    basemap_regions: str | None = Field(
        default=None,
        alias="basemap-regions",
        description="Saved as basemapRegions, the layer of an uploaded base map",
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
    #: Parts of a base map left out when framing it
    uploaded_extent_exclude: JsonObject | None = Field(
        default=None,
        alias="uploaded-extent-exclude",
        description="Saved as layers.extent.exclude. No effect is known",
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

    #: Notes to write on the map. In each one, x is the longitude and y the
    #: latitude
    text_annotations: Sequence[TextAnnotation | JsonObject] = Field(
        default_factory=list,
        alias="text-annotations",
        description="Notes to write on the map. In each one, x is the longitude and y the latitude",
    )

    #: Series picked out in the editor, saved by maps but not drawn
    highlighted_series: list[str] = Field(
        default_factory=list,
        alias="highlighted-series",
        description="Saved as highlighted-series. No effect on a map is known",
    )
    #: Values picked out in the editor, saved by maps but not drawn
    highlighted_values: list[str | int | float] = Field(
        default_factory=list,
        alias="highlighted-values",
        description="Saved as highlighted-values. No effect on a map is known",
    )
    #: Shaded ranges, saved by maps but not drawn
    # Dictionaries are turned into annotation objects by the validator below.
    #: Saved as range-annotations. No effect on a map is known
    range_annotations: Sequence[RangeAnnotation | JsonObject] = Field(
        default_factory=list,
        alias="range-annotations",
        description="Saved as range-annotations. No effect on a map is known",
    )

    @field_validator("custom_basemap", mode="before")
    @classmethod
    def convert_custom_basemap(cls, value: object) -> object:
        """Read a dictionary or a file path as a custom base map.

        Args:
            value: A ``CustomBasemap``, a dictionary, a path or ``None``.

        Returns:
            The ``CustomBasemap``, or anything else unchanged.

        Raises:
            ValueError: If the shapes cannot be drawn.

        Examples:
            >>> MapBase.convert_custom_basemap(None) is None
            True
        """
        if isinstance(value, dict | str | Path):
            return CustomBasemap(value)
        return value

    def __setattr__(self, name: str, value: object) -> None:
        """Set a value, pointing the map at a new custom base map.

        Args:
            name: The name of the attribute.
            value: The new value.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> chart = ChoroplethMap(basemap="us-states")
            >>> ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
            >>> chart.custom_basemap = {"type": "Polygon", "coordinates": [ring]}
            >>> chart.basemap, chart.basemap_projection
            ('custom_upload', 'geoMercator')
        """
        super().__setattr__(name, value)
        if name == "show_labels":
            # The user chose, so adding a label no longer turns them on.
            self._show_labels_as_read = False
        if name == "custom_basemap" and self.custom_basemap is not None:
            self._use_custom_basemap()

    def _use_custom_basemap(self) -> None:
        """Set the settings that make Datawrapper draw the custom base map.

        A projection you chose is kept. Without one, Datawrapper cannot export
        the map, so it is Mercator.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap().custom_basemap is None
            True
        """
        assert self.custom_basemap is not None
        self.basemap = "custom_upload"
        self.basemap_regions = self.custom_basemap.layer
        if self.basemap_projection is None:
            self.basemap_projection = "geoMercator"

    def _write_custom_basemap(self, visualize: JsonObject) -> None:
        """Check the custom base map and name the property that keys it.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.

        Returns:
            None.

        Raises:
            ValueError: If ``basemap`` names another map, or ``basemap_key`` is
                not a property of the shapes.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> visualize: JsonObject = {}
            >>> ChoroplethMap()._write_custom_basemap(visualize)
            >>> visualize
            {}
        """
        if self.custom_basemap is None:
            return
        if self.basemap != "custom_upload":
            raise ValueError(
                f"You gave a custom_basemap and the basemap {self.basemap!r}. Set "
                'basemap to "custom_upload", or custom_basemap to None.'
            )
        visualize["map-key-attr"] = self.custom_basemap.key_for(
            self.basemap_key, first=self._FIRST_KEY
        )

    def _upload_basemap(self, client: Datawrapper, chart_id: str) -> None:
        """Upload the custom base map if the chart does not have it yet.

        Args:
            client: The API client to send with.
            chart_id: The map.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers with an error.

        Examples:
            >>> chart._upload_basemap(client, "abc12")  # doctest: +SKIP
        """
        if self.custom_basemap is not None:
            content = self.custom_basemap.to_bytes()
            self._basemap_upload.send(client, chart_id, content)

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(cls, value: object) -> object:
        """Turn dictionary annotations into annotation objects.

        Args:
            value: A list of annotation objects or dictionaries.

        Returns:
            The list with each dictionary turned into a ``RangeAnnotation``.
            Anything that is not a list is returned unchanged.

        Examples:
            >>> [note] = MapBase.convert_range_annotations([{"type": "y"}])
            >>> note.type
            'y'
        """
        if not isinstance(value, list | tuple):
            return value
        return [
            RangeAnnotation.model_validate(item) if isinstance(item, dict) else item
            for item in value
        ]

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
            >>> [note] = MapBase.convert_text_annotations(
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
            >>> [label] = MapBase.convert_place_labels(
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

    @classmethod
    def _convert_old_settings(cls, visualize: JsonObject) -> JsonObject:
        """Turn old settings into new ones, as Datawrapper does when it draws.

        Args:
            visualize: The map's ``visualize`` settings. They are not changed.

        Returns:
            New settings, or ``visualize`` itself when there is nothing to
            convert.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap._convert_old_settings({"zoomable": True})
            {'zoomable': True}
        """
        chart_type = cls.model_fields["chart_type"].default
        return convert_old_map_settings(visualize, chart_type)

    def model_post_init(self, _context: object, /) -> None:
        """Convert the old settings of a loaded map and note how it was read.

        Args:
            _context: What pydantic was given to check with. It is not used.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> chart = ChoroplethMap(metadata={"visualize": {"legend": {}}})
            >>> list(chart.raw_metadata["visualize"])
            ['legends']
        """
        if self.custom_basemap is not None and self.basemap in (None, "custom_upload"):
            self._use_custom_basemap()
        stored = SettingsReader(self.raw_metadata).section("visualize").as_dict()
        if "miniMap" in stored:
            self._inset_as_read = _inset_settings(stored)
        visualize = self._convert_old_settings(stored)
        if visualize is not stored:
            self.raw_metadata = {**self.raw_metadata, "visualize": visualize}
            self._old_paths = _dropped_paths(stored, visualize, ("visualize",))
        self._note_loaded(visualize)

    def _note_loaded(self, visualize: JsonObject) -> None:
        """Remember what a map held when it was read, so that only changes are checked.

        Args:
            visualize: The ``visualize`` settings, with old settings converted.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap()._note_loaded({})
        """
        read = SettingsReader(visualize).section("labels")
        self._show_labels_as_read = (
            self.show_labels is not None
            and read.get_bool("enabled") == self.show_labels
        )
        # Only a scale read from Datawrapper has a note of its own boundaries.
        scale = self.color_scale
        if scale is not None and getattr(scale, "_as_read", None) is not None:
            self._scale_as_read = (scale.mode, scale.range_center)
        # A legend borrowed from another map is not this map's own, so check it.
        legends = SettingsReader(visualize).section("legends")
        if legends.has("color") and getattr(
            self.color_legend, "_from_datawrapper", False
        ):
            self._labels_as_read = self._label_settings()

    def _removed_settings(self) -> list[tuple[str, ...]]:
        """Name the saved settings to remove, with the old ones of a loaded map.

        Returns:
            Their paths inside ``metadata``.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap()._removed_settings()
            []
        """
        removed = super()._removed_settings()
        saved = self._saved_settings
        if saved is not None and saved.chart_id == self.chart_id and self._old_paths:
            # An old setting that a field was given again is kept.
            written = self._written_by_fields()
            removed.extend(
                path for path in self._old_paths if not _holds(written, path)
            )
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
        # Datawrapper has dropped the old settings now.
        self._old_paths = []
        self._note_saved()
        self._upload_basemap(client, chart_id)

    def create(
        self,
        access_token: str | None = None,
        folder_id: int | None = None,
        *,
        team_id: str | None = None,
        workspace: str | None = None,
    ) -> Self:
        """Create a new map via the Datawrapper API.

        Args:
            access_token: Optional Datawrapper API access token.
            folder_id: Optional folder ID to create the map in.
            team_id: Optional ID of the team that should own the chart.
            workspace: Optional short name of the workspace to create it in.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no access token is available or the API returns an
                invalid response.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap(title="Map").create()  # doctest: +SKIP
        """
        super().create(
            access_token=access_token,
            folder_id=folder_id,
            team_id=team_id,
            workspace=workspace,
        )
        self._created_here = True
        self._old_paths = []
        self._note_saved()
        if self.chart_id and self.custom_basemap is not None:
            self._upload_basemap(self._get_client(access_token), self.chart_id)
        return self

    def _note_saved(self) -> None:
        """Remember anything a map class checks against what was last saved.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap()._note_saved()
        """

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary for the Datawrapper API.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap(zoomable=True).serialize_model()["metadata"]["visualize"][
            ...     "zoomable"
            ... ]
            True
        """
        model = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")
        stored = SettingsReader(self.raw_metadata).section("visualize")

        self._write_columns(model)
        self._keep_default_formats(model)

        for field, name in self._VISUALIZE_KEYS.items():
            value = getattr(self, field)
            if value is not None:
                visualize[name] = value
        self._write_custom_basemap(visualize)

        self._write_own_settings(visualize, stored)
        self._write_colors(visualize)
        self._write_layers(visualize)

        if self.inset_map is not None:
            saved_inset = visualize.get("miniMap")
            inset = saved_inset if isinstance(saved_inset, dict) else {}
            self.inset_map.write(inset)
            if inset:
                visualize["miniMap"] = inset
        self._write_labels(visualize, stored)
        if not self._noting:
            self._check_inset(self._after_removals(visualize))

        for field, setting in self._OTHER_SETTINGS.items():
            value = getattr(self, field)
            if value is not None:
                setting.write(visualize, value)

        tooltip: JsonObject = {
            name: getattr(self, field)
            for field, name in self._TOOLTIP_KEYS.items()
            if getattr(self, field) is not None
        }
        if tooltip:
            saved_tooltip = writable_section(visualize, "tooltip")
            saved_tooltip.update(tooltip)
            # Datawrapper takes a tooltip with no ``enabled`` for an old one and
            # makes it stay open after a click, whatever is saved.
            if (
                self.tooltip_sticky is False
                and "enabled" not in saved_tooltip
                and (saved_tooltip.get("title") or saved_tooltip.get("body"))
            ):
                saved_tooltip["enabled"] = True

        # Written only when there is some; update() removes one that was emptied.
        if self.highlighted_series:
            visualize["highlighted-series"] = list(self.highlighted_series)
        if self.highlighted_values:
            visualize["highlighted-values"] = list(self.highlighted_values)
        if self.range_annotations:
            visualize["range-annotations"] = ModelListSerializer.serialize(
                self.range_annotations, RangeAnnotation
            )

        # Written when there is some, or to empty a list that was saved.
        if self.text_annotations or stored.has("text-annotations"):
            visualize["text-annotations"] = ModelListSerializer.serialize(
                self.text_annotations, StoredConnectorTextAnnotation
            )

        return model

    def _write_columns(self, model: JsonObject) -> None:
        """Write the column choices into ``axes``.

        Args:
            model: The serialized chart. It is changed in place.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> model: JsonObject = {}
            >>> ChoroplethMap(value_column="rate")._write_columns(model)
            >>> model["metadata"]["axes"]
            {'values': 'rate'}
        """
        axes: JsonObject = {}
        for field, name in self._COLUMN_AXES.items():
            column = getattr(self, field)
            if column:
                axes[name] = column
        self._merge_axes(model, axes, modelled=tuple(self._COLUMN_AXES.values()))

    def _write_own_settings(
        self, visualize: JsonObject, stored: SettingsReader
    ) -> None:
        """Write settings of a map class that come before its colors.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.
            stored: The ``visualize`` settings as read from Datawrapper.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap()._write_own_settings({}, SettingsReader({}))
        """

    def _write_colors(self, visualize: JsonObject) -> None:
        """Write the color scale and its key.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.

        Returns:
            None.

        Raises:
            ValueError: If the scale or the key's labels cannot be drawn.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> visualize: JsonObject = {}
            >>> ChoroplethMap(color_legend={"title": "Rate"})._write_colors(
            ...     visualize
            ... )  # doctest: +SKIP
        """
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
            self._complete_smooth_scale(visualize)

    def _complete_smooth_scale(self, visualize: JsonObject) -> None:
        """Save what a smooth scale needs for your own words to show in its key.

        Datawrapper ignores the words when the scale has no ``mode``. It also needs
        a middle value, which may be empty. Without one the last word lands outside
        the key.

        A loaded map whose scale and key are unchanged is left alone.

        Args:
            visualize: The ``visualize`` settings being built, with the scale and
                the key written. They are changed in place.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> visualize: JsonObject = {
            ...     "legends": {"color": {"labels": "custom", "labelMax": "High"}}
            ... }
            >>> ChoroplethMap()._complete_smooth_scale(visualize)
            >>> visualize["colorscale"]
            {'mode': 'continuous', 'rangeCenter': ''}
        """
        settings = SettingsReader(visualize)
        scale = settings.section("colorscale")
        key = settings.section("legends").section("color")
        given = self.color_scale
        # What the scale was read with is still in the settings after it was removed.
        # Settings that came another way, such as ``metadata``, were never removed.
        mode_read, middle_read = self._scale_as_read
        mode_removed = (
            mode_read is not None
            and scale.get_str("mode") == mode_read
            and (given is None or given.mode is None)
        )
        middle_removed = (
            middle_read is not None
            and read_number(scale, "rangeCenter") == middle_read
            and (given is None or given.range_center is None)
        )
        if (
            (scale.get_str("mode") == "discrete" and not mode_removed)
            or key.get_bool("enabled") is False
            or key.get_str("labels") != "custom"
        ):
            return
        stored = SettingsReader(self.raw_metadata).section("visualize")
        if (
            not (mode_removed or middle_removed)
            and key.as_dict() == stored.section("legends").section("color").as_dict()
            and scale.as_dict() == stored.section("colorscale").as_dict()
        ):
            return
        written = writable_section(visualize, "colorscale")
        if mode_removed or written.get("mode") is None:
            written["mode"] = "continuous"
        if middle_removed or written.get("rangeCenter") is None:
            written["rangeCenter"] = ""

    def _write_layers(self, visualize: JsonObject) -> None:
        """Write settings of a map class that come after its colors.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.

        Returns:
            None.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap()._write_layers({})
        """

    def _written_by_fields(self) -> JsonObject:
        """Give the ``metadata`` this map's fields write on their own.

        Nothing is checked, and the settings that only turn labels on are left
        out: they are not a field's, so they are never removed.

        Returns:
            A copy of the settings, without anything from ``raw_metadata``.

        Raises:
            ValueError: If a field holds a value that cannot be saved.

        Examples:
            >>> from datawrapper import ChoroplethMap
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
            ValueError: If a place label is not usable, or the map class refuses
                the labels asked for.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> visualize: JsonObject = {}
            >>> chart = ChoroplethMap(
            ...     place_labels=[{"text": "Oslo", "longitude": 10.7, "latitude": 59.9}]
            ... )
            >>> chart._write_labels(visualize, SettingsReader({}))
            >>> visualize["labels"]["type"]
            'places'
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
        # Like what turns labels on, this is never removed, only changed.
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
        turned_on = self._turn_on_labels(visualize, read, bool(shown), new_places)
        # A label added to a loaded map is drawn, unless the user said otherwise.
        if self.show_labels is not None and not (
            turned_on and self._show_labels_as_read and read.has("enabled")
        ):
            writable_section(visualize, "labels")["enabled"] = self.show_labels

    def _turn_on_labels(
        self,
        visualize: JsonObject,
        read: SettingsReader,  # noqa: ARG002 - ChoroplethMap uses it
        shows_places: bool,  # noqa: ARG002 - ChoroplethMap uses it
        new_places: bool,
    ) -> bool:
        """Turn on the kind of label that was asked for.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.
            read: The ``labels`` settings as read from Datawrapper.
            shows_places: Whether any place label is shown.
            new_places: Whether a shown place label was added.

        Returns:
            Whether labels were turned on.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> visualize: JsonObject = {}
            >>> ChoroplethMap()._turn_on_labels(
            ...     visualize, SettingsReader({}), False, False
            ... )
            False
            >>> visualize
            {}
        """
        if new_places:
            labels = writable_section(visualize, "labels")
            labels["enabled"] = True
            labels["type"] = "places"
        return new_places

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
            >>> from datawrapper import ChoroplethMap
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
            >>> from datawrapper import ChoroplethMap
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

    def _label_settings(self) -> tuple[object, ...]:
        """Give the settings that decide which step labels a legend needs.

        Returns:
            The legend's ``labels`` and ``custom_labels``, and the scale's
            ``mode`` and ``stop_count``.

        Examples:
            >>> from datawrapper import ChoroplethMap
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
            >>> from datawrapper import ChoroplethMap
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

    def _first_row_names_columns(self) -> bool:
        """Say whether the data's column names are the ones Datawrapper will use.

        Returns:
            ``False`` when rows and columns are swapped, or the first row is not
            read as column names.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap()._first_row_names_columns()
            True
            >>> ChoroplethMap(
            ...     transformations={"transpose": True}
            ... )._first_row_names_columns()
            False
        """
        transforms = Transform.model_validate(self.transformations)
        return not transforms.transpose and transforms.horizontal_header

    def _drawn_table(self) -> list[list[str]]:
        """Give the data's cells as Datawrapper draws them.

        Corrections made to cells in Datawrapper's editor are applied.

        Returns:
            The rows of the table, the column names first.

        Examples:
            >>> from datawrapper import ChoroplethMap
            >>> ChoroplethMap(data=[{"a": "x"}])._drawn_table()
            [['a'], ['x']]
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
        return table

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
            >>> from datawrapper import ChoroplethMap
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
            >>> MapBase._read_choice(stored, "mapView", MapView)
            'crop'
            >>> MapBase._read_choice(stored, "map-align", MapAlignment) is None
            True
        """
        value = visualize.get_str(key)
        return value if value in get_args(choices) else None

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response into map settings.

        A setting that is missing, ``null`` or not a value the field takes is
        left out. It stays in ``raw_metadata``, so saving keeps it.

        Args:
            api_response: The JSON response from the chart metadata endpoint.

        Returns:
            Dictionary that can be used to initialize the model.

        Examples:
            >>> from datawrapper import ChoroplethMap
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
            cls._convert_old_settings(metadata.section("visualize").as_dict())
        )
        axes = metadata.section("axes")
        tooltip = visualize.section("tooltip")

        settings: dict[str, object] = {
            field: axes.get_str(name) for field, name in cls._COLUMN_AXES.items()
        }
        settings.update(
            {
                "basemap": visualize.get_str("basemap"),
                "basemap_key": visualize.get_str("map-key-attr"),
                "tooltip_enabled": tooltip.get_bool("enabled"),
                "show_labels": visualize.section("labels").get_bool("enabled"),
                "tooltip_title": tooltip.get_str("title"),
                "tooltip_body": tooltip.get_str("body"),
                "tooltip_sticky": tooltip.get_bool("sticky"),
                "map_view": cls._read_choice(visualize, "mapView", MapView),
                "crop_padding": visualize.get_number("mapViewCropPadding"),
                "zoomable": visualize.get_bool("zoomable"),
                "zoom_button_position": cls._read_choice(
                    visualize, "zoom-button-pos", ZoomButtonPosition
                ),
                "max_map_height": visualize.get_number("max-map-height"),
                "map_align": cls._read_choice(visualize, "map-align", MapAlignment),
                "hide_region_borders": visualize.get_bool("hide-region-borders"),
            }
        )
        for field, setting in cls._OTHER_SETTINGS.items():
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

        series = visualize.get_list("highlighted-series")
        if series and all(isinstance(name, str) for name in series):
            init_data["highlighted_series"] = series
        values = visualize.get_list("highlighted-values")
        if values and all(
            isinstance(item, str | int | float) and not isinstance(item, bool)
            for item in values
        ):
            init_data["highlighted_values"] = values
        if visualize.get("range-annotations"):
            init_data["range_annotations"] = RangeAnnotation.deserialize_model(
                visualize.get_entries("range-annotations")
            )

        if visualize.has("text-annotations"):
            init_data["text_annotations"] = (
                StoredConnectorTextAnnotation.deserialize_model(
                    visualize.get_entries("text-annotations")
                )
            )

        return init_data
