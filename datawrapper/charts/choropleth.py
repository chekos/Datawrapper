"""Datawrapper's choropleth map: the chart type ``d3-maps-choropleth``.

This module holds :class:`ChoroplethMap`, which colors the regions of a
Datawrapper base map from a table.
"""

from collections.abc import Sequence
from typing import ClassVar, Literal, Self, get_args

from pydantic import ConfigDict, Field, PrivateAttr, field_validator

from datawrapper.chart_data import ChartDataReader

from .base import BaseChart
from .models.colors import FROM_DATAWRAPPER
from .models.maps import MapColorScale
from .models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import StoredConnectorTextAnnotation, TextAnnotation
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


#: The values that mean "no format was chosen" for each column format setting.
_DEFAULT_FORMATS: dict[str, tuple[str | int, ...]] = {
    "type": ("auto",),
    "number-format": ("auto", "-"),
    "number-divisor": (0,),
    "number-prepend": ("",),
    "number-append": ("",),
}


class ChoroplethMap(BaseChart):
    """Datawrapper's choropleth map.

    A choropleth map colors the regions of a base map, such as the states of
    a country, from a table. Each row names a region with its key and gives it
    a value. Name the base map with ``basemap``, the column of region keys with
    ``key_column`` and the column of values with ``value_column``.

    A setting left as ``None`` is not saved, so Datawrapper uses its own
    default. ``color_scale`` takes a :class:`~datawrapper.MapColorScale` that
    says how values become colors. Settings the class has no field for, such as
    legends, are kept as they are when a map is loaded and saved.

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
        return self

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
        visualize = metadata.section("visualize")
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
        init_data.update(drop_none(settings))

        scale = visualize.get_dict("colorscale")
        if scale:
            init_data["color_scale"] = MapColorScale.model_validate(
                MapColorScale.deserialize_model(scale), context=FROM_DATAWRAPPER
            )

        if visualize.has("text-annotations"):
            init_data["text_annotations"] = (
                StoredConnectorTextAnnotation.deserialize_model(
                    visualize.get_entries("text-annotations")
                )
            )

        return init_data
