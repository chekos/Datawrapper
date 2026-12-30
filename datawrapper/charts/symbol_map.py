"""Datawrapper's symbol map: the chart type ``d3-maps-symbols``.

This module holds :class:`SymbolMap`, which draws a symbol at each latitude and
longitude in a table, on one of Datawrapper's base maps.
"""

import os
from dataclasses import replace
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, PrivateAttr

from datawrapper.__main__ import Datawrapper

from .map_base import MapBase
from .models.colors import ColorValue, read_color
from .models.kept_settings import (
    KeptSetting,
    SavedSection,
    read_flag,
    read_length,
    read_object,
    read_one_of,
    read_share,
    read_text,
)
from .models.points import PointCheck, PointReport
from .models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    writable_section,
)
from .models.symbols import (
    MapArrowStyle,
    MapClustering,
    MapClusterTooltip,
    MapSearch,
    MapSizeLegend,
    MapSymbolShape,
    MapSymbolStroke,
    convert_old_symbol_settings,
)
from .models.transforms import Transform

#: Where the two headings of an arrow size legend are saved, in ``metadata``
_ARROW_TITLES = ("visualize", "legends", "size", "divergingTitle")


class SymbolMap(MapBase):
    """A symbol map: a symbol, such as a circle, at each place, sized or colored by your data.

    Use it for counts at places, such as cities or sites. For rates by region, use
    ``ChoroplethMap``. To point out a few places with labels, use ``LocatorMap``.

    Data: One row per place, with number columns for latitude and longitude
    (``latitude_column`` and ``longitude_column``). ``size_column`` and
    ``color_column`` use more columns.

    A symbol map puts a symbol, such as a circle, at each place in a table. Name
    the base map with ``basemap``, the columns with the places' coordinates with
    ``latitude_column`` and ``longitude_column``, and, to size or color the
    symbols by data, ``size_column`` and ``color_column``.

    ``symbol_shape`` is the shape of the symbols and ``symbol_color`` their color,
    which a ``color_column`` overrides. Without a ``size_column`` every symbol is
    ``fixed_size`` wide and ``max_size`` does nothing. With one, the symbol of the
    largest number is ``max_size`` wide and ``fixed_size`` does nothing.

    ``color_scale`` and ``color_legend`` color the symbols by ``color_column``.
    Arrows use neither: they show the ``size_column``, pointing up in
    ``symbol_color`` and down in ``symbol_color_negative``, and ``arrows`` says
    how they lean. A new arrow map needs a ``size_column``.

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

    _FIRST_KEY: ClassVar[bool] = True

    _COLUMN_AXES: ClassVar[dict[str, str]] = {
        "latitude_column": "lat",
        "longitude_column": "lon",
        "size_column": "area",
        "color_column": "values",
        "address_column": "address",
        "legacy_colors_column": "colors",
    }

    _OTHER_SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **MapBase._OTHER_SETTINGS,
        "symbol_shape": KeptSetting(read_one_of(MapSymbolShape), ("symbol-shape",)),
        "symbol_color": KeptSetting(read_color, ("symbol-color",)),
        "symbol_color_negative": KeptSetting(read_color, ("symbol-color-negative",)),
        "symbol_opacity": KeptSetting(read_share, ("symbol-opacity",)),
        "blend_multiply": KeptSetting(read_flag, ("blend-multiply",)),
        "max_size": KeptSetting(read_length, ("max-size",)),
        "fixed_size": KeptSetting(read_length, ("fixed-size",)),
        "responsive_symbol_size": KeptSetting(read_flag, ("responsive-symbol-size",)),
        "symbol_gradient": KeptSetting(read_object, ("symbol-gradient",)),
        "outlines": KeptSetting(read_flag, ("outlines",)),
        "show_map_key": KeptSetting(read_flag, ("show-map-key",)),
        "cluster_color_aggregation": KeptSetting(read_text, ("cluster-color-aggr",)),
    }

    #: The groups of settings that have a class of their own:
    #: the class, and the names that lead to its dictionary in ``visualize``
    _SECTIONS: ClassVar[dict[str, tuple[type[SavedSection], tuple[str, ...]]]] = {
        "symbol_stroke": (MapSymbolStroke, ("symbol-stroke",)),
        "size_legend": (MapSizeLegend, ("legends", "size")),
        "arrows": (MapArrowStyle, ()),
        "clustering": (MapClustering, ("clustering",)),
        "cluster_tooltip": (MapClusterTooltip, ("clusterTooltip",)),
        "search": (MapSearch, ("search",)),
    }

    #: The shape and size column of a loaded map, as they were read
    _arrows_as_read: tuple[object, ...] | None = PrivateAttr(default=None)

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

    #
    # Symbols
    #

    #: The shape of the symbols:
    #: circle, square, hexagon, diamond, triangle_up, triangle_down, marker, spike (a
    #: tall point) or arrow (which makes an arrow map)
    symbol_shape: MapSymbolShape | None = Field(
        default=None,
        alias="symbol-shape",
        description=(
            "The shape of the symbols: circle, square, hexagon, diamond, triangle_up, triangle_down, marker, spike (a tall point) or arrow (which makes an arrow map)"
        ),
    )

    #: The color of the symbols, or of arrows that point up
    symbol_color: ColorValue | None = Field(
        default=None,
        alias="symbol-color",
        description=(
            "The color of the symbols: text such as #c71e1d, or a number from the "
            "theme's palette. A color_column overrides it. For arrows, the color of "
            "those for numbers above zero"
        ),
    )

    #: The color of arrows for numbers below zero
    symbol_color_negative: ColorValue | None = Field(
        default=None,
        alias="symbol-color-negative",
        description="The color of arrows for numbers below zero",
    )

    #: How solid the symbols are, from 0 to 1
    symbol_opacity: float | None = Field(
        default=None,
        ge=0,
        le=1,
        alias="symbol-opacity",
        allow_inf_nan=False,
        description="How solid the symbols are, from 0 to 1",
    )

    #: Whether symbols get darker where they overlap, which shows how crowded a
    #: place is. Works best with see-through symbols (symbol_opacity)
    blend_multiply: bool | None = Field(
        default=None,
        alias="blend-multiply",
        description="Whether symbols get darker where they overlap, which shows how crowded a place is. Works best with see-through symbols (symbol_opacity)",
    )

    #: The width of the largest symbol, on a map with a size column
    max_size: float | None = Field(
        default=None,
        ge=0,
        alias="max-size",
        allow_inf_nan=False,
        description=(
            "The size of the symbol of the largest number. Only for a map with a "
            "size_column"
        ),
    )

    #: The width of every symbol, on a map without a size column
    fixed_size: float | None = Field(
        default=None,
        ge=0,
        alias="fixed-size",
        allow_inf_nan=False,
        description="The size of every symbol. Only for a map without a size_column",
    )

    #: Whether symbols shrink on narrow screens
    responsive_symbol_size: bool | None = Field(
        default=None,
        alias="responsive-symbol-size",
        description=(
            "Whether the largest size shrinks, by at most half, on screens narrower "
            "than 450 pixels"
        ),
    )

    #: The outline around each symbol
    symbol_stroke: MapSymbolStroke | None = Field(
        default=None,
        alias="symbol-stroke",
        description=(
            "The outline around each symbol. None leaves the one the map already "
            "has, or none"
        ),
    )

    #: The key that shows what the sizes mean
    size_legend: MapSizeLegend | None = Field(
        default=None,
        alias="size-legend",
        description=(
            "The key that shows what the sizes mean. None leaves the one the map "
            "already has, or none"
        ),
    )

    #: How arrows lean
    arrows: MapArrowStyle | None = Field(
        default=None,
        description="How arrows lean. None leaves what the map already has",
    )

    #: How symbols that are close together are gathered
    clustering: MapClustering | None = Field(
        default=None,
        description=(
            "How close symbols are gathered into one. None leaves what the map "
            "already has"
        ),
    )

    #: The box of details that shows over a cluster
    cluster_tooltip: MapClusterTooltip | None = Field(
        default=None,
        alias="cluster-tooltip",
        description=(
            "The box of details over a cluster. None leaves what the map already has"
        ),
    )

    #: The box in which a reader looks for a place
    search: MapSearch | None = Field(
        default=None,
        description=(
            "The box in which a reader looks for a place. None leaves what the map "
            "already has, or none"
        ),
    )

    #
    # Settings with no known effect
    #

    #: A gradient that some maps hold
    symbol_gradient: JsonObject | None = Field(
        default=None,
        alias="symbol-gradient",
        description="Saved as symbol-gradient. No effect is known",
    )

    #: A yes or no that some maps hold
    outlines: bool | None = Field(
        default=None, description="Saved as outlines. No effect is known"
    )

    #: Part of the old legend settings
    show_map_key: bool | None = Field(
        default=None,
        alias="show-map-key",
        description="Part of the old legend settings. No effect is known on its own",
    )

    #: A choice saved with clustering by older maps
    cluster_color_aggregation: str | None = Field(
        default=None,
        alias="cluster-color-aggregation",
        description=(
            "Saved as cluster-color-aggr. No effect is known; "
            "clustering.color_aggregation is the current setting"
        ),
    )

    def _note_loaded(self, visualize: JsonObject) -> None:
        """Remember what a loaded map held, so that only changes are checked.

        Args:
            visualize: The ``visualize`` settings, with old settings converted.

        Returns:
            None.

        Examples:
            >>> SymbolMap()._note_loaded({})
        """
        super()._note_loaded(visualize)
        if "symbol-shape" in visualize:
            self._arrows_as_read = (self.symbol_shape, self.size_column)

    def _check_arrows(self) -> None:
        """Refuse an arrow map with no column to draw the arrows from.

        Without one, Datawrapper picks a column of numbers by itself. A loaded map
        whose shape and size column are unchanged is left alone.

        Returns:
            None.

        Raises:
            ValueError: If an arrow map has no ``size_column``.

        Examples:
            >>> SymbolMap(symbol_shape="arrow")._check_arrows()
            Traceback (most recent call last):
            ...
            ValueError: An arrow map needs size_column, the column of numbers that gives each arrow its length and direction.
        """
        if (
            self.symbol_shape == "arrow"
            and self.size_column in (None, "")
            and (self.symbol_shape, self.size_column) != self._arrows_as_read
        ):
            raise ValueError(
                "An arrow map needs size_column, the column of numbers that gives "
                "each arrow its length and direction."
            )

    def _draws_arrow_legend(self) -> bool:
        """Say whether the map shows a size legend for arrows.

        Returns:
            ``True`` when the shape is ``arrow`` and there is a legend that is not
            switched off.

        Examples:
            >>> SymbolMap(symbol_shape="arrow")._draws_arrow_legend()
            False
        """
        legend = self.size_legend
        return (
            self.symbol_shape == "arrow"
            and legend is not None
            and legend.enabled is not False
        )

    def _write_arrow_titles(self, visualize: JsonObject) -> None:
        """Give an arrow size legend both of its headings.

        Datawrapper's newest maps draw the legend and no arrows unless both are
        saved, even as empty text. They are added when the legend or the shape is
        new or changed; a heading you take away is saved as empty text.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.

        Returns:
            None.

        Examples:
            >>> visualize: JsonObject = {"symbol-shape": "arrow"}
            >>> chart = SymbolMap(symbol_shape="arrow", size_legend={})
            >>> chart._write_arrow_titles(visualize)
            >>> visualize["legends"]["size"]["divergingTitle"]
            {'positive': '', 'negative': ''}
        """
        stored = SettingsReader(self.raw_metadata).section("visualize")
        removed = [
            path
            for path in super()._removed_settings()
            if path[: len(_ARROW_TITLES)] == _ARROW_TITLES
        ]
        written = SettingsReader(visualize)
        if not removed and (
            written.section("legends").get_dict("size")
            == stored.section("legends").get_dict("size")
            and self.symbol_shape == stored.get("symbol-shape")
        ):
            return
        titles = writable_section(visualize, *_ARROW_TITLES[1:])
        for name in ("positive", "negative"):
            if _ARROW_TITLES in removed or (*_ARROW_TITLES, name) in removed:
                titles[name] = ""
            else:
                titles.setdefault(name, "")

    def _removed_settings(self) -> list[tuple[str, ...]]:
        """Name the settings to remove, keeping the headings of arrow legends.

        Returns:
            Their paths inside ``metadata``. An arrow legend's headings are never
            among them: they are saved as empty text instead.

        Examples:
            >>> SymbolMap()._removed_settings()
            []
        """
        removed = super()._removed_settings()
        if not self._draws_arrow_legend():
            return removed
        return [path for path in removed if path[: len(_ARROW_TITLES)] != _ARROW_TITLES]

    def _send_update(
        self, client: Datawrapper, chart_id: str, data: str | None
    ) -> None:
        """Send the map, and remember the arrow headings that were emptied.

        Args:
            client: The API client to send with.
            chart_id: The map to update.
            data: The CSV text to upload, or ``None`` to send only the settings.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers a request with an error.

        Examples:
            >>> SymbolMap()._send_update(client, "abc12", None)  # doctest: +SKIP
        """
        emptied: list[str] = []
        if self._draws_arrow_legend():
            removed = set(super()._removed_settings())
            emptied = [
                name
                for name in ("positive", "negative")
                if {_ARROW_TITLES, (*_ARROW_TITLES, name)} & removed
            ]
        super()._send_update(client, chart_id, data)
        if emptied:
            # Otherwise the old text stays here and the next save sends it again.
            titles = writable_section(self.raw_metadata, *_ARROW_TITLES)
            for name in emptied:
                titles[name] = ""

    def check_points(
        self, check_bounds: bool = False, access_token: str | None = None
    ) -> PointReport:
        """List the rows of the data that will not be drawn.

        Datawrapper leaves them out without any message. Corrections made to
        cells in Datawrapper's editor are applied. Nothing uses the network
        unless ``check_bounds`` is set.

        Args:
            check_bounds: Whether to also ask Datawrapper for the rectangle around
                the base map and list the rows outside it. This is a hint only.
            access_token: Optional Datawrapper API access token for
                ``check_bounds``. If not given, the token the map was loaded or
                saved with is used, or else ``DATAWRAPPER_ACCESS_TOKEN`` when it
                is set. Datawrapper's own base maps need none.

        Returns:
            The rows with blank, unreadable or impossible coordinates, hidden
            sizes or places outside the base map, counted from 1.

        Raises:
            ValueError: If ``latitude_column`` or ``longitude_column`` is not
                set, the data has no such column, or ``check_bounds`` is set
                with no ``basemap``.
            FailedRequestError: If Datawrapper answers with an error other than
                not found.

        Examples:
            >>> chart = SymbolMap(
            ...     data=[{"lat": 59.9, "lon": 10.7}, {"lat": None, "lon": 5.3}],
            ...     latitude_column="lat",
            ...     longitude_column="lon",
            ... )
            >>> chart.check_points().unreadable_coordinates
            [2]
        """
        if self.latitude_column in (None, "") or self.longitude_column in (None, ""):
            raise ValueError(
                "Set latitude_column and longitude_column to check the points of a map."
            )
        if check_bounds and self.basemap in (None, ""):
            raise ValueError("Set basemap to compare the points with its edges.")
        if not self._first_row_names_columns():
            return PointReport(
                cannot_check=(
                    "The column names of this map are not the first row of its data: "
                    "rows and columns are swapped, or the first row is not read as "
                    "names (the transpose and horizontal-header data settings)."
                )
            )
        header, *rows = self._drawn_table()
        for column in (self.latitude_column, self.longitude_column, self.size_column):
            if column not in (None, "") and column not in header:
                raise ValueError(f"The data has no column {column!r}.")
        latitude = header.index(self.latitude_column)
        longitude = header.index(self.longitude_column)
        size = None
        formats = Transform.model_validate(self.transformations).column_format
        text_sizes = any(
            entry.column == self.size_column and entry.type == "text"
            for entry in formats
        )
        if self.size_column not in (None, "") and not text_sizes:
            size = header.index(self.size_column)
        check = PointCheck(
            [
                (row[latitude], row[longitude], None if size is None else row[size])
                for row in rows
            ],
            negatives_drawn=self.symbol_shape == "arrow",
            sizes_are_numbers=any(
                entry.column == self.size_column and entry.type == "number"
                for entry in formats
            ),
        )
        if not check_bounds:
            report = check.run()
        else:
            kept = self._client._access_token if self._client else None
            token = access_token or kept or os.getenv("DATAWRAPPER_ACCESS_TOKEN")
            report = check.run(Datawrapper(access_token=token), self.basemap)
        if text_sizes:
            return replace(
                report,
                cannot_check_sizes=(
                    "the size column is set to be read as text, so every row is "
                    "drawn at the same size"
                ),
            )
        return report

    def _write_layers(self, visualize: JsonObject) -> None:
        """Write the groups of settings that have a class of their own.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.

        Returns:
            None.

        Examples:
            >>> visualize: JsonObject = {}
            >>> SymbolMap(symbol_stroke={"enabled": False})._write_layers(visualize)
            >>> visualize
            {'symbol-stroke': {'enabled': False}}
        """
        for field, (_, path) in self._SECTIONS.items():
            group = getattr(self, field)
            if group is None:
                continue
            saved = SettingsReader(visualize)
            for name in path:
                saved = saved.section(name)
            section = dict(saved.as_dict())
            group.write(section)
            if not path:
                visualize.update(section)
            elif section:
                writable_section(visualize, *path[:-1])[path[-1]] = section
        # What a save adds on its own is not a field's, so it is never removed.
        if self._noting:
            return
        self._check_arrows()
        if self._draws_arrow_legend():
            self._write_arrow_titles(visualize)

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response into symbol map settings.

        Args:
            api_response: The JSON response from the chart metadata endpoint.

        Returns:
            Dictionary that can be used to initialize the model.

        Examples:
            >>> read = SymbolMap.deserialize_model(
            ...     {"metadata": {"visualize": {"symbol-stroke": {"opacity": "1"}}}}
            ... )
            >>> read["symbol_stroke"].opacity
            1.0
        """
        init_data = super().deserialize_model(api_response)
        visualize = SettingsReader(api_response).section("metadata")
        visualize = SettingsReader(
            cls._convert_old_settings(visualize.section("visualize").as_dict())
        )
        for field, (section_class, path) in cls._SECTIONS.items():
            saved = visualize
            for name in path:
                saved = saved.section(name)
            group = section_class.read(saved.as_dict())
            # Nothing to say when none of its settings are saved.
            if any(value is not None for value in group.model_dump().values()):
                init_data[field] = group
        return init_data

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
