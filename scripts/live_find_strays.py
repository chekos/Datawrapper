"""Find (and optionally delete) throwaway charts left behind by live checks.

Every chart the live-check scripts make is titled ending in ``(safe to delete)``.
This script lists the charts with that ending. With ``--delete`` it removes them
and confirms each is gone. It prints only chart ids and titles, and it never
touches a chart whose title does not end that way.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_find_strays.py
    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_find_strays.py --delete --yes

Only the newest 100 matches are looked at. If 100 are found, run it again after
deleting. This needs a Datawrapper token. Deleting charts costs no credits, but it
changes the account, so ``--delete`` needs ``--yes``. Listing needs neither.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live_harness

PAGE_SIZE = 100


def is_stray(title: object) -> bool:
    """Say whether a chart title marks a throwaway chart.

    Args:
        title: The chart title.

    Returns:
        True only if the title ends with ``(safe to delete)``.

    Example:
        >>> is_stray("probe (safe to delete)"), is_stray("safe to delete me")
        (True, False)
    """
    return isinstance(title, str) and title.rstrip().endswith(live_harness.SUFFIX)


def find_strays(transport: live_harness.Transport) -> list[dict[str, str]]:
    """Ask Datawrapper for throwaway charts.

    Args:
        transport: How to talk to Datawrapper.

    Returns:
        A list of ``{"id": ..., "title": ...}`` for charts that pass :func:`is_stray`.

    Raises:
        live_harness.LiveError: If the listing fails.
    """
    reply = transport.request(
        "GET",
        "/charts",
        params={
            "search": "safe to delete",
            "limit": PAGE_SIZE,
            "order": "DESC",
            "orderBy": "createdAt",
        },
    )
    if reply.status != 200:
        raise live_harness.LiveError(
            f"Listing charts failed with {reply.status}: {reply.message}"
        )
    rows = reply.json().get("list", [])
    return [
        {"id": str(row["id"]), "title": str(row["title"])}
        for row in rows
        if is_stray(row.get("title"))
    ]


def delete_strays(
    transport: live_harness.Transport, strays: list[dict[str, str]]
) -> list[str]:
    """Delete throwaway charts and confirm each is gone.

    A chart is only deleted if its title still passes :func:`is_stray`.

    Args:
        transport: How to talk to Datawrapper.
        strays: Charts from :func:`find_strays`.

    Returns:
        The ids that are still there after the delete.
    """
    remaining = []
    for chart in strays:
        if not is_stray(chart["title"]):
            remaining.append(chart["id"])
            continue
        transport.request("DELETE", f"/charts/{chart['id']}")
        if transport.request("GET", f"/charts/{chart['id']}").status != 404:
            remaining.append(chart["id"])
    return remaining


def main(
    argv: list[str] | None = None, transport: live_harness.Transport | None = None
) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.
        transport: A replacement for the real web layer (used by tests).

    Returns:
        0 on success, 1 if a chart could not be deleted or an error occurred, 2 for
        ``--delete`` without ``--yes``.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--delete", action="store_true", help="Delete what is found.")
    live_harness.add_yes_argument(parser)
    args = parser.parse_args(argv)
    if args.delete and not live_harness.require_yes(
        args.yes, "list, then delete, every throwaway chart found"
    ):
        return 2
    try:
        transport = transport or live_harness.RequestsTransport.from_environment()
        strays = find_strays(transport)
        print(f"throwaway charts found: {len(strays)}")
        for chart in strays:
            print(f"  {chart['id']}  {chart['title']}")
        if args.delete and strays:
            remaining = delete_strays(transport, strays)
            print(f"deleted: {len(strays) - len(remaining)}")
            if remaining:
                print(f"could not delete: {', '.join(remaining)}")
                return 1
    except live_harness.LiveError as error:
        return live_harness.report_error(error)
    return 0


if __name__ == "__main__":
    sys.exit(main())
