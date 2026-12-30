"""Check that the tests notice when the code is broken.

Coverage shows that a line ran during the tests, not that a test would fail if the line
were wrong. This makes one small break at a time, such as ``<`` instead of ``<=``, and
runs the tests that reach that line. A break that no test notices points at a missing
test, or at code that makes no difference.

Usage::

    make break-the-code FILES=datawrapper/charts/checks.py
    uv run python scripts/break_the_code.py datawrapper/charts/serializers --limit 50
    uv run python scripts/break_the_code.py datawrapper/charts --limit 300 --seed 2

It works in temporary copies of the repository, so your files are never changed. It first
runs all the tests and docstring examples once, to learn which of them reach which line
and to be sure that they pass. That takes about a minute, and 100 breaks take another one
or two. It is not part of ``make check`` or of GitHub's checks.

Not every break that goes unnoticed needs a test. Some change nothing that a user could
see. Read the line and decide.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from queue import SimpleQueue

ROOT = Path(__file__).resolve().parent.parent

#: Each comparison, with the one that replaces it
OPPOSITES: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,  # codespell:ignore
    ast.NotIn: ast.In,  # codespell:ignore
}


@dataclass(frozen=True)
class Break:
    """One small change that makes the code wrong.

    Attributes:
        file: The file, seen from the top of the repository.
        line: The line, counted from 1.
        start: Where the changed text starts, in bytes from the start of the file.
        end: Where it ends.
        before: The text that is there.
        after: The text that replaces it.

    Examples:
        >>> print(Break(Path("a.py"), 3, 20, 25, "x < 1", "x <= 1"))
        a.py:3  x < 1  ->  x <= 1
    """

    file: Path
    line: int
    start: int
    end: int
    before: str
    after: str

    def __str__(self) -> str:
        """Write the break on one line.

        Returns:
            Where it is and what changes.

        Examples:
            >>> str(Break(Path("a.py"), 1, 0, 4, "True", "False"))
            'a.py:1  True  ->  False'
        """
        before, after = (" ".join(text.split()) for text in (self.before, self.after))
        return f"{self.file}:{self.line}  {before}  ->  {after}"

    def apply(self, source: bytes) -> bytes:
        """Put the break into the code.

        Args:
            source: The file as it is.

        Returns:
            The file with the break.

        Examples:
            >>> Break(Path("a.py"), 1, 4, 5, "1", "2").apply(b"x = 1")
            b'x = 2'
        """
        return source[: self.start] + self.after.encode() + source[self.end :]


class BreakFinder:
    r"""Finds the places in a file where a small break is possible.

    It looks only inside functions. Code outside them, such as the default of a
    setting, runs when the library is loaded, so no single test can be linked to it.

    Args:
        file: The file, seen from the top of the repository.
        source: What is in it.

    Examples:
        >>> code = b"def f(x):\n    return x > 1 and not x == 5\n"
        >>> for found in BreakFinder(Path("a.py"), code).breaks():
        ...     print(found)
        a.py:2  x > 1 and not x == 5  ->  (x > 1 or not x == 5)
        a.py:2  x > 1  ->  (x >= 1)
        a.py:2  not x == 5  ->  (x == 5)
        a.py:2  1  ->  2
        a.py:2  x == 5  ->  (x != 5)
        a.py:2  5  ->  6
    """

    def __init__(self, file: Path, source: bytes) -> None:
        """Read the file.

        Args:
            file: The file, seen from the top of the repository.
            source: What is in it.

        Returns:
            None.

        Examples:
            >>> list(BreakFinder(Path("a.py"), b"x = 1").breaks())
            []
        """
        self.file = file
        self.source = source
        self.starts = [0]
        for line in source.splitlines(keepends=True):
            self.starts.append(self.starts[-1] + len(line))

    def breaks(self) -> Iterator[Break]:
        r"""List every possible break, from top to bottom.

        Returns:
            The breaks.

        Examples:
            >>> code = b"def f():\n    return {'a': True}"
            >>> [found.after for found in BreakFinder(Path("a.py"), code).breaks()]
            ["'a-broken'", 'False']
        """
        seen: set[Break] = set()
        for function in ast.walk(ast.parse(self.source)):
            if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            for statement in function.body:
                for node in ast.walk(statement):
                    for part, after in self._changes(node):
                        found = self._break(part, after)
                        if found not in seen:
                            seen.add(found)
                            yield found

    def _changes(self, node: ast.AST) -> Iterator[tuple[ast.expr, ast.expr]]:
        """Give the ways to break one piece of code.

        Args:
            node: The piece of code.

        Returns:
            Each piece to replace, with what replaces it.

        Examples:
            >>> finder = BreakFinder(Path("a.py"), b"")
            >>> piece = ast.parse("a in b", mode="eval").body
            >>> [ast.unparse(after) for _, after in finder._changes(piece)]
            ['a not in b']
        """
        if isinstance(node, ast.Compare):
            opposite = OPPOSITES[type(node.ops[0])]()
            yield (
                node,
                ast.Compare(node.left, [opposite, *node.ops[1:]], node.comparators),
            )
        elif isinstance(node, ast.BoolOp):
            other = ast.Or() if isinstance(node.op, ast.And) else ast.And()
            yield node, ast.BoolOp(other, node.values)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            yield node, node.operand
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            yield node, ast.Constant(not node.value)
        elif isinstance(node, ast.Constant) and isinstance(node.value, int):
            yield node, ast.Constant(node.value + 1)
        # Only text that names a setting. A changed error message proves little.
        names = node.keys if isinstance(node, ast.Dict) else []
        if isinstance(node, ast.Subscript):
            names = [node.slice]
        for name in names:
            if isinstance(name, ast.Constant) and isinstance(name.value, str):
                yield name, ast.Constant(f"{name.value}-broken")

    def _break(self, part: ast.expr, after: ast.expr) -> Break:
        """Turn a changed piece of code into a break in the file.

        Args:
            part: The piece as it is.
            after: What replaces it.

        Returns:
            The break.

        Examples:
            >>> finder = BreakFinder(Path("a.py"), b"x = 1")
            >>> piece = ast.parse("x = 1").body[0].value
            >>> finder._break(piece, ast.Constant(2)).before
            '1'
        """
        start = self.starts[part.lineno - 1] + part.col_offset
        last = part.lineno if part.end_lineno is None else part.end_lineno
        end = self.starts[last - 1] + (part.end_col_offset or 0)
        text = ast.unparse(after)
        # A comparison or an "and" can sit inside a longer expression.
        if not isinstance(after, ast.Constant):
            text = f"({text})"
        return Break(
            file=self.file,
            line=part.lineno,
            start=start,
            end=end,
            before=self.source[start:end].decode(),
            after=text,
        )


@dataclass(frozen=True)
class Result:
    """What the tests made of a break.

    Attributes:
        change: The break.
        noticed: Whether a test failed.
        tests: How many tests reach the line.

    Examples:
        >>> change = Break(Path("a.py"), 1, 0, 4, "True", "False")
        >>> print(Result(change, noticed=False, tests=0))
        a.py:1  True  ->  False  (no test reaches this line)
    """

    change: Break
    noticed: bool
    tests: int

    def __str__(self) -> str:
        """Write the result for the report.

        Returns:
            One line.

        Examples:
            >>> change = Break(Path("a.py"), 1, 0, 4, "True", "False")
            >>> str(Result(change, noticed=False, tests=3))
            'a.py:1  True  ->  False  (3 tests ran and passed)'
        """
        ran = f"{self.tests} tests ran and passed"
        return f"{self.change}  ({ran if self.tests else 'no test reaches this line'})"


class Copy:
    """A temporary copy of the repository in which the code can be broken.

    Args:
        folder: Where to put the copy. It must not exist yet.

    Examples:
        >>> Copy(Path("/tmp/copy"))  # doctest: +SKIP
    """

    #: A break can make a loop endless. That counts as noticed.
    SECONDS = 120

    def __init__(self, folder: Path) -> None:
        """Copy every file that git knows, as it is on disk now.

        Args:
            folder: Where to put the copy.

        Returns:
            None.

        Examples:
            >>> Copy(Path("/tmp/copy")).folder  # doctest: +SKIP
            PosixPath('/tmp/copy')
        """
        self.folder = folder
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],  # noqa: S607
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        for name in filter(None, listed.stdout.split("\0")):
            if (ROOT / name).is_file():
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / name, folder / name)

    def pytest(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        """Run tests in the copy, without any private environment variables.

        Args:
            *arguments: What to pass to pytest.

        Returns:
            The finished run.

        Raises:
            subprocess.TimeoutExpired: If it takes too long.

        Examples:
            >>> Copy(Path("/tmp/copy")).pytest(
            ...     "tests/unit"
            ... ).returncode  # doctest: +SKIP
            0
        """
        fixed = ["-q", "-o", "addopts=", "-p", "no:cacheprovider", "-p", "no:randomly"]
        return subprocess.run(  # noqa: S603
            [sys.executable, "-m", "pytest", *fixed, *arguments],
            cwd=self.folder,
            # The copy comes first, so its library is used and not the installed one.
            env={
                "PATH": os.environ.get("PATH", os.defpath),
                "PYTHONPATH": ".",
                # From Python 3.14, coverage otherwise notes only the first test
                # that reaches a line.
                "COVERAGE_CORE": "ctrace",
            },
            capture_output=True,
            text=True,
            timeout=self.SECONDS,
            check=False,
        )

    def try_break(self, change: Break, tests: list[str]) -> Result:
        """Break the code, run the tests that reach it and put the code back.

        Args:
            change: The break.
            tests: The tests to run.

        Returns:
            Whether a test noticed.

        Raises:
            RuntimeError: If pytest could not run the tests at all.

        Examples:
            >>> Copy(Path("/tmp/copy")).try_break(
            ...     change, ["tests/unit"]
            ... )  # doctest: +SKIP
        """
        if not tests:
            return Result(change, noticed=False, tests=0)
        file = self.folder / change.file
        source = file.read_bytes()
        names = self.folder / "tests-to-run.txt"
        names.write_text("\n".join(tests), encoding="utf-8")
        # Python keeps a compiled copy of each file, and takes a file of the same size
        # saved in the same second for the same file. So one break could run as another.
        compiled = Path(importlib.util.cache_from_source(str(file)))
        compiled.unlink(missing_ok=True)
        file.write_bytes(change.apply(source))
        try:
            done = self.pytest("-x", "--doctest-modules", "--no-cov", f"@{names}")
        except subprocess.TimeoutExpired:
            return Result(change, noticed=True, tests=len(tests))
        finally:
            file.write_bytes(source)
            compiled.unlink(missing_ok=True)
        # 0: all passed. 1: a test failed. 2 and 4: the library no longer loads.
        # Anything else says nothing about the break.
        if done.returncode not in (0, 1, 2, 4):
            raise RuntimeError(
                f"pytest did not run for {change}:\n{done.stdout[-2000:]}"
            )
        return Result(change, noticed=done.returncode != 0, tests=len(tests))


class Trial:
    """Breaks the code in many places and collects what the tests missed.

    Args:
        workspace: An empty folder for the copies.
        workers: How many breaks to try at the same time.

    Examples:
        >>> Trial(Path("/tmp/work"), workers=4).workers
        4
    """

    def __init__(self, workspace: Path, workers: int) -> None:
        """Remember where to work.

        Args:
            workspace: An empty folder for the copies.
            workers: How many breaks to try at the same time.

        Returns:
            None.

        Examples:
            >>> Trial(Path("/tmp/work"), workers=4).reached
            {}
        """
        self.workspace = workspace
        self.workers = workers
        #: For each file, the tests that reach each line
        self.reached: dict[Path, dict[int, list[str]]] = {}

    def learn(self, files: list[Path]) -> None:
        """Run all the tests once and note which lines each of them reaches.

        Args:
            files: The files that will be broken.

        Returns:
            None.

        Raises:
            SystemExit: If a test fails before anything is broken, or cannot be run by
                its name.

        Examples:
            >>> Trial(Path("/tmp/work"), 4).learn([])  # doctest: +SKIP
        """
        copy = Copy(self.workspace / "learn")
        measure = ("-n", str(self.workers), "--cov=datawrapper", "--cov-context=test")
        runs = [("--cov-report=", "tests")]
        if modules := self._modules_with_examples():
            runs.append(
                ("--cov-report=", "--cov-append", "--doctest-modules", *modules)
            )
        for run in runs:
            done = copy.pytest(*measure, *run)
            if done.returncode:
                raise SystemExit(f"The tests must pass first:\n{done.stdout[-3000:]}")
        report = copy.folder / "reached.json"
        subprocess.run(  # noqa: S603
            [sys.executable, "-m", "coverage", "json", "--show-contexts"]
            + ["--fail-under=0", "-q", "-o", str(report)],
            cwd=copy.folder,
            check=True,
        )
        measured = json.loads(report.read_text(encoding="utf-8"))["files"]
        for file in files:
            lines = measured.get(str(file), {}).get("contexts", {})
            self.reached[file] = {
                int(line): sorted({test.rsplit("|", 1)[0] for test in tests if test})
                for line, tests in lines.items()
            }
        # A name that pytest cannot find would look like a break that was noticed.
        names = copy.folder / "tests-to-run.txt"
        every = {
            test
            for lines in self.reached.values()
            for tests in lines.values()
            for test in tests
        }
        names.write_text("\n".join(sorted(every)), encoding="utf-8")
        found = copy.pytest(
            "--collect-only", "--doctest-modules", "--no-cov", f"@{names}"
        )
        if every and found.returncode:
            raise SystemExit(
                f"Some tests cannot be run by name:\n{found.stdout[-3000:]}"
            )

    @staticmethod
    def _modules_with_examples() -> list[str]:
        """List the modules whose docstring examples are run as tests.

        Returns:
            Their paths, as ``make doctest`` uses them.

        Examples:
            >>> "datawrapper/charts/checks.py" in Trial._modules_with_examples()
            True
        """
        listed = ROOT / "tests" / "doctest_modules.txt"
        if not listed.is_file():
            return []
        lines = listed.read_text(encoding="utf-8").splitlines()
        return [line for line in lines if line and not line.startswith("#")]

    def run(self, changes: list[Break]) -> Iterator[Result]:
        """Try the breaks, several at a time.

        Args:
            changes: The breaks.

        Returns:
            The results, in the order of the breaks.

        Examples:
            >>> list(Trial(Path("/tmp/work"), 1).run([]))
            []
        """
        if not changes:
            return
        free: SimpleQueue[Copy] = SimpleQueue()
        for number in range(min(self.workers, len(changes))):
            free.put(Copy(self.workspace / f"copy{number}"))

        def attempt(change: Break) -> Result:
            copy = free.get()
            try:
                tests = self.reached[change.file].get(change.line, [])
                return copy.try_break(change, tests)
            finally:
                free.put(copy)

        with ThreadPoolExecutor(self.workers) as pool:
            yield from pool.map(attempt, changes)


def python_files(paths: list[Path]) -> list[Path]:
    """List the Python files in some folders.

    Args:
        paths: Files and folders.

    Returns:
        The files, seen from the top of the repository.

    Raises:
        SystemExit: If there are none.

    Examples:
        >>> python_files([ROOT / "datawrapper" / "exceptions.py"])
        [PosixPath('datawrapper/exceptions.py')]
    """
    found: set[Path] = set()
    for path in paths:
        full = path.resolve()
        found.update(full.rglob("*.py") if full.is_dir() else [full])
    files = sorted(file.relative_to(ROOT) for file in found if file.is_file())
    if not files:
        raise SystemExit("There are no Python files there.")
    return files


def main(arguments: list[str] | None = None) -> int:
    """Run the command.

    Args:
        arguments: What was typed after the script's name. ``None`` reads it from the
            command line.

    Returns:
        ``0``. A missed break is something to read, not a failure.

    Examples:
        >>> main(["datawrapper/charts/checks.py"])  # doctest: +SKIP
        0
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument(
        "paths", nargs="+", type=Path, help="Files or folders to break."
    )
    parser.add_argument("--limit", type=int, default=100, help="Most breaks to try.")
    parser.add_argument(
        "--seed", type=int, default=1, help="Another number, other breaks."
    )
    parser.add_argument(
        "--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2)
    )
    given = parser.parse_args(arguments)

    files = python_files(given.paths)
    changes = [
        change
        for file in files
        for change in BreakFinder(file, (ROOT / file).read_bytes()).breaks()
    ]
    possible = len(changes)
    if possible > given.limit:
        chosen = random.Random(given.seed).sample(changes, given.limit)  # noqa: S311
        changes = sorted(chosen, key=lambda change: (change.file, change.start))
    print(f"Trying {len(changes)} of {possible} possible breaks.", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        trial = Trial(Path(folder).resolve(), given.workers)
        trial.learn(files)
        missed = 0
        for result in trial.run(changes):
            if not result.noticed:
                missed += 1
                print(result, flush=True)
    print(f"\nThe tests noticed {len(changes) - missed} of {len(changes)} breaks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
