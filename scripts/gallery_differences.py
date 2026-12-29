"""Find where a gallery example's settings differ from the chart it recreates.

Each example in ``docs/gallery/examples/`` recreates a saved chart in
``tests/samples/``. This module loads the saved chart into the library, runs the
example, and compares every setting the library knows about, along with the data.

Some differences are fine, for example a setting left over from an earlier version of
the chart that no longer does anything. Those are listed, each with its reason, in
``docs/gallery/differences.toml``. A test fails when an example has a difference that is
not in that file, so a missing or wrong setting cannot slip in unnoticed.

Settings the library has no field for are not compared here.
``scripts/sample_coverage.py`` lists those.

``scripts/compare_gallery.py`` prints the differences for one example.
"""

from __future__ import annotations

import html
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any, cast

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "scripts"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from gallery_markers import (  # noqa: E402
    drop_unused_map_settings,
    marker_differences,
)

from datawrapper.charts import LocatorMap  # noqa: E402
from datawrapper.charts.base import BaseChart  # noqa: E402
from datawrapper.charts.models.computed_columns import ComputedColumn  # noqa: E402
from tests.utils.roundtrip import (  # noqa: E402
    ID_KEYED_LISTS,
    build_chart,
    flatten,
    load_sample,
)

DIFFERENCES = ROOT / "docs" / "gallery" / "differences.toml"

# The heading in differences.toml for settings that never matter in any example.
EVERY_EXAMPLE = "every example"

# Setting to (original, example). None means the chart does not have the setting.
Differences = dict[str, tuple[object, object]]

# Bookkeeping that never changes how a chart looks, and the links and buttons under it.
# Edited cells are compared as part of the data, not as settings.
IGNORED = re.compile(
    r"^(custom|publish|data\.changes)\b|\.sharing\.|\.(id|_index)$"
    r"|^data\.(upload-method|external-|use-datawrapper-cdn)"
    r"|^data\.column-format\..+\.(type|ignore)$"
)
# Settings named after a row, column or value in the data, such as the color of a
# country. The name is the part in brackets.
NAMED_AFTER_DATA = re.compile(
    r"^visualize\.(?:color-category\.(?:map|categoryLabels)|lines)\.(.+?)"
    r"(?:\.(?:width|color|title|dash|interpolation|symbols|valueLabels|colorKey|bgStroke"
    r"|directLabel)\b.*)?$"
)
LABELS = "visualize.color-category.categoryLabels."
# Values that mean "not set". False is not one of them, because Datawrapper turns some
# settings on when they are missing.
EMPTY = (None, "", {}, [], ["", ""])
# What Datawrapper draws when a chart, a table column or a map leaves the setting out. Its editor
# often saves these values anyway, so having one is the same as not having it.
STARTING_VALUES: dict[str, object] = {
    "visualize.columns.*.alignment": "auto",
    "visualize.columns.*.alignmentVertical": "middle",
    "visualize.columns.*.borderRight": "none",
    "visualize.columns.*.compactMode": False,
    "visualize.columns.*.sparkline.baseline": False,
    "visualize.columns.*.sparkline.baselineAt": 0,
    "visualize.columns.*.sparkline.dotMax": False,
    "visualize.columns.*.sparkline.dotMin": False,
    "visualize.heatmap.palette": 0,
    "visualize.legend.interactive": False,
    "visualize.legend.showTitle": True,
    "visualize.rows.*.stickTo": "top",
    "visualize.sort-by": "first",
    "visualize.columns.*.customColor": False,
    "visualize.columns.*.flagStyle": "1x1",
    "visualize.columns.*.minWidth": 30.0,
    "visualize.columns.*.replaceFlags": False,
    "visualize.columns.*.showOnDesktop": True,
    "visualize.columns.*.showOnMobile": True,
    "visualize.columns.*.sortable": True,
    "visualize.columns.*.style.bold": False,
    "visualize.columns.*.style.italic": False,
    "visualize.columns.*.style.underline": False,
    "visualize.columns.*.style.fontSize": 1.0,
    "visualize.labels.enabled": False,
    "visualize.labels.places*.inverted": False,
    "visualize.avoid-label-overlap": True,
    "visualize.blend-multiply": False,
    "visualize.clusterTooltip.enabled": False,
    "visualize.clustering.enabled": False,
    "visualize.colorscale.interpolation": "equidistant",
    "visualize.colorscale.palette": 0,
    "visualize.columns.*.barNoBackground": False,
    "visualize.columns.*.customBarColor": False,
    "visualize.columns.*.heatmap.enabled": False,
    "visualize.hide-empty-regions": False,
    "visualize.hide-region-borders": False,
    "visualize.legends.color.enabled": True,
    "visualize.legends.color.interactive": False,
    "visualize.legends.color.labels": "ranges",
    "visualize.legends.color.offsetX": 0.0,
    "visualize.legends.color.offsetY": 0.0,
    "visualize.legends.color.orientation": "horizontal",
    "visualize.legends.color.position": "above",
    "visualize.legends.color.reverse": False,
    "visualize.legends.combined.orientation": "horizontal",
    "visualize.legends.size.offsetX": 0.0,
    "visualize.legends.size.offsetY": 0.0,
    "visualize.legends.size.showValues": True,
    "visualize.legends.size.valuesSetting": "auto",
    "visualize.map-align": "center",
    "visualize.map-padding": 0.0,
    "visualize.mapView": "full",
    "visualize.min-label-zoom": 1.0,
    "visualize.miniMap.enabled": False,
    "visualize.outlines": False,
    "visualize.patterns.enabled": False,
    "visualize.responsive-symbol-size": False,
    "visualize.search.enabled": False,
    "visualize.symbol-color": 0.0,
    "visualize.symbol-shape": "circle",
    "visualize.tooltip.sticky": True,
    "visualize.connect-bars": False,
    "visualize.label-colors": False,
    "visualize.value-label-alignment": "left",
    "visualize.zoom-button-pos": "br",
    "visualize.zoomable": False,
}


class ExampleDifferences:
    """Compares one example's chart with the saved chart it recreates.

    Args:
        name: The example, such as ``"area/migration"``.
        chart: The chart the example builds.

    Example:
        >>> ExampleDifferences("area/migration", chart).find()  # doctest: +SKIP
        {'visualize.range-annotations[0].strokeWidth': (1.0, 2.0)}
    """

    def __init__(self, name: str, chart: BaseChart) -> None:
        self.name = name
        self.chart = chart
        self.original = build_chart(type(chart), *load_sample(*name.split("/")))
        # What is left here are settings the library has no field for.
        self.original.raw_metadata = {}

    def find(self) -> Differences:
        """List every difference in settings and data.

        Returns:
            Setting to its value in the original and in the example.

        Example:
            >>> ExampleDifferences("pie/land-use", chart).find()  # doctest: +SKIP
            {'visualize.group.text': ('Other', None)}
        """
        before, after = _settings(self.original), _settings(self.chart)
        for settings in (before, after):
            _drop_unused_table_parts(settings, self.chart)
            _drop_unused_map_parts(settings)
            _drop_switched_off_map_parts(settings)
            if isinstance(self.chart, LocatorMap):
                drop_unused_map_settings(settings["visualize"])
        _put_notes_in_same_order(before, after)
        old, new = flatten(before), flatten(after)
        is_locator = isinstance(self.chart, LocatorMap)
        table, new_table = (
            # A locator map has markers instead of a table.
            [] if is_locator else _table(chart, settings)
            for chart, settings in ((self.original, before), (self.chart, after))
        )
        in_data = {_plain(cell) for row in [*table, *new_table] for cell in row}
        for settings in (before, after):
            in_data |= settings["describe"].get("computed-columns", {}).keys()
        found: Differences = {}
        for key in sorted(old.keys() | new.keys()):
            named = NAMED_AFTER_DATA.match(key)
            if IGNORED.search(key) or (named and _plain(named[1]) not in in_data):
                continue
            was, now = old.get(key), new.get(key)
            if named and key.startswith(LABELS):
                # A label that repeats the name is what you get without one.
                name = _plain(named[1])
                was, now = (None if _plain(v) == name else v for v in (was, now))
            if not _same(was, now) and not _is_starting_value(key, was, now):
                found[key] = (old.get(key), new.get(key))
        if is_locator:
            inset = after["visualize"].get("miniMap") or {}
            if inset.get("opt") == "boundary" and self.chart._outline() is None:
                # Datawrapper leaves out the whole inset, and says nothing.
                found["visualize.miniMap.outline"] = ("a shape", None)
            return found | marker_differences(
                str(self.original.serialize_data()), str(self.chart.serialize_data())
            )
        return found | _table_differences(table, new_table)

    def explain(
        self, accepted: dict[str, dict[str, str]]
    ) -> tuple[Differences, dict[str, str]]:
        """Split the differences into those without and those with a reason.

        Args:
            accepted: The reasons, from :func:`load_accepted`.

        Returns:
            The differences without a reason, and setting to reason for the others.

        Example:
            >>> differences.explain(load_accepted())  # doctest: +SKIP
            ({}, {'visualize.group.text': 'No slices are grouped.'})
        """
        reasons = accepted.get(EVERY_EXAMPLE, {}) | accepted.get(self.name, {})
        unexplained: Differences = {}
        explained: dict[str, str] = {}
        for setting, values in self.find().items():
            why = [text for name, text in reasons.items() if matches(setting, name)]
            if why:
                explained[setting] = why[-1]
            else:
                unexplained[setting] = values
        return unexplained, explained


def load_accepted(path: Path = DIFFERENCES) -> dict[str, dict[str, str]]:
    """Read the differences that are fine, and why.

    Args:
        path: The TOML file.

    Returns:
        Example name to its settings, each with a reason. In a setting, ``*`` stands
        for any text.

    Example:
        >>> load_accepted()["pie/land-use-germany"]  # doctest: +SKIP
        {'visualize.group.text': 'Nothing is grouped, so this name is not shown.'}
    """
    return cast(
        "dict[str, dict[str, str]]", tomllib.loads(path.read_text(encoding="utf-8"))
    )


def matches(setting: str, pattern: str) -> bool:
    """Tell whether a setting is the one a line in ``differences.toml`` means.

    Args:
        setting: The setting's full name.
        pattern: The name in the file, where ``*`` stands for any text.

    Returns:
        Whether they match.

    Example:
        >>> matches("visualize.lines.Rain.width", "visualize.lines.*.width")
        True
    """
    parts = (re.escape(part) for part in pattern.split("*"))
    # Column names can hold line breaks, which * should match too.
    return re.fullmatch(".*".join(parts), setting, re.DOTALL) is not None


def _settings(chart: BaseChart) -> dict[str, Any]:
    """Give the settings a chart would save.

    Args:
        chart: The chart.

    Returns:
        The title and language, and everything in ``metadata``, with annotations as
        lists.

    Example:
        >>> _settings(dw.BarChart(title="Hi"))["title"]  # doctest: +SKIP
        'Hi'
    """
    model = json.loads(json.dumps(chart.serialize_model(), default=str))
    settings = {
        "title": model.get("title"),
        "language": model.get("language"),
        **model["metadata"],
    }
    order = settings.get("data", {}).get("column-order")
    if order == list(range(len(order or []))):
        del settings["data"]["column-order"]  # The columns stay where they are.
    # Datawrapper treats its two ways of saving computed columns the same.
    computed = ComputedColumn.read_list(settings["describe"].get("computed-columns"))
    settings["describe"]["computed-columns"] = {
        column.name: column.formula.strip() or "(empty)" for column in computed
    }
    visualize = settings.get("visualize", {})
    for key in ID_KEYED_LISTS:
        if isinstance(visualize.get(key), dict):
            visualize[key] = list(visualize[key].values())
    for key in ("range-annotations", "text-annotations"):
        shown = [note for note in visualize.get(key) or [] if not _is_hidden(note)]
        for note in shown:
            _drop_unused_parts(note)
        visualize[key] = shown
    return _keep_formats_as_text(settings)


def _is_hidden(note: dict[str, Any]) -> bool:
    """Tell whether an annotation is switched off on every screen size.

    Args:
        note: A text or range annotation.

    Returns:
        Whether nobody ever sees it.

    Example:
        >>> _is_hidden({"text": "Old note", "showDesktop": False, "showMobile": False})
        True
    """
    return note.get("showDesktop") is False and note.get("showMobile") is False


def _drop_unused_parts(note: dict[str, Any]) -> None:
    """Take out the parts of an annotation that Datawrapper does not use.

    A shaded range has no outline, so its line width does nothing. A range along one
    axis ignores its position on the other one. A line to the data that is switched off
    has no use for its shape. ``y`` is the axis used when none is named.

    Args:
        note: A text or range annotation. Changed in place.

    Returns:
        None.

    Example:
        >>> note = {
        ...     "type": "x",
        ...     "display": "range",
        ...     "strokeWidth": 1,
        ...     "position": {"x0": 1, "x1": 2, "y0": 1, "y1": 2},
        ... }
        >>> _drop_unused_parts(note)
        >>> note
        {'type': 'x', 'display': 'range', 'position': {'x0': 1, 'x1': 2}}
    """
    position = note.get("position") or {}
    if position.get("yAxis") == "y":
        del position["yAxis"]
    line = note.get("connectorLine")
    if isinstance(line, dict) and not line.get("enabled"):
        del note["connectorLine"]
    if note.get("display") == "range":
        note.pop("strokeWidth", None)
        note.pop("strokeType", None)
    for unused in {"x": ("y0", "y1"), "y": ("x0", "x1")}.get(note.get("type", ""), ()):
        position.pop(unused, None)


def _drop_unused_table_parts(settings: dict[str, Any], chart: BaseChart) -> None:
    """Take out the parts of a table's column settings that do nothing.

    Settings for a column the data does not have do nothing. Neither does a width that is
    not fixed, or the color of a line that is not drawn.

    Args:
        settings: The settings, from :func:`_settings`. Changed in place.
        chart: The chart they came from.

    Returns:
        None.

    Example:
        >>> _drop_unused_table_parts(settings, chart)  # doctest: +SKIP
    """
    columns = settings.get("visualize", {}).get("columns")
    if not isinstance(columns, dict):
        return
    if not settings.get("data", {}).get("transpose"):
        frame: Any = chart.data
        names = {str(name) for name in frame.columns}
        for name in columns.keys() - names:
            del columns[name]
    for column in columns.values():
        if not column.get("fixedWidth"):
            for unused in ("fixedWidth", "width", "minWidth"):
                column.pop(unused, None)
        if column.get("borderLeft") in (None, "none"):
            column.pop("borderLeft", None)
            column.pop("borderLeftColor", None)


def _drop_unused_map_parts(settings: dict[str, Any]) -> None:
    """Take out the parts of a map's colors and color key that do nothing.

    A smooth scale has no steps, and a stepped one is not spread smoothly. The words for
    low, medium and high only show when the key has custom labels.

    Args:
        settings: The settings, from :func:`_settings`. Changed in place.

    Returns:
        None.

    Example:
        >>> settings = {
        ...     "visualize": {
        ...         "colorscale": {
        ...             "mode": "discrete",
        ...             "interpolation": "equidistant",
        ...             "stopCount": 5,
        ...         }
        ...     }
        ... }
        >>> _drop_unused_map_parts(settings)
        >>> settings["visualize"]["colorscale"]
        {'mode': 'discrete', 'stopCount': 5}
    """
    visualize = settings.get("visualize", {})
    scale = visualize.get("colorscale")
    if isinstance(scale, dict):
        smooth = scale.get("mode", "continuous") == "continuous"
        unused = ("stops", "stopCount", "customStops") if smooth else ("interpolation",)
        for name in unused:
            scale.pop(name, None)
    legends = visualize.get("legends")
    key = legends.get("color") if isinstance(legends, dict) else None
    if isinstance(key, dict):
        if key.get("labels") != "custom":
            for name in ("labelMin", "labelCenter", "labelMax"):
                key.pop(name, None)
            # A scale is smooth unless it says otherwise. Saying so only makes a
            # difference to a key with its own words.
            if isinstance(scale, dict) and scale.get("mode") == "continuous":
                del scale["mode"]
        if not key.get("title"):
            key.pop("titleEnabled", None)


def _drop_switched_off_map_parts(settings: dict[str, Any]) -> None:
    """Take out the details of map features that are switched off or not in use.

    The editor saves every detail of a feature, such as the size of an inset map, even
    when the map does not have one.

    Args:
        settings: The settings, from :func:`_settings`. Changed in place. Charts without
            a base map are left alone.

    Returns:
        None.

    Example:
        >>> settings = {
        ...     "visualize": {
        ...         "basemap": "world-2019",
        ...         "miniMap": {"enabled": False, "size": 120},
        ...     }
        ... }
        >>> _drop_switched_off_map_parts(settings)
        >>> settings["visualize"]["miniMap"]
        {'enabled': False}
    """
    visualize = settings.get("visualize", {})
    axes = settings.get("axes") or {}
    if not visualize.get("basemap"):
        return
    legends = visualize.get("legends")
    size_key = legends.get("size") if isinstance(legends, dict) else None
    features = [
        visualize.get(name)
        for name in ("clustering", "clusterTooltip", "miniMap", "search")
    ]
    for part in [*features, visualize.get("symbol-stroke"), size_key]:
        if isinstance(part, dict) and part.get("enabled") is False:
            for name in part.keys() - {"enabled"}:
                del part[name]
    stripes = visualize.get("patterns")
    if not (isinstance(stripes, dict) and stripes.get("enabled")):
        visualize.pop("patterns", None)
        if isinstance(legends, dict):
            legends.pop("pattern", None)
    if not (visualize.get("clustering") or {}).get("enabled"):
        visualize.pop("cluster-color-aggr", None)
    if visualize.get("mapView") != "crop":
        visualize.pop("mapViewCropPadding", None)
    if axes.get("area"):
        visualize.pop("fixed-size", None)  # A column sets the size.
    if visualize.get("symbol-shape") != "arrow":
        for name in [key for key in visualize if key.startswith("arrow-")]:
            del visualize[name]
        visualize.pop("symbol-color-negative", None)


def _keep_formats_as_text(settings: dict[str, Any]) -> dict[str, Any]:
    """Stop number formats such as ``0.000`` from being read as the number zero.

    Args:
        settings: The settings, or a group of them.

    Returns:
        The same settings with quotation marks around each number format.

    Example:
        >>> _keep_formats_as_text({"value-label-format": "0.00", "size": "3"})
        {'value-label-format': "'0.00'", 'size': '3'}
    """
    kept: dict[str, Any] = {}
    for key, value in settings.items():
        if isinstance(value, dict):
            kept[key] = _keep_formats_as_text(value)
        elif isinstance(value, list):
            kept[key] = [
                _keep_formats_as_text(item) if isinstance(item, dict) else item
                for item in value
            ]
        elif isinstance(value, str) and value and "format" in key.lower():
            kept[key] = f"'{value}'"
        else:
            kept[key] = value
    return kept


def _put_notes_in_same_order(before: dict[str, Any], after: dict[str, Any]) -> None:
    """Pair each annotation in the original with the most similar one in the example.

    Annotations are saved in a list, and their order hardly ever matters. Without this,
    two notes that swapped places would look like many changed settings.

    Args:
        before: The original's settings.
        after: The example's settings. Its lists are put in the original's order.

    Returns:
        None.

    Example:
        >>> old = {"visualize": {"overlays": [{"title": "a"}, {"title": "b"}]}}
        >>> new = {"visualize": {"overlays": [{"title": "b"}, {"title": "a"}]}}
        >>> _put_notes_in_same_order(old, new)
        >>> new["visualize"]["overlays"]
        [{'title': 'a'}, {'title': 'b'}]
    """
    for key in ID_KEYED_LISTS:
        left = list(after.get("visualize", {}).get(key) or [])
        if not left:
            continue
        ordered = []
        for note in before.get("visualize", {}).get(key) or []:
            if left:
                closest = min(left, key=lambda other: _how_different(note, other))
                left.remove(closest)
                ordered.append(closest)
        after["visualize"][key] = ordered + left


def _how_different(one: dict[str, Any], other: dict[str, Any]) -> int:
    """Count the settings two annotations do not share.

    Args:
        one: An annotation.
        other: Another annotation.

    Returns:
        The number of settings that differ. The text counts for more than the rest.

    Example:
        >>> _how_different({"text": "a", "size": 12}, {"text": "a", "size": 14})
        1
    """
    old, new = flatten(one), flatten(other)
    different = [
        k for k in old.keys() | new.keys() if not _same(old.get(k), new.get(k))
    ]
    return len(different) + 20 * ("text" in different)


def _same(one: object, other: object) -> bool:
    """Tell whether two saved values mean the same.

    Rounded numbers count as the same, because an example says 1,330,000 where someone
    dragging a note in the editor saved 1,329,923.3141. So does a day without its time.

    Args:
        one: A value.
        other: Another value.

    Returns:
        Whether they mean the same.

    Example:
        >>> _same(1329923.3141, 1330000), _same("1994/08/01 20:41", "1994/08/01")
        (True, True)
        >>> _same(1, 2)
        False
    """
    if one in EMPTY and other in EMPTY:
        return True
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(_same, one, other))
    if isinstance(one, float) and isinstance(other, float):
        return abs(one - other) <= 0.01 * max(abs(one), abs(other))
    if isinstance(one, str) and isinstance(other, str):
        one, other = _plain(one), _plain(other)
        return one == other or bool(
            re.fullmatch(re.escape(other) + r" \d\d:\d\d(:\d\d)?", one)
        )
    return one == other


def _is_starting_value(setting: str, was: object, now: object) -> bool:
    """Tell whether one chart only says what the other gets without saying it.

    Args:
        setting: The setting's full name.
        was: The original's value, or None.
        now: The example's value, or None.

    Returns:
        Whether one value is missing and the other is what Datawrapper starts with.

    Example:
        >>> _is_starting_value("visualize.columns.Year.sortable", True, None)
        True
        >>> _is_starting_value("visualize.columns.Year.sortable", False, None)
        False
    """
    if (was is None) == (now is None):
        return False
    given = now if was is None else was
    return any(
        given == start and matches(setting, name)
        for name, start in STARTING_VALUES.items()
    )


def _plain(value: object) -> str:
    """Write a value so that differences nobody can see are gone.

    Args:
        value: A setting's value or a cell of the data.

    Returns:
        The text without HTML codes, extra spaces or line breaks at the end. A missing
        value is empty text.

    Example:
        >>> _plain("Over &gt;25&nbsp; years<br>"), _plain(2020.0)
        ('Over >25 years', '2020')
    """
    if pd.api.types.is_scalar(value) and pd.isna(value):
        return ""
    text = re.sub(r"\s+", " ", html.unescape(str(value)).replace("\xa0", " "))
    text = re.sub(r" ?<br ?/?> ?", "\n", text)
    text = re.sub(r" ?(<[^<>]+>) ?", r"\1", text).strip()
    if re.fullmatch(r"-?\d+\.\d+", text):
        text = text.rstrip("0").rstrip(".")
    return text


def _table(chart: BaseChart, settings: dict[str, Any]) -> list[list[object]]:
    """Give a chart's data the way the chart shows it, with its edited cells.

    Args:
        chart: The chart.
        settings: Its settings, from :func:`_settings`.

    Returns:
        The rows, starting with the column names.

    Example:
        >>> _table(chart, _settings(chart))[0]  # doctest: +SKIP
        ['Year', 'Europe', 'Asia']
    """
    frame: Any = chart.data
    rows: list[list[object]] = [
        list(frame.columns),
        *frame.astype(object).to_numpy().tolist(),
    ]
    saved = settings.get("data", {})
    if saved.get("transpose"):
        rows = [list(column) for column in zip(*rows, strict=True)]
    uploaded = [list(row) for row in rows]
    changes = saved.get("changes") or []
    if isinstance(changes, dict):
        changes = sorted(changes.values(), key=lambda change: change.get("_index", 0))
    for change in changes:
        row, column = int(change.get("row", 0)), int(change.get("column", 0))
        if not change.get("ignored") and row < len(rows) and column < len(rows[row]):
            # Emptying an edited cell brings back what was uploaded.
            rows[row][column] = change.get("value") or uploaded[row][column]
    return rows


def _table_differences(
    before: list[list[object]], after: list[list[object]]
) -> Differences:
    """List the cells that differ between two tables.

    Args:
        before: The original's rows.
        after: The example's rows.

    Returns:
        The size of the tables if that differs, otherwise the cells that differ.

    Example:
        >>> _table_differences([["Year"], [2020]], [["Year"], [2021]])
        {'cell[1][0]': ('2020', '2021')}
        >>> _table_differences([["Year"], [2020]], [["Year"]])
        {'data': ('2 rows of 1', '1 rows of 1')}
    """
    sizes = tuple(f"{len(t)} rows of {len(t[0])}" for t in (before, after))
    if sizes[0] != sizes[1]:
        return {"data": (sizes[0], sizes[1])}
    return {
        f"cell[{r}][{c}]": (_plain(old), _plain(new))
        for r, (old_row, new_row) in enumerate(zip(before, after, strict=True))
        for c, (old, new) in enumerate(zip(old_row, new_row, strict=True))
        if _plain(old) != _plain(new)
    }
