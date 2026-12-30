"""Check that the repository's ty rules still catch mistakes.

Each test writes a tiny program into a temporary project that uses a copy of
this repository's real ``pyproject.toml``, then runs ``ty`` on it. The programs
are only checked, never run. The tests skip when ``ty`` is not installed.
"""

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.registry import CLASS_NAMES

ROOT = Path(__file__).parents[2]
TY = shutil.which("ty")

pytestmark = [
    pytest.mark.type_checking,
    pytest.mark.skipif(TY is None, reason="ty is not installed (dev group)"),
]

# One program per rule that must be reported, and one that must pass.
INVALID = {
    "invalid-argument-type": "def accept(value: int) -> None: pass\naccept('wrong')\n",
    "invalid-explicit-return": "def answer() -> int: return 'wrong'\n",
    "invalid-typed-dict-key": (
        "from typing import TypedDict\n"
        "class Record(TypedDict):\n    count: int\n"
        "record: Record = {'count': 1}\nrecord['missing']\n"
    ),
    "invalid-assignment": "count: int = 'wrong'\n",
    "incompatible-method-override": (
        "class Parent:\n    def accept(self, value: int) -> None: pass\n"
        "class Child(Parent):\n    def accept(self, value: str) -> None: pass\n"
    ),
    "missing-attribute": "'text'.missing_attribute\n",
    "possibly-missing-attribute": (
        "enabled = bool(input())\n"
        "class Record:\n    if enabled: count = 1\n"
        "Record.count\n"
    ),
    "missing-type-argument": "names: list = []\n",
    "no-matching-overload": (
        "from typing import overload\n"
        "@overload\ndef accept(value: int) -> int: ...\n"
        "@overload\ndef accept(value: str) -> str: ...\n"
        "def accept(value: int | str) -> int | str: return value\n"
        "accept(1.5)\n"
    ),
    "unsound-return": (
        "from typing import Any\n"
        "def untyped() -> Any: return 'text'\n"
        "def answer() -> int:\n    return untyped()\n"
    ),
    "unsound-assignment": (
        "from typing import Any\n"
        "def untyped() -> Any: return 'text'\n"
        "count: int = untyped()\n"
    ),
    "unsound-yield": (
        "from collections.abc import Iterator\n"
        "from typing import Any\n"
        "def untyped() -> Any: return 'text'\n"
        "def counts() -> Iterator[int]:\n    yield untyped()\n"
    ),
    "redundant-condition-strict": (
        "def accept(value: int) -> None:\n    if isinstance(value, int): print(value)\n"
    ),
    "possibly-unresolved-reference": (
        "if bool(input()):\n    value = 1\nprint(value)\n"
    ),
    "unused-ignore-comment": "count: int = 1  # ty: ignore[invalid-assignment]\n",
    "truthiness-test-of-none-union": (
        "def accept(value: int | None) -> None:\n    if value: print(value)\n"
    ),
}

VALID = {
    "invalid-argument-type": "def accept(value: int) -> None: pass\naccept(1)\n",
    "invalid-explicit-return": "def answer() -> int: return 1\n",
    "invalid-typed-dict-key": (
        "from typing import TypedDict\n"
        "class Record(TypedDict):\n    count: int\n"
        "record: Record = {'count': 1}\nrecord['count']\n"
    ),
    "invalid-assignment": "count: int = 1\n",
    "incompatible-method-override": (
        "class Parent:\n    def accept(self, value: int) -> None: pass\n"
        "class Child(Parent):\n    def accept(self, value: int) -> None: pass\n"
    ),
    "missing-attribute": "'text'.upper()\n",
    "possibly-missing-attribute": ("class Record:\n    count = 1\nRecord.count\n"),
    "missing-type-argument": "names: list[str] = []\n",
    "no-matching-overload": (
        "from typing import overload\n"
        "@overload\ndef accept(value: int) -> int: ...\n"
        "@overload\ndef accept(value: str) -> str: ...\n"
        "def accept(value: int | str) -> int | str: return value\n"
        "accept(1)\n"
    ),
    "unsound-return": (
        "def untyped() -> int: return 1\ndef answer() -> int:\n    return untyped()\n"
    ),
    "unsound-assignment": ("def untyped() -> int: return 1\ncount: int = untyped()\n"),
    "unsound-yield": (
        "from collections.abc import Iterator\n"
        "def counts() -> Iterator[int]:\n    yield 1\n"
    ),
    "redundant-condition-strict": (
        "def accept(value: int | str) -> None:\n"
        "    if isinstance(value, int): print(value)\n"
    ),
    "possibly-unresolved-reference": (
        "if bool(input()):\n    value = 1\nelse:\n    value = 2\nprint(value)\n"
    ),
    "unused-ignore-comment": (
        "count: int = 'wrong'  # ty: ignore[invalid-assignment]\n"
    ),
    "truthiness-test-of-none-union": (
        "def accept(value: int | None) -> None:\n"
        "    if value is not None: print(value)\n"
    ),
}


def run_ty(
    tmp_path: Path, source: str, *, use_package: bool = False
) -> subprocess.CompletedProcess[str]:
    """Run ty on one program using this repository's real configuration.

    Args:
        tmp_path: Empty temporary directory that becomes the test project.
        source: Python program to check.
        use_package: If True, let the program import this checkout's
            ``datawrapper`` package and the current Python environment.

    Returns:
        The finished ty process, with its exit code and captured output.

    Examples:
        ``run_ty(tmp_path, "count: int = 1")`` exits with code 0.
    """
    config = (ROOT / "pyproject.toml").read_text()
    # The configuration checks ``datawrapper/`` and ``scripts/``. A program
    # that imports the real package lives in another folder so it cannot
    # shadow it, and the copied configuration is pointed at that folder.
    folder = "consumer" if use_package else "datawrapper"
    if use_package:
        config = config.replace(
            'include = ["datawrapper", "scripts"]', 'include = ["consumer"]'
        )
        assert 'include = ["consumer"]' in config
    (tmp_path / "pyproject.toml").write_text(config)
    (tmp_path / folder).mkdir()
    (tmp_path / folder / "sample.py").write_text(source)
    command = [
        str(TY),
        "check",
        "--project",
        str(tmp_path),
        "--output-format",
        "concise",
    ]
    if use_package:
        command += ["--python", sys.executable, "--extra-search-path", str(ROOT)]
    return subprocess.run(  # noqa: S603
        command, capture_output=True, text=True, check=False, timeout=120
    )


def output_of(result: subprocess.CompletedProcess[str]) -> str:
    """Join the standard output and error of a finished process.

    Args:
        result: Finished process.

    Returns:
        Combined text.

    Examples:
        ``output_of(result)`` returns the ty report as one string.
    """
    return result.stdout + result.stderr


def test_configured_rules_are_the_ones_covered() -> None:
    """Fail when a rule is added to or removed from pyproject.toml untested."""
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    configured = set(config["tool"]["ty"]["rules"])
    assert configured == set(INVALID) == set(VALID)


@pytest.mark.parametrize("rule", sorted(INVALID))
def test_invalid_program_is_reported(tmp_path: Path, rule: str) -> None:
    """Report each configured rule on a program that breaks it.

    Args:
        tmp_path: Temporary project directory.
        rule: Name of the ty rule that must fire.

    Returns:
        None.

    Examples:
        Assigning a string to an ``int`` variable is reported as
        ``invalid-assignment``.
    """
    result = run_ty(tmp_path, INVALID[rule])
    text = output_of(result)
    assert f"[{rule}]" in text, text
    if rule == "possibly-unresolved-reference":
        # Configured as a warning, not an error.
        assert f"warning[{rule}]" in text, text
    else:
        assert f"error[{rule}]" in text, text
        assert result.returncode == 1, text


@pytest.mark.parametrize("rule", sorted(VALID))
def test_valid_program_passes(tmp_path: Path, rule: str) -> None:
    """Accept a correct program for each configured rule.

    Args:
        tmp_path: Temporary project directory.
        rule: Name of the ty rule whose valid example is checked.

    Returns:
        None.

    Examples:
        Assigning an integer to an ``int`` variable passes.
    """
    result = run_ty(tmp_path, VALID[rule])
    text = output_of(result)
    assert result.returncode == 0, text
    assert f"[{rule}]" not in text, text


def test_public_api_accepts_correct_arguments(tmp_path: Path) -> None:
    """Accept correct use of the public chart API.

    Args:
        tmp_path: Temporary project directory.

    Returns:
        None.

    Examples:
        ``BarChart(title="x").export_png(width=600)`` returns ``bytes``.
    """
    result = run_ty(
        tmp_path,
        "import datawrapper as dw\n"
        "chart = dw.BarChart(title='Example')\n"
        "data: bytes = chart.export_png(width=600, zoom=2, theme='x')\n",
        use_package=True,
    )
    assert result.returncode == 0, output_of(result)


@pytest.mark.parametrize(
    "call",
    [
        "chart.export_png(width='wide')",
        "chart.export_png(unit='furlong')",
        "chart.export_png(600)",
        "chart.export_png(nonexistent=True)",
    ],
)
def test_public_api_rejects_wrong_arguments(tmp_path: Path, call: str) -> None:
    """Reject wrong argument types in calls to the public chart API.

    Args:
        tmp_path: Temporary project directory.
        call: Call expression containing a mistake.

    Returns:
        None.

    Examples:
        ``chart.export_png(width='wide')`` is an ``invalid-argument-type``.
    """
    result = run_ty(
        tmp_path,
        f"import datawrapper as dw\nchart = dw.BarChart(title='Example')\n{call}\n",
        use_package=True,
    )
    text = output_of(result)
    assert result.returncode == 1, text
    assert "error[" in text, text


def test_public_api_rejects_wrong_constructor_argument(tmp_path: Path) -> None:
    """Reject a wrong type passed when constructing a chart.

    Args:
        tmp_path: Temporary project directory.

    Returns:
        None.

    Examples:
        ``BarChart(title=5)`` is reported.
    """
    result = run_ty(
        tmp_path,
        "import datawrapper as dw\ndw.BarChart(title=5)\n",
        use_package=True,
    )
    text = output_of(result)
    assert result.returncode == 1, text
    assert "error[" in text, text


CHART_CLASSES = CLASS_NAMES


@pytest.mark.parametrize("name", CHART_CLASSES)
def test_every_chart_class_keeps_its_own_type(tmp_path: Path, name: str) -> None:
    """Check that every chart class returns itself from its fetch and save methods.

    Args:
        tmp_path: Temporary project directory.
        name: Name of the chart class in ``datawrapper``.

    Returns:
        None.

    Examples:
        ``ColumnChart.get("abc12")`` is a ``ColumnChart``, and so is
        ``ColumnChart().create().update().publish()``.
    """
    result = run_ty(
        tmp_path,
        "from collections.abc import Mapping\n"
        "import datawrapper as dw\n"
        f"chart: dw.{name} = dw.{name}.get('abc12')\n"
        f"created: dw.{name} = chart.create()\n"
        f"updated: dw.{name} = chart.update()\n"
        f"published: dw.{name} = chart.publish()\n"
        f"copied: dw.{name} = chart.duplicate()\n"
        f"forked: dw.{name} = chart.fork()\n"
        "data: bytes = chart.export_svg(logo='off')\n"
        "settings: Mapping[str, object] = chart.serialize_model()\n"
        f"parsed: dict[str, object] = dw.{name}.deserialize_model({{'type': 'x'}})\n",
        use_package=True,
    )
    assert result.returncode == 0, output_of(result)


def test_get_chart_returns_a_base_chart(tmp_path: Path) -> None:
    """Check that ``get_chart`` is typed as a ``BaseChart``.

    The class is only known once the chart type has been read from Datawrapper,
    so the most precise honest type is the shared base class.

    Args:
        tmp_path: Temporary project directory.

    Returns:
        None.

    Examples:
        ``get_chart("abc12")`` is a ``BaseChart``.
    """
    result = run_ty(
        tmp_path,
        "import datawrapper as dw\nchart: dw.BaseChart = dw.get_chart('abc12')\n",
        use_package=True,
    )
    assert result.returncode == 0, output_of(result)

    # It must not claim a more specific class than it can know.
    second = tmp_path / "second"
    second.mkdir()
    result = run_ty(
        second,
        "import datawrapper as dw\nchart: dw.BarChart = dw.get_chart('abc12')\n",
        use_package=True,
    )
    assert result.returncode == 1, output_of(result)


@pytest.mark.parametrize(
    "call",
    [
        "dw.BarChart.deserialize_model('not a dict')",
        "dw.BarChart.deserialize_model()",
        "dw.ColumnChart.get(5)",
        "dw.BarChart(title='x').export_png(logo='bogus')",
        "dw.BarChart(title='x').export_pdf(mode='gray')",
        "dw.BarChart(title='x').export_svg(unit='furlong')",
    ],
)
def test_more_wrong_public_calls_are_reported(tmp_path: Path, call: str) -> None:
    """Reject wrong arguments to ``deserialize_model``, ``get`` and exports.

    Args:
        tmp_path: Temporary project directory.
        call: Call expression containing a mistake.

    Returns:
        None.

    Examples:
        ``dw.BarChart.deserialize_model('not a dict')`` is an
        ``invalid-argument-type``.
    """
    result = run_ty(tmp_path, f"import datawrapper as dw\n{call}\n", use_package=True)
    text = output_of(result)
    assert result.returncode == 1, text
    assert "error[" in text, text
