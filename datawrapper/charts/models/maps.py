"""The settings that Datawrapper's maps are built from.

This module holds :class:`MapColorScale`, which controls how the values of a map
become colors, and :class:`MapColorLegend`, the key that explains them.
"""

from typing import ClassVar, Literal, Self, get_args

from pydantic import Field, JsonValue, PrivateAttr, ValidationInfo, model_validator

from .colors import (
    FROM_DATAWRAPPER,
    ColorInterpolation,
    ColorLegend,
    ColorScale,
    ColorValue,
    is_saved,
    read_choice,
    read_color_map,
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
    ``category_labels`` the text shown for each.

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

    #: The order the categories are listed in
    category_order: list[str] | None = Field(
        default=None, description="The order the categories are listed in"
    )

    #: The text shown for each category
    category_labels: dict[str, str] | None = Field(
        default=None, description="The text shown for each category"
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
        return {
            **values,
            "map": colors,
            "categoryOrder": order,
            "categoryLabels": labels,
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
        return {
            **super().deserialize_model(data),
            "interpolation": read_choice(
                scale, "interpolation", get_args(MapInterpolation)
            ),
            "category_colors": read_color_map(scale, "map") or None,
            "category_order": order or None,
            "category_labels": labels or None,
        }


class MapColorLegend(ColorLegend):
    """The key that explains the colors of a map.

    Give one to ``ChoroplethMap(color_legend=...)``. Every setting is optional.
    One that is left as ``None`` is not saved, so Datawrapper uses its own
    default: a legend is shown, above the map (below it on a narrow screen).

    ``position`` puts the legend above, below or in a corner of the map,
    ``size`` sets how long it is in pixels and ``orientation`` which way it
    runs. ``enabled=False`` hides it.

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

    #: Whether to show the legend
    enabled: bool | None = Field(default=None, description="Whether to show it")

    #: Where the legend sits
    position: MapLegendPosition | None = Field(
        default=None,
        description="above, below or a corner of the map, such as inside-left-top",
    )

    #: Which way the legend runs
    orientation: MapLegendOrientation | None = Field(
        default=None, description="horizontal or vertical"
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
        }
