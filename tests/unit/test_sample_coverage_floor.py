"""Pin how much of the real sample charts each chart class understands.

The report is ``scripts/sample_coverage.py``. Two numbers are pinned per class:

* the settings the class models may only go UP;
* the settings the samples use that the class does not model may only go DOWN.

When you teach a class a new setting, raise its first number and lower its
second to match today's report. A new sample that brings a setting the class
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
    "arrow": (160, 1),  # range-annotations[].isValid: see design-notes.md
    "bar": (85, 0),
    "bullet_bar": (140, 0),
    "column": (78, 0),
    "dot": (114, 0),
    "grouped_bar": (142, 0),
    "grouped_column": (172, 0),
    "line": (89, 0),
    "multiple_column": (128, 0),
    "multiple_line": (215, 0),
    "range": (201, 0),
    "scatter": (144, 0),
    "split_bar": (163, 0),
    "stacked_bar": (70, 0),
    "stacked_column": (140, 0),
}


def test_every_chart_class_is_pinned():
    assert set(PINNED) == set(sample_coverage.CHART_CLASSES)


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
