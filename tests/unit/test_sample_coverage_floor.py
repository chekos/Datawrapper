"""Pin how much of the real sample charts each chart class understands.

The report is ``scripts/sample_coverage.py``. Three numbers are pinned per class:

* the settings the class models may only go UP;
* the settings the samples use that the class does not model may only go DOWN;
* the settings modelled by a field (still written when the chart's ``raw_metadata``
  pass-through is empty) may only go UP. This is the honest measure: the first one
  counts a setting the class has no field for, because ``raw_metadata`` writes it back.

When you teach a class a new setting, raise its first number and lower its
second to match today's report, and raise its "by field" number when the setting has a
field. A new sample that brings a setting the class
does not know will fail the second check; either model the setting or say why
not in the pull request.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent.parent / "scripts" / "sample_coverage.py"
spec = importlib.util.spec_from_file_location("sample_coverage", SCRIPT)
sample_coverage = importlib.util.module_from_spec(spec)
sys.modules["sample_coverage"] = sample_coverage
spec.loader.exec_module(sample_coverage)

# folder: (settings modelled at least, settings not modelled at most)
PINNED = {
    "area": (145, 0),
    "arrow": (160, 1),  # range-annotations[].isValid: see docs/agents/design-notes.md
    "bar": (85, 0),
    "bullet_bar": (140, 0),
    # 14 fewer than before: an old map's ``legend`` counts as ``legends``.
    "choropleth": (163, 0),
    "column": (78, 0),
    "donut": (98, 0),
    "dot": (114, 0),
    "dual_axis": (156, 0),
    "election_donut": (26, 0),
    "grouped_bar": (142, 0),
    "grouped_column": (172, 0),
    "line": (89, 0),
    "locator": (102, 0),
    "multiple_column": (128, 0),
    "multiple_donut": (124, 0),
    "multiple_line": (215, 0),
    "pie": (82, 0),
    "multiple_pie": (91, 0),
    "range": (201, 0),
    "scatter": (144, 0),
    "split_bar": (163, 0),
    "stacked_bar": (70, 0),
    "stacked_column": (140, 0),
    "symbol": (171, 0),
    "table": (203, 0),
    "waterfall": (99, 0),
}


# folder: settings accounted for by a field of the class, at least
PINNED_BY_FIELD = {
    "area": 68,
    "arrow": 70,
    "bar": 45,
    "bullet_bar": 60,
    "choropleth": 163,
    "column": 40,
    "donut": 29,
    "dot": 59,
    "dual_axis": 110,
    "election_donut": 10,
    "grouped_bar": 62,
    "grouped_column": 84,
    "line": 78,
    "locator": 102,
    "multiple_column": 93,
    "multiple_donut": 34,
    "multiple_line": 126,
    "pie": 24,
    "multiple_pie": 30,
    "range": 84,
    "scatter": 95,
    "split_bar": 67,
    "stacked_bar": 38,
    "stacked_column": 78,
    "symbol": 171,
    "waterfall": 93,
    "table": 114,
}


def test_every_chart_class_is_pinned():
    assert set(PINNED) == set(sample_coverage.CHART_CLASSES)
    assert set(PINNED_BY_FIELD) == set(sample_coverage.CHART_CLASSES)


@pytest.mark.parametrize("folder", sorted(PINNED_BY_FIELD))
def test_settings_modelled_by_a_field_do_not_go_down(folder):
    coverage = sample_coverage.coverage_for(
        folder, sample_coverage.CHART_CLASSES[folder]
    )
    assert coverage.field_count >= PINNED_BY_FIELD[folder], (
        f"{folder}: only {coverage.field_count} settings have a field, "
        f"expected at least {PINNED_BY_FIELD[folder]}"
    )
    assert coverage.field_count <= coverage.modeled_count


def test_a_setting_only_the_pass_through_writes_is_not_counted_by_field():
    """The bar chart has no field for ``custom-range-x``, yet the old measure counts it."""
    coverage = sample_coverage.coverage_for("bar", sample_coverage.CHART_CLASSES["bar"])
    path = "metadata.visualize.custom-range-x"
    assert path in coverage.used
    assert path in coverage.modeled
    assert path not in coverage.by_field
    assert path in coverage.not_by_field


def test_a_setting_with_a_field_is_counted_by_field():
    coverage = sample_coverage.coverage_for("bar", sample_coverage.CHART_CLASSES["bar"])
    assert "metadata.visualize.base-color" in coverage.by_field


@pytest.mark.parametrize("folder", sorted(PINNED))
def test_modelled_settings_do_not_go_down_and_unmodelled_do_not_go_up(folder):
    coverage = sample_coverage.coverage_for(
        folder, sample_coverage.CHART_CLASSES[folder]
    )
    floor, ceiling = PINNED[folder]
    assert coverage.modeled_count >= floor, (
        f"{folder}: only {coverage.modeled_count} settings are modelled, "
        f"expected at least {floor}"
    )
    assert len(coverage.unmodeled) <= ceiling, (
        f"{folder}: {len(coverage.unmodeled)} settings are not modelled, "
        f"expected at most {ceiling}: {coverage.unmodeled}"
    )


def test_folding_list_positions_counts_repeated_items_once():
    assert sample_coverage.fold("a[0].b[12].c") == "a[].b[].c"
    assert sample_coverage.is_counted("metadata.axes.x")
    assert not sample_coverage.is_counted("metadata.publish.embed")
