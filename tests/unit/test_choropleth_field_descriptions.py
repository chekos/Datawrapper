"""The choropleth map's own wording for fields it shares with other maps."""

from datawrapper import ChoroplethMap


def test_place_labels_warns_against_label_column() -> None:
    """Only one of the two kinds of label can be drawn."""
    description = ChoroplethMap.model_fields["place_labels"].description

    assert description is not None
    assert "Not to be used with label_column" in description
