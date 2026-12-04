"""Check that the Datawrapper account still has API credits.

Makes one throwaway chart, deletes it, and prints ``ok``. If Datawrapper says
the credits are gone (HTTP 402), prints that message instead and stops.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_check_credits.py --yes

This needs a Datawrapper token and uses API credits (one chart). It never runs
in CI. Without ``--yes`` it only says what it would do and exits with status 2.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live_harness


def main(
    transport: live_harness.Transport | None = None,
    argv: list[str] | None = None,
) -> int:
    """Create and delete one chart.

    The script takes no options. It still reads its arguments, so ``--help`` prints
    the help and exits without touching Datawrapper, and any other argument is
    refused before a chart is created.

    Args:
        transport: A replacement for the real web layer (used by tests).
        argv: The command line arguments, without the program name. ``None`` means
            none; the ``__main__`` block passes the real ones.

    Returns:
        0 for ``ok``, 2 without ``--yes`` or when out of credits, 1 for any other error.

    Example:
        >>> import pytest
        >>> with pytest.raises(SystemExit) as stop:
        ...     main(argv=["--surprise"])
        >>> stop.value.code
        2
    """
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").split("\n\n", maxsplit=1)[0],
    )
    live_harness.add_yes_argument(parser)
    args = parser.parse_args(argv if argv is not None else [])
    if not live_harness.require_yes(
        args.yes, "create 1 throwaway chart, then delete it"
    ):
        return 2
    try:
        with live_harness.LiveSession(
            budget=1, transport=transport, confirmed=args.yes
        ) as live:
            live.create_chart("column-chart", "a,b\n1,2\n", label="credits check")
    except live_harness.LiveError as error:
        return live_harness.report_error(error)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
