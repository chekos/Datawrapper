"""Sorting by value, comparing, tabs and overlays on column and multiple column charts."""

import pandas as pd
import pytest

from datawrapper.charts import BarOverlay, ColumnChart, MultipleColumnChart

DATA = pd.DataFrame({"Name": ["a", "b"], "A": [1, 2], "B": [3, 4]})


def _visualize(chart) -> dict:
    """Return the saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def _read_back(cls, chart) -> dict:
    """Read a chart's saved output back into constructor values."""
    return cls.deserialize_model(
        {"id": "abc12", "title": "t", "type": "x", **chart.serialize_model()}
    )


def test_column_defaults_match_datawrapper():
    """A new column chart saves the values Datawrapper itself starts with."""
    saved = _visualize(ColumnChart(title="t", data=DATA))
    assert saved["sort-values"] is False
    assert saved["compare"] == {"enabled": False, "differenceLabel": True}
    assert saved["disable-tabs"] is True
    assert saved["overlays"] == []


def test_column_settings_are_saved():
    """Each column setting is written under the key Datawrapper reads."""
    chart = ColumnChart(
        title="t",
        data=DATA,
        sort_values=True,
        compare=True,
        compare_difference_label=False,
        disable_tabs=False,
    )
    saved = _visualize(chart)
    assert saved["sort-values"] is True
    assert saved["compare"] == {"enabled": True, "differenceLabel": False}
    assert saved["disable-tabs"] is False


def test_column_settings_round_trip():
    """Each column setting reads back to the value that was saved."""
    chart = ColumnChart(
        title="t",
        data=DATA,
        sort_values=True,
        compare=True,
        compare_difference_label=False,
        disable_tabs=False,
    )
    back = _read_back(ColumnChart, chart)
    assert back["sort_values"] is True
    assert back["compare"] is True
    assert back["compare_difference_label"] is False
    assert back["disable_tabs"] is False


@pytest.mark.parametrize("cls", [ColumnChart, MultipleColumnChart])
def test_overlays_are_saved_and_read_back(cls):
    """Overlays are saved as a list and read back as bar overlays."""
    chart = cls(
        title="t",
        data=DATA,
        overlays=[BarOverlay(to_column="B", color="#ff0000"), {"to": "A"}],
    )
    saved = _visualize(chart)["overlays"]
    assert [o["to"] for o in saved] == ["B", "A"]
    assert saved[0]["color"] == "#ff0000"
    back = _read_back(cls, chart)["overlays"]
    assert [o.to_column for o in back] == ["B", "A"]


@pytest.mark.parametrize("cls", [ColumnChart, MultipleColumnChart])
def test_no_overlays_saves_an_empty_list(cls):
    """With no overlays, an empty list is saved, as Datawrapper does."""
    assert _visualize(cls(title="t", data=DATA))["overlays"] == []


@pytest.mark.parametrize("cls", [ColumnChart, MultipleColumnChart])
def test_overlays_saved_as_a_dictionary_are_read(cls):
    """Some charts saved overlays as a dictionary keyed by id; that still loads."""
    saved = cls(title="t", data=DATA).serialize_model()
    saved["metadata"]["visualize"]["overlays"] = {"x1": {"to": "B"}}
    back = cls.deserialize_model({"id": "abc12", "title": "t", "type": "x", **saved})
    assert [o.to_column for o in back["overlays"]] == ["B"]


def test_overlays_reject_other_items():
    """Overlays must be bar overlays or dictionaries."""
    chart = ColumnChart(title="t", data=DATA)
    chart.__dict__["overlays"] = ["not an overlay"]
    with pytest.raises(ValueError):
        chart.serialize_model()
