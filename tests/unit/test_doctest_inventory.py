"""Every source module with ``>>>`` docstring examples is classified."""

from __future__ import annotations

import ast
import doctest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTED = ROOT / "tests" / "doctest_modules.txt"
UNVERIFIED = ROOT / "tests" / "doctest_unverified_modules.txt"


def _read_paths(path: Path) -> list[str]:
    """Read the module paths from an inventory file.

    Args:
        path: The inventory text file.

    Returns:
        The listed paths, without blank lines or comments.

    Example:
        >>> _read_paths(TESTED)[0].startswith("datawrapper/")
        True
    """
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]


def _modules_with_examples() -> set[str]:
    """Find every source module that has a ``>>>`` docstring example.

    Returns:
        Paths relative to the repository root.

    Example:
        >>> "datawrapper/chart_factory.py" in _modules_with_examples()
        True
    """
    parser = doctest.DocTestParser()
    found: set[str] = set()
    for path in (ROOT / "datawrapper").rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(
                node,
                (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
            ):
                continue
            docstring = ast.get_docstring(node)
            if docstring and parser.get_examples(docstring):
                found.add(path.relative_to(ROOT).as_posix())
                break
    return found


def test_listed_paths_exist_once() -> None:
    """Each listed path is a real file and appears only once."""
    for inventory in (TESTED, UNVERIFIED):
        paths = _read_paths(inventory)
        assert len(paths) == len(set(paths)), inventory.name
        for path in paths:
            assert (ROOT / path).is_file(), path


def test_every_example_module_is_in_exactly_one_list() -> None:
    """A module is either tested or listed as unverified, never both or neither."""
    tested = set(_read_paths(TESTED))
    unverified = set(_read_paths(UNVERIFIED))
    assert not tested & unverified
    assert _modules_with_examples() == tested | unverified
