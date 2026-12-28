"""Every setting of a marker in the sample locator maps has a field.

The sample coverage check reads only a chart's settings, and a locator map's markers
are its data, so they are checked here.
"""

import json

import pytest

from datawrapper import LocatorKeyItem
from datawrapper.charts.locator_map import MARKER_CLASSES
from datawrapper.charts.models.marker_base import MarkerPart
from tests.utils.roundtrip import load_sample, sample_names

#: Names a class writes outside its table of settings
WRITTEN_BY_HAND = {
    "point": {"coordinates"},
    "arrow": {"coordinates"},
}
#: Names that are free-form, or are a shape, so what is inside them is not a setting
FREE = {"data", "feature", "orgLatLng", "oldEmptyIconDimensions"}

MARKERS = [
    (name, marker)
    for name in sample_names("locator")
    for marker in json.loads(load_sample("locator", name)[1])["markers"]
]


def unfielded(part: type[MarkerPart], saved: dict, prefix: str = "") -> list[str]:
    """Name the saved settings a class has no field for.

    Args:
        part: The class that reads the dictionary.
        saved: The dictionary.
        prefix: The names that lead to the dictionary.

    Returns:
        The path of each setting without a field.

    Examples:
        >>> from datawrapper import MarkerTooltip
        >>> unfielded(MarkerTooltip, {"other": 1})
        ['other']
    """
    paths = {item.path for item in part._SETTINGS.values()}
    parts = {name: cls for cls, name in part._PARTS.values()}
    missing: list[str] = []
    for key, value in saved.items():
        if key in FREE and (key,) in paths:
            continue
        if key in parts and isinstance(value, dict):
            missing += unfielded(parts[key], value, f"{prefix}{key}.")
        elif (key,) not in paths:
            inner = [path for path in paths if path[0] == key and len(path) > 1]
            if inner and isinstance(value, dict | list):
                missing += [
                    f"{prefix}{key}.{name}"
                    for name in value
                    if (key, name) not in paths
                ]
            else:
                missing.append(f"{prefix}{key}")
    return missing


@pytest.mark.parametrize("kind", sorted(MARKER_CLASSES))
def test_every_setting_of_the_sample_markers_has_a_field(kind):
    markers = [marker for _, marker in MARKERS if marker["type"] == kind]
    assert markers
    missing = {
        path
        for marker in markers
        for path in unfielded(MARKER_CLASSES[kind], marker)
        if path not in {"type", *WRITTEN_BY_HAND.get(kind, set())}
    }
    assert missing == set()


def test_every_sample_marker_has_a_class():
    assert {marker["type"] for _, marker in MARKERS} <= set(MARKER_CLASSES)


@pytest.mark.parametrize("folder", ["locator"])
def test_every_key_entry_setting_has_a_field(folder):
    missing: set[str] = set()
    for name in sample_names(folder):
        visualize = load_sample(folder, name)[0]["metadata"]["visualize"]
        for item in (visualize.get("key") or {}).get("items", []):
            missing |= set(unfielded(LocatorKeyItem, item))
    assert missing == set()
