"""Ask Datawrapper whether a chart class's default settings change the picture.

For one chart class it makes a throwaway chart with sample data and draws it
twice: A with nothing saved (Datawrapper's own defaults), and B with the
settings the library writes for a brand new chart. It prints SAME or DIFFERENT.
If DIFFERENT, it makes a second chart and saves the library's settings one at a
time, in order, and lists each setting that changed the picture when it was
added. Settings can interact, so treat the list as a strong hint.

Usage::

    DATAWRAPPER_ACCESS_TOKEN=... uv run python scripts/live_check_defaults.py ColumnChart
    uv run python scripts/live_check_defaults.py ScatterPlot --csv my-data.csv

This needs a Datawrapper token and uses API credits (one chart if SAME, two if
DIFFERENT). It never runs in CI.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import live_harness  # noqa: E402
import pandas as pd  # noqa: E402

from datawrapper.charts.models.settings import SettingsReader  # noqa: E402
from tests.registry import ENTRIES, ChartEntry  # noqa: E402

# A setting is a section name and a key, such as ("visualize", "base-color").
# The whole axes section is one setting, ("axes", "").
Setting = tuple[str, str]


def find_entry(name: str) -> ChartEntry:
    """Find a registered chart class by name.

    Args:
        name: A class name such as ``ColumnChart`` (capitals do not matter).

    Returns:
        The registry entry.

    Raises:
        live_harness.LiveError: If no class has that name.

    Example:
        >>> find_entry("columnchart").name
        'ColumnChart'
    """
    for entry in ENTRIES:
        if entry.name.lower() == name.lower():
            return entry
    known = ", ".join(entry.name for entry in ENTRIES)
    raise live_harness.LiveError(f"No chart class named {name}. Known classes: {known}")


def default_csv(entry: ChartEntry) -> Path:
    """Pick the first sample data file for a chart class.

    Args:
        entry: The registry entry.

    Returns:
        A path under ``tests/samples/<folder>/``.

    Raises:
        live_harness.LiveError: If the class has no sample data.
    """
    files = sorted(entry.sample_dir.glob("*.csv")) or sorted(
        entry.sample_dir.glob("*.markers")
    )
    if not files:
        raise live_harness.LiveError(f"No sample .csv for {entry.name}. Pass --csv.")
    return files[0]


def read_text(path: Path) -> str:
    """Read a data file.

    Args:
        path: The CSV file.

    Returns:
        The file text.

    Raises:
        live_harness.LiveError: If the file cannot be read.
    """
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise live_harness.LiveError(f"Could not read {path}: {exc}") from None


def library_defaults(
    entry: ChartEntry, csv: str
) -> tuple[dict[str, object], dict[str, object]]:
    """Get what the library saves for a brand new chart.

    Args:
        entry: The registry entry.
        csv: The data as text (comma or tab separated). A locator map's marker
            file is not read: its settings do not depend on it.

    Returns:
        The ``visualize`` settings and the ``axes`` settings (empty if none).
    """
    from io import StringIO

    table = {}
    if entry.chart_type not in entry.chart_class.text_data_chart_types:
        table["data"] = pd.read_csv(StringIO(csv), sep=None, engine="python")
    saved = entry.chart_class(title="defaults check", **table).serialize_model()
    metadata = SettingsReader(saved).section("metadata")
    return (
        dict(metadata.section("visualize").as_dict()),
        dict(metadata.section("axes").as_dict()),
    )


def settings_to_try(
    visualize: dict[str, object], axes: dict[str, object]
) -> list[Setting]:
    """List the settings to add one at a time.

    Args:
        visualize: The library's visualize settings.
        axes: The library's axes settings.

    Returns:
        One entry per visualize key, plus one for the axes section if present.

    Example:
        >>> settings_to_try({"a": 1, "b": 2}, {"x": "col"})
        [('visualize', 'a'), ('visualize', 'b'), ('axes', '')]
    """
    found = [("visualize", key) for key in visualize]
    if axes:
        found.append(("axes", ""))
    return found


def find_changing_settings(
    settings: list[Setting],
    apply: Callable[[Setting], None],
    render: Callable[[], str],
    start: str,
) -> list[Setting]:
    """Add settings one at a time and note which ones change the picture.

    Args:
        settings: The settings to add, in order.
        apply: Saves one setting on the chart.
        render: Draws the chart and returns its fingerprint.
        start: The fingerprint before anything was added.

    Returns:
        The settings whose addition changed the picture.

    Example:
        >>> seen = []
        >>> find_changing_settings(
        ...     [("visualize", "a"), ("visualize", "b")],
        ...     seen.append,
        ...     lambda: "x" if len(seen) < 2 else "y",
        ...     "x",
        ... )
        [('visualize', 'b')]
    """
    changed = []
    previous = start
    for setting in settings:
        apply(setting)
        picture = render()
        if picture != previous:
            changed.append(setting)
        previous = picture
    return changed


def run(
    live: live_harness.LiveSession, entry: ChartEntry, csv: str
) -> tuple[str, str, list[Setting]]:
    """Compare nothing saved with the library's defaults, and bisect if needed.

    Args:
        live: An open session (needs a budget of 2 for a DIFFERENT result).
        entry: The registry entry.
        csv: The data as text.

    Returns:
        The A fingerprint, the B fingerprint, and the settings that changed the
        picture (empty when A and B match).
    """
    visualize, axes = library_defaults(entry, csv)
    chart_id = live.create_chart(entry.chart_type, csv, label=f"{entry.name} defaults")
    if entry.chart_type in entry.chart_class.text_data_chart_types:
        live.patch_metadata(chart_id, "data", {"json": True})
    picture_a = live.render_hash(chart_id)
    if visualize:
        live.set_visualize(chart_id, visualize)
    if axes:
        live.patch_metadata(chart_id, "axes", axes)
    picture_b = live.render_hash(chart_id)
    if picture_a == picture_b:
        return picture_a, picture_b, []

    second = live.create_chart(
        entry.chart_type, csv, label=f"{entry.name} defaults walk"
    )
    if entry.chart_type in entry.chart_class.text_data_chart_types:
        live.patch_metadata(second, "data", {"json": True})

    def apply(setting: Setting) -> None:
        section, key = setting
        if section == "axes":
            live.patch_metadata(second, "axes", axes)
        else:
            live.set_visualize(second, {key: visualize[key]})

    changed = find_changing_settings(
        settings_to_try(visualize, axes),
        apply,
        lambda: live.render_hash(second),
        picture_a,
    )
    return picture_a, picture_b, changed


def main(
    argv: list[str] | None = None, transport: live_harness.Transport | None = None
) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.
        transport: A replacement for the real web layer (used by tests).

    Returns:
        0 on success (SAME or DIFFERENT), 1 on an error, 2 without ``--yes`` or
        when out of credits.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("classname", help="A chart class, such as ColumnChart.")
    parser.add_argument("--csv", type=Path, help="Data to use instead of a sample.")
    parser.add_argument(
        "--budget",
        type=int,
        default=2,
        help="How many charts this run may create (default 2, the most it needs).",
    )
    live_harness.add_yes_argument(parser)
    args = parser.parse_args(argv)
    if not live_harness.require_yes(
        args.yes,
        f"create up to {args.budget} throwaway chart(s), change their settings, "
        "draw them, then delete them",
    ):
        return 2
    try:
        entry = find_entry(args.classname)
        path = args.csv or default_csv(entry)
        csv = read_text(path)
        with live_harness.LiveSession(
            budget=args.budget, transport=transport, confirmed=args.yes
        ) as live:
            picture_a, picture_b, changed = run(live, entry, csv)
    except live_harness.LiveError as error:
        return live_harness.report_error(error)
    print(f"{entry.name}  data: {path.name}")
    print(f"A (nothing saved)      {picture_a}")
    print(f"B (library defaults)   {picture_b}")
    if picture_a == picture_b:
        print("SAME")
        return 0
    print("DIFFERENT. Settings that changed the picture when added:")
    for section, key in changed:
        print(f"  {section}.{key}" if key else f"  {section} (whole section)")
    if not changed:
        print("  none on their own; the change comes from settings working together.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
