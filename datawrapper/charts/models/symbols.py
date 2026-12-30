"""The settings that only symbol maps have."""

from typing import ClassVar, Literal

from pydantic import Field, JsonValue

from .colors import ColorValue, read_color, read_number, whole
from .kept_settings import (
    KeptSetting,
    SavedSection,
    read_amount,
    read_flag,
    read_length,
    read_numbers,
    read_one_of,
    read_share,
    read_text,
    read_texts,
)
from .maps import (
    MapLegendPosition,
    convert_old_map_settings,
    is_set,
    rename_tooltip_text,
)
from .settings import JsonObject, SettingsReader

#: The shape of a symbol map's symbols
MapSymbolShape = Literal[
    "circle",
    "square",
    "hexagon",
    "diamond",
    "triangle_up",
    "triangle_down",
    "marker",
    "spike",
    "arrow",
]

#: Whether a symbol's outline takes the symbol's color or one of its own
MapStrokeMode = Literal["same", "fixed"]


#: How the symbols of a size legend are arranged
MapSizeLegendLayout = Literal["stacked", "nested"]

#: Whether the values of a size legend were chosen by Datawrapper or by hand
MapSizeLegendValues = Literal["auto", "custom"]

#: Where a size legend's title sits
MapSizeLegendTitlePosition = Literal["left", "right", "above", "below"]

#: Where a size legend's labels sit
MapSizeLegendLabelPosition = Literal["right", "below"]


#: Whether arrows lean the same way up and down, or point to opposite sides
MapArrowAngleType = Literal["symmetric", "opposite"]


class MapArrowStyle(SavedSection):
    """How the arrows of a symbol map lean.

    Give one to ``SymbolMap(symbol_shape="arrow", arrows=...)``. A setting left
    as ``None`` is not saved. ``angle_type`` is ``symmetric`` (arrows for numbers
    above and below zero lean to mirrored sides) or ``opposite`` (they point
    opposite ways). ``symmetric_angle`` is the angle, in degrees, of
    ``symmetric`` arrows and ``opposed_angle`` that of ``opposite`` ones.

    Examples:
        >>> MapArrowStyle(angle_type="opposite", opposed_angle=25).opposed_angle
        25.0
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "angle_type": KeptSetting(
            read_one_of(MapArrowAngleType), ("arrow-angle-type",)
        ),
        "opposed_angle": KeptSetting(read_amount, ("arrow-opposed-angle",)),
        "symmetric_angle": KeptSetting(read_amount, ("arrow-symmetric-angle",)),
    }

    #: How arrows for numbers below zero lean:
    #: symmetric (mirrored to the arrows above zero) or opposite (pointing the
    #: opposite way)
    angle_type: MapArrowAngleType | None = Field(
        default=None,
        description="How arrows for numbers below zero lean: symmetric (mirrored to the arrows above zero) or opposite (pointing the opposite way)",
    )

    #: The angle of ``opposite`` arrows, in degrees
    opposed_angle: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The angle of opposite arrows, in degrees",
    )

    #: The angle of ``symmetric`` arrows, in degrees
    symmetric_angle: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The angle of symmetric arrows, in degrees",
    )


#: How a symbol map gathers symbols that are close together
MapClusterKind = Literal["noverlap", "hexbin"]

#: How the sizes of the symbols in a cluster are combined
MapClusterAggregation = Literal["none", "sum", "mean", "median", "max"]

#: How the colors of the symbols in a cluster are combined
MapClusterColorAggregation = Literal["none", "sum", "mean", "median", "max", "first"]


class MapClustering(SavedSection):
    """How a symbol map gathers symbols that are close together into one.

    Give one to ``SymbolMap(clustering=...)``. Clustering is on unless you set
    ``enabled=False``. Spikes and arrows are never clustered, and clustering
    stops once a reader zooms all the way in.

    ``kind`` is ``noverlap`` (gather symbols that would overlap) or ``hexbin``
    (gather them by hexagon). ``aggregation`` sizes a cluster from the size
    column, and ``color_aggregation`` colors it from the color column. ``size``
    is the size of a cluster, ``grid_size`` the size of the hexagons and
    ``color`` the color of a cluster. ``show_count`` writes the number of
    symbols on each. No effect was seen of ``iterations`` and ``tolerance``.

    Examples:
        >>> clustering = MapClustering(aggregation="sum", show_count=True)
        >>> clustering.enabled
        True
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": KeptSetting(read_flag, ("enabled",)),
        "kind": KeptSetting(read_one_of(MapClusterKind), ("type",)),
        "aggregation": KeptSetting(
            read_one_of(MapClusterAggregation), ("aggregation",)
        ),
        "color_aggregation": KeptSetting(
            read_one_of(MapClusterColorAggregation), ("aggregationColor",)
        ),
        "color": KeptSetting(read_color, ("color",)),
        "size": KeptSetting(read_length, ("size",)),
        "grid_size": KeptSetting(read_length, ("gridSize",)),
        "iterations": KeptSetting(read_length, ("iterations",)),
        "tolerance": KeptSetting(read_amount, ("tolerance",)),
        "show_count": KeptSetting(read_flag, ("showCount",)),
    }

    #: Whether to gather symbols that are close together
    enabled: bool | None = Field(
        default=True, description="Whether to gather symbols that are close together"
    )

    #: How symbols are gathered:
    #: noverlap (merged so they do not overlap) or hexbin (counted in a grid of
    #: hexagons)
    kind: MapClusterKind | None = Field(
        default=None,
        description="How symbols are gathered: noverlap (merged so they do not overlap) or hexbin (counted in a grid of hexagons)",
    )

    #: How a cluster is sized:
    #: none, sum, mean, median or max
    aggregation: MapClusterAggregation | None = Field(
        default=None,
        description="How a cluster is sized: none, sum, mean, median or max",
    )

    #: How a cluster is colored:
    #: none, sum, mean, median, max or first
    color_aggregation: MapClusterColorAggregation | None = Field(
        default=None,
        description="How a cluster is colored: none, sum, mean, median, max or first",
    )

    #: The color of a cluster
    color: ColorValue | None = Field(default=None, description="The color of a cluster")

    #: The size of a cluster
    size: float | None = Field(
        default=None, ge=0, allow_inf_nan=False, description="The size of a cluster"
    )

    #: The size of the hexagons
    grid_size: float | None = Field(
        default=None, ge=0, allow_inf_nan=False, description="The size of the hexagons"
    )

    #: A number Datawrapper keeps for the clusters. No effect on the map was seen
    iterations: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
        description="A number Datawrapper keeps for the clusters. No effect on the map was seen",
    )

    #: A number Datawrapper keeps for the clusters. No effect on the map was seen
    tolerance: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="A number Datawrapper keeps for the clusters. No effect on the map was seen",
    )

    #: Whether to write the number of symbols on each cluster
    show_count: bool | None = Field(
        default=None,
        description="Whether to write the number of symbols on each cluster",
    )


class MapClusterTooltip(SavedSection):
    """The box of details that shows over a cluster of a symbol map.

    Give one to ``SymbolMap(cluster_tooltip=...)``. It is shown unless you set
    ``enabled=False``. The text can use ``{{ LENGTH(symbols) }}``, the number of
    symbols in the cluster, and ``{{ first.column }}``, a value of its first one.

    Examples:
        >>> MapClusterTooltip(body="{{ LENGTH(symbols) }} stations").enabled
        True
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": KeptSetting(read_flag, ("enabled",)),
        "sticky": KeptSetting(read_flag, ("sticky",)),
        "title": KeptSetting(read_text, ("title",)),
        "body": KeptSetting(read_text, ("body",)),
        "migrated": KeptSetting(read_flag, ("migrated",)),
    }

    #: Whether to show a box of details when a reader points at a cluster
    enabled: bool | None = Field(
        default=True,
        description="Whether to show a box of details when a reader points at a cluster",
    )

    #: Whether it stays open after a click
    sticky: bool | None = Field(
        default=None, description="Whether it stays open after a click"
    )

    #: The heading of the box shown for a cluster
    title: str | None = Field(
        default=None, description="The heading of the box shown for a cluster"
    )

    #: The text of the box shown for a cluster
    body: str | None = Field(
        default=None, description="The text of the box shown for a cluster"
    )

    #: Saved on one converted from an older form. No effect is known
    migrated: bool | None = Field(
        default=None,
        description="Saved on one converted from an older form. No effect is known",
    )


class MapSearch(SavedSection):
    """The box above a symbol map in which a reader looks for a place.

    Give one to ``SymbolMap(search=...)``. It is shown unless you set
    ``enabled=False``; a map with no saved search box has none. ``column`` is the
    column of text the reader searches, the first one when not set. Giving
    ``additional_columns`` to search too turns on ``search_additional``.
    ``position`` is such as ``top-left`` or ``bottom-left``; one that starts with
    ``bottom`` puts the box under the map. To change ``additional_columns``,
    assign the whole list.

    Examples:
        >>> search = MapSearch(column="City", additional_columns=["State"])
        >>> search.enabled, search.search_additional
        (True, True)
    """

    _PARTNERS: ClassVar[dict[str, tuple[str, object]]] = {
        "additional_columns": ("search_additional", True)
    }

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": KeptSetting(read_flag, ("enabled",)),
        "column": KeptSetting(read_text, ("columns", "main")),
        "additional_columns": KeptSetting(read_texts, ("columns", "additional")),
        "search_additional": KeptSetting(read_flag, ("searchAdditional",)),
        "placeholder": KeptSetting(read_text, ("placeholder",)),
        "position": KeptSetting(read_text, ("position",)),
    }

    #: Whether to show the search box
    enabled: bool | None = Field(
        default=True, description="Whether to show the search box"
    )

    #: The column of text a reader searches
    column: str | None = Field(
        default=None, description="The column of text a reader searches"
    )

    #: More columns to search, besides the main one. Setting it turns on
    #: search_additional
    additional_columns: list[str] | None = Field(
        default=None,
        description="More columns to search, besides the main one. Setting it turns on search_additional",
    )

    #: Whether the search also looks in additional_columns
    search_additional: bool | None = Field(
        default=None, description="Whether the search also looks in additional_columns"
    )

    #: The words shown in the empty box
    placeholder: str | None = Field(
        default=None, description="The words shown in the empty box"
    )

    #: Where the box sits
    position: str | None = Field(
        default=None, description="Where the box sits, such as top-left"
    )


class MapSymbolStroke(SavedSection):
    """The outline around each symbol of a symbol map.

    Give one to ``SymbolMap(symbol_stroke=...)``. The outline is shown unless you
    set ``enabled=False``; a map with no saved outline has none. ``mode`` is
    ``same`` (the symbol's own color) or ``fixed`` (``color``). Giving ``color``
    sets ``mode`` to ``fixed``, unless you give ``mode`` yourself. ``opacity``
    runs from 0 (not seen) to 1 (solid).

    Examples:
        >>> stroke = MapSymbolStroke(color="#ffffff")
        >>> stroke.enabled, stroke.mode
        (True, 'fixed')
    """

    _PARTNERS: ClassVar[dict[str, tuple[str, object]]] = {"color": ("mode", "fixed")}

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": KeptSetting(read_flag, ("enabled",)),
        "mode": KeptSetting(read_one_of(MapStrokeMode), ("mode",)),
        "color": KeptSetting(read_color, ("color",)),
        "opacity": KeptSetting(read_share, ("opacity",)),
    }

    #: Whether to draw an outline around the symbols
    enabled: bool | None = Field(
        default=True, description="Whether to draw an outline around the symbols"
    )

    #: Where the outline's color comes from:
    #: same (a shade of the symbol's color) or fixed (the one in color)
    mode: MapStrokeMode | None = Field(
        default=None,
        description="Where the outline's color comes from: same (a shade of the symbol's color) or fixed (the one in color)",
    )

    #: The color of a ``fixed`` outline
    color: ColorValue | None = Field(
        default=None, description="Its color: text such as #ffffff, or a number"
    )

    #: How solid the outline is, from 0 to 1
    opacity: float | None = Field(
        default=None,
        ge=0,
        le=1,
        allow_inf_nan=False,
        description="How solid it is, from 0 to 1",
    )


class MapSizeLegend(SavedSection):
    """The key that shows what the sizes of a symbol map's symbols mean.

    Give one to ``SymbolMap(size_legend=...)``. It is shown unless you set
    ``enabled=False``; a map with no saved size legend has none.

    ``position`` puts it above, below or in a corner of the map. ``layout`` is
    ``stacked`` (side by side) or ``nested`` (one inside another, for circles,
    squares and spikes). ``values`` are the numbers to show a symbol for, chosen
    by Datawrapper when not set; giving them sets ``values_setting`` to
    ``custom``. Giving ``title`` turns on ``show_title``.

    ``label_position`` is ``right`` or ``below`` (arrow legends always draw
    their labels below). ``show_values``, ``positive_title`` and
    ``negative_title`` are only for arrows. To change ``values``, assign the whole
    list.

    Examples:
        >>> legend = MapSizeLegend(title="People", values=[1000, 5000])
        >>> legend.show_title, legend.values_setting
        (True, 'custom')
    """

    _PARTNERS: ClassVar[dict[str, tuple[str, object]]] = {
        "title": ("show_title", True),
        "values": ("values_setting", "custom"),
    }

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": KeptSetting(read_flag, ("enabled",)),
        "position": KeptSetting(read_one_of(MapLegendPosition), ("position",)),
        "layout": KeptSetting(read_one_of(MapSizeLegendLayout), ("type",)),
        "values": KeptSetting(read_numbers, ("values",)),
        "values_setting": KeptSetting(
            read_one_of(MapSizeLegendValues), ("valuesSetting",)
        ),
        "title": KeptSetting(read_text, ("title",)),
        "show_title": KeptSetting(read_flag, ("titleEnabled",)),
        "title_position": KeptSetting(
            read_one_of(MapSizeLegendTitlePosition), ("titlePosition",)
        ),
        "title_width": KeptSetting(read_length, ("titleWidth",)),
        "format": KeptSetting(read_text, ("labelFormat",)),
        "label_position": KeptSetting(
            read_one_of(MapSizeLegendLabelPosition), ("labelPosition",)
        ),
        "offset_x": KeptSetting(read_amount, ("offsetX",)),
        "offset_y": KeptSetting(read_amount, ("offsetY",)),
        "show_values": KeptSetting(read_flag, ("showValues",)),
        "positive_title": KeptSetting(read_text, ("divergingTitle", "positive")),
        "negative_title": KeptSetting(read_text, ("divergingTitle", "negative")),
    }

    #: Whether to show the size legend
    enabled: bool | None = Field(
        default=True, description="Whether to show the size legend"
    )

    #: Where the legend sits
    position: MapLegendPosition | None = Field(
        default=None,
        description="above, below or a corner of the map, such as inside-left-top",
    )

    #: How the symbols of the legend are arranged:
    #: stacked (one after another) or nested (inside each other)
    layout: MapSizeLegendLayout | None = Field(
        default=None,
        description="How the symbols of the legend are arranged: stacked (one after another) or nested (inside each other)",
    )

    #: The numbers to show a symbol for
    values: list[float] | None = Field(
        default=None, description="The numbers to show a symbol for"
    )

    #: Whether Datawrapper's editor shows the values as picked automatically
    #: (auto) or by hand (custom)
    values_setting: MapSizeLegendValues | None = Field(
        default=None,
        description="Whether Datawrapper's editor shows the values as picked automatically (auto) or by hand (custom)",
    )

    #: The heading of the legend
    title: str | None = Field(default=None, description="The heading of the legend")

    #: Whether to show ``title``
    show_title: bool | None = Field(
        default=None, description="Whether to show the title"
    )

    #: Where the title sits
    title_position: MapSizeLegendTitlePosition | None = Field(
        default=None, description="left, right, above or below"
    )

    #: How wide the title may be, in pixels
    title_width: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
        description="How wide the title may be, in pixels",
    )

    #: The number format of the labels
    format: str | None = Field(
        default=None, description="The number format of the labels, such as 0a"
    )

    #: Where the labels sit, seen from the symbols:
    #: right or below
    label_position: MapSizeLegendLabelPosition | None = Field(
        default=None,
        description="Where the labels sit, seen from the symbols: right or below",
    )

    #: How far a legend on the map sits from the side
    offset_x: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The distance from the side, as a percentage of the map",
    )

    #: How far a legend on the map sits from the top or bottom
    offset_y: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The distance from the top or bottom, as a percentage of the map",
    )

    #: Whether an arrow legend shows its numbers
    show_values: bool | None = Field(
        default=None, description="Whether an arrow legend shows its numbers"
    )

    #: The heading for arrows of numbers above zero
    positive_title: str | None = Field(
        default=None, description="The heading for arrows of numbers above zero"
    )

    #: The heading for arrows of numbers below zero
    negative_title: str | None = Field(
        default=None, description="The heading for arrows of numbers below zero"
    )

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, filling in or taking back the setting it needs.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> legend = MapSizeLegend(values=[1])
            >>> legend.values = None
            >>> legend.values_setting
            'auto'
        """
        super().__setattr__(name, value)
        if name == "values" and not value and self.values_setting == "custom":
            super().__setattr__("values_setting", "auto")


#: The old top-level settings that ``cluster-symbols`` brings with it
_OLD_CLUSTER_KEYS = (
    "cluster-color",
    "cluster-symbols",
    "cluster-count",
    "hexbin-gridsize",
    "cluster-aggregation",
    "cluster-radius",
    "iterations",
    "tolerance",
)


def _get(settings: JsonObject, key: str, default: JsonValue) -> JsonValue:
    """Read a saved value, with a default for one that is missing or ``null``.

    Args:
        settings: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.
        default: What to give when there is no value.

    Returns:
        The saved value or the default.

    Examples:
        >>> _get({"a": None}, "a", 1)
        1
    """
    value = settings.get(key)
    return default if value is None else value


def _old_clustering(visualize: JsonObject) -> JsonObject:
    """Build ``clustering`` from the old top-level cluster settings.

    The old radius is left out on purpose. Datawrapper builds ``clustering`` after
    it has looked for a radius to turn into a size, so it draws an old map with
    its own default size. A saved radius would be turned into a size the next
    time the map is drawn.

    Args:
        visualize: The map's ``visualize`` settings.

    Returns:
        The new ``clustering`` settings.

    Examples:
        >>> _old_clustering({"cluster-symbols": "hexbin"})["type"]
        'hexbin'
    """
    kind = visualize.get("cluster-symbols")
    known = kind in ("noverlap", "hexbin")
    return {
        "enabled": known,
        "type": kind if known else "noverlap",
        "showCount": _get(visualize, "cluster-count", True),
        "gridSize": _get(visualize, "hexbin-gridsize", 15),
        "aggregation": _get(visualize, "cluster-aggregation", "none"),
        "iterations": _get(visualize, "iterations", 1),
        "tolerance": _get(visualize, "tolerance", 0),
        "color": _get(visualize, "cluster-color", 0),
    }


def _old_cluster_tooltip(tooltip: JsonValue) -> JsonObject:
    """Build ``clusterTooltip`` from the old ``cluster-tooltip``.

    Args:
        tooltip: The old setting.

    Returns:
        The new ``clusterTooltip`` settings.

    Examples:
        >>> _old_cluster_tooltip({"title": "Here"})["enabled"]
        True
    """
    old = SettingsReader(tooltip)
    title, body = old.get_str("title", ""), old.get_str("body", "")
    fields = old.get_dict("fields")
    new: JsonObject = {
        "enabled": bool(title or body),
        "sticky": True,
        "title": title,
        "body": body,
    }
    if fields is not None and (title or body):
        new["title"] = rename_tooltip_text(title, fields)
        new["body"] = rename_tooltip_text(body, fields)
        new["migrated"] = True
    return new


def convert_old_symbol_settings(visualize: JsonObject) -> JsonObject:
    """Turn a symbol map's old settings into current ones, as Datawrapper does.

    Datawrapper converts an old map this way each time it draws it. While an old
    setting is saved it wins over the current one, so a change to the current one
    would do nothing. Besides what
    :func:`~datawrapper.charts.models.maps.convert_old_map_settings` converts:

    * ``max-radius`` and ``fixed-radius`` become ``max-size`` and ``fixed-size``,
      twice as large (one and a half times for the ``marker`` shape), over
      whatever is saved.
    * ``clustering.radius`` becomes ``clustering.size`` in the same way.
    * ``cluster-symbols``, even ``"none"``, replaces ``clustering`` with one
      built from the old cluster settings.
    * ``cluster-tooltip`` replaces ``clusterTooltip``.
    * A color legend that is converted gets a size legend that is switched off.

    Args:
        visualize: The map's ``visualize`` settings. They are not changed.

    Returns:
        New settings, or ``visualize`` itself when there is nothing to convert.

    Examples:
        >>> new = convert_old_symbol_settings({"max-radius": "15", "max-size": 1})
        >>> new
        {'max-size': 30}
    """
    new = dict(visualize)
    factor = 1.5 if new.get("symbol-shape") == "marker" else 2
    for old, current in (("max-radius", "max-size"), ("fixed-radius", "fixed-size")):
        radius = read_number(SettingsReader(new), old) if bool(new.get(old)) else None
        if radius is not None:
            new[current] = whole(radius * factor)
            del new[old]
    clustering = SettingsReader(new).section("clustering")
    radius = read_number(clustering, "radius")
    if radius is not None and radius != 0:
        resized = {k: v for k, v in clustering.as_dict().items() if k != "radius"}
        resized["size"] = whole(radius * factor)
        new["clustering"] = resized
    had_legends = "legends" in new
    had_old_legend = "legend" in new or bool(new.get("map-key-position"))
    converted = convert_old_map_settings(new, "d3-maps-symbols")
    if converted is not new:
        new = dict(converted)
    if had_old_legend and not had_legends and "legends" in new:
        legends = dict(SettingsReader(new).section("legends").as_dict())
        legends.setdefault("size", {"enabled": False})
        new["legends"] = legends
    if bool(new.get("cluster-symbols")):
        new["clustering"] = _old_clustering(new)
        for key in _OLD_CLUSTER_KEYS:
            new.pop(key, None)
    if is_set(new.get("cluster-tooltip")):
        new["clusterTooltip"] = _old_cluster_tooltip(new.pop("cluster-tooltip"))
    return visualize if new == visualize else new
