"""Report how much of what the real sample charts use each chart class models.

For each chart class, the report looks at every sample of that class and lists
the distinct settings (dotted paths under ``metadata.visualize`` and
``metadata.axes``). It then says how many of them the class understands, meaning
the class writes that same setting back out for at least one sample, and lists
the ones it does not.

Usage::

    uv run python scripts/sample_coverage.py
    uv run python scripts/sample_coverage.py --list   # also print the unmodelled settings

A setting counts once however many samples use it. List positions are folded
together, so ``text-annotations[0].text`` and ``text-annotations[1].text`` are
one setting, ``text-annotations[].text``.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datawrapper.charts.base import BaseChart  # noqa: E402
from tests.registry import SAMPLE_CLASSES  # noqa: E402
from tests.utils.roundtrip import (  # noqa: E402
    flatten,
    load_sample,
    modeled_paths,
    sample_names,
)

# Sample folder name to chart class, read from the registry of chart classes.
CHART_CLASSES: dict[str, type[BaseChart]] = dict(SAMPLE_CLASSES)
COUNTED_PREFIXES = ("metadata.visualize.", "metadata.axes.")


def fold(path: str) -> str:
    """Fold list positions together so repeated items count as one setting.

    Args:
        path: A dotted path such as ``a.b[3].c``.

    Returns:
        The path with every ``[number]`` turned into ``[]``.

    Example:
        >>> fold("text-annotations[2].text")
        'text-annotations[].text'
    """
    return re.sub(r"\[\d+\]", "[]", path)


def is_counted(path: str) -> bool:
    """Say whether a path is a chart setting this report counts.

    Args:
        path: A dotted path from a flattened chart.

    Returns:
        True for paths under ``metadata.visualize`` or ``metadata.axes``.

    Example:
        >>> (
        ...     is_counted("metadata.visualize.base-color"),
        ...     is_counted("metadata.describe.intro"),
        ... )
        (True, False)
    """
    return path.startswith(COUNTED_PREFIXES) or path == "metadata.axes"


@dataclass
class ClassCoverage:
    """Settings the samples of one chart class use, and which the class models.

    Attributes:
        folder: Sample folder name, such as ``"area"``.
        chart_class: The chart class that reads those samples.
        used: Every distinct setting found in the samples.
        modeled: The settings (among all the class writes) that the samples use.

    Example:
        >>> c = ClassCoverage("x", BaseChart, {"a", "b", "c"}, {"a", "b", "z"})
        >>> c.modeled_count, c.unmodeled
        (2, ['c'])
    """

    folder: str
    chart_class: type[BaseChart]
    used: set[str]
    modeled: set[str]

    @property
    def modeled_count(self) -> int:
        """How many used settings the class models."""
        return len(self.used & self.modeled)

    @property
    def unmodeled(self) -> list[str]:
        """The used settings the class does not model, sorted."""
        return sorted(self.used - self.modeled)

    @property
    def percent(self) -> float:
        """Share of used settings that are modelled, as a percentage."""
        return 100 * self.modeled_count / len(self.used) if self.used else 100.0


def coverage_for(folder: str, chart_class: type[BaseChart]) -> ClassCoverage:
    """Work out the coverage of one chart class.

    Args:
        folder: Sample folder name under ``tests/samples``.
        chart_class: The chart class that reads those samples.

    Returns:
        The coverage for that class.

    Example:
        >>> from datawrapper.charts import AreaChart
        >>> coverage_for("area", AreaChart).folder
        'area'
    """
    used: set[str] = set()
    for name in sample_names(folder):
        metadata, _ = load_sample(folder, name)
        used |= {
            fold(p)
            for p in flatten({"metadata": metadata["metadata"]})
            if is_counted(p)
        }
    modeled = {fold(p) for p in modeled_paths(chart_class, folder)}
    return ClassCoverage(folder, chart_class, used, modeled)


def all_coverage() -> list[ClassCoverage]:
    """Work out the coverage of every chart class that has samples.

    Returns:
        One entry per chart class, in folder order.

    Example:
        >>> [c.folder for c in all_coverage()][:2]
        ['area', 'arrow']
    """
    return [coverage_for(f, c) for f, c in sorted(CHART_CLASSES.items())]


def main(argv: list[str] | None = None) -> int:
    """Print the coverage report.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        Exit code 0.

    Example:
        >>> main([])  # doctest: +SKIP
        0
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--list", action="store_true", help="also list the unmodelled settings"
    )
    args = parser.parse_args(argv)
    print(f"{'class':<22}{'used':>6}{'modelled':>10}{'share':>8}{'unmodelled':>12}")
    results = all_coverage()
    for c in results:
        print(
            f"{c.chart_class.__name__:<22}{len(c.used):>6}{c.modeled_count:>10}"
            f"{c.percent:>7.1f}%{len(c.unmodeled):>12}"
        )
    if args.list:
        for c in results:
            print(f"\n{c.chart_class.__name__}: settings not modelled")
            for path in c.unmodeled:
                print(f"  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
