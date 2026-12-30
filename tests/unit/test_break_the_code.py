"""Offline tests for scripts/break_the_code.py."""

import doctest
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parent.parent.parent / "scripts"
spec = importlib.util.spec_from_file_location(
    "break_the_code", SCRIPTS / "break_the_code.py"
)
tool = importlib.util.module_from_spec(spec)
sys.modules["break_the_code"] = tool
spec.loader.exec_module(tool)

CODE = b"""LIMIT = 5


def grade(score):
    return "pass" if score >= 3 else "fail"
"""


@pytest.fixture
def repository(tmp_path, monkeypatch):
    """A tiny repository with one function and two tests of it."""
    root = tmp_path / "root"
    (root / "datawrapper").mkdir(parents=True)
    (root / "datawrapper" / "__init__.py").write_text("")
    (root / "datawrapper" / "grade.py").write_bytes(CODE)
    (root / "tests").mkdir()
    (root / "tests" / "test_grade.py").write_text(
        "from datawrapper.grade import grade\n\n\n"
        "def test_pass():\n    assert grade(9) == 'pass'\n\n\n"
        "def test_fail():\n    assert grade(1) == 'fail'\n"
    )
    (root / ".env").write_text("SECRET=1")
    (root / ".gitignore").write_text(".env\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)  # noqa: S607
    monkeypatch.setattr(tool, "ROOT", root)
    return root


def test_docstring_examples():
    assert doctest.testmod(tool).failed == 0


def test_every_break_changes_the_code_and_still_reads_as_python():
    code = "def f(é, b):\n    return é['ü'] if b is not None and é not in (1, True) else {'k': 0}\n"
    source = code.encode()
    breaks = list(tool.BreakFinder(Path("a.py"), source).breaks())
    broken = [change.apply(source) for change in breaks]
    assert len(set(broken)) == len(breaks) == 8
    for text in broken:
        assert text != source
        compile(text, "a.py", "exec")


def test_code_outside_functions_is_left_alone():
    breaks = tool.BreakFinder(Path("a.py"), CODE).breaks()
    assert [change.after for change in breaks] == ["(score > 3)", "4"]


def test_a_copy_leaves_out_ignored_files(repository, tmp_path):
    copy = tool.Copy(tmp_path / "copy")
    assert (copy.folder / "datawrapper" / "grade.py").read_bytes() == CODE
    assert not (copy.folder / ".env").exists()


def test_it_reports_only_what_the_tests_missed(repository, capsys):
    # 9 and 1 are both far from the limit of 3, so neither test notices a small move.
    # Putting a test on the limit itself makes both breaks fail.
    file = "datawrapper/grade.py"
    assert tool.main([str(repository / file), "--workers", "2"]) == 0
    printed = capsys.readouterr().out
    assert f"{file}:5  score >= 3  ->  (score > 3)  (2 tests ran and passed)" in printed
    assert "The tests noticed 0 of 2 breaks." in printed

    with (repository / "tests" / "test_grade.py").open("a") as tests:
        tests.write("\n\ndef test_limit():\n    assert grade(3) == 'pass'\n")
    tool.main([str(repository / file), "--workers", "2"])
    assert "The tests noticed 2 of 2 breaks." in capsys.readouterr().out
    assert (repository / file).read_bytes() == CODE


def test_a_break_never_runs_as_the_one_before(repository, tmp_path):
    """Breaks of the same size, tried in the same second, are kept apart."""
    copy = tool.Copy(tmp_path / "copy")
    file = Path("datawrapper/grade.py")
    tests = ["tests/test_grade.py::test_pass"]
    at = CODE.index(b"pass"), CODE.index(b"pass") + 4
    limit = CODE.index(b"3")
    seen_by_the_test = tool.Break(file, 5, *at, "pass", "fine")
    not_seen = tool.Break(file, 5, limit, limit + 1, "3", "4")
    noticed = [
        copy.try_break(change, tests).noticed
        for change in (seen_by_the_test, not_seen) * 3
    ]
    assert noticed == [True, False] * 3


def test_it_stops_when_the_tests_already_fail(repository):
    (repository / "tests" / "test_grade.py").write_text(
        "def test_bad():\n    assert 0\n"
    )
    with pytest.raises(SystemExit, match="The tests must pass first"):
        tool.main([str(repository / "datawrapper" / "grade.py")])
