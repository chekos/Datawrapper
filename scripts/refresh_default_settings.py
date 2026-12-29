"""Refresh the snapshot of Datawrapper's own default chart settings.

The snapshot lives in ``tests/fixtures/datawrapper_default_settings.json``. It
records, for every chart type Datawrapper lists, the settings a brand new chart
of that type starts with (the ``defaultMetadata`` of its definition). An offline
test compares the library's defaults with it.

This script only reads from Datawrapper. It creates no charts and uses no
credits. Datawrapper has deprecated ``GET /v3/visualizations``, which lists only
the types every user can use. This script reads
``GET /v3/workspaces/{slug}/visualizations`` instead, which also lists types that
a workspace has early access to, such as ``waterfall`` and ``dual-axis``. It reads the API token from the ``DATAWRAPPER_ACCESS_TOKEN``
environment variable and never prints it.

Examples:
    Refresh the snapshot, reading the token from a ``.env`` file::

        uv run --env-file .env python scripts/refresh_default_settings.py

    Show what would change without writing the file::

        uv run --env-file .env python scripts/refresh_default_settings.py --dry-run

    Use a specific workspace instead of the first one on the account::

        uv run --env-file .env python scripts/refresh_default_settings.py --workspace SLUG
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

API_ROOT = "https://api.datawrapper.de/v3"
SNAPSHOT_PATH = (
    Path(__file__).resolve().parent.parent
    / "tests"
    / "fixtures"
    / "datawrapper_default_settings.json"
)
TOKEN_VARIABLE = "DATAWRAPPER_ACCESS_TOKEN"  # noqa: S105 - Names the variable, not a secret.
NOTE = (
    "Datawrapper's own default settings for each chart type, from "
    "GET /v3/workspaces/{slug}/visualizations/{id} (defaultMetadata). Refresh with "
    "scripts/refresh_default_settings.py."
)


def fetch_json(session: requests.Session, path: str) -> Any:  # noqa: ANN401 - Any JSON
    """Fetch one JSON document from the Datawrapper API.

    Args:
        session: A session that already carries the authorization header.
        path: The part of the address after ``/v3``, such as ``/me``.

    Returns:
        The decoded JSON body.

    Examples:
        >>> # fetch_json(session, f"/workspaces/{workspace}/visualizations")  # doctest: +SKIP
    """
    response = session.get(f"{API_ROOT}{path}", timeout=30)
    response.raise_for_status()
    return response.json()


def find_workspace(session: requests.Session) -> str:
    """Find the slug of the account's first workspace.

    Args:
        session: A session that already carries the authorization header.

    Returns:
        The workspace slug, such as ``"XphsSLAUvT"``.

    Raises:
        SystemExit: If the account has no workspaces.

    Examples:
        >>> # find_workspace(session)  # doctest: +SKIP
    """
    me = fetch_json(session, "/me")
    workspaces = me.get("workspaces") or []
    if not workspaces:
        raise SystemExit("This account has no workspaces. Pass --workspace SLUG.")
    return str(workspaces[0]["slug"])


def plain_title(definition: dict[str, Any]) -> str:
    """Pick a plain-text title out of a chart type definition.

    Args:
        definition: One chart type definition from the API.

    Returns:
        The title as a string, falling back to the type's id.

    Examples:
        >>> plain_title({"id": "d3-bars", "title": "Bar chart"})
        'Bar chart'
        >>> plain_title({"id": "d3-bars", "title": None})
        'd3-bars'
    """
    title = definition.get("title")
    return title if isinstance(title, str) and title else str(definition["id"])


def build_snapshot(
    session: requests.Session, fetched_on: str, workspace: str
) -> dict[str, Any]:
    """Fetch every chart type and keep only the parts the tests need.

    Args:
        session: A session that already carries the authorization header.
        fetched_on: The date to record in the note, as ``YYYY-MM-DD``.
        workspace: The workspace slug whose chart types to read.

    Returns:
        A dictionary with a ``note`` and a ``types`` mapping from type id to
        its id, title, namespace and default settings.

    Examples:
        >>> # build_snapshot(session, "2026-01-01", "SLUG")  # doctest: +SKIP
    """
    listing = fetch_json(session, f"/workspaces/{workspace}/visualizations")
    entries = listing["list"] if isinstance(listing, dict) else listing
    types: dict[str, dict[str, Any]] = {}
    for entry in entries:
        type_id = entry["id"]
        definition = fetch_json(
            session, f"/workspaces/{workspace}/visualizations/{type_id}"
        )
        types[type_id] = {
            "id": definition["id"],
            "title": plain_title(definition),
            "namespace": definition.get("namespace"),
            "defaultMetadata": definition.get("defaultMetadata", {}),
        }
    return {"note": f"{NOTE} Fetched {fetched_on}.", "types": types}


def render(snapshot: dict[str, Any]) -> str:
    """Write a snapshot as stable text: sorted keys, indented, one final newline.

    Args:
        snapshot: The snapshot dictionary.

    Returns:
        The text to store in the file.

    Examples:
        >>> render({"b": 1, "a": 2}).startswith("{")
        True
    """
    return json.dumps(snapshot, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def flatten(value: object, prefix: str = "") -> dict[str, object]:
    """Flatten nested dictionaries into dotted keys.

    Args:
        value: A setting value, possibly a nested dictionary.
        prefix: The dotted path so far.

    Returns:
        A flat mapping from dotted key to value. Empty dictionaries count as values.

    Examples:
        >>> flatten({"a": {"b": 1}, "c": 2})
        {'a.b': 1, 'c': 2}
    """
    if isinstance(value, dict) and value:
        flat: dict[str, object] = {}
        for key, inner in value.items():
            flat.update(flatten(inner, f"{prefix}{key}."))
        return flat
    return {prefix[:-1]: value}


def summarize_changes(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Describe, in short lines, what differs between two snapshots.

    Args:
        old: The snapshot currently on disk.
        new: The freshly fetched snapshot.

    Returns:
        Plain-language lines. Empty if only the fetch date differs or nothing does.

    Examples:
        >>> summarize_changes({"types": {"a": {}}}, {"types": {"a": {}, "b": {}}})
        ['Types added: b']
    """
    old_types, new_types = old.get("types", {}), new.get("types", {})
    lines: list[str] = []
    added = sorted(set(new_types) - set(old_types))
    removed = sorted(set(old_types) - set(new_types))
    if added:
        lines.append(f"Types added: {', '.join(added)}")
    if removed:
        lines.append(f"Types removed: {', '.join(removed)}")
    for type_id in sorted(set(old_types) & set(new_types)):
        before = flatten(old_types[type_id].get("defaultMetadata", {}))
        after = flatten(new_types[type_id].get("defaultMetadata", {}))
        changed = sorted(
            k for k in before.keys() & after.keys() if before[k] != after[k]
        )
        gone = sorted(before.keys() - after.keys())
        new_keys = sorted(after.keys() - before.keys())
        if changed or gone or new_keys:
            lines.append(
                f"{type_id}: {len(changed)} settings changed, "
                f"{len(new_keys)} added, {len(gone)} removed"
            )
            lines.extend(
                f"  changed {k}: {before[k]!r} -> {after[k]!r}" for k in changed
            )
            lines.extend(f"  added {k}" for k in new_keys)
            lines.extend(f"  removed {k}" for k in gone)
        elif {
            k: v for k, v in old_types[type_id].items() if k != "defaultMetadata"
        } != {k: v for k, v in new_types[type_id].items() if k != "defaultMetadata"}:
            lines.append(f"{type_id}: title or namespace changed")
    return lines


def main(argv: list[str] | None = None) -> int:
    """Refresh the snapshot file.

    Args:
        argv: Command-line arguments. Defaults to ``sys.argv[1:]``.

    Returns:
        The process exit code: 0 on success, 1 if the token is missing.

    Examples:
        >>> # main(["--dry-run"])  # doctest: +SKIP
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the changes without writing the file.",
    )
    parser.add_argument(
        "--workspace",
        help="Workspace slug to read. Defaults to the first workspace on the account.",
    )
    args = parser.parse_args(argv)

    token = os.environ.get(TOKEN_VARIABLE)
    if not token:
        print(f"Set {TOKEN_VARIABLE} first. The token is only read, never printed.")
        return 1

    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {token}"
    today = datetime.now(UTC).date().isoformat()
    workspace = args.workspace or find_workspace(session)
    new = build_snapshot(session, today, workspace)

    old = json.loads(SNAPSHOT_PATH.read_text()) if SNAPSHOT_PATH.exists() else {}
    changes = summarize_changes(old, new)
    if old and not changes:
        print("Nothing changed. The snapshot is already up to date.")
        return 0

    print(f"{len(new['types'])} chart types.")
    print("\n".join(changes) if old else "Created a new snapshot.")
    if args.dry_run:
        print("Dry run: the file was not written.")
        return 0
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(render(new))
    print(f"Wrote {SNAPSHOT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
