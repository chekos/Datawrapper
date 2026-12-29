"""Show which Datawrapper chart types have no class yet, and how close each is to one we have.

Works offline. It reads the saved copy of Datawrapper's own default settings
(``tests/fixtures/datawrapper_default_settings.json``) and the list of chart
classes (``datawrapper.charts.registry``). For every chart type without a class
it names the closest class and says how many default settings they share and how
many are new.

"Share" is the number of settings in common divided by the number in either
(the Jaccard score). Settings are the top-level keys of a type's default
settings.

Usage::

    uv run python scripts/compare_chart_types.py
    uv run python scripts/compare_chart_types.py --type d3-bars-grouped
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datawrapper.charts.registry import CHART_CLASSES  # noqa: E402

SNAPSHOT = ROOT / "tests" / "fixtures" / "datawrapper_default_settings.json"


@dataclass(frozen=True)
class Comparison:
    """How one chart type compares with one chart class.

    Attributes:
        chart_type: The Datawrapper type without a class, such as ``"d3-dot-plot"``.
        closest_type: The Datawrapper type of the closest class.
        closest_class: The name of the closest class, such as ``"ArrowChart"``.
        shared: Settings both have.
        new: Settings the type has that the class lacks.
        missing: Settings the class has that the type lacks.

    Example:
        >>> c = Comparison("a", "b", "B", {"x", "y"}, {"z"}, set())
        >>> c.overlap, c.new_count
        (0.6666666666666666, 1)
    """

    chart_type: str
    closest_type: str
    closest_class: str
    shared: frozenset[str] | set[str]
    new: frozenset[str] | set[str]
    missing: frozenset[str] | set[str]

    @property
    def overlap(self) -> float:
        """The share of settings in common, from 0 to 1."""
        total = len(self.shared) + len(self.new) + len(self.missing)
        return len(self.shared) / total if total else 0.0

    @property
    def new_count(self) -> int:
        """How many settings are new."""
        return len(self.new)


def load_defaults(path: Path = SNAPSHOT) -> dict[str, set[str]]:
    """Read the saved default settings of every Datawrapper chart type.

    Args:
        path: The snapshot file.

    Returns:
        A map from chart type to the names of its default settings.

    Example:
        >>> defaults = load_defaults()
        >>> "d3-bars" in defaults and len(defaults) == 27
        True
    """
    types = json.loads(path.read_text(encoding="utf-8"))["types"]
    return {name: set(body["defaultMetadata"]) for name, body in types.items()}


def compare(
    chart_type: str,
    defaults: dict[str, set[str]],
    have: dict[str, str],
) -> Comparison:
    """Find the closest existing class for one chart type.

    Args:
        chart_type: A Datawrapper chart type to look at.
        defaults: Default settings per type, from ``load_defaults``.
        have: Chart types that have a class, mapped to the class name.

    Returns:
        The comparison with the closest class. Ties go to the type that sorts first.

    Raises:
        ValueError: If ``have`` is empty.

    Example:
        >>> d = {"a": {"x", "y"}, "b": {"x", "z"}, "c": {"q"}}
        >>> compare("a", d, {"b": "B", "c": "C"}).closest_class
        'B'
    """
    keys = defaults[chart_type]
    best: Comparison | None = None
    for other in sorted(have):
        if other not in defaults:
            # A class for a type missing from the saved definitions has nothing to
            # compare with.
            continue
        theirs = defaults[other]
        candidate = Comparison(
            chart_type,
            other,
            have[other],
            keys & theirs,
            keys - theirs,
            theirs - keys,
        )
        if best is None or candidate.overlap > best.overlap:
            best = candidate
    if best is None:
        raise ValueError("No chart classes to compare with.")
    return best


def uncovered(defaults: dict[str, set[str]], have: dict[str, str]) -> list[Comparison]:
    """Compare every chart type that has no class, closest first.

    Args:
        defaults: Default settings per type, from ``load_defaults``.
        have: Chart types that have a class, mapped to the class name.

    Returns:
        One comparison per type without a class, highest overlap first.

    Example:
        >>> d = {"a": {"x"}, "b": {"x"}, "c": {"y"}}
        >>> [c.chart_type for c in uncovered(d, {"a": "A"})]
        ['b', 'c']
    """
    rows = [compare(t, defaults, have) for t in sorted(defaults) if t not in have]
    return sorted(rows, key=lambda c: (-c.overlap, c.chart_type))


def registered() -> dict[str, str]:
    """List the chart types that have a class.

    Returns:
        A map from chart type to class name.

    Example:
        >>> registered()["d3-bars"]
        'BarChart'
    """
    return {t: c.__name__ for t, c in CHART_CLASSES.items()}


def format_table(rows: list[Comparison]) -> str:
    """Write the summary table.

    Args:
        rows: Comparisons from ``uncovered``.

    Returns:
        The table as text, one line per chart type.

    Example:
        >>> c = Comparison("a", "b", "B", {"x"}, {"y"}, set())
        >>> print(format_table([c]).splitlines()[1])
        a                         B                          50%    1
    """
    lines = [f"{'type':<26}{'closest class':<22}{'overlap':>8}{'new':>5}"]
    for c in rows:
        lines.append(
            f"{c.chart_type:<26}{c.closest_class:<22}{c.overlap:>8.0%}{c.new_count:>5}"
        )
    return "\n".join(lines)


def format_detail(c: Comparison) -> str:
    """Write the full comparison for one chart type.

    Args:
        c: The comparison to show.

    Returns:
        Text listing shared, new and missing settings.

    Example:
        >>> c = Comparison("a", "b", "B", {"x"}, {"y"}, {"z"})
        >>> print(format_detail(c).splitlines()[0])
        a is closest to B (b): 33% in common
    """
    lines = [
        f"{c.chart_type} is closest to {c.closest_class} ({c.closest_type}): {c.overlap:.0%} in common"
    ]
    for title, names in (
        (f"Shared ({len(c.shared)})", c.shared),
        (
            f"New: {c.chart_type} has them, {c.closest_class} does not ({len(c.new)})",
            c.new,
        ),
        (
            f"Missing: {c.closest_class} has them, {c.chart_type} does not ({len(c.missing)})",
            c.missing,
        ),
    ):
        lines.append(f"\n{title}")
        lines.extend(f"  {name}" for name in sorted(names))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Print the comparison.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        0 on success, 2 if ``--type`` is not a known chart type.

    Example:
        >>> main(["--type", "d3-bars-grouped"])  # doctest: +SKIP
        0
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--type", dest="chart_type", help="show one type in detail")
    args = parser.parse_args(argv)
    defaults = load_defaults()
    have = registered()
    if args.chart_type:
        if args.chart_type not in defaults:
            print(f"Unknown chart type: {args.chart_type}", file=sys.stderr)
            return 2
        if args.chart_type in have:
            print(f"{args.chart_type} already has a class: {have[args.chart_type]}")
            return 0
        print(format_detail(compare(args.chart_type, defaults, have)))
        return 0
    print(format_table(uncovered(defaults, have)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
