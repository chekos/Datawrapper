"""Capture a test sample from a published Datawrapper example chart.

Datawrapper publishes its own example charts (for instance the ones on the
Academy pages). Each published chart has a public page that carries the chart's
settings and a public link to its data table. This script reads those public
pages with the ``curl`` program and saves them in the shape ``tests/samples/``
uses. No login, API token or credits are involved.

Usage::

    uv run python scripts/capture_sample.py CHART_ID FOLDER NAME [--dry-run] [--out DIR] [--force]

The script is honest about who is asking: it runs plain ``curl`` and does not
change how curl introduces itself. If the site refuses a request, the script
stops with a message. It never tries to get around a refusal.

The page's embedded settings are read as plain text and parsed as JSON. They
are never run as code.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "tests" / "samples"
PUBLIC_HOST = "https://datawrapper.dwcdn.net"

# Account details that must not be saved in a sample.
IDENTIFIER_KEYS = (
    "authorId",
    "organizationId",
    "folderId",
    "workspace",
    "publicUrl",
    "externalData",
    "forkedFrom",
    "readonlyKeys",
)
REQUIRED_KEYS = ("type", "title", "metadata", "publicId")

PROPS_PATTERN = re.compile(
    r'window\.__DW_SVELTE_PROPS__\s*=\s*JSON\.parse\(("(?:[^"\\]|\\.)*")\)'
)


# Settings worth noting in the manifest when a sample sets them.
KEY_SETTINGS = (
    "base-color",
    "color-by-column",
    "compare",
    "custom-area-fills",
    "custom-colors",
    "custom-range-x",
    "custom-range-y",
    "custom-ticks-x",
    "custom-ticks-y",
    "group-by-column",
    "highlighted-series",
    "panels",
    "replace-flags",
    "rules",
    "sort-bars",
)
LEGACY_SOURCE = "not recorded (captured before the manifest existed)"


class CaptureError(Exception):
    """A capture was refused. The message says why, in plain words."""


def fetch(url: str) -> bytes:
    """Download a public web page with the ``curl`` program.

    The arguments are passed as a list, never as a shell string. Curl is left
    to introduce itself in its usual way.

    Args:
        url: The address to download.

    Returns:
        The raw bytes of the response body.

    Raises:
        CaptureError: If curl is missing, or the site refuses or fails the
            request (a 404 for an unpublished chart, a 403 refusal, a timeout).

    Example:
        >>> fetch("https://datawrapper.dwcdn.net/wNjD0/")  # doctest: +SKIP
        b'<!DOCTYPE html>...'
    """
    command = [
        "curl",
        "--silent",
        "--show-error",
        "--fail",
        "--location",
        "--max-time",
        "30",
        url,
    ]
    try:
        result = subprocess.run(  # noqa: S603
            command, capture_output=True, check=False
        )
    except FileNotFoundError as error:
        raise CaptureError("The curl program is not installed.") from error
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise CaptureError(
            f"The request for {url} failed (curl exit code {result.returncode}): "
            f"{detail}. Stopping. If the site refuses scripted requests, do not "
            "work around it; ask Datawrapper or use the bookmarklet route in "
            "tests/samples/README.md."
        )
    return result.stdout


def find_version(stub_page: str, chart_id: str) -> str:
    """Find the published version number in the short redirect page.

    Args:
        stub_page: Text of ``https://datawrapper.dwcdn.net/<id>/``.
        chart_id: The five-character chart ID.

    Returns:
        The version number as text, such as ``"2"``.

    Raises:
        CaptureError: If no version is found, meaning the chart is not
            published.

    Example:
        >>> find_version('<a href="/wNjD0/2/">', "wNjD0")
        '2'
    """
    match = re.search(rf"/{re.escape(chart_id)}/(\d+)/", stub_page)
    if not match:
        raise CaptureError(
            f"Could not find a published version of chart {chart_id}. Is it published?"
        )
    return str(match.group(1))


def read_chart(page: str) -> dict[str, Any]:
    """Pull the chart's settings out of a published page, as text only.

    Args:
        page: Text of the versioned published page.

    Returns:
        The ``chart`` object from the page's embedded properties.

    Raises:
        CaptureError: If the page no longer embeds the properties, or they are
            not what we expect.

    Example:
        >>> inner = json.dumps({"chart": {"type": "d3-bars"}})
        >>> page = "window.__DW_SVELTE_PROPS__ = JSON.parse(" + json.dumps(inner) + ")"
        >>> read_chart(page)
        {'type': 'd3-bars'}
    """
    match = PROPS_PATTERN.search(page)
    if not match:
        raise CaptureError(
            "The page no longer embeds window.__DW_SVELTE_PROPS__. "
            "Datawrapper has changed the page format; this script needs updating."
        )
    try:
        chart = json.loads(json.loads(match.group(1)))["chart"]
    except (ValueError, KeyError, TypeError) as error:
        raise CaptureError(
            "The embedded properties could not be read. "
            "Datawrapper has changed the page format."
        ) from error
    if not isinstance(chart, dict):
        raise CaptureError("The embedded chart is not an object.")
    return chart


def find_identifiers(value: object, path: str = "") -> list[str]:
    """List every place an account identifier key still appears.

    Args:
        value: Nested dicts and lists to search.
        path: Dotted path to this value, used for the report.

    Returns:
        Dotted paths of any remaining identifier keys. Empty when clean.

    Example:
        >>> find_identifiers({"a": {"authorId": 1}, "b": [{"folderId": 2}]})
        ['a.authorId', 'b.0.folderId']
    """
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            here = f"{path}.{key}" if path else str(key)
            if key in IDENTIFIER_KEYS:
                found.append(here)
            found.extend(find_identifiers(child, here))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(
                find_identifiers(child, f"{path}.{index}" if path else str(index))
            )
    return found


def scrub(chart: dict[str, Any]) -> dict[str, Any]:
    """Remove account identifiers from a chart and check none remain.

    The chart's own ``id`` and ``publicId`` are kept, as in the existing
    samples: they are the public ID of a Datawrapper example chart.

    Args:
        chart: The chart object from the page.

    Returns:
        A copy without the identifier keys.

    Raises:
        CaptureError: If any identifier key survives anywhere in the chart.

    Example:
        >>> scrub({"type": "d3-bars", "authorId": 7, "metadata": {}})
        {'type': 'd3-bars', 'metadata': {}}
    """
    clean = {k: v for k, v in chart.items() if k not in IDENTIFIER_KEYS}
    left = find_identifiers(clean)
    if left:
        raise CaptureError(f"Account identifiers remain after cleaning: {left}")
    return clean


def check_table(table: str) -> None:
    r"""Refuse a data table that is empty or is really a web page.

    Args:
        table: The text of ``dataset.csv``.

    Raises:
        CaptureError: If there is no header plus at least one row, or the text
            looks like HTML.

    Example:
        >>> check_table("a,b\n1,2\n")
    """
    if "<html" in table[:500].lower() or "<!doctype" in table[:500].lower():
        raise CaptureError("The data table looks like a web page, not data.")
    if len(table.splitlines()) < 2:
        raise CaptureError("The data table is empty.")


def known_type(folder: str, samples_dir: Path = SAMPLES_DIR) -> str | None:
    """Look up the chart type a sample folder holds, from its existing samples.

    Args:
        folder: Folder name, such as ``"bar"``.
        samples_dir: Where the sample folders live.

    Returns:
        The Datawrapper chart type, or ``None`` for a folder with no samples.

    Example:
        >>> known_type("bar")
        'd3-bars'
        >>> known_type("no_such_folder") is None
        True
    """
    for path in sorted((samples_dir / folder).glob("*.json")):
        with path.open(encoding="utf-8") as handle:
            return str(json.load(handle)["chart"]["crdt"]["data"]["type"])
    return None


def _is_set(value: object) -> bool:
    """Say whether a setting holds a real value (not empty, zero or false).

    Args:
        value: Any setting value.

    Returns:
        True when the value is something other than empty, zero, false or None.

    Example:
        >>> _is_set("a"), _is_set(0), _is_set([]), _is_set(False)
        (True, False, False, False)
    """
    return value not in ("", 0, False, None, [], {})


def _count_leaves(value: object) -> int:
    """Count the leaf settings that hold a real value.

    Args:
        value: Nested dicts and lists of settings.

    Returns:
        How many leaves are set.

    Example:
        >>> _count_leaves({"a": 1, "b": {"c": "", "d": [2, 3]}})
        3
    """
    if isinstance(value, dict):
        return sum(_count_leaves(v) for v in value.values())
    if isinstance(value, list):
        return sum(_count_leaves(v) for v in value)
    return 1 if _is_set(value) else 0


def describe(chart: dict[str, Any]) -> dict[str, Any]:
    """State plain facts about what a sample exercises.

    Args:
        chart: The chart object (``chart.crdt.data`` of a sample).

    Returns:
        A dict with the number of text annotations, range annotations and
        overlays, how many ``visualize`` settings hold a value, and which
        notable settings are set.

    Example:
        >>> chart = {
        ...     "metadata": {
        ...         "visualize": {"text-annotations": {"a": {}}, "sort-bars": True}
        ...     }
        ... }
        >>> describe(chart)["text_annotations"], describe(chart)["key_settings"]
        (1, ['sort-bars'])
    """
    visualize = chart.get("metadata", {}).get("visualize", {})
    return {
        "text_annotations": len(visualize.get("text-annotations") or []),
        "range_annotations": len(visualize.get("range-annotations") or []),
        "overlays": len(visualize.get("overlays") or []),
        "visualize_settings_set": _count_leaves(visualize),
        "key_settings": [key for key in KEY_SETTINGS if _is_set(visualize.get(key))],
    }


def update_manifest(manifest_path: Path, entry: dict[str, Any]) -> None:
    """Add a sample's entry to the manifest, replacing any older one.

    Args:
        manifest_path: Path of ``manifest.json``. Created if missing.
        entry: The sample's entry; its ``path`` is the key.

    Example:
        >>> update_manifest(
        ...     Path("/tmp/none/manifest.json"), {"path": "a/b.json"}
        ... )  # doctest: +SKIP
    """
    if manifest_path.exists():
        samples = json.loads(manifest_path.read_text(encoding="utf-8"))["samples"]
    else:
        samples = []
    samples = [s for s in samples if s["path"] != entry["path"]] + [entry]
    samples.sort(key=lambda s: s["path"])
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps({"samples": samples}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def capture(
    chart_id: str,
    folder: str,
    name: str,
    out_dir: Path = SAMPLES_DIR,
    *,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Capture one published chart as a sample.

    Args:
        chart_id: The five-character ID of a published chart.
        folder: Sample folder, such as ``"bar"``. A new name starts a new class.
        name: Sample name without extension.
        out_dir: Folder that holds the sample folders.
        dry_run: Do every check but write nothing.
        force: Allow replacing an existing sample.

    Returns:
        The manifest entry for the sample. Unless ``dry_run`` is set, it is
        also saved to ``manifest.json`` in ``out_dir``.

    Raises:
        CaptureError: If the capture is refused for any reason.

    Example:
        >>> capture("wNjD0", "bar", "demo", dry_run=True)  # doctest: +SKIP
        {'path': 'bar/demo.json', 'type': 'd3-bars', ...}
    """
    json_path = out_dir / folder / f"{name}.json"
    csv_path = json_path.with_suffix(".csv")
    if not force and (json_path.exists() or csv_path.exists()):
        raise CaptureError(f"{json_path} already exists. Use --force to replace it.")

    base = f"{PUBLIC_HOST}/{chart_id}/"
    version = find_version(fetch(base).decode("utf-8", errors="replace"), chart_id)
    page = fetch(f"{base}{version}/").decode("utf-8", errors="replace")
    chart = read_chart(page)
    missing = [key for key in REQUIRED_KEYS if key not in chart]
    if missing:
        raise CaptureError(f"The embedded chart lacks {missing}; the format changed.")

    expected = known_type(folder, SAMPLES_DIR)
    if expected is None:
        print(
            f"Warning: {folder!r} has no samples yet, so this starts a new chart class.",
            file=sys.stderr,
        )
    elif chart["type"] != expected:
        raise CaptureError(
            f"Chart {chart_id} is type {chart['type']!r}, but the {folder!r} folder "
            f"holds {expected!r} charts."
        )

    chart = scrub(chart)
    table_bytes = fetch(f"{base}{version}/dataset.csv")
    try:
        table = table_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise CaptureError("The data table is not valid UTF-8 text.") from error
    check_table(table)

    entry = {
        "path": f"{folder}/{name}.json",
        "type": chart["type"],
        "source": "Datawrapper published example",
        "source_url": f"{base}{version}/",
        "version": int(version),
        "captured": datetime.now(timezone.utc).date().isoformat(),
        "rows": len(table.splitlines()) - 1,
        "exercises": describe(chart),
    }
    if not dry_run:
        raw = {
            "chart": {
                "crdt": {"data": chart, "timestamps": {}, "pathsToItemArrays": []},
                "clock": "",
            },
            "data": table,
        }
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        csv_path.write_bytes(table_bytes)
        update_manifest(out_dir / "manifest.json", entry)
    return entry


def main(argv: list[str] | None = None) -> int:
    """Run the command line tool.

    Args:
        argv: Command line arguments; defaults to ``sys.argv[1:]``.

    Returns:
        The exit code: 0 on success, 1 when the capture is refused.

    Example:
        >>> main(["--help"])  # doctest: +SKIP
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("chart_id", help="ID of a published chart, such as wNjD0")
    parser.add_argument("folder", help="sample folder, such as bar")
    parser.add_argument("name", help="sample name without extension")
    parser.add_argument("--dry-run", action="store_true", help="check, write nothing")
    parser.add_argument("--out", type=Path, default=SAMPLES_DIR, help="output folder")
    parser.add_argument(
        "--force", action="store_true", help="replace an existing sample"
    )
    args = parser.parse_args(argv)
    try:
        entry = capture(
            args.chart_id,
            args.folder,
            args.name,
            args.out,
            dry_run=args.dry_run,
            force=args.force,
        )
    except CaptureError as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    print(json.dumps(entry, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
