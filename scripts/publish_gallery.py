"""Publish gallery examples to Datawrapper, and record what was published.

Each example in ``docs/gallery/examples/`` has one live chart, listed in
``docs/gallery/published.json``. This tool runs an example, saves the result into its
live chart, publishes it, saves a new thumbnail and updates the list.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/publish_gallery.py --yes
    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/publish_gallery.py area/migration --yes
    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/publish_gallery.py bar/new --new --yes

With no names it takes every example whose live chart is out of date. An example that has
a live chart always updates that chart, so running the tool twice never makes a second
one. An example with no live chart is refused unless ``--new`` is given, because a new
chart uses an API credit and stays in the account.

Before a chart is changed, its old settings and data are saved in ``--backup-dir``.
Datawrapper keeps any setting that a save leaves out, so settings the example no longer
has are cleared. Otherwise a leftover could change the picture.

It needs a Datawrapper token and never runs in CI. The rules in
``scripts/live_harness.py`` apply: nothing is sent without ``--yes``, the token is never
printed, and the first 402 ("Insufficient API credits") stops the run.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import tempfile
import warnings
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parent.parent
for _folder in (ROOT, ROOT / "scripts"):
    if str(_folder) not in sys.path:
        sys.path.append(str(_folder))

import gallery  # noqa: E402
import live_harness  # noqa: E402

from datawrapper.charts import LocatorMap  # noqa: E402
from datawrapper.charts.base import BaseChart  # noqa: E402
from datawrapper.charts.models.settings import (  # noqa: E402
    JsonObject,
    writable_section,
)
from datawrapper.charts.removals import SavedSettings  # noqa: E402
from datawrapper.exceptions import FailedRequestError  # noqa: E402

DEFAULT_BACKUP_DIR = Path(tempfile.gettempdir()) / "gallery-backups"
THUMBNAIL_WIDTH = 600


def choose(names: list[str], *, allow_new: bool) -> list[gallery.GalleryExample]:
    """Pick the examples to publish.

    Args:
        names: Examples such as ``"area/migration"``. Empty means every example whose
            live chart is out of date.
        allow_new: Whether an example with no live chart may be chosen.

    Returns:
        The examples.

    Raises:
        GalleryError: If a name is unknown, or has no live chart and ``allow_new`` is
            false.

    Example:
        >>> [e.key for e in choose(["area/migration"], allow_new=False)]
        ['area/migration']
    """
    if not names:
        return [
            example
            for example in gallery.find_examples(gallery.EXAMPLES)
            if example.published and example.published.out_of_date
        ]
    chosen = [gallery.load_example(gallery.EXAMPLES / f"{name}.py") for name in names]
    unpublished = [example.key for example in chosen if not example.published]
    if unpublished and not allow_new:
        raise gallery.GalleryError(
            f"No live chart yet: {', '.join(unpublished)}. Add --new to create one. "
            "It uses an API credit and stays in the account."
        )
    return chosen


def back_up(live: live_harness.LiveSession, chart_id: str, folder: Path) -> JsonObject:
    """Save a chart's current settings and data before it is changed.

    Args:
        live: The session with Datawrapper.
        chart_id: The chart.
        folder: Where to save the two files.

    Returns:
        The chart's current ``metadata``.

    Raises:
        GalleryError: If the chart or its data cannot be read.

    Example:
        >>> back_up(live, "sBGlG", Path("/tmp/backups"))  # doctest: +SKIP
    """
    saved = live.transport.request("GET", f"/charts/{chart_id}")
    data = live.transport.request("GET", f"/charts/{chart_id}/data")
    if saved.status != 200 or data.status != 200:
        raise gallery.GalleryError(
            f"Could not read chart {chart_id} (Datawrapper answered {saved.status} and "
            f"{data.status}), so it was not changed."
        )
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{chart_id}.json").write_bytes(saved.content)
    (folder / f"{chart_id}.csv").write_bytes(data.content)
    return cast("JsonObject", saved.json()["metadata"])


def replace_chart(chart: BaseChart, chart_id: str, metadata: JsonObject) -> None:
    """Save an example into its live chart, clearing settings it does not have.

    Args:
        chart: The chart the example builds.
        chart_id: The live chart.
        metadata: The live chart's current ``metadata``.

    Returns:
        None.

    Example:
        >>> replace_chart(chart, "sBGlG", metadata)  # doctest: +SKIP
    """
    before: JsonObject = {
        section: metadata[section]
        for section in ("visualize", "axes", "custom")
        if isinstance(metadata.get(section), dict)
    }
    data = metadata.get("data")
    if isinstance(data, dict):
        before["data"] = {
            name: data[name] for name in ("column-format", "changes") if data.get(name)
        }
    # Clear what the live chart has and the example does not. This is worked out here
    # because a table object only knows what it saved itself. The id is set afterwards,
    # because a map without one saves its key column as text, as a new map does.
    new = chart.serialize_model()
    new_metadata = writable_section(new, "metadata")
    chart.chart_id = chart_id
    gone = SavedSettings(chart_id, before).removed_from(new_metadata, {})
    SavedSettings.send_as_null(new_metadata, gone)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        chart._get_client().update_chart(
            chart_id=chart_id,
            title=str(new["title"]),
            chart_type=str(new["type"]),
            theme=str(new["theme"]),
            data=chart.serialize_data(),
            language=str(new["language"]),
            metadata=new_metadata,
        )
        if isinstance(chart, LocatorMap):
            chart._upload_outline(chart._get_client(), chart_id)


def publish(
    example: gallery.GalleryExample,
    live: live_harness.LiveSession,
    backup_dir: Path,
    folder_id: int | None,
) -> gallery.PublishedChart:
    """Publish one example and save its thumbnail.

    Args:
        example: The example.
        live: The session whose budget and ``--yes`` are checked.
        backup_dir: Where to save what the chart held before.
        folder_id: The Datawrapper folder for a new chart, or ``None``.

    Returns:
        The new record for ``published.json``.

    Raises:
        LiveError: If the run was not confirmed or the budget is used up.
        GalleryError: If Datawrapper does not say which version it published.

    Example:
        >>> publish(example, live, Path("/tmp/backups"), None)  # doctest: +SKIP
    """
    live.require_confirmed(f"publish {example.key}")
    chart = gallery.run_example(example)
    fingerprint = gallery.fingerprint(chart)
    # The example ran with the network blocked and a stand-in token. Start afresh.
    chart._client = None
    client = chart._get_client()
    if example.published:
        chart_id = example.published.id
        replace_chart(chart, chart_id, back_up(live, chart_id, backup_dir))
    else:
        live.reserve_chart()
        chart.create(folder_id=folder_id)
        chart_id = str(chart.chart_id)
        print(f"{example.key}: made {chart_id}")
        # Record it now. If a later step fails, trying again updates this chart
        # instead of paying for another one.
        started = gallery.PublishedChart(chart_id, 0, None, True)
        record(example.key, started, gallery.PUBLISHED)
    chart.publish()
    now = client.get(f"{client._CHARTS_URL}/{chart_id}")
    version = now.get("publicVersion") if isinstance(now, dict) else None
    if not isinstance(version, int):
        raise gallery.GalleryError(
            f"Datawrapper did not say which version of {chart_id} was published."
        )
    example.thumbnail_path.parent.mkdir(parents=True, exist_ok=True)
    example.thumbnail_path.write_bytes(
        # Tables with pictures in them can take Datawrapper more than 30 seconds.
        chart.export_png(
            width=THUMBNAIL_WIDTH, height="auto", plain=True, zoom=1, timeout=150
        )
    )
    return gallery.PublishedChart(chart_id, version, fingerprint, False)


def record(key: str, published: gallery.PublishedChart, path: Path) -> None:
    """Write one chart's record into ``published.json``.

    Args:
        key: The example, such as ``"area/migration"``.
        published: The record.
        path: The ``published.json`` file.

    Returns:
        None.

    Example:
        >>> path = Path(tempfile.mkdtemp()) / "published.json"
        >>> _ = path.write_text("{}")
        >>> record("a/b", gallery.PublishedChart("abc12", 2, "f00", False), path)
        >>> json.loads(path.read_text())["a/b"]["version"]
        2
    """
    entries = json.loads(path.read_text(encoding="utf-8"))
    entries[key] = dataclasses.asdict(published)
    text = json.dumps(dict(sorted(entries.items())), indent=2)
    path.write_text(text + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    """Make the command line parser.

    Returns:
        The parser.

    Example:
        >>> build_parser().parse_args(["area/migration"]).names
        ['area/migration']
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "names",
        nargs="*",
        help="examples, such as area/migration (default: every out-of-date chart)",
    )
    parser.add_argument(
        "--new",
        action="store_true",
        help="allow new charts, which use API credits and stay in the account",
    )
    parser.add_argument(
        "--folder-id", type=int, help="the Datawrapper folder for new charts"
    )
    parser.add_argument(
        "--backup-dir",
        type=Path,
        default=DEFAULT_BACKUP_DIR,
        help=f"where to save each chart as it was (default: {DEFAULT_BACKUP_DIR})",
    )
    live_harness.add_yes_argument(parser)
    return parser


def main(
    argv: list[str] | None = None, transport: live_harness.Transport | None = None
) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words, without the program name. ``None`` means none.
        transport: A replacement for the real web layer (used by tests).

    Returns:
        0 on success, 2 without ``--yes`` or when Datawrapper is out of credits, 1 for
        any other error.

    Example:
        >>> main(["no/such-example"])
        error: There is no example no/such-example.
        1
    """
    args = build_parser().parse_args(argv if argv is not None else [])
    try:
        examples = choose(args.names, allow_new=args.new)
    except gallery.GalleryError as error:
        print(f"error: {error}")
        return 1
    new = sum(1 for example in examples if not example.published)
    plan = f"update {len(examples) - new} published charts and create {new} new ones"
    if not live_harness.require_yes(args.yes, plan):
        return 2
    try:
        with live_harness.LiveSession(
            budget=max(1, new), transport=transport, confirmed=args.yes
        ) as live:
            for example in examples:
                published = publish(example, live, args.backup_dir, args.folder_id)
                record(example.key, published, gallery.PUBLISHED)
                print(f"{example.key}: {published.url}")
    except live_harness.LiveError as error:
        return live_harness.report_error(error)
    except FailedRequestError as error:
        print(f"error: Datawrapper answered {error.status_code}. Stopping.")
        return 2 if error.status_code == 402 else 1
    except gallery.GalleryError as error:
        print(f"error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))
