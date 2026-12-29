"""Ask Datawrapper whether a setting changes the picture.

Give it a case file (see ``scripts/examples/live_cases_example.json``). It makes
one throwaway chart, draws the baseline, then for each named case saves those
settings and draws again. A case that gives the same picture as the baseline
has no visible effect.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_check_settings.py CASES.json
    uv run python scripts/live_check_settings.py CASES.json --budget 1

This needs a Datawrapper token and uses API credits (one chart). It never runs
in CI. See ``scripts/live_harness.py`` for the safety rules.

The case file is JSON with these keys:

``chart_type``
    A Datawrapper type, such as ``"column-chart"``.
``csv`` or ``csv_path``
    The data as text, or the path of a CSV file (relative to the case file).
``baseline``
    The starting ``visualize`` settings. It must give a value for every key that
    any case sets. Datawrapper merges saved settings, so the baseline is how the
    chart goes back to its starting picture between cases. For a setting whose
    value is an object, write every inner key a case uses into the baseline too.
``cases``
    A dict of case name to the ``visualize`` settings to save for that case.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live_harness


@dataclass
class CaseFile:
    """What a case file describes.

    Attributes:
        chart_type: The Datawrapper chart type.
        csv: The data as CSV text.
        baseline: The starting ``visualize`` settings.
        cases: Case name to the settings to save for that case.
    """

    chart_type: str
    csv: str
    baseline: dict[str, object] = field(default_factory=dict)
    cases: dict[str, dict[str, object]] = field(default_factory=dict)

    @property
    def keys(self) -> set[str]:
        """Every setting any case changes.

        Example:
            >>> CaseFile("x", "a", {"k": 1}, {"one": {"k": 2}}).keys
            {'k'}
        """
        return {key for settings in self.cases.values() for key in settings}


@dataclass
class Result:
    """The outcome of one case.

    Attributes:
        name: The case name.
        picture: The short fingerprint of its picture.
        verdict: ``"baseline"``, ``"SAME"`` or ``"CHANGES"``.
    """

    name: str
    picture: str
    verdict: str


def load_case_file(path: Path) -> CaseFile:
    """Read and check a case file before any credits are spent.

    Args:
        path: The JSON file.

    Returns:
        The checked case file.

    Raises:
        live_harness.LiveError: If the file is unreadable, incomplete, or the
            baseline lacks a key some case sets.

    Example:
        >>> import tempfile
        >>> p = Path(tempfile.mkdtemp()) / "c.json"
        >>> _ = p.write_text(
        ...     '{"chart_type": "column-chart", "csv": "a,b", "baseline": {"k": 1},'
        ...     ' "cases": {"one": {"k": 2}}}'
        ... )
        >>> load_case_file(p).cases
        {'one': {'k': 2}}
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise live_harness.LiveError(f"Could not read {path}: {exc}") from None
    if not isinstance(raw, dict) or not raw.get("chart_type"):
        raise live_harness.LiveError("The case file needs a 'chart_type'.")
    if "csv" in raw:
        csv = str(raw["csv"])
    elif "csv_path" in raw:
        csv_file = path.parent / str(raw["csv_path"])
        try:
            csv = csv_file.read_text()
        except OSError as exc:
            raise live_harness.LiveError(f"Could not read {csv_file}: {exc}") from None
    else:
        raise live_harness.LiveError("The case file needs 'csv' or 'csv_path'.")
    cases = raw.get("cases") or {}
    if not isinstance(cases, dict) or not cases:
        raise live_harness.LiveError(
            "The case file needs at least one entry in 'cases'."
        )
    spec = CaseFile(raw["chart_type"], csv, raw.get("baseline") or {}, cases)
    missing = sorted(spec.keys - set(spec.baseline))
    if missing:
        raise live_harness.LiveError(
            "The baseline must give a starting value for every key a case sets. "
            f"Missing: {', '.join(missing)}"
        )
    return spec


def run_cases(live: live_harness.LiveSession, spec: CaseFile) -> list[Result]:
    """Draw the baseline and every case on one chart.

    Args:
        live: An open session.
        spec: The checked case file.

    Returns:
        One result for the baseline, then one per case, in order.
    """
    chart_id = live.create_chart(spec.chart_type, spec.csv, label="settings check")
    live.set_visualize(chart_id, spec.baseline)
    base = live.render_hash(chart_id)
    results = [Result("baseline", base, "baseline")]
    for name, settings in spec.cases.items():
        live.reset_visualize(chart_id, spec.baseline, spec.keys)
        live.set_visualize(chart_id, settings)
        picture = live.render_hash(chart_id)
        results.append(Result(name, picture, "SAME" if picture == base else "CHANGES"))
    return results


def format_table(results: list[Result]) -> str:
    """Lay the results out as a plain table with a one-line summary.

    Args:
        results: The results from :func:`run_cases`.

    Returns:
        The table text.

    Example:
        >>> print(
        ...     format_table(
        ...         [
        ...             Result("baseline", "aaa", "baseline"),
        ...             Result("big", "bbb", "CHANGES"),
        ...         ]
        ...     )
        ... )
        case      hash  verdict
        baseline  aaa   baseline
        big       bbb   CHANGES
        1 case: 1 change the picture, 0 look the same.
    """
    width = max(len("case"), *(len(r.name) for r in results))
    hash_width = max(len("hash"), *(len(r.picture) for r in results))
    lines = [f"{'case':<{width}}  {'hash':<{hash_width}}  verdict"]
    lines += [
        f"{r.name:<{width}}  {r.picture:<{hash_width}}  {r.verdict}" for r in results
    ]
    tested = [r for r in results if r.verdict != "baseline"]
    changed = sum(1 for r in tested if r.verdict == "CHANGES")
    noun = "case" if len(tested) == 1 else "cases"
    lines.append(
        f"{len(tested)} {noun}: {changed} change the picture, {len(tested) - changed} look the same."
    )
    return "\n".join(lines)


def main(
    argv: list[str] | None = None, transport: live_harness.Transport | None = None
) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.
        transport: A replacement for the real web layer (used by tests).

    Returns:
        The exit code: 0 on success, 1 on an error, 2 without ``--yes`` or when
        out of credits.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("cases", type=Path, help="The JSON case file.")
    parser.add_argument(
        "--budget",
        type=int,
        default=1,
        help="How many charts this run may create (default 1, the most it needs).",
    )
    live_harness.add_yes_argument(parser)
    args = parser.parse_args(argv)
    if not live_harness.require_yes(
        args.yes,
        f"create up to {args.budget} throwaway chart(s), change their settings, "
        "draw them, then delete them",
    ):
        return 2
    try:
        spec = load_case_file(args.cases)
        with live_harness.LiveSession(
            budget=args.budget, transport=transport, confirmed=args.yes
        ) as live:
            results = run_cases(live, spec)
    except live_harness.LiveError as error:
        return live_harness.report_error(error)
    print(format_table(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
