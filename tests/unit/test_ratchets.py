"""Limits that may only go down.

Each test pins a number at today's value. Improving the code is always allowed
and never required: if a count drops, the test fails with a note asking you to
lower the pinned number so the gain is kept. If a count rises, the test fails
and the pull request has to explain why the limit must go up.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.integration import test_roundtrip_samples as samples
from tests.unit import test_chart_class_contract as contract

CHARTS_DIR = Path(__file__).parents[2] / "datawrapper" / "charts"

MAX_KNOWN_CHANGES = 7
"""Accepted differences listed in ``KNOWN_CHANGES`` in test_roundtrip_samples.py."""

MAX_KNOWN_DROPPED = 1
"""Accepted differences listed in ``KNOWN_DROPPED`` in test_roundtrip_samples.py."""

MAX_KNOWN_INVENTED = 39
"""Accepted differences listed in ``KNOWN_INVENTED`` in test_roundtrip_samples.py."""

MAX_ANY_ANNOTATIONS = 138
"""``Any`` annotations in ``datawrapper/charts``, counted with the ``ast`` module."""

MAX_GRANDFATHERED = {
    "sample counts": 2,
    "missing CSV files": 1,
    "placeholder tables": 1,
    "docs sections": 0,
    "type-checking": 0,
}
"""Entries in each grandfather table in tests/unit/test_chart_class_contract.py."""


def _lower_or_explain(name: str, actual: int, limit: int, where: str) -> str:
    """Build the message for a ratchet that no longer matches.

    Args:
        name: What is being counted.
        actual: The count found today.
        limit: The pinned number.
        where: Where the pinned number lives.

    Returns:
        A plain message telling the reader what to do.

    Example:
        >>> "lower" in _lower_or_explain("things", 2, 3, "a file")
        True
    """
    if actual < limit:
        return (
            f"{name} dropped from {limit} to {actual}. Nice. Lower the pinned "
            f"number to {actual} in {where} so it cannot creep back up."
        )
    return (
        f"{name} rose from {limit} to {actual}. Fix the cause if you can. If you "
        f"must raise the limit in {where}, explain why in the pull request."
    )


def count_any_annotations(source: str) -> int:
    """Count the ``Any`` type annotations in Python source code.

    Counts the name ``Any`` (or ``typing.Any``) wherever it appears inside a
    parameter, return or variable annotation, including inside ``dict[str, Any]``.
    Import lines and other uses are not counted.

    Args:
        source: Python source text.

    Returns:
        The number of ``Any`` annotations.

    Example:
        >>> count_any_annotations("def f(a: Any) -> dict[str, Any]: ...")
        2
        >>> count_any_annotations("from typing import Any")
        0
    """
    annotations: list[ast.expr] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.arg) and node.annotation:
            annotations.append(node.annotation)
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.returns:
            annotations.append(node.returns)
        elif isinstance(node, ast.AnnAssign):
            annotations.append(node.annotation)
    total = 0
    for annotation in annotations:
        for part in ast.walk(annotation):
            if (isinstance(part, ast.Name) and part.id == "Any") or (
                isinstance(part, ast.Attribute) and part.attr == "Any"
            ):
                total += 1
    return total


def test_counter_counts_what_it_says() -> None:
    """The counter finds every annotation form and ignores imports."""
    source = (
        "from typing import Any\n"
        "import typing\n"
        "x: Any = 1\n"
        "y: list[typing.Any] = []\n"
        "def f(a: Any, *, b: int | Any = 0, **kw: Any) -> dict[str, Any]: ...\n"
        "async def g() -> Any: ...\n"
        "z = Any\n"
    )
    assert count_any_annotations(source) == 7


@pytest.mark.parametrize(
    ("name", "table", "limit"),
    [
        ("KNOWN_CHANGES", samples.KNOWN_CHANGES, MAX_KNOWN_CHANGES),
        ("KNOWN_DROPPED", samples.KNOWN_DROPPED, MAX_KNOWN_DROPPED),
        ("KNOWN_INVENTED", samples.KNOWN_INVENTED, MAX_KNOWN_INVENTED),
    ],
)
def test_known_round_trip_differences_only_go_down(
    name: str, table: dict, limit: int
) -> None:
    """The accepted round-trip differences never grow."""
    assert len(table) == limit, _lower_or_explain(
        f"The number of {name} entries",
        len(table),
        limit,
        "tests/unit/test_ratchets.py",
    )


def test_any_annotations_only_go_down() -> None:
    """The ``Any`` annotations in the chart classes never grow."""
    total = sum(
        count_any_annotations(path.read_text(encoding="utf-8"))
        for path in sorted(CHARTS_DIR.rglob("*.py"))
    )
    assert total == MAX_ANY_ANNOTATIONS, _lower_or_explain(
        "The number of Any annotations in datawrapper/charts",
        total,
        MAX_ANY_ANNOTATIONS,
        "tests/unit/test_ratchets.py",
    )


@pytest.mark.parametrize("name", list(MAX_GRANDFATHERED))
def test_grandfathered_gaps_only_go_down(name: str) -> None:
    """The lists of old chart-class gaps never grow."""
    actual = len(contract.ALL_GRANDFATHERED[name])
    limit = MAX_GRANDFATHERED[name]
    assert actual == limit, _lower_or_explain(
        f"The number of grandfathered {name} entries",
        actual,
        limit,
        "tests/unit/test_ratchets.py",
    )


def test_every_grandfather_table_has_a_limit() -> None:
    """A new grandfather table cannot skip the ratchet."""
    assert set(contract.ALL_GRANDFATHERED) == set(MAX_GRANDFATHERED)
