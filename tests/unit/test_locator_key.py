"""Tests for the map key and custom icons of a locator map."""

from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from datawrapper import CustomIcon, LocatorKey, LocatorKeyItem, LocatorMap
from tests.utils.roundtrip import build_chart, load_sample

#: What Datawrapper's published schema requires of every key entry
REQUIRED = {
    "id",
    "fillOpacity",
    "highlight",
    "markerColor",
    "markerPattern",
    "iconText",
    "stroke",
    "text",
    "type",
}


def sent_key(chart: LocatorMap) -> dict:
    """Give the key a new map sends."""
    return chart.serialize_model()["metadata"]["visualize"]["key"]


def load_key() -> tuple[LocatorMap, Mock]:
    """Load the sample with the largest key."""
    metadata, text = load_sample("locator", "belgium")
    chart = build_chart(LocatorMap, metadata, text)
    return chart, chart._client


@pytest.mark.parametrize("kind", ["point", "line", "area", "arrow", "none"])
def test_a_new_entry_has_what_datawrapper_requires(kind):
    chart = LocatorMap(key=LocatorKey(items=[LocatorKeyItem(type=kind)]))
    (item,) = sent_key(chart)["items"]
    assert set(item) >= REQUIRED
    assert ("icon" in item) == (kind == "point")
    assert ("iconName" in item) == (kind == "arrow")


def test_the_settings_of_the_key_are_written():
    key = LocatorKey(
        enabled=True, title="Legend", style="list", position="top", column_width=120
    )
    assert sent_key(LocatorMap(key=key)) == {
        "enabled": True,
        "title": "Legend",
        "style": "list",
        "position": "top",
        "columnWidth": 120,
    }


def test_an_entry_needs_a_type():
    with pytest.raises(ValidationError, match="needs a `type`"):
        LocatorKeyItem(text="x")


def test_a_loaded_key_is_saved_as_it_was():
    chart, _ = load_key()
    before = load_sample("locator", "belgium")[0]["metadata"]["visualize"]["key"]
    assert sent_key(chart)["items"] == before["items"]


def test_removing_an_entry_removes_it():
    chart, client = load_key()
    assert chart.key is not None and chart.key.items is not None
    first = chart.key.items[0].id
    del chart.key.items[0]
    chart.update()
    items = client.update_chart.call_args.kwargs["metadata"]["visualize"]["key"][
        "items"
    ]
    assert first not in [item["id"] for item in items]


def test_new_entries_get_free_ids():
    items = [LocatorKeyItem(id="k1", type="line"), LocatorKeyItem(type="line")]
    sent = sent_key(LocatorMap(key=LocatorKey(items=items)))["items"]
    assert [item["id"] for item in sent] == ["k1", "k2"]


def test_custom_icons_are_written_and_read():
    chart = LocatorMap(custom_icons=[CustomIcon(id="tent", path="M0z", width=10)])
    saved = chart.serialize_model()
    assert saved["metadata"]["visualize"]["customIcons"] == [
        {"id": "tent", "path": "M0z", "width": 10}
    ]
    read = LocatorMap.deserialize_model({"type": "locator-map", **saved})
    assert read["custom_icons"][0].id == "tent"


def test_a_custom_icon_needs_a_shape():
    with pytest.raises(ValidationError, match="both `id` and `path`"):
        CustomIcon(id="x")
