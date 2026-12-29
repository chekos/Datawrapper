"""Check the offline tool that compares chart types without a class to the ones we have.

It reads the saved copy of Datawrapper's default settings, so these tests use the
real file and need no network.
"""

import doctest
import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent.parent / "scripts" / "compare_chart_types.py"
spec = importlib.util.spec_from_file_location("compare_chart_types", SCRIPT)
tool = importlib.util.module_from_spec(spec)
sys.modules["compare_chart_types"] = tool
spec.loader.exec_module(tool)

DEFAULTS = tool.load_defaults()
# The eight types that had a class before grouped bars were added. The comparison
# tests below use this fixed set, so adding a class later does not break them.
BASELINE_TYPES = {
    "d3-lines",
    "d3-bars",
    "column-chart",
    "d3-area",
    "d3-arrow-plot",
    "multiple-columns",
    "d3-scatter-plot",
    "d3-bars-stacked",
}
HAVE = {t: c for t, c in tool.registered().items() if t in BASELINE_TYPES}
ROWS = {c.chart_type: c for c in tool.uncovered(DEFAULTS, HAVE)}


def test_the_snapshot_holds_all_27_types():
    assert len(DEFAULTS) == 27


def test_only_types_without_a_class_are_listed():
    assert set(ROWS) == set(DEFAULTS) - set(HAVE)
    assert "d3-bars" not in ROWS


def test_the_real_list_leaves_out_every_registered_type():
    real = {c.chart_type for c in tool.uncovered(DEFAULTS, tool.registered())}
    assert real == set(DEFAULTS) - set(tool.registered())


def test_a_class_for_a_type_with_no_saved_defaults_is_skipped():
    """A registered type missing from the saved definitions (waterfall) is not compared."""
    defaults = {"a": {"x"}, "b": {"x", "y"}}
    row = tool.compare("a", defaults, {"b": "B", "waterfall": "WaterfallChart"})
    assert row.closest_class == "B"


def test_grouped_bars_are_closest_to_bar_chart():
    row = ROWS["d3-bars-grouped"]
    assert row.closest_class == "BarChart"
    assert row.overlap > 0.8


def test_dot_plot_is_closest_to_arrow_chart():
    row = ROWS["d3-dot-plot"]
    assert row.closest_class == "ArrowChart"
    assert 0.7 < row.overlap < 0.8


def test_pies_share_very_little_with_any_class():
    assert ROWS["d3-pies"].overlap < 0.2


def test_the_list_starts_with_the_closest_type():
    rows = tool.uncovered(DEFAULTS, HAVE)
    assert rows[0].chart_type == "d3-bars-grouped"
    overlaps = [r.overlap for r in rows]
    assert overlaps == sorted(overlaps, reverse=True)


def test_shared_new_and_missing_add_up_to_the_two_sets():
    row = ROWS["d3-bars-grouped"]
    mine = DEFAULTS["d3-bars-grouped"]
    theirs = DEFAULTS[row.closest_type]
    assert row.shared | row.new == mine
    assert row.shared | row.missing == theirs
    assert not row.shared & row.new


def test_a_type_that_has_a_class_is_not_compared(capsys):
    assert tool.main(["--type", "d3-bars"]) == 0
    assert "already has a class: BarChart" in capsys.readouterr().out


def test_an_unknown_type_fails(capsys):
    assert tool.main(["--type", "nope"]) == 2
    assert "Unknown chart type: nope" in capsys.readouterr().err


def test_detail_lists_the_new_setting(capsys, monkeypatch):
    # Every type has a class now, so pretend one of them does not.
    have = {k: v for k, v in tool.registered().items() if k != "d3-maps-symbols"}
    monkeypatch.setattr(tool, "registered", lambda: have)
    row = tool.uncovered(DEFAULTS, tool.registered())[0]
    assert tool.main(["--type", row.chart_type]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"{row.chart_type} is closest to {row.closest_class} (")
    for new in row.new:
        assert f"  {new}" in out


def test_summary_table_has_one_line_per_type(capsys):
    assert tool.main([]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 + len(tool.uncovered(DEFAULTS, tool.registered()))


def test_the_examples_in_the_docstrings_pass():
    result = doctest.testmod(tool)
    assert result.attempted > 0
    assert result.failed == 0


def test_comparing_with_no_classes_fails():
    with pytest.raises(ValueError):
        tool.compare("d3-bars", DEFAULTS, {})
