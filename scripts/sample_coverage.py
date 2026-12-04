"""Report how much of what the real sample charts use each chart class models.

For each chart class, the report looks at every sample of that class and lists
the distinct settings (dotted paths under ``metadata.visualize`` and
``metadata.axes``). It then says how many of them the class understands, meaning
the class writes that same setting back out for at least one sample, and lists
the ones it does not.

Usage::

    uv run python scripts/sample_coverage.py
    uv run python scripts/sample_coverage.py --list   # also print the unmodelled settings

A setting counts once however many samples use it. Three kinds of reporting
noise are folded away so they do not look like gaps:

* List positions are folded together, so ``text-annotations[0].text`` and
  ``text-annotations[1].text`` are one setting, ``text-annotations[].text``.
* A setting stored as ``null`` carries no setting and is ignored, whether it is
  a leaf or a whole branch. Empty ``{}`` is ignored too.
* Maps keyed by the chart's own data (series names, column names, panel names)
  are folded to one ``*`` entry, so ``lines.Belgium`` and ``lines.Greece`` are one
  setting, ``lines.*``. The list is ``DYNAMIC_MAPS`` below, each with its reason.
* Two spellings of the same setting count once (``ALIASES`` below):
  ``independentYScales`` stored as a plain true/false counts as
  ``independentYScales.enabled``.

"Modelled" keeps one meaning: the class writes that setting back out for at least
one sample. The same folding is applied to what the class writes, so both sides
are counted the same way.
"""

from __future__ import annotations

import argparse
import contextlib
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
    build_chart,
    flatten,
    load_sample,
    sample_names,
)

# Sample folder name to chart class, read from the registry of chart classes.
CHART_CLASSES: dict[str, type[BaseChart]] = dict(SAMPLE_CLASSES)
COUNTED_PREFIXES = ("metadata.visualize.", "metadata.axes.")


V = "metadata.visualize."

# Maps whose keys are names from the chart's own data. Each key is a different
# series, column or panel, not a different setting, so the keys fold to ``*``.
DYNAMIC_MAPS: dict[str, str] = {
    V + "lines": "one entry per series name",
    V + "color-category.map": "one color per category value",
    V + "color-category.categoryLabels": "one label per category value",
    V + "color-key": "one legend entry per series name",
    V + "panels": "one entry per panel name",
    V + "symbol": "one symbol number per category value",
    V + "line-dashes": "one dash style per column name",
    V + "line-widths": "one line width per column name",
    V + "tooltip.legacy.fields": "one tooltip field per column name",
}

# Two spellings of one setting. Older charts store the plain true/false and
# keep the rounding choice in a second key; newer ones store an object.
ALIASES: dict[str, str] = {
    V + "independentYScales": V + "independentYScales.enabled",
    V + "independentYScalesRounded": V + "independentYScales.rounded",
}


def _merge(a: object, b: object) -> object:
    """Merge two values found under the same folded key.

    Args:
        a: The value already kept.
        b: The value to add.

    Returns:
        Dicts are merged key by key; otherwise the first value that is not None.

    Example:
        >>> _merge({"a": 1}, {"b": 2})
        {'a': 1, 'b': 2}
    """
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k, v in b.items():
            out[k] = _merge(out[k], v) if k in out else v
        return out
    return b if a is None else a


def fold_tree(node: object, path: str = "") -> object:
    """Drop empty settings and fold data-named maps to ``*``.

    Args:
        node: Nested dicts and lists, such as ``{"metadata": {...}}``.
        path: The dotted path of ``node`` (used while walking down).

    Returns:
        A copy with ``None`` values and empty dicts removed, and the children
        of every ``DYNAMIC_MAPS`` entry merged under a single ``*`` key.

    Example:
        >>> fold_tree(
        ...     {"metadata": {"visualize": {"lines": {"A": {"w": 1}, "B": None}}}}
        ... )
        {'metadata': {'visualize': {'lines': {'*': {'w': 1}}}}}
    """
    if isinstance(node, list):
        return [fold_tree(n, path) for n in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, object] = {}
    dynamic = path in DYNAMIC_MAPS
    for key, child in node.items():
        name = "*" if dynamic else str(key)
        folded = fold_tree(child, f"{path}.{name}" if path else name)
        if folded is None or folded == {}:
            continue
        out[name] = _merge(out[name], folded) if name in out else folded
    return out


def fold(path: str) -> str:
    """Fold list positions together and join alternate spellings.

    Args:
        path: A dotted path such as ``a.b[3].c``.

    Returns:
        The path with every ``[number]`` turned into ``[]``, and any
        ``ALIASES`` spelling replaced by its main one.

    Example:
        >>> fold("text-annotations[2].text")
        'text-annotations[].text'
        >>> fold("metadata.visualize.independentYScales")
        'metadata.visualize.independentYScales.enabled'
    """
    path = re.sub(r"\[\d+\]", "[]", path)
    return ALIASES.get(path, path)


def folded_paths(tree: dict[str, object]) -> set[str]:
    """List every counted setting in a chart, after all folding.

    Args:
        tree: A chart as ``{"metadata": {...}}``.

    Returns:
        The set of folded dotted paths that ``is_counted`` accepts.

    Example:
        >>> sorted(
        ...     folded_paths({"metadata": {"visualize": {"a": [{"b": 1}, {"b": 2}]}}})
        ... )
        ['metadata.visualize.a[].b']
    """
    return {fold(p) for p in flatten(fold_tree(tree)) if is_counted(p)}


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


def written_trees(chart_class: type[BaseChart], folder: str) -> list[dict[str, object]]:
    """Write every sample through the chart class and keep what it saves.

    Samples that cannot be built are skipped.

    Args:
        chart_class: The chart class.
        folder: Sample folder name under ``tests/samples``.

    Returns:
        One saved chart (as nested dicts) per sample that could be built.

    Example:
        >>> from datawrapper.charts import AreaChart
        >>> "metadata" in written_trees(AreaChart, "area")[0]
        True
    """
    trees = []
    for name in sample_names(folder):
        metadata, csv = load_sample(folder, name)
        with contextlib.suppress(Exception):
            trees.append(build_chart(chart_class, metadata, csv).serialize_model())
    return trees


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
        used |= folded_paths({"metadata": metadata["metadata"]})
    modeled: set[str] = set()
    for tree in written_trees(chart_class, folder):
        modeled |= folded_paths(tree)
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
