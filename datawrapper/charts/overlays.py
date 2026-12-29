"""Save and read the overlays of column and multiple column charts.

Overlays are the colored bars or ranges drawn behind or on top of the columns.
They are described with the same :class:`~datawrapper.charts.bar.BarOverlay`
class as on bar charts.
"""

from collections.abc import Sequence

from .bar import BarOverlay
from .models.known_settings import FROM_DATAWRAPPER
from .models.settings import JsonObject


def serialize_overlays(
    overlays: Sequence[BarOverlay | JsonObject],
) -> list[JsonObject]:
    """Turn overlays into the list of dictionaries Datawrapper saves.

    Args:
        overlays: Overlays as ``BarOverlay`` objects or as dictionaries.

    Returns:
        One dictionary per overlay, using Datawrapper's key names.

    Raises:
        ValueError: If an item is neither a ``BarOverlay`` nor a dictionary.

    Examples:
        >>> serialize_overlays([])
        []
        >>> serialize_overlays([BarOverlay(to_column="B")])[0]["to"]
        'B'
        >>> serialize_overlays([{"to": "B", "color": "#ff0000"}])[0]["color"]
        '#ff0000'
    """
    result: list[JsonObject] = []
    for overlay in overlays:
        if isinstance(overlay, dict):
            overlay = BarOverlay.model_validate(overlay)
        if not isinstance(overlay, BarOverlay):
            raise ValueError("Overlays must be BarOverlay objects or dicts")
        result.append(overlay.model_dump(by_alias=True))
    return result


def deserialize_overlays(
    saved: list[JsonObject] | dict[str, JsonObject] | None,
) -> list[BarOverlay]:
    """Read overlays from what Datawrapper saved.

    Datawrapper saves overlays as a list. Some older charts save a dictionary
    keyed by an id instead, and that is read too.

    Args:
        saved: The saved ``overlays`` value: a list, a dictionary, or ``None``
            (which gives an empty list).

    Returns:
        The overlays as ``BarOverlay`` objects.

    Examples:
        >>> deserialize_overlays([])
        []
        >>> deserialize_overlays({"abc": {"to": "B"}})[0].to_column
        'B'
        >>> deserialize_overlays([{"to": "B"}])[0].to_column
        'B'
        >>> deserialize_overlays(None)
        []
    """
    if isinstance(saved, dict):
        saved = list(saved.values())
    if not isinstance(saved, list):
        return []
    return [
        BarOverlay.model_validate(overlay, context=FROM_DATAWRAPPER)
        for overlay in saved
    ]
