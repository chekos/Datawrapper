"""Colors, color scales and the legends that explain them.

A table heatmap and a choropleth map save their color scale in nearly the same
shape, and so do their color legends. :class:`ColorScale` and
:class:`ColorLegend` hold what the two have in common.
"""

import math
from typing import ClassVar, Literal, get_args

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    ValidationInfo,
    field_validator,
    model_validator,
)

from .settings import InitData, JsonObject, SettingsReader

#: A color as Datawrapper saves it: a hex string or a number from the theme's palette.
ColorValue = str | int

#: Whether a scale's colors blend smoothly or change in steps
ColorScaleMode = Literal["continuous", "discrete"]

#: How a smooth scale spreads its colors over the numbers
ColorInterpolation = Literal[
    "equidistant", "quantiles-5", "quantiles-6", "quantiles-11", "natural-9"
]

#: How a stepped scale picks where one color ends and the next starts
ColorStops = Literal["equidistant", "quantiles", "pretty", "natural", "custom"]

#: How a legend is labelled
LegendLabels = Literal["ranges", "ruler", "custom"]

#: Passed when checking values read from Datawrapper, which are kept as they are.
FROM_DATAWRAPPER = {"saved": True}


def is_saved(info: ValidationInfo) -> bool:
    """Say whether the value being checked was read from Datawrapper.

    Args:
        info: What pydantic knows about the check.

    Returns:
        ``True`` for a saved value, ``False`` for one the user gave.

    Examples:
        >>> from types import SimpleNamespace
        >>> is_saved(SimpleNamespace(context=None))
        False
    """
    return bool(info.context == FROM_DATAWRAPPER)


def text_color(value: object, info: ValidationInfo) -> object:
    """Check a color that Datawrapper only draws when it is text.

    ``False``, the old way of saying "no color", is read as ``None``. A palette
    number that is already saved is kept.

    Args:
        value: The color as given.
        info: What pydantic knows about the check.

    Returns:
        The color.

    Raises:
        ValueError: If the user gives a number.

    Examples:
        >>> from types import SimpleNamespace
        >>> text_color("#000000", SimpleNamespace(context=None))
        '#000000'
    """
    if value is False:
        return None
    if isinstance(value, int) and not is_saved(info):
        raise ValueError(
            "Datawrapper draws only a text color here, such as '#c71e1d'. "
            "Palette numbers work for category, bar and mini chart colors."
        )
    return value


def read_color(reader: SettingsReader, key: str) -> ColorValue | None:
    """Read a saved color, which may be text or a palette number.

    Older charts save ``false`` to mean "no color".

    Args:
        reader: The settings that hold the color.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The color, or ``None`` when there is none.

    Examples:
        >>> reader = SettingsReader({"a": "#ff0000", "b": 2, "c": False})
        >>> read_color(reader, "a"), read_color(reader, "b"), read_color(reader, "c")
        ('#ff0000', 2, None)
    """
    value = reader.get_str(key)
    return reader.get_int(key) if value is None else value


def read_choice(
    reader: SettingsReader, key: str, choices: tuple[str, ...]
) -> str | None:
    """Read a saved setting that takes one of a few words.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.
        choices: The words the setting takes.

    Returns:
        The word, or ``None`` when the saved value is not one of them.

    Examples:
        >>> reader = SettingsReader({"a": "asc", "b": ""})
        >>> read_choice(reader, "a", ("asc",)), read_choice(reader, "b", ("asc",))
        ('asc', None)
    """
    value = reader.get_str(key)
    return value if value in choices else None


def read_color_map(reader: SettingsReader, key: str) -> dict[str, ColorValue] | None:
    """Read saved category colors.

    Datawrapper leaves a ``"__object"`` marker in these, and saves an empty one
    as ``[]`` at times. Neither is a color.

    Args:
        reader: The column settings.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The color of each category, or ``None`` when nothing usable is saved.

    Examples:
        >>> reader = SettingsReader({"a": {"x": "#000000", "__object": True}, "b": []})
        >>> read_color_map(reader, "a"), read_color_map(reader, "b")
        ({'x': '#000000'}, {})
    """
    if reader.get_list(key) == []:
        return {}
    saved = reader.get_dict(key)
    if saved is None:
        return None
    return {
        name: color
        for name, color in saved.items()
        if isinstance(color, str | int) and not isinstance(color, bool)
    }


def read_number(reader: SettingsReader, key: str) -> float | None:
    """Read a saved number, which Datawrapper may hold as text.

    Args:
        reader: The settings that hold the number.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The number, or ``None`` when there is none, such as blank text.

    Examples:
        >>> reader = SettingsReader({"a": "45", "b": ""})
        >>> read_number(reader, "a"), read_number(reader, "b")
        (45.0, None)
    """
    number = reader.get_float(key)
    if number is None:
        try:
            number = float(reader.get_str(key, ""))
        except ValueError:
            return None
    return number if math.isfinite(number) else None


def read_size(reader: SettingsReader, key: str) -> float | None:
    """Read a saved size, which has to be above zero.

    Args:
        reader: The settings that hold the size.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The size, or ``None`` when the saved value is not a number above zero.

    Examples:
        >>> reader = SettingsReader({"a": "2", "b": 0})
        >>> read_size(reader, "a"), read_size(reader, "b")
        (2.0, None)
    """
    number = read_number(reader, key)
    return number if number is not None and number > 0 else None


def whole(number: float) -> int | float:
    """Drop a needless ``.0``, as Datawrapper saves numbers.

    Args:
        number: The number.

    Returns:
        The number, as an ``int`` when it is a whole one.

    Examples:
        >>> whole(170.0), whole(1.5)
        (170, 1.5)
    """
    return int(number) if float(number).is_integer() else number


def read_color_stops(
    reader: SettingsReader, stop_class: type["ColorStop"]
) -> list["ColorStop"] | None:
    """Read the saved colors of a color scale.

    Args:
        reader: The scale's settings.
        stop_class: The class to build each color as.

    Returns:
        The colors, or ``None`` when there are none or one cannot be read.

    Examples:
        >>> reader = SettingsReader({"colors": [{"color": "#000000", "position": 0}]})
        >>> read_color_stops(reader, ColorStop)[0].color
        '#000000'
    """
    stops = []
    for item in reader.get_list("colors") or []:
        stop = SettingsReader(item if isinstance(item, dict) else {})
        color, position = read_color(stop, "color"), read_number(stop, "position")
        if color is None or position is None:
            return None
        stops.append(
            stop_class.model_validate(
                {"color": color, "position": position}, context=FROM_DATAWRAPPER
            )
        )
    return stops or None


def read_boundaries(reader: SettingsReader) -> list[float] | None:
    """Read the saved class boundaries of a stepped color scale.

    Datawrapper saves them after an empty first item, followed by blanks. Only
    the first ``stopCount - 1`` are used.

    Args:
        reader: The scale's settings.

    Returns:
        The boundaries, or ``None`` when the scale does not use its own or one
        cannot be read.

    Examples:
        >>> read_boundaries(
        ...     SettingsReader(
        ...         {"stops": "custom", "stopCount": 3, "customStops": [None, "1", 4]}
        ...     )
        ... )
        [1.0, 4.0]
    """
    if reader.get_str("stops") != "custom":
        return None
    count = reader.get_int("stopCount") or 5
    boundaries = []
    for item in (reader.get_list("customStops") or [])[1:count]:
        number = read_number(SettingsReader({"value": item}), "value")
        if number is None:
            return None
        boundaries.append(number)
    return boundaries or None


class ColorStop(BaseModel):
    """One color of a color scale and where it sits on the scale.

    ``position`` runs from 0, the low end of the scale, to 1, the high end.

    Examples:
        >>> ColorStop(color="#c71e1d", position=0.5).position
        0.5
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The color
    color: ColorValue = Field(description="The color, such as #c71e1d")

    #: Where the color sits on the scale, from 0 to 1
    position: float = Field(
        allow_inf_nan=False,
        description="Where the color sits on the scale: 0 is low, 1 is high",
    )

    @field_validator("color", mode="before")
    @classmethod
    def _only_text_colors(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a palette number, which a color scale draws as black.

        Args:
            value: The color as given.
            info: What pydantic knows about the check.

        Returns:
            The color.

        Raises:
            ValueError: If the user gives a number.

        Examples:
            >>> ColorStop(color="#000000", position=0.0).color
            '#000000'
        """
        # False is not a color a scale takes, so it is left to fail.
        return value if value is False else text_color(value, info)

    @field_validator("position")
    @classmethod
    def _position_is_on_the_scale(cls, value: float, info: ValidationInfo) -> float:
        """Refuse a position outside the scale.

        Args:
            value: The position.
            info: What pydantic knows about the check.

        Returns:
            The position.

        Raises:
            ValueError: If the user gives a position below 0 or above 1.

        Examples:
            >>> ColorStop(color="#000000", position=1.0).position
            1.0
        """
        if not 0 <= value <= 1 and not is_saved(info):
            raise ValueError(f"position runs from 0 to 1. Got {value!r}.")
        return value


class ColorScale(BaseModel):
    """The settings of a color scale that tables and maps share.

    Use :class:`~datawrapper.TableHeatmap` or
    :class:`~datawrapper.MapColorScale`, which add what each one needs.

    Examples:
        >>> ColorScale(custom_stops=[1, 4]).stop_count
        3
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: What the scale is called in messages
    _NAME: ClassVar[str] = "color scale"

    #: The class each color of the scale is built as
    _STOP_CLASS: ClassVar[type[ColorStop]] = ColorStop

    #: The colors of the scale
    colors: list[str | ColorStop] | None = Field(
        default=None,
        description=(
            "The colors of the scale: a list of colors spread evenly from low to "
            "high, or a list of colors with their positions from 0 to 1"
        ),
    )

    #: Whether the colors blend smoothly or change in steps
    mode: ColorScaleMode | None = Field(
        default=None, description="continuous (smooth) or discrete (steps)"
    )

    #: How a smooth scale spreads its colors over the numbers
    interpolation: ColorInterpolation | None = Field(
        default=None, description="How a smooth scale spreads its colors"
    )

    #: How a stepped scale picks its class boundaries
    stops: ColorStops | None = Field(
        default=None, description="How a stepped scale picks its class boundaries"
    )

    #: How many steps a stepped scale has
    stop_count: int | None = Field(
        default=None, ge=2, description="How many steps a stepped scale has"
    )

    #: The boundaries between the steps
    custom_stops: list[float] | None = Field(
        default=None,
        description="Your own boundaries between the steps, from low to high",
    )

    #: The number at the low end of the scale
    range_min: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The number at the low end of the scale",
    )

    #: The number at the high end of the scale
    range_max: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The number at the high end of the scale",
    )

    #: The number that gets the middle color of a smooth scale
    range_center: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="The number that gets the middle color of a smooth scale",
    )

    @field_validator("colors")
    @classmethod
    def _colors_make_a_scale(
        cls, value: list[str | ColorStop] | None, info: ValidationInfo
    ) -> list[str | ColorStop] | None:
        """Check the colors, and give plain ones their places on the scale.

        Args:
            value: The colors.
            info: What pydantic knows about the check.

        Returns:
            The colors, each a :class:`ColorStop`.

        Raises:
            ValueError: If the user gives fewer than two colors, mixes plain
                colors with placed ones or gives a palette number.

        Examples:
            >>> scale = ColorScale(colors=["#ffffff", "#000000"])
            >>> [stop.position for stop in scale.colors]
            [0.0, 1.0]
        """
        if value is None or is_saved(info):
            return value
        if len(value) < 2:
            raise ValueError("colors needs at least two colors.")
        if len({isinstance(color, ColorStop) for color in value}) > 1:
            raise ValueError(
                f"colors is a list of colors or a list of {cls._STOP_CLASS.__name__}, "
                "not a mix."
            )
        last = len(value) - 1
        return [
            color
            if isinstance(color, ColorStop)
            else cls._STOP_CLASS(color=color, position=index / last)
            for index, color in enumerate(value)
        ]

    @field_validator("custom_stops")
    @classmethod
    def _boundaries_rise(
        cls, value: list[float] | None, info: ValidationInfo
    ) -> list[float] | None:
        """Refuse boundaries that are missing or out of order.

        Args:
            value: The boundaries.
            info: What pydantic knows about the check.

        Returns:
            The boundaries.

        Raises:
            ValueError: If the user gives an empty list, a number that is not
                finite or numbers that do not go from low to high.

        Examples:
            >>> ColorScale(custom_stops=[1, 2.5]).custom_stops
            [1.0, 2.5]
        """
        if value is None or is_saved(info):
            return value
        if not value or not all(map(math.isfinite, value)) or value != sorted(value):
            raise ValueError("custom_stops needs numbers from low to high.")
        return value

    @model_validator(mode="before")
    @classmethod
    def _fill_in_partners(cls, data: object) -> object:
        """Fill in the settings that the given ones need.

        A setting that is given, even as ``None``, is left as it is.

        Args:
            data: The values the scale is built from.

        Returns:
            The values, with the needed settings added.

        Examples:
            >>> ColorScale(interpolation="natural-9").mode
            'continuous'
        """
        if not isinstance(data, dict):
            return data
        added: InitData = {}
        if data.get("interpolation") is not None:
            added["mode"] = "continuous"
        if data.get("stops") is not None or data.get("stop_count") is not None:
            added["mode"] = "discrete"
        boundaries = data.get("custom_stops")
        if isinstance(boundaries, list):
            added.update(
                {"mode": "discrete", "stops": "custom"},
                stop_count=len(boundaries) + 1,
            )
        return {**added, **data}

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, filling in the settings it needs.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> scale = ColorScale()
            >>> scale.custom_stops = [10]
            >>> scale.mode, scale.stops, scale.stop_count
            ('discrete', 'custom', 2)
        """
        super().__setattr__(name, value)
        if name == "custom_stops":
            boundaries = self.custom_stops
            if boundaries is not None:
                super().__setattr__("mode", "discrete")
                super().__setattr__("stops", "custom")
                super().__setattr__("stop_count", len(boundaries) + 1)
            elif self.stops == "custom":
                super().__setattr__("stops", None)
        elif value is None:
            return
        elif name in ("stops", "stop_count"):
            super().__setattr__("mode", "discrete")
        elif name == "interpolation":
            super().__setattr__("mode", "continuous")

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Raises:
            ValueError: If a plain color was put into ``colors`` after it was
                assigned.

        Examples:
            >>> values = ColorScale(range_max=50.0)._saved_values()
            >>> values["rangeMax"], values["mode"]
            ('50', None)
        """
        colors: list[JsonValue] | None = None
        if self.colors is not None:
            colors = []
            for stop in self.colors:
                # Only a color added or replaced inside the list gets here.
                if not isinstance(stop, ColorStop):
                    raise ValueError(
                        f"{self._NAME} colors holds {stop!r}, which has no place "
                        "on the scale. Do not add or replace single colors; assign "
                        f"the whole list, such as {self._NAME}.colors = "
                        '["#ffffff", "#000000"].'
                    )
                colors.append({"color": stop.color, "position": stop.position})
        ranges = {
            key: None if value is None else str(whole(value))
            for key, value in (
                ("rangeMin", self.range_min),
                ("rangeMax", self.range_max),
                ("rangeCenter", self.range_center),
            )
        }
        boundaries: list[JsonValue] | None = None
        if self.custom_stops is not None:
            boundaries = [None, *map(whole, self.custom_stops), None]
        return {
            "colors": colors,
            "mode": self.mode,
            "interpolation": self.interpolation,
            "stops": self.stops,
            "stopCount": self.stop_count,
            "customStops": boundaries,
            **ranges,
        }

    def _check_boundaries(
        self, values: dict[str, JsonValue], old: dict[str, JsonValue]
    ) -> None:
        """Refuse new custom boundaries that do not match the number of steps.

        Args:
            values: The settings the scale holds now, from ``_saved_values()``.
            old: The settings that are saved now, in the same form.

        Returns:
            None.

        Raises:
            ValueError: If new class boundaries do not match ``stop_count``, or
                ``stops="custom"`` has no boundaries.

        Examples:
            >>> scale = ColorScale(custom_stops=[1, 4])
            >>> scale._check_boundaries(
            ...     scale._saved_values(),
            ...     {"stops": None, "stopCount": None, "customStops": None},
            ... )
        """
        if self.stops != "custom" or all(
            values[key] == old[key] for key in ("stops", "stopCount", "customStops")
        ):
            return
        if self.custom_stops is None:
            raise ValueError(f'{self._NAME} stops="custom" needs custom_stops.')
        if self.stop_count != len(self.custom_stops) + 1:
            raise ValueError(
                f"{self._NAME} has {len(self.custom_stops)} custom_stops, which make "
                f"{len(self.custom_stops) + 1} steps, not stop_count="
                f"{self.stop_count}."
            )

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved color scale.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a chart fills nothing in.

        Args:
            data: The scale's dictionary as Datawrapper saves it.

        Returns:
            The values to build a scale from.

        Examples:
            >>> read = ColorScale.deserialize_model({"rangeMin": "", "rangeMax": "5"})
            >>> read["range_min"], read["range_max"]
            (None, 5.0)
        """
        scale = SettingsReader(data)
        count = scale.get_int("stopCount")
        return {
            "colors": read_color_stops(scale, cls._STOP_CLASS),
            "mode": read_choice(scale, "mode", get_args(ColorScaleMode)),
            "interpolation": read_choice(
                scale, "interpolation", get_args(ColorInterpolation)
            ),
            "stops": read_choice(scale, "stops", get_args(ColorStops)),
            "stop_count": count if count is not None and count >= 2 else None,
            "custom_stops": read_boundaries(scale),
            "range_min": read_number(scale, "rangeMin"),
            "range_max": read_number(scale, "rangeMax"),
            "range_center": read_number(scale, "rangeCenter"),
        }


class ColorLegend(BaseModel):
    """The settings of a color legend that tables and maps share.

    Use :class:`~datawrapper.TableLegend` or
    :class:`~datawrapper.MapColorLegend`, which add what each one needs.

    Giving ``title`` turns on ``show_title``, and giving any custom label sets
    ``labels`` to ``custom``, unless you give those yourself.

    Examples:
        >>> ColorLegend(label_max="More").labels
        'custom'
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The width of the legend in pixels
    size: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="The width of the legend in pixels",
    )

    #: What the labels of the legend show: ranges (the numbers of each step),
    #: ruler (a scale) or custom (your own text)
    labels: LegendLabels | None = Field(
        default=None,
        description="What the labels of the legend show: ranges (the numbers of each step), ruler (a scale) or custom (your own text)",
    )

    #: The labels of the steps of a stepped scale
    custom_labels: list[str] | None = Field(
        default=None, description="One label for each step of a stepped scale"
    )

    #: The label at the low end of a smooth scale
    label_min: str | None = Field(
        default=None, description="The label at the low end of a smooth scale"
    )

    #: The label in the middle of a smooth scale
    label_center: str | None = Field(
        default=None, description="The label in the middle of a smooth scale"
    )

    #: The label at the high end of a smooth scale
    label_max: str | None = Field(
        default=None, description="The label at the high end of a smooth scale"
    )

    #: The heading of the legend
    title: str | None = Field(default=None, description="The heading of the legend")

    #: Whether to show ``title``
    show_title: bool | None = Field(
        default=None, description="Whether to show the title"
    )

    #: Whether to list the colors from high to low
    reverse: bool | None = Field(
        default=None, description="Whether to list the colors from high to low"
    )

    #: The number format of the labels
    format: str | None = Field(
        default=None, description="The number format of the labels, such as 0.0"
    )

    #: The steps to leave out, counting from 0
    hide_items: list[int] | None = Field(
        default=None,
        description=(
            "The steps to leave out, counting from 0. Only for custom labels on a "
            "stepped scale."
        ),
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
            >>> ColorLegend(label_max="More").labels
            'custom'
        """
        if not isinstance(data, dict):
            return data
        added: InitData = {}
        if data.get("title") is not None:
            added["show_title"] = True
        if any(
            data.get(name) is not None
            for name in ("custom_labels", "label_min", "label_center", "label_max")
        ):
            added["labels"] = "custom"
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
            >>> legend = ColorLegend()
            >>> legend.title = "Percent"
            >>> legend.show_title
            True
        """
        super().__setattr__(name, value)
        if name == "custom_labels" and not value:
            # Datawrapper's own labels do not count as ones the user chose.
            if self.labels == "custom" and all(
                label in (None, default)
                for label, default in (
                    (self.label_min, "low"),
                    (self.label_center, "medium"),
                    (self.label_max, "high"),
                )
            ):
                super().__setattr__("labels", None)
            return
        if value is None:
            return
        if name == "title":
            super().__setattr__("show_title", True)
        elif name in ("custom_labels", "label_min", "label_center", "label_max"):
            super().__setattr__("labels", "custom")

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each shared setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> ColorLegend(hide_items=[0])._saved_values()["hideItems"]
            [0]
        """
        return {
            "size": None if self.size is None else whole(self.size),
            "labels": self.labels,
            "customLabels": None
            if self.custom_labels is None
            else list(self.custom_labels),
            "labelMin": self.label_min,
            "labelCenter": self.label_center,
            "labelMax": self.label_max,
            "title": self.title,
            "titleEnabled": self.show_title,
            "reverse": self.reverse,
            "labelFormat": self.format,
            "hideItems": None if self.hide_items is None else list(self.hide_items),
        }

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read the settings of a saved legend that tables and maps share.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a chart fills nothing in.

        Args:
            data: The legend's dictionary as Datawrapper saves it.

        Returns:
            The values to build a legend from.

        Examples:
            >>> ColorLegend.deserialize_model({"size": "200"})["size"]
            200.0
        """
        legend = SettingsReader(data)
        texts = legend.get_list("customLabels")
        saved_hidden = legend.get_list("hideItems")
        hidden = [
            int(str(item)) for item in saved_hidden or [] if str(item).isdecimal()
        ]
        return {
            "size": read_size(legend, "size"),
            "labels": read_choice(legend, "labels", get_args(LegendLabels)),
            "custom_labels": None
            if texts is None
            else [text for text in texts if isinstance(text, str)],
            "label_min": legend.get_str("labelMin"),
            "label_center": legend.get_str("labelCenter"),
            "label_max": legend.get_str("labelMax"),
            "title": legend.get_str("title"),
            "show_title": legend.get_bool("titleEnabled"),
            "reverse": legend.get_bool("reverse"),
            "format": legend.get_str("labelFormat"),
            "hide_items": None if saved_hidden is None else hidden,
        }
