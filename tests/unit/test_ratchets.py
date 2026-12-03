"""Limits that may only go down.

Each test pins a number at today's value. Improving the code is always allowed
and never required: if a count drops, the test fails with a note asking you to
lower the pinned number so the gain is kept. If a count rises, the test fails
and the pull request has to explain why the limit must go up.

The ``Any`` count cannot be dodged with a type alias: a separate test fails if an
alias such as ``JsonObject = dict[str, Any]`` appears in ``datawrapper/charts``.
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

MAX_ANY_ANNOTATIONS = 39
"""``Any`` annotations in ``datawrapper/charts``, counted with the ``ast`` module.

Settings dictionaries are typed ``JsonObject`` (a dictionary of JSON values), not
``dict[str, Any]``. What is left takes values JSON cannot hold (numpy numbers,
dates), passes keywords straight through, or keeps a looser type so pydantic reads
the same input the same way. Each one has a comment saying why. It was 219 before
the shared settings code was typed.
"""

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


def find_any_aliases(source: str) -> list[str]:
    """Find type aliases that hide ``Any`` inside a subscript.

    ``JsonObject = dict[str, Any]`` would let every use of ``JsonObject`` skip the
    ``Any`` count above, so such an alias is not allowed. Looks at assignments,
    with or without ``TypeAlias``, and at ``type X = ...`` statements.

    Args:
        source: Python source text.

    Returns:
        The alias names, such as ``["JsonObject"]``.

    Example:
        >>> find_any_aliases("JsonObject = dict[str, Any]")
        ['JsonObject']
        >>> find_any_aliases(
        ...     "Rows: TypeAlias = typing.List[typing.Dict[str, typing.Any]]"
        ... )
        ['Rows']
        >>> find_any_aliases("JsonObject = dict[str, JsonValue]")
        []
        >>> find_any_aliases("x: dict[str, Any] = {}")
        []
    """
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        name: str | None = None
        value: ast.expr | None = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            name = target.id if isinstance(target, ast.Name) else None
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            annotation = ast.unparse(node.annotation)
            if annotation.split(".")[-1] == "TypeAlias":
                name = node.target.id
                value = node.value
        elif node.__class__.__name__ == "TypeAlias":  # ``type X = ...``, Python 3.12
            name = getattr(getattr(node, "name", None), "id", None)
            value = getattr(node, "value", None)
        if name is None or not isinstance(value, ast.Subscript):
            continue
        if any(
            (isinstance(part, ast.Name) and part.id == "Any")
            or (isinstance(part, ast.Attribute) and part.attr == "Any")
            for part in ast.walk(value)
        ):
            found.append(name)
    return found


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


def test_finder_sees_aliases_that_hide_any() -> None:
    """The alias finder flags the forms that would hide ``Any`` from the count."""
    source = (
        "from typing import Any, Dict, TypeAlias\n"
        "A = dict[str, Any]\n"
        "B = Dict[str, Any]\n"
        "C: TypeAlias = list[dict[str, Any]]\n"
        "D = dict[str, JsonValue]\n"
        "E = Any\n"
        "F: dict[str, Any] = {}\n"
    )
    assert find_any_aliases(source) == ["A", "B", "C"]


def test_no_type_alias_hides_any() -> None:
    """No alias in the chart classes is ``dict[str, Any]`` (or similar).

    The count above only sees the name ``Any`` where it is written. An alias such
    as ``JsonObject = dict[str, Any]`` would hide every use of itself from the
    count, so use ``JsonObject`` from ``datawrapper.charts.models.settings``
    (a dictionary of JSON values) instead.
    """
    hidden = {
        path.relative_to(CHARTS_DIR).as_posix(): aliases
        for path in sorted(CHARTS_DIR.rglob("*.py"))
        if (aliases := find_any_aliases(path.read_text(encoding="utf-8")))
    }
    assert hidden == {}, (
        f"These aliases hide Any from the ratchet: {hidden}. Use JsonObject from "
        "datawrapper.charts.models.settings, or a precise type."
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
