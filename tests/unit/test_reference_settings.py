"""The docs build finds public settings the API reference lacks."""

import sys
from pathlib import Path

import pytest

import datawrapper

pytest.importorskip("sphinx")
sys.path.append(str(Path(__file__).resolve().parents[2] / "docs" / "_ext"))

import reference_settings as reference


def test_a_setting_with_no_entry_is_reported():
    everything = {
        f"datawrapper.{name}.{field}"
        for name, cls in reference.MODELS.items()
        for field in cls.model_fields
    }
    assert reference.missing_settings(everything) == []
    without = everything - {"datawrapper.BarChart.sort_bars"}
    assert reference.missing_settings(without) == ["BarChart.sort_bars"]


def test_an_inherited_setting_may_be_described_on_its_own_class():
    missing = reference.missing_settings({"datawrapper.BaseChart.title"})
    assert "BarChart.title" not in missing
    assert "BarChart.sort_bars" in missing


def test_only_the_methods_nobody_calls_are_left_out():
    assert "validate_chart_type" in reference.CHECKERS
    assert reference.skip_member(None, "class", "create", None, False, None) is None
    called = {"serialize_model", "deserialize_model", "create", "update", "publish"}
    assert called.isdisjoint(reference.CHECKERS)
    assert called <= set(dir(datawrapper.BarChart))
