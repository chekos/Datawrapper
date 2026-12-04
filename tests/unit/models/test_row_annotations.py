"""Annotations on charts drawn as a stack of rows."""

from datawrapper.charts import (
    ArrowRangeAnnotation,
    ArrowTextAnnotation,
    RowTextAnnotation,
    SplitBarTextAnnotation,
    StoredConnectorArrowTextAnnotation,
)

ROW_ENTRY = {
    "id": "n1",
    "text": "Note",
    "position": {"x": "63.8", "yAxis": "y", "rowIndex": 4, "rowOffset": -26},
    "isValid": True,
    "connectorLine": {"enabled": False, "type": "straight", "useAxisColor": False},
}


def test_row_annotation_round_trips_its_position() -> None:
    """Row index, row offset, y axis and id come back as they were read."""
    [read] = RowTextAnnotation.deserialize_model([ROW_ENTRY])
    saved = RowTextAnnotation(**read).serialize_model()
    assert saved["position"] == {
        "x": "63.8",
        "rowIndex": 4,
        "rowOffset": -26,
        "yAxis": "y",
    }
    assert (saved["id"], saved["isValid"]) == ("n1", True)
    assert "connectorLine" not in saved


def test_stored_connector_arrow_text_keeps_the_switched_off_line() -> None:
    """The stored block, with its axis color, is written back unchanged."""
    entry = {**ROW_ENTRY, "position": {**ROW_ENTRY["position"], "group": "A"}}  # type: ignore[dict-item]
    [read] = StoredConnectorArrowTextAnnotation.deserialize_model([entry])
    saved = StoredConnectorArrowTextAnnotation(**read).serialize_model()
    assert saved["position"]["group"] == "A"  # type: ignore[index]
    assert saved["connectorLine"]["enabled"] is False  # type: ignore[index]
    assert saved["connectorLine"]["useAxisColor"] is False  # type: ignore[index]
    [plain] = ArrowTextAnnotation.deserialize_model([entry])
    assert plain["connectorLine"] is None


def test_arrow_range_annotation_keeps_group_and_extras() -> None:
    """Group, yAxis, visibility flags and validity all survive a round trip."""
    entry = {
        "id": "r1",
        "position": {"x0": 1, "x1": 2, "group": "A", "yAxis": "y"},
        "showInAllPlots": True,
        "showDesktop": True,
        "isValid": True,
    }
    [read] = ArrowRangeAnnotation.deserialize_model([entry])
    assert ArrowRangeAnnotation(**read).serialize_model() == {
        "type": "x",
        "color": "#989898",
        "display": "range",
        "opacity": 50,
        "position": {"x0": 1, "x1": 2, "group": "A", "yAxis": "y"},
        "strokeType": "solid",
        "strokeWidth": 2,
        "id": "r1",
        "showDesktop": True,
        "isValid": True,
        "showInAllPlots": True,
    }


def test_split_bar_annotation_keeps_plot_and_column() -> None:
    """The split bar position shape adds plot and column to the row position."""
    entry = {
        "text": "Hi",
        "position": {"x": 1, "plot": "Men", "column": "Men", "rowIndex": 2},
    }
    [read] = SplitBarTextAnnotation.deserialize_model([entry])
    saved = SplitBarTextAnnotation(**read).serialize_model()
    assert saved["position"] == {"x": 1, "rowIndex": 2, "plot": "Men", "column": "Men"}
