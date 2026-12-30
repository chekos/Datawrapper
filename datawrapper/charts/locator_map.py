"""Datawrapper's locator map: the chart type ``locator-map``.

This module holds :class:`LocatorMap`, which draws markers anywhere in the world.
Unlike other chart types it has no table. Its data is a marker file, a JSON list
of markers, which the ``markers`` field reads and writes.
"""

import json
import warnings
from collections import Counter
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, replace
from typing import Any, ClassVar, Literal, Self, cast

from pydantic import ConfigDict, Field, PrivateAttr, SerializeAsAny, field_validator

from datawrapper.__main__ import Datawrapper

from .base import BaseChart
from .models.arrow_markers import ArrowMarker
from .models.custom_basemap import CustomBasemap, ShapeUpload
from .models.kept_settings import (
    KeptSetting,
    read_amount,
    read_flag,
    read_length,
    read_one_of,
    read_text,
    saved_form,
)
from .models.locator import MapLayers, MapView, read_list
from .models.locator_inset import LocatorInset, RegionHighlight
from .models.locator_key import CustomIcon, LocatorKey
from .models.marker_base import DetailedMarker, Marker, OtherMarker, setting
from .models.point_markers import MarkerGroup, PointMarker
from .models.settings import (
    InitData,
    JsonObject,
    JsonValue,
    SettingsReader,
    writable_section,
)
from .models.shape_markers import AreaMarker, LineMarker

#: The looks of a locator map: light, earth, gray and dark
LOCATOR_STYLES = ("dw-light", "dw-earth", "dw-white", "dw-white-invert")
#: A flat map or a globe
LocatorProjection = Literal["mercator", "globe"]
#: The units of the scale bar
ScaleUnit = Literal["metric", "imperial"]

#: The kinds of marker the library has a class for, by Datawrapper's name
MARKER_CLASSES: dict[str, type[Marker]] = {
    PointMarker.KIND: PointMarker,
    MarkerGroup.KIND: MarkerGroup,
    ArrowMarker.KIND: ArrowMarker,
    AreaMarker.KIND: AreaMarker,
    LineMarker.KIND: LineMarker,
}


def read_marker(entry: JsonObject) -> Marker:
    """Build the marker object for one entry of a marker file.

    Args:
        entry: The saved marker.

    Returns:
        A marker of the matching class, or an OtherMarker.

    Examples:
        >>> read_marker({"type": "sticker"}).type
        'sticker'
    """
    kind = SettingsReader(entry).get_str("type", "")
    return MARKER_CLASSES.get(kind, OtherMarker).read_json(entry)


@dataclass(frozen=True)
class MarkerFile:
    """A marker file as it was last read from Datawrapper or saved to it.

    Attributes:
        text: The file's text, empty for a map with no data yet.
        envelope: Everything in the file apart from the markers.
        entries: The saved markers, or ``None`` when the file is to be replaced
            whatever the markers are.
        readable: Whether the file held a list of markers.

    Examples:
        >>> MarkerFile.parse('{"markers": []}').entries
        []
    """

    text: str = ""
    envelope: JsonObject | None = None
    entries: tuple[JsonValue, ...] | list[JsonValue] | None = ()
    readable: bool = True

    @classmethod
    def parse(cls, text: str) -> Self:
        """Read the text of a marker file.

        Args:
            text: The file's text.

        Returns:
            The file. One that cannot be read is marked so.

        Examples:
            >>> MarkerFile.parse("oops").readable
            False
        """
        if not text.strip():
            return cls(text, {}, [])
        try:
            content = json.loads(text)
        except json.JSONDecodeError:
            return cls(text, {}, [], False)
        entries = content.get("markers") if isinstance(content, dict) else None
        if not isinstance(entries, list) or not all(
            isinstance(entry, dict) for entry in entries
        ):
            return cls(text, {}, [], False)
        envelope = {key: value for key, value in content.items() if key != "markers"}
        return cls(text, envelope, entries)


class LocatorMap(BaseChart):
    """A locator map: where something is, with your own markers on a street or world map.

    Use it to point out one or more places, areas or routes. To compare numbers
    across places, use ``SymbolMap`` or ``ChoroplethMap``.

    Data: No table: passing ``data`` is an error. Give a list of ``markers``
    instead.

    A locator map puts markers on a map of anywhere in the world. ``markers`` is
    the list of them. ``view`` says which part of the world shows; a new map with
    no view gets one that shows all its markers. ``style`` picks the look and
    ``layers`` what is drawn.

    A locator map has no table, so it takes no ``data``. Everything in its
    markers is public once the map is published, including coordinates, imported
    data and hidden markers.

    A loaded map is saved as it was, apart from what you change. The marker file
    is uploaded only when a marker was added, removed or changed. A setting left
    as ``None`` is not saved, so Datawrapper uses its own default.

    Loading a map whose marker file cannot be read warns and gives no markers.
    The file is left alone unless you set ``markers = []``, which replaces it.

    Examples:
        >>> chart = LocatorMap(
        ...     title="Where it happened",
        ...     view=MapView(longitude=-73.97, latitude=40.78, zoom=12),
        ...     style="dw-white",
        ... )
        >>> chart.serialize_model()["metadata"]["visualize"]["style"]
        'dw-white'
        >>> chart.serialize_data()
        '{"markers":[]}'
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "chart-type": "locator-map",
                    "title": "Where it happened",
                    "style": "dw-light",
                    "scale": True,
                }
            ]
        },
    )

    #: Fields saved as they are, under one name in ``visualize``
    _OTHER_SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "style": setting(read_text, "style"),
        "projection": setting(read_one_of(LocatorProjection), "projection"),
        "map_labels": setting(read_flag, "mapLabel"),
        "scale": setting(read_flag, "scale"),
        "scale_unit": setting(read_one_of(ScaleUnit), "scaleUnit"),
        "compass": setting(read_flag, "compass"),
        "default_map_size": setting(read_length, "defaultMapSize"),
        "locked": setting(read_flag, "locked"),
        "search_place": setting(read_text, "searchPlace"),
        "max_mountains_pitch": setting(read_amount, "maxMountainsPitch"),
        "upload_max_markers": setting(read_amount, "upload", "maxMarkers"),
        "upload_max_size": setting(read_amount, "upload", "maxSize"),
        "import_markers": setting(read_flag, "importMarkers"),
        "add_region": setting(read_flag, "addRegion"),
        "highlight_region": setting(read_flag, "highlightRegion"),
        "last_tab": setting(read_text, "_last_tab"),
        "stored_markers": setting(read_list, "markers"),
        "highlighted_series": setting(read_list, "highlighted-series"),
        "highlighted_values": setting(read_list, "highlighted-values"),
        "share_automatically": setting(read_flag, "sharing", "auto"),
    }

    #: The marker file as last read or saved; ``None`` for a new map
    _marker_file: MarkerFile | None = PrivateAttr(default=None)

    #: The upload of the inset's outline
    _outline_upload: ShapeUpload = PrivateAttr(
        default_factory=lambda: ShapeUpload("minimap")
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["locator-map"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="locator-map",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #: The markers on the map, drawn in this order
    markers: list[SerializeAsAny[Marker]] = Field(
        default_factory=list[Marker],
        description="The markers on the map, drawn in this order",
    )

    #
    # The view and the look
    #

    #: The part of the world that shows
    view: MapView | None = Field(
        default=None,
        description=(
            "The part of the world that shows. A new map with markers and no view "
            "gets one that shows them all"
        ),
    )

    #: The look of the map:
    #: dw-light (pale blue and gray), dw-earth (green and blue), dw-white (gray),
    #: dw-white-invert (dark) or the name of a style in your own theme. None leaves
    #: what the map already has
    style: str | None = Field(
        default=None,
        description=(
            "The look of the map: dw-light (pale blue and gray), dw-earth (green and blue), dw-white (gray), dw-white-invert (dark) or the name of a style in your own theme. None leaves what the map already has"
        ),
    )

    #: How the round earth is drawn:
    #: mercator (a flat map) or globe
    projection: LocatorProjection | None = Field(
        default=None,
        description="How the round earth is drawn: mercator (a flat map) or globe",
    )

    #: Which parts of the world are drawn
    layers: MapLayers | None = Field(
        default=None,
        description=(
            "Which of roads, water, buildings and so on are drawn. None leaves "
            "what the map already has"
        ),
    )

    #: The key that explains the map's symbols
    key: LocatorKey | None = Field(
        default=None,
        description=(
            "The key that explains the symbols. None leaves what the map already has"
        ),
    )

    #: The small map that shows where this one is
    inset: LocatorInset | None = Field(
        default=None,
        description=(
            "Saved as miniMap, the small map in a corner. None leaves what the map "
            "already has"
        ),
    )

    #: The older way to color in a region
    highlight: RegionHighlight | None = Field(
        default=None,
        description="The older way to color in a region. Use an AreaMarker instead",
    )

    #: Icons of your own, listed with the map
    custom_icons: list[CustomIcon] | None = Field(
        default=None,
        alias="custom-icons",
        description="Saved as customIcons, the icons of your own the editor offers",
    )

    #: Whether the map names places
    map_labels: bool | None = Field(
        default=None,
        alias="map-labels",
        description="Whether the map names places",
    )

    #: Whether there is a scale bar
    scale: bool | None = Field(default=None, description="Whether to show a scale bar")

    #: The units of the scale bar:
    #: metric (kilometers) or imperial (miles)
    scale_unit: ScaleUnit | None = Field(
        default=None,
        alias="scale-unit",
        description="The units of the scale bar: metric (kilometers) or imperial (miles)",
    )

    #: Whether to show a north arrow. Datawrapper always shows one on a map that
    #: is turned
    compass: bool | None = Field(
        default=None,
        description="Whether to show a north arrow. Datawrapper always shows one on a map that is turned",
    )

    #: The width the map was made at
    default_map_size: float | None = Field(
        default=None,
        ge=0,
        alias="default-map-size",
        allow_inf_nan=False,
        description="The width in pixels the map was laid out at",
    )

    #: Whether the view is locked in Datawrapper's editor, so it cannot be moved
    #: by accident. Readers see no difference
    locked: bool | None = Field(
        default=None,
        description="Whether the view is locked in Datawrapper's editor, so it cannot be moved by accident. Readers see no difference",
    )

    #
    # Settings of Datawrapper's editor
    #

    #: Text in the editor's place search box
    search_place: str | None = Field(
        default=None,
        alias="search-place",
        description="Saved as searchPlace, the editor's place search box",
    )

    #: The most the editor lets a map with mountains tilt
    max_mountains_pitch: float | None = Field(
        default=None,
        alias="max-mountains-pitch",
        allow_inf_nan=False,
        description="Saved as maxMountainsPitch, a limit in the editor",
    )

    #: The most markers the editor takes from a file
    upload_max_markers: float | None = Field(
        default=None,
        alias="upload-max-markers",
        allow_inf_nan=False,
        description="Saved as upload.maxMarkers, a limit in the editor",
    )

    #: The largest file the editor takes
    upload_max_size: float | None = Field(
        default=None,
        alias="upload-max-size",
        allow_inf_nan=False,
        description="Saved as upload.maxSize, a limit in the editor",
    )

    #: An editor choice about importing markers
    import_markers: bool | None = Field(
        default=None,
        alias="import-markers",
        description="Saved as importMarkers, a choice in the editor",
    )

    #: A leftover of the editor
    add_region: bool | None = Field(
        default=None,
        alias="add-region",
        description="Saved as addRegion. No effect is known",
    )

    #: A leftover of the editor
    highlight_region: bool | None = Field(
        default=None,
        alias="highlight-region",
        description="Saved as highlightRegion. No effect is known",
    )

    #: The editor tab that was open last
    last_tab: str | None = Field(
        default=None,
        alias="last-tab",
        description="Saved as _last_tab, the editor tab last open",
    )

    #: Where old maps kept their markers
    stored_markers: list[JsonValue] | None = Field(
        default=None,
        alias="stored-markers",
        description=(
            "Saved as visualize.markers, where old maps kept markers. Use markers"
        ),
    )

    #: A leftover shared with other chart types
    highlighted_series: list[JsonValue] | None = Field(
        default=None,
        alias="highlighted-series",
        description="A leftover shared with other chart types. No effect is known",
    )

    #: A leftover shared with other chart types
    highlighted_values: list[JsonValue] | None = Field(
        default=None,
        alias="highlighted-values",
        description="A leftover shared with other chart types. No effect is known",
    )

    #: Whether the map's sharing address is set by Datawrapper
    share_automatically: bool | None = Field(
        default=None,
        alias="share-automatically",
        description="Saved as sharing.auto, whether the share address is automatic",
    )

    @field_validator("data", mode="before")
    @classmethod
    def refuse_tables(cls, value: object) -> object:
        """Refuse data: a locator map has markers instead of a table.

        Args:
            value: The data being set.

        Returns:
            The empty data.

        Raises:
            ValueError: If there is anything in it.

        Examples:
            >>> LocatorMap.refuse_tables([])
            []
        """
        if value is None or (isinstance(value, list) and not value):
            return value
        raise ValueError(
            "A locator map takes no data table. Put markers in `markers`; "
            "PointMarker.from_dataframe() makes them from a table."
        )

    @field_validator("style")
    @classmethod
    def _check_style(cls, value: str | None) -> str | None:
        """Catch a mistyped name of one of Datawrapper's own map styles.

        A theme can add styles of its own, so any other name is allowed.

        Args:
            value: The name of the style.

        Returns:
            The same name.

        Raises:
            ValueError: If the name starts with ``dw-`` and is not one of
                Datawrapper's styles.

        Examples:
            >>> LocatorMap(style="newsroom-light").style
            'newsroom-light'
        """
        if (
            value is not None
            and value.startswith("dw-")
            and value not in LOCATOR_STYLES
        ):
            raise ValueError(
                f"style {value!r} is not one of Datawrapper's own: "
                f"{', '.join(LOCATOR_STYLES)}"
            )
        return value

    @field_validator("markers")
    @classmethod
    def validate_markers(cls, markers: list[Marker]) -> list[Marker]:
        """Require markers of a kind the map can draw.

        Args:
            markers: The markers being set.

        Returns:
            The markers.

        Raises:
            ValueError: If one is a bare Marker, which has no kind.

        Examples:
            >>> LocatorMap.validate_markers([])
            []
        """
        if any(
            not marker.KIND and not isinstance(marker, OtherMarker)
            for marker in markers
        ):
            raise ValueError("Use a marker class, such as PointMarker.")
        return markers

    def __setattr__(self, name: str, value: object) -> None:
        """Change a field, noting when an unreadable marker file is given up.

        Assigning a new empty list to ``markers`` asks for every marker to be
        removed, even when the file could not be read.

        Args:
            name: The field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the value is not one the field takes.

        Examples:
            >>> chart = LocatorMap()
            >>> chart.markers = []
            >>> chart.serialize_data()
            '{"markers":[]}'
        """
        # `markers += []` assigns the same list back, which removes nothing.
        emptied = name == "markers" and value == [] and value is not self.markers
        super().__setattr__(name, value)
        file = self._marker_file if emptied else None
        if file is not None and not file.readable:
            self._marker_file = replace(file, entries=None, readable=True)

    def _markers_json(self) -> list[JsonValue]:
        """Give the markers as they are saved, naming those that need it.

        Returns:
            One dictionary per marker.

        Examples:
            >>> LocatorMap()._markers_json()
            []
        """
        used = {marker.id for marker in self.markers if marker.id is not None}
        number = 0
        for marker in self.markers:
            if marker.needs_name:
                number += 1
                while f"m{number}" in used:
                    number += 1
                marker.id = f"m{number}"
                used.add(marker.id)
        self._check_ids()
        self._check_groups()
        self._check_inset()
        return [marker.to_json() for marker in self.markers]

    def _check_ids(self) -> None:
        """Refuse to save two markers with one name.

        Datawrapper draws shapes wrongly, or not at all, when two share an ``id``.
        Markers that already did in the loaded file are left as they are.

        Returns:
            None.

        Raises:
            ValueError: If an ``id`` is repeated by a new marker, or more often
                than in the file.

        Examples:
            >>> LocatorMap()._check_ids()
        """
        saved = self._marker_file
        in_file = Counter(
            SettingsReader(entry).get_str("id")
            for entry in (saved.entries if saved and saved.entries is not None else ())
            if isinstance(entry, dict)
        )
        new = {marker.id for marker in self.markers if marker.is_new}
        counts = Counter(marker.id for marker in self.markers if marker.id is not None)
        for name, count in counts.items():
            if count > 1 and (name in new or count > in_file[name]):
                raise ValueError(
                    f"Two markers have the id {name!r}. Give each its own, or set "
                    "`id` to None to have one made up."
                )

    def _check_groups(self) -> None:
        """Warn about a new marker in a group the map does not have.

        Returns:
            None.

        Examples:
            >>> LocatorMap()._check_groups()
        """
        groups = {m.id for m in self.markers if m.type == MarkerGroup.KIND}
        for marker in self.markers:
            if not isinstance(marker, DetailedMarker) or not marker.is_new:
                continue
            if marker.group_id is not None and marker.group_id not in groups:
                warnings.warn(
                    f"Marker {marker.title or marker.id!r} is in the group "
                    f"{marker.group_id!r}, but the map has no MarkerGroup with that "
                    "id.",
                    UserWarning,
                    stacklevel=2,
                )

    def _check_inset(self) -> None:
        """Warn about an inset that Datawrapper will leave out.

        A map loaded with a region chosen in Datawrapper's editor already has its
        shape there, so it is not warned about.

        Returns:
            None.

        Examples:
            >>> LocatorMap()._check_inset()
        """
        inset = self.inset
        if inset is None or inset.enabled is not True or inset.kind != "boundary":
            return
        stored = SettingsReader(self.raw_metadata).section("visualize")
        has_shape = stored.section("miniMap").has("bounds") or (
            inset.bounds is not None and inset.bounds._saved is not None
        )
        if inset.outline is None and not has_shape:
            warnings.warn(
                "The inset outlines a region but was not given its shape, so "
                "Datawrapper will leave the inset out. Pass the region's polygons as "
                "LocatorInset(outline=...).",
                UserWarning,
                stacklevel=2,
            )

    def serialize_data(self) -> str | None:
        """Give the marker file to upload.

        A loaded map whose markers have not changed gives the text it was read
        from, so ``update()`` does not upload it again.

        Returns:
            The file's text, or ``None`` for a loaded map with no data and no
            markers.

        Raises:
            ValueError: If markers were added to a map whose marker file could
                not be read, which would replace it.

        Examples:
            >>> LocatorMap().serialize_data()
            '{"markers":[]}'
        """
        entries = self._markers_json()
        saved = self._marker_file
        if saved is not None:
            if saved.entries is not None and entries == list(saved.entries):
                return saved.text if saved.text.strip() else None
            if not saved.readable:
                raise ValueError(
                    "This map's marker file could not be read, so saving markers "
                    "would replace it. Nothing was sent."
                )
        envelope = dict(saved.envelope or {}) if saved is not None else {}
        return json.dumps(
            {**envelope, "markers": entries},
            ensure_ascii=False,
            separators=(",", ":"),
        )

    @classmethod
    def _build(cls, settings: InitData, data: object) -> Self:
        """Make a loaded map from its settings and marker file.

        Args:
            settings: The field values read from the chart's settings.
            data: The marker file's text.

        Returns:
            The map.

        Examples:
            >>> LocatorMap._build({}, '{"markers": []}').markers
            []
        """
        chart = cls(**cast("dict[str, Any]", settings))
        file = MarkerFile.parse(data if isinstance(data, str) else "")
        chart.markers = [
            read_marker(entry)
            for entry in deepcopy(list(file.entries or ()))
            if isinstance(entry, dict)
        ]
        # Kept after the markers, so that filling them in is not taken for a
        # request to empty an unreadable file.
        chart._marker_file = file
        if not file.readable:
            warnings.warn(
                "This map's marker file could not be read, so `markers` is empty. "
                "The file is left alone unless you set `markers = []`.",
                UserWarning,
                stacklevel=3,
            )
        return chart

    def _note_saved_data(self) -> None:
        """Note the marker file Datawrapper now has.

        Returns:
            None.

        Examples:
            >>> LocatorMap()._note_saved_data()
        """
        self._saved_text_data = None
        if self.chart_id in (None, ""):
            return
        text = self.serialize_data()
        if text is None:
            return
        self._saved_text_data = (self.chart_id, text)
        self._marker_file = MarkerFile.parse(text)

    def create(
        self,
        access_token: str | None = None,
        folder_id: int | None = None,
        *,
        team_id: str | None = None,
        workspace: str | None = None,
    ) -> Self:
        """Create the map, working out a view when it has markers and none.

        An inset ``outline`` is uploaded once the map exists.

        Args:
            access_token: Optional Datawrapper API access token.
            folder_id: Optional folder ID to create the map in.
            team_id: Optional ID of the team that should own the chart.
            workspace: Optional short name of the workspace to create it in.

        Returns:
            Self.

        Raises:
            ValueError: If no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> LocatorMap().create()  # doctest: +SKIP
        """
        stored = SettingsReader(self.raw_metadata).section("visualize")
        if self.view is None and not stored.has("view"):
            self.view = MapView.around(
                place for marker in self.markers for place in marker.positions()
            )
        super().create(
            access_token=access_token,
            folder_id=folder_id,
            team_id=team_id,
            workspace=workspace,
        )
        if self.chart_id not in (None, "") and self._outline() is not None:
            self._upload_outline(self._get_client(access_token), self.chart_id)
        return self

    def _outline(self) -> CustomBasemap | None:
        """Give the shape the inset is to outline.

        Returns:
            The shape, or ``None`` when no ``"boundary"`` inset was given one.

        Examples:
            >>> LocatorMap()._outline() is None
            True
        """
        inset = self.inset
        if inset is None or inset.kind != "boundary":
            return None
        return inset.outline

    def _upload_outline(self, client: Datawrapper, chart_id: str) -> None:
        """Upload the inset's outline if the chart does not have it yet.

        Args:
            client: The API client to send with.
            chart_id: The map.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers with an error.

        Examples:
            >>> LocatorMap()._upload_outline(client, "abc12")  # doctest: +SKIP
        """
        outline = self._outline()
        if outline is not None:
            content = outline.to_outline_bytes()
            self._outline_upload.send(client, chart_id, content)

    def _send_update(
        self, client: Datawrapper, chart_id: str, data: str | None
    ) -> None:
        """Send the settings, then the marker file when it changed.

        A map that was never loaded and has no markers sends none, so an update
        cannot empty a map by accident.

        Args:
            client: The API client to send with.
            chart_id: The map to update.
            data: The marker file's text, or ``None`` to send only the settings.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers a request with an error.

        Examples:
            >>> LocatorMap()._send_update(client, "abc12", None)  # doctest: +SKIP
        """
        if self._marker_file is None and not self.markers:
            data = None
        super()._send_update(client, chart_id, data)
        self._upload_outline(client, chart_id)

    def _write_parts(self, visualize: JsonObject) -> None:
        """Write the groups of settings that have a class of their own.

        Args:
            visualize: The ``visualize`` settings being built. They are changed
                in place.

        Returns:
            None.

        Examples:
            >>> visualize: JsonObject = {}
            >>> LocatorMap(layers=MapLayers(roads=False))._write_parts(visualize)
            >>> visualize
            {'visibility': {'roads': False}}
        """
        if self.custom_icons is not None:
            visualize["customIcons"] = [icon.to_json() for icon in self.custom_icons]
        for name, key, _ in _SECTIONS:
            group = getattr(self, name)
            if group is None:
                continue
            section = dict(SettingsReader(visualize).section(key).as_dict())
            group.write(section)
            visualize[key] = section

    def serialize_model(self) -> JsonObject:
        """Turn the map into the settings Datawrapper takes.

        Returns:
            The chart's settings. The markers are sent separately, by
            :meth:`serialize_data`.

        Examples:
            >>> LocatorMap(scale=True).serialize_model()["metadata"]["data"]["json"]
            True
        """
        model = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")
        for name, item in self._OTHER_SETTINGS.items():
            value = getattr(self, name)
            if value is not None:
                item.write(visualize, saved_form(value))
        self._write_parts(visualize)
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Read locator map settings from what Datawrapper saved.

        Args:
            api_response: The JSON response from the chart metadata endpoint.

        Returns:
            Values to build the map from. The markers are read from the marker
            file, not from here.

        Examples:
            >>> read = LocatorMap.deserialize_model(
            ...     {"metadata": {"visualize": {"style": "dw-earth"}}}
            ... )
            >>> read["style"]
            'dw-earth'
        """
        init_data = super().deserialize_model(api_response)
        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        for name, item in cls._OTHER_SETTINGS.items():
            value = item.read(visualize)
            if value is not None:
                init_data[name] = value
        icons = visualize.get_list("customIcons")
        if icons is not None and all(isinstance(icon, dict) for icon in icons):
            init_data["custom_icons"] = [
                CustomIcon.read_json(icon) for icon in icons if isinstance(icon, dict)
            ]
        for name, key, read in _SECTIONS:
            saved = visualize.get_dict(key)
            if saved is not None:
                init_data[name] = read(saved)
        return init_data


#: The groups of settings with a class of their own: field, name in ``visualize``
#: and how to read it
_SECTIONS: list[tuple[str, str, Callable[[JsonObject], object]]] = [
    ("view", "view", MapView.read),
    ("layers", "visibility", MapLayers.read),
    ("key", "key", LocatorKey.read),
    ("inset", "miniMap", LocatorInset.read),
    ("highlight", "highlight", RegionHighlight.read),
]
