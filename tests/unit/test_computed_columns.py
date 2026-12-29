"""Tests for the computed columns every chart class takes."""

import json
from pathlib import Path

import pandas as pd
import pytest

import datawrapper as dw
from datawrapper.charts.models.computed_columns import formula_name
from tests.registry import CLASSES

SAVED_LIST = [{"name": "Total", "formula": "a + b"}, {"name": "Twice", "formula": "a"}]
SAVED_DICT = {"Total": "a + b", "Twice": "a"}


def load(saved, chart_class=dw.LineChart, chart_type="d3-lines", **sections):
    """Read a saved chart that has these computed columns."""
    metadata = {"describe": {"computed-columns": saved}, **sections}
    chart = chart_class(
        **chart_class.deserialize_model({"type": chart_type, "metadata": metadata})
    )
    chart.chart_id = "abc12"
    chart._note_written_settings()
    return chart


def written(chart):
    """Give what a save sends as the computed columns, or "nothing"."""
    describe = chart.serialize_model()["metadata"]["describe"]
    return describe.get("computed-columns", "nothing")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Bike sales", "bike_sales"),
        ("% Change, 2020", "change_2020"),
        ("2020", "_2020"),
        ("A - B", "a_b"),
        ("Tête", "tte"),
        ("True", "true_"),
        ("日本", ""),
    ],
)
def test_formula_name_matches_what_datawrapper_uses(name, expected):
    assert formula_name(name) == expected


@pytest.mark.parametrize("chart_class", CLASSES, ids=lambda c: c.__name__)
def test_every_chart_class_saves_and_reads_them(chart_class):
    """Each class writes the columns, and reads back what it wrote."""
    column = {"name": "Total", "formula": "a + b"}
    chart = chart_class(title="t", computed_columns=[column])
    assert written(chart) == [column]
    again = chart_class(**chart_class.deserialize_model(chart.serialize_model()))
    assert again.computed_columns == [dw.ComputedColumn(**column)]


@pytest.mark.parametrize("chart_class", CLASSES, ids=lambda c: c.__name__)
def test_a_new_chart_without_them_saves_nothing(chart_class):
    assert written(chart_class(title="t")) == "nothing"


@pytest.mark.parametrize("saved", [SAVED_LIST, SAVED_DICT, [], {}, None, [{"x": 1}]])
def test_an_untouched_chart_keeps_what_was_saved(saved):
    chart = load(saved)
    if saved is None or saved == [{"x": 1}]:
        assert chart.computed_columns == []
    assert written(chart) == saved
    assert chart._removed_settings() == []


def test_an_empty_formula_makes_an_empty_column():
    chart = dw.TableChart(computed_columns=[dw.ComputedColumn(name="Gap")])
    assert written(chart) == [{"name": "Gap", "formula": ""}]


@pytest.mark.parametrize(
    ("saved", "expected"),
    [
        (SAVED_LIST, [{"name": "Total", "formula": "a * b"}, SAVED_LIST[1]]),
        (SAVED_DICT, {"Total": "a * b", "Twice": "a"}),
    ],
)
def test_a_changed_formula_keeps_the_saved_form(saved, expected):
    chart = load(saved)
    chart.computed_columns[0].formula = "a * b"
    assert written(chart) == expected
    assert chart._removed_settings() == []


def test_removing_one_column():
    """A list is replaced whole; a dictionary needs the removed name sent as null."""
    chart = load(SAVED_LIST)
    del chart.computed_columns[0]
    assert written(chart) == SAVED_LIST[1:]
    assert chart._removed_settings() == []

    chart = load(SAVED_DICT)
    del chart.computed_columns[0]
    assert written(chart) == {"Twice": "a"}
    assert chart._removed_settings() == [("describe", "computed-columns", "Total")]


@pytest.mark.parametrize("saved", [SAVED_LIST, SAVED_DICT])
def test_removing_all_columns(saved):
    chart = load(saved)
    chart.computed_columns.clear()
    assert written(chart) == "nothing"
    assert chart._removed_settings() == [("describe", "computed-columns")]


def test_columns_given_only_through_metadata_are_left_alone():
    chart = dw.LineChart(metadata={"describe": {"computed-columns": SAVED_LIST}})
    assert written(chart) == SAVED_LIST
    chart.chart_id = "abc12"
    chart._note_written_settings()
    assert chart._removed_settings() == []
    chart.computed_columns = [dw.ComputedColumn(name="New", formula="1")]
    assert written(chart) == [{"name": "New", "formula": "1"}]


@pytest.mark.parametrize("given", [[{"name": "New", "formula": "1"}], []])
def test_the_setting_wins_over_metadata_given_with_it(given):
    """Someone who gives both means the setting."""
    chart = dw.LineChart(
        metadata={"describe": {"computed-columns": SAVED_LIST}}, computed_columns=given
    )
    assert written(chart) == (given or "nothing")


@pytest.mark.parametrize("saved", [SAVED_LIST, [], None])
def test_columns_put_straight_into_raw_metadata_are_kept(saved):
    """People did this before there was a field for it."""
    chart = load(saved)
    chart.raw_metadata["describe"]["computed-columns"] = [{"name": "Mine"}]
    assert written(chart) == [{"name": "Mine"}]
    assert chart._computed_names() == ["Mine"]


@pytest.mark.parametrize("names", [("Total", "total!"), ("日本", "中国"), ("a", "a")])
def test_names_datawrapper_cannot_tell_apart_are_refused(names):
    chart = dw.LineChart(computed_columns=[{"name": name} for name in names])
    with pytest.raises(ValueError, match="same to Datawrapper"):
        chart.serialize_model()


def test_a_loaded_chart_with_such_names_can_still_be_saved():
    """Only names the user gives are checked."""
    chart = load([{"name": "Total", "formula": "1"}, {"name": "total", "formula": "2"}])
    chart.title = "New title"
    chart.computed_columns[1].formula = "3"
    assert written(chart)[1] == {"name": "total", "formula": "3"}
    chart.computed_columns.append(dw.ComputedColumn(name="Other"))
    with pytest.raises(ValueError, match="'Total' and 'total'"):
        chart.serialize_model()


def test_a_dictionary_added_to_the_list_is_checked():
    chart = dw.LineChart()
    chart.computed_columns.append({"name": "Total", "formula": "a"})  # ty: ignore[invalid-argument-type]  # what a user may do
    assert written(chart) == [{"name": "Total", "formula": "a"}]
    chart.computed_columns.append({"formula": "a"})  # ty: ignore[invalid-argument-type]
    with pytest.raises(ValueError, match="name"):
        chart.serialize_model()


def test_a_table_can_use_and_forget_a_computed_column():
    chart = dw.TableChart(
        data=pd.DataFrame({"a": [1], "b": [2]}),
        computed_columns=[{"name": "Total", "formula": "a + b"}],
        columns=[dw.TableColumn(column="Total", width=0.3)],
    )
    assert chart._drawn_names(chart.data) == ["a", "b", "Total"]
    chart.columns = []
    chart.computed_columns = []
    with pytest.raises(ValueError, match="Total"):
        chart.columns = [dw.TableColumn(column="Total")]


def test_a_saved_table_drops_columns_that_were_removed():
    """A table remembers what it sent, which must not bring a removed column back."""
    chart = dw.TableChart(data=[{"a": 1}])
    chart.computed_columns.append(dw.ComputedColumn(name="Twice", formula="a * 2"))
    chart.chart_id = "abc12"
    chart._remember_saved()
    chart._note_written_settings()
    chart.computed_columns.clear()
    assert written(chart) == "nothing"
    assert ("describe", "computed-columns") in chart._removed_settings()


def test_a_map_can_take_its_pattern_from_a_computed_column():
    chart = dw.ChoroplethMap(
        basemap="us-states",
        data=[{"state": "Iowa", "rate": 1}],
        key_column="state",
        value_column="rate",
        pattern_column="Kind",
        patterns=dw.MapPatterns(styles={"low": dw.MapPattern()}),
        computed_columns=[{"name": "Kind", "formula": '"low"'}],
    )
    model = chart.serialize_model()
    assert model["metadata"]["axes"]["pattern"] == "Kind"


def test_every_sample_reads_its_computed_columns():
    """No sample holds a form the reader does not know."""
    found = 0
    for path in Path("tests/samples").rglob("*.json"):
        sample = json.loads(path.read_text())
        chart = sample.get("chart", sample) if isinstance(sample, dict) else {}
        metadata = (chart.get("crdt", {}).get("data") or chart).get("metadata") or {}
        saved = metadata.get("describe", {}).get("computed-columns")
        if saved:
            found += 1
            assert len(dw.ComputedColumn.read_list(saved)) == len(saved), path
    assert found >= 19
