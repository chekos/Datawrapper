"""Compare Datawrapper's published settings list with what each chart class supports.

Datawrapper publishes one JSON Schema per chart type at
https://www.datawrapper.de/developer/visualizations/schema.json. This script reads it
(no token, no credits) and, for every chart class in the registry, tries each
``visualize`` setting the schema lists:

1. It puts one setting, with a made-up value, into a chart as the API would send it.
2. It loads that into the chart class and writes the chart back out.
3. It looks at what came out.

Each setting ends up in one of these groups:

``kept``
    The value came back out as it went in.
``changed``
    The class took the setting but wrote it back differently (renamed, reshaped).
    Worth a look, often fine.
``missing``
    The class dropped the setting. Datawrapper has it and the library does not.
``rejected``
    The class refused the made-up value. Usually a probe that is too crude, not a gap.
``partial``
    The class kept part of a list or object and dropped the rest. The report names the
    paths that were lost, such as ``position.yAxis``.
``not probed``
    No made-up value could be built (the schema gives too little to go on). The report
    says whether the class writes the setting out on its own.

Read "missing" and "partial" as "cannot be set from Python", not as "lost on a round
trip". A chart loaded from Datawrapper writes back every field it was given, including
ones the class has no field for. Fields the schema ties to other chart types (for example
``showInAllPlots`` outside multiple-plot charts) are not reported.

Lists and objects are probed all the way down. The made-up value fills every field the
schema describes, with one item in each list and one entry in each free-form map, and
the result is compared field by field.

It also lists ``unknown to Datawrapper``: settings, or fields inside a setting, that the
class writes but the schema does not list. That can mean Datawrapper renamed or removed
them.

Things we looked at and decided to leave as they are live in ``DECIDED`` below, each with
a one-line reason. The report shows them in a separate "kept on purpose" section, so
everything else in the report is still undecided.

Usage::

    uv run python scripts/check_schema_drift.py
    uv run python scripts/check_schema_drift.py --type d3-lines
    uv run python scripts/check_schema_drift.py --schema path/to/schema.json
    uv run python scripts/check_schema_drift.py --fail-on-missing

Datawrapper says these settings are unversioned and may change, so this is a report for
maintainers, not something the library relies on while it runs.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datawrapper.charts.base import BaseChart  # noqa: E402
from datawrapper.charts.registry import CHART_CLASSES  # noqa: E402

SCHEMA_URL = "https://www.datawrapper.de/developer/visualizations/schema.json"
TIMEOUT_SECONDS = 60

KEPT = "kept"
CHANGED = "changed"
MISSING = "missing"
REJECTED = "rejected"
NOT_PROBED = "not probed"
PARTIAL = "partial"
GROUPS = (KEPT, CHANGED, MISSING, PARTIAL, REJECTED, NOT_PROBED)

# Fields the schema says belong to some chart types only. Where a class leaves one out
# for a type it does not belong to, that is correct, so it is not reported.
MULTI_PLOT = frozenset(
    {"multiple-columns", "multiple-lines", "d3-multiple-pies", "d3-multiple-donuts"}
)
ROW_TYPES = frozenset({"d3-arrow-plot", "d3-dot-plot", "d3-range-plot"})
BAR_TYPES = frozenset(
    {
        "d3-bars",
        "d3-bars-stacked",
        "d3-bars-grouped",
        "d3-bars-split",
        "d3-bars-bullet",
    }
)
ANNOTATION_SETTINGS = frozenset({"text-annotations", "range-annotations"})
# Arrow, dot and range plots are stacks of rows, so they place annotations by row and
# group like the bar charts do (``showInAllPlots`` too, for their groups).
CONTEXT_FIELDS: dict[str, frozenset[str]] = {
    "plot": MULTI_PLOT,
    "showInAllPlots": MULTI_PLOT | ROW_TYPES,
    "group": BAR_TYPES | ROW_TYPES,
    "column": BAR_TYPES,
    "rowIndex": BAR_TYPES | ROW_TYPES,
    "rowOffset": BAR_TYPES | ROW_TYPES,
    "useAxisColor": frozenset({"dual-axis"}),
}

# Fields the class leaves out of its own settings on purpose. A chart loaded from
# Datawrapper still keeps them, because its saved copy of the original settings is
# merged back in when it is written. The check removes that copy, so it cannot see this.
KEPT_FROM_LOADED_CHART = frozenset({("sharing", "auto")})

# Values Datawrapper treats as the same thing. A class may write the first form where
# the probe sent the second, and that is not a gap. ``grid-lines`` on a grouped column
# chart is written as "show" when on (as Datawrapper does) and read back from either.
SAME_MEANING: dict[str, dict[str, Json]] = {"grid-lines": {"show": True}}

# Settings we looked at and decided not to change, so the report does not list them as
# undecided. The key is (class name, path as the report prints it) and the value is the
# reason. Most come from chekos/Datawrapper#832: Datawrapper's own sample charts store
# them, although the schema leaves them out. Add a line here once a decision is made.
STORED_BY_SAMPLES = (
    "Datawrapper's own samples store it; the schema leaves it out (#832)"
)
NO_SAMPLE_STORES_IT = "no sample stores it, so by the evidence rule it is not modelled"
NO_ANNOTATION_COLUMN = (
    "no sample stores it; only SplitBarChart models annotation column"
)
NO_EFFECT_ON_TABLE = "drawing it locally showed no effect on a table (#747)"
NO_EFFECT_ON_MAP = "drawing it locally showed no effect on a choropleth map (#744)"
# These change the picture, so they are candidates for a field in a later release.
NO_MAP_FIELD_YET = (
    "drawing it locally showed it changes the map; no field in 3.0.0, and a loaded "
    "map keeps it (raw_metadata sets it)"
)
# The local drawing script draws no legends, so these rest on reading the code.
NO_MAP_LEGEND_FIELD_YET = (
    "Datawrapper's drawing code reads it to place the legend; no field in 3.0.0, "
    "and a loaded map keeps it (raw_metadata sets it)"
)
HOVER_ONLY = (
    "it acts when a reader points at the legend, which a still picture cannot show; "
    "no field in 3.0.0, and a loaded map keeps it"
)
DECIDED: dict[tuple[str, str], str] = (
    {
        (
            "LineChart",
            "stack-color-legend",
        ): "live check: it stacks the legend; schema is missing it",
        ("BarChart", "highlighted-series"): STORED_BY_SAMPLES,
        ("BarChart", "overlays"): STORED_BY_SAMPLES,
        ("ColumnChart", "highlighted-series"): STORED_BY_SAMPLES,
        ("ColumnChart", "x-grid"): STORED_BY_SAMPLES,
        ("ColumnChart", "y-grid"): STORED_BY_SAMPLES,
        ("AreaChart", "categoryLabels"): STORED_BY_SAMPLES,
        ("MultipleColumnChart", "grid-lines-x"): STORED_BY_SAMPLES,
        ("MultipleColumnChart", "valueLabels.show"): STORED_BY_SAMPLES,
        ("ScatterPlot", "color-category.excludeFromKey"): STORED_BY_SAMPLES,
        (
            "ScatterPlot",
            "tooltip.migrated",
        ): "internal flag Datawrapper sets when it moves old tooltip settings",
        ("StackedBarChart", "negativeColor"): STORED_BY_SAMPLES,
        ("StackedBarChart", "sort-bars"): STORED_BY_SAMPLES,
        (
            "StackedBarChart",
            "sort-by",
        ): "samples store a column name; the schema's sort-by means first or last",
        ("GroupedBarChart", "sort-bars"): STORED_BY_SAMPLES,
        ("GroupedBarChart", "color-category.excludeFromKey"): STORED_BY_SAMPLES,
        ("StackedColumnChart", "color-by-column"): STORED_BY_SAMPLES,
        ("StackedColumnChart", "highlighted-series"): STORED_BY_SAMPLES,
        ("StackedColumnChart", "negativeColor"): STORED_BY_SAMPLES,
        ("StackedColumnChart", "normalize"): STORED_BY_SAMPLES,
        ("SplitBarChart", "block-labels"): STORED_BY_SAMPLES,
        ("SplitBarChart", "custom-grid-lines"): STORED_BY_SAMPLES,
        ("SplitBarChart", "force-grid"): STORED_BY_SAMPLES,
        ("SplitBarChart", "value-label-visibility"): STORED_BY_SAMPLES,
        ("SplitBarChart", "color-category.excludeFromKey"): STORED_BY_SAMPLES,
        ("BulletBarChart", "background"): STORED_BY_SAMPLES,
        ("BulletBarChart", "block-labels"): STORED_BY_SAMPLES,
        ("BulletBarChart", "color-by-column"): STORED_BY_SAMPLES,
        ("BulletBarChart", "color-category"): STORED_BY_SAMPLES,
        ("BulletBarChart", "force-grid"): STORED_BY_SAMPLES,
        ("BulletBarChart", "show-value-labels"): STORED_BY_SAMPLES,
        ("BulletBarChart", "sort-bars"): STORED_BY_SAMPLES,
        ("BulletBarChart", "value-label-alignment"): STORED_BY_SAMPLES,
        ("BulletBarChart", "value-label-visibility"): STORED_BY_SAMPLES,
        ("RangePlot", "color-by-column"): STORED_BY_SAMPLES,
        ("RangePlot", "color-category"): STORED_BY_SAMPLES,
        ("PieChart", "color-category.excludeFromKey"): STORED_BY_SAMPLES,
        ("MultiplePieChart", "color-category.excludeFromKey"): STORED_BY_SAMPLES,
        (
            "ElectionDonutChart",
            "color-category.excludeFromKey",
        ): "live check: no effect; kept per maintainer decision",
        ("DualAxisChart", "y-grid-label-align"): STORED_BY_SAMPLES,
        ("WaterfallChart", "highlighted-series"): STORED_BY_SAMPLES,
        ("ChoroplethMap", "map-label-format"): NO_MAP_FIELD_YET,
        ("ChoroplethMap", "avoid-label-overlap"): NO_MAP_FIELD_YET,
        ("ChoroplethMap", "min-label-zoom"): NO_MAP_FIELD_YET,
        ("ChoroplethMap", "legends.color.offsetX"): NO_MAP_LEGEND_FIELD_YET,
        ("ChoroplethMap", "legends.color.offsetY"): NO_MAP_LEGEND_FIELD_YET,
        ("ChoroplethMap", "legends.pattern.offsetX"): NO_MAP_LEGEND_FIELD_YET,
        ("ChoroplethMap", "legends.pattern.offsetY"): NO_MAP_LEGEND_FIELD_YET,
        ("ChoroplethMap", "legends.combined.orientation"): NO_MAP_LEGEND_FIELD_YET,
        ("ChoroplethMap", "legends.color.interactive"): HOVER_ONLY,
        ("ChoroplethMap", "legends.pattern.interactive"): HOVER_ONLY,
        ("ChoroplethMap", "colorscale.palette"): NO_EFFECT_ON_MAP,
        ("ChoroplethMap", "labels.max"): NO_EFFECT_ON_MAP,
        ("ChoroplethMap", "colorscale.customStops[0]"): (
            "the first item is always saved blank; MapColorScale.custom_stops "
            "holds the rest"
        ),
        ("TableChart", "heatmap.palette"): NO_EFFECT_ON_TABLE,
        ("TableChart", "heatmap.map.probe-key"): NO_EFFECT_ON_TABLE,
        ("TableChart", "heatmap.categoryOrder[0]"): NO_EFFECT_ON_TABLE,
        ("TableChart", "heatmap.categoryLabels.probe-key"): NO_EFFECT_ON_TABLE,
        ("TableChart", "legend.interactive"): NO_EFFECT_ON_TABLE,
        ("TableChart", "legend.labelFormat"): (
            "drawing it locally showed it formats the labels; the schema leaves it out"
        ),
        ("TableChart", "heatmap.customStops[0]"): (
            "the first item is always saved blank; TableHeatmap.custom_stops "
            "holds the rest"
        ),
        ("TableChart", "columns.probe-key.sparkline.colorNeg"): (
            "the probe is a line chart; only a column mini chart has it "
            "(MiniColumn.negative_color)"
        ),
        ("ArrowChart", "text-annotations[0].showInAllPlots"): "live check: no effect",
        (
            "DotPlot",
            "text-annotations[0].showInAllPlots",
        ): "live check on ArrowChart: no effect",
        (
            "RangePlot",
            "text-annotations[0].showInAllPlots",
        ): "live check on ArrowChart: no effect",
        (
            "ColumnChart",
            "sort-by",
        ): "live check: first and last draw the same picture (#828)",
        ("ColumnChart", "overlays[0].id"): NO_SAMPLE_STORES_IT,
        ("MultipleColumnChart", "overlays[0].id"): NO_SAMPLE_STORES_IT,
        ("ColumnChart", "valueLabels.preventOverlap"): "live check: no effect",
        ("WaterfallChart", "valueLabels.format"): NO_SAMPLE_STORES_IT,
        ("WaterfallChart", "valueLabelsDifferences.format"): NO_SAMPLE_STORES_IT,
        ("MultipleLineChart", "sort.series"): NO_SAMPLE_STORES_IT,
        ("ScatterPlot", "color-category.palette[0]"): NO_SAMPLE_STORES_IT,
        ("LineChart", "lines.probe-key.color"): NO_SAMPLE_STORES_IT,
        ("LineChart", "lines.probe-key.symbols.onRepeatedLines"): (
            "only used on multiple line charts, and no sample stores it"
        ),
        ("LineChart", "labelMargin.autoMobile"): (
            "only changes the mobile layout, which a picture cannot show; a loaded chart keeps it"
        ),
        ("StackedColumnChart", "category"): (
            "written from category_labels_position together with categoryLabels.position (#829)"
        ),
    }
    | {
        (name, "yAxisLabels.placement"): (
            "with the labels off the class writes the default, outside, as Datawrapper does"
        )
        for name in ("ColumnChart", "GroupedColumnChart", "StackedColumnChart")
    }
    | {
        (name, f"{kind}[0].position.column"): NO_ANNOTATION_COLUMN
        for name in ("BarChart", "StackedBarChart", "GroupedBarChart", "BulletBarChart")
        for kind in sorted(ANNOTATION_SETTINGS)
    }
)

PROBE_KEY = "probe-key"
PROBE_TEXT = "probe-value"

# Any value JSON can hold.
Json = dict[str, Any] | list[Any] | str | int | float | bool | None

# Where the made-up value is too crude for a class to read it, this gives a better
# one. The key is (class name, setting) and each entry is (path inside the setting,
# value). Without these the report would call settings the class does have "missing".
PROBE_FIELDS: dict[tuple[str, str], tuple[tuple[tuple[str, ...], Json], ...]] = {
    # Table ranges are numbers saved as text, and only a line mini chart has
    # line settings.
    ("TableChart", "columns"): (
        ((PROBE_KEY, "barRangeMin"), "1"),
        ((PROBE_KEY, "barRangeMax"), "2"),
        ((PROBE_KEY, "sparkline", "type"), "line"),
        ((PROBE_KEY, "sparkline", "rangeMin"), "1"),
        ((PROBE_KEY, "sparkline", "rangeMax"), "2"),
    ),
    # Own class boundaries count only with "custom" stops, and are saved after
    # an empty first item.
    ("TableChart", "heatmap"): (
        (("stops",), "custom"),
        (("stopCount",), 2),
        (("customStops",), ["", 1]),
        (("rangeMin",), "1"),
        (("rangeMax",), "2"),
        (("rangeCenter",), "3"),
    ),
    # Hidden legend items are saved as whole numbers, not the text the schema says.
    ("TableChart", "legend"): ((("hideItems",), [1]),),
    # A map's color scale is saved the same way as a table's.
    ("ChoroplethMap", "colorscale"): (
        (("stops",), "custom"),
        (("stopCount",), 2),
        (("customStops",), ["", 1]),
        (("rangeMin",), "1"),
        (("rangeMax",), "2"),
        (("rangeCenter",), "3"),
    ),
    ("ChoroplethMap", "legends"): ((("color", "hideItems"), [1]),),
    # A map draws place names or column labels, never both.
    # Only a place that shows turns the labels on.
    ("ChoroplethMap", "labels"): (
        (("type",), "places"),
        (("places",), [{"text": PROBE_TEXT, "x": 1, "y": 1, "visible": True}]),
    ),
}

# Settings a class accepts only when a data column is chosen too. The key is
# (class name, setting) and the value is the ``axes`` object to load with it.
PROBE_AXES: dict[tuple[str, str], dict[str, str]] = {
    ("ChoroplethMap", "patterns"): {"pattern": PROBE_TEXT},
}

# Free-form maps whose entry names have a fixed shape, so PROBE_KEY would not be read.
# Table rows are named "row-0", "row-1" and so on.
PROBE_ENTRY_NAMES: dict[tuple[str, str], str] = {("TableChart", "rows"): "row-0"}


class _Nothing:
    """Marks "no value could be built". ``None`` cannot do that, it is a real value."""


NOTHING = _Nothing()


def load_schema(source: str | None) -> dict[str, Any]:
    """Read the schema from a file, or from Datawrapper when no file is given.

    Args:
        source: A path to a saved ``schema.json``, or ``None`` to download it.

    Returns:
        The schema, keyed by chart type id.
    """
    if source:
        return json.loads(Path(source).read_text(encoding="utf-8"))
    response = requests.get(SCHEMA_URL, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


def probe_value(spec: Json) -> tuple[bool, Json]:
    """Choose a value for a setting that differs from its default.

    Lists and objects get one made-up item or entry for every field the schema
    describes, so the check can look inside them.

    Args:
        spec: The setting's entry in the schema.

    Returns:
        ``(True, value)`` when a value could be built, or ``(False, None)`` when the
        schema gives too little to go on.
    """
    value = _build(spec)
    return (False, None) if value is NOTHING else (True, value)


def _build(spec: Json) -> Json | _Nothing:
    """Build a made-up value.

    Args:
        spec: A schema entry.

    Returns:
        The value, or ``NOTHING`` when none can be built.
    """
    if not isinstance(spec, dict):
        return PROBE_TEXT
    default = spec.get("default")
    for word in ("anyOf", "oneOf"):
        for option in spec.get(word, []):
            if isinstance(option, dict) and option.get("type") != "null":
                value = _build(option)
                if value is not NOTHING:
                    return value
    if "enum" in spec:
        others = [value for value in spec["enum"] if value != default]
        return others[0] if others else NOTHING
    kind = spec.get("type")
    if isinstance(kind, list):
        kind = next((name for name in kind if name != "null"), None)
    if kind == "boolean":
        return not bool(default)
    if kind in ("number", "integer"):
        return _build_number(spec, kind)
    if kind == "string":
        if spec.get("format") == "uri":
            return "https://example.com/probe"
        return PROBE_TEXT
    if kind == "array":
        return _build_list(spec)
    if kind == "object" or "properties" in spec:
        return _build_object(spec)
    if kind == "null":
        return NOTHING
    # No type at all means anything goes.
    return PROBE_TEXT


def _build_number(spec: dict[str, Any], kind: str) -> Json | _Nothing:
    default = spec.get("default")
    low = spec.get("minimum")
    high = spec.get("maximum")
    if default == 1 and kind == "number" and high is None and (low is None or low <= 0):
        # Opacity-like settings: the classes reject anything above 1 even though the
        # schema sets no maximum. 0 is valid for them, and for plain version numbers.
        return 0
    if isinstance(default, float) and 0 <= default <= 1:
        # Fractions such as opacity: stay inside 0 to 1 even if the schema is silent.
        return 0.25 if default != 0.25 else 0.75
    base = default if isinstance(default, int | float) else 0
    value = base + 1
    if high is not None and value > high:
        value = base - 1
    if low is not None and value < low:
        value = low if low != default else (low + 1)
    if value == default:
        return NOTHING
    return int(value) if kind == "integer" else value


def _build_list(spec: dict[str, Any]) -> Json | _Nothing:
    items = spec.get("items")
    if isinstance(items, list) and items:
        # A pair such as [x, y]: the schema lists one entry for each position
        built = [_build(entry) for entry in items]
        return NOTHING if any(entry is NOTHING for entry in built) else built
    if not isinstance(items, dict):
        return [PROBE_TEXT]
    item = _build(items)
    return NOTHING if item is NOTHING else [item]


def _build_object(spec: dict[str, Any]) -> Json | _Nothing:
    props = spec.get("properties")
    if props:
        built = {name: _build(sub) for name, sub in props.items()}
        kept = {name: value for name, value in built.items() if value is not NOTHING}
        # An empty object would look "kept" even if the class dropped it.
        return kept or NOTHING
    extra = spec.get("additionalProperties")
    if isinstance(extra, dict):
        value = _build(extra)
        return NOTHING if value is NOTHING else {PROBE_KEY: value}
    # A free-form map: any keys and values are allowed.
    return {PROBE_KEY: PROBE_TEXT}


def adjust_probe(class_name: str, key: str, value: Json) -> Json:
    """Make a made-up value one the class can read.

    Args:
        class_name: The chart class being checked.
        key: The setting's name.
        value: The value built from the schema. It is not changed.

    Returns:
        The value with ``PROBE_ENTRY_NAMES`` and ``PROBE_FIELDS`` applied.

    Example:
        >>> adjust_probe("TableChart", "rows", {"probe-key": {"sticky": True}})
        {'row-0': {'sticky': True}}
        >>> adjust_probe("BarChart", "rows", {"probe-key": 1})
        {'probe-key': 1}
    """
    adjusted = deepcopy(value)
    name = PROBE_ENTRY_NAMES.get((class_name, key))
    if name and isinstance(adjusted, dict) and PROBE_KEY in adjusted:
        adjusted[name] = adjusted.pop(PROBE_KEY)
    for path, better in PROBE_FIELDS.get((class_name, key), ()):
        target = adjusted
        for step in path[:-1]:
            target = target.get(step) if isinstance(target, dict) else None
        # Only fields the schema still lists are replaced.
        if isinstance(target, dict) and path[-1] in target:
            target[path[-1]] = deepcopy(better)
    return adjusted


def leaf_differences(
    sent: Json, got: Json, path: str = "", baseline: Json = None
) -> list[tuple[str, str, Json, Json]]:
    """Compare a made-up value with what came back, field by field.

    Args:
        sent: The value that went in.
        got: The value the class wrote out (``None`` when it wrote nothing).
        path: Where we are inside the setting, such as ``position.yAxis``.
        baseline: What the class writes when given nothing. A field that comes back
            equal to this, but not equal to what went in, was ignored.

    Returns:
        One ``(path, outcome, sent, got)`` entry per leaf value, where the outcome is
        ``kept``, ``changed`` or ``missing``.
    """
    if isinstance(sent, dict):
        got_map = got if isinstance(got, dict) else {}
        base_map = baseline if isinstance(baseline, dict) else {}
        found: list[tuple[str, str, Json, Json]] = []
        for key, value in sent.items():
            sub = f"{path}.{key}" if path else str(key)
            found.extend(
                leaf_differences(value, got_map.get(key), sub, base_map.get(key))
            )
        return found
    if isinstance(sent, list):
        got_list = got if isinstance(got, list) else []
        base_list = baseline if isinstance(baseline, list) else []
        found = []
        for index, value in enumerate(sent):
            found.extend(
                leaf_differences(
                    value,
                    got_list[index] if index < len(got_list) else None,
                    f"{path}[{index}]",
                    base_list[index] if index < len(base_list) else None,
                )
            )
        return found
    if got is None:
        return [(path, MISSING, sent, got)]
    if got == sent and isinstance(got, bool) == isinstance(sent, bool):
        return [(path, KEPT, sent, got)]
    if got == baseline:
        return [(path, MISSING, sent, got)]
    return [(path, CHANGED, sent, got)]


def _pick(spec: Json, value: Json) -> dict[str, Any] | None:
    """Pick the part of an ``anyOf`` or ``oneOf`` that fits a value.

    Args:
        spec: A schema entry.
        value: The value it should describe.

    Returns:
        The matching entry, or ``None`` when no option fits.
    """
    if not isinstance(spec, dict):
        return None
    options = [o for o in spec.get("anyOf", []) + spec.get("oneOf", []) if o]
    if not options:
        return spec
    wanted = {dict: "object", list: "array"}.get(type(value))
    for option in options:
        if isinstance(option, dict) and option.get("type") == wanted:
            return option
    return None


def unknown_paths(value: Json, spec: Json, path: str = "") -> list[str]:
    """Find fields the class wrote that the schema does not list.

    Args:
        value: What the class wrote.
        spec: The schema entry for it.
        path: Where we are, for the report.

    Returns:
        The paths of fields the schema has no entry for.
    """
    spec = _pick(spec, value)
    if spec is None:
        return []
    if isinstance(value, dict):
        props = spec.get("properties", {})
        extra = spec.get("additionalProperties")
        if not props and extra in (None, True):
            return []  # a free-form map: any key is allowed
        found: list[str] = []
        for key, sub in value.items():
            where = f"{path}.{key}" if path else str(key)
            if key in props:
                found.extend(unknown_paths(sub, props[key], where))
            elif isinstance(extra, dict):
                found.extend(unknown_paths(sub, extra, where))
            elif extra is not True:
                found.append(where)
        return found
    if isinstance(value, list) and isinstance(spec.get("items"), dict):
        found = []
        for item in value:
            found.extend(unknown_paths(item, spec["items"], f"{path}[]"))
        return found
    return []


@dataclass
class SettingResult:
    """What happened to one setting.

    Attributes:
        key: The setting's name in the ``visualize`` object.
        group: One of ``GROUPS``.
        sent: The made-up value that was tried, if any.
        got: What the class wrote back, if anything.
        note: A short explanation for the report.
        lost: Paths inside the setting that the class dropped.
        altered: Paths inside the setting that came back different.
    """

    key: str
    group: str
    sent: Json = None
    got: Json = None
    note: str = ""
    lost: list[str] = field(default_factory=list)
    altered: list[str] = field(default_factory=list)


@dataclass
class ChartReport:
    """Everything found for one chart type.

    Attributes:
        type_id: The Datawrapper chart type, such as ``d3-lines``.
        class_name: The library class that handles it.
        results: One entry per setting in the schema.
        unknown: Undecided settings the class writes that the schema does not list.
        decided: Things left out of the lists above because ``DECIDED`` covers them,
            each with its reason.
    """

    type_id: str
    class_name: str
    results: list[SettingResult] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    decided: dict[str, str] = field(default_factory=dict)

    def keys_in(self, group: str) -> list[str]:
        """Names of the settings in one group.

        Args:
            group: One of ``GROUPS``.

        Returns:
            The setting names, in schema order.
        """
        return [result.key for result in self.results if result.group == group]


class DriftChecker:
    """Probes one chart class against its schema.

    Args:
        chart_class: The class to test.
        type_id: Its Datawrapper chart type.
    """

    def __init__(self, chart_class: type[BaseChart], type_id: str) -> None:
        self.chart_class = chart_class
        self.type_id = type_id
        self.decided: set[str] = set()

    def _decision(self, path: str) -> str | None:
        """Look up a path in ``DECIDED``.

        Args:
            path: The setting or field, as the report prints it.

        Returns:
            The recorded reason, or ``None`` when nothing was decided.
        """
        return DECIDED.get((self.chart_class.__name__, path))

    def written(
        self, visualize: dict[str, Any], axes: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """Load the given ``visualize`` settings and write the chart back out.

        The raw copy of the original metadata is dropped first. Without that, the
        class would hand every unknown setting straight back and nothing would look
        missing.

        Args:
            visualize: The settings to send in.
            axes: Which data columns play which part, if the settings need any.

        Returns:
            The ``visualize`` object the class writes out.
        """
        response = {
            "type": self.type_id,
            "title": "probe",
            "metadata": {"visualize": visualize, "axes": axes or {}},
        }
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            init = self.chart_class.deserialize_model(response)
            init.pop("raw_metadata", None)
            chart = self.chart_class(**init)
            out = chart.serialize_model()
        visualize_out = out.get("metadata", {}).get("visualize", {})
        return visualize_out if isinstance(visualize_out, dict) else {}

    def check(self, schema_for_type: dict[str, Any]) -> ChartReport:
        """Try every ``visualize`` setting in the schema.

        Args:
            schema_for_type: The JSON Schema of this chart type's metadata.

        Returns:
            The report for the type.
        """
        report = ChartReport(self.type_id, self.chart_class.__name__)
        specs = schema_for_type["properties"]["visualize"]["properties"]
        baseline = self.written({})
        self.decided = set()
        unknown = {
            path
            for key, value in baseline.items()
            for path in (
                unknown_paths(value, specs[key], key) if key in specs else [key]
            )
        }
        for key, spec in specs.items():
            if str(spec.get("description", "")).startswith("Deprecated"):
                continue
            result, extra = self._probe(key, spec, baseline)
            report.results.append(result)
            unknown.update(extra)
        report.unknown = sorted(path for path in unknown if not self._decision(path))
        report.decided = {
            path: reason
            for path in sorted(unknown | self.decided)
            if (reason := self._decision(path))
        }
        return report

    def _not_expected(self, key: str, path: str) -> bool:
        """True for a field this class is right to leave out.

        Args:
            key: The setting's name.
            path: The field's path inside the setting.

        Returns:
            Whether the report should skip it.
        """
        if (key, path) in KEPT_FROM_LOADED_CHART:
            return True
        if key not in ANNOTATION_SETTINGS:
            return False
        types = CONTEXT_FIELDS.get(field_name(path))
        return types is not None and self.type_id not in types

    def _probe(
        self, key: str, spec: dict[str, Any], baseline: dict[str, Any]
    ) -> tuple[SettingResult, list[str]]:
        """Probe one setting.

        Returns:
            The result, and any fields inside it the schema does not list.
        """
        usable, sent = probe_value(spec)
        if not usable:
            note = (
                "written on its own"
                if key in baseline
                else "not written unless the class is given it"
            )
            return SettingResult(key, NOT_PROBED, note=note), []
        sent = adjust_probe(self.chart_class.__name__, key, sent)
        try:
            axes = PROBE_AXES.get((self.chart_class.__name__, key))
            got = self.written({key: sent}, axes).get(key)
        except Exception as error:  # noqa: BLE001 - report, never stop the sweep
            result = SettingResult(
                key, REJECTED, sent=sent, note=f"{type(error).__name__}"
            )
            return result, []
        extra = unknown_paths(got, spec, key) if got is not None else []
        if isinstance(got, str):
            got = SAME_MEANING.get(key, {}).get(got, got)
        leaves = []
        for leaf in leaf_differences(sent, got, "", baseline.get(key)):
            if self._not_expected(key, leaf[0]):
                continue
            full = (
                key + ("." if leaf[0] and not leaf[0].startswith("[") else "") + leaf[0]
            )
            if leaf[1] == MISSING and self._decision(full):
                self.decided.add(full)
                continue
            leaves.append(leaf)
        lost = [path for path, outcome, *_ in leaves if outcome == MISSING]
        altered = [path for path, outcome, *_ in leaves if outcome == CHANGED]
        kept = [path for path, outcome, *_ in leaves if outcome == KEPT]
        if not lost and not altered:
            group = KEPT
        elif lost and not kept and not altered:
            group = MISSING
        elif lost:
            group = PARTIAL
        else:
            group = CHANGED
        result = SettingResult(
            key, group, sent=sent, got=got, lost=lost, altered=altered
        )
        return result, extra


def field_name(path: str) -> str:
    """The last field name in a path such as ``[0].position.plot``.

    Args:
        path: A path inside a setting.

    Returns:
        The last name, without any list index.
    """
    return path.rsplit(".", 1)[-1].split("[", 1)[0]


def build_reports(
    schema: dict[str, Any], only_type: str | None = None
) -> tuple[list[ChartReport], list[str]]:
    """Check every registered chart class against the schema.

    Args:
        schema: The full schema, keyed by chart type id.
        only_type: Check just this chart type, or ``None`` for all.

    Returns:
        The reports, and the schema's chart types that no class handles.
    """
    reports = [
        DriftChecker(chart_class, type_id).check(schema[type_id])
        for type_id, chart_class in CHART_CLASSES.items()
        if type_id in schema and only_type in (None, type_id)
    ]
    uncovered = sorted(set(schema) - set(CHART_CLASSES))
    return reports, uncovered


def print_reports(
    reports: list[ChartReport], uncovered: list[str], *, verbose: bool
) -> None:
    """Print the results as plain text.

    Args:
        reports: The per-type reports.
        uncovered: Schema chart types with no class.
        verbose: True to list every group, not just the missing and unknown ones.
    """
    for report in reports:
        counts = ", ".join(f"{len(report.keys_in(g))} {g}" for g in GROUPS)
        print(f"{report.class_name} ({report.type_id}): {counts}")
        listed = (
            (MISSING, PARTIAL, CHANGED, REJECTED, NOT_PROBED)
            if verbose
            else (MISSING, PARTIAL)
        )
        for group in listed:
            keys = report.keys_in(group)
            if keys:
                print(f"    {group}: {', '.join(keys)}")
        for result in report.results:
            if result.group == PARTIAL:
                print(f"        {result.key} lost: {', '.join(result.lost)}")
            if verbose and result.altered:
                print(f"        {result.key} changed: {', '.join(result.altered)}")
        if report.unknown:
            print(f"    unknown to Datawrapper: {', '.join(report.unknown)}")
    if uncovered:
        print(f"Chart types in the schema with no class: {', '.join(uncovered)}")
    kept = [
        (r.class_name, path, why) for r in reports for path, why in r.decided.items()
    ]
    if kept:
        print(f"\nKept on purpose ({len(kept)}, from DECIDED in this script):")
        for class_name, path, why in kept:
            print(f"    {class_name} {path}: {why}")


def main(argv: list[str] | None = None) -> int:
    """Run the check.

    Args:
        argv: Command line words, without the program name.

    Returns:
        0 normally. With ``--fail-on-missing``, 1 if any setting is missing or partial.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--schema", help="a saved schema.json instead of downloading")
    parser.add_argument("--type", dest="only_type", help="check one chart type id")
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="also list changed, rejected, not probed and the changed fields",
    )
    parser.add_argument(
        "--fail-on-missing",
        action="store_true",
        help="exit 1 if any setting is missing or partly missing",
    )
    args = parser.parse_args(argv)
    reports, uncovered = build_reports(load_schema(args.schema), args.only_type)
    print_reports(reports, uncovered, verbose=args.verbose)
    if args.fail_on_missing and any(
        report.keys_in(MISSING) or report.keys_in(PARTIAL) for report in reports
    ):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
