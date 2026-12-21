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
``not probed``
    The value is a list or an object, so no safe made-up value exists. The report says
    whether the class writes the setting out on its own.

It also lists ``unknown to Datawrapper``: settings the class writes that the schema no
longer lists, which can mean Datawrapper renamed or removed them.

Only the top level of ``visualize`` is checked. Settings inside an object are not.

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
GROUPS = (KEPT, CHANGED, MISSING, REJECTED, NOT_PROBED)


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


def probe_value(spec: dict[str, Any]) -> tuple[bool, Any]:
    """Choose a value for one setting that differs from its default.

    Args:
        spec: The setting's entry in the schema.

    Returns:
        ``(True, value)`` when a safe value exists, or ``(False, None)`` for lists,
        objects and anything else with no obvious made-up value.
    """
    default = spec.get("default")
    if "enum" in spec:
        others = [value for value in spec["enum"] if value != default]
        return (True, others[0]) if others else (False, None)
    kind = spec.get("type")
    if kind == "boolean":
        return True, not bool(default)
    if kind in ("number", "integer"):
        low = spec.get("minimum")
        high = spec.get("maximum")
        if isinstance(default, float) and 0 <= default <= 1:
            # Fractions such as opacity: stay inside 0 to 1 even if the schema is silent.
            return True, 0.25 if default != 0.25 else 0.75
        base = default if isinstance(default, int | float) else 0
        value = base + 1
        if high is not None and value > high:
            value = base - 1
        if low is not None and value < low:
            value = low if low != default else (low + 1)
        if value == default:
            return False, None
        return True, int(value) if kind == "integer" else value
    if kind == "string":
        if spec.get("format") == "uri":
            return True, "https://example.com/probe"
        return True, "probe-value"
    return False, None


@dataclass
class SettingResult:
    """What happened to one setting.

    Attributes:
        key: The setting's name in the ``visualize`` object.
        group: One of ``GROUPS``.
        sent: The made-up value that was tried, if any.
        got: What the class wrote back, if anything.
        note: A short explanation for the report.
    """

    key: str
    group: str
    sent: Any = None
    got: Any = None
    note: str = ""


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
        for key, spec in specs.items():
            report.results.append(self._probe(key, spec, baseline))
        report.unknown = sorted(set(baseline) - set(specs))
        return report

    def _probe(
        self, key: str, spec: dict[str, Any], baseline: dict[str, Any]
    ) -> SettingResult:
        usable, sent = probe_value(spec)
        if not usable:
            note = (
                "written on its own"
                if key in baseline
                else "not written unless the class is given it"
            )
            return SettingResult(key, NOT_PROBED, note=note)
        try:
            got = self.written({key: sent}).get(key)
        except Exception as error:  # noqa: BLE001 - report, never stop the sweep
            return SettingResult(
                key, REJECTED, sent=sent, note=f"{type(error).__name__}"
            )
        if got == sent:
            return SettingResult(key, KEPT, sent=sent, got=got)
        if key in baseline and got == baseline[key]:
            return SettingResult(key, MISSING, sent=sent, got=got)
        if got is None:
            return SettingResult(key, MISSING, sent=sent, got=got)
        return SettingResult(key, CHANGED, sent=sent, got=got)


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
        listed = (MISSING, REJECTED, CHANGED, NOT_PROBED) if verbose else (MISSING,)
        for group in listed:
            keys = report.keys_in(group)
            if keys:
                print(f"    {group}: {', '.join(keys)}")
        if report.unknown:
            print(f"    unknown to Datawrapper: {', '.join(report.unknown)}")
    if uncovered:
        print(f"Chart types in the schema with no class: {', '.join(uncovered)}")


def main(argv: list[str] | None = None) -> int:
    """Run the check.

    Args:
        argv: Command line words, without the program name.

    Returns:
        0 normally. With ``--fail-on-missing``, 1 if any setting is missing.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--schema", help="a saved schema.json instead of downloading")
    parser.add_argument("--type", dest="only_type", help="check one chart type id")
    parser.add_argument(
        "--verbose", action="store_true", help="also list changed, rejected, not probed"
    )
    parser.add_argument(
        "--fail-on-missing",
        action="store_true",
        help="exit 1 if any setting is missing",
    )
    args = parser.parse_args(argv)
    reports, uncovered = build_reports(load_schema(args.schema), args.only_type)
    print_reports(reports, uncovered, verbose=args.verbose)
    if args.fail_on_missing and any(report.keys_in(MISSING) for report in reports):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
