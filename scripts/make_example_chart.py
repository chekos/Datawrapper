"""Run a docs page's own example for real, save the picture and print the embed code.

The chart docs pages in ``docs/user-guide/charts/`` each start with "A simple example"
and have an "A detailed example". This tool runs the Python block of the example on the
real Datawrapper service, publishes the chart, saves a PNG so you can look at it, and
prints the chart's id, its public address and its embed code. Looking at the picture and
reading the page's sentences against it is a required step in
``docs/user-guide/new-chart-types.md``.

The chart made by the simple example may be at most 600 pixels tall (``MAX_HEIGHT``)
when drawn 700 pixels wide (``PNG_WIDTH``). The tool reads the height from the saved
picture. If the chart is taller, it prints the result as usual (the chart exists by
then), says how tall it is and what to do, and exits with status 1. The detailed
example has no limit.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/make_example_chart.py range-plots --yes
    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/make_example_chart.py range-plots --reuse-id hLV2l --yes
    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/make_example_chart.py range-plots --detailed --yes

Without ``--detailed`` it makes ONE real, published chart that stays in the account (by
convention, one per docs page; it is not titled "(safe to delete)"). With ``--reuse-id``
it updates that chart instead of making a new one, which spends no new chart. With
``--detailed`` it runs the "A detailed example" block as a throwaway chart whose title
ends "(safe to delete)", saves its PNG and deletes it again.

This needs a Datawrapper token and uses API credits (one chart; two with ``--detailed``).
It never runs in CI. The rules in ``scripts/live_harness.py`` apply: the token is never
printed, the first 402 ("Insufficient API credits") stops the run, and a throwaway chart
is always deleted, even after an error. Arguments are read before anything touches the
network, so ``--help`` needs no token. Without ``--yes`` it only says what it would do
(before running any of the page's code) and exits with status 2; ``--reuse-id`` and
``--detailed`` need ``--yes`` too.
"""

from __future__ import annotations

import argparse
import math
import os
import re
import struct
import sys
import tempfile
import warnings
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import live_harness  # noqa: E402

from datawrapper.charts.base import BaseChart  # noqa: E402
from datawrapper.exceptions import FailedRequestError  # noqa: E402

CHARTS_FOLDER = Path("docs") / "user-guide" / "charts"
SIMPLE = "A simple example"
DETAILED = "A detailed example"
CREATE_CALL = "chart.create()"
DEFAULT_PNG_DIR = Path(tempfile.gettempdir()) / "example-pngs"
PNG_WIDTH = 700
MAX_HEIGHT = 600
"""The tallest a simple example's chart may be, in CSS pixels, at ``PNG_WIDTH``."""

CODE_BLOCK = re.compile(r"^```python\s*$\n(.*?)^```", re.S | re.M)
# A block on the page, or the directive that shows a gallery example's file.
EXAMPLE = re.compile(
    rf"{CODE_BLOCK.pattern}|^```\{{gallery-example\}}[ \t]+([\w-]+/[\w-]+)\s*$",
    re.S | re.M,
)
EXAMPLES_FOLDER = Path("docs") / "gallery" / "examples"


class ExampleError(Exception):
    """The example could not be found or run. The message says why, in plain words."""


@dataclass
class ExampleResult:
    """What one example run made.

    Attributes:
        chart_id: The chart's id.
        public_url: Where the published chart lives (empty for a throwaway chart).
        png_path: Where the picture was saved.
        embed: The chart's fixed-size embed code (empty for a throwaway chart).
        responsive_embed: The responsive embed code, which is the style the docs
            pages use (empty for a throwaway chart).
        kept: True if the chart stays in the account.
    """

    chart_id: str
    public_url: str
    png_path: Path
    embed: str = ""
    responsive_embed: str = ""
    kept: bool = True


def page_path(checkout: Path, page: str) -> Path:
    """Find a chart docs page.

    Args:
        checkout: The repository folder that holds ``docs/``.
        page: The page name such as ``"range-plots"``, with or without ``.md``.

    Returns:
        The path of the Markdown file.

    Raises:
        ExampleError: If there is no such page.

    Example:
        >>> try:
        ...     page_path(Path("."), "no-such-page")
        ... except ExampleError as error:
        ...     print(error)
        There is no docs page docs/user-guide/charts/no-such-page.md in .
    """
    name = page.removesuffix(".md")
    path = checkout / CHARTS_FOLDER / f"{name}.md"
    if not path.is_file():
        raise ExampleError(
            f"There is no docs page {CHARTS_FOLDER / (name + '.md')} in {checkout}"
        )
    return path


def extract_example(text: str, heading: str, checkout: Path = ROOT) -> str:
    r"""Take the first example under a heading of a docs page.

    That is a Python block, or the file named by a ``gallery-example`` directive.

    Args:
        text: The Markdown text of the page.
        heading: The second-level heading, such as ``"A simple example"``.
        checkout: The repository folder that holds the gallery examples.

    Returns:
        The Python source of the first example in that section.

    Raises:
        ExampleError: If the page has no such heading or no Python block under it,
            or names a gallery example that does not exist.

    Example:
        >>> page = "## A simple example\n\n```python\nx = 1\n```\n\n## Next\n"
        >>> extract_example(page, "A simple example")
        'x = 1\n'
        >>> try:
        ...     extract_example(page, "A detailed example")
        ... except ExampleError as error:
        ...     print(error)
        The page has no "## A detailed example" section.
    """
    start = re.search(rf"^## {re.escape(heading)}\s*$", text, re.M)
    if not start:
        raise ExampleError(f'The page has no "## {heading}" section.')
    section = text[start.end() :]
    following = re.search(r"^## ", section, re.M)
    if following:
        section = section[: following.start()]
    found = EXAMPLE.search(section)
    if not found:
        raise ExampleError(f'The "{heading}" section has no Python block.')
    block, key = found.groups()
    if key is None:
        return block
    path = checkout / EXAMPLES_FOLDER / f"{key}.py"
    if not path.is_file():
        raise ExampleError(f"There is no gallery example {key} in {checkout}")
    return path.read_text(encoding="utf-8")


def prepare_code(code: str, *, reuse_id: str | None, throwaway: bool) -> str:
    r"""Change the example's ``chart.create()`` call for the kind of run.

    A normal run leaves the code as it is. With a chart id to reuse, the call becomes
    an update of that chart. For a throwaway chart, the title is given the
    "(safe to delete)" ending first.

    Args:
        code: The example's Python source.
        reuse_id: The id of an existing chart to update, or ``None``.
        throwaway: True to mark the title "(safe to delete)".

    Returns:
        The source to run.

    Raises:
        ExampleError: If the source does not have exactly one ``chart.create()``.

    Example:
        >>> prepare_code("chart.create()", reuse_id="abc12", throwaway=False)
        "chart.chart_id = 'abc12'\nchart.update()"
        >>> print(prepare_code("chart.create()", reuse_id=None, throwaway=True))
        chart.title = f"{chart.title} (safe to delete)"
        chart.create()
    """
    if code.count(CREATE_CALL) != 1:
        raise ExampleError(f"The example must call {CREATE_CALL} exactly once.")
    if reuse_id:
        return code.replace(
            CREATE_CALL, f"chart.chart_id = {reuse_id!r}\nchart.update()"
        )
    if throwaway:
        title = f'chart.title = f"{{chart.title}} {live_harness.SUFFIX}"'
        return code.replace(CREATE_CALL, f"{title}\n{CREATE_CALL}")
    return code


def run_code(code: str, namespace: dict[str, object]) -> BaseChart:
    """Run an example and give back the chart it built.

    The caller passes in the variables dictionary so that, if the example stops half
    way, it can still look for a chart that was already made and clean it up.

    Args:
        code: The Python source, which must leave a variable named ``chart``.
        namespace: The dictionary the code runs in. It holds the example's variables
            afterwards, even after an error.

    Returns:
        The chart.

    Raises:
        ExampleError: If the source leaves no chart in a variable named ``chart``.
        OutOfCreditsError: If Datawrapper answers 402.
        FailedRequestError: If Datawrapper refuses the request for another reason.

    Example:
        >>> try:
        ...     run_code("x = 1", {})
        ... except ExampleError as error:
        ...     print(error)
        The example did not leave a chart in a variable named chart.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            exec(code, namespace)  # noqa: S102 - the repository's own docs page
    except FailedRequestError as error:
        if error.status_code == 402:
            raise live_harness.OutOfCreditsError(
                "Datawrapper says: Insufficient API credits (402). Stopping. "
                "Nothing was retried."
            ) from None
        raise
    chart = namespace.get("chart")
    if not isinstance(chart, BaseChart):
        raise ExampleError(
            "The example did not leave a chart in a variable named chart."
        )
    return chart


def hide_token(text: str) -> str:
    """Remove the access token from a line of text, if it is in there.

    Args:
        text: Text about to be printed.

    Returns:
        The text with the token replaced by ``<hidden>``.

    Example:
        >>> hide_token("plain text")
        'plain text'
    """
    token = os.environ.get(live_harness.TOKEN_VARIABLE, "").strip()
    return text.replace(token, "<hidden>") if token else text


def save_png(chart: BaseChart, png_dir: Path, name: str) -> Path:
    """Draw the chart as a PNG and save it.

    Args:
        chart: A chart that exists on Datawrapper.
        png_dir: The folder to save into (made if missing).
        name: The file name without ``.png``.

    Returns:
        The path of the saved picture.

    Example:
        >>> save_png  # doctest: +SKIP
    """
    # "auto" asks for the whole chart, however tall it is.
    png = chart.export_png(width=PNG_WIDTH, height="auto")
    png_dir.mkdir(parents=True, exist_ok=True)
    path = png_dir / f"{name}.png"
    path.write_bytes(png)
    return path


def height_problem(png_path: Path) -> str | None:
    r"""Check that a saved picture is not too tall.

    The picture is larger than the chart's size on a page (``export_png`` zooms 2
    times unless told otherwise, and adds no border), so the height is scaled by
    how much wider than ``PNG_WIDTH`` the picture is.

    Args:
        png_path: A PNG drawn ``PNG_WIDTH`` pixels wide.

    Returns:
        A plain message saying what is wrong and what to do, or ``None`` if the
        chart is at most ``MAX_HEIGHT`` pixels tall.

    Example:
        >>> import tempfile
        >>> header = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
        >>> with tempfile.TemporaryDirectory() as folder:
        ...     path = Path(folder) / "chart.png"
        ...     _ = path.write_bytes(header + struct.pack(">II", 1400, 800))
        ...     height_problem(path) is None
        True
    """
    header = png_path.read_bytes()[:24]
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        return f"error: {png_path} is not a PNG, so its height cannot be checked."
    width, height = struct.unpack(">II", header[16:24])
    css_height = height * PNG_WIDTH / width
    if css_height <= MAX_HEIGHT:
        return None
    return (
        f"error: The chart is {math.ceil(css_height)} pixels tall at {PNG_WIDTH} "
        f"pixels wide, but the limit is {MAX_HEIGHT}. Use fewer rows, or for a table "
        "turn on pagination with a smaller per_page. Then run this again with "
        "--reuse-id and the ID above."
    )


def make_simple(
    live: live_harness.LiveSession,
    text: str,
    name: str,
    png_dir: Path,
    reuse_id: str | None,
    checkout: Path = ROOT,
) -> ExampleResult:
    """Run the simple example, publish the chart and save its picture.

    The chart stays in the account. A new chart uses one chart of the budget; reusing
    one uses none.

    Args:
        live: The session whose budget is checked.
        text: The Markdown text of the page.
        name: The page name, used for the picture's file name.
        png_dir: Where to save the picture.
        reuse_id: The id of an existing chart to update, or ``None``.
        checkout: The repository folder that holds the gallery examples.

    Returns:
        The chart's id, address, embed codes and picture.

    Raises:
        ExampleError: If the example cannot be run.
        LiveError: If the budget is used up or Datawrapper refuses.
    """
    code = prepare_code(
        extract_example(text, SIMPLE, checkout), reuse_id=reuse_id, throwaway=False
    )
    live.require_confirmed("run the example")
    if not reuse_id:
        live.reserve_chart()
    namespace: dict[str, object] = {}
    try:
        chart = run_code(code, namespace)
        chart.publish()
    except Exception:
        made = namespace.get("chart")
        if isinstance(made, BaseChart) and made.chart_id:
            print(f"The chart {made.chart_id} was made before the error.")
        raise
    chart_id = str(chart.chart_id)
    return ExampleResult(
        chart_id=chart_id,
        public_url=f"https://datawrapper.dwcdn.net/{chart_id}/",
        png_path=save_png(chart, png_dir, name),
        embed=chart.get_iframe_code(),
        responsive_embed=chart.get_iframe_code(responsive=True),
    )


def make_detailed(
    live: live_harness.LiveSession,
    text: str,
    name: str,
    png_dir: Path,
    checkout: Path = ROOT,
) -> ExampleResult:
    """Run the detailed example as a throwaway chart and save its picture.

    The title ends "(safe to delete)" and the session deletes the chart when it ends,
    even after an error.

    Args:
        live: The session that owns the throwaway chart.
        text: The Markdown text of the page.
        name: The page name, used for the picture's file name.
        png_dir: Where to save the picture.
        checkout: The repository folder that holds the gallery examples.

    Returns:
        The chart's id and picture (no address or embed: it is deleted).

    Raises:
        ExampleError: If the example cannot be run.
        LiveError: If the budget is used up or Datawrapper refuses.
    """
    code = prepare_code(
        extract_example(text, DETAILED, checkout), reuse_id=None, throwaway=True
    )
    live.require_confirmed("run the detailed example")
    live.reserve_chart()
    namespace: dict[str, object] = {}
    try:
        chart = run_code(code, namespace)
    finally:
        # Even a run that stopped half way may have made the chart.
        made = namespace.get("chart")
        if isinstance(made, BaseChart) and made.chart_id:
            live.adopt_chart(str(made.chart_id))
    return ExampleResult(
        chart_id=str(chart.chart_id),
        public_url="",
        png_path=save_png(chart, png_dir, f"{name}-detailed"),
        kept=False,
    )


def print_result(result: ExampleResult) -> None:
    """Print what a run made.

    Args:
        result: The run's result.
    """
    print(f"ID {result.chart_id}")
    if result.kept:
        print(f"URL {result.public_url}")
    print(f"PNG {result.png_path}")
    if result.kept:
        print(f"EMBED {result.embed}")
        print(
            f"EMBED (responsive, the style the docs pages use) {result.responsive_embed}"
        )
    else:
        print("Throwaway chart, deleted when the run ends.")


def build_parser() -> argparse.ArgumentParser:
    """Make the command line parser.

    Returns:
        The parser.

    Example:
        >>> build_parser().parse_args(["range-plots"]).page
        'range-plots'
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("page", help="a chart docs page, such as range-plots")
    parser.add_argument(
        "--checkout",
        type=Path,
        default=ROOT,
        help="the repository folder that holds docs/ (default: this repository)",
    )
    parser.add_argument(
        "--reuse-id",
        help="update this existing chart instead of making a new one",
    )
    parser.add_argument(
        "--detailed",
        action="store_true",
        help='run "A detailed example" as a throwaway chart, save its PNG and delete it',
    )
    live_harness.add_yes_argument(parser)
    parser.add_argument(
        "--png-dir",
        type=Path,
        default=DEFAULT_PNG_DIR,
        help=f"where to save the pictures (default: {DEFAULT_PNG_DIR})",
    )
    return parser


def main(
    argv: list[str] | None = None, transport: live_harness.Transport | None = None
) -> int:
    """Run the command line tool.

    Arguments and the docs page are read before anything touches Datawrapper, so
    ``--help``, a mistyped option and a wrong page name never spend credits or need a
    token.

    Args:
        argv: Command line words, without the program name. ``None`` means none; the
            ``__main__`` block passes the real ones.
        transport: A replacement for the real web layer (used by tests).

    Returns:
        0 on success, 2 without ``--yes`` or when Datawrapper is out of credits, 1 if
        the simple example's chart is too tall or for any other error.

    Example:
        >>> import pytest
        >>> with pytest.raises(SystemExit) as stop:
        ...     main(argv=["--surprise"])
        >>> stop.value.code
        2
    """
    args = build_parser().parse_args(argv if argv is not None else [])
    new_charts = (0 if args.reuse_id else 1) + (1 if args.detailed else 0)
    if args.reuse_id:
        plan = f"update and publish the existing chart {args.reuse_id}"
    else:
        plan = "create and publish 1 chart that stays in the account"
    if args.detailed:
        plan += " and create then delete 1 throwaway chart"
    # Refuse before the page's own code runs: that code calls the library directly.
    if not live_harness.require_yes(args.yes, plan):
        return 2
    try:
        text = page_path(args.checkout, args.page).read_text(encoding="utf-8")
        name = args.page.removesuffix(".md")
        # Check the code can be found before any chart is made.
        extract_example(text, SIMPLE, args.checkout)
        if args.detailed:
            extract_example(text, DETAILED, args.checkout)
    except ExampleError as error:
        print(f"error: {error}")
        return 1
    results: list[ExampleResult] = []
    too_tall = None
    try:
        with live_harness.LiveSession(
            budget=max(1, new_charts), transport=transport, confirmed=args.yes
        ) as live:
            results.append(
                make_simple(
                    live, text, name, args.png_dir, args.reuse_id, args.checkout
                )
            )
            if args.detailed:
                results.append(
                    make_detailed(live, text, name, args.png_dir, args.checkout)
                )
    except live_harness.LiveError as error:
        return live_harness.report_error(error)
    except ExampleError as error:
        print(f"error: {error}")
        return 1
    except Exception as error:  # noqa: BLE001 - say what failed, never the token
        print(f"error: {hide_token(f'{type(error).__name__}: {error}')[:300]}")
        return 1
    finally:
        for result in results:
            print_result(result)
        if results:
            # The first result is the simple example's chart.
            too_tall = height_problem(results[0].png_path)
            if too_tall:
                print(too_tall)
    return 1 if too_tall else 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
