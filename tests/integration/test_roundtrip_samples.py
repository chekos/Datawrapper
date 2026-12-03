"""Round trip every real sample chart through its chart class and back out.

Each sample in ``tests/samples/`` is a real Datawrapper chart export. The test
builds the chart the way ``Chart.get()`` does, writes it with
``serialize_model()``, and compares the result with the original using
``tests.utils.roundtrip``. Differences we know about are listed below with a
plain reason, so any new, unexplained difference fails the test.
"""

import pytest

from datawrapper.charts import (
    AreaChart,
    ArrowChart,
    BarChart,
    ColumnChart,
    LineChart,
    MultipleColumnChart,
    ScatterPlot,
    StackedBarChart,
)
from tests.utils.roundtrip import assert_round_trip, round_trip, sample_names

CHART_CLASSES = {
    "area": AreaChart,
    "arrow": ArrowChart,
    "bar": BarChart,
    "column": ColumnChart,
    "line": LineChart,
    "multiple_column": MultipleColumnChart,
    "scatter": ScatterPlot,
    "stacked_bar": StackedBarChart,
}

# Differences in settings the original already had. Each is something the
# library writes differently from how Datawrapper stored it. A live check on
# throwaway charts (December 2026) found that none of these changes how the
# chart is drawn: each setting is switched off in the original, or a test with
# the original value on a chart that does use it looked the same. The two that
# did change the picture, group-by-column and color-by-column, are kept as they
# were read, so they are no longer listed here.
KNOWN_CHANGES = {
    "metadata.visualize.replace-flags.style": "flag style is blanked (flags off)",
    "metadata.visualize.negativeColor.value": "negative color is blanked (off)",
    "metadata.visualize.valueLabels.show": "'hover' written as empty (labels off)",
    "metadata.visualize.grid-lines-x.type": "'ticks' is blanked (x grid off)",
    "metadata.visualize.custom-area-fills[*].useMixedColors": "false written as true",
    "metadata.visualize.axis-label-format": "null written as empty text (same picture)",
    "metadata.visualize.categoryLabels.*": (
        "area chart category labels: 'direct' position and enabled replaced by defaults"
    ),
}

# Settings the library fills in with its own defaults.
KNOWN_INVENTED = {
    "metadata.visualize.text-annotations[*].width": "default width",
    "metadata.visualize.text-annotations[*].bg": "default background",
    "metadata.visualize.text-annotations[*].showDesktop": "default visibility",
    "metadata.visualize.text-annotations[*].showMobile": "default visibility",
    "metadata.visualize.overlays[*].showInColorKey": "default legend setting",
    "metadata.visualize.custom-area-fills[*].interpolation": "default line shape",
    "metadata.visualize.tooltip.migrated": "migration flag",
    "metadata.visualize.categoryLabels.*": "default category label setting",
    "metadata.visualize.lines.*": "per-line defaults",
    "metadata.visualize.x-grid": "default grid setting",
    "metadata.visualize.y-grid": "default grid setting",
    "metadata.visualize.value-label*": "value label default",
    "metadata.visualize.valueLabels.show": "default 'hover'",
    "metadata.visualize.yAxisLabels.*": "default axis label setting",
    "metadata.visualize.y-grid-labels": "library default that a new chart does not store",
    "metadata.visualize.y-grid-label-align": "library default that a new chart does not store",
    "metadata.visualize.gridLayout": "library default that a new chart does not store",
    "metadata.visualize.syncMultipleTooltips": "library default that a new chart does not store",
    "metadata.visualize.gridColumnCount": "library default that a new chart does not store",
    "metadata.visualize.gridColumnCountMobile": "library default that a new chart does not store",
    "metadata.visualize.gridColumnMinWidth": "library default that a new chart does not store",
    "metadata.visualize.gridRowHeightFixed": "library default that a new chart does not store",
    "metadata.visualize.sort.by": "library default that a new chart does not store",
    "metadata.visualize.x-grid-labels": "library default that a new chart does not store",
    "metadata.visualize.bar-padding": "library default that a new chart does not store",
    "metadata.visualize.plotHeightMode": "library default that a new chart does not store",
    "metadata.visualize.plotHeightFixed": "library default that a new chart does not store",
    "metadata.visualize.plotHeightRatio": "library default that a new chart does not store",
    "metadata.visualize.show-tooltips": "library default that a new chart does not store",
    "metadata.visualize.valueLabels.enabled": "library default that a new chart does not store",
    "metadata.visualize.valueLabels.placement": "library default that a new chart does not store",
    "metadata.visualize.valueLabels.preventOverlap": "library default that a new chart does not store",
    "metadata.visualize.independentYScales.rounded": "library default that a new chart does not store",
    "metadata.visualize.gridRowHeightMode": "library default that a new chart does not store",
    "metadata.visualize.gridRowHeightRatio": "library default that a new chart does not store",
    "metadata.visualize.rotate-labels": "library default that a new chart does not store",
    "metadata.visualize.reverse-order": "library default that a new chart does not store",
    "metadata.visualize.stack-color-legend": "library default that a new chart does not store",
    "metadata.visualize.reverse-color-legend": "library default that a new chart does not store",
}

# Settings the library understands but leaves out when they hold defaults.
KNOWN_DROPPED = {
    "metadata.visualize.text-annotations[*].connectorLine.*": (
        "disabled connector line is left out"
    ),
}

ALL_SAMPLES = [(d, n) for d in CHART_CLASSES for n in sample_names(d)]


def _param(key: tuple[str, str], broken: dict[tuple[str, str], str]):
    """Build a test case, marked as an expected failure if the sample is broken."""
    marks = (
        [pytest.mark.xfail(reason=broken[key], strict=True, raises=Exception)]
        if key in broken
        else []
    )
    return pytest.param(*key, id="-".join(key), marks=marks)


@pytest.mark.parametrize(("chart_dir", "name"), [_param(k, {}) for k in ALL_SAMPLES])
def test_sample_survives_round_trip(chart_dir: str, name: str) -> None:
    """Settings survive, and nothing is lost or made up without a known reason."""
    assert_round_trip(
        CHART_CLASSES[chart_dir],
        chart_dir,
        name,
        known_changes=KNOWN_CHANGES,
        known_dropped=KNOWN_DROPPED,
        known_invented=KNOWN_INVENTED,
        check_stable=False,
    )


@pytest.mark.parametrize(
    ("chart_dir", "name"),
    [_param(k, {}) for k in ALL_SAMPLES],
)
def test_second_save_matches_first(chart_dir: str, name: str) -> None:
    """Reading a saved chart back in and saving again gives the same result."""
    trip = round_trip(CHART_CLASSES[chart_dir], chart_dir, name)
    assert trip.unstable() == {}


def test_every_sample_folder_is_covered() -> None:
    """A new sample folder must be added to this test."""
    from tests.utils.roundtrip import SAMPLES_DIR

    folders = {p.name for p in SAMPLES_DIR.iterdir() if p.is_dir()}
    assert folders == set(CHART_CLASSES)


def test_helper_reports_changes_clearly() -> None:
    """The helper fails with the path and values when a setting changes."""
    with pytest.raises(AssertionError) as excinfo:
        assert_round_trip(ColumnChart, "column", "claims", check_stable=False)
    assert "CHANGED metadata.visualize.negativeColor.value" in str(excinfo.value)
    assert "'#E31A1C' -> ''" in str(excinfo.value)
