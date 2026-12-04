"""Run one chart through the whole life of a chart on the real Datawrapper service.

For one chart type (``BarChart`` unless you ask for another) it uses the library's
own classes to create a chart, change its title with ``update()``, read it back and
check the change stuck, change it again after reading it with ``get()``, publish
it, check the public page answers, and delete it. It prints a table with one row
per step and exits with a non-zero code if any step failed.

This catches mistakes a pretend API cannot: the mocked tests accept anything, so
only Datawrapper itself can say it refuses a field.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_smoke.py
    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_smoke.py --chart-class ColumnChart

This needs a Datawrapper token and uses API credits (one chart). It never runs
in CI. Run it once with a real token before a release (``make live-smoke``). See
``scripts/live_harness.py`` for the safety rules: the chart is titled "(safe to
delete)", always deleted, and the first 402 stops the run.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import live_check_defaults  # noqa: E402
import live_harness  # noqa: E402
import pandas as pd  # noqa: E402

from datawrapper import Datawrapper, get_chart  # noqa: E402
from datawrapper.charts.base import BaseChart  # noqa: E402
from datawrapper.exceptions import FailedRequestError  # noqa: E402
from tests.registry import ChartEntry  # noqa: E402

TITLE = "live smoke"
CHANGED_TITLE = "live smoke changed (safe to delete)"
CHANGED_AGAIN_TITLE = "live smoke changed again (safe to delete)"
CHANGED_INTRO = "Changed by the live smoke check."

# Asks a web address for its HTTP status. Tests replace it.
Fetcher = Callable[[str], int]


@dataclass
class StepResult:
    """The outcome of one step.

    Attributes:
        name: A short name for the step.
        status: ``"ok"``, ``"failed"`` or ``"skipped"``.
        detail: A plain note: the HTTP status, or what went wrong.
    """

    name: str
    status: str
    detail: str = ""


def fetch_status(url: str) -> int:
    """Ask a public web address for its HTTP status with the ``curl`` program.

    Curl is left to introduce itself in its usual way, as in
    ``scripts/capture_sample.py``. A refusal is reported, never worked around.

    Args:
        url: The address to ask.

    Returns:
        The HTTP status code, or 0 if curl could not get an answer.

    Example:
        >>> fetch_status("https://datawrapper.dwcdn.net/wNjD0/")  # doctest: +SKIP
        200
    """
    command = [
        "curl",
        "--silent",
        "--output",
        "/dev/null",
        "--location",
        "--max-time",
        "30",
        "--write-out",
        "%{http_code}",
        url,
    ]
    try:
        result = subprocess.run(  # noqa: S603
            command, capture_output=True, check=False
        )
    except FileNotFoundError:
        return 0
    text = result.stdout.decode("utf-8", errors="replace").strip()
    return int(text) if text.isdigit() else 0


def describe(error: Exception) -> str:
    """Say what went wrong in one plain line, keeping the HTTP status.

    Args:
        error: The error a step raised.

    Returns:
        A short text that never contains the access token.

    Example:
        >>> describe(ValueError("no chart"))
        'ValueError: no chart'
    """
    text = f"{type(error).__name__}: {error}"
    return text[:300]


class SmokeRun:
    """Walks one chart through its life and records each step.

    Args:
        live: An open session with a budget of at least 1.
        entry: The registry entry for the chart class to test.
        csv: The data as text.
        fetch: How to ask a public web address for its status.

    Example:
        >>> SmokeRun.__name__
        'SmokeRun'
    """

    def __init__(
        self,
        live: live_harness.LiveSession,
        entry: ChartEntry,
        csv: str,
        fetch: Fetcher = fetch_status,
    ) -> None:
        """Remember what to test. Nothing is sent yet.

        Args:
            live: An open session with a budget of at least 1.
            entry: The registry entry for the chart class to test.
            csv: The data as text.
            fetch: How to ask a public web address for its status.
        """
        self.live = live
        self.entry = entry
        self.csv = csv
        self.fetch = fetch
        self.results: list[StepResult] = []
        self.chart_id = ""
        self.public_url = ""
        self.chart: BaseChart | None = None
        self._broken = False

    def _step(self, name: str, action: Callable[[], str]) -> None:
        """Run one step, record it, and skip the rest after a failure.

        Args:
            name: A short name for the step.
            action: Does the work and returns a short note, or raises.

        Raises:
            LiveError: If the budget is used up. The run stops.
            OutOfCreditsError: If Datawrapper answered 402. The run stops.
        """
        if self._broken:
            self.results.append(StepResult(name, "skipped"))
            return
        try:
            note = action()
        except live_harness.LiveError:
            raise
        except FailedRequestError as error:
            if error.status_code == 402:
                raise live_harness.OutOfCreditsError(
                    "Datawrapper says: Insufficient API credits (402). Stopping. "
                    "Nothing was retried."
                ) from None
            self._broken = True
            self.results.append(StepResult(name, "failed", describe(error)))
            return
        except Exception as error:  # noqa: BLE001 - any failure is a failed step
            self._broken = True
            self.results.append(StepResult(name, "failed", describe(error)))
            return
        self.results.append(StepResult(name, "ok", note))

    def _create(self) -> str:
        """Create the throwaway chart through the library.

        Returns:
            A note with the new chart id.

        Raises:
            LiveError: If the budget is used up.
        """
        self.live.reserve_chart()
        frame = pd.read_csv(StringIO(self.csv), sep=None, engine="python")
        chart = self.entry.chart_class(
            title=f"{TITLE} {live_harness.SUFFIX}", data=frame
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            chart.create()
        assert chart.chart_id
        self.chart_id = chart.chart_id
        self.live.adopt_chart(self.chart_id)
        self.chart = chart
        return self.chart_id

    def _chart(self) -> BaseChart:
        """Give the chart made by the create step.

        Returns:
            The chart.

        Raises:
            AssertionError: If the create step has not run.
        """
        assert self.chart is not None, "the chart has not been created"
        return self.chart

    def _update(self) -> str:
        """Change the title and intro and send them with ``update()``.

        Returns:
            A short note.
        """
        chart = self._chart()
        chart.title = CHANGED_TITLE
        chart.intro = CHANGED_INTRO
        chart.update()
        return "title and intro changed"

    def _read_back(self, title: str, intro: str) -> str:
        """Read the chart with ``get_chart`` and check the changes stuck.

        Args:
            title: The title it should have.
            intro: The intro it should have.

        Returns:
            A short note.

        Raises:
            AssertionError: If Datawrapper did not keep the change.
        """
        got = get_chart(self.chart_id)
        if type(got) is not self.entry.chart_class:
            raise AssertionError(
                f"read back as {type(got).__name__}, not {self.entry.name}"
            )
        if got.title != title or got.intro != intro:
            raise AssertionError(
                f"expected title {title!r} and intro {intro!r}, "
                f"got {got.title!r} and {got.intro!r}"
            )
        return "title and intro kept"

    def _update_after_get(self) -> str:
        """Fetch the chart with ``get()``, change the title and ``update()`` it.

        Returns:
            A short note.
        """
        got = self.entry.chart_class.get(self.chart_id)
        got.title = CHANGED_AGAIN_TITLE
        got.update()
        return "title changed"

    def _publish(self) -> str:
        """Publish the chart and note its public address.

        Returns:
            A short note.

        Raises:
            AssertionError: If Datawrapper gives no public address.
        """
        self._chart().publish()
        self.public_url = str(self._public_url())
        if not self.public_url:
            raise AssertionError("Datawrapper gave no public URL")
        return self.public_url

    def _public_url(self) -> str:
        """Ask Datawrapper for the chart's public address.

        Returns:
            The address, or an empty string if there is none.
        """
        client = Datawrapper(access_token=os.getenv(live_harness.TOKEN_VARIABLE))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            info = client.get_chart(self.chart_id)
        return str(info.get("publicUrl") or "")

    def _public_page(self) -> str:
        """Check the public page answers.

        Returns:
            The HTTP status.

        Raises:
            AssertionError: If the page does not answer 200.
        """
        status = self.fetch(self.public_url)
        if status != 200:
            raise AssertionError(f"{self.public_url} answered {status}")
        return f"HTTP {status}"

    def _delete(self) -> str:
        """Delete the chart and confirm it is gone.

        Returns:
            A short note.

        Raises:
            AssertionError: If the chart is still there.
        """
        left = self.live.delete_all()
        if left:
            raise AssertionError(f"could not delete {', '.join(left)}")
        return "gone (404)"

    def run(self) -> list[StepResult]:
        """Run every step in order.

        Returns:
            One result per step.

        Raises:
            OutOfCreditsError: If Datawrapper answered 402.
        """
        self._step("create", self._create)
        self._step("update", self._update)
        self._step("read back", lambda: self._read_back(CHANGED_TITLE, CHANGED_INTRO))
        self._step("get then update", self._update_after_get)
        self._step(
            "read back again",
            lambda: self._read_back(CHANGED_AGAIN_TITLE, CHANGED_INTRO),
        )
        self._step("publish", self._publish)
        self._step("public page", self._public_page)
        # Delete even after a failure, so the chart never stays behind.
        self._broken = False
        if self.chart_id:
            self._step("delete", self._delete)
        else:
            self.results.append(StepResult("delete", "skipped"))
        return self.results


def format_table(results: list[StepResult]) -> str:
    """Lay the results out as a plain table.

    Args:
        results: The step results.

    Returns:
        The table text, one line per step.

    Example:
        >>> print(format_table([StepResult("create", "ok", "abc12")]))
        step             result   detail
        create           ok       abc12
    """
    lines = [f"{'step':<16} {'result':<8} detail"]
    lines += [f"{r.name:<16} {r.status:<8} {r.detail}".rstrip() for r in results]
    return "\n".join(lines)


def main(
    argv: list[str] | None = None,
    transport: live_harness.Transport | None = None,
    fetch: Fetcher = fetch_status,
) -> int:
    """Run the command line tool.

    Arguments are read before anything touches Datawrapper, so ``--help`` and a
    mistyped option never spend credits.

    Args:
        argv: Command line words, without the program name. ``None`` means none;
            the ``__main__`` block passes the real ones.
        transport: A replacement for the real web layer (used by tests).
        fetch: How to ask a public web address for its status (used by tests).

    Returns:
        0 if every step worked, 1 if any step failed or on another error, 2 without
        ``--yes`` or when Datawrapper is out of credits.

    Example:
        >>> import pytest
        >>> with pytest.raises(SystemExit) as stop:
        ...     main(argv=["--surprise"])
        >>> stop.value.code
        2
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--chart-class",
        default="BarChart",
        help="A registered chart class to test (default BarChart).",
    )
    live_harness.add_yes_argument(parser)
    args = parser.parse_args(argv if argv is not None else [])
    if not live_harness.require_yes(
        args.yes,
        "create, update, publish and delete 1 throwaway chart on Datawrapper",
    ):
        return 2
    run: SmokeRun | None = None
    try:
        entry = live_check_defaults.find_entry(args.chart_class)
        csv = live_check_defaults.read_text(live_check_defaults.default_csv(entry))
        with live_harness.LiveSession(
            budget=1, transport=transport, confirmed=args.yes
        ) as live:
            run = SmokeRun(live, entry, csv, fetch)
            run.run()
    except live_harness.LiveError as error:
        if run and run.results:
            print(format_table(run.results))
        return live_harness.report_error(error)
    assert run is not None
    results = run.results
    print(format_table(results))
    failed = [r.name for r in results if r.status == "failed"]
    if failed:
        print(f"FAILED: {', '.join(failed)}")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
