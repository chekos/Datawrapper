"""The settings that only symbol maps have."""

from typing import ClassVar, Literal

from pydantic import Field, JsonValue, model_validator

from .colors import ColorValue, read_color, read_number, whole
from .kept_settings import KeptSetting, SavedSection, read_flag, read_one_of, read_share
from .maps import convert_old_map_settings, is_set, rename_tooltip_text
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

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "enabled": KeptSetting(read_flag, ("enabled",)),
        "mode": KeptSetting(read_one_of(MapStrokeMode), ("mode",)),
        "color": KeptSetting(read_color, ("color",)),
        "opacity": KeptSetting(read_share, ("opacity",)),
    }

    #: Whether to draw the outline
    enabled: bool | None = Field(default=True, description="Whether to show it")

    #: Where the outline's color comes from
    mode: MapStrokeMode | None = Field(default=None, description="same or fixed")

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

    @model_validator(mode="before")
    @classmethod
    def _fill_in_partners(cls, data: object) -> object:
        """Fill in the mode that a given color needs.

        Args:
            data: The values the outline is built from.

        Returns:
            The values, with ``mode`` added when ``color`` is given without it.

        Examples:
            >>> MapSymbolStroke(color="#000000", mode="same").mode
            'same'
        """
        if isinstance(data, dict) and data.get("color") is not None:
            return {"mode": "fixed", **data}
        return data

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, filling in the mode a color needs.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> stroke = MapSymbolStroke()
            >>> stroke.color = "#000000"
            >>> stroke.mode
            'fixed'
        """
        super().__setattr__(name, value)
        if name == "color" and value is not None:
            super().__setattr__("mode", "fixed")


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
        radius = read_number(SettingsReader(new), old) if new.get(old) else None
        if radius is not None:
            new[current] = whole(radius * factor)
            del new[old]
    clustering = SettingsReader(new).section("clustering")
    radius = read_number(clustering, "radius")
    if radius:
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
    if new.get("cluster-symbols"):
        new["clustering"] = _old_clustering(new)
        for key in _OLD_CLUSTER_KEYS:
            new.pop(key, None)
    if is_set(new.get("cluster-tooltip")):
        new["clusterTooltip"] = _old_cluster_tooltip(new.pop("cluster-tooltip"))
    return visualize if new == visualize else new
