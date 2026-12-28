"""Datawrapper's choropleth map: the chart type ``d3-maps-choropleth``.

This module holds :class:`ChoroplethMap`, which colors the regions of a
Datawrapper base map from a table.
"""

import csv
import io
import os
from collections.abc import Sequence
from typing import ClassVar, Literal, get_args

import pandas as pd
from pydantic import ConfigDict, Field, PrivateAttr

from datawrapper.__main__ import Datawrapper

from .map_base import MapAlignment, MapBase, MapView, ZoomButtonPosition
from .models.colors import FROM_DATAWRAPPER
from .models.kept_settings import KeptSetting, read_flag, read_text
from .models.maps import (
    MapLegendOrientation,
    MapPatternLegend,
    MapPatterns,
    MapPlaceLabel,
)
from .models.regions import RegionCheck, RegionReport
from .models.settings import InitData, JsonObject, SettingsReader, writable_section
from .models.transforms import Transform

__all__ = ["ChoroplethMap", "MapAlignment", "MapView", "ZoomButtonPosition"]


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


class ChoroplethMap(MapBase):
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

    _COLUMN_AXES: ClassVar[dict[str, str]] = {
        "key_column": "keys",
        "value_column": "values",
        "label_column": "labels",
        "pattern_column": "pattern",
    }

    _VISUALIZE_KEYS: ClassVar[dict[str, str]] = {
        **MapBase._VISUALIZE_KEYS,
        "basemap_key": "map-key-attr",
        "hide_empty_regions": "hide-empty-regions",
    }

    _OTHER_SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **MapBase._OTHER_SETTINGS,
        "avoid_label_overlap": KeptSetting(read_flag, ("avoid-label-overlap",)),
        "label_format": KeptSetting(read_text, ("map-label-format",)),
        "combined_legend_orientation": KeptSetting(
            _read_orientation, ("legends", "combined", "orientation")
        ),
    }

    #: Set once ``map_view`` is assigned, so a view you asked for is never changed
    _view_assigned: bool = PrivateAttr(default=False)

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
    # Cropping
    #

    #: Whether to leave out regions that have no value
    hide_empty_regions: bool | None = Field(
        default=None,
        alias="hide-empty-regions",
        description=(
            "Whether to leave out regions with no data. Turning it on also crops "
            "the map, unless you set map_view yourself"
        ),
    )

    #
    # Labels and legends
    #

    #: Place names drawn on the map
    # Dictionaries are turned into label objects by the inherited validator.
    place_labels: Sequence[MapPlaceLabel] = Field(
        default_factory=list,
        alias="place-labels",
        description=(
            "Place names drawn on the map. An empty list removes the saved ones. "
            "Not to be used with label_column"
        ),
    )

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

    #: How the color and pattern legends are placed when they share a position
    combined_legend_orientation: MapLegendOrientation | None = Field(
        default=None,
        alias="combined-legend-orientation",
        description=(
            "Side by side ('horizontal') or stacked ('vertical'), for color and "
            "pattern legends in the same position"
        ),
    )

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

    def _note_loaded(self, visualize: JsonObject) -> None:
        """Remember what a map held when it was read, so that only changes are checked.

        Args:
            visualize: The ``visualize`` settings, with old settings converted.

        Returns:
            None.

        Examples:
            >>> ChoroplethMap()._note_loaded({})
        """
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
        super()._note_loaded(visualize)

    def _note_saved(self) -> None:
        """Remember the pattern values that were just saved.

        Returns:
            None.

        Examples:
            >>> ChoroplethMap()._note_saved()
        """
        self._note_pattern_values()

    def _write_columns(self, model: JsonObject) -> None:
        """Write the column choices, and keep the keys of a new map as text.

        Args:
            model: The serialized chart. It is changed in place.

        Returns:
            None.

        Examples:
            >>> model: JsonObject = {}
            >>> ChoroplethMap(key_column="fips")._write_columns(model)
            >>> model["metadata"]["axes"]
            {'keys': 'fips'}
        """
        super()._write_columns(model)
        self._keep_key_column_as_text(model)

    def _write_own_settings(
        self, visualize: JsonObject, stored: SettingsReader
    ) -> None:
        """Crop the map when empty regions are newly hidden.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.
            stored: The ``visualize`` settings as read from Datawrapper.

        Returns:
            None.

        Examples:
            >>> visualize: JsonObject = {}
            >>> ChoroplethMap(hide_empty_regions=True)._write_own_settings(
            ...     visualize, SettingsReader({})
            ... )
            >>> visualize
            {'mapView': 'crop'}
        """
        # Hiding empty regions does nothing on a full map, so crop when it is
        # newly turned on and the user has not chosen a view.
        turned_on = self.hide_empty_regions and not stored.get_bool(
            "hide-empty-regions"
        )
        chosen = self._view_assigned and self.map_view is not None
        if turned_on and not chosen and self.map_view == stored.get("mapView"):
            visualize["mapView"] = "crop"

    def _write_layers(self, visualize: JsonObject) -> None:
        """Write the patterns and their key.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.

        Returns:
            None.

        Raises:
            ValueError: If the patterns would not be drawn.

        Examples:
            >>> visualize: JsonObject = {}
            >>> ChoroplethMap()._write_layers(visualize)
            >>> visualize
            {}
        """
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

    def _turn_on_labels(
        self,
        visualize: JsonObject,
        read: SettingsReader,
        shows_places: bool,
        new_places: bool,
    ) -> None:
        """Turn on column labels or place labels, whichever was asked for.

        Args:
            visualize: The ``visualize`` settings being built. They are changed in
                place.
            read: The ``labels`` settings as read from Datawrapper.
            shows_places: Whether any place label is shown.
            new_places: Whether a shown place label was added.

        Returns:
            None.

        Raises:
            ValueError: If place labels and a label column would both be needed.

        Examples:
            >>> visualize: JsonObject = {}
            >>> ChoroplethMap(label_column="name")._turn_on_labels(
            ...     visualize, SettingsReader({}), False, False
            ... )
            >>> visualize["labels"]
            {'enabled': True, 'type': 'column'}
        """
        axes = SettingsReader(self.raw_metadata).section("axes")
        new_column = bool(self.label_column) and self.label_column != (
            axes.get_str("labels")
        )
        drawn = read.get_str("type") if read.get_bool("enabled") else None
        # A column choice left over on a map that draws places is not asked for.
        if (
            self.label_column
            and shows_places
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
            cls._convert_old_settings(metadata.section("visualize").as_dict())
        )
        basemap_key = visualize.get_str("map-key-attr")
        if basemap_key is not None:
            init_data["basemap_key"] = basemap_key
        hidden = visualize.get_bool("hide-empty-regions")
        if hidden is not None:
            init_data["hide_empty_regions"] = hidden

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

        return init_data
