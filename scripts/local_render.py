"""Draw chart settings with Datawrapper's own published code, on this computer.

It downloads the public embed page of a published chart, puts your data and
``visualize`` settings in place of the chart's own, and draws each case in a
headless Chrome. No Datawrapper account, token or credits are needed. For each
case it says whether the drawn chart is the ``SAME`` as, or ``CHANGES`` from,
the baseline. For most types this compares the drawn HTML. Maps are painted on a
canvas, where HTML cannot show a change of color, so for maps a screenshot of
each case is compared as well.

Usage::

    uv run python scripts/local_render.py scripts/examples/local_cases_table.json
    uv run python scripts/local_render.py scripts/examples/local_cases_map.json
    uv run python scripts/local_render.py scripts/examples/local_cases_locator_map.json
    uv run python scripts/local_render.py CASES.json --png-dir /tmp/pngs --width 900

It needs Google Chrome or Chromium and the network (to download the public
page). It is a developer tool: it never runs in CI and is not part of the
package. It is a quick first look; ``scripts/live_check_settings.py`` asks the
real service.

The case file is JSON in the style of ``live_check_settings.py``. A case file
written for that script works here, but not always the other way round: the live
script needs a ``baseline`` value for every key a case sets, and it ignores
``compare_with``, ``axes`` and ``column_format``. So a map case file that relies
on ``axes`` will not give the same picture there. The keys are:

``chart_type``
    A Datawrapper type, such as ``"tables"``.
``csv`` or ``csv_path``
    The data as text, or the path of a CSV file (relative to the case file).
``baseline``
    The starting ``visualize`` settings. Unlike the live script, this one does
    not need a value here for every key a case sets.
``cases``
    A dict of case name to ``visualize`` settings. Each case is the baseline
    with these settings merged on top (objects are merged, everything else is
    replaced), which is how Datawrapper saves them.
``compare_with`` (optional)
    A dict of case name to the name of another case to compare it with, instead
    of the baseline.
``axes`` (optional)
    Which data column plays which part, such as
    ``{"keys": "State", "values": "Rate"}`` for a map. Used for every case.
``column_format`` (optional)
    A dict of column name to its format, such as ``{"type": "number"}``. Used
    for every case.

A locator map (``"locator-map"``) has no table, so its case file gives, in place
of ``csv``:

``markers`` or ``markers_path``
    The list of markers, or the path of a marker file (``{"markers": [...]}``,
    relative to the case file).
``case_markers`` (optional)
    A dict of case name to the list of markers that case uses instead.

A locator map is compared by screenshot. A case that looks exactly like the same
map with no markers is reported as ``NOTHING DRAWN``.

For tables and other non-map types, a setting whose only effect is outside the
drawn HTML (for example a purely visual change made by a style sheet) reads as
``SAME``, so look at the PNGs when in doubt. A map screenshot covers only the
window (``--width`` by 900 pixels), so a change below that is missed unless it
also changes the HTML.

A large map can take longer to draw than Chrome is given, and then reads as
``NOTHING DRAWN`` or blank now and then, although it draws on another run. This
was seen with a borrowed arrow map (``C7fmY``). Run it again, and look at the
PNGs before trusting that verdict.

A map (such as ``"d3-maps-choropleth"`` or ``"d3-maps-symbols"``) can only use the base map of the borrowed
chart. A case file that names no ``basemap`` gets that one. To use another, pass
``--embed-chart`` with a published map that uses it. Uploaded base maps are not
supported.

The downloaded page and code are untrusted. They are kept in a temporary folder
and only ever run inside Chrome, with these limits:

- The page carries a content policy: it can fetch data and scripts only from the
  small server this script runs on this computer. Styles, fonts and images may
  also come from ``static.dwcdn.net``.
- Chrome is told to use no proxy, to find no host other than this computer and
  ``static.dwcdn.net``, and not to send WebRTC traffic around a proxy.

A locator map reaches further, because its map is drawn from tiles. For that
type only, the downloaded code may also fetch data and images from
``tiles.dwcdn.net``, Datawrapper's public map server (no token is needed), may
start background workers from the page's own code, and Chrome draws 3D graphics
in software. So the code could also send data to ``tiles.dwcdn.net``.

This is not a complete sandbox. The code can still send requests (and so data) to
``static.dwcdn.net`` by asking it for a style, font or image. The content policy
does not stop a script from sending the whole page to another address; only the
host rule limits where that can go. Chrome's own background traffic is not
controlled here, and the download step itself contacts
``datawrapper.dwcdn.net``.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections.abc import Callable, Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
from pathlib import Path
from typing import cast

CDN = "https://datawrapper.dwcdn.net"

# A public published chart of each type, used when --embed-chart is not given.
DEFAULT_EMBED_CHARTS = {
    "tables": "uFSM1",
    "d3-maps-choropleth": "VP6ds",
    "d3-maps-symbols": "twPGo",
    # Borrow a recently published locator map: older ones carry old drawing code.
    "locator-map": "Kye5S",
}

LOCATOR_MAP = "locator-map"
# The files a locator map's page loads beside itself.
MARKER_FILE = "dataset.json"
INSET_FILE = "minimap-geometry.json"
# How long the server holds back a picture, so that Chrome waits for the map.
SLOW_PICTURE = "wait-for-the-map.gif"
SLOW_SECONDS = 12

MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

Settings = dict[str, object]
Fetcher = Callable[[str], bytes]

# Put at the top of every page drawn: see the module docstring. The host has no
# "https://" because the flag style sheet is asked for over the page's own scheme.
CONTENT_POLICY = (
    "default-src 'none'; "
    "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline' static.dwcdn.net; "
    "font-src 'self' data: static.dwcdn.net; "
    "img-src 'self' data: static.dwcdn.net; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'"
)

# The same, widened for a locator map: its tiles and its background workers.
LOCATOR_CONTENT_POLICY = (
    "default-src 'none'; "
    "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
    "worker-src 'self' blob:; child-src blob:; "
    "style-src 'self' 'unsafe-inline' static.dwcdn.net; "
    "font-src 'self' data: static.dwcdn.net; "
    "img-src 'self' data: blob: static.dwcdn.net tiles.dwcdn.net; "
    "connect-src 'self' blob: data: static.dwcdn.net tiles.dwcdn.net; "
    "base-uri 'none'; form-action 'none'"
)


def is_map(chart_type: str) -> bool:
    """Say whether a chart type is a map drawn from a base map.

    Args:
        chart_type: A Datawrapper type.

    Returns:
        True for the ``d3-maps-`` types.

    Example:
        >>> is_map("d3-maps-choropleth"), is_map("tables")
        (True, False)
    """
    return chart_type.startswith("d3-maps-")


class RenderError(Exception):
    """A problem to report to the person in plain words.

    Example:
        >>> str(RenderError("Chrome is missing."))
        'Chrome is missing.'
    """


def merge(base: Settings, extra: Settings) -> Settings:
    """Put one set of settings on top of another, merging nested objects.

    Args:
        base: The starting settings. It is not changed.
        extra: The settings that win.

    Returns:
        The combined settings.

    Example:
        >>> merge({"a": {"x": 1, "y": 2}}, {"a": {"y": 3}})
        {'a': {'x': 1, 'y': 3}}
    """
    result = dict(base)
    for key, value in extra.items():
        old = result.get(key)
        if isinstance(old, dict) and isinstance(value, dict):
            result[key] = merge(old, value)
        else:
            result[key] = value
    return result


@dataclass
class CaseFile:
    """What a case file describes.

    Attributes:
        chart_type: The Datawrapper chart type.
        csv: The data as CSV text.
        baseline: The starting ``visualize`` settings.
        cases: Case name to the settings that case adds to the baseline.
        compare_with: Case name to the case it is compared with, when not the
            baseline.
        axes: Which data column plays which part, for every case.
        column_format: Column name to its format, for every case.
        markers: A locator map's markers. None for other types.
        case_markers: Case name to the markers that case uses instead.

    Example:
        >>> CaseFile("tables", "a", {"k": 1}, {"one": {"k": 2}}).settings("one")
        {'k': 2}
    """

    chart_type: str
    csv: str
    baseline: Settings = field(default_factory=dict)
    cases: dict[str, Settings] = field(default_factory=dict)
    compare_with: dict[str, str] = field(default_factory=dict)
    axes: Settings = field(default_factory=dict)
    column_format: Settings = field(default_factory=dict)
    markers: list[object] | None = None
    case_markers: dict[str, list[object]] = field(default_factory=dict)

    @classmethod
    def from_path(cls, path: Path) -> CaseFile:
        """Read and check a case file.

        Args:
            path: The JSON file.

        Returns:
            The checked case file.

        Raises:
            RenderError: If the file is unreadable or incomplete.

        Example:
            >>> import tempfile
            >>> p = Path(tempfile.mkdtemp()) / "c.json"
            >>> _ = p.write_text(
            ...     '{"chart_type": "tables", "csv": "a", "cases": {"x": {}}}'
            ... )
            >>> CaseFile.from_path(p).cases
            {'x': {}}
        """
        raw = cls._read_json(path)
        csv = ""
        markers = None
        if raw["chart_type"] == LOCATOR_MAP:
            markers = cls._read_markers(raw, path.parent)
        else:
            csv = cls._read_csv(raw, path.parent)
        baseline, cases = cls._read_cases(raw)
        compare_with = cls._read_compare_with(raw, cases)
        axes, column_format = cls._read_columns(raw)
        return cls(
            str(raw["chart_type"]),
            csv,
            baseline,
            cases,
            compare_with,
            axes,
            column_format,
            markers,
            cls._read_case_markers(raw, cases),
        )

    @staticmethod
    def _read_json(path: Path) -> Settings:
        """Read a case file's contents, which must name a chart type.

        Args:
            path: The JSON file.

        Returns:
            The file's contents.

        Raises:
            RenderError: If the file is unreadable or names no chart type.

        Example:
            >>> import tempfile
            >>> p = Path(tempfile.mkdtemp()) / "c.json"
            >>> _ = p.write_text('{"chart_type": "tables"}')
            >>> CaseFile._read_json(p)
            {'chart_type': 'tables'}
        """
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise RenderError(f"Could not read {path}: {exc}") from None
        if not isinstance(raw, dict) or not raw.get("chart_type"):
            raise RenderError("The case file needs a 'chart_type'.")
        return cast("Settings", raw)

    @staticmethod
    def _read_csv(raw: Settings, folder: Path) -> str:
        """Read a case file's table, given as text or as a file.

        Args:
            raw: The case file's contents.
            folder: The folder the case file is in.

        Returns:
            The data as CSV text.

        Raises:
            RenderError: If there is no data or its file is unreadable.

        Example:
            >>> CaseFile._read_csv({"csv": "a,b"}, Path("."))
            'a,b'
        """
        if "csv" in raw:
            return str(raw["csv"])
        if "csv_path" not in raw:
            raise RenderError("The case file needs 'csv' or 'csv_path'.")
        csv_file = folder / str(raw["csv_path"])
        try:
            return csv_file.read_text()
        except OSError as exc:
            raise RenderError(f"Could not read {csv_file}: {exc}") from None

    @staticmethod
    def _read_cases(raw: Settings) -> tuple[Settings, dict[str, Settings]]:
        """Read the starting settings and the cases.

        Args:
            raw: The case file's contents.

        Returns:
            The baseline, and case name to its settings.

        Raises:
            RenderError: If there are no cases, a set of settings is not an
                object, or a case is named ``baseline``.

        Example:
            >>> CaseFile._read_cases({"cases": {"one": {}}})
            ({}, {'one': {}})
        """
        baseline = raw.get("baseline") or {}
        cases = raw.get("cases") or {}
        if not isinstance(cases, dict) or not cases:
            raise RenderError("The case file needs at least one entry in 'cases'.")
        if not isinstance(baseline, dict) or not all(
            isinstance(settings, dict) for settings in cases.values()
        ):
            raise RenderError("'baseline' and every case must be a JSON object.")
        if "baseline" in cases:
            raise RenderError("A case cannot be named 'baseline'.")
        return cast("Settings", baseline), cast("dict[str, Settings]", cases)

    @staticmethod
    def _read_compare_with(raw: Settings, cases: dict[str, Settings]) -> dict[str, str]:
        """Read which cases are compared with a case other than the baseline.

        Args:
            raw: The case file's contents.
            cases: The case file's cases.

        Returns:
            Case name to the name of the case it is compared with.

        Raises:
            RenderError: If it is not an object or names a case that does not
                exist.

        Example:
            >>> CaseFile._read_compare_with({}, {})
            {}
        """
        compare_with = raw.get("compare_with") or {}
        if not isinstance(compare_with, dict):
            raise RenderError("'compare_with' must be a JSON object.")
        for name, other in compare_with.items():
            if not isinstance(other, str):
                raise RenderError(f"'compare_with' for {name} must be a case name.")
            if name not in cases or (other != "baseline" and other not in cases):
                raise RenderError(
                    f"'compare_with' names a case that does not exist: {name} -> {other}"
                )
        return cast("dict[str, str]", compare_with)

    @staticmethod
    def _read_columns(raw: Settings) -> tuple[Settings, Settings]:
        """Read what the data columns are used for and how they are formatted.

        Args:
            raw: The case file's contents.

        Returns:
            The ``axes``, and column name to its format.

        Raises:
            RenderError: If either is not the right kind of object.

        Example:
            >>> CaseFile._read_columns({"axes": {"keys": "State"}})
            ({'keys': 'State'}, {})
        """
        axes = raw.get("axes") or {}
        column_format = raw.get("column_format") or {}
        if not isinstance(axes, dict):
            raise RenderError("'axes' must be a JSON object.")
        if not isinstance(column_format, dict) or not all(
            isinstance(entry, dict) for entry in column_format.values()
        ):
            raise RenderError("'column_format' must be a JSON object of objects.")
        return cast("Settings", axes), cast("Settings", column_format)

    @staticmethod
    def _read_markers(raw: Settings, folder: Path) -> list[object]:
        """Read a locator map's markers from a case file.

        Args:
            raw: The case file's contents.
            folder: The folder the case file is in.

        Returns:
            The markers.

        Raises:
            RenderError: If there is no readable list of markers.

        Example:
            >>> CaseFile._read_markers({"markers": []}, Path("."))
            []
        """
        markers = raw.get("markers")
        if markers is None and "markers_path" in raw:
            marker_file = folder / str(raw["markers_path"])
            try:
                loaded = json.loads(marker_file.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise RenderError(f"Could not read {marker_file}: {exc}") from None
            markers = loaded.get("markers") if isinstance(loaded, dict) else None
        if not isinstance(markers, list):
            raise RenderError(
                "A locator map case file needs 'markers' (a list) or 'markers_path'."
            )
        return cast("list[object]", markers)

    @staticmethod
    def _read_case_markers(
        raw: Settings, cases: dict[str, Settings]
    ) -> dict[str, list[object]]:
        """Read the markers that some cases use instead.

        Args:
            raw: The case file's contents.
            cases: The case file's cases.

        Returns:
            Case name to its markers.

        Raises:
            RenderError: If a name is not a case or its value is not a list.

        Example:
            >>> CaseFile._read_case_markers({}, {})
            {}
        """
        entries = raw.get("case_markers") or {}
        if not isinstance(entries, dict) or not all(
            name in cases and isinstance(markers, list)
            for name, markers in entries.items()
        ):
            raise RenderError("'case_markers' must map case names to lists.")
        return dict(entries)

    def marker_file(self, name: str) -> str:
        """Give the marker file to draw for a case of a locator map.

        Args:
            name: A case name, or ``"baseline"``.

        Returns:
            The file's text.

        Example:
            >>> CaseFile("locator-map", "", markers=[]).marker_file("baseline")
            '{"markers": []}'
        """
        markers = self.case_markers.get(name, self.markers or [])
        return json.dumps({"markers": markers})

    def settings(self, name: str) -> Settings:
        """Give the full settings to draw for a case.

        Args:
            name: A case name, or ``"baseline"``.

        Returns:
            The baseline with the case's settings merged on top.

        Example:
            >>> CaseFile("tables", "a", {"k": 1}).settings("baseline")
            {'k': 1}
        """
        return merge(self.baseline, self.cases.get(name, {}))


@dataclass
class EmbedPage:
    """The HTML of a published chart's embed page.

    Attributes:
        html: The page source.

    Example:
        >>> EmbedPage("<script src='../../lib/main.js'></script>").libraries()
        ['lib/main.js']
    """

    html: str

    PROPS = re.compile(
        r"(window\.__DW_SVELTE_PROPS__ = JSON\.parse\()"
        r'(".*?")'
        r"(\);?\s*(?:</script>|\n))",
        re.DOTALL,
    )

    @staticmethod
    def redirect_target(html: str, chart_id: str) -> str | None:
        """Find the versioned address an unversioned chart page points to.

        Args:
            html: The page source.
            chart_id: The chart the page must belong to.

        Returns:
            The versioned address, or None if the page does not redirect.

        Example:
            >>> EmbedPage.redirect_target(
            ...     '<meta content="0; url=https://datawrapper.dwcdn.net/ab1CD/4/">',
            ...     "ab1CD",
            ... )
            'https://datawrapper.dwcdn.net/ab1CD/4/'
        """
        pattern = rf"url=({re.escape(CDN)}/{re.escape(chart_id)}/\d+/)"
        found = re.search(pattern, html)
        return str(found.group(1)) if found else None

    def libraries(self) -> list[str]:
        """List the script and style files the page loads from ``lib/``.

        Returns:
            Paths such as ``lib/main.js``, sorted. Paths that try to leave the
            folder are dropped.

        Example:
            >>> EmbedPage('"../../lib/a.css" "../../lib/../x.js"').libraries()
            ['lib/a.css']
        """
        found = re.findall(
            r"\.\./\.\./(lib/[A-Za-z0-9_./-]+\.(?:js|css))(?![A-Za-z0-9_])", self.html
        )
        return sorted({path for path in found if ".." not in path.split("/")})

    def basemap(self) -> tuple[str, str | None] | None:
        r"""Find the base map of a map page.

        Returns:
            The base map's name and the path of its file under ``lib/`` (None
            if the page lists no file for it). None if the page has no base map,
            as for a table, or has no readable settings.

        Raises:
            RenderError: If the file's address is not a plain path under
                ``lib/``. The page is untrusted.

        Example:
            >>> import json
            >>> props = {
            ...     "chart": {"metadata": {"visualize": {"basemap": "x"}}},
            ...     "assets": {"x.json": {"url": "../../lib/basemaps/x.1.json"}},
            ... }
            >>> text = json.dumps(json.dumps(props))
            >>> EmbedPage(
            ...     f"window.__DW_SVELTE_PROPS__ = JSON.parse({text});\n"
            ... ).basemap()
            ('x', 'lib/basemaps/x.1.json')
        """
        found = self.PROPS.search(self.html)
        if not found:
            return None
        try:
            props = json.loads(json.loads(found.group(2)))
            name = props["chart"]["metadata"]["visualize"]["basemap"]
        except (ValueError, KeyError, TypeError):
            return None
        if not isinstance(name, str) or not name:
            return None
        assets = props.get("assets")
        entry = assets.get(f"{name}.json") if isinstance(assets, dict) else None
        if entry is None:
            return name, None
        url = entry.get("url") if isinstance(entry, dict) else None
        safe = re.fullmatch(r"\.\./\.\./(lib/[A-Za-z0-9_./-]+\.json)", str(url))
        if not safe or ".." in safe.group(1).split("/"):
            raise RenderError(f"Refusing the embed page's base map address: {url}")
        return str(name), str(safe.group(1))

    def rewrite(
        self,
        chart_type: str,
        visualize: Settings,
        axes: Settings | None = None,
        column_format: Settings | None = None,
    ) -> str:
        r"""Swap the chart's data and settings for new ones.

        A content policy is added at the top of the page. The title is fixed and the description, source, byline and notes are
        emptied, so that every case differs only in its settings. A map keeps the
        borrowed chart's base map and its file. The page reads its data from
        ``dataset.csv``, which the caller writes next to the page.

        Args:
            chart_type: The type the page's chart must have.
            visualize: The ``visualize`` settings.
            axes: Which data column plays which part. Empty if not given.
            column_format: Column name to its format. Empty if not given.

        Returns:
            The new page source.

        Raises:
            RenderError: If the page has no readable chart settings, the chart
                is of another type, ``visualize`` asks for another base map, or
                the base map's address is unsafe.

        Example:
            >>> import json
            >>> props = {"chart": {"type": "tables", "metadata": {}}}
            >>> script = f"window.__DW_SVELTE_PROPS__ = JSON.parse({json.dumps(json.dumps(props))});\n"
            >>> '\\"striped\\": true' in EmbedPage(script).rewrite(
            ...     "tables", {"striped": True}
            ... )
            True
        """
        found = self.PROPS.search(self.html)
        if not found:
            raise RenderError(
                "The embed page has no chart settings where expected. "
                "Datawrapper may have changed its page layout."
            )
        try:
            props = json.loads(json.loads(found.group(2)))
            chart = props["chart"]
            metadata = chart["metadata"]
        except (ValueError, KeyError, TypeError):
            raise RenderError(
                "The embed page's chart settings could not be read. "
                "Datawrapper may have changed its page layout."
            ) from None
        if chart.get("type") != chart_type:
            raise RenderError(
                f"The embed chart is of type '{chart.get('type')}' but the case file "
                f"wants '{chart_type}'. Pass --embed-chart with a chart of that type."
            )
        basemap = self.basemap()
        if basemap:
            wanted = visualize.get("basemap") or basemap[0]
            if wanted != basemap[0]:
                raise RenderError(
                    f"A case wants the base map '{wanted}' but the embed chart "
                    f"uses '{basemap[0]}'. Pass --embed-chart with a published map "
                    f"that uses '{wanted}'."
                )
            visualize = {**visualize, "basemap": basemap[0]}
        metadata["visualize"] = {
            "dark-mode-invert": True,
            "sharing": {"enabled": False},
            **visualize,
        }
        metadata["data"] = {
            "transpose": False,
            "vertical-header": True,
            "horizontal-header": True,
            "column-format": column_format or {},
            "changes": [],
            "column-order": [],
        }
        metadata["axes"] = axes or {}
        if chart_type == LOCATOR_MAP:
            metadata["data"]["json"] = True
        metadata.setdefault("describe", {}).update(
            {"intro": "", "source-name": "", "source-url": "", "byline": ""}
        )
        metadata["annotate"] = {"notes": ""}
        chart["title"] = "Local render"
        chart["externalData"] = None
        if chart_type == LOCATOR_MAP:
            listed = props.get("assets")
            names = [MARKER_FILE]
            if isinstance(listed, dict) and INSET_FILE in listed:
                names.append(INSET_FILE)
        else:
            names = ["dataset.csv"]
        props["assets"] = {name: {"load": True, "url": name} for name in names}
        if basemap and basemap[1]:
            props["assets"][f"{basemap[0]}.json"] = {
                "load": True,
                "url": f"../../{basemap[1]}",
            }
        # "</" would end the surrounding <script> element early.
        text = json.dumps(json.dumps(props)).replace("</", "<\\/")
        html = self.html[: found.start(2)] + text + self.html[found.end(2) :]
        # Straight after the doctype, so that it applies before anything else.
        doctype = re.match(r"\s*<!DOCTYPE[^>]*>", html, re.IGNORECASE)
        cut = doctype.end() if doctype else 0
        content = CONTENT_POLICY
        waiting = ""
        if chart_type == LOCATOR_MAP:
            content = LOCATOR_CONTENT_POLICY
            # Chrome does not draw the picture until every image has arrived.
            waiting = f'<img src="{SLOW_PICTURE}" style="display:none" alt="">'
        policy = f'<meta http-equiv="Content-Security-Policy" content="{content}">'
        return html[:cut] + policy + html[cut:] + waiting


class _ChartParser(HTMLParser):
    """Collects the drawn chart from a page's HTML.

    Args:
        None.

    Returns:
        A parser; feed it a page, then read ``tokens`` and ``body_marks``.

    Example:
        >>> parser = _ChartParser()
        >>> parser.feed('<div class="dw-chart"><p>hi</p></div>')
        >>> parser.tokens
        ['<div class="dw-chart">', '<p>', 'hi', '</p>', '</div>']
    """

    VOID = frozenset(
        [
            "area",
            "base",
            "br",
            "col",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "source",
            "track",
            "wbr",
        ]
    )
    SKIPPED = frozenset({"script", "style", "noscript"})
    # Attributes whose values are generated ids, which differ between drawings.
    ID_ATTRIBUTES = frozenset(
        {"id", "for", "aria-labelledby", "aria-describedby", "aria-controls"}
    )

    def __init__(self) -> None:
        """Start with nothing collected.

        Args:
            None.

        Returns:
            Nothing.

        Example:
            >>> _ChartParser().tokens
            []
        """
        super().__init__()
        self.tokens: list[str] = []
        self.body_marks: set[str] = set()
        self._stack: list[str] = []
        self._chart_depth: int | None = None
        self._body_depth: int | None = None
        self._skip_depth: int | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Record an opening tag that belongs to the chart.

        Args:
            tag: The tag name.
            attrs: Attribute names and values.

        Returns:
            Nothing.

        Example:
            >>> parser = _ChartParser()
            >>> parser.handle_starttag("div", [("class", "dw-chart"), ("id", "x1")])
            >>> parser.tokens
            ['<div class="dw-chart">']
        """
        classes = (dict(attrs).get("class") or "").split()
        if tag not in self.VOID:
            self._stack.append(tag)
        depth = len(self._stack)
        if self._chart_depth is None and "dw-chart" in classes:
            self._chart_depth = depth
        if self._chart_depth is None or self._skip_depth is not None:
            return
        if tag in self.SKIPPED:
            self._skip_depth = depth
            return
        if self._body_depth is not None:
            self.body_marks.add(tag)
        elif "dw-chart-body" in classes:
            self._body_depth = depth
        parts = [tag]
        for name, value in attrs:
            if name in self.ID_ATTRIBUTES:
                continue
            text = re.sub(r"url\([^)]*#[^)]*\)", "url()", value or "")
            if name in ("href", "xlink:href") and text.startswith("#"):
                text = "#"
            parts.append(f'{name}="{text}"')
        self.tokens.append(f"<{' '.join(parts)}>")

    def handle_endtag(self, tag: str) -> None:
        """Record a closing tag and leave any section it ends.

        Args:
            tag: The tag name.

        Returns:
            Nothing.

        Example:
            >>> parser = _ChartParser()
            >>> parser.feed('<div class="dw-chart"></div><p></p>')
            >>> parser.tokens[-1]
            '</div>'
        """
        if tag in self.VOID or tag not in self._stack:
            return
        while True:
            depth = len(self._stack)
            closed = self._stack.pop()
            if self._skip_depth == depth:
                self._skip_depth = None
            elif self._chart_depth is not None and self._skip_depth is None:
                self.tokens.append(f"</{closed}>")
            if self._body_depth == depth:
                self._body_depth = None
            if self._chart_depth == depth:
                self._chart_depth = None
            if closed == tag:
                return

    def handle_data(self, data: str) -> None:
        """Record text that belongs to the chart.

        Args:
            data: The text.

        Returns:
            Nothing.

        Example:
            >>> parser = _ChartParser()
            >>> parser.feed('<div class="dw-chart"> hi </div>')
            >>> parser.tokens[1]
            'hi'
        """
        if self._chart_depth is None or self._skip_depth is not None:
            return
        if text := data.strip():
            self.tokens.append(text)
            if self._body_depth is not None:
                self.body_marks.add("#text")


@dataclass(frozen=True)
class Drawing:
    """A drawn chart, reduced to what can be compared.

    Attributes:
        html: The chart's HTML without generated ids, scripts or styles.
        drawn: Whether anything appeared in the chart's body.
        picture: The PNG screenshot, for chart types whose pictures are
            compared (maps). Otherwise None.

    Example:
        >>> a = Drawing.from_dom('<div class="dw-chart"><p id="a">1</p></div>', "x")
        >>> b = Drawing.from_dom('<div class="dw-chart"><p id="b">1</p></div>', "x")
        >>> a == b
        True
    """

    html: str
    drawn: bool
    picture: bytes | None = None

    @classmethod
    def from_dom(cls, dom: str, chart_type: str) -> Drawing:
        """Read a drawing out of the page Chrome ended up with.

        Args:
            dom: The page's HTML after its scripts ran.
            chart_type: The chart type. A table counts as drawn only if it has
                a cell; other types need a picture or some text.

        Returns:
            The drawing.

        Example:
            >>> page = '<div class="dw-chart"><div class="dw-chart-body"></div></div>'
            >>> Drawing.from_dom(page, "tables").drawn
            False
        """
        parser = _ChartParser()
        parser.feed(dom)
        parser.close()
        wanted = {"td"} if chart_type == "tables" else {"td", "svg", "canvas", "#text"}
        return cls("\n".join(parser.tokens), bool(wanted & parser.body_marks))


@dataclass(frozen=True)
class Result:
    """The outcome of one case.

    Attributes:
        name: The case name.
        verdict: ``"baseline"``, ``"SAME"``, ``"CHANGES"`` or ``"NOTHING DRAWN"``.
        compared_with: The case it was compared with (empty for the baseline).

    Example:
        >>> Result("big", "CHANGES", "baseline").verdict
        'CHANGES'
    """

    name: str
    verdict: str
    compared_with: str = ""


def compare(spec: CaseFile, drawings: dict[str, Drawing]) -> list[Result]:
    """Decide for each case whether it changed the chart.

    Args:
        spec: The case file.
        drawings: A drawing for ``"baseline"`` and every case.

    Returns:
        One result for the baseline, then one per case, in order.

    Example:
        >>> spec = CaseFile("tables", "a", cases={"one": {}})
        >>> drawings = {"baseline": Drawing("x", True), "one": Drawing("y", True)}
        >>> [r.verdict for r in compare(spec, drawings)]
        ['baseline', 'CHANGES']
    """
    results = []
    for name in ["baseline", *spec.cases]:
        other = "" if name == "baseline" else spec.compare_with.get(name, "baseline")
        if not drawings[name].drawn:
            verdict = "NOTHING DRAWN"
        elif not other:
            verdict = "baseline"
        elif not drawings[other].drawn:
            verdict = "NOTHING DRAWN"
        else:
            verdict = "SAME" if drawings[name] == drawings[other] else "CHANGES"
        results.append(Result(name, verdict, other))
    return results


def format_table(results: list[Result]) -> str:
    """Lay the results out as a plain table.

    Args:
        results: The results from :func:`compare`.

    Returns:
        The table text.

    Example:
        >>> print(format_table([Result("baseline", "baseline")]))
        case      verdict   compared with
        baseline  baseline
    """
    width = max(len("case"), *(len(r.name) for r in results))
    verdict_width = max(len("verdict"), *(len(r.verdict) for r in results))
    rows = [("case", "verdict", "compared with")]
    rows += [(r.name, r.verdict, r.compared_with) for r in results]
    return "\n".join(
        f"{name:<{width}}  {verdict:<{verdict_width}}  {other}".rstrip()
        for name, verdict, other in rows
    )


def download(url: str) -> bytes:
    """Get one public file from Datawrapper.

    Args:
        url: An address starting with Datawrapper's file host.

    Returns:
        The file's bytes.

    Raises:
        RenderError: If the address, or where it redirects to, is elsewhere, or
            the download fails.
    """
    if not url.startswith(f"{CDN}/"):
        raise RenderError(f"Refusing to download from outside {CDN}: {url}")
    request = urllib.request.Request(  # noqa: S310 (https address checked above)
        url, headers={"User-Agent": "datawrapper-local-render"}
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 (same)
            final = str(response.geturl())
            if not final.startswith(f"{CDN}/"):
                raise RenderError(f"{url} redirected outside {CDN}: {final}")
            return bytes(response.read())
    except OSError as exc:
        raise RenderError(f"Could not download {url}: {exc}") from None


@dataclass
class Site:
    """A temporary folder of pages that Chrome can load.

    Attributes:
        root: The folder.
        fetch: How to download a file.
        inset: The borrowed locator map's inset shapes, or ``None``.

    Example:
        >>> Site(Path("/nowhere"), fetch=lambda url: b"").root.name
        'nowhere'
    """

    root: Path
    fetch: Fetcher = download
    inset: str | None = None

    def load_embed(self, chart_id: str) -> EmbedPage:
        """Download a published chart's page and the code it loads.

        Args:
            chart_id: The five-character chart id.

        Returns:
            The embed page. Its code files, and a map's base map file, are
            saved under ``root/lib``.

        Raises:
            RenderError: If the id is malformed, the base map's address is
                unsafe or a download fails.
        """
        if not re.fullmatch(r"[A-Za-z0-9]{5}", chart_id):
            raise RenderError(f"'{chart_id}' is not a five-character chart id.")
        html = self.fetch(f"{CDN}/{chart_id}/").decode("utf-8", "replace")
        target = EmbedPage.redirect_target(html, chart_id)
        if target:
            html = self.fetch(target).decode("utf-8", "replace")
        page = EmbedPage(html)
        if f'"{INSET_FILE}' in html or f'\\"{INSET_FILE}' in html:
            address = target or f"{CDN}/{chart_id}/"
            self.inset = self.fetch(address + INSET_FILE).decode("utf-8", "replace")
        files = page.libraries()
        basemap = page.basemap()
        if basemap and basemap[1]:
            files.append(basemap[1])
        for library in files:
            path = self.root / library
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self.fetch(f"{CDN}/{library}"))
        return page

    def add(self, key: str, html: str, data: str, name: str = "dataset.csv") -> str:
        """Save one page and its data.

        Args:
            key: A folder name for this page.
            html: The page source.
            data: The data, as CSV text or a marker file's text.
            name: The file name the page loads the data from.

        Returns:
            The page's address path, two folders deep so that the page's
            ``../../lib/`` links work.

        Example:
            >>> import tempfile
            >>> Site(Path(tempfile.mkdtemp())).add("0", "<p>", "a")
            '/t/0/'
        """
        folder = self.root / "t" / key
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(html)
        (folder / name).write_text(data, encoding="utf-8")
        if name == MARKER_FILE and self.inset is not None:
            (folder / INSET_FILE).write_text(self.inset, encoding="utf-8")
        return f"/t/{key}/"

    @contextmanager
    def serve(self) -> Generator[str]:
        """Serve the folder to this computer only, while the block runs.

        Returns:
            A context manager giving the server's address.
        """

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                """Ignore the request log line (``format`` and ``args``)."""

            def do_GET(self) -> None:
                """Answer a request, holding back the picture Chrome waits for."""
                if self.path.endswith(SLOW_PICTURE):
                    time.sleep(SLOW_SECONDS)
                super().do_GET()

        handler = functools.partial(Quiet, directory=str(self.root))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            server.server_close()


@dataclass
class Chrome:
    """A headless Chrome.

    Attributes:
        executable: The path of the Chrome program.
        width: The window width in pixels.
        height: The window height in pixels.
        maps_3d: Whether to draw 3D graphics in software and reach the map
            server, as a locator map needs.

    Example:
        >>> Chrome("chrome").width
        600
    """

    executable: str
    width: int = 600
    height: int = 900
    maps_3d: bool = False

    # Only this computer and Datawrapper's style and font host can be looked up.
    HOST_RULES = "MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE static.dwcdn.net"
    MAP_HOST_RULE = ", EXCLUDE tiles.dwcdn.net"

    @classmethod
    def find(cls, chosen: str | None = None, width: int = 600) -> Chrome:
        """Locate Chrome or Chromium.

        Args:
            chosen: A path or program name to use instead of searching.
            width: The window width in pixels.

        Returns:
            The browser.

        Raises:
            RenderError: If none is found.

        Example:
            >>> Chrome.find("/no/such/chrome")
            Traceback (most recent call last):
            ...
            local_render.RenderError: Chrome was not found at /no/such/chrome. Install Google Chrome or pass --chrome PATH.
        """
        names = (
            [chosen]
            if chosen
            else [MAC_CHROME, "google-chrome", "chromium", "chromium-browser", "chrome"]
        )
        for name in names:
            found = shutil.which(name)
            if found:
                return cls(found, width)
        where = f" at {chosen}" if chosen else ""
        raise RenderError(
            f"Chrome was not found{where}. Install Google Chrome or pass --chrome PATH."
        )

    def _run(self, url: str, action: str) -> str:
        """Load an address once with a fresh, throwaway profile.

        Args:
            url: The address.
            action: The Chrome switch saying what to do with the page.

        Returns:
            What Chrome printed.

        Raises:
            RenderError: If Chrome cannot start, fails or takes too long.
        """
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            rules = self.HOST_RULES
            graphics = ["--disable-gpu"]
            waiting = ["--virtual-time-budget=6000"]
            if self.maps_3d:
                rules += self.MAP_HOST_RULE
                graphics = [
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                    "--ignore-gpu-blocklist",
                ]
                # Real time: the map loads its tiles while the picture is held.
                waiting = ["--timeout=30000"]
            command = [
                self.executable,
                "--headless=new",
                *graphics,
                "--no-first-run",
                "--hide-scrollbars",
                f"--user-data-dir={profile}",
                f"--window-size={self.width},{self.height}",
                f"--host-resolver-rules={rules}",
                # A proxy would look host names up itself, skipping the rules.
                "--no-proxy-server",
                "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                *waiting,
                action,
                url,
            ]
            try:
                done = subprocess.run(  # noqa: S603 (no shell; our own arguments)
                    command, capture_output=True, text=True, timeout=90, check=True
                )
            except (OSError, subprocess.SubprocessError) as exc:
                raise RenderError(f"Chrome failed: {type(exc).__name__}") from None
        return done.stdout

    def dump_dom(self, url: str) -> str:
        """Load a page and give its HTML after its scripts ran.

        Args:
            url: The address.

        Returns:
            The HTML.
        """
        return self._run(url, "--dump-dom")

    def screenshot(self, url: str, path: Path) -> None:
        """Load a page and save a picture of the window.

        Args:
            url: The address.
            path: Where to write the PNG.

        Returns:
            Nothing.

        Raises:
            RenderError: If no picture was written.
        """
        path.unlink(missing_ok=True)
        self._run(url, f"--screenshot={path.resolve()}")
        if not path.exists():
            raise RenderError(f"Chrome did not write {path}.")


def png_name(index: int, case: str) -> str:
    """Make a safe, unique file name for a case's picture.

    Args:
        index: The case's position, starting at 0 for the baseline.
        case: The case name.

    Returns:
        A file name ending in ``.png``.

    Example:
        >>> png_name(1, "bars in ../Change!")
        '01-bars-in-Change.png'
    """
    slug = re.sub(r"[^A-Za-z0-9_]+", "-", case).strip("-")
    return f"{index:02d}-{slug[:60]}.png"


def render(
    spec: CaseFile,
    chrome: Chrome,
    embed_chart: str,
    png_dir: Path | None = None,
    fetch: Fetcher = download,
) -> list[Result]:
    """Draw the baseline and every case, and compare them.

    Maps are compared by screenshot as well as by HTML, so every case of a map
    is screenshotted even without ``png_dir``.

    Args:
        spec: The case file.
        chrome: The browser to draw with.
        embed_chart: The id of a published chart of the same type.
        png_dir: Where to save a picture of each case, or None for no pictures.
        fetch: How to download a file.

    Returns:
        The results from :func:`compare`.
    """
    names = ["baseline", *spec.cases]
    locator = spec.chart_type == LOCATOR_MAP
    chrome.maps_3d = locator
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        site = Site(Path(folder), fetch)
        page = site.load_embed(embed_chart)

        def add(key: str, name: str, markers: str | None = None) -> str:
            """Save the page of one case.

            Args:
                key: A folder name for the page.
                name: The case name.
                markers: A marker file to use instead of the case's own.

            Returns:
                The page's address path.
            """
            html = page.rewrite(
                spec.chart_type,
                spec.settings(name),
                spec.axes,
                spec.column_format,
            )
            if locator:
                return site.add(
                    key, html, markers or spec.marker_file(name), MARKER_FILE
                )
            return site.add(key, html, spec.csv)

        paths = {name: add(str(index), name) for index, name in enumerate(names)}
        # The same maps with no markers, to tell whether the markers were drawn.
        empty = {
            name: add(f"empty-{index}", name, json.dumps({"markers": []}))
            for index, name in enumerate(names)
            if locator
        }
        with site.serve() as address, ThreadPoolExecutor(4) as pool:
            doms = pool.map(lambda n: chrome.dump_dom(address + paths[n]), names)
            drawings = {
                name: Drawing.from_dom(dom, spec.chart_type)
                for name, dom in zip(names, doms, strict=True)
            }
            compare_pictures = locator or is_map(spec.chart_type)
            if png_dir or compare_pictures:
                # One screenshot per case serves both saving and comparing.
                shots = png_dir or Path(folder) / "png"
                shots.mkdir(parents=True, exist_ok=True)
                pictures = {
                    name: shots / png_name(index, name)
                    for index, name in enumerate(names)
                }
                list(
                    pool.map(
                        lambda n: chrome.screenshot(address + paths[n], pictures[n]),
                        names,
                    )
                )
                if compare_pictures:
                    drawings = {
                        name: replace(drawing, picture=pictures[name].read_bytes())
                        for name, drawing in drawings.items()
                    }
            if locator:
                bare = {
                    name: Path(folder) / f"empty-{index}.png"
                    for index, name in enumerate(names)
                }
                list(
                    pool.map(
                        lambda n: chrome.screenshot(address + empty[n], bare[n]), names
                    )
                )
                drawings = {
                    name: replace(
                        drawing,
                        # A locator map's HTML differs from one drawing to the
                        # next, so only the pictures are compared.
                        html="",
                        drawn=drawing.drawn
                        and drawing.picture != bare[name].read_bytes(),
                    )
                    for name, drawing in drawings.items()
                }
    return compare(spec, drawings)


def pick_embed_chart(chosen: str | None, chart_type: str) -> str:
    """Choose the published chart to borrow the drawing code from.

    Args:
        chosen: The id given on the command line, if any.
        chart_type: The case file's chart type.

    Returns:
        The chart id.

    Raises:
        RenderError: If no id was given and the type has no default.

    Example:
        >>> pick_embed_chart(None, "tables")
        'uFSM1'
    """
    embed_chart = chosen or DEFAULT_EMBED_CHARTS.get(chart_type)
    if not embed_chart:
        raise RenderError(
            f"There is no default chart for '{chart_type}'. Pass "
            "--embed-chart with the id of a published chart of that type."
        )
    return embed_chart


def main(argv: list[str] | None = None) -> int:
    """Run the command line tool.

    Args:
        argv: Command line words. Defaults to ``sys.argv``.

    Returns:
        The exit code: 0 on success, 1 on an error or if any case drew nothing.

    Example:
        >>> import contextlib, io
        >>> with contextlib.redirect_stderr(io.StringIO()):
        ...     main(["/no/such/file.json"])
        1
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("cases", type=Path, help="The JSON case file.")
    parser.add_argument("--png-dir", type=Path, help="Save a PNG of each case here.")
    parser.add_argument(
        "--width", type=int, default=600, help="Window width in pixels (default 600)."
    )
    parser.add_argument(
        "--embed-chart",
        help="Id of a public published chart to borrow the drawing code from. "
        f"Defaults: {', '.join(f'{k}={v}' for k, v in DEFAULT_EMBED_CHARTS.items())}.",
    )
    parser.add_argument("--chrome", help="Path of the Chrome or Chromium program.")
    args = parser.parse_args(argv)
    try:
        spec = CaseFile.from_path(args.cases)
        embed_chart = pick_embed_chart(args.embed_chart, spec.chart_type)
        chrome = Chrome.find(args.chrome, args.width)
        results = render(spec, chrome, embed_chart, args.png_dir)
    except RenderError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(format_table(results))
    if any(result.verdict == "NOTHING DRAWN" for result in results):
        print(
            "Error: nothing was drawn for at least one case. Check the data and "
            "settings, or try another --embed-chart.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
