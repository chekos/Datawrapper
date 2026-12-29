"""Run the Python examples in the docs with the network switched off.

The user guide and the README show many code samples. This script pulls out
each ```` ```python ```` block and runs it, with every web request blocked, to
prove the example at least builds its chart and turns it into Datawrapper's
format. It needs no token and spends no credits, so it is safe for anyone to run.

Usage::

    uv run python scripts/check_doc_examples.py
    uv run python scripts/check_doc_examples.py docs/user-guide/quickstart.md
    uv run python scripts/check_doc_examples.py -v      # also list each block

How blocks are treated:

* Only blocks that build a chart (they call a chart class such as
  ``dw.ColumnChart(``) are counted. The others are still run, so they can set up
  variables for later blocks, but they are reported as skipped and their errors
  are ignored (account examples, fragments and the like).
* Blocks in one file run in order and share their variables, so a later block
  can use a chart made by an earlier one, as a reader would.
* A block that reaches its first web request (``chart.create()``, ``export_png()``
  and so on) counts as ``ran``: everything before that point worked. It is
  counted separately as "reached the network".
* Data read from this repository's sample files on GitHub, with ``pd.read_csv`` or
  ``requests.get``, is read from the local checkout instead. No other address is
  answered.
* A block can be skipped by putting ``<!-- skip-example: the reason -->`` on the
  line just above its opening fence. The comment is invisible on the docs site.
  Every skip is listed with its reason. Skips are for blocks that cannot run
  offline, such as ones that need a file only the reader has.
* A block that stops only because it uses a placeholder for the reader's own
  data (``df``, ``data``) is skipped with that reason. The placeholder names are
  listed in ``PLACEHOLDERS``; the list may only get shorter.
* A block that raises any other error is a failure, and the script exits 1.

The block that failed is named by file and line number.
"""

from __future__ import annotations

import argparse
import os
import re
import socket
import sys
import tempfile
import traceback
import urllib.request
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FENCE = re.compile(r"^```(?:python|py)\s*$\n(.*?)^```\s*$", re.DOTALL | re.MULTILINE)
SKIP_COMMENT = re.compile(r"<!--\s*skip-example:\s*(.*?)\s*-->\s*$")
SAMPLE_URL = re.compile(
    r"^https://raw\.githubusercontent\.com/chekos/[Dd]atawrapper/main/", re.IGNORECASE
)
# A block "builds a chart" when it calls a chart class, such as ``dw.ColumnChart(``.
BUILDS_CHART = re.compile(
    r"(?<!class )\b(?:dw\.|datawrapper\.)?[A-Z]\w*(?:Chart|Plot|Map)\("
)
# Names the docs use for "your own data". A block that stops only because one of
# these is not defined is skipped, not failed. The list may only get shorter.
PLACEHOLDERS = ("df", "data", "get_data_for_category")
NOT_A_CHART = "does not build a chart (a fragment or account example)"
# Files whose blocks are checked, relative to the repository root.
DEFAULT_GLOBS = ("README.md", "docs/user-guide/**/*.md", "datawrapper/AI_GUIDE.md")


class NetworkBlockedError(Exception):
    """A docs example tried to use the network."""


@dataclass
class Block:
    """One Python code block from a Markdown file.

    Attributes:
        path: The Markdown file.
        line: The line number of the opening fence.
        code: The Python source.
        skip_reason: Why the block is skipped, or an empty string.
    """

    path: Path
    line: int
    code: str
    skip_reason: str = ""

    @property
    def label(self) -> str:
        """The block's file and line, such as ``README.md:12``."""
        try:
            name = self.path.relative_to(ROOT)
        except ValueError:
            name = self.path
        return f"{name}:{self.line}"


@dataclass
class Outcome:
    """What happened when a block ran.

    Attributes:
        block: The block.
        status: ``"ran"``, ``"network"``, ``"skipped"`` or ``"failed"``.
        detail: The skip reason or the error text.
    """

    block: Block
    status: str
    detail: str = ""


def extract_blocks(path: Path) -> list[Block]:
    r"""Find the Python blocks in a Markdown file.

    Args:
        path: The Markdown file.

    Returns:
        The blocks in order, with any skip comment applied.

    Example:
        >>> import tempfile
        >>> p = Path(tempfile.mkdtemp()) / "a.md"
        >>> _ = p.write_text(
        ...     "<!-- skip-example: needs a file -->\n```python\nx = 1\n```\n"
        ... )
        >>> [(b.line, b.code, b.skip_reason) for b in extract_blocks(p)]
        [(2, 'x = 1\n', 'needs a file')]
    """
    text = path.read_text(encoding="utf-8")
    blocks = []
    for match in FENCE.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        before = text[: match.start()].rstrip("\n").split("\n")[-1:]
        found = SKIP_COMMENT.search(before[0]) if before else None
        blocks.append(
            Block(path, line, match.group(1), found.group(1) if found else "")
        )
    return blocks


def _blocked(*_args: object, **_kwargs: object) -> None:
    """Stand in for any function that would use the network.

    Args:
        *_args: Ignored.
        **_kwargs: Ignored.

    Raises:
        NetworkBlockedError: Always.
    """
    raise NetworkBlockedError("network is blocked while checking docs examples")


def _get_sample(url: str, *_args: object, **_kwargs: object) -> object:
    """Stand in for ``requests.get``: answer for sample files, block the rest.

    Args:
        url: The address. Only files under ``tests/samples`` on this repository's
            ``main`` branch are answered, from the local checkout.
        *_args: Ignored.
        **_kwargs: Ignored.

    Returns:
        A response that holds the local file.

    Raises:
        NetworkBlockedError: For any other address.

    Example:
        >>> _get_sample(
        ...     "https://raw.githubusercontent.com/chekos/Datawrapper/main/"
        ...     "tests/samples/manifest.json"
        ... ).status_code
        200
    """
    import requests

    samples = ROOT / "tests" / "samples"
    path = (ROOT / SAMPLE_URL.sub("", url)).resolve()
    if not SAMPLE_URL.match(url) or not path.is_relative_to(samples):
        _blocked()
    response = requests.Response()
    response.url = url
    response.status_code = 200 if path.is_file() else 404
    response._content = path.read_bytes() if path.is_file() else b""
    return response


@contextmanager
def network_blocked() -> Generator[None]:
    """Block web requests, and read this repository's sample URLs locally.

    Yields:
        Nothing. Inside the ``with`` block, requests raise
        :class:`NetworkBlockedError`.
    """
    import pandas as pd

    real_read_csv = pd.read_csv

    def read_csv(source: object, *args: object, **kwargs: object) -> object:
        """Read a CSV, mapping this repository's GitHub URLs to local files.

        Args:
            source: A path or URL.
            *args: Passed on.
            **kwargs: Passed on.

        Returns:
            The data frame.
        """
        if isinstance(source, str) and SAMPLE_URL.match(source):
            source = str(ROOT / SAMPLE_URL.sub("", source))
        return real_read_csv(source, *args, **kwargs)  # ty: ignore[no-matching-overload] Passed on as given

    with (
        mock.patch("requests.sessions.Session.request", _blocked),
        mock.patch("requests.api.request", _blocked),
        mock.patch("requests.get", _get_sample),
        mock.patch.object(urllib.request, "urlopen", _blocked),
        mock.patch.object(socket.socket, "connect", _blocked),
        mock.patch.object(pd, "read_csv", read_csv),
        mock.patch.dict(
            os.environ, {"DATAWRAPPER_ACCESS_TOKEN": "offline-not-a-token"}
        ),
    ):
        yield


def run_block(block: Block, namespace: dict[str, object]) -> Outcome:
    """Run one block offline.

    Args:
        block: The block to run.
        namespace: The variables shared by the blocks of one file.

    Returns:
        The outcome. A block that skipped, ran, reached the network, or failed.
    """
    if block.skip_reason:
        return Outcome(block, "skipped", block.skip_reason)
    builds = bool(BUILDS_CHART.search(block.code))
    try:
        exec(compile(block.code, block.label, "exec"), namespace)  # noqa: S102
    except NetworkBlockedError:
        return Outcome(
            block, "network" if builds else "skipped", "" if builds else NOT_A_CHART
        )
    except NameError as error:
        if not builds:
            return Outcome(block, "skipped", NOT_A_CHART)
        if getattr(error, "name", None) in PLACEHOLDERS:
            return Outcome(
                block, "skipped", f"uses `{error.name}` as a stand-in for your own data"
            )
        return Outcome(block, "failed", f"NameError: {error}")
    except Exception:  # noqa: BLE001 - any other error is a failed example
        if not builds:
            return Outcome(block, "skipped", NOT_A_CHART)
        last = traceback.format_exc().strip().splitlines()[-1]
        return Outcome(block, "failed", last)
    return Outcome(block, "ran" if builds else "skipped", "" if builds else NOT_A_CHART)


def check_file(path: Path) -> list[Outcome]:
    """Run every block in one Markdown file, in order, sharing variables.

    Args:
        path: The Markdown file.

    Returns:
        One outcome per block.
    """
    import pandas as pd

    import datawrapper

    # What a reader has imported before pasting a snippet.
    namespace: dict[str, object] = {
        "__name__": "__docs_example__",
        "dw": datawrapper,
        "pd": pd,
    }
    outcomes = []
    with network_blocked():
        for block in extract_blocks(path):
            outcomes.append(run_block(block, namespace))
    return outcomes


def find_files(paths: list[Path]) -> list[Path]:
    """Pick the Markdown files to check.

    Args:
        paths: Files given on the command line. Empty means the default set.

    Returns:
        The files, sorted.
    """
    if paths:
        return sorted(paths)
    found: set[Path] = set()
    for pattern in DEFAULT_GLOBS:
        found.update(ROOT.glob(pattern))
    return sorted(found)


def summarize(outcomes: list[Outcome], verbose: bool = False) -> str:
    """Write the report.

    Args:
        outcomes: Every block's outcome.
        verbose: Also list every block.

    Returns:
        The report text.

    Example:
        >>> block = Block(Path("a.md"), 3, "x = 1")
        >>> print(summarize([Outcome(block, "ran"), Outcome(block, "network")]))
        2 blocks: 2 ran (1 of them reached the network), 0 skipped, 0 failed.
    """
    count = {
        s: sum(1 for o in outcomes if o.status == s)
        for s in ("ran", "network", "skipped", "failed")
    }
    lines = []
    for o in outcomes:
        if o.status == "skipped":
            lines.append(f"skipped  {o.block.label}  {o.detail}")
        elif o.status == "failed":
            lines.append(f"FAILED   {o.block.label}  {o.detail}")
        elif verbose:
            lines.append(f"{o.status:<8} {o.block.label}")
    ran = count["ran"] + count["network"]
    lines.append(
        f"{len(outcomes)} blocks: {ran} ran ({count['network']} of them reached the network), "
        f"{count['skipped']} skipped, {count['failed']} failed."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.

    Returns:
        0 if no block failed, otherwise 1.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        help="Markdown files (default: README, user guide and AI guide).",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="List every block."
    )
    args = parser.parse_args(argv)
    outcomes = []
    original = Path.cwd()
    with tempfile.TemporaryDirectory() as scratch:
        os.chdir(scratch)
        try:
            for path in find_files(
                [p.resolve() for p in args.files] if args.files else []
            ):
                outcomes.extend(check_file(path))
        finally:
            os.chdir(original)
    print(summarize(outcomes, args.verbose))
    return 1 if any(o.status == "failed" for o in outcomes) else 0


if __name__ == "__main__":
    sys.exit(main())
