"""Datawrapper's symbol map: the chart type ``d3-maps-symbols``.

This module holds :class:`SymbolMap`, which draws a symbol at each latitude and
longitude in a table, on one of Datawrapper's base maps.
"""

from typing import ClassVar, Literal

from pydantic import ConfigDict, Field

from .map_base import MapBase
from .models.settings import JsonObject
from .models.symbols import convert_old_symbol_settings


class SymbolMap(MapBase):
    """Datawrapper's symbol map.

    A symbol map puts a symbol, such as a circle, at each place in a table. Name
    the base map with ``basemap``, the columns with the places' coordinates with
    ``latitude_column`` and ``longitude_column``, and, to size or color the
    symbols by data, ``size_column`` and ``color_column``.

    A setting left as ``None`` is not saved, so Datawrapper uses its own
    default. Settings the class has no field for are kept as they are when a map
    is loaded and saved.

    A row with a blank latitude or longitude, or a place outside the base map, is
    left out without any message. So is a row whose size is 0, blank or negative.
    Swapping latitude and longitude does the same.

    A map that still uses one of Datawrapper's old settings has it turned into the
    current one when it is loaded, as Datawrapper does when it draws it.

    The data of a loaded map is kept as written, row by row and cell by cell, so
    a column of numbers such as ``"20.50"`` is read as text.

    Examples:
        >>> chart = SymbolMap(
        ...     basemap="us-states",
        ...     latitude_column="lat",
        ...     longitude_column="lon",
        ...     size_column="population",
        ... )
        >>> chart.serialize_model()["metadata"]["axes"]
        {'lat': 'lat', 'lon': 'lon', 'area': 'population'}
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "chart-type": "d3-maps-symbols",
                    "title": "Largest cities",
                    "data": [{"lat": 40.7, "lon": -74.0, "population": 8258}],
                    "basemap": "us-states",
                    "latitude-column": "lat",
                    "longitude-column": "lon",
                    "size-column": "population",
                }
            ]
        },
    )

    _COLUMN_AXES: ClassVar[dict[str, str]] = {
        "latitude_column": "lat",
        "longitude_column": "lon",
        "size_column": "area",
        "color_column": "values",
        "address_column": "address",
        "legacy_colors_column": "colors",
    }

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-maps-symbols"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-maps-symbols",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Columns
    #

    #: The column with each place's latitude
    latitude_column: str | None = Field(
        default=None,
        alias="latitude-column",
        description=(
            "The column with each place's latitude, from -90 to 90. When not set, "
            "Datawrapper looks for a column named like 'lat'"
        ),
    )

    #: The column with each place's longitude
    longitude_column: str | None = Field(
        default=None,
        alias="longitude-column",
        description=(
            "The column with each place's longitude, from -180 to 180. When not set, "
            "Datawrapper looks for a column named like 'lon'"
        ),
    )

    #: The column with the numbers that size the symbols
    size_column: str | None = Field(
        default=None,
        alias="size-column",
        description=(
            "The column with the numbers that size the symbols. For arrows, their "
            "length and direction"
        ),
    )

    #: The column with the values that color the symbols
    color_column: str | None = Field(
        default=None,
        alias="color-column",
        description=(
            "The column with the numbers or text that color the symbols. Arrows "
            "do not use it"
        ),
    )

    #: The column with each place's address
    address_column: str | None = Field(
        default=None,
        alias="address-column",
        description=(
            "A column of addresses, only used in the text read out by screen "
            "readers. It does not place anything"
        ),
    )

    #: A column choice some older maps hold
    legacy_colors_column: str | None = Field(
        default=None,
        alias="legacy-colors-column",
        description=(
            "Saved as the 'colors' column choice on some maps. Nothing reads it; "
            "use color_column"
        ),
    )

    @classmethod
    def _convert_old_settings(cls, visualize: JsonObject) -> JsonObject:
        """Turn old symbol map settings into current ones.

        Args:
            visualize: The map's ``visualize`` settings. They are not changed.

        Returns:
            New settings, or ``visualize`` itself when there is nothing to
            convert.

        Examples:
            >>> SymbolMap._convert_old_settings({"fixed-radius": "5"})
            {'fixed-size': 10}
        """
        return convert_old_symbol_settings(visualize)
