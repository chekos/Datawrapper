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

PROBE_KEY = "probe-key"
PROBE_TEXT = "probe-value"

# Any value JSON can hold.
Json = dict[str, Any] | list[Any] | str | int | float | bool | None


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
        unknown: Settings the class writes that the schema does not list.
    """

    type_id: str
    class_name: str
    results: list[SettingResult] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)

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

    def written(self, visualize: dict[str, Any]) -> dict[str, Any]:
        """Load the given ``visualize`` settings and write the chart back out.

        The raw copy of the original metadata is dropped first. Without that, the
        class would hand every unknown setting straight back and nothing would look
        missing.

        Args:
            visualize: The settings to send in.

        Returns:
            The ``visualize`` object the class writes out.
        """
        response = {
            "type": self.type_id,
            "title": "probe",
            "metadata": {"visualize": visualize},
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
        report.unknown = sorted(unknown)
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
        try:
            got = self.written({key: sent}).get(key)
        except Exception as error:  # noqa: BLE001 - report, never stop the sweep
            result = SettingResult(
                key, REJECTED, sent=sent, note=f"{type(error).__name__}"
            )
            return result, []
        extra = unknown_paths(got, spec, key) if got is not None else []
        if isinstance(got, str):
            got = SAME_MEANING.get(key, {}).get(got, got)
        leaves = [
            leaf
            for leaf in leaf_differences(sent, got, "", baseline.get(key))
            if not self._not_expected(key, leaf[0])
        ]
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
