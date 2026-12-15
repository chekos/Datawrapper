"""A new chart starts with the same settings Datawrapper's own chart definition lists.

The saved copy of Datawrapper's definitions is
``tests/fixtures/datawrapper_default_settings.json``. Refresh it with
``scripts/refresh_default_settings.py``. See tests/README.md for how to read a
failure here.

The comparison is strict in both directions:

* a difference that is not in ``KNOWN_DIFFERENCES`` fails, so a new mismatch
  cannot slip in; and
* an entry in ``KNOWN_DIFFERENCES`` that no longer differs also fails, so the
  list cannot go stale.
"""

import json
import warnings
from pathlib import Path

import pytest

from tests.registry import CLASSES as CHART_CLASSES

SNAPSHOT = json.loads(
    (
        Path(__file__).parent.parent / "fixtures" / "datawrapper_default_settings.json"
    ).read_text()
)["types"]

# Different text, same picture. The library writes empty text where Datawrapper's
# definition says null, "auto" or a number format. A live render of both gave the
# same chart for seven of the eight classes (issue 633).
EMPTY_TEXT = "Library saves empty text; Datawrapper's definition says {}. Same picture."

# Keyed by class name, then dotted setting name. Each value is the reason.
KNOWN_DIFFERENCES: dict[str, dict[str, str]] = {
    "BarChart": {
        "axis-label-format": EMPTY_TEXT.format("null"),
        "replace-flags.style": EMPTY_TEXT.format("'4x3'"),
        "value-label-format": EMPTY_TEXT.format("'0,0.[00]'"),
    },
    "StackedBarChart": {
        "axis-label-format": EMPTY_TEXT.format("null"),
        "date-label-format": EMPTY_TEXT.format("'YYYY'"),
        "replace-flags.style": EMPTY_TEXT.format("'4x3'"),
        "value-label-format": EMPTY_TEXT.format("'0,0.[00]'"),
        # The declared default is not what Datawrapper draws.
        "show-color-key": (
            "Definition says True but Datawrapper draws no color key; "
            "the library follows what is drawn."
        ),
    },
    "GroupedBarChart": {
        # The declared default is not what Datawrapper draws.
        "show-color-key": (
            "Definition says True but a live render with nothing saved draws no "
            "color key, and one with True saved draws it; the library follows "
            "what is drawn."
        ),
    },
    "DotPlot": {
        # The declared default is not what Datawrapper draws.
        "tick-position": (
            "Definition says 'top' but a live render with nothing saved draws the "
            "axis at the bottom, and one with 'top' saved draws it at the top; "
            "the library follows what is drawn."
        ),
    },
    "SplitBarChart": {
        # The declared default is not what Datawrapper draws.
        "background": (
            "Definition says True but a live render with nothing saved draws no "
            "light background behind the bars, and one with True saved draws it; "
            "the library follows what is drawn."
        ),
    },
    "BulletBarChart": {
        # The declared default is not what Datawrapper draws.
        "show-color-key": (
            "Definition says True but a live render with nothing saved draws no "
            "color key (identical to False saved), and one with True saved draws "
            "it; the library follows what is drawn."
        ),
    },
    "ArrowChart": {
        "axis-label-format": EMPTY_TEXT.format("null"),
        "replace-flags.style": EMPTY_TEXT.format("'4x3'"),
        "value-label-format": EMPTY_TEXT.format("'0,0.[00]'"),
    },
    "ColumnChart": {
        "negativeColor.value": EMPTY_TEXT.format("null"),
        "valueLabels.format": EMPTY_TEXT.format("null"),
        # The declared default is not what Datawrapper draws.
        "bar-padding": (
            "Definition says 60 but Datawrapper draws the equivalent of 30; "
            "the library follows what is drawn."
        ),
        # Different way of writing the same thing.
        "grid-lines": (
            "Library saves True, definition says 'show'; a live render drew "
            "the same picture for both (and for nothing saved)."
        ),
        "grid-lines-x.type": (
            "Library saves empty text, definition says 'ticks'; with the x grid "
            "off, a live render drew the same picture for both."
        ),
    },
    "GroupedColumnChart": {
        "valueLabels.format": EMPTY_TEXT.format("null"),
        # The declared default is not what Datawrapper draws.
        "series-padding": (
            "Definition says 60 but a live render with nothing saved matches "
            "30 saved (and no other value from 0 to 80); the library follows "
            "what is drawn."
        ),
    },
    "LineChart": {
        "tooltip-number-format": EMPTY_TEXT.format("null"),
        "tooltip-x-format": EMPTY_TEXT.format("null"),
        "value-labels-format": EMPTY_TEXT.format("null"),
    },
    "AreaChart": {
        "tooltip-number-format": EMPTY_TEXT.format("null"),
        "tooltip-x-format": EMPTY_TEXT.format("null"),
    },
    "StackedColumnChart": {
        # The declared default is not what Datawrapper draws.
        "bar-padding": (
            "Definition says 60 but a live render with nothing saved differs from "
            "one with 60 saved; Datawrapper draws the equivalent of 30, and the "
            "library follows what is drawn."
        ),
    },
    "MultipleColumnChart": {
        "negativeColor.value": EMPTY_TEXT.format("null"),
        "tooltip-number-format": EMPTY_TEXT.format("null"),
        "valueLabels.format": EMPTY_TEXT.format("null"),
    },
    "ScatterPlot": {
        "size-legend-label-format": EMPTY_TEXT.format("'auto'"),
        "size-legend-title": EMPTY_TEXT.format("null"),
        "x-format": EMPTY_TEXT.format("'auto'"),
        "y-format": EMPTY_TEXT.format("'auto'"),
    },
}

# Chart classes whose type is missing from the saved copy of Datawrapper's
# definitions, so nothing can be compared yet. Each value says why. The type's
# definition (GET /v3/visualizations/<type>) needs an API token to read, so a
# maintainer has to run scripts/refresh_default_settings.py; then delete the entry,
# add the class to LIBRARY_ONLY_COUNTS and work through any differences.
# The list may only get shorter: an entry for a type that is in the saved copy
# fails (see test_unverified_types_are_really_missing).
DEFINITION_NOT_SAVED: dict[str, str] = {
    "DualAxisChart": (
        "'dual-axis' is not in the saved definitions and the public API answers "
        "404 without a token. Its defaults come from nine samples and are unverified."
    ),
}

# Settings the library writes that the definition has no default for at all (for
# example dark-mode and sharing settings). Pinned per class so that a new one
# is noticed. If you add a setting on purpose, raise the number.
LIBRARY_ONLY_COUNTS = {
    "BarChart": 6,
    "StackedBarChart": 9,
    "GroupedBarChart": 6,
    "DotPlot": 4,
    "StackedColumnChart": 9,
    "SplitBarChart": 9,
    "GroupedColumnChart": 4,
    "BulletBarChart": 14,
    "ArrowChart": 4,
    "RangePlot": 6,
    "ColumnChart": 7,
    "LineChart": 6,
    "AreaChart": 6,
    "MultipleColumnChart": 7,
    "MultipleLineChart": 4,
    "MultiplePieChart": 5,
    "ScatterPlot": 6,
    "PieChart": 5,
    "DonutChart": 4,
    "MultipleDonutChart": 4,
    "ElectionDonutChart": 5,
}


def flatten(value: object, prefix: str = "") -> dict[str, object]:
    """Flatten nested dictionaries into dotted keys (empty dictionaries stay as values)."""
    if isinstance(value, dict) and value:
        flat: dict[str, object] = {}
        for key, inner in value.items():
            flat.update(flatten(inner, f"{prefix}{key}."))
        return flat
    return {prefix[:-1]: value}


def compare(cls: type) -> tuple[dict[str, tuple], list[str]]:
    """Return the differing settings as (library, Datawrapper) pairs, and the library-only keys."""
    chart_type = cls.model_fields["chart_type"].default
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        saved = cls(title="t").serialize_model()["metadata"]["visualize"]
    ours = flatten(saved)
    theirs = flatten(SNAPSHOT[chart_type]["defaultMetadata"])
    differ = {
        k: (ours[k], theirs[k]) for k in ours if k in theirs and ours[k] != theirs[k]
    }
    library_only = sorted(k for k in ours if k not in theirs)
    return differ, library_only


# The classes that can be compared: the ones whose type is in the saved copy.
COMPARABLE_CLASSES = [
    c for c in CHART_CLASSES if c.__name__ not in DEFINITION_NOT_SAVED
]


@pytest.mark.parametrize("cls", COMPARABLE_CLASSES, ids=lambda c: c.__name__)
def test_defaults_match_datawrapper(cls) -> None:
    """Every difference from Datawrapper's definition is listed and explained."""
    differ, _ = compare(cls)
    known = KNOWN_DIFFERENCES.get(cls.__name__, {})

    new = {k: v for k, v in differ.items() if k not in known}
    assert not new, (
        f"{cls.__name__} saves defaults that differ from Datawrapper's definition: "
        + "; ".join(
            f"{k}: library={a!r}, Datawrapper={b!r}" for k, (a, b) in new.items()
        )
        + ". Fix the library default, or add an explained entry to KNOWN_DIFFERENCES "
        "after a live render check (see tests/README.md)."
    )

    stale = sorted(k for k in known if k not in differ)
    assert not stale, (
        f"{cls.__name__} no longer differs from Datawrapper for {stale}. "
        "Remove them from KNOWN_DIFFERENCES."
    )


@pytest.mark.parametrize("cls", COMPARABLE_CLASSES, ids=lambda c: c.__name__)
def test_library_only_settings_are_pinned(cls) -> None:
    """The number of settings the library writes without a Datawrapper default is steady."""
    _, library_only = compare(cls)
    assert len(library_only) == LIBRARY_ONLY_COUNTS[cls.__name__], library_only


def test_snapshot_lists_every_chart_type_we_have_a_class_for() -> None:
    """The saved copy of Datawrapper's definitions covers each chart class.

    The only exceptions are the classes named in ``DEFINITION_NOT_SAVED``.
    """
    missing = [
        c.__name__
        for c in CHART_CLASSES
        if c.model_fields["chart_type"].default not in SNAPSHOT
        and c.__name__ not in DEFINITION_NOT_SAVED
    ]
    assert not missing, f"Not in the snapshot: {missing}. Refresh it."


def test_unverified_types_are_really_missing() -> None:
    """A class listed in ``DEFINITION_NOT_SAVED`` leaves it once its type is saved."""
    by_name = {c.__name__: c for c in CHART_CLASSES}
    stale = sorted(
        name
        for name in DEFINITION_NOT_SAVED
        if name not in by_name
        or by_name[name].model_fields["chart_type"].default in SNAPSHOT
    )
    assert not stale, (
        f"{stale} are now in the saved definitions. Remove them from "
        "DEFINITION_NOT_SAVED and add them to LIBRARY_ONLY_COUNTS."
    )
