"""The settings that Datawrapper's maps are built from.

This module holds :class:`MapColorScale`, which controls how the values of a map
become colors, :class:`MapColorLegend`, the key that explains them,
:class:`MapPlaceLabel`, a place name on the map, :class:`MapInset`, the small map
in a corner that shows where the map is, :class:`MapPatterns` and
:class:`MapPattern`, the stripes drawn over regions, and
:class:`MapPatternLegend`, the key that explains the stripes.
"""

import re
from typing import ClassVar, Literal, Self, get_args

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    PrivateAttr,
    ValidationInfo,
    field_validator,
    model_validator,
)

from datawrapper.charts.models.known_settings import KnownSettings

from .colors import (
    FROM_DATAWRAPPER,
    ColorInterpolation,
    ColorLegend,
    ColorScale,
    ColorValue,
    is_saved,
    read_choice,
    read_color_map,
    read_number,
    read_size,
    whole,
)
from .settings import InitData, JsonObject, SettingsReader

#: How a smooth map scale spreads its colors over the numbers. Saved maps can
#: also hold ``quantiles-3``, which the published list leaves out.
MapInterpolation = Literal[ColorInterpolation, "quantiles-3"]

#: Where a map's legend sits: outside the map, or on top of it.
MapLegendPosition = Literal[
    "above",
    "below",
    "inside-left-top",
    "inside-center-top",
    "inside-right-top",
    "inside-left-bottom",
    "inside-center-bottom",
    "inside-right-bottom",
]

#: Which way a map's legend runs
MapLegendOrientation = Literal["horizontal", "vertical"]

#: The kind of place a label names, which sets its symbol and text style
MapPlaceKind = Literal["point", "capital", "country", "region"]

#: Where a place label's text sits, seen from the place: top, middle or bottom,
#: then left, center or right.
MapPlaceAlignment = Literal["tl", "tc", "tr", "ml", "mc", "mr", "bl", "bc", "br"]

#: A flat inset map of the area around the map, or a globe
MapInsetKind = Literal["region", "globe"]

#: The corner of the map an inset sits in
MapInsetPosition = Literal["top-left", "top-right", "bottom-left", "bottom-right"]

#: Which way the lines of a pattern run
MapPatternDirection = Literal["diagonal-up", "diagonal-down", "vertical", "horizontal"]

#: How pattern lines are colored: to stand out from the region under them, in
#: one of three greys (white, grey, black) or in the map's background color.
MapPatternColor = Literal[
    "auto-contrast", "greyscale-1", "greyscale-2", "greyscale-3", "background"
]

#: The positions of the old ``legend`` setting, by their names in ``legends``.
_OLD_MAP_POSITIONS = {
    "mt": "above",
    "mb": "below",
    "tl": "inside-left-top",
    "tc": "inside-center-top",
    "tr": "inside-right-top",
    "bl": "inside-left-bottom",
    "bc": "inside-center-bottom",
    "br": "inside-right-bottom",
}


def convert_old_legend(visualize: JsonObject) -> JsonObject:
    """Turn a map's old ``legend`` setting into ``legends``, as Datawrapper does.

    Datawrapper converts an old map this way each time it draws it, but only when
    the map has no ``legends``. Anything it does not know about is carried over.

    Args:
        visualize: The map's ``visualize`` settings. They are not changed.

    Returns:
        New settings with ``legends`` in place of ``legend``, or ``visualize``
        itself when there is nothing to convert.

    Examples:
        >>> new = convert_old_legend({"legend": {"position": "tr", "title": "Rate"}})
        >>> new["legends"]["color"]
        {'position': 'inside-right-top', 'title': 'Rate', 'titleEnabled': True}
    """
    old = visualize.get("legend")
    if "legends" in visualize or not isinstance(old, dict):
        return visualize
    color = dict(old)
    position = color.get("position")
    if position:
        color["position"] = _OLD_MAP_POSITIONS.get(str(position), "above")
    for before, after in (("offsetLeft", "offsetX"), ("offsetTop", "offsetY")):
        if SettingsReader(color).get_number(before) is not None:
            color[after] = color.pop(before)
    if "titleEnabled" not in color:
        shown = color.pop("showTitle", None)
        title = bool(color.get("title"))
        color["titleEnabled"] = shown if isinstance(shown, bool) else title
    new = {name: value for name, value in visualize.items() if name != "legend"}
    new["legends"] = {"color": color}
    return new


#: The number formats of the old ``map-key-format`` setting, by their new form
_OLD_FORMATS = {
    "f": "0",
    ".1f": "0.0",
    ".2f": "0.00",
    ".3f": "0.000",
    ".0%": "0%",
    ".1%": "0.0%",
    ".2%": "0.00%",
    ".0s": "0a",
    ".1s": "0.0a",
    ".2s": "0.00a",
    ".3s": "0.000a",
}

#: A column name in the text of an old tooltip, such as ``{{ name }}``
_OLD_TOOLTIP_NAME = re.compile(r"{{ *([a-zA-Z0-9_]+) *}}")


def _placeholder(name: str) -> str:
    """Turn a column name into the name a tooltip refers to it by.

    Args:
        name: The column name.

    Returns:
        The name in lower case, with spaces and dashes as underscores, as
        Datawrapper writes it.

    Examples:
        >>> _placeholder("Number of Farmer Markets"), _placeholder("2019 total")
        ('number_of_farmer_markets', '_2019_total')
    """
    text = re.sub(r"\s+", "_", name.lower())
    text = re.sub(r"[^A-Za-z0-9_-]+", "", text).replace("-", "_")
    text = re.sub(r"__+", "_", text).strip("_")
    text = re.sub(r"^(\d)", r"_\1", text)
    return re.sub(r"^(and|or|in|true|false)$", r"\1_", text)


def rename_tooltip_text(text: str, fields: JsonObject) -> str:
    """Give an old tooltip's text the names Datawrapper uses now.

    Args:
        text: The old title or text.
        fields: The old ``fields`` setting: each name used in the text, and the
            column it stands for.

    Returns:
        The text with each known name replaced.

    Examples:
        >>> rename_tooltip_text("{{ Total }} markets", {"Total": "Total markets"})
        '{{ total_markets }} markets'
    """

    def rename(match: re.Match[str]) -> str:
        column = fields.get(match.group(1))
        if not column:
            return match.group(0)
        return "{{ " + _placeholder(str(column)) + " }}"

    return _OLD_TOOLTIP_NAME.sub(rename, text)


def convert_old_tooltip(tooltip: JsonObject) -> JsonObject:
    """Turn a tooltip saved without ``enabled`` into the current form.

    Datawrapper switches such a tooltip on when it has a title or text, makes it
    stay open after a click, and renames the columns in it using ``fields``.

    Args:
        tooltip: The saved ``tooltip`` settings. They are not changed.

    Returns:
        The new settings.

    Examples:
        >>> convert_old_tooltip({"title": "{{ Name }}", "fields": {"Name": "Name"}})
        {'enabled': True, 'sticky': True, 'body': '', 'title': '{{ name }}', 'migrated': True}
    """
    new: JsonObject = {"enabled": False, "sticky": True, "body": "", "title": ""}
    title, body = tooltip.get("title"), tooltip.get("body")
    if title or body:
        fields = tooltip.get("fields")
        for name, value in (("body", body), ("title", title)):
            text = str(value) if value else ""
            new[name] = (
                rename_tooltip_text(text, fields) if isinstance(fields, dict) else text
            )
        new["migrated"] = True
        new["enabled"] = True
    return new


def _old_gradient_scale(gradient: JsonValue, categories: JsonValue) -> JsonObject:
    """Build a color scale from the old ``gradient`` and ``categories`` settings.

    Args:
        gradient: The old ``gradient`` setting, if any.
        categories: The old ``categories`` setting, if any.

    Returns:
        The ``colorscale`` Datawrapper draws from them.

    Examples:
        >>> scale = _old_gradient_scale(None, {"Yes": "#000000"})
        >>> scale["map"], scale["mode"]
        ({'Yes': '#000000'}, 'continuous')
    """
    no_colors: list[JsonValue] = []
    no_order: list[JsonValue] = []
    no_labels: JsonObject = {}
    mapping = categories if isinstance(categories, dict) else {}
    scale: JsonObject = {
        "mode": "continuous",
        "stops": "quantiles",
        "interpolation": "equidistant",
        "colors": no_colors,
        "rangeMin": "",
        "rangeMax": "",
        "rangeCenter": "",
        "stopCount": 5,
        "palette": 0,
        "categoryOrder": no_order,
        "categoryLabels": no_labels,
        "map": mapping,
    }
    if not isinstance(gradient, dict):
        return scale
    colors = gradient.get("colors")
    if isinstance(colors, list):
        scale["colors"] = [
            {"color": stop.get("c"), "position": stop.get("p")}
            for stop in colors
            if isinstance(stop, dict)
        ]
    stops = gradient.get("stops")
    if not isinstance(stops, list):
        return scale
    entries = [stop for stop in stops if isinstance(stop, dict)]
    for name, position in (("rangeMin", 0), ("rangeMax", 1)):
        for stop in entries:
            if stop.get("p") == position:
                scale[name] = stop.get("v")
                break
    if len(stops) == 3:
        for stop in entries:
            where = stop.get("p")
            if isinstance(where, int | float) and abs(where - 0.5) < 0.03:
                scale["rangeCenter"] = stop.get("v")
                break
        scale["interpolation"] = "quantiles-3"
    elif len(stops) > 3:
        scale["interpolation"] = "quantiles-5" if len(stops) < 6 else "quantiles-6"
    return scale


def is_set(value: object) -> bool:
    """Say whether Datawrapper's drawing code takes a saved value as present.

    It is JavaScript, where an empty list or dictionary counts as present.

    Args:
        value: The saved value.

    Returns:
        ``False`` for ``None``, ``False``, zero and empty text.

    Examples:
        >>> is_set({}), is_set([]), is_set("")
        (True, True, False)
    """
    return value not in (None, False, 0, "")


def convert_old_map_settings(visualize: JsonObject, chart_type: str) -> JsonObject:
    """Turn a map's old settings into current ones, as Datawrapper does.

    Datawrapper converts an old map this way each time it draws it. A current
    setting saved next to an old one would be overwritten or lost, so the old
    ones are converted once, when the map is loaded. These are converted:

    * ``gradient`` and ``categories`` become ``colorscale``.
    * A ``tooltip`` saved with ``fields`` and without ``enabled`` (see
      :func:`convert_old_tooltip`).
    * ``map-key-position``, with ``map-key-title`` and ``map-key-format``,
      becomes the color legend.
    * ``legend`` becomes ``legends``.

    Args:
        visualize: The map's ``visualize`` settings. They are not changed.
        chart_type: The Datawrapper chart type, which decides whether an old
            color legend shows.

    Returns:
        New settings, or ``visualize`` itself when there is nothing to convert.

    Examples:
        >>> new = convert_old_map_settings(
        ...     {"map-key-position": "tr", "map-key-title": "Rate"},
        ...     "d3-maps-choropleth",
        ... )
        >>> new["legends"]["color"]["position"], new["min-label-zoom"]
        ('inside-right-top', 1.5)
    """
    new = dict(visualize)
    changed = False
    # Datawrapper builds a new color scale over any that is saved.
    if is_set(new.get("gradient")) or is_set(new.get("categories")):
        new["colorscale"] = _old_gradient_scale(
            new.pop("gradient", None), new.pop("categories", None)
        )
        changed = True
    tooltip = new.get("tooltip")
    # Only ``fields`` marks a tooltip as old. A map built with this library can
    # hold a tooltip with no ``enabled``, which must not be rewritten.
    if isinstance(tooltip, dict) and "enabled" not in tooltip and "fields" in tooltip:
        new["tooltip"] = convert_old_tooltip(tooltip)
        changed = True
    position = new.get("map-key-position")
    if position:
        if chart_type == "d3-maps-choropleth":
            shown = position != "hidden" or (
                new.get("map-key-auto") is False and new.get("map-key-stops") == ""
            )
        else:
            shown = new.get("show-map-key") is not False
        legend: JsonObject = {
            "enabled": shown,
            "orientation": "vertical",
            "position": position if shown else "mt",
            "title": new.pop("map-key-title", None) or "",
            "size": 100,
            "offsetY": 0,
            "offsetX": 0,
            "labels": "ranges",
            "reverse": False,
            "interactive": False,
        }
        number_format = new.pop("map-key-format", None)
        if isinstance(number_format, str):
            legend["labelFormat"] = _OLD_FORMATS.get(number_format, number_format)
        new["legend"] = legend
        del new["map-key-position"]
        new.setdefault("min-label-zoom", 1.5)
        changed = True
    converted = convert_old_legend(new)
    if "legends" in new:
        # Datawrapper ignores ``legend`` when there is a ``legends``.
        if position:
            del converted["legend"]
    elif converted is not new:
        changed = True
        legends = SettingsReader(converted).section("legends").section("color")
        # The zoom buttons of an old map stay where they were.
        if legends.get_str("position") == "inside-right-bottom":
            converted.setdefault("zoom-button-pos", "br")
    return converted if changed else visualize


class MapColorScale(ColorScale):
    """How the values of a map become colors.

    Give one to ``ChoroplethMap(color_scale=...)``. Every setting is optional.
    One that is left as ``None`` is not saved, so Datawrapper uses its own
    default.

    **Numbers.** ``colors`` is a list of colors, such as ``#c71e1d``, spread
    evenly from low to high, or a list of :class:`~datawrapper.ColorStop` to
    place each one. It needs at least two, and palette numbers cannot be given,
    because they draw as black. ``mode`` is ``continuous`` (smooth) or
    ``discrete`` (steps). ``interpolation`` and ``range_center`` work on smooth
    scales. ``stops``, ``stop_count`` and ``custom_stops`` work on stepped ones.
    ``custom_stops`` are the boundaries between the steps, so four boundaries
    make five steps; ``range_min`` and ``range_max`` do nothing with them. Give
    ``stop_count`` with the other kinds of ``stops``, as Datawrapper can draw many
    steps without it.

    **Categories.** A value column of text gets one color for each kind of text,
    whatever ``mode`` says. ``category_colors`` gives the color of each, as text
    or a palette number, ``category_order`` the order they are listed in, and
    ``category_labels`` the text shown for each, and ``exclude_from_key`` names the
    ones to leave out of the legend. A category with no color of its
    own takes one from a list in the chart's theme, and ``category_palette``
    picks which list.

    ``mode`` is smooth when you leave it out. Saving fills it in, with an empty
    middle value, when the legend needs them to show your own labels.

    Some settings only work with another, so giving them fills it in, unless you
    give that one yourself: ``custom_stops`` sets ``mode``, ``stops`` and
    ``stop_count``, ``stops`` and ``stop_count`` set ``mode`` to ``discrete``,
    and ``interpolation`` sets it to ``continuous``.

    Change one color with ``scale.colors[0].color = "#000000"`` or one category
    with ``scale.category_colors["Yes"] = "#000000"``. To add or take away a
    color of the scale, assign the whole ``colors`` list.

    Examples:
        >>> scale = MapColorScale(colors=["#feebe2", "#7a0177"], custom_stops=[4, 8])
        >>> scale.mode, scale.stop_count
        ('discrete', 3)
    """

    _NAME: ClassVar[str] = "color_scale"

    #: How a smooth scale spreads its colors over the numbers
    # Maps save one more word than tables, which widens the shared field.
    interpolation: MapInterpolation | None = Field(  # ty: ignore[incompatible-attribute-override]
        default=None, description="How a smooth scale spreads its colors"
    )

    #: The color of each category
    category_colors: dict[str, ColorValue] | None = Field(
        default=None,
        description="The color of each category: text such as #c71e1d, or a number",
    )

    #: Which of the theme's lists of category colors to use
    category_palette: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Which of the theme's lists of category colors, counting from 0, "
            "colors the categories that category_colors leaves out"
        ),
    )

    #: The order the categories are listed in
    category_order: list[str] | None = Field(
        default=None, description="The order the categories are listed in"
    )

    #: The text shown for each category
    category_labels: dict[str, str] | None = Field(
        default=None, description="The text shown for each category"
    )

    #: The categories left out of the legend
    exclude_from_key: list[str] | None = Field(
        default=None, description="The categories to leave out of the legend"
    )

    #: The boundary settings as read from Datawrapper, which are not checked
    _as_read: tuple[object, ...] | None = PrivateAttr(default=None)

    def _boundary_settings(self) -> tuple[object, ...]:
        """Give the settings that have to agree for custom boundaries.

        Returns:
            ``stops``, ``stop_count`` and a copy of ``custom_stops``.

        Examples:
            >>> MapColorScale(custom_stops=[1])._boundary_settings()
            ('custom', 2, (1.0,))
        """
        boundaries = self.custom_stops
        return (
            self.stops,
            self.stop_count,
            None if boundaries is None else tuple(boundaries),
        )

    @model_validator(mode="after")
    def _note_what_was_read(self, info: ValidationInfo) -> Self:
        """Remember the boundary settings of a scale read from Datawrapper.

        A saved map can hold settings that do not agree. It has to stay
        possible to save it, so only a change to them is checked.

        Args:
            info: What pydantic knows about the check.

        Returns:
            The scale.

        Examples:
            >>> MapColorScale()._as_read is None
            True
        """
        if is_saved(info):
            self._as_read = self._boundary_settings()
        return self

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Raises:
            ValueError: If a plain color was put into ``colors`` after it was
                assigned.

        Examples:
            >>> values = MapColorScale(category_order=["b", "a"])._saved_values()
            >>> values["categoryOrder"], values["colors"]
            (['b', 'a'], None)
        """
        values = super()._saved_values()
        # An emptied list draws white to black, so it is never written.
        values["colors"] = values["colors"] or None
        # Built one by one so that each is a new, plain JSON value.
        colors: dict[str, JsonValue] | None = None
        if self.category_colors is not None:
            colors = {name: color for name, color in self.category_colors.items()}
        order: list[JsonValue] | None = None
        if self.category_order is not None:
            order = [name for name in self.category_order]
        labels: dict[str, JsonValue] | None = None
        if self.category_labels is not None:
            labels = {name: label for name, label in self.category_labels.items()}
        hidden: list[JsonValue] | None = None
        if self.exclude_from_key is not None:
            hidden = [name for name in self.exclude_from_key]
        return {
            **values,
            "map": colors,
            "palette": self.category_palette,
            "categoryOrder": order,
            "categoryLabels": labels,
            "excludeFromKey": hidden,
        }

    def write(self, section: JsonObject) -> None:
        """Write the scale into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.
        Category colors and labels are replaced whole, so a removed one is gone.

        Args:
            section: The chart's saved ``colorscale`` dictionary. It is changed
                in place.

        Returns:
            None.

        Raises:
            ValueError: If new class boundaries do not match ``stop_count``,
                ``stops="custom"`` has no boundaries or a plain color was put
                into ``colors``.

        Examples:
            >>> section = {"palette": 0, "map": {"a": "#000000", "b": "#ffffff"}}
            >>> MapColorScale(category_colors={"a": "#c71e1d"}).write(section)
            >>> section
            {'palette': 0, 'map': {'a': '#c71e1d'}}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        if self._boundary_settings() != self._as_read:
            self._check_boundaries(values, old)
        for key, value in values.items():
            if value is None or value == old[key]:
                continue
            # Nothing is saved and there is nothing to add.
            if old[key] is None and value in ({}, []):
                continue
            section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved map color scale.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``colorscale`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapColorScale` from.

        Examples:
            >>> read = MapColorScale.deserialize_model({"map": [], "colors": []})
            >>> read["category_colors"], read["colors"]
            (None, None)
        """
        scale = SettingsReader(data)
        order = [
            name
            for name in scale.get_list("categoryOrder") or []
            if isinstance(name, str)
        ]
        labels = {
            name: label
            for name, label in (scale.get_dict("categoryLabels") or {}).items()
            if isinstance(label, str)
        }
        palette = read_number(scale, "palette")
        hidden = [
            name
            for name in scale.get_list("excludeFromKey") or []
            if isinstance(name, str)
        ]
        return {
            **super().deserialize_model(data),
            "category_palette": int(palette)
            if palette is not None and palette >= 0 and palette % 1 == 0
            else None,
            "interpolation": read_choice(
                scale, "interpolation", get_args(MapInterpolation)
            ),
            "category_colors": read_color_map(scale, "map") or None,
            "category_order": order or None,
            "category_labels": labels or None,
            "exclude_from_key": hidden or None,
        }


class MapColorLegend(ColorLegend):
    """The key that explains the colors of a map.

    Give one to ``ChoroplethMap(color_legend=...)``. Every setting is optional.
    One that is left as ``None`` is not saved, so Datawrapper uses its own
    default: a legend is shown, above the map (below it on a narrow screen).

    ``position`` puts the legend above, below or in a corner of the map,
    ``size`` sets how long it is in pixels and ``orientation`` which way it
    runs. ``enabled=False`` hides it.

    ``offset_x`` and ``offset_y`` move a legend that sits on the map in from
    that edge, as a percentage of the map. They do nothing for one above or
    below it, and ``offset_x`` does nothing for one in the center. When the color
    and pattern legends share a position, these offsets move both.
    ``interactive`` lets readers point at the legend to pick out the matching
    regions.

    Numbers in the labels follow ``format``, such as ``0.0``. ``labels`` is
    ``ranges``, ``ruler`` (stepped scales only) or ``custom``. On a smooth scale,
    custom labels are ``label_min``, ``label_max`` and, when the scale has a
    ``range_center``, ``label_center``. On a stepped scale they are
    ``custom_labels``, **one for each step**: with too few, Datawrapper hides the
    legend without a word, so saving raises. ``hide_items`` leaves steps out,
    counting from 0, and only works with custom labels on a stepped scale.

    A text value column is labelled by
    :class:`~datawrapper.MapColorScale`'s ``category_labels`` instead, and listed
    in its ``category_order``.

    Giving ``title`` turns on ``show_title``, and giving any custom label sets
    ``labels`` to ``custom``, unless you give those yourself. A shown legend with
    no title is headed by the value column's name. To change a list, such as
    ``custom_labels``, assign the whole list.

    Examples:
        >>> legend = MapColorLegend(title="Percent", position="below", format="0.0")
        >>> legend.show_title
        True
    """

    #: Whether to show the color legend
    enabled: bool | None = Field(
        default=None, description="Whether to show the color legend"
    )

    #: Where the legend sits
    position: MapLegendPosition | None = Field(
        default=None,
        description="above, below or a corner of the map, such as inside-left-top",
    )

    #: Which way the color legend runs:
    #: horizontal or vertical
    orientation: MapLegendOrientation | None = Field(
        default=None,
        description="Which way the color legend runs: horizontal or vertical",
    )

    #: How far a legend in a corner sits from the side of the map
    offset_x: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description=(
            "The distance from the side, as a percentage of the map, for a legend "
            "in a corner"
        ),
    )

    #: How far a legend on the map sits from the top or bottom
    offset_y: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description=(
            "The distance from the top or bottom, as a percentage of the map, for "
            "a legend on the map"
        ),
    )

    #: Whether pointing at the legend picks out the matching regions
    interactive: bool | None = Field(
        default=None,
        description="Whether pointing at the legend picks out the matching regions",
    )

    #: Set on a legend read from Datawrapper
    _from_datawrapper: bool = PrivateAttr(default=False)

    @model_validator(mode="after")
    def _note_what_was_read(self, info: ValidationInfo) -> Self:
        """Remember that the legend was read from Datawrapper.

        Args:
            info: What pydantic knows about the check.

        Returns:
            The legend.

        Examples:
            >>> MapColorLegend()._from_datawrapper
            False
        """
        if is_saved(info):
            self._from_datawrapper = True
        return self

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> MapColorLegend(enabled=False)._saved_values()["enabled"]
            False
        """
        return {
            "enabled": self.enabled,
            "position": self.position,
            "orientation": self.orientation,
            "offsetX": None if self.offset_x is None else whole(self.offset_x),
            "offsetY": None if self.offset_y is None else whole(self.offset_y),
            "interactive": self.interactive,
            **super()._saved_values(),
        }

    def write(self, section: JsonObject) -> None:
        """Write the legend into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.

        Args:
            section: The map's saved ``legends.color`` dictionary. It is changed
                in place.

        Returns:
            None.

        Examples:
            >>> section = {"interactive": True, "size": 170}
            >>> MapColorLegend(size=200).write(section)
            >>> section
            {'interactive': True, 'size': 200}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        for key, value in values.items():
            if value is not None and value != old[key]:
                section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved map legend.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``legends.color`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapColorLegend` from.

        Examples:
            >>> read = MapColorLegend.deserialize_model({"position": "below"})
            >>> read["position"], read["enabled"]
            ('below', None)
        """
        legend = SettingsReader(data)
        return {
            **super().deserialize_model(data),
            "enabled": legend.get_bool("enabled"),
            "position": read_choice(legend, "position", get_args(MapLegendPosition)),
            "orientation": read_choice(
                legend, "orientation", get_args(MapLegendOrientation)
            ),
            "offset_x": read_number(legend, "offsetX"),
            "offset_y": read_number(legend, "offsetY"),
            "interactive": legend.get_bool("interactive"),
        }


class MapPlaceLabel(KnownSettings):
    """A place name on a map, such as a city, with a symbol at its location.

    Give a list of them to ``ChoroplethMap(place_labels=...)``. ``text``,
    ``longitude`` and ``latitude`` are required. A new label is a ``point`` with
    its text below and to the right of it. ``kind`` can also be ``capital``,
    ``country`` or ``region``. ``align`` says where the text sits: ``t``, ``m``
    or ``b`` for top, middle or bottom, then ``l``, ``c`` or ``r`` for left,
    center or right. Datawrapper draws a label only when ``visible`` is true and
    ``align`` is set. ``inverted`` asks for light text, for a dark background.
    ``custom`` says whether you added the label yourself. Datawrapper's editor
    appears to save ``False`` for places its slider picks. It has no visible
    effect; leave it alone unless you are copying a map exactly.

    Examples:
        >>> label = MapPlaceLabel(text="Oslo", longitude=10.75, latitude=59.91)
        >>> label.kind, label.align
        ('point', 'br')
    """

    model_config = ConfigDict(strict=True, validate_assignment=True, extra="forbid")

    #: The name to write on the map
    text: str | None = Field(description="The name to write on the map")

    #: The place's longitude, in degrees east of Greenwich
    longitude: float | None = Field(
        ge=-180,
        le=180,
        allow_inf_nan=False,
        description="The place's longitude, in degrees east of Greenwich",
    )

    #: The place's latitude, in degrees north of the equator
    latitude: float | None = Field(
        ge=-90,
        le=90,
        allow_inf_nan=False,
        description="The place's latitude, in degrees north of the equator",
    )

    #: The kind of place
    kind: MapPlaceKind | None = Field(
        default="point", description="point, capital, country or region"
    )

    #: Where the text sits, seen from the place
    align: MapPlaceAlignment | None = Field(
        default="br",
        description="Where the text sits, such as tr (top right) or mc (centered)",
    )

    #: Whether to show the label
    visible: bool | None = Field(default=True, description="Whether to show the label")

    #: Whether to draw the text in a light color
    inverted: bool | None = Field(
        default=None, description="Whether to use light text, for dark backgrounds"
    )

    #: Whether the user added the label. No visible effect.
    custom: bool | None = Field(
        default=True,
        description=(
            "Whether you added the label yourself. Datawrapper's editor appears to "
            "save False for places its slider picks. No visible effect"
        ),
    )

    #: The label as Datawrapper saved it, or ``None`` for a new one
    _saved: JsonObject | None = PrivateAttr(default=None)

    @field_validator("text", "longitude", "latitude")
    @classmethod
    def _require(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a missing name or location, except on a saved label.

        Args:
            value: The value being checked.
            info: What pydantic knows about the check.

        Returns:
            The value.

        Raises:
            ValueError: If the user gives ``None``.

        Examples:
            >>> MapPlaceLabel(text=None, longitude=0, latitude=0)
            Traceback (most recent call last):
            ...
            pydantic_core._pydantic_core.ValidationError: 1 validation error for MapPlaceLabel
            text
              Value error, a place label needs text, longitude and latitude ...
        """
        if value is None and not is_saved(info):
            raise ValueError("a place label needs text, longitude and latitude")
        return value

    @classmethod
    def read(cls, data: JsonObject) -> Self:
        """Build a label from the way Datawrapper saves it, keeping every setting.

        Args:
            data: One entry of ``labels.places``.

        Returns:
            The label.

        Examples:
            >>> MapPlaceLabel.read({"text": "Oslo", "x": 10.75, "y": 59.91}).kind
        """
        label = cls.model_validate(
            cls.deserialize_model(data), context=FROM_DATAWRAPPER
        )
        label._saved = dict(data)
        return label

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved place label.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: One entry of ``labels.places``.

        Returns:
            The values to build a :class:`MapPlaceLabel` from.

        Examples:
            >>> read = MapPlaceLabel.deserialize_model({"x": 10.75, "align": "tr"})
            >>> read["longitude"], read["align"], read["kind"]
            (10.75, 'tr', None)
        """
        place = SettingsReader(data)
        longitude, latitude = read_number(place, "x"), read_number(place, "y")
        return {
            "text": place.get_str("text"),
            "longitude": longitude
            if longitude is not None and -180 <= longitude <= 180
            else None,
            "latitude": latitude
            if latitude is not None and -90 <= latitude <= 90
            else None,
            "kind": read_choice(place, "type", get_args(MapPlaceKind)),
            "align": read_choice(place, "align", get_args(MapPlaceAlignment)),
            "visible": place.get_bool("visible"),
            "inverted": place.get_bool("inverted"),
            "custom": place.get_bool("custom"),
        }

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> label = MapPlaceLabel(text="Oslo", longitude=10, latitude=59.5)
            >>> label._saved_values()["x"], label._saved_values()["y"]
            (10, 59.5)
        """
        return {
            "text": self.text,
            "x": None if self.longitude is None else whole(self.longitude),
            "y": None if self.latitude is None else whole(self.latitude),
            "type": self.kind,
            "align": self.align,
            "visible": self.visible,
            "inverted": self.inverted,
            "custom": self.custom,
        }

    def serialize_model(self) -> JsonObject:
        """Give the label as Datawrapper saves it.

        A loaded label keeps what was not changed, including settings this class
        has no field for.

        Returns:
            One entry of ``labels.places``.

        Examples:
            >>> MapPlaceLabel(text="Oslo", longitude=10, latitude=59).serialize_model()
            {'text': 'Oslo', 'x': 10, 'y': 59, 'type': 'point', 'align': 'br', 'visible': True, 'custom': True}
        """
        values = self._saved_values()
        if self._saved is None:
            return {key: value for key, value in values.items() if value is not None}
        entry = dict(self._saved)
        old = self.read(self._saved)._saved_values()
        for key, value in values.items():
            if value == old[key]:
                continue
            if value is None:
                entry.pop(key, None)
            else:
                entry[key] = value
        return entry


class MapInset(KnownSettings):
    """The small map in a corner that shows where the main map is.

    Give one to ``ChoroplethMap(inset_map=...)``. It is shown unless you set
    ``enabled=False``. A setting left as ``None`` is not saved, so Datawrapper
    uses its own default: a flat (``region``) inset at the bottom left.

    ``kind`` is ``region`` (a flat map of the area) or ``globe``. ``position`` is
    the corner, ``size`` its width in pixels, and ``offset_x`` and ``offset_y``
    move it in from that corner, as a percentage of the map. ``inner_borders``
    draws the region borders inside a flat inset.

    A flat inset is drawn only on a map that is cropped (``map_view="crop"``) or
    that readers can zoom (``zoomable=True``). If it can only be zoomed, the inset
    appears once a reader zooms in. A globe on a map that covers a small area is
    always drawn; on one covering a large area, such as the world or the United
    States, it follows the same rule as a flat inset.

    Examples:
        >>> inset = MapInset(kind="globe", position="top-right")
        >>> inset.enabled
        True
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Whether to show the small overview map
    enabled: bool | None = Field(
        default=True, description="Whether to show the small overview map"
    )

    #: What the small overview map shows:
    #: region (the shape of the area) or globe
    kind: MapInsetKind | None = Field(
        default=None,
        description="What the small overview map shows: region (the shape of the area) or globe",
    )

    #: The corner it sits in
    position: MapInsetPosition | None = Field(
        default=None,
        description="top-left, top-right, bottom-left or bottom-right",
    )

    #: The width of the inset, in pixels
    size: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="The width of the inset, in pixels",
    )

    #: How far it sits from the side, as a percentage of the map
    offset_x: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The distance from the side, as a percentage of the map",
    )

    #: How far it sits from the top or bottom, as a percentage of the map
    offset_y: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The distance from the top or bottom, as a percentage of the map",
    )

    #: Whether a flat inset draws the borders between regions
    inner_borders: bool | None = Field(
        default=None, description="Whether a flat inset draws region borders"
    )

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> MapInset(size=100.0)._saved_values()["size"]
            100
        """
        return {
            "enabled": self.enabled,
            "type": self.kind,
            "position": self.position,
            "size": None if self.size is None else whole(self.size),
            "offsetX": None if self.offset_x is None else whole(self.offset_x),
            "offsetY": None if self.offset_y is None else whole(self.offset_y),
            "innerBorders": self.inner_borders,
        }

    def write(self, section: JsonObject) -> None:
        """Write the inset into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.

        Args:
            section: The map's saved ``miniMap`` dictionary. It is changed in
                place.

        Returns:
            None.

        Examples:
            >>> section = {"enabled": False, "size": "120"}
            >>> MapInset(size=120).write(section)
            >>> section
            {'enabled': True, 'size': '120'}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        for key, value in values.items():
            if value is not None and value != old[key]:
                section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved inset map.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``miniMap`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapInset` from.

        Examples:
            >>> read = MapInset.deserialize_model({"type": "globe"})
            >>> read["kind"], read["enabled"]
            ('globe', None)
        """
        inset = SettingsReader(data)
        return {
            "enabled": inset.get_bool("enabled"),
            "kind": read_choice(inset, "type", get_args(MapInsetKind)),
            "position": read_choice(inset, "position", get_args(MapInsetPosition)),
            "size": read_size(inset, "size"),
            "offset_x": read_number(inset, "offsetX"),
            "offset_y": read_number(inset, "offsetY"),
            "inner_borders": inset.get_bool("innerBorders"),
        }


def inset_is_hidden(visualize: JsonObject) -> bool:
    """Say whether a map's flat inset is switched on but would never be drawn.

    Datawrapper draws a flat inset only on a cropped or zoomable map. A globe is
    left alone, because whether it needs that depends on the size of the base map.

    Args:
        visualize: The map's ``visualize`` settings.

    Returns:
        ``True`` when there is a flat inset that cannot show.

    Examples:
        >>> inset_is_hidden({"miniMap": {"enabled": True}})
        True
        >>> inset_is_hidden({"miniMap": {"enabled": True}, "zoomable": True})
        False
    """
    inset = visualize.get("miniMap")
    if not isinstance(inset, dict) or not inset.get("enabled"):
        return False
    # An old map with no view is cropped when it hides empty regions.
    cropped = visualize.get("mapView") == "crop" or (
        "mapView" not in visualize and bool(visualize.get("hide-empty-regions"))
    )
    return (
        inset.get("type") != "globe" and not cropped and not visualize.get("zoomable")
    )


class MapPattern(KnownSettings):
    """The stripes for one value of a map's pattern column.

    Give them to ``MapPatterns(styles=...)``. Every setting is optional, and
    Datawrapper's own are thin lines (1 pixel, 3 apart) that run up to the right.

    ``direction`` is ``diagonal-up``, ``diagonal-down``, ``vertical`` or
    ``horizontal``. ``width`` is the width of the lines and ``gap`` the space
    between them, both from 1 to 10 pixels. ``label`` is the text in the pattern
    legend, which otherwise shows the value itself.

    Examples:
        >>> MapPattern(direction="vertical", gap=4, label="Disputed").gap
        4.0
    """

    model_config = ConfigDict(strict=True, validate_assignment=True, extra="forbid")

    #: Which way the lines run
    direction: MapPatternDirection | None = Field(
        default=None,
        description="diagonal-up, diagonal-down, vertical or horizontal",
    )

    #: The width of the lines in pixels
    width: float | None = Field(
        default=None, ge=1, le=10, description="The width of the lines, 1 to 10"
    )

    #: The space between the lines in pixels
    gap: float | None = Field(
        default=None, ge=1, le=10, description="The space between lines, 1 to 10"
    )

    #: The text shown in the pattern legend
    label: str | None = Field(
        default=None, description="The text shown in the pattern legend"
    )

    #: The pattern as Datawrapper saved it, or ``None`` for a new one
    _saved: JsonObject | None = PrivateAttr(default=None)

    @classmethod
    def read(cls, data: JsonObject) -> Self:
        """Build a pattern from the way Datawrapper saves it, keeping every setting.

        Args:
            data: One entry of ``patterns.map``.

        Returns:
            The pattern.

        Examples:
            >>> MapPattern.read({"type": "vertical"}).direction
            'vertical'
        """
        pattern = cls.model_validate(
            cls.deserialize_model(data), context=FROM_DATAWRAPPER
        )
        pattern._saved = dict(data)
        return pattern

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved pattern.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: One entry of ``patterns.map``.

        Returns:
            The values to build a :class:`MapPattern` from.

        Examples:
            >>> read = MapPattern.deserialize_model({"gap": "4", "width": 50})
            >>> read["gap"], read["width"]
            (4.0, None)
        """
        pattern = SettingsReader(data)
        sizes = {
            name: number if number is not None and 1 <= number <= 10 else None
            for name in ("width", "gap")
            for number in [read_number(pattern, name)]
        }
        return {
            "direction": read_choice(pattern, "type", get_args(MapPatternDirection)),
            "label": pattern.get_str("label"),
            **sizes,
        }

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> MapPattern(width=2)._saved_values()["width"]
            2
        """
        return {
            "type": self.direction,
            "width": None if self.width is None else whole(self.width),
            "gap": None if self.gap is None else whole(self.gap),
            "label": self.label,
        }

    def serialize_model(self) -> JsonObject:
        """Give the pattern as Datawrapper saves it.

        A loaded pattern keeps what was not changed, including settings this
        class has no field for.

        Returns:
            One entry of ``patterns.map``.

        Examples:
            >>> MapPattern(direction="horizontal", gap=4).serialize_model()
            {'type': 'horizontal', 'gap': 4}
        """
        values = self._saved_values()
        if self._saved is None:
            return {key: value for key, value in values.items() if value is not None}
        entry = dict(self._saved)
        old = self.read(self._saved)._saved_values()
        for key, value in values.items():
            if value == old[key]:
                continue
            if value is None:
                entry.pop(key, None)
            else:
                entry[key] = value
        return entry


class MapPatterns(KnownSettings):
    """Stripes drawn over some regions of a map, to show a second fact.

    Give one to ``ChoroplethMap(patterns=...)``, with ``pattern_column`` naming
    the column that says which regions get which stripes. ``styles`` gives a
    :class:`MapPattern` for each value of that column. Name every value: give
    ``None`` to the ones that get no stripes. Blank cells need no entry.

    The stripes are shown unless you set ``enabled=False``. ``opacity`` is from
    10 to 100 percent (Datawrapper's own is 50) and ``color`` says how the lines
    are colored. ``order`` lists the values in the order the pattern legend shows
    them.

    Change one pattern with ``patterns.styles["Disputed"].gap = 5``, and remove
    one with ``del patterns.styles["Disputed"]``.

    A loaded map lists each value of its data that had no pattern as ``None``.

    Examples:
        >>> patterns = MapPatterns(
        ...     styles={"Disputed": MapPattern(gap=5), "Settled": None}, opacity=40
        ... )
        >>> patterns.enabled
        True
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Whether to draw patterns on the regions
    enabled: bool | None = Field(
        default=True, description="Whether to draw patterns on the regions"
    )

    #: How strongly the stripes show, in percent
    opacity: float | None = Field(
        default=None, ge=10, le=100, description="Opacity in percent, 10 to 100"
    )

    #: How the lines are colored
    color: MapPatternColor | None = Field(
        default=None,
        description="auto-contrast, greyscale-1, -2 or -3, or background",
    )

    #: The stripes for each value of the pattern column
    styles: dict[str, MapPattern | None] = Field(
        default_factory=dict,
        description="The pattern for each value of the pattern column, or None",
    )

    #: The order of the values in the pattern legend
    order: list[str] | None = Field(
        default=None, description="The order of the values in the pattern legend"
    )

    #: Set on patterns read from Datawrapper
    _from_datawrapper: bool = PrivateAttr(default=False)

    @model_validator(mode="after")
    def _note_what_was_read(self, info: ValidationInfo) -> Self:
        """Remember that the patterns were read from Datawrapper.

        Args:
            info: What pydantic knows about the check.

        Returns:
            The patterns.

        Examples:
            >>> MapPatterns()._from_datawrapper
            False
        """
        if is_saved(info):
            self._from_datawrapper = True
        return self

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set. Values with no stripes are left out of ``map``.

        Raises:
            ValueError: If a value in ``styles`` was given something that is not
                a pattern.

        Examples:
            >>> patterns = MapPatterns(styles={"a": MapPattern(gap=4), "b": None})
            >>> patterns._saved_values()["map"]
            {'a': {'gap': 4}}
        """
        styles: dict[str, JsonValue] = {}
        for name, style in self.styles.items():
            if style is not None:
                # A dictionary put into ``styles`` is checked here.
                styles[name] = MapPattern.model_validate(style).serialize_model()
        order: list[JsonValue] | None = None
        if self.order is not None:
            order = [name for name in self.order]
        return {
            "enabled": self.enabled,
            "opacity": None if self.opacity is None else whole(self.opacity),
            "colorType": self.color,
            "map": styles,
            "order": order,
        }

    def write(self, section: JsonObject) -> None:
        """Write the patterns into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.
        ``map`` is replaced whole, so a removed pattern is gone.

        Args:
            section: The map's saved ``patterns`` dictionary. It is changed in
                place.

        Returns:
            None.

        Raises:
            ValueError: If a value in ``styles`` is not a pattern.

        Examples:
            >>> section = {"map": {"a": {}, "b": {}}, "enabled": True}
            >>> MapPatterns(styles={"a": MapPattern()}).write(section)
            >>> section
            {'map': {'a': {}}, 'enabled': True}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        for key, value in values.items():
            if value is None or value == old[key]:
                continue
            # Nothing is saved and there is nothing to add.
            if old[key] is None and value == []:
                continue
            section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read saved patterns.

        Every setting is in the answer, as ``None`` (or empty, for ``styles``)
        when it is missing or cannot be read, so that loading a map fills nothing
        in.

        Args:
            data: The ``patterns`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapPatterns` from.

        Examples:
            >>> read = MapPatterns.deserialize_model({"map": {"a": []}})
            >>> read["styles"]["a"].serialize_model(), read["enabled"]
            ({}, None)
        """
        patterns = SettingsReader(data)
        styles = {}
        for name, entry in (patterns.get_dict("map") or {}).items():
            # An empty entry is saved as ``[]`` at times.
            if isinstance(entry, dict) or entry == []:
                styles[name] = MapPattern.read(entry if isinstance(entry, dict) else {})
        opacity = read_number(patterns, "opacity")
        order = [
            name for name in patterns.get_list("order") or [] if isinstance(name, str)
        ]
        return {
            "enabled": patterns.get_bool("enabled"),
            "opacity": opacity
            if opacity is not None and 10 <= opacity <= 100
            else None,
            "color": read_choice(patterns, "colorType", get_args(MapPatternColor)),
            "styles": styles,
            "order": order or None,
        }


class MapPatternLegend(KnownSettings):
    """The key that explains the patterns of a map.

    Give one to ``ChoroplethMap(pattern_legend=...)``. Every setting is optional.
    One that is left as ``None`` is not saved, so Datawrapper uses its own
    default: a legend is shown together with the color legend.

    ``position`` puts the legend above, below or in a corner of the map,
    ``size`` sets its width in pixels (for a legend in a corner) and
    ``orientation`` which way it runs. ``enabled=False`` hides it.

    ``offset_x`` and ``offset_y`` move a legend that sits on the map in from
    that edge, as a percentage of the map. They only work when the pattern legend
    is apart from the color legend; otherwise the color legend's offsets move
    both. ``interactive`` lets readers point at the legend to pick out the
    matching regions.

    Datawrapper keeps the pattern legend with the color legend and ignores
    ``position`` until ``follow_color_legend`` is off, so giving ``position``
    turns it off, unless you give it yourself. Giving ``title`` turns on
    ``show_title``. A shown legend with no title is headed by the pattern
    column's name.

    Examples:
        >>> legend = MapPatternLegend(position="inside-right-bottom", title="Status")
        >>> legend.follow_color_legend, legend.show_title
        (False, True)
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Whether to show the pattern legend
    enabled: bool | None = Field(
        default=None, description="Whether to show the pattern legend"
    )

    #: Where the legend sits
    position: MapLegendPosition | None = Field(
        default=None,
        description="above, below or a corner of the map, such as inside-left-top",
    )

    #: Whether the legend stays with the color legend, whatever ``position`` says
    follow_color_legend: bool | None = Field(
        default=None, description="Whether it stays with the color legend"
    )

    #: The width of the legend in pixels
    size: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="The width of the legend in pixels",
    )

    #: Which way the pattern legend runs:
    #: horizontal or vertical
    orientation: MapLegendOrientation | None = Field(
        default=None,
        description="Which way the pattern legend runs: horizontal or vertical",
    )

    #: The heading of the legend
    title: str | None = Field(default=None, description="The heading of the legend")

    #: Whether to show ``title``
    show_title: bool | None = Field(
        default=None, description="Whether to show the title"
    )

    #: How far a legend in a corner sits from the side of the map
    offset_x: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description=(
            "The distance from the side, as a percentage of the map, for a legend "
            "in a corner"
        ),
    )

    #: How far a legend on the map sits from the top or bottom
    offset_y: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description=(
            "The distance from the top or bottom, as a percentage of the map, for "
            "a legend on the map"
        ),
    )

    #: Whether pointing at the legend picks out the matching regions
    interactive: bool | None = Field(
        default=None,
        description="Whether pointing at the legend picks out the matching regions",
    )

    @model_validator(mode="before")
    @classmethod
    def _fill_in_partners(cls, data: object) -> object:
        """Fill in the settings that the given ones need.

        A setting that is given, even as ``None``, is left as it is.

        Args:
            data: The values the legend is built from.

        Returns:
            The values, with the needed settings added.

        Examples:
            >>> MapPatternLegend(position="below").follow_color_legend
            False
        """
        if not isinstance(data, dict):
            return data
        added: InitData = {}
        if data.get("title") is not None:
            added["show_title"] = True
        if data.get("position") is not None:
            added["follow_color_legend"] = False
        return {**added, **data}

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, filling in the setting it needs.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> legend = MapPatternLegend()
            >>> legend.position = "below"
            >>> legend.follow_color_legend
            False
        """
        before = getattr(self, name, None)
        super().__setattr__(name, value)
        if value is None:
            return
        if name == "title":
            super().__setattr__("show_title", True)
        elif name == "position" and value != before:
            super().__setattr__("follow_color_legend", False)

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> MapPatternLegend(size=200)._saved_values()["size"]
            200
        """
        return {
            "enabled": self.enabled,
            "position": self.position,
            "useColorLegendPosition": self.follow_color_legend,
            "size": None if self.size is None else whole(self.size),
            "orientation": self.orientation,
            "title": self.title,
            "titleEnabled": self.show_title,
            "offsetX": None if self.offset_x is None else whole(self.offset_x),
            "offsetY": None if self.offset_y is None else whole(self.offset_y),
            "interactive": self.interactive,
        }

    def write(self, section: JsonObject) -> None:
        """Write the legend into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. One that is
        ``None`` is left alone; ``update()`` removes it if it was saved before.

        Args:
            section: The map's saved ``legends.pattern`` dictionary. It is changed
                in place.

        Returns:
            None.

        Examples:
            >>> section = {"offsetX": 7, "size": 170}
            >>> MapPatternLegend(size=200).write(section)
            >>> section
            {'offsetX': 7, 'size': 200}
        """
        saved = self.model_validate(
            self.deserialize_model(section), context=FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), saved._saved_values()
        for key, value in values.items():
            if value is not None and value != old[key]:
                section[key] = value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved pattern legend.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a map fills nothing in.

        Args:
            data: The ``legends.pattern`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`MapPatternLegend` from.

        Examples:
            >>> read = MapPatternLegend.deserialize_model({"position": "below"})
            >>> read["position"], read["follow_color_legend"]
            ('below', None)
        """
        legend = SettingsReader(data)
        return {
            "enabled": legend.get_bool("enabled"),
            "position": read_choice(legend, "position", get_args(MapLegendPosition)),
            "follow_color_legend": legend.get_bool("useColorLegendPosition"),
            "size": read_size(legend, "size"),
            "orientation": read_choice(
                legend, "orientation", get_args(MapLegendOrientation)
            ),
            "title": legend.get_str("title"),
            "show_title": legend.get_bool("titleEnabled"),
            "offset_x": read_number(legend, "offsetX"),
            "offset_y": read_number(legend, "offsetY"),
            "interactive": legend.get_bool("interactive"),
        }
