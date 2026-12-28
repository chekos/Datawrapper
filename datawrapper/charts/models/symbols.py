"""The settings that only symbol maps have."""

from pydantic import JsonValue

from .colors import read_number, whole
from .maps import convert_old_map_settings, is_set, rename_tooltip_text
from .settings import JsonObject, SettingsReader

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
