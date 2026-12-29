"""Compare the markers of two locator maps, for the gallery's checks.

A locator map has markers (points, lines, areas and arrows) instead of a table. This
lists the marker settings that differ between a saved map and the example that
recreates it. It leaves out what cannot be seen: markers switched off on every screen,
names only Datawrapper's editor shows, parts that are switched off, and values that are
what Datawrapper draws when the setting is missing.
"""

from __future__ import annotations

import json
import math
from typing import Any

from tests.utils.roundtrip import flatten

# Names and notes for Datawrapper's editor, or facts about where a shape came from.
NOT_DRAWN = (
    "class",
    "data",
    "exactShape",
    "groupId",
    "id",
    "locked",
    "name",
    "orgLatLng",
    "preset",
    "size",
    "wikidata",
)
# Lines, areas and arrows show no icon or title on the map. These are for the editor.
NOT_DRAWN_ON_SHAPES = ("icon", "title")
# What Datawrapper draws when a marker leaves the setting out.
STARTING_VALUES: dict[str, object] = {
    "bidirectional": False,
    "fill": True,
    "gradient": False,
    "head": "lines",
    "highlight": False,
    "icon.enabled": True,
    "icon.scale": 1,
    "labelStyle": "plain",
    "lineWeight": "style0",
    "markerSymbol": "",
    "markerTextColor": "#333333",
    "offsetX": 0,
    "offsetY": 0,
    "opacity": 1,
    "properties.pattern": "solid",
    "properties.stroke-dasharray": "none",
    "properties.stroke-opacity": 1,
    "rotate": 0,
    "scale": 1,
    "stroke": True,
    "text.bold": False,
    "text.enabled": True,
    "text.italic": False,
    "text.space": False,
    "text.underline": False,
    "text.uppercase": False,
    "visibility.desktop": True,
    "visibility.enabled": True,
    "visibility.mobile": True,
    "visibility.viewport": False,
    "visible": True,
}
# Parts of a map's settings that are not drawn: notes for Datawrapper's editor, and the
# older way of shading a region, which an area marker has replaced.
UNUSED_ON_MAPS = (
    "_last_tab",
    "addRegion",
    "highlight",
    "highlightRegion",
    "importMarkers",
    "locked",
    "upload",
)
# What Datawrapper draws when a map leaves the setting out.
MAP_STARTING_VALUES: dict[str, object] = {
    "compass": False,
    "maxMountainsPitch": 20,
    "projection": "mercator",
    "scale": False,
}
VIEW_STARTING_VALUES: dict[str, object] = {
    "bearing": 0,
    "offset": {"x": 0, "y": 0},
    "pitch": 0,
}
# A dash this long never reaches a gap, so the line is solid.
SOLID_DASH = "100000"
# One hundred-thousandth of a degree is about one meter.
CLOSE_PLACE = 1.1e-5
CLOSE_NUMBER = 5e-3


def drop_unused_map_settings(visualize: dict[str, Any]) -> None:
    """Remove a locator map's settings that change nothing on the map.

    Args:
        visualize: The map's ``visualize`` settings. Changed in place.

    Example:
        >>> settings = {"compass": False, "scale": True, "key": {"enabled": False}}
        >>> drop_unused_map_settings(settings)
        >>> settings
        {'scale': True}
    """
    for name in UNUSED_ON_MAPS:
        visualize.pop(name, None)
    for part in ("key", "miniMap"):
        if not (visualize.get(part) or {}).get("enabled"):
            visualize.pop(part, None)
    if not visualize.get("scale") or visualize.get("scaleUnit") == "metric":
        visualize.pop("scaleUnit", None)
    for name, value in MAP_STARTING_VALUES.items():
        if visualize.get(name) == value:
            del visualize[name]
    view = visualize.get("view") or {}
    view.pop("bbox", None)  # Where the editor last looked.
    for name, value in VIEW_STARTING_VALUES.items():
        if view.get(name) == value:
            del view[name]
    # A note of which region was chosen. The shape itself is a file of its own.
    (visualize.get("miniMap") or {}).pop("bounds", None)


def read_markers(text: str) -> list[dict[str, Any]]:
    """Read a marker file, leaving out markers that never show.

    Args:
        text: The marker file's text.

    Returns:
        The markers that show on at least one screen size.

    Example:
        >>> read_markers('{"markers": [{"type": "point", "visible": false}]}')
        []
    """
    return [each for each in json.loads(text)["markers"] if not _is_hidden(each)]


def _is_hidden(marker: dict[str, Any]) -> bool:
    """Tell whether a marker never shows on the map.

    That is one switched off, or switched off on every screen size, or a group, which
    only gathers other markers in Datawrapper's editor.

    Args:
        marker: The marker.

    Returns:
        Whether it never shows.

    Example:
        >>> screens = {"desktop": False, "mobile": False}
        >>> _is_hidden({"type": "point", "visibility": screens})
        True
    """
    screens = marker.get("visibility") or {}
    return bool(
        marker["type"] == "group"
        or marker.get("visible") is False
        or screens.get("enabled") is False
        or not (screens.get("desktop", True) or screens.get("mobile", True))
    )


def drawn_settings(marker: dict[str, Any]) -> dict[str, Any]:
    """Give the settings of a marker that change how it looks.

    Args:
        marker: The marker, as saved.

    Returns:
        Setting to value, with nested names joined by dots.

    Example:
        >>> drawn_settings({"type": "point", "id": "m1", "rotate": 0, "title": "Rome"})
        {'title': 'Rome', 'type': 'point'}
    """
    skipped = NOT_DRAWN
    if marker["type"] != "point":
        skipped += NOT_DRAWN_ON_SHAPES
    kept = {key: value for key, value in marker.items() if key not in skipped}
    for part in ("tooltip", "connectorLine"):
        if not (kept.get(part) or {}).get("enabled"):
            kept.pop(part, None)
    icon = kept.get("icon") or {}
    if icon.get("enabled") is False:
        # A label with no icon has no use for the icon's color and size either.
        kept["icon"] = {"enabled": False}
        kept.pop("markerColor", None)
        kept.pop("scale", None)
    elif icon.get("id") == "none":
        # A blank icon has no color, but its size still pushes the label aside.
        kept.pop("markerColor", None)
    if kept.get("arrowType") != "flow":
        kept.pop("flowWeight", None)
        kept.pop("taper", None)
    look = dict(kept.get("properties") or {})
    if str(look.get("stroke-dasharray")) == SOLID_DASH:
        del look["stroke-dasharray"]
    unused = set()
    if look.get("pattern", "solid") == "solid":
        unused |= {"pattern-line-gap", "pattern-line-width"}
    if kept.get("fill") is False:
        unused |= {"fill", "fill-opacity", "pattern"}
    if kept.get("stroke") is False:
        unused |= {name for name in look if name.startswith("stroke")}
    if look:
        kept["properties"] = {k: v for k, v in look.items() if k not in unused}
    settings = flatten(kept)
    return {
        key: settings[key]
        for key in sorted(settings)
        if settings[key] not in (None, "", {}, [])
        and not (
            key in STARTING_VALUES and _same(key, settings[key], STARTING_VALUES[key])
        )
    }


def _same(key: str, one: object, other: object) -> bool:
    """Tell whether two values of a setting look the same on the map.

    Args:
        key: The setting's name.
        one: A value.
        other: The other value.

    Returns:
        Whether they match. Places may differ by about a meter, and longitudes by a
        whole turn around the globe.

    Example:
        >>> _same("coordinates", [-346.5, 52.5], [13.5, 52.5])
        True
        >>> _same("scale", 1.0, 1.2)
        False
    """
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(
            _same(key, a, b) for a, b in zip(one, other, strict=True)
        )
    if isinstance(one, bool) or isinstance(other, bool):
        return one is other
    if isinstance(one, int | float) and isinstance(other, int | float):
        if "coordinates" not in key:
            return math.isclose(one, other, abs_tol=CLOSE_NUMBER)
        return abs(math.remainder(one - other, 360)) <= CLOSE_PLACE
    return one == other


def _differing(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """List the settings that differ between two markers.

    Args:
        before: One marker's settings, from :func:`drawn_settings`.
        after: The other's.

    Returns:
        The names of the settings.

    Example:
        >>> _differing({"title": "Rome"}, {"title": "Bern"})
        ['title']
    """
    return [
        key
        for key in sorted(before.keys() | after.keys())
        if not _same(key, before.get(key), after.get(key))
    ]


def marker_differences(before: str, after: str) -> dict[str, tuple[object, object]]:
    """List every difference between the markers of two maps.

    The order of the markers does not matter. Each of the original's markers is
    compared with the example's marker of the same kind that is most like it.

    Args:
        before: The original's marker file, as text.
        after: The example's marker file, as text.

    Returns:
        Setting to its value in the original and in the example. If the number of
        markers differs, only that is listed.

    Example:
        >>> one = '{"markers": [{"type": "point", "title": "Rome"}]}'
        >>> marker_differences(one, one.replace("Rome", "Bern"))
        {'markers[0].title': ('Rome', 'Bern')}
        >>> marker_differences(one, '{"markers": []}')
        {'markers': ('1 markers', '0 markers')}
    """
    old = [drawn_settings(marker) for marker in read_markers(before)]
    new = [drawn_settings(marker) for marker in read_markers(after)]
    if len(old) != len(new):
        return {"markers": (f"{len(old)} markers", f"{len(new)} markers")}
    found: dict[str, tuple[object, object]] = {}
    for index, marker in enumerate(old):
        closest = min(
            new,
            key=lambda other: (
                other["type"] != marker["type"],
                len(_differing(marker, other)),
            ),
        )
        new.remove(closest)
        for key in _differing(marker, closest):
            found[f"markers[{index}].{key}"] = (marker.get(key), closest.get(key))
    return found
