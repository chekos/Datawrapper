"""Every public name a package exports has an entry in the API reference pages."""

import importlib
import re
from pathlib import Path

import pytest

API_DOCS = Path(__file__).parents[2] / "docs" / "user-guide" / "api"

PACKAGES = [
    "datawrapper",
    "datawrapper.charts",
    "datawrapper.charts.models",
    "datawrapper.charts.enums",
]

# Directives that document one name, such as ``.. autoclass:: BarChart`` or
# ``.. enum-table:: datawrapper.charts.enums.TextAlign``.
DIRECTIVE = re.compile(
    r"^\.\. (?:auto\w+|enum-table)::\s+(?:[\w.]*\.)?(\w+)\s*$", re.MULTILINE
)


def documented_names() -> set[str]:
    """Collect the names documented by directives in the API reference pages.

    Returns:
        The set of documented names, without module prefixes.

    Example:
        ``documented_names()`` contains ``"BarChart"``.
    """
    names: set[str] = set()
    for page in API_DOCS.rglob("*.rst"):
        names.update(DIRECTIVE.findall(page.read_text()))
    return names


@pytest.mark.parametrize("package", PACKAGES)
def test_every_exported_name_is_documented(package: str) -> None:
    """Each name in the package's ``__all__`` appears in docs/user-guide/api."""
    exported = set(importlib.import_module(package).__all__)

    assert sorted(exported - documented_names()) == []


def test_top_level_exports_match_the_charts_package() -> None:
    """``datawrapper`` exports everything ``datawrapper.charts`` does."""
    top = set(importlib.import_module("datawrapper").__all__)
    charts = set(importlib.import_module("datawrapper.charts").__all__)

    assert sorted(charts - top) == []
