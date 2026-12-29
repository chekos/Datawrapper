"""Round-trip helper that runs real Datawrapper chart exports through a chart class.

The helper loads a real chart export from ``tests/samples/``, builds the chart
object the same way ``Chart.get()`` does (with a mocked API client), writes it
back out with ``serialize_model()``, and compares the result to the original.

It answers three plain questions about every sample:

* **Changed:** was a setting that the class writes back given a different value?
* **Dropped:** was a setting the class clearly understands (it writes that same
  setting for other samples of the same chart type) left out this time?
* **Invented:** did the class add a setting with a meaningful value that the
  original never had?

It also checks that writing the chart a second time gives the same result as
the first, so nothing wobbles from one save to the next.

Differences that are understood and accepted are listed by the caller in
``known_changes``, ``known_dropped`` and ``known_invented``, each with a reason.
Patterns may use ``*`` for any text. Anything unexpected fails with a readable
list of paths and values.
"""

import contextlib
import json
import re
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import Mock, patch

from datawrapper.charts.base import BaseChart
from datawrapper.charts.models.maps import convert_old_map_settings
from datawrapper.charts.models.symbols import convert_old_symbol_settings

SAMPLES_DIR = Path(__file__).parent.parent / "samples"

# The files that hold a sample's data: a table, or a locator map's markers.
DATA_SUFFIXES = (".csv", ".markers")

# Settings the API or the client fill in on their own. They are not chart
# settings, so they are never reported as invented.
# Settings the API stores as ``{id: {...}}`` and the library writes as a list.
ID_KEYED_LISTS = (
    "text-annotations",
    "range-annotations",
    "overlays",
    "custom-area-fills",
)

SERVER_MANAGED_PREFIXES = (
    "metadata.data.",
    "metadata.publish.",
    "metadata.describe.hide-title",
    "metadata.visualize.sharing.url",
)


def sample_names(chart_dir: str) -> list[str]:
    """List the sample names (file stems) available for a chart type.

    Args:
        chart_dir: Folder name under ``tests/samples``, such as ``"area"``.

    Returns:
        Sorted sample names, such as ``["migration", "plastic"]``.

    Example:
        >>> "tate" in sample_names("area")
        True
    """
    return sorted(p.stem for p in (SAMPLES_DIR / chart_dir).glob("*.json"))


def load_sample(chart_dir: str, name: str) -> tuple[dict[str, Any], str]:
    """Load the API-style chart metadata and the CSV data for a sample.

    The table comes from the ``.csv`` file beside the sample when there is one,
    because the ``data`` key in most sample JSON files is only a placeholder
    (``"0-0"``). Without a ``.csv`` file, the JSON's own ``data`` is used.

    Args:
        chart_dir: Folder name under ``tests/samples``.
        name: Sample name without extension.

    Returns:
        A pair of the chart metadata dict and the data: the CSV table, or the
        text of a locator map's ``.markers`` file.

    Example:
        >>> meta, csv = load_sample("area", "tate")
        >>> meta["type"]
        'd3-area'
    """
    folder = SAMPLES_DIR / chart_dir
    with (folder / f"{name}.json").open(encoding="utf-8") as f:
        raw = json.load(f)
    table = raw["data"]
    for suffix in DATA_SUFFIXES:
        path = folder / f"{name}{suffix}"
        if path.exists():
            table = path.read_text(encoding="utf-8")
    return raw["chart"]["crdt"]["data"], table


def build_chart(
    chart_class: type[BaseChart], metadata: dict[str, Any], csv: str
) -> BaseChart:
    """Build a chart through ``chart_class.get()`` with a mocked API client.

    Args:
        chart_class: The chart class to build, such as ``AreaChart``.
        metadata: The API response for the chart.
        csv: The CSV data for the chart.

    Returns:
        The chart object.
    """
    client = Mock()
    client._CHARTS_URL = "https://api.datawrapper.de/v3/charts"
    client.get.side_effect = lambda url: csv if url.endswith("/data") else metadata
    client._get_text.return_value = csv
    with patch("datawrapper.charts.base.Datawrapper", return_value=client):
        # The sample's own ID, which a live chart's saved address contains.
        return chart_class.get(metadata.get("id", "abc12"), access_token="test-token")


def _normalize(value: Any) -> Any:
    """Make equal-in-meaning values compare equal.

    Numeric text and numbers match ("0" and 0), empty dicts and empty lists
    match, lists of dicts with ids become dicts keyed by id, and strings are
    stripped of spaces around list commas.
    """
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        stripped = value.strip()
        try:
            return float(stripped)
        except ValueError:
            return (
                ", ".join(p.strip() for p in stripped.split(","))
                if "," in stripped
                else stripped
            )
    if isinstance(value, list):
        return [_normalize(v) for v in value] if value else {}
    if isinstance(value, dict):
        return {k: _normalize(v) for k, v in value.items()} if value else {}
    return value


def _annotations_as_lists(value: Any) -> Any:
    """Turn the API's id-keyed dicts into plain lists.

    The API stores annotations as ``{id: {...}}``; the library writes a list.
    Both become a list without the ``_index`` bookkeeping field, in the order the
    original listed them. Annotations and overlays also lose their ids; custom
    area fills keep theirs, because the library writes them.
    """
    if isinstance(value, dict):
        out = {}
        for key, child in value.items():
            if key in ID_KEYED_LISTS and isinstance(child, dict):
                ordered = sorted(child.values(), key=lambda a: a.get("_index", 0))
                # Area fills keep their id; annotations and overlays do not.
                dropped = (
                    ("_index",) if key == "custom-area-fills" else ("id", "_index")
                )
                out[key] = _annotations_as_lists(
                    [{k: v for k, v in a.items() if k not in dropped} for a in ordered]
                )
            else:
                out[key] = _annotations_as_lists(child)
        return out
    if isinstance(value, list):
        return [_annotations_as_lists(v) for v in value]
    return value


# Two spellings of one setting (as in ``scripts/sample_coverage.py``): older and
# some newer charts store ``independentYScales`` as a plain true or false with
# the rounding choice in a second key; Datawrapper's own definition stores an
# object.
_SPELLINGS = {
    "visualize.independentYScales": "visualize.independentYScales.enabled",
    "visualize.independentYScalesRounded": "visualize.independentYScales.rounded",
}


def _fold_spelling(path: str) -> str:
    """Give a setting the same path whichever way it was stored.

    Args:
        path: A dotted path to a leaf setting.

    Returns:
        The path, with a plain-value spelling replaced by its object form.

    Example:
        >>> _fold_spelling("metadata.visualize.independentYScales")
        'metadata.visualize.independentYScales.enabled'
        >>> _fold_spelling("metadata.visualize.sort.by")
        'metadata.visualize.sort.by'
    """
    for plain, folded in _SPELLINGS.items():
        if path.endswith("." + plain):
            return path[: -len(plain)] + folded
    return path


def fold_table_spellings(value: Any) -> Any:
    """Write a table's old setting spellings the current way.

    Older tables save ``pagination`` as a plain true or false, or leave out
    where the page buttons go, and save ``false`` for "no color" in the header.

    Args:
        value: A chart as ``{"metadata": {...}}``. It is not changed.

    Returns:
        A copy with the old spellings replaced, or ``value`` itself when it
        holds no ``pagination`` setting (only tables have one).

    Example:
        >>> chart = {"metadata": {"visualize": {"pagination": True}}}
        >>> fold_table_spellings(chart)["metadata"]["visualize"]["pagination"]
        {'enabled': True, 'position': 'top'}
    """
    try:
        pagination = value["metadata"]["visualize"]["pagination"]
    except (KeyError, TypeError):
        return value
    folded = deepcopy(value)
    visualize = folded["metadata"]["visualize"]
    if isinstance(pagination, bool):
        visualize["pagination"] = {"enabled": pagination, "position": "top"}
    else:
        visualize["pagination"] = {"position": "top", **pagination}
    style = visualize.get("header", {}).get("style", {})
    for key in ("color", "background"):
        if style.get(key) is False:
            del style[key]
    return folded


def fold_map_spellings(value: Any) -> Any:
    """Write a map's old settings the current way.

    The map classes convert them on load, as Datawrapper does when it draws an
    old map. Tables also have a ``legend``, so only maps are folded.

    Args:
        value: A chart as ``{"metadata": {...}}``. It is not changed.

    Returns:
        A copy with the old setting converted, or ``value`` itself when it is not
        a map with one.

    Example:
        >>> chart = {"metadata": {"visualize": {"basemap": "x", "legend": {}}}}
        >>> fold_map_spellings(chart)["metadata"]["visualize"]["legends"]
        {'color': {'titleEnabled': False}}
    """
    try:
        visualize = value["metadata"]["visualize"]
        if "basemap" not in visualize:
            converted = None
        elif value.get("type") == "d3-maps-symbols" or "symbol-shape" in visualize:
            converted = convert_old_symbol_settings(visualize)
        else:
            converted = convert_old_map_settings(visualize, "d3-maps-choropleth")
    except (KeyError, TypeError):
        return value
    if converted is None or converted is visualize:
        return value
    return {**value, "metadata": {**value["metadata"], "visualize": converted}}


def with_live_address(value: dict[str, Any]) -> dict[str, Any]:
    """Fill in the address a live chart without Datawrapper's servers should hold.

    Datawrapper's guide asks for the source address at the top of such a chart,
    but some exports hold ``null`` there. Filling it in on the original means a
    save has to write exactly that address.

    Args:
        value: A chart's API metadata. It is not changed.

    Returns:
        A copy with ``externalData`` filled in, or ``value`` itself when the chart
        is not such a chart or already has an address.

    Example:
        >>> data = {
        ...     "upload-method": "external-data",
        ...     "external-data": "u",
        ...     "use-datawrapper-cdn": False,
        ... }
        >>> with_live_address({"metadata": {"data": data}})["externalData"]
        'u'
    """
    data = value.get("metadata", {}).get("data", {})
    if (
        value.get("externalData")
        or data.get("upload-method") != "external-data"
        or data.get("use-datawrapper-cdn", True)
        or not data.get("external-data")
    ):
        return value
    return {**value, "externalData": data["external-data"]}


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    """Flatten nested data into ``{"a.b.c": leaf}``, ignoring empty containers.

    Args:
        value: Nested dicts and lists to flatten.
        prefix: Path to put in front of every key.

    Returns:
        A flat dict of dotted paths to leaf values.

    Example:
        >>> flatten({"a": {"b": 1}, "c": [1, 2], "d": {}})
        {'a.b': 1.0, 'c': [1.0, 2.0]}
    """
    value = fold_map_spellings(fold_table_spellings(value))
    value = _normalize(_annotations_as_lists(value))
    out: dict[str, Any] = {}

    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            for key, child in node.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(node, list) and any(isinstance(n, dict) for n in node):
            for i, child in enumerate(node):
                walk(child, f"{path}[{i}]")
        elif path:
            out[_fold_spelling(path)] = node

    walk(value, prefix)
    return out


@dataclass
class RoundTrip:
    """The result of sending one sample through a chart class and back out.

    Attributes:
        chart_class: The chart class under test.
        original: The sample's API metadata.
        chart: The chart built from the sample.
        saved: What ``serialize_model()`` wrote for that chart.
        saved_again: What it wrote after reading ``saved`` back in.
    """

    chart_class: type[BaseChart]
    original: dict[str, Any]
    chart: BaseChart
    saved: dict[str, Any]
    saved_again: dict[str, Any]
    _before: dict[str, Any] = field(init=False, repr=False)
    _after: dict[str, Any] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        """Flatten both sides once so the comparisons are cheap."""
        self._before = flatten(self.original)
        self._after = flatten(self.saved)

    def changed(self) -> dict[str, tuple[Any, Any]]:
        """Settings present both before and after whose values differ.

        Returns:
            Map of path to ``(before, after)``.
        """
        return {
            p: (self._before[p], self._after[p])
            for p in self._after
            if p in self._before and self._before[p] != self._after[p]
        }

    def dropped(self, modeled_paths: set[str]) -> dict[str, Any]:
        """Settings the class writes for other samples but left out here.

        Args:
            modeled_paths: Every path the class wrote across all its samples.

        Returns:
            Map of path to the original value.
        """
        # The data model leaves an empty column prefix or suffix out
        # (``number-prepend: ""``) and writes it only when it holds text, so an empty
        # text under ``metadata.data`` is not a lost setting.
        return {
            p: v
            for p, v in self._before.items()
            if p not in self._after
            and p in modeled_paths
            and not (p.startswith("metadata.data.") and v == "")
        }

    def invented(self) -> dict[str, Any]:
        """Settings with meaningful values the original did not have.

        Empty, false or zero values and server-managed settings are ignored.

        Returns:
            Map of path to the new value.
        """
        return {
            p: v
            for p, v in self._after.items()
            if p not in self._before
            and v not in ("", 0, 0.0, False, None, [])
            and not p.startswith(SERVER_MANAGED_PREFIXES)
        }

    def unstable(self) -> dict[str, tuple[Any, Any]]:
        """Settings that change when the saved chart is read in and saved again.

        Returns:
            Map of path to ``(first save, second save)``.
        """
        first, second = flatten(self.saved), flatten(self.saved_again)
        return {
            p: (first.get(p), second.get(p))
            for p in first.keys() | second.keys()
            if first.get(p) != second.get(p)
        }


def round_trip(chart_class: type[BaseChart], chart_dir: str, name: str) -> RoundTrip:
    """Send a sample through the chart class and back out, twice.

    Args:
        chart_class: The chart class to test.
        chart_dir: Folder name under ``tests/samples``.
        name: Sample name without extension.

    Returns:
        The ``RoundTrip`` with everything needed to compare.
    """
    metadata, csv = load_sample(chart_dir, name)
    chart = build_chart(chart_class, metadata, csv)
    saved = chart.serialize_model()
    # What is written has no ID, so the chart keeps its own for the second read.
    again = {**saved, "id": chart.chart_id}
    saved_again = build_chart(chart_class, again, csv).serialize_model()
    original = with_live_address(metadata)
    return RoundTrip(chart_class, original, chart, saved, saved_again)


_modeled_cache: dict[str, set[str]] = {}


def modeled_paths(chart_class: type[BaseChart], chart_dir: str) -> set[str]:
    """Every path a chart class writes across all of its samples.

    Samples that cannot be written at all are skipped.

    Args:
        chart_class: The chart class.
        chart_dir: Folder name under ``tests/samples``.

    Returns:
        The set of dotted paths.
    """
    if chart_dir not in _modeled_cache:
        paths: set[str] = set()
        for name in sample_names(chart_dir):
            metadata, csv = load_sample(chart_dir, name)
            with contextlib.suppress(Exception):
                chart = build_chart(chart_class, metadata, csv)
                paths |= set(flatten(chart.serialize_model()))
        _modeled_cache[chart_dir] = paths
    return _modeled_cache[chart_dir]


def _matches(path: str, pattern: str) -> bool:
    """Match a path against a pattern where ``*`` stands for any text."""
    return (
        re.fullmatch(".*".join(re.escape(p) for p in pattern.split("*")), path)
        is not None
    )


def _check(kind: str, found: dict[str, Any], known: dict[str, str]) -> list[str]:
    """Describe every found difference that no known pattern accepts."""
    return [
        f"  {kind} {p}: {v}"
        for p, v in found.items()
        if not any(_matches(p, pattern) for pattern in known)
    ]


def assert_round_trip(
    chart_class: type[BaseChart],
    chart_dir: str,
    name: str,
    known_changes: dict[str, str] | None = None,
    known_dropped: dict[str, str] | None = None,
    known_invented: dict[str, str] | None = None,
    check_stable: bool = True,
) -> RoundTrip:
    """Assert a sample survives a round trip, listing every surprise.

    Args:
        chart_class: The chart class to test.
        chart_dir: Folder name under ``tests/samples``.
        name: Sample name without extension.
        known_changes: Accepted changed paths (patterns), each with a reason.
        known_dropped: Accepted dropped paths (patterns), each with a reason.
        known_invented: Accepted invented paths (patterns), each with a reason.
        check_stable: Also require the second save to match the first.

    Returns:
        The ``RoundTrip``, so the caller can make further assertions.

    Raises:
        AssertionError: With one line per unexpected difference.
    """
    trip = round_trip(chart_class, chart_dir, name)
    problems = _check(
        "CHANGED",
        {p: f"{b!r} -> {a!r}" for p, (b, a) in trip.changed().items()},
        known_changes or {},
    )
    problems += _check(
        "DROPPED",
        trip.dropped(modeled_paths(chart_class, chart_dir)),
        known_dropped or {},
    )
    problems += _check("INVENTED", trip.invented(), known_invented or {})
    if check_stable:
        problems += [
            f"  UNSTABLE {p}: first save {a!r}, second save {b!r}"
            for p, (a, b) in trip.unstable().items()
        ]
    assert not problems, (
        f"Round trip of {chart_dir}/{name} through {chart_class.__name__} "
        "did not match:\n" + "\n".join(problems)
    )
    return trip
