"""The base text and range annotations carry the fields real charts store.

Datawrapper saves annotations as a list whose entries hold an ``id``, the
``yAxis`` of the position, ``isValid``, and (for ranges) ``showDesktop`` and
``showMobile``; a connector line can hold ``useAxisColor``. Every one is written
only when it is set, so a chart that never set them saves what it always did.
"""

from typing import ClassVar

from datawrapper.charts import (
    ConnectorLine,
    RangeAnnotation,
    StoredConnectorTextAnnotation,
    TextAnnotation,
)
from datawrapper.charts.models.text_annotations import DictKeyId

TEXT_ENTRY = {
    "id": "t-1",
    "text": "Note",
    "position": {"x": 1, "y": 2, "yAxis": "y"},
    "isValid": True,
    "showDesktop": False,
    "showMobile": False,
    "connectorLine": {"enabled": True, "useAxisColor": True},
}
RANGE_ENTRY = {
    "id": "r-1",
    "type": "x",
    "position": {"x0": 1, "x1": 2, "yAxis": "y"},
    "isValid": False,
    "showDesktop": True,
    "showMobile": False,
}


def test_text_annotation_round_trips_every_shared_field() -> None:
    """A text entry with every extra field is read and written back."""
    [read] = TextAnnotation.deserialize_model([TEXT_ENTRY])
    note = TextAnnotation(**read)
    assert (note.id, note.y_axis, note.is_valid) == ("t-1", "y", True)
    assert note.connector_line is not None
    saved = note.serialize_model()
    assert saved["id"] == "t-1"
    assert saved["position"] == {"x": 1, "y": 2, "yAxis": "y"}
    assert saved["isValid"] is True
    assert (saved["showDesktop"], saved["showMobile"]) == (False, False)
    assert saved["connectorLine"]["useAxisColor"] is True  # type: ignore[index]


def test_range_annotation_round_trips_every_shared_field() -> None:
    """A range entry with every extra field is read and written back."""
    [read] = RangeAnnotation.deserialize_model([RANGE_ENTRY])
    saved = RangeAnnotation(**read).serialize_model()
    assert saved["id"] == "r-1"
    assert saved["position"] == {"x0": 1, "x1": 2, "yAxis": "y"}
    assert (saved["isValid"], saved["showDesktop"], saved["showMobile"]) == (
        False,
        True,
        False,
    )


def test_annotations_without_the_new_fields_save_what_they_always_did() -> None:
    """Nothing new appears when none of the new fields is set."""
    text = TextAnnotation(text="Hi", x=1, y=2).serialize_model()
    assert set(text) == {
        "bg",
        "dx",
        "dy",
        "bold",
        "size",
        "text",
        "align",
        "color",
        "width",
        "italic",
        "position",
        "underline",
        "showMobile",
        "showDesktop",
        "mobileFallback",
    }
    assert text["position"] == {"x": 1, "y": 2}
    assert set(RangeAnnotation(x0=1, x1=2).serialize_model()) == {
        "type",
        "color",
        "display",
        "opacity",
        "position",
        "strokeType",
        "strokeWidth",
    }
    assert "useAxisColor" not in ConnectorLine().model_dump(by_alias=True)


def test_dictionary_keys_are_not_written_into_the_entry() -> None:
    """An id read from the key of a dictionary is not saved inside the entry."""
    [text] = TextAnnotation.deserialize_model(
        {"abc": {"text": "Hi", "position": {"x": 1, "y": 2}}}
    )
    assert text["id"] == "abc" and isinstance(text["id"], DictKeyId)
    note = TextAnnotation(**text)
    assert note.id == "abc"
    assert "id" not in note.serialize_model()
    [rng] = RangeAnnotation.deserialize_model({"abc": {"position": {"x0": 1}}})
    assert "id" not in RangeAnnotation(**rng).serialize_model()


def test_list_ids_are_kept_as_read() -> None:
    """A list entry keeps its own id, whatever it looks like."""
    [rng] = RangeAnnotation.deserialize_model([{"id": "temp-9", "position": {"x0": 1}}])
    assert rng["id"] == "temp-9"
    assert RangeAnnotation(**rng).serialize_model()["id"] == "temp-9"


def test_a_subclass_can_keep_a_switched_off_connector_line() -> None:
    """Setting the class flag is enough; no direct calls to the base class."""

    class KeepsLine(TextAnnotation):
        keep_disabled_connector_line: ClassVar[bool] = True

    entry = {
        "text": "Hi",
        "position": {"x": 1, "y": 2},
        "connectorLine": {"enabled": False},
    }
    [read] = KeepsLine.deserialize_model([entry])
    assert KeepsLine(**read).serialize_model()["connectorLine"]["enabled"] is False  # type: ignore[index]
    [dropped] = TextAnnotation.deserialize_model([entry])
    assert dropped["connectorLine"] is None
    [stored] = StoredConnectorTextAnnotation.deserialize_model([entry])
    assert stored["connectorLine"] == {"enabled": False}


def test_a_subclass_can_name_extra_position_keys() -> None:
    """Keys listed in ``position_keys`` are lifted out of ``position`` too."""

    class Grouped(TextAnnotation):
        position_keys: ClassVar[tuple[str, ...]] = ("group",)

    [read] = Grouped.deserialize_model(
        [{"text": "Hi", "position": {"x": 1, "y": 2, "group": "A"}}]
    )
    assert read["group"] == "A"
