"""Datawrapper's table: the chart type ``tables``.

This module holds :class:`TableChart` and the small models it is built from:
:class:`TableColumn`, :class:`TableBar`, :class:`MiniLine`, :class:`MiniColumn`,
:class:`TableRow`, :class:`TableHeader`, :class:`TableTextStyle`,
:class:`TableHeatmap`, :class:`TableColorStop` and :class:`TableLegend`.
"""

import logging
import math
import operator
import re
import warnings
from copy import deepcopy
from typing import ClassVar, Literal, SupportsIndex, TypeVar, get_args

import pandas as pd
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    PrivateAttr,
    ValidationInfo,
    field_validator,
    model_validator,
)

from datawrapper.__main__ import Datawrapper
from datawrapper.chart_data import ChartDataReader
from datawrapper.exceptions import FailedRequestError

from .base import BaseChart, JsonObject
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .models.transforms import Transform

logger = logging.getLogger(__name__)

#: Stands for the table class ``get()`` is called on. Python 3.10 has no
#: ``typing.Self``.
_TableT = TypeVar("_TableT", bound="TableChart")

#: A color as Datawrapper saves it: a hex string or a number from the theme's palette.
ColorValue = str | int

#: The border widths Datawrapper offers.
BorderWidth = Literal["none", "1px", "2px", "3px"]

#: Where the page buttons can sit.
PagePosition = Literal["top", "bottom", "both"]

#: The order of the sorted column.
SortDirection = Literal["asc", "desc"]

#: What Datawrapper draws in the header when a style setting is not saved.
_HEADER_STYLE_DEFAULTS: JsonObject = {"bold": True, "italic": False, "fontSize": 1.1}

#: Header style settings that are only saved when set, so clearing one removes it.
_OPTIONAL_STYLE_KEYS = ("underline", "color", "background")

#: Where the text in a column's cells sits, left to right.
Alignment = Literal["auto", "left", "center", "right"]

#: Where the text in a column's cells sits, top to bottom.
VerticalAlignment = Literal["top", "middle", "bottom"]

#: The shapes of flag Datawrapper draws.
FlagStyle = Literal["1x1", "4x3", "circle"]

#: A column's settings: each field of ``TableColumn`` and its name in Datawrapper.
_COLUMN_KEYS = {
    "alignment": "alignment",
    "alignment_vertical": "alignmentVertical",
    "format": "format",
    "width": "width",
    "fixed_width": "fixedWidth",
    "min_width": "minWidth",
    "border_left": "borderLeft",
    "border_left_color": "borderLeftColor",
    "show_on_mobile": "showOnMobile",
    "show_on_desktop": "showOnDesktop",
    "sortable": "sortable",
    "replace_flags": "replaceFlags",
    "flag_style": "flagStyle",
    "use_category_colors": "customColor",
    "color_by": "customColorBy",
    "background_colors": "customColorBackground",
    "text_colors": "customColorText",
}

#: How thick a bar in a cell is.
BarStyle = Literal["normal", "slim"]

#: A bar's settings: each field of ``TableBar`` and its name in Datawrapper.
_BAR_KEYS = {
    "color": "barColor",
    "negative_color": "barColorNegative",
    "style": "barStyle",
    "range_min": "barRangeMin",
    "range_max": "barRangeMax",
    "show_background": "barNoBackground",
    "use_category_colors": "customBarColor",
    "color_by": "customBarColorBy",
    "category_colors": "customColorBarBackground",
}

#: The switch that draws a column's numbers as bars.
_BAR_SWITCH = "showAsBar"

#: The settings both kinds of mini chart have, and their names in Datawrapper.
_MINI_KEYS = {
    "title": "title",
    "height": "height",
    "color": "color",
    "range_min": "rangeMin",
    "range_max": "rangeMax",
}

#: The settings only a mini line chart has.
_MINI_LINE_KEYS = {
    "line_width": "stroke",
    "area": "area",
    "first_dot": "dotFirst",
    "last_dot": "dotLast",
    "label_difference": "labelDiff",
    "format": "format",
}

#: The settings only a mini column chart has.
_MINI_COLUMN_KEYS = {"negative_color": "colorNeg"}

#: What Datawrapper draws for a mini chart setting that is not saved.
#: ``negative_color`` is not here: it is drawn in the same color as the rest.
_MINI_DEFAULTS: dict[str, object] = {
    "title": "",
    "height": 20,
    "color": 0,
    "range_min": None,
    "range_max": None,
    "line_width": 2,
    "area": False,
    "first_dot": True,
    "last_dot": True,
    "label_difference": False,
    "format": "0.[0]a",
}

#: Where a moved row goes.
RowPosition = Literal["top", "bottom"]

#: A row's settings: each field of ``TableRow`` and its name in Datawrapper.
_ROW_KEYS = {
    "border_top": "borderTop",
    "border_top_color": "borderTopColor",
    "border_bottom": "borderBottom",
    "border_bottom_color": "borderBottomColor",
    "format": "format",
    "override_format": "overrideFormat",
    "sticky": "sticky",
    "move_row": "moveRow",
    "move_to": "moveTo",
}

#: The line color given to a row border that has none, which would not be drawn.
_ROW_BORDER_COLOR = "#333333"

#: The name Datawrapper saves a data row's settings under: ``row-0`` is the first.
_ROW_NAME = re.compile(r"row-(0|[1-9][0-9]*)")

#: A text style's settings: each field and its name in Datawrapper.
_STYLE_KEYS = {
    "bold": "bold",
    "italic": "italic",
    "underline": "underline",
    "color": "color",
    "background": "background",
    "font_size": "fontSize",
}

#: Whether a heatmap's colors blend smoothly or change in steps
HeatmapMode = Literal["continuous", "discrete"]

#: How a smooth heatmap spreads its colors over the numbers
HeatmapInterpolation = Literal[
    "equidistant", "quantiles-5", "quantiles-6", "quantiles-11", "natural-9"
]

#: How a stepped heatmap picks where one color ends and the next starts
HeatmapStops = Literal["equidistant", "quantiles", "pretty", "natural", "custom"]

#: Where the legend sits
LegendPosition = Literal["above", "below"]

#: How the legend is labelled
LegendLabels = Literal["ranges", "ruler", "custom"]

#: What old charts call the legend positions.
_OLD_POSITIONS = {"mt": "above", "mb": "below"}

#: The colors the Datawrapper editor gives a new heatmap, light to dark.
_HEATMAP_COLORS = (
    "#f0f9e8",
    "#b6e3bb",
    "#75c8c5",
    "#4ba8c9",
    "#2989bd",
    "#0a6aad",
    "#254b8c",
)

#: Settings Datawrapper has to drop before an update, so that what was removed
#: goes away.
_REPLACED_WHOLE = ("columns", "rows")

#: The settings of a column that hold a color for each category.
_COLOR_MAPS = ("background_colors", "text_colors")

#: Passed when checking values read from Datawrapper, which are kept as they are.
_FROM_DATAWRAPPER = {"saved": True}


def _is_saved(info: ValidationInfo) -> bool:
    """Say whether the value being checked was read from Datawrapper.

    Args:
        info: What pydantic knows about the check.

    Returns:
        ``True`` for a saved value, ``False`` for one the user gave.

    Examples:
        >>> from types import SimpleNamespace
        >>> _is_saved(SimpleNamespace(context=None))
        False
    """
    return bool(info.context == _FROM_DATAWRAPPER)


def _text_color(value: object, info: ValidationInfo) -> object:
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
        >>> _text_color("#000000", SimpleNamespace(context=None))
        '#000000'
    """
    if value is False:
        return None
    if isinstance(value, int) and not _is_saved(info):
        raise ValueError(
            "Datawrapper draws only a text color here, such as '#c71e1d'. "
            "Palette numbers work for category, bar and mini chart colors."
        )
    return value


def _is_missing(saved: JsonValue, sent: JsonValue) -> bool:
    """Say whether something saved is left out of what is about to be sent.

    Args:
        saved: The settings Datawrapper holds.
        sent: The settings about to be sent in their place.

    Returns:
        ``True`` when a saved name, at any depth, is not sent. A saved ``null``
        does not count.

    Examples:
        >>> _is_missing({"a": {"width": 0.3}}, {"a": {}})
        True
        >>> _is_missing({"a": {}}, {"a": {"width": 0.3}, "b": {}})
        False
    """
    if not isinstance(saved, dict):
        return False
    if not isinstance(sent, dict):
        return bool(saved)
    return any(
        value is not None and (name not in sent or _is_missing(value, sent[name]))
        for name, value in saved.items()
    )


def _read_color(reader: SettingsReader, key: str) -> ColorValue | None:
    """Read a saved color, which may be text or a palette number.

    Older charts save ``false`` to mean "no color".

    Args:
        reader: The settings that hold the color.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The color, or ``None`` when there is none.

    Examples:
        >>> reader = SettingsReader({"a": "#ff0000", "b": 2, "c": False})
        >>> _read_color(reader, "a"), _read_color(reader, "b"), _read_color(reader, "c")
        ('#ff0000', 2, None)
    """
    value = reader.get_str(key)
    return reader.get_int(key) if value is None else value


def _read_choice(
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
        >>> _read_choice(reader, "a", ("asc",)), _read_choice(reader, "b", ("asc",))
        ('asc', None)
    """
    value = reader.get_str(key)
    return value if value in choices else None


def _read_border(reader: SettingsReader, key: str) -> str | None:
    """Read a saved border width, where ``"0px"`` means no line.

    Args:
        reader: The header settings.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The width, or ``None`` when the saved value is not one Datawrapper offers.

    Examples:
        >>> _read_border(SettingsReader({"borderTop": "0px"}), "borderTop")
        'none'
    """
    if reader.get_str(key) == "0px":
        return "none"
    return _read_choice(reader, key, get_args(BorderWidth))


def _read_color_map(reader: SettingsReader, key: str) -> dict[str, ColorValue] | None:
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
        >>> _read_color_map(reader, "a"), _read_color_map(reader, "b")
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


def _write_changed(entry: JsonObject, key: str, value: object, before: object) -> None:
    """Write one setting, but only when it differs from what is saved.

    A setting that was not changed stays exactly as it was saved, so an old
    spelling or a value this library cannot read is not rewritten.

    Args:
        entry: The saved dictionary being updated. It is changed in place.
        key: The setting's name in Datawrapper's JSON.
        value: The value the model holds now.
        before: The value the model reads from what is saved.

    Returns:
        None.

    Examples:
        >>> entry = {"color": False, "width": 0.2}
        >>> _write_changed(entry, "color", None, None)
        >>> _write_changed(entry, "width", None, 0.2)
        >>> entry
        {'color': False}
    """
    if value == before:
        return
    if value is None:
        entry.pop(key, None)
    elif isinstance(value, dict):
        entry[key] = JsonObject(value)
    elif isinstance(value, str | int | float):
        entry[key] = value


def _read_number(reader: SettingsReader, key: str) -> float | None:
    """Read a saved number, which Datawrapper may hold as text.

    Args:
        reader: The settings that hold the number.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The number, or ``None`` when there is none, such as blank text.

    Examples:
        >>> reader = SettingsReader({"a": "45", "b": ""})
        >>> _read_number(reader, "a"), _read_number(reader, "b")
        (45.0, None)
    """
    number = reader.get_float(key)
    if number is None:
        try:
            number = float(reader.get_str(key, ""))
        except ValueError:
            return None
    return number if math.isfinite(number) else None


def _saved_form(name: str, value: object) -> object:
    """Put one bar or mini chart setting into the form Datawrapper saves it in.

    Ranges are saved as text, as the editor does, sizes without a needless
    ``.0``, and ``show_background`` is saved the other way round, as
    ``barNoBackground``.

    Args:
        name: The field of the bar or mini chart.
        value: The field's value.

    Returns:
        The value to save, or ``None`` when the field is not set.

    Examples:
        >>> _saved_form("range_max", 90000.0), _saved_form("show_background", False)
        ('90000', True)
    """
    if name == "show_background" and isinstance(value, bool):
        return not value
    if name in ("range_min", "range_max") and isinstance(value, float):
        return str(int(value)) if value.is_integer() else str(value)
    if name in ("height", "line_width") and isinstance(value, float):
        return int(value) if value.is_integer() else value
    return value


def _whole(number: float) -> int | float:
    """Drop a needless ``.0``, as Datawrapper saves numbers.

    Args:
        number: The number.

    Returns:
        The number, as an ``int`` when it is a whole one.

    Examples:
        >>> _whole(170.0), _whole(1.5)
        (170, 1.5)
    """
    return int(number) if float(number).is_integer() else number


def _read_size(reader: SettingsReader, key: str) -> float | None:
    """Read a saved size, which has to be above zero.

    Args:
        reader: The settings that hold the size.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        The size, or ``None`` when the saved value is not a number above zero.

    Examples:
        >>> reader = SettingsReader({"a": "2", "b": 0})
        >>> _read_size(reader, "a"), _read_size(reader, "b")
        (2.0, None)
    """
    number = _read_number(reader, key)
    return number if number is not None and number > 0 else None


def _complete_category_colors(
    entry: JsonObject,
    column: str,
    switch_key: str,
    by_key: str,
    *,
    switch_on: bool,
    name_column: bool,
) -> None:
    """Add what category colors need in order to be drawn.

    Args:
        entry: The column's entry being written. It is changed in place.
        column: The name of the column.
        switch_key: The name of the setting that turns category colors on.
        by_key: The name of the setting that says which column picks the color.
        switch_on: Whether to turn the switch on.
        name_column: Whether to fill in the column's own name when the switch is
            on.

    Returns:
        None.

    Examples:
        >>> entry = {}
        >>> _complete_category_colors(
        ...     entry, "a", "on", "by", switch_on=True, name_column=True
        ... )
        >>> entry
        {'on': True, 'by': 'a'}
    """
    if switch_on:
        entry[switch_key] = True
    if name_column and entry.get(switch_key) is True:
        entry[by_key] = column


def _write_style(entry: JsonObject, style: "TableTextStyle") -> None:
    """Write the text style of a column or a row into its saved settings.

    Only settings that changed are written. No ``style`` is added to an entry
    that had none and needs none.

    Args:
        entry: The saved column or row. It is changed in place.
        style: The text style the model holds now.

    Returns:
        None.

    Examples:
        >>> entry = {}
        >>> _write_style(entry, TableTextStyle(bold=True))
        >>> entry
        {'style': {'bold': True}}
    """
    saved = SettingsReader(entry).section("style").as_dict()
    before = TableTextStyle.deserialize_model(saved)
    for name, key in _STYLE_KEYS.items():
        _write_changed(saved, key, getattr(style, name), before.get(name))
    if saved or isinstance(entry.get("style"), dict):
        entry["style"] = saved


def _row_number(name: str, entry: object) -> int | None:
    """Give the row a saved entry of ``rows`` belongs to.

    Args:
        name: The entry's name in ``rows``.
        entry: The saved entry.

    Returns:
        The row number, or ``None`` when the entry is not the settings of a data
        row, such as the ``row--1`` the editor saves.

    Examples:
        >>> _row_number("row-12", {}), _row_number("row--1", {})
        (12, None)
    """
    match = _ROW_NAME.fullmatch(name)
    return int(match[1]) if match and isinstance(entry, dict) else None


def _column_names(data: object) -> list[str]:
    """Give the column names of a chart's data, as Datawrapper reads them.

    Datawrapper trims the spaces around a name before it numbers blank and
    repeated ones.

    Args:
        data: A DataFrame or a list of rows.

    Returns:
        The names, or an empty list when there are none yet.

    Examples:
        >>> _column_names([{"a": 1}, {"b": 2}])
        ['a', 'b']
    """
    if isinstance(data, pd.DataFrame):
        columns = list(data.columns)
    elif isinstance(data, list):
        columns = list(
            dict.fromkeys(k for row in data if isinstance(row, dict) for k in row)
        )
    else:
        return []
    return ChartDataReader.name_blank_columns(
        [str(column).strip() for column in columns]
    )


def _unknown_column(label: str, name: str, names: list[str]) -> str:
    """Word the error for a column that is not in the data.

    Args:
        label: The setting that named the column.
        name: The name that was not found.
        names: The columns the data has.

    Returns:
        The message of the error.

    Examples:
        >>> _unknown_column("sort_by", "b", ["a"])
        "sort_by column 'b' is not in the data. Available columns: 'a'."
    """
    available = ", ".join(repr(column) for column in names)
    return (
        f"{label} column {name!r} is not in the data. Available columns: {available}."
    )


class TableTextStyle(BaseModel):
    """How the text in part of a table looks.

    Every setting is optional. One that is left as ``None`` is not saved, so
    Datawrapper's own default applies. Colors are text, such as ``#c71e1d``. A
    palette number saved on a chart is kept, but cannot be given here.

    Examples:
        >>> TableTextStyle(italic=True, color="#c71e1d").serialize_model()
        {'italic': True, 'color': '#c71e1d'}
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Whether the text is bold
    bold: bool | None = Field(default=None, description="Whether the text is bold")

    #: Whether the text is italic
    italic: bool | None = Field(default=None, description="Whether the text is italic")

    #: Whether the text is underlined
    underline: bool | None = Field(
        default=None, description="Whether the text is underlined"
    )

    #: The color of the text
    color: ColorValue | None = Field(
        default=None,
        description="The color of the text, such as #c71e1d",
    )

    #: The color behind the text
    background: ColorValue | None = Field(
        default=None,
        description="The color behind the text, such as #c71e1d",
    )

    #: The text size as a multiple of the table's text size
    font_size: float | None = Field(
        default=None,
        description=(
            "The text size as a multiple of the table's text size: 1.1 is 110 percent"
        ),
    )

    @field_validator("color", "background", mode="before")
    @classmethod
    def _only_text_colors(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a palette number, and read ``False`` as no color.

        Args:
            value: The color as given.
            info: What pydantic knows about the check.

        Returns:
            The color.

        Raises:
            ValueError: If the user gives a number.

        Examples:
            >>> TableTextStyle(color=False).color is None
            True
        """
        return _text_color(value, info)

    def serialize_model(self) -> JsonObject:
        """Give the settings that are set, under Datawrapper's names.

        Returns:
            A dictionary holding only the settings that are not ``None``.

        Examples:
            >>> TableTextStyle(bold=False, font_size=0.9).serialize_model()
            {'bold': False, 'fontSize': 0.9}
        """
        values: InitData = {
            "bold": self.bold,
            "italic": self.italic,
            "underline": self.underline,
            "color": self.color,
            "background": self.background,
            "fontSize": self.font_size,
        }
        return JsonObject(
            {
                key: value
                for key, value in values.items()
                if isinstance(value, str | int | float)
            }
        )

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved text style.

        Args:
            data: The ``style`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`TableTextStyle` from.

        Examples:
            >>> TableTextStyle.deserialize_model({"bold": True, "color": False})
            {'bold': True}
        """
        style = SettingsReader(data)
        return drop_none(
            {
                "bold": style.get_bool("bold"),
                "italic": style.get_bool("italic"),
                "underline": style.get_bool("underline"),
                "color": _read_color(style, "color"),
                "background": _read_color(style, "background"),
                "font_size": style.get_float("fontSize"),
            }
        )


class TableHeader(BaseModel):
    """The header row of a table: its text style and borders.

    A style setting left as ``None`` draws as Datawrapper's default for headers:
    bold, not italic, at 110 percent of the table's text size.

    Examples:
        >>> header = TableHeader(style=TableTextStyle(italic=True))
        >>> header.serialize_model()["style"]
        {'bold': True, 'italic': True, 'fontSize': 1.1}
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: How the header text looks
    style: TableTextStyle = Field(
        default_factory=TableTextStyle, description="How the header text looks"
    )

    #: The width of the line above the header
    border_top: BorderWidth = Field(
        default="none", description="The width of the line above the header"
    )

    #: The color of the line above the header
    border_top_color: ColorValue = Field(
        default="#333333", description="The color of the line above the header"
    )

    #: The width of the line below the header
    border_bottom: BorderWidth = Field(
        default="2px", description="The width of the line below the header"
    )

    #: The color of the line below the header
    border_bottom_color: ColorValue = Field(
        default="#333333", description="The color of the line below the header"
    )

    @field_validator("border_top_color", "border_bottom_color", mode="before")
    @classmethod
    def _only_text_colors(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a palette number for a line's color.

        Args:
            value: The color as given.
            info: What pydantic knows about the check.

        Returns:
            The color.

        Raises:
            ValueError: If the user gives a number.

        Examples:
            >>> TableHeader(border_top_color="#000000").border_top_color
            '#000000'
        """
        # False is not a color a header border takes, so it is left to fail.
        return value if value is False else _text_color(value, info)

    def serialize_model(self) -> JsonObject:
        """Give the header settings under Datawrapper's names.

        Returns:
            The ``header`` dictionary Datawrapper saves.

        Examples:
            >>> TableHeader(border_bottom="1px").serialize_model()["borderBottom"]
            '1px'
        """
        style: JsonObject = JsonObject(_HEADER_STYLE_DEFAULTS)
        style.update(self.style.serialize_model())
        return {
            "style": style,
            "borderTop": self.border_top,
            "borderTopColor": self.border_top_color,
            "borderBottom": self.border_bottom,
            "borderBottomColor": self.border_bottom_color,
        }

    def write(self, section: JsonObject) -> None:
        """Write the header into the saved settings, keeping what is not modelled.

        A saved color, background or underline that this header does not set is
        written as ``False``, so clearing it in code also clears it on the chart.
        Leaving the setting out would not: Datawrapper keeps what a save leaves
        out.

        Args:
            section: The chart's saved ``header`` dictionary. It is changed in place.

        Returns:
            None.

        Examples:
            >>> section = {"style": {"color": "#000000", "new-setting": 1}}
            >>> TableHeader().write(section)
            >>> section["style"]["color"], section["style"]["new-setting"]
            (False, 1)
        """
        values = self.serialize_model()
        style = writable_section(section, "style")
        new_style = writable_section(values, "style")
        for key in _OPTIONAL_STYLE_KEYS:
            if key not in new_style and style.get(key) is not None:
                style[key] = False
        style.update(new_style)
        section.update(
            {key: value for key, value in values.items() if key != "style"},
        )

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved header.

        Args:
            data: The ``header`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`TableHeader` from.

        Examples:
            >>> TableHeader.deserialize_model({"borderTop": "1px"})["border_top"]
            '1px'
        """
        header = SettingsReader(data)
        style = header.section("style").as_dict()
        return drop_none(
            {
                "style": TableTextStyle.model_validate(
                    TableTextStyle.deserialize_model(style), context=_FROM_DATAWRAPPER
                ),
                "border_top": _read_border(header, "borderTop"),
                "border_top_color": _read_color(header, "borderTopColor"),
                "border_bottom": _read_border(header, "borderBottom"),
                "border_bottom_color": _read_color(header, "borderBottomColor"),
            }
        )


class TableBar(BaseModel):
    """Bars in the cells of a number column.

    Give one to ``TableColumn(bar=...)`` to draw the column's numbers as bars.
    Text columns ignore it, and so does a column that shows a mini chart.

    Every setting is optional. One that is left as ``None`` is not saved, so
    Datawrapper's own default applies. Colors are text, such as ``#c71e1d``, or
    a number from the theme's palette.

    A bar always starts at zero. ``range_min`` and ``range_max`` can only widen
    the scale: a number inside the column's own values changes nothing. With a
    number format that has a divisor, such as one that shows thousands, give
    them in the units shown.

    On a column with normal bars, the column's text style (bold, italic,
    underline, color and size) has no visible effect; it does on slim bars. The
    color behind the cell works with both. ``show_background`` only affects
    normal bars.

    Giving ``color_by`` or ``category_colors`` turns on ``use_category_colors``,
    unless you give that yourself. Category colors with no ``color_by`` follow
    the column's own values.

    Examples:
        >>> TableColumn(column="a", bar=TableBar(style="slim")).serialize_model()
        {'barStyle': 'slim', 'showAsBar': True}
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The color of the bars
    color: ColorValue | None = Field(
        default=None,
        description="The color of the bars: text such as #c71e1d, or a palette number",
    )

    #: The color of the bars for numbers below zero
    negative_color: ColorValue | None = Field(
        default=None, description="The color of the bars for numbers below zero"
    )

    #: Whether the bar is normal or slim
    style: BarStyle | None = Field(
        default=None,
        description="normal (the number sits on the bar) or slim (above a thin bar)",
    )

    #: A number the bars' scale reaches down to
    range_min: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="A number the bars' scale reaches down to, when below the data",
    )

    #: A number the bars' scale reaches up to
    range_max: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description="A number the bars' scale reaches up to, when above the data",
    )

    #: Whether to shade the space behind normal bars
    show_background: bool | None = Field(
        default=None, description="Whether to shade the space behind normal bars"
    )

    #: Whether to color bars by category
    use_category_colors: bool | None = Field(
        default=None, description="Whether to color bars by category"
    )

    #: The column whose values choose each bar's color
    color_by: str | None = Field(
        default=None, description="The column whose values choose each bar's color"
    )

    #: The bar color for each category
    category_colors: dict[str, ColorValue] | None = Field(
        default=None, description="The bar color for each category"
    )

    #: Whether the user gave ``use_category_colors``, which is then left alone
    _switch_assigned: bool = PrivateAttr(default=False)

    def model_post_init(self, context: object) -> None:
        """Remember a switch the user gave, so that it is left alone.

        A switch read from Datawrapper was not given by the user.

        Args:
            context: The check's context, which marks values from Datawrapper.

        Returns:
            None.

        Examples:
            >>> TableBar(use_category_colors=False)._switch_assigned
            True
        """
        if context != _FROM_DATAWRAPPER and "use_category_colors" in (
            self.model_fields_set
        ):
            self._switch_assigned = True

    @field_validator("color", "negative_color", mode="before")
    @classmethod
    def _false_is_no_color(cls, value: object) -> object:
        """Read ``False``, the old way of saying "no color", as ``None``.

        Args:
            value: The color as given.

        Returns:
            The color.

        Examples:
            >>> TableBar(negative_color=False).negative_color is None
            True
        """
        return None if value is False else value

    @model_validator(mode="before")
    @classmethod
    def _turn_on_category_colors(cls, data: object) -> object:
        """Turn on ``use_category_colors`` when category settings are given.

        A switch that is given, even as ``None``, is left as it is.

        Args:
            data: The values the bar is built from.

        Returns:
            The values, with the switch added.

        Examples:
            >>> TableBar(color_by="Region").use_category_colors
            True
        """
        if not isinstance(data, dict):
            return data
        if data.get("category_colors") or data.get("color_by") is not None:
            return {"use_category_colors": True, **data}
        return data

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, turning on the switch it needs.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> bar = TableBar()
            >>> bar.category_colors = {"Asia": 1}
            >>> bar.use_category_colors
            True
        """
        super().__setattr__(name, value)
        if name == "use_category_colors":
            self._switch_assigned = True
        elif (name == "color_by" and value is not None) or (
            name == "category_colors" and value
        ):
            super().__setattr__("use_category_colors", True)

    def _take_on_category_colors(self, entry: JsonObject) -> None:
        """Turn the switch on here when the save just made turned it on.

        Only the switch is taken on. A bar can be shared by columns, so
        ``color_by`` stays empty to keep meaning each column's own values.

        Args:
            entry: The column's entry as it was sent.

        Returns:
            None.

        Examples:
            >>> bar = TableBar()
            >>> bar._take_on_category_colors({"customBarColor": True})
            >>> bar.use_category_colors
            True
        """
        if SettingsReader(entry).get_bool("customBarColor"):
            # Not self.__setattr__, which would mark the switch as given.
            super().__setattr__("use_category_colors", True)

    def write(self, entry: JsonObject, column: str) -> None:
        """Write the bar into a column's entry, keeping what is not modelled.

        A setting that was not changed stays as it was saved. A setting that is
        now ``None`` is left out.

        Args:
            entry: The column's saved settings. It is changed in place.
            column: The name of the column.

        Returns:
            None.

        Examples:
            >>> entry = {}
            >>> TableBar(category_colors={"2": "#000000"}).write(entry, "a")
            >>> entry["customBarColorBy"], entry["showAsBar"]
            ('a', True)
        """
        is_new = entry.get(_BAR_SWITCH) is not True
        before = self.deserialize_model(entry)
        for name, key in _BAR_KEYS.items():
            _write_changed(
                entry,
                key,
                _saved_form(name, getattr(self, name)),
                _saved_form(name, before[name]),
            )
        filled = bool(self.category_colors) and not before["category_colors"]
        switch_given = self._switch_assigned or (
            is_new and "use_category_colors" in self.model_fields_set
        )
        changed = any(
            getattr(self, name) != before[name]
            for name in ("category_colors", "color_by", "use_category_colors")
        )
        _complete_category_colors(
            entry,
            column,
            "customBarColor",
            "customBarColorBy",
            switch_on=filled and not switch_given,
            name_column=changed
            and self.color_by is None
            and bool(self.category_colors),
        )
        entry[_BAR_SWITCH] = True

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read the saved bar settings of one column.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a chart turns no switches on. Whether the
        column shows bars at all is not read here.

        Args:
            data: The column's entry in ``columns``.

        Returns:
            The values to build a :class:`TableBar` from.

        Examples:
            >>> read = TableBar.deserialize_model({"barRangeMax": "45"})
            >>> read["range_max"], read["color"]
            (45.0, None)
        """
        entry = SettingsReader(data)
        no_background = entry.get_bool("barNoBackground")
        return {
            "color": _read_color(entry, "barColor"),
            "negative_color": _read_color(entry, "barColorNegative"),
            "style": _read_choice(entry, "barStyle", get_args(BarStyle)),
            "range_min": _read_number(entry, "barRangeMin"),
            "range_max": _read_number(entry, "barRangeMax"),
            "show_background": None if no_background is None else not no_background,
            "use_category_colors": entry.get_bool("customBarColor"),
            "color_by": entry.get_str("customBarColorBy"),
            "category_colors": _read_color_map(entry, "customColorBarBackground"),
        }


class _MiniChart(BaseModel):
    """What the two kinds of mini chart share.

    Use :class:`MiniLine` or :class:`MiniColumn`.

    Examples:
        >>> MiniLine(height=30).height
        30.0
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The fields only this kind has, and their names in Datawrapper
    _own_keys: ClassVar[dict[str, str]]

    #: The heading of the chart's column
    title: str | None = Field(
        default=None, description="The heading of the chart's column"
    )

    #: The height of the chart in pixels
    height: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="The height of the chart in pixels",
    )

    #: The color of the line or columns
    color: ColorValue | None = Field(
        default=None,
        description="The color: text such as #c71e1d, or a palette number",
    )

    #: A number the chart's scale reaches down to
    range_min: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description=(
            "A number the chart's scale reaches down to, when below the data, in "
            "the data's own units"
        ),
    )

    #: A number the chart's scale reaches up to
    range_max: float | None = Field(
        default=None,
        allow_inf_nan=False,
        description=(
            "A number the chart's scale reaches up to, when above the data, in "
            "the data's own units"
        ),
    )

    @field_validator("color", mode="before")
    @classmethod
    def _false_is_no_color(cls, value: object) -> object:
        """Read ``False``, the old way of saying "no color", as ``None``.

        Args:
            value: The color as given.

        Returns:
            The color.

        Examples:
            >>> MiniLine(color=False).color is None
            True
        """
        return None if value is False else value

    def write(self, entry: JsonObject) -> None:
        """Write the mini chart into a column's entry, keeping what is not modelled.

        A setting that was not changed stays as it was saved. A setting that is
        now ``None`` is left out. Changing a line chart into a column chart, or
        back, drops the settings only the old kind has.

        Args:
            entry: The column's saved settings. It is changed in place.

        Returns:
            None.

        Examples:
            >>> entry = {}
            >>> MiniColumn(height=30).write(entry)
            >>> entry
            {'sparkline': {'height': 30, 'type': 'columns', 'enabled': True}}
        """
        saved = writable_section(entry, "sparkline")
        is_on = SettingsReader(saved).get_bool("enabled") is True
        old_kind = _mini_kind(saved)
        if is_on and old_kind is not type(self):
            for key in old_kind._own_keys.values():
                saved.pop(key, None)
        before = self.deserialize_model(saved)
        for name, key in {**_MINI_KEYS, **self._own_keys}.items():
            _write_changed(
                saved,
                key,
                _saved_form(name, getattr(self, name)),
                _saved_form(name, before[name]),
            )
        # An old mini line chart with no type is left without one.
        if not is_on or old_kind is not type(self):
            saved["type"] = SettingsReader(self.model_dump()).get_str("type")
        saved["enabled"] = True

    def _drawn(self) -> dict[str, object]:
        """Give what Datawrapper draws, with its defaults filled in.

        Returns:
            The kind of chart and the value of each setting that kind draws.

        Examples:
            >>> MiniColumn(color=2)._drawn()["negative_color"]
            2
        """
        values: dict[str, object] = self.model_dump(include={"type"})
        for name in (*_MINI_KEYS, *self._own_keys):
            value = getattr(self, name)
            default = _MINI_DEFAULTS.get(name, self.color or 0)
            values[name] = default if value is None or value == "" else value
        return values

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read the saved settings both kinds of mini chart have.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read.

        Args:
            data: The column's ``sparkline`` dictionary.

        Returns:
            The values to build a mini chart from.

        Examples:
            >>> MiniLine.deserialize_model({"rangeMax": "9"})["range_max"]
            9.0
        """
        chart = SettingsReader(data)
        return {
            "title": chart.get_str("title"),
            "height": _read_size(chart, "height"),
            "color": _read_color(chart, "color"),
            "range_min": _read_number(chart, "rangeMin"),
            "range_max": _read_number(chart, "rangeMax"),
        }


class MiniLine(_MiniChart):
    """A small line chart in a table's cells.

    Give one to ``TableColumn(mini_chart=...)`` on each column whose numbers make
    up the line. Datawrapper joins neighboring mini chart columns, of either
    kind, into one chart and draws it with the settings of the first one. Saving
    warns when a neighbor's settings differ.

    Every setting is optional. One that is left as ``None`` is not saved, so
    Datawrapper's own default applies. Colors are text, such as ``#c71e1d``, or
    a number from the theme's palette.

    Without a range, an area chart's scale includes zero, and so does the top of
    a line chart whose values are all negative. Giving ``range_min`` or
    ``range_max`` replaces that zero, so an area may no longer start at zero.

    Mini charts ignore a column's number divisor, so give ranges in the data's
    own units. Text added before or after the number still shows on the labels,
    so a divisor with 'k' gives wrong labels; use a format such as ``0a`` instead.

    Examples:
        >>> column = TableColumn(column="2020", mini_chart=MiniLine(area=True))
        >>> column.serialize_model()
        {'sparkline': {'area': True, 'type': 'line', 'enabled': True}}
    """

    _own_keys: ClassVar[dict[str, str]] = _MINI_LINE_KEYS

    #: The kind of mini chart, which tells the two apart in plain dictionaries
    type: Literal["line"] = Field(default="line", description="line")

    #: The thickness of the line in pixels
    line_width: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="The thickness of the line in pixels",
    )

    #: Whether to shade the area under the line
    area: bool | None = Field(
        default=None, description="Whether to shade the area under the line"
    )

    #: Whether to mark and label the first value
    first_dot: bool | None = Field(
        default=None, description="Whether to mark and label the first value"
    )

    #: Whether to mark and label the last value
    last_dot: bool | None = Field(
        default=None, description="Whether to mark and label the last value"
    )

    #: Whether the last label shows the change from the first value
    label_difference: bool | None = Field(
        default=None,
        description=(
            "Whether the last label shows the change from the first value. Only "
            "works when first_dot is False."
        ),
    )

    #: The number format of the labels
    format: str | None = Field(
        default=None, description="The number format of the labels, such as 0.0"
    )

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved mini line chart.

        Args:
            data: The column's ``sparkline`` dictionary.

        Returns:
            The values to build a :class:`MiniLine` from.

        Examples:
            >>> MiniLine.deserialize_model({"stroke": "2"})["line_width"]
            2.0
        """
        chart = SettingsReader(data)
        return {
            **super().deserialize_model(data),
            "line_width": _read_size(chart, "stroke"),
            "area": chart.get_bool("area"),
            "first_dot": chart.get_bool("dotFirst"),
            "last_dot": chart.get_bool("dotLast"),
            "label_difference": chart.get_bool("labelDiff"),
            "format": chart.get_str("format"),
        }


class MiniColumn(_MiniChart):
    """A small column chart in a table's cells.

    Give one to ``TableColumn(mini_chart=...)`` on each column whose numbers make
    up the columns. Datawrapper joins neighboring mini chart columns, of either
    kind, into one chart and draws it with the settings of the first one. Saving
    warns when a neighbor's settings differ.

    Every setting is optional. One that is left as ``None`` is not saved, so
    Datawrapper's own default applies. Colors are text, such as ``#c71e1d``, or
    a number from the theme's palette.

    The scale always includes zero. ``range_min`` and ``range_max`` can only
    widen it.

    Mini charts ignore a column's number divisor, so give ranges in the data's
    own units. Text added before or after the number still shows on the labels,
    so a divisor with 'k' gives wrong labels; use a format such as ``0a`` instead.

    Examples:
        >>> MiniColumn(negative_color="#c71e1d").negative_color
        '#c71e1d'
    """

    _own_keys: ClassVar[dict[str, str]] = _MINI_COLUMN_KEYS

    #: The kind of mini chart, which tells the two apart in plain dictionaries
    type: Literal["columns"] = Field(default="columns", description="columns")

    #: The color of the columns for numbers below zero
    negative_color: ColorValue | None = Field(
        default=None, description="The color of the columns for numbers below zero"
    )

    @field_validator("negative_color", mode="before")
    @classmethod
    def _false_is_no_negative_color(cls, value: object) -> object:
        """Read ``False``, the old way of saying "no color", as ``None``.

        Args:
            value: The color as given.

        Returns:
            The color.

        Examples:
            >>> MiniColumn(negative_color=False).negative_color is None
            True
        """
        return None if value is False else value

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved mini column chart.

        Args:
            data: The column's ``sparkline`` dictionary.

        Returns:
            The values to build a :class:`MiniColumn` from.

        Examples:
            >>> MiniColumn.deserialize_model({"colorNeg": 0})["negative_color"]
            0
        """
        return {
            **super().deserialize_model(data),
            "negative_color": _read_color(SettingsReader(data), "colorNeg"),
        }


def _mini_kind(data: JsonObject) -> type[MiniLine] | type[MiniColumn]:
    """Say which kind of mini chart saved settings describe.

    Old charts save no type, which Datawrapper draws as a line.

    Args:
        data: The column's ``sparkline`` dictionary.

    Returns:
        :class:`MiniColumn` for ``"columns"``, otherwise :class:`MiniLine`.

    Examples:
        >>> _mini_kind({}).__name__
        'MiniLine'
    """
    return MiniColumn if SettingsReader(data).get_str("type") == "columns" else MiniLine


def _read_mini_chart(entry: JsonObject) -> MiniLine | MiniColumn | None:
    """Read the mini chart of one saved column.

    Args:
        entry: The column's entry in ``columns``.

    Returns:
        The mini chart, or ``None`` when the column does not show one.

    Examples:
        >>> _read_mini_chart({"sparkline": {"enabled": False}}) is None
        True
    """
    saved = SettingsReader(entry).section("sparkline")
    if not saved.get_bool("enabled"):
        return None
    data = saved.as_dict()
    kind = _mini_kind(data)
    return kind.model_validate(kind.deserialize_model(data), context=_FROM_DATAWRAPPER)


def _mini_chart_mismatches(
    names: list[str], entries: JsonObject
) -> dict[str, tuple[str, dict[str, tuple[object, object]]]]:
    """Find mini chart columns whose settings Datawrapper will not use.

    Datawrapper joins neighboring mini chart columns into one chart with the
    first column's settings. A column hidden on both phones and wide screens is
    passed over, so it does not separate its neighbors.

    Args:
        names: The columns Datawrapper draws, in the order it draws them.
        entries: The ``columns`` settings.

    Returns:
        For each column that differs, the first column of its chart and, for
        each setting that differs, the first column's value and its own.

    Examples:
        >>> on = {"sparkline": {"enabled": True}}
        >>> tall = {"sparkline": {"enabled": True, "height": 40}}
        >>> _mini_chart_mismatches(["a", "b"], {"a": on, "b": tall})
        {'b': ('a', {'height': (20, 40.0)})}
    """
    found: dict[str, tuple[str, dict[str, tuple[object, object]]]] = {}
    first: tuple[str, dict[str, object]] | None = None
    for name in names:
        entry = SettingsReader(entries).section(name)
        if (
            entry.get_bool("showOnMobile") is False
            and entry.get_bool("showOnDesktop") is False
        ):
            continue
        chart = _read_mini_chart(entry.as_dict())
        if chart is None:
            first = None
            continue
        settings = chart._drawn()
        if first is None:
            first = (name, settings)
            continue
        differing = {
            setting: (value, settings[setting])
            for setting, value in first[1].items()
            if setting in settings and settings[setting] != value
        }
        if differing:
            found[name] = (first[0], differing)
    return found


def _write_settings(
    section: JsonObject,
    values: dict[str, JsonValue],
    before: dict[str, JsonValue],
    defaults: JsonObject,
    *,
    complete: bool,
) -> None:
    """Write the settings of a heatmap or legend, keeping what is not modelled.

    A setting that changed is written, and one that was cleared is written as
    Datawrapper's default, because Datawrapper keeps what a save leaves out.
    When anything changed, or ``complete`` is true, every setting that is
    missing is filled in too.

    Args:
        section: The chart's saved dictionary. It is changed in place.
        values: The settings the model holds now, ``None`` when not set.
        before: The settings the model reads from what is saved.
        defaults: Datawrapper's default for every setting.
        complete: Whether to fill in missing settings even with no change.

    Returns:
        None.

    Examples:
        >>> section = {"size": 200}
        >>> _write_settings(
        ...     section,
        ...     {"size": None},
        ...     {"size": 200},
        ...     {"size": 170},
        ...     complete=False,
        ... )
        >>> section
        {'size': 170}
    """
    changed = False
    for key, value in values.items():
        if value != before[key]:
            changed = True
            section[key] = deepcopy(defaults[key]) if value is None else value
    if changed or complete:
        for key, default in defaults.items():
            section.setdefault(key, deepcopy(default))


def _differs(
    new: SettingsReader,
    old: SettingsReader,
    defaults: JsonObject,
    keys: tuple[str, ...] | None = None,
) -> bool:
    """Say whether settings differ, counting a missing one as its default.

    Args:
        new: The settings about to be sent.
        old: The settings Datawrapper holds.
        defaults: Datawrapper's default for every setting.
        keys: The settings to compare. All those with a default, and
            ``enabled``, when not given.

    Returns:
        ``True`` when one of them differs.

    Examples:
        >>> new, old = SettingsReader({"size": 170}), SettingsReader({})
        >>> _differs(new, old, {"size": 170})
        False
    """
    sent, saved = new.as_dict(), old.as_dict()
    return any(
        sent.get(key, defaults.get(key)) != saved.get(key, defaults.get(key))
        for key in keys or (*defaults, "enabled")
    )


def _step_count(heatmap: SettingsReader) -> int | None:
    """Count the steps Datawrapper draws for a stepped heatmap, at the most.

    This follows Datawrapper's drawing code. ``quantiles`` can add a step for
    each end of the range that is set. ``natural`` can draw fewer when the data
    has few different numbers, which is not counted here.

    Args:
        heatmap: The ``heatmap`` settings about to be sent.

    Returns:
        The number of steps, or ``None`` when it cannot be told: ``pretty``
        picks it from the data, and custom boundaries may be missing.

    Examples:
        >>> _step_count(SettingsReader({"stops": "quantiles", "stopCount": 4}))
        4
    """
    # 14 is what the drawing code uses when no number of steps is saved.
    count = int(_read_number(heatmap, "stopCount") or 14)
    stops = heatmap.get_str("stops") or "equidistant"
    if stops == "pretty":
        return None
    if stops == "custom":
        boundaries = (heatmap.get_list("customStops") or [])[1:count]
        return len(boundaries) + 1 if boundaries else None
    if stops == "quantiles":
        return count + sum(
            _read_number(heatmap, key) is not None for key in ("rangeMin", "rangeMax")
        )
    return count


class TableColorStop(BaseModel):
    """One color of a heatmap and where it sits on the scale.

    ``position`` runs from 0, the low end of the scale, to 1, the high end.

    Examples:
        >>> TableColorStop(color="#c71e1d", position=0.5).position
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
        """Refuse a palette number, which a heatmap draws as black.

        Args:
            value: The color as given.
            info: What pydantic knows about the check.

        Returns:
            The color.

        Raises:
            ValueError: If the user gives a number.

        Examples:
            >>> TableColorStop(color="#000000", position=0.0).color
            '#000000'
        """
        # False is not a color a heatmap takes, so it is left to fail.
        return value if value is False else _text_color(value, info)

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
            >>> TableColorStop(color="#000000", position=1.0).position
            1.0
        """
        if not 0 <= value <= 1 and not _is_saved(info):
            raise ValueError(f"position runs from 0 to 1. Got {value!r}.")
        return value


def _read_color_stops(reader: SettingsReader) -> list[TableColorStop] | None:
    """Read the saved colors of a heatmap.

    Args:
        reader: The heatmap settings.

    Returns:
        The colors, or ``None`` when there are none or one cannot be read.

    Examples:
        >>> reader = SettingsReader({"colors": [{"color": "#000000", "position": 0}]})
        >>> _read_color_stops(reader)[0].color
        '#000000'
    """
    stops = []
    for item in reader.get_list("colors") or []:
        stop = SettingsReader(item if isinstance(item, dict) else {})
        color, position = _read_color(stop, "color"), _read_number(stop, "position")
        if color is None or position is None:
            return None
        stops.append(
            TableColorStop.model_validate(
                {"color": color, "position": position}, context=_FROM_DATAWRAPPER
            )
        )
    return stops or None


def _read_boundaries(reader: SettingsReader) -> list[float] | None:
    """Read the saved class boundaries of a stepped heatmap.

    Datawrapper saves them after an empty first item, followed by blanks. Only
    the first ``stopCount - 1`` are used.

    Args:
        reader: The heatmap settings.

    Returns:
        The boundaries, or ``None`` when the heatmap does not use its own or one
        cannot be read.

    Examples:
        >>> _read_boundaries(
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
        number = _read_number(SettingsReader({"value": item}), "value")
        if number is None:
            return None
        boundaries.append(number)
    return boundaries or None


class TableHeatmap(BaseModel):
    """The colors of a table's heatmap.

    Turn the heatmap on for a column with ``TableColumn(heatmap=True)``. A table
    has one color scale, shared by every column that uses it. Only number columns
    are colored.

    Every setting is optional. One that is left as ``None`` draws as
    Datawrapper's default: a smooth, evenly spread scale in the editor's
    green to blue colors, over the lowest to the highest number.

    ``colors`` is a list of colors, such as ``#c71e1d``, spread evenly from low to
    high, or a list of :class:`TableColorStop` to place each one. Palette numbers
    draw as black, so they cannot be given. ``mode`` is ``continuous`` (smooth,
    the default) or ``discrete`` (steps). ``interpolation`` and ``range_center``
    work on smooth scales. ``stops``, ``stop_count`` and ``custom_stops`` work on
    stepped ones. ``custom_stops`` are the boundaries between the steps, so four
    boundaries make five steps; ``range_min`` and ``range_max`` do nothing with
    them. With ``stops="pretty"``, ``stop_count`` is only a target. With a number
    divisor format, give boundaries and range numbers in the units shown. Change
    colors by assigning the whole list.

    Some settings only work with another, so giving them fills it in, unless you
    give that one yourself: ``custom_stops`` sets ``mode``, ``stops`` and
    ``stop_count``, ``stops`` and ``stop_count`` set ``mode`` to ``discrete``,
    ``interpolation`` sets it to ``continuous``, and ``value_tooltips`` turns on
    ``hide_values``.

    Examples:
        >>> TableHeatmap(custom_stops=[1, 4]).stop_count
        3
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The colors of the scale
    colors: list[str | TableColorStop] | None = Field(
        default=None,
        description=(
            "The colors of the scale: a list of colors spread evenly from low to "
            "high, or a list of colors with their positions from 0 to 1"
        ),
    )

    #: Whether the colors blend smoothly or change in steps
    mode: HeatmapMode | None = Field(
        default=None, description="continuous (smooth) or discrete (steps)"
    )

    #: How a smooth scale spreads its colors over the numbers
    interpolation: HeatmapInterpolation | None = Field(
        default=None, description="How a smooth scale spreads its colors"
    )

    #: How a stepped scale picks its class boundaries
    stops: HeatmapStops | None = Field(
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

    #: Whether to hide the numbers and show only the colors
    hide_values: bool | None = Field(
        default=None, description="Whether to hide the numbers in heatmap cells"
    )

    #: Whether a hidden number shows when a reader points at its cell
    value_tooltips: bool | None = Field(
        default=None,
        description="Whether a hidden number shows when a reader points at its cell",
    )

    @field_validator("colors")
    @classmethod
    def _colors_make_a_scale(
        cls, value: list[str | TableColorStop] | None, info: ValidationInfo
    ) -> list[str | TableColorStop] | None:
        """Check the colors, and give plain ones their places on the scale.

        Args:
            value: The colors.
            info: What pydantic knows about the check.

        Returns:
            The colors, each a :class:`TableColorStop`.

        Raises:
            ValueError: If the user gives fewer than two colors, mixes plain
                colors with placed ones or gives a palette number.

        Examples:
            >>> heatmap = TableHeatmap(colors=["#ffffff", "#000000"])
            >>> [stop.position for stop in heatmap.colors]
            [0.0, 1.0]
        """
        if value is None or _is_saved(info):
            return value
        if len(value) < 2:
            raise ValueError("colors needs at least two colors.")
        if len({isinstance(color, TableColorStop) for color in value}) > 1:
            raise ValueError(
                "colors is a list of colors or a list of TableColorStop, not a mix."
            )
        last = len(value) - 1
        return [
            color
            if isinstance(color, TableColorStop)
            else TableColorStop(color=color, position=index / last)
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
            >>> TableHeatmap(custom_stops=[1, 2.5]).custom_stops
            [1.0, 2.5]
        """
        if value is None or _is_saved(info):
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
            data: The values the heatmap is built from.

        Returns:
            The values, with the needed settings added.

        Examples:
            >>> TableHeatmap(value_tooltips=True).hide_values
            True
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
        if data.get("value_tooltips"):
            added["hide_values"] = True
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
            >>> heatmap = TableHeatmap()
            >>> heatmap.custom_stops = [10]
            >>> heatmap.mode, heatmap.stops, heatmap.stop_count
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
        elif name == "value_tooltips" and value:
            super().__setattr__("hide_values", True)

    def _saved_values(self) -> dict[str, JsonValue]:
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Raises:
            ValueError: If a plain color was put into ``colors`` after it was
                assigned.

        Examples:
            >>> values = TableHeatmap(range_max=50.0)._saved_values()
            >>> values["rangeMax"], values["mode"]
            ('50', None)
        """
        colors: list[JsonValue] | None = None
        if self.colors is not None:
            colors = []
            for stop in self.colors:
                # Only a color added or replaced inside the list gets here.
                if not isinstance(stop, TableColorStop):
                    raise ValueError(
                        f"heatmap colors holds {stop!r}, which has no place on the "
                        "scale. Do not add or replace single colors; assign the "
                        'whole list, such as heatmap.colors = ["#ffffff", "#000000"].'
                    )
                colors.append({"color": stop.color, "position": stop.position})
        ranges = {
            key: None if value is None else str(_whole(value))
            for key, value in (
                ("rangeMin", self.range_min),
                ("rangeMax", self.range_max),
                ("rangeCenter", self.range_center),
            )
        }
        boundaries: list[JsonValue] | None = None
        if self.custom_stops is not None:
            boundaries = [None, *map(_whole, self.custom_stops), None]
        return {
            "colors": colors,
            "mode": self.mode,
            "interpolation": self.interpolation,
            "stops": self.stops,
            "stopCount": self.stop_count,
            "customStops": boundaries,
            **ranges,
            "hideValues": self.hide_values,
            "valueTooltips": self.value_tooltips,
        }

    @staticmethod
    def _defaults() -> JsonObject:
        """Give what a complete heatmap holds when nothing is set.

        Returns:
            Datawrapper's defaults, with the editor's colors.

        Examples:
            >>> TableHeatmap._defaults()["mode"]
            'continuous'
        """
        last = len(_HEATMAP_COLORS) - 1
        return {
            "colors": [
                {"color": color, "position": index / last}
                for index, color in enumerate(_HEATMAP_COLORS)
            ],
            "mode": "continuous",
            "interpolation": "equidistant",
            "stops": "equidistant",
            "stopCount": 5,
            "customStops": [],
            "rangeMin": "",
            "rangeMax": "",
            "rangeCenter": "",
            "hideValues": False,
            "valueTooltips": False,
        }

    def write(
        self, section: JsonObject, *, complete: bool, keep_unset: bool = False
    ) -> None:
        """Write the heatmap into the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. When anything
        changed, or ``complete`` is true, the heatmap is written in full,
        because a column with a heatmap draws nothing without its settings.

        Args:
            section: The chart's saved ``heatmap`` dictionary. It is changed in
                place.
            complete: Whether to fill in missing settings even with no change,
                as when a column has just started to use the heatmap.
            keep_unset: Whether a setting that is ``None`` stays as saved, for a
                heatmap that was not read from ``section``.

        Returns:
            None.

        Raises:
            ValueError: If new class boundaries do not match ``stop_count``, or
                ``stops="custom"`` has no boundaries.

        Examples:
            >>> section = {}
            >>> TableHeatmap(hide_values=True).write(section, complete=False)
            >>> section["hideValues"], len(section["colors"])
            (True, 7)
        """
        saved = self.deserialize_model(section)
        before = TableHeatmap.model_validate(saved, context=_FROM_DATAWRAPPER)
        values, old = self._saved_values(), before._saved_values()
        if keep_unset:
            values = {k: old[k] if v is None else v for k, v in values.items()}
        if self.stops == "custom" and any(
            values[key] != old[key] for key in ("stops", "stopCount", "customStops")
        ):
            if self.custom_stops is None:
                raise ValueError('heatmap stops="custom" needs custom_stops.')
            if self.stop_count != len(self.custom_stops) + 1:
                raise ValueError(
                    f"heatmap has {len(self.custom_stops)} custom_stops, which make "
                    f"{len(self.custom_stops) + 1} steps, not stop_count="
                    f"{self.stop_count}."
                )
        _write_settings(section, values, old, self._defaults(), complete=complete)
        # An empty list of colors draws in gray.
        if (complete or values != old) and not section.get("colors"):
            section["colors"] = self._defaults()["colors"]

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved heatmap.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a chart fills nothing in.

        Args:
            data: The ``heatmap`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`TableHeatmap` from.

        Examples:
            >>> read = TableHeatmap.deserialize_model({"rangeMin": "", "rangeMax": "5"})
            >>> read["range_min"], read["range_max"]
            (None, 5.0)
        """
        heatmap = SettingsReader(data)
        count = heatmap.get_int("stopCount")
        return {
            "colors": _read_color_stops(heatmap),
            "mode": _read_choice(heatmap, "mode", get_args(HeatmapMode)),
            "interpolation": _read_choice(
                heatmap, "interpolation", get_args(HeatmapInterpolation)
            ),
            "stops": _read_choice(heatmap, "stops", get_args(HeatmapStops)),
            "stop_count": count if count is not None and count >= 2 else None,
            "custom_stops": _read_boundaries(heatmap),
            "range_min": _read_number(heatmap, "rangeMin"),
            "range_max": _read_number(heatmap, "rangeMax"),
            "range_center": _read_number(heatmap, "rangeCenter"),
            "hide_values": heatmap.get_bool("hideValues"),
            "value_tooltips": heatmap.get_bool("valueTooltips"),
        }


class TableLegend(BaseModel):
    """The color legend of a table's heatmap.

    Give one to ``TableChart(legend=...)`` to show it. It only shows when a
    column uses the heatmap.

    Every setting is optional. One that is left as ``None`` draws as
    Datawrapper's default: above the table, 170 pixels wide, labelled with
    numbers and with no title.

    On a smooth scale, custom labels are ``label_min``, ``label_max`` and, when
    the heatmap has a ``range_center``, ``label_center``. One you do not give
    reads ``low``, ``medium`` or ``high``. On a stepped scale they are
    ``custom_labels``, one for each step, and ``hide_items`` leaves steps out,
    counting from 0. With too few, Datawrapper draws no table rows, so saving
    raises. ``ruler`` labels are for stepped scales.

    Giving ``title`` turns on ``show_title``, and giving any custom label sets
    ``labels`` to ``custom``, unless you give those yourself.

    Examples:
        >>> TableLegend(title="Percent").show_title
        True
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: Where the legend sits
    position: LegendPosition | None = Field(default=None, description="above or below")

    #: The width of the legend in pixels
    size: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
        description="The width of the legend in pixels",
    )

    #: How the legend is labelled
    labels: LegendLabels | None = Field(
        default=None, description="ranges, ruler or custom"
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
            >>> TableLegend(label_max="More").labels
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
            >>> legend = TableLegend()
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
        """Give each setting in the form Datawrapper saves it in.

        Returns:
            Datawrapper's name for each setting and its value, ``None`` when the
            setting is not set.

        Examples:
            >>> TableLegend(hide_items=[0])._saved_values()["hideItems"]
            [0]
        """
        return {
            "position": self.position,
            "size": None if self.size is None else _whole(self.size),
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

    @staticmethod
    def _defaults() -> JsonObject:
        """Give what a complete legend holds when nothing is set.

        Returns:
            Datawrapper's defaults.

        Examples:
            >>> TableLegend._defaults()["size"]
            170
        """
        return {
            "position": "above",
            "size": 170,
            "labels": "ranges",
            "customLabels": [],
            "labelMin": "low",
            "labelCenter": "medium",
            "labelMax": "high",
            "title": "",
            "titleEnabled": False,
            "reverse": False,
            "labelFormat": "",
            "hideItems": [],
        }

    def write(self, section: JsonObject, *, complete: bool = False) -> None:
        """Turn the legend on in the saved settings, keeping what is not modelled.

        A setting that was not changed stays as it was saved. When the legend was
        off or anything changed, it is written in full, because Datawrapper does
        not draw a legend with settings missing.

        Args:
            section: The chart's saved ``legend`` dictionary. It is changed in
                place.
            complete: Whether to fill in missing settings even with no change.

        Returns:
            None.

        Examples:
            >>> section = {}
            >>> TableLegend().write(section)
            >>> section["enabled"], section["customLabels"], section["size"]
            (True, [], 170)
        """
        is_new = section.get("enabled") is not True
        before = TableLegend.model_validate(
            self.deserialize_model(section), context=_FROM_DATAWRAPPER
        )
        values, old = self._saved_values(), before._saved_values()
        complete = complete or is_new
        _write_settings(section, values, old, self._defaults(), complete=complete)
        position = section.get("position")
        if (complete or values != old) and isinstance(position, str):
            section["position"] = _OLD_POSITIONS.get(position, position)
        section["enabled"] = True

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved legend.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read. Old charts call the positions ``mt`` and ``mb``. Whether the
        legend is on is not read here.

        Args:
            data: The ``legend`` dictionary as Datawrapper saves it.

        Returns:
            The values to build a :class:`TableLegend` from.

        Examples:
            >>> TableLegend.deserialize_model({"position": "mb"})["position"]
            'below'
        """
        legend = SettingsReader(data)
        position = legend.get_str("position")
        if position is not None:
            position = _OLD_POSITIONS.get(position, position)
        texts = legend.get_list("customLabels")
        saved_hidden = legend.get_list("hideItems")
        hidden = [
            int(str(item)) for item in saved_hidden or [] if str(item).isdecimal()
        ]
        return {
            "position": position if position in get_args(LegendPosition) else None,
            "size": _read_size(legend, "size"),
            "labels": _read_choice(legend, "labels", get_args(LegendLabels)),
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


class TableColumn(BaseModel):
    """The settings of one column of a table.

    Every setting but ``column`` is optional. One that is left as ``None`` is
    not saved, so Datawrapper's own default applies.

    ``width = None`` also clears ``fixed_width``, so the column goes back to an
    automatic width.

    Some settings only work when a switch is on, so giving them turns the switch
    on, unless you give the switch yourself: ``width`` turns on ``fixed_width``,
    ``flag_style`` turns on ``replace_flags``, and ``color_by``,
    ``background_colors`` and ``text_colors`` turn on ``use_category_colors``.
    Colors with no ``color_by`` follow the column's own values.

    Examples:
        >>> TableColumn(column="Country", width=0.25).serialize_model()
        {'width': 0.25, 'fixedWidth': True}
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The name of the column in the data
    column: str = Field(description="The name of the column in the data")

    #: How the text in the column looks
    style: TableTextStyle = Field(
        default_factory=TableTextStyle, description="How the text in the column looks"
    )

    #: Where the text sits, left to right
    alignment: Alignment | None = Field(
        default=None, description="auto, left, center or right"
    )

    #: Where the text sits, top to bottom
    alignment_vertical: VerticalAlignment | None = Field(
        default=None, description="top, middle or bottom"
    )

    #: The number or date format of the column
    format: str | None = Field(
        default=None,
        description="The number or date format of the column, such as 0.0",
    )

    #: The column's share of the table's width
    width: float | None = Field(
        default=None,
        description="The column's share of the table's width: 0.25 is a quarter",
    )

    #: Whether the column has the width given by ``width``
    fixed_width: bool | None = Field(
        default=None, description="Whether the column has the width given by width"
    )

    #: The narrowest the column can be, in pixels, when its width is fixed
    min_width: float | None = Field(
        default=None,
        description=(
            "The narrowest the column can be, in pixels, when its width is fixed"
        ),
    )

    #: The width of the line left of the column
    border_left: BorderWidth | None = Field(
        default=None, description="The width of the line left of the column"
    )

    #: The color of the line left of the column
    border_left_color: ColorValue | None = Field(
        default=None, description="The color of the line left of the column"
    )

    #: Whether phones show the column
    show_on_mobile: bool | None = Field(
        default=None, description="Whether phones show the column"
    )

    #: Whether wide screens show the column
    show_on_desktop: bool | None = Field(
        default=None, description="Whether wide screens show the column"
    )

    #: Whether readers can sort the table by this column
    sortable: bool | None = Field(
        default=None, description="Whether readers can sort the table by this column"
    )

    #: Whether to draw country codes such as ``:de:`` as flags
    replace_flags: bool | None = Field(
        default=None, description="Whether to draw country codes such as :de: as flags"
    )

    #: The shape of the flags
    flag_style: FlagStyle | None = Field(
        default=None, description="The shape of the flags: 1x1, 4x3 or circle"
    )

    #: Whether to color cells by category
    use_category_colors: bool | None = Field(
        default=None, description="Whether to color cells by category"
    )

    #: The column whose values choose each cell's color
    color_by: str | None = Field(
        default=None, description="The column whose values choose each cell's color"
    )

    #: The color behind the text for each category
    background_colors: dict[str, ColorValue] | None = Field(
        default=None, description="The color behind the text for each category"
    )

    #: The text color for each category
    text_colors: dict[str, ColorValue] | None = Field(
        default=None, description="The text color for each category"
    )

    #: Whether the column's cells are colored by the table's heatmap
    heatmap: bool | None = Field(
        default=None,
        description="Whether the column's cells are colored by the table's heatmap",
    )

    #: Bars in the column's cells
    bar: TableBar | None = Field(
        default=None,
        description="Bars in the column's cells. None shows plain numbers.",
    )

    #: The mini chart this column is part of
    mini_chart: MiniLine | MiniColumn | None = Field(
        default=None,
        description=(
            "The mini chart this column's numbers are part of. Neighboring mini "
            "chart columns become one chart with the first one's settings."
        ),
    )

    #: Whether the user gave ``use_category_colors``, which is then left alone
    _switch_assigned: bool = PrivateAttr(default=False)

    def model_post_init(self, context: object) -> None:
        """Remember a switch the user gave, so that it is left alone.

        A switch read from Datawrapper was not given by the user.

        Args:
            context: The check's context, which marks values from Datawrapper.

        Returns:
            None.

        Examples:
            >>> TableColumn(column="a", use_category_colors=False)._switch_assigned
            True
        """
        if context != _FROM_DATAWRAPPER and "use_category_colors" in (
            self.model_fields_set
        ):
            self._switch_assigned = True

    @field_validator("border_left_color", mode="before")
    @classmethod
    def _only_text_colors(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a palette number, and read ``False`` as no color.

        Args:
            value: The color as given.
            info: What pydantic knows about the check.

        Returns:
            The color.

        Raises:
            ValueError: If the user gives a number.

        Examples:
            >>> TableColumn(column="a", border_left_color=False).border_left_color
        """
        return _text_color(value, info)

    @field_validator("width")
    @classmethod
    def _width_is_a_share(
        cls, value: float | None, info: ValidationInfo
    ) -> float | None:
        """Refuse a width that is not a share of the table.

        Args:
            value: The width.
            info: What pydantic knows about the check.

        Returns:
            The width.

        Raises:
            ValueError: If the user gives a width that is not above 0 and at
                most 1.

        Examples:
            >>> TableColumn(column="a", width=1.0).width
            1.0
        """
        if value is not None and not 0 < value <= 1 and not _is_saved(info):
            raise ValueError(
                "width is the column's share of the table's width, above 0 and at "
                f"most 1: 0.25 is a quarter. Got {value!r}."
            )
        return value

    @model_validator(mode="before")
    @classmethod
    def _turn_on_switches(cls, data: object) -> object:
        """Turn on the switches that the given settings need.

        A switch that is given, even as ``None``, is left as it is.

        Args:
            data: The values the column is built from.

        Returns:
            The values, with the switches added.

        Examples:
            >>> TableColumn(column="a", flag_style="circle").replace_flags
            True
        """
        if not isinstance(data, dict):
            return data
        added: InitData = {}
        if data.get("width") is not None:
            added["fixed_width"] = True
        if data.get("flag_style") is not None:
            added["replace_flags"] = True
        colored = bool(data.get("background_colors")) or bool(data.get("text_colors"))
        if colored or data.get("color_by") is not None:
            added["use_category_colors"] = True
        if colored:
            added["color_by"] = data.get("column")
        return {**added, **data}

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, turning on the switch it needs.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValidationError: If the value is not one the field takes.

        Examples:
            >>> column = TableColumn(column="a")
            >>> column.width = 0.5
            >>> column.fixed_width
            True
        """
        super().__setattr__(name, value)
        if name == "use_category_colors":
            self._switch_assigned = True
        if name == "width":
            super().__setattr__("fixed_width", None if value is None else True)
        if value is None:
            return
        if name == "flag_style":
            super().__setattr__("replace_flags", True)
        elif name == "color_by":
            super().__setattr__("use_category_colors", True)
        elif name in ("background_colors", "text_colors") and value:
            super().__setattr__("use_category_colors", True)
            if self.color_by is None:
                super().__setattr__("color_by", self.column)

    def serialize_model(self, saved: JsonObject | None = None) -> JsonObject:
        """Give the column's settings under Datawrapper's names.

        Args:
            saved: The settings Datawrapper already holds for this column. Keys
                this class has no field for are kept, and a setting that was not
                changed stays as it was saved. A setting that is now ``None`` is
                left out.

        Returns:
            The column's entry in ``columns``.

        Examples:
            >>> column = TableColumn(column="a", sortable=False)
            >>> column.serialize_model({"compactMode": True, "format": "0.0"})
            {'compactMode': True, 'sortable': False}
        """
        entry: JsonObject = deepcopy(saved) if saved else JsonObject()
        before = self.deserialize_model(self.column, entry)
        for name, key in _COLUMN_KEYS.items():
            _write_changed(entry, key, getattr(self, name), before[name])
        self._write_category_colors(entry, before, is_new=not saved)

        _write_style(entry, self.style)
        if self.heatmap != before["heatmap"]:
            switch = writable_section(entry, "heatmap")
            if self.heatmap is None:
                switch.pop("enabled", None)
                if not switch:
                    del entry["heatmap"]
            else:
                switch["enabled"] = self.heatmap
        if self.bar is not None:
            self.bar.write(entry, self.column)
        elif entry.get(_BAR_SWITCH) is True:
            for key in (_BAR_SWITCH, *_BAR_KEYS.values()):
                entry.pop(key, None)
        if self.mini_chart is not None:
            self.mini_chart.write(entry)
        elif SettingsReader(entry).section("sparkline").get_bool("enabled"):
            del entry["sparkline"]
        return entry

    def _write_category_colors(
        self, entry: JsonObject, before: InitData, is_new: bool
    ) -> None:
        """Add what category colors need in order to be drawn.

        A color map that was edited from empty to filled turns the switch on,
        unless the user set the switch. Colors with the switch on and no
        ``color_by`` follow the column's own values. A column that was not
        changed is left as it is.

        Args:
            entry: The column's entry being written. It is changed in place.
            before: The values read from what is saved.
            is_new: Whether Datawrapper holds nothing for this column.

        Returns:
            None.

        Examples:
            >>> column = TableColumn(column="a", background_colors={})
            >>> column.background_colors["x"] = "#000000"
            >>> column.serialize_model()["customColorBy"]
            'a'
        """
        filled = any(getattr(self, name) and not before[name] for name in _COLOR_MAPS)
        switch_given = self._switch_assigned or (
            is_new and "use_category_colors" in self.model_fields_set
        )
        changed = any(
            getattr(self, name) != before[name]
            for name in (*_COLOR_MAPS, "color_by", "use_category_colors")
        )
        _complete_category_colors(
            entry,
            self.column,
            "customColor",
            "customColorBy",
            switch_on=filled and not switch_given,
            name_column=changed
            and self.color_by is None
            and bool(self.background_colors or self.text_colors),
        )

    def _take_on_category_colors(self, entry: JsonObject) -> None:
        """Match the category color settings to the ones just saved.

        Saving can turn the switch on and name the column to follow. The next
        save would undo that if this column did not say the same. A switch set
        here does not count as one the user gave.

        Args:
            entry: The column's entry as it was sent.

        Returns:
            None.

        Examples:
            >>> column = TableColumn(column="a")
            >>> column._take_on_category_colors(
            ...     {"customColor": True, "customColorBy": "a"}
            ... )
            >>> column.use_category_colors, column.color_by
            (True, 'a')
        """
        sent = SettingsReader(entry)
        for name, value in (
            ("use_category_colors", sent.get_bool("customColor")),
            ("color_by", sent.get_str("customColorBy")),
        ):
            if value is not None and value != getattr(self, name):
                # Not self.__setattr__, which would mark the switch as given.
                super().__setattr__(name, value)
        if self.bar is not None:
            self.bar._take_on_category_colors(entry)

    @classmethod
    def deserialize_model(cls, column: str, data: JsonObject) -> InitData:
        """Read the saved settings of one column.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a chart turns no switches on.

        Args:
            column: The name of the column.
            data: The column's entry in ``columns``.

        Returns:
            The values to build a :class:`TableColumn` from.

        Examples:
            >>> read = TableColumn.deserialize_model("a", {"width": 0.3})
            >>> read["width"], read["fixed_width"]
            (0.3, None)
        """
        entry = SettingsReader(data)
        style = entry.section("style").as_dict()
        return {
            "column": column,
            "style": TableTextStyle.model_validate(
                TableTextStyle.deserialize_model(style), context=_FROM_DATAWRAPPER
            ),
            "alignment": _read_choice(entry, "alignment", get_args(Alignment)),
            "alignment_vertical": _read_choice(
                entry, "alignmentVertical", get_args(VerticalAlignment)
            ),
            "format": entry.get_str("format"),
            "width": entry.get_float("width"),
            "fixed_width": entry.get_bool("fixedWidth"),
            "min_width": entry.get_float("minWidth"),
            "border_left": _read_border(entry, "borderLeft"),
            "border_left_color": _read_color(entry, "borderLeftColor"),
            "show_on_mobile": entry.get_bool("showOnMobile"),
            "show_on_desktop": entry.get_bool("showOnDesktop"),
            "sortable": entry.get_bool("sortable"),
            "replace_flags": entry.get_bool("replaceFlags"),
            "flag_style": _read_choice(entry, "flagStyle", get_args(FlagStyle)),
            "use_category_colors": entry.get_bool("customColor"),
            "color_by": entry.get_str("customColorBy"),
            "background_colors": _read_color_map(entry, "customColorBackground"),
            "text_colors": _read_color_map(entry, "customColorText"),
            "heatmap": entry.section("heatmap").get_bool("enabled"),
            "bar": TableBar.model_validate(
                TableBar.deserialize_model(data), context=_FROM_DATAWRAPPER
            )
            if entry.get_bool(_BAR_SWITCH)
            else None,
            "mini_chart": _read_mini_chart(data),
        }


class TableRow(BaseModel):
    """The settings of one row of a table.

    ``row`` is the row's position in the data, counting from 0, however the table
    is sorted. With ``first_row_is_header``, row 0 is that header row.

    Every other setting is optional. One that is left as ``None`` is not saved,
    so Datawrapper's own default applies.
    Colors are text, such as ``#c71e1d``. A palette number saved on a chart is
    kept, but cannot be given here.

    Some settings only work together with another, so giving them fills it in,
    unless you give that one yourself: ``format`` turns on ``override_format``,
    ``move_to`` turns on ``move_row``, and ``border_top`` and ``border_bottom``
    set their color to ``#333333``. Setting ``format`` or ``move_to`` to
    ``None`` also clears ``override_format`` or ``move_row``.

    Examples:
        >>> TableRow(row=0, border_top="1px").serialize_model()
        {'borderTop': '1px', 'borderTopColor': '#333333'}
    """

    model_config = ConfigDict(
        strict=True, validate_assignment=True, validate_default=True, extra="forbid"
    )

    #: The position of the row in the data, counting from 0
    row: int = Field(ge=0, description="The row's position in the data, from 0")

    #: How the text in the row looks
    style: TableTextStyle = Field(
        default_factory=TableTextStyle, description="How the text in the row looks"
    )

    #: The width of the line above the row
    border_top: BorderWidth | None = Field(
        default=None, description="The width of the line above the row"
    )

    #: The color of the line above the row
    border_top_color: ColorValue | None = Field(
        default=None, description="The color of the line above the row"
    )

    #: The width of the line below the row
    border_bottom: BorderWidth | None = Field(
        default=None, description="The width of the line below the row"
    )

    #: The color of the line below the row
    border_bottom_color: ColorValue | None = Field(
        default=None, description="The color of the line below the row"
    )

    #: The number format of the row, used in place of each column's own
    format: str | None = Field(
        default=None,
        description="The number format of the row, used in place of each column's",
    )

    #: Whether the row uses ``format``
    override_format: bool | None = Field(
        default=None, description="Whether the row uses its own number format"
    )

    #: Whether the row is shown on every page of the table
    sticky: bool | None = Field(
        default=None, description="Whether the row is shown on every page of the table"
    )

    #: Whether to move the row out of its sorted place
    move_row: bool | None = Field(
        default=None, description="Whether to move the row out of its sorted place"
    )

    #: Where a moved row goes
    move_to: RowPosition | None = Field(
        default=None, description="Where a moved row goes: top or bottom"
    )

    @field_validator("row", mode="before")
    @classmethod
    def _read_whole_number(cls, value: object) -> object:
        """Accept any kind of whole number, such as NumPy's, as the row.

        Args:
            value: The row as given.

        Returns:
            The row as an ``int``. Booleans and other values are returned as
            given, so the field's own check refuses them.

        Examples:
            >>> import numpy as np
            >>> TableRow(row=np.int64(3)).row
            3
        """
        if pd.api.types.is_bool(value) or not isinstance(value, SupportsIndex):
            return value
        return operator.index(value)

    @field_validator("border_top_color", "border_bottom_color", mode="before")
    @classmethod
    def _only_text_colors(cls, value: object, info: ValidationInfo) -> object:
        """Refuse a palette number, and read ``False`` as no color.

        Args:
            value: The color as given.
            info: What pydantic knows about the check.

        Returns:
            The color.

        Raises:
            ValueError: If the user gives a number.

        Examples:
            >>> TableRow(row=0, border_top_color=False).border_top_color
        """
        return _text_color(value, info)

    @model_validator(mode="before")
    @classmethod
    def _fill_in_partners(cls, data: object) -> object:
        """Fill in the settings that the given ones need.

        A setting that is given, even as ``None``, is left as it is.

        Args:
            data: The values the row is built from.

        Returns:
            The values, with the needed settings added.

        Examples:
            >>> TableRow(row=0, move_to="bottom").move_row
            True
        """
        if not isinstance(data, dict):
            return data
        added: InitData = {}
        if data.get("format") is not None:
            added["override_format"] = True
        if data.get("move_to") is not None:
            added["move_row"] = True
        for border in ("border_top", "border_bottom"):
            if data.get(border) not in (None, "none"):
                added[f"{border}_color"] = _ROW_BORDER_COLOR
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
            >>> row = TableRow(row=0)
            >>> row.format = "0%"
            >>> row.override_format
            True
        """
        super().__setattr__(name, value)
        if name == "format":
            super().__setattr__("override_format", None if value is None else True)
        elif name == "move_to":
            super().__setattr__("move_row", None if value is None else True)
        elif value is None:
            return
        elif (
            name in ("border_top", "border_bottom")
            and value != "none"
            and getattr(self, f"{name}_color") is None
        ):
            super().__setattr__(f"{name}_color", _ROW_BORDER_COLOR)

    def serialize_model(self, saved: JsonObject | None = None) -> JsonObject:
        """Give the row's settings under Datawrapper's names.

        Args:
            saved: The settings Datawrapper already holds for this row. Keys this
                class has no field for are kept, and a setting that was not
                changed stays as it was saved. A setting that is now ``None`` is
                left out.

        Returns:
            The row's entry in ``rows``.

        Examples:
            >>> TableRow(row=0, sticky=True).serialize_model({"stickTo": "top"})
            {'stickTo': 'top', 'sticky': True}
        """
        entry: JsonObject = deepcopy(saved) if saved else JsonObject()
        before = self.deserialize_model(self.row, entry)
        for name, key in _ROW_KEYS.items():
            _write_changed(entry, key, getattr(self, name), before[name])
        _write_style(entry, self.style)
        return entry

    @classmethod
    def deserialize_model(cls, row: int, data: JsonObject) -> InitData:
        """Read the saved settings of one row.

        Every setting is in the answer, as ``None`` when it is missing or cannot
        be read, so that loading a chart fills nothing in.

        Args:
            row: The position of the row in the data.
            data: The row's entry in ``rows``.

        Returns:
            The values to build a :class:`TableRow` from.

        Examples:
            >>> read = TableRow.deserialize_model(3, {"format": "0%"})
            >>> read["format"], read["override_format"]
            ('0%', None)
        """
        entry = SettingsReader(data)
        style = entry.section("style").as_dict()
        return {
            "row": row,
            "style": TableTextStyle.model_validate(
                TableTextStyle.deserialize_model(style), context=_FROM_DATAWRAPPER
            ),
            "border_top": _read_border(entry, "borderTop"),
            "border_top_color": _read_color(entry, "borderTopColor"),
            "border_bottom": _read_border(entry, "borderBottom"),
            "border_bottom_color": _read_color(entry, "borderBottomColor"),
            "format": entry.get_str("format"),
            "override_format": entry.get_bool("overrideFormat"),
            "sticky": entry.get_bool("sticky"),
            "move_row": entry.get_bool("moveRow"),
            "move_to": _read_choice(entry, "moveTo", get_args(RowPosition)),
        }


class TableChart(BaseChart):
    """A table: the rows of your data, which readers can search, sort and page through.

    Color number columns with ``TableColumn(heatmap=True)``, choose the colors
    with ``heatmap`` and add a ``legend``. Datawrapper's table has no
    annotations.

    Examples:
        >>> chart = TableChart(title="Museum visitors", sort_by="Visitors")
        >>> chart.chart_type, chart.sort_table
        ('tables', True)
    """

    #: Tables size their own height from their rows
    sizes_own_height: ClassVar[bool] = True

    #: A row's position matters in a table, so every row and cell is kept
    data_reader: ClassVar[ChartDataReader] = ChartDataReader(exact=True)

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        validate_assignment=True,
        validate_default=True,
        use_enum_values=True,
        json_schema_extra={
            "examples": [
                {
                    "chart-type": "tables",
                    "title": "The most visited museums",
                    "source_name": "Example data",
                    "sort_by": "Visitors",
                    "searchable": True,
                    "columns": [
                        {"column": "Visitors", "format": "0.0", "heatmap": True}
                    ],
                    "legend": {"title": "Millions"},
                    "data": [
                        {"Museum": "Louvre", "Visitors": 8.9},
                        {"Museum": "Vatican Museums", "Visitors": 6.8},
                    ],
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["tables"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="tables",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Pages
    #

    #: Whether to split a long table into pages
    pagination: bool = Field(
        default=True, description="Whether to split a long table into pages"
    )

    #: Where the page buttons sit
    pagination_position: PagePosition = Field(
        default="top", description="Where the page buttons sit: top, bottom or both"
    )

    #: How many rows each page holds
    per_page: int = Field(default=20, description="How many rows each page holds")

    #
    # Search and sorting
    #

    #: Whether to show a search box above the table
    searchable: bool = Field(
        default=False, description="Whether to show a search box above the table"
    )

    #: Whether readers can sort the table by clicking a column's name
    sort_table: bool = Field(
        default=False,
        description="Whether readers can sort the table by clicking a column's name",
    )

    #: The column the table is sorted by when it opens
    sort_by: str | None = Field(
        default=None,
        description=(
            "The column the table is sorted by when it opens. Setting it turns on "
            "sort_table, without which Datawrapper ignores it."
        ),
    )

    #: Whether the sorted column starts with its largest or its smallest value
    sort_direction: SortDirection = Field(
        default="desc",
        description="The order of the sorted column: asc (smallest first) or desc",
    )

    #: Whether to add a column that numbers the rows
    show_rank: bool = Field(
        default=False, description="Whether to add a column that numbers the rows"
    )

    #
    # Layout
    #

    #: Whether to shade every other row
    striped: bool = Field(default=False, description="Whether to shade every other row")

    #: Whether to fit more rows into less space
    compact_mode: bool = Field(
        default=False, description="Whether to fit more rows into less space"
    )

    #: Whether to show each row as a card on phones
    mobile_fallback: bool = Field(
        default=False, description="Whether to show each row as a card on phones"
    )

    #: Whether to read the text in cells as Markdown
    markdown: bool = Field(
        default=False, description="Whether to read the text in cells as Markdown"
    )

    #: Whether to join a text cell with the empty cells to its right
    merge_empty_cells: bool = Field(
        default=False,
        description="Whether to join a text cell with the empty cells to its right",
    )

    #: Whether the first column stays in view when the table scrolls sideways
    first_column_is_sticky: bool = Field(
        default=False,
        description=(
            "Whether the first column stays in view when the table scrolls sideways"
        ),
    )

    #
    # Columns
    #

    #: The settings of single columns
    columns: list[TableColumn] = Field(
        default_factory=list,
        description=(
            "The settings of single columns. Columns with no entry keep "
            "Datawrapper's defaults."
        ),
    )

    #
    # Rows
    #

    #: The settings of single rows
    rows: list[TableRow] = Field(
        default_factory=list,
        description=(
            "The settings of single rows, counted from 0 in the order of the data. "
            "Rows with no entry keep Datawrapper's defaults."
        ),
    )

    #
    # Heatmap
    #

    #: The colors of the columns that use the heatmap
    heatmap: TableHeatmap = Field(
        default_factory=TableHeatmap,
        description=(
            "The color scale shared by the columns that have heatmap turned on"
        ),
    )

    #: The heatmap's color legend
    legend: TableLegend | None = Field(
        default=None,
        description="The heatmap's color legend. None shows no legend.",
    )

    #
    # Header
    #

    #: Whether the first row of the data is a second header row
    first_row_is_header: bool = Field(
        default=False,
        description="Whether the first row of the data is a second header row",
    )

    #: Whether to show the row with the column names
    show_header: bool = Field(
        default=True, description="Whether to show the row with the column names"
    )

    #: The text style and borders of the header row
    header: TableHeader = Field(
        default_factory=TableHeader,
        description="The text style and borders of the header row",
    )

    @model_validator(mode="before")
    @classmethod
    def _sort_by_turns_on_sorting(cls, data: object) -> object:
        """Turn on ``sort_table`` for a chart built with ``sort_by``.

        A ``sort_table`` that is given is left as it is.

        Args:
            data: The values the chart is built from.

        Returns:
            The values, with ``sort_table`` added when ``sort_by`` needs it.

        Examples:
            >>> TableChart(sort_by="a", sort_table=False).sort_table
            False
        """
        if (
            isinstance(data, dict)
            and data.get("sort_by") is not None
            and "sort_table" not in data
        ):
            return {**data, "sort_table": True}
        return data

    #: Set when a save failed, so what Datawrapper holds is not known for sure
    _saved_is_unsure: bool = PrivateAttr(default=False)

    #: The column settings the chart was built with from Datawrapper, if any
    _loaded_columns: JsonObject = PrivateAttr(default_factory=JsonObject)

    #: The row settings the chart was built with from Datawrapper, if any
    _loaded_rows: JsonObject = PrivateAttr(default_factory=JsonObject)

    #: The chart ``raw_metadata`` was read from or saved to, if any
    _saved_chart_id: str | None = PrivateAttr(default=None)

    #: During an update, the settings read from a chart this object holds none of
    _target_settings: JsonObject | None = PrivateAttr(default=None)

    # pydantic accepts any field as a keyword, so the keywords are passed on as is.
    def __init__(self, **data: object) -> None:
        """Build a table, checking the columns and rows given against the data.

        A name or row number that matches the settings the chart was loaded with
        is not checked, so a chart read from Datawrapper always loads.

        Args:
            **data: The chart's fields.

        Returns:
            None.

        Raises:
            ValueError: If ``sort_by``, a column setting or its ``color_by``
                names a column that ``data`` does not have, a row setting is
                past the end of ``data``, or a column or row is listed twice.

        Examples:
            >>> TableChart(data=[{"a": 1}], sort_by="b")
            Traceback (most recent call last):
            ...
            ValueError: sort_by column 'b' is not in the data. Available columns: 'a'.
        """
        super().__init__(**data)
        self._loaded_columns = deepcopy(self._saved_columns() or JsonObject())
        self._loaded_rows = deepcopy(self._saved_rows() or JsonObject())
        saved = SettingsReader(self.raw_metadata).section("visualize")
        if self.sort_by != saved.get_str("sortBy"):
            self._check_sort_column(self.sort_by, self.data)
        self._check_columns(self.columns, self.data)
        self._check_rows(self.rows, self.data)

    def _saved_columns(self) -> JsonObject | None:
        """Give the column settings Datawrapper holds, as far as this chart knows.

        Returns:
            The saved ``columns`` dictionary, or ``None`` when there is none.

        Examples:
            >>> TableChart()._saved_columns() is None
            True
        """
        saved = SettingsReader(self.raw_metadata).section("visualize")
        return saved.get_dict("columns")

    def _data_settings(self) -> Transform:
        """Give the chart's data settings as a model.

        Returns:
            The ``transformations`` of the chart.

        Examples:
            >>> TableChart(
            ...     transformations={"transpose": True}
            ... )._data_settings().transpose
            True
        """
        if isinstance(self.transformations, Transform):
            return self.transformations
        return Transform.model_validate(self.transformations)

    def _computed_names(self) -> list[str]:
        """Give the names of the columns Datawrapper computes.

        Older charts save computed columns as a dictionary, keyed by name.

        Returns:
            The names, in the order they are saved.

        Examples:
            >>> TableChart()._computed_names()
            []
        """
        describe = SettingsReader(self.raw_metadata).section("describe")
        names = [
            str(computed["name"]).strip()
            for computed in describe.get_list("computed-columns") or []
            if isinstance(computed, dict) and isinstance(computed.get("name"), str)
        ]
        older = describe.get_dict("computed-columns") or {}
        return names + [name.strip() for name in older]

    def _drawn_order(self, entries: JsonObject) -> list[str]:
        """Give the columns Datawrapper draws, in the order it draws them.

        Args:
            entries: The ``columns`` settings, which say whether a column goes by
                its name in the data or one typed into its header cell.

        Returns:
            The names, without ignored columns. Empty when there is no data,
            Datawrapper swaps the data's rows and columns, or it does not read
            the first row as column names.

        Examples:
            >>> chart = TableChart(
            ...     data=[{"a": 1, "b": 2}], transformations={"column-order": [1, 0]}
            ... )
            >>> chart._drawn_order({})
            ['b', 'a']
        """
        transforms = self._data_settings()
        names = _column_names(self.data)
        if transforms.transpose or not transforms.horizontal_header or not names:
            return []
        for change in transforms.changes:
            if (
                change.row == 0
                and not change.ignored
                and 0 <= change.column < len(names)
                and change.value.strip() in entries
            ):
                names[change.column] = change.value.strip()
        names += self._computed_names()
        order = [i for i in transforms.column_order if 0 <= i < len(names)]
        order += [i for i in range(len(names)) if i not in order]
        ignored = {entry.column for entry in transforms.column_format if entry.ignore}
        return [names[i] for i in order if names[i] not in ignored]

    def _warn_about_mini_charts(self) -> None:
        """Warn when a save leaves mini chart settings that will not be used.

        Only differences that are not already saved are reported, so saving a
        chart read from Datawrapper without changing its mini charts is quiet.

        Returns:
            None.

        Raises:
            ValueError: If a column or row setting cannot work.

        Warns:
            UserWarning: If neighboring mini chart columns have different
                settings.

        Examples:
            >>> TableChart()._warn_about_mini_charts()
        """
        sent = SettingsReader(self.serialize_model())
        columns = sent.section("metadata").section("visualize").section("columns")
        entries = columns.as_dict()
        saved = self._saved_columns() or JsonObject()
        old = _mini_chart_mismatches(self._drawn_order(saved), saved)
        new = [
            f"{name!r} differs from {first!r} in {', '.join(settings)}"
            for name, (first, settings) in _mini_chart_mismatches(
                self._drawn_order(entries), entries
            ).items()
            if old.get(name) != (first, settings)
        ]
        if not new:
            return
        more = f"; and {len(new) - 3} more columns" if len(new) > 3 else ""
        warnings.warn(
            "Datawrapper joins neighboring mini chart columns into one chart and "
            "draws it with the settings of its first column: "
            f"{'; '.join(new[:3])}{more}. Give these columns the same mini chart "
            "settings, or put another column between them to draw two charts.",
            UserWarning,
            stacklevel=3,
        )

    def _drawn_names(self, data: object) -> list[str] | None:
        """Give the column names of the table Datawrapper draws.

        These are the data's columns, the chart's computed columns and the names
        typed into header cells in Datawrapper. Older charts save computed
        columns as a dictionary, keyed by name.

        Args:
            data: The chart's data, as a DataFrame or a list of rows.

        Returns:
            The names, an empty list when the data has no columns yet, or
            ``None`` when the data does not tell what the table holds:
            Datawrapper swaps its rows and columns, or does not read its first
            row as column names and numbers the columns ``X.1``, ``X.2``.

        Examples:
            >>> TableChart(transformations={"transpose": True})._drawn_names([])
        """
        transforms = self._data_settings()
        if transforms.transpose or not transforms.horizontal_header:
            return None
        names = _column_names(data)
        if not names:
            return names
        names.extend(self._computed_names())
        names.extend(
            change.value.strip()
            for change in transforms.changes
            if change.row == 0 and not change.ignored
        )
        return list(dict.fromkeys(names))

    def _check_columns(self, columns: list[TableColumn], data: object) -> None:
        """Raise when column settings given by the user cannot work.

        Names the chart was loaded with are not checked. Nothing is compared
        with the data until it has columns, or when its rows and columns are
        swapped.

        Args:
            columns: The column settings.
            data: The chart's data, as a DataFrame or a list of rows.

        Returns:
            None.

        Raises:
            ValueError: If a column is listed twice or is not in the data.

        Examples:
            >>> TableChart()._check_columns([TableColumn(column="a")], [{"a": 1}])
        """
        listed = [entry.column for entry in columns]
        twice = next((name for name in listed if listed.count(name) > 1), None)
        if twice is not None:
            raise ValueError(f"columns lists {twice!r} more than once.")
        names = self._drawn_names(data)
        if not names:
            return
        loaded = SettingsReader(self._loaded_columns)
        for entry in columns:
            if not loaded.has(entry.column) and entry.column not in names:
                raise ValueError(_unknown_column("columns", entry.column, names))
            bar_color_by = None if entry.bar is None else entry.bar.color_by
            for color_by, key in (
                (entry.color_by, "customColorBy"),
                (bar_color_by, "customBarColorBy"),
            ):
                if (
                    color_by is not None
                    and color_by != entry.column
                    and color_by != loaded.section(entry.column).get_str(key)
                    and color_by not in names
                ):
                    raise ValueError(_unknown_column("color_by", color_by, names))

    def _saved_rows(self) -> JsonObject | None:
        """Give the row settings Datawrapper holds, as far as this chart knows.

        Returns:
            The saved ``rows`` dictionary, or ``None`` when there is none.

        Examples:
            >>> TableChart()._saved_rows() is None
            True
        """
        saved = SettingsReader(self.raw_metadata).section("visualize")
        return saved.get_dict("rows")

    def _check_rows(self, rows: list[TableRow], data: object) -> None:
        """Raise when row settings given by the user cannot work.

        Rows the chart was loaded with are not compared with the data. Nothing
        is compared with it until it has columns, or when its rows and columns
        are swapped.

        Args:
            rows: The row settings.
            data: The chart's data, as a DataFrame or a list of rows.

        Returns:
            None.

        Raises:
            ValueError: If a row is listed twice or is past the end of the data.

        Examples:
            >>> TableChart()._check_rows([TableRow(row=0)], [{"a": 1}])
        """
        listed = [entry.row for entry in rows]
        twice = next((row for row in listed if listed.count(row) > 1), None)
        if twice is not None:
            raise ValueError(f"rows lists row {twice} more than once.")
        if not isinstance(data, pd.DataFrame | list) or not self._drawn_names(data):
            return
        loaded = SettingsReader(self._loaded_rows)
        for row in listed:
            if row >= len(data) and not loaded.has(f"row-{row}"):
                raise ValueError(
                    f"rows lists row {row}, but the data has {len(data)} rows, "
                    "counted from 0."
                )

    def _check_new_data(self, data: object) -> None:
        """Raise when new data drops a column or row that has settings.

        A setting for a column or row the old data did not have either is left
        alone, so it never stops new data from going in.

        Args:
            data: The new data.

        Returns:
            None.

        Raises:
            ValueError: If a column or row with settings is missing from the new
                data.

        Examples:
            >>> TableChart(data=[{"a": 1}])._check_new_data([{"a": 2}])
        """
        old = _column_names(self.data)
        if old:
            self._check_columns(
                [entry for entry in self.columns if entry.column in old], data
            )
        else:
            self._check_columns(self.columns, data)
        rows = self.rows
        if old and isinstance(self.data, pd.DataFrame | list):
            rows = [entry for entry in rows if entry.row < len(self.data)]
        self._check_rows(rows, data)

    def _check_sort_column(self, sort_by: object, data: object) -> None:
        """Raise when the sort column is not one of the table's columns.

        Names the chart was loaded with column settings for are accepted. Nothing
        is checked when there is no sort column or no columns yet, or when the
        data's rows and columns are swapped.

        Args:
            sort_by: The name of the sort column.
            data: The chart's data, as a DataFrame or a list of rows.

        Returns:
            None.

        Raises:
            ValueError: If the column is not in the data.

        Examples:
            >>> TableChart()._check_sort_column("a", [{"a": 1}])
        """
        names = self._drawn_names(data)
        if (
            isinstance(sort_by, str)
            and names
            and sort_by not in names
            and not SettingsReader(self._loaded_columns).has(sort_by)
        ):
            raise ValueError(_unknown_column("sort_by", sort_by, names))

    @classmethod
    def get(
        cls: type[_TableT], chart_id: str, access_token: str | None = None
    ) -> _TableT:
        """Fetch a table and remember which chart its settings came from.

        Args:
            chart_id: The ID of the chart to fetch.
            access_token: Optional Datawrapper API access token.

        Returns:
            The table.

        Raises:
            ValueError: If no access token is available or the chart is not a
                table.
            FailedRequestError: If Datawrapper answers the request with an error.
            InvalidRequestError: If the request cannot be made or the answer is
                not usable.

        Examples:
            >>> TableChart.get("abc12")  # doctest: +SKIP
        """
        chart = super().get(chart_id, access_token=access_token)
        chart._saved_chart_id = chart_id
        return chart

    def create(
        self, access_token: str | None = None, folder_id: int | None = None
    ) -> "TableChart":
        """Create the table in Datawrapper and remember what was saved there.

        Args:
            access_token: Optional Datawrapper API access token.
            folder_id: Optional folder ID to create the chart in.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no access token is available or the answer is invalid.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> TableChart(title="Visitors").create()  # doctest: +SKIP
        """
        self._warn_about_mini_charts()
        super().create(access_token=access_token, folder_id=folder_id)
        self._remember_saved()
        return self

    def update(self, access_token: str | None = None) -> "TableChart":
        """Update the table in Datawrapper and remember what was saved there.

        Datawrapper keeps any setting a save leaves out, so a removed column or
        row setting would stay. When something saved is no longer there, or when
        ``columns`` or ``rows`` was given to a chart this object never read or
        saved, that one is first cleared and then sent whole, in two requests.
        Both are also cleared on the call after a failed save. Otherwise they are
        only sent. Before clearing a chart this object never read or saved (or
        whose ``chart_id`` was changed), its settings are read, so that they can
        be sent back if the second request fails.
        For such a chart, a ``heatmap`` that was not given keeps the saved one,
        with any value set on it in place laid on top. A legend with custom labels
        is checked against it before anything is sent.

        If the second request fails after a clear, the settings saved before are
        sent back once. A warning says whether that worked. Call ``update()``
        again to save your changes. The data is uploaded last, so a failed upload
        leaves the new settings saved.

        Args:
            access_token: Optional Datawrapper API access token.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set, no access token is available or a
                column setting cannot work.
            FailedRequestError: If Datawrapper answers a request with an error.

        Examples:
            >>> TableChart.get("abc12").update()  # doctest: +SKIP
        """
        chart_id = self.chart_id
        if not chart_id:
            return super().update(access_token=access_token)
        client = self._get_client(access_token)
        url = f"{client._CHARTS_URL}/{chart_id}"
        # Both are prepared first, so a mistake raises before anything is sent.
        data = self.serialize_data()
        self._warn_about_mini_charts()
        cleared = self._settings_to_clear()
        before: JsonObject = JsonObject()
        if cleared or self._needs_saved_heatmap():
            before = self._settings_before(client, url)
            if not self._has_saved_copy():
                self._target_settings = before
        try:
            if self._target_settings is not None:
                # Checked against the chart's own settings before any are cleared.
                self.serialize_model()
            if cleared:
                self._clear_settings(client, url, cleared)
            try:
                self._send_update(client, chart_id, None)
            except Exception:
                self._saved_is_unsure = True
                if cleared:
                    self._put_back(client, url, cleared, before)
                raise
            self._saved_is_unsure = False
            self._remember_saved()
            if (
                self._target_settings is not None
                and "heatmap" not in self.model_fields_set
            ):
                self._take_on_saved_heatmap()
        finally:
            self._target_settings = None
        if data is not None:
            # As in BaseChart, users of the object-oriented API are not warned.
            with warnings.catch_warnings():
                warnings.filterwarnings(
                    "ignore",
                    message=r"add_data\(\) is deprecated.*",
                    category=DeprecationWarning,
                )
                client.add_data(chart_id=chart_id, data=data)
        return self

    def _needs_saved_heatmap(self) -> bool:
        """Say whether a save has to read the heatmap of a chart not yet read.

        Returns:
            ``True`` when this object holds no copy of the chart's settings, was
            given no ``heatmap``, and either one of its values was set in place
            or a legend with custom labels has to be checked against it.

        Examples:
            >>> chart = TableChart()
            >>> chart.heatmap.range_max = 5.0
            >>> chart._needs_saved_heatmap()
            True
            >>> TableChart(
            ...     legend=TableLegend(custom_labels=["a"])
            ... )._needs_saved_heatmap()
            True
        """
        if self._has_saved_copy() or "heatmap" in self.model_fields_set:
            return False
        if self.legend is not None and self.legend.labels == "custom":
            return True
        return any(value is not None for value in self.heatmap._saved_values().values())

    def _take_on_saved_heatmap(self) -> None:
        """Make ``heatmap`` match the one just saved, so the next save keeps it.

        Returns:
            None.

        Examples:
            >>> chart = TableChart()
            >>> chart.raw_metadata = {"visualize": {"heatmap": {"hideValues": True}}}
            >>> chart._take_on_saved_heatmap()
            >>> chart.heatmap.hide_values
            True
        """
        saved = SettingsReader(self.raw_metadata).section("visualize")
        self.heatmap = TableHeatmap.model_validate(
            TableHeatmap.deserialize_model(saved.section("heatmap").as_dict()),
            context=_FROM_DATAWRAPPER,
        )

    def _settings_to_clear(self) -> list[str]:
        """Name the settings that have to be cleared before they are sent.

        Returns:
            The names of the settings that sending alone would not replace.

        Examples:
            >>> TableChart()._settings_to_clear()
            []
        """
        sent = SettingsReader(self.serialize_model())
        visualize = sent.section("metadata").section("visualize")
        saved = SettingsReader(self.raw_metadata).section("visualize").as_dict()
        no_copy = not self._has_saved_copy() or self._saved_is_unsure
        return [
            key
            for key in _REPLACED_WHOLE
            if (entries := visualize.get_dict(key)) is not None
            and (no_copy or _is_missing(saved.get(key), entries))
        ]

    def _has_saved_copy(self) -> bool:
        """Say whether this object holds the settings of the chart it updates.

        Returns:
            ``False`` for a chart this object never read with ``get()`` or saved,
            and after its ``chart_id`` was changed.

        Examples:
            >>> TableChart()._has_saved_copy()
            False
        """
        return bool(self.raw_metadata) and self.chart_id == self._saved_chart_id

    def _settings_before(self, client: Datawrapper, url: str) -> JsonObject:
        """Give the settings to send back if a save fails after a clear.

        Args:
            client: The API client to read with.
            url: The chart's address.

        Returns:
            The saved ``visualize`` settings, read from Datawrapper when this
            object holds no copy of them.

        Raises:
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> chart._settings_before(client, url)  # doctest: +SKIP
        """
        if self._has_saved_copy():
            metadata = SettingsReader(self.raw_metadata)
        else:
            response = client.get(url)
            chart = SettingsReader(response if isinstance(response, dict) else {})
            metadata = chart.section("metadata")
        return metadata.section("visualize").as_dict()

    def _clear_settings(self, client: Datawrapper, url: str, keys: list[str]) -> None:
        """Clear settings in Datawrapper.

        Args:
            client: The API client to send with.
            url: The chart's address.
            keys: The names of the settings to clear.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> chart._clear_settings(client, url, ["columns"])  # doctest: +SKIP
        """
        try:
            client.patch(url, data={"metadata": {"visualize": dict.fromkeys(keys)}})
        except Exception:
            self._saved_is_unsure = True
            logger.warning(
                "The request to clear the %s settings of table %s failed. They may "
                "or may not have been cleared. Check the table and call update() "
                "again.",
                " and ".join(keys),
                self.chart_id,
            )
            raise

    def _put_back(
        self, client: Datawrapper, url: str, keys: list[str], saved: JsonObject
    ) -> None:
        """Try once to send back settings that were cleared, and say how it went.

        Args:
            client: The API client to send with.
            url: The chart's address.
            keys: The names of the settings that were cleared.
            saved: The ``visualize`` settings saved before the clear.

        Returns:
            None.

        Examples:
            >>> chart._put_back(client, url, ["columns"], {})  # doctest: +SKIP
        """
        before = {key: saved[key] for key in keys if saved.get(key)}
        names = " and ".join(keys)
        if before:
            try:
                client.patch(url, data={"metadata": {"visualize": before}})
            # Request errors from ``requests`` are subclasses of ``OSError``.
            except (FailedRequestError, OSError, ValueError):
                logger.warning("Sending back the old settings also failed.")
            else:
                logger.warning(
                    "Saving table %s failed after its %s settings were cleared. The "
                    "settings saved before were sent back. Check the table and call "
                    "update() again.",
                    self.chart_id,
                    names,
                )
                return
        logger.warning(
            "Saving table %s failed after its %s settings were cleared, and they "
            "may still be empty. Call update() again.",
            self.chart_id,
            names,
        )

    def _written_by_fields(self) -> JsonObject:
        """Give the settings every chart type shares, as this table writes them.

        Only these are sent as ``null`` when removed. A table's own settings are
        written by comparing them with what is saved, and ``columns`` and ``rows``
        are cleared before they are sent, so ``update()`` handles removals there.

        Returns:
            A copy of the shared settings, without anything from ``raw_metadata``.

        Examples:
            >>> TableChart(custom={"a": 1})._written_by_fields()["custom"]
            {'a': 1}
        """
        bare = self.model_copy(update={"raw_metadata": {}})
        model = SettingsReader(BaseChart.serialize_model(bare))
        return deepcopy(model.section("metadata").as_dict())

    def _remember_saved(self) -> None:
        """Keep the settings just sent, to compare the next save with.

        Returns:
            None.

        Examples:
            >>> chart = TableChart(sort_by="a")
            >>> chart._remember_saved()
            >>> chart.raw_metadata["visualize"]["sortBy"]
            'a'
        """
        sent = SettingsReader(self.serialize_model())
        self.raw_metadata = sent.section("metadata").as_dict()
        self._saved_chart_id = self.chart_id
        saved = sent.section("metadata").section("visualize").section("columns")
        for column in self.columns:
            column._take_on_category_colors(saved.section(column.column).as_dict())

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, turning on ``sort_table`` when ``sort_by`` is given.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the new ``sort_by``, ``columns``, ``rows`` or ``data``
                names a column or row that is not in the data.

        Examples:
            >>> chart = TableChart()
            >>> chart.sort_by = "Name"
            >>> chart.sort_table
            True
        """
        if name == "sort_by":
            self._check_sort_column(value, self.data)
        elif name == "columns" and isinstance(value, list):
            value = [TableColumn.model_validate(entry) for entry in value]
            self._check_columns(value, self.data)
        elif name == "rows" and isinstance(value, list):
            value = [TableRow.model_validate(entry) for entry in value]
            self._check_rows(value, self.data)
        elif name == "data":
            self._check_sort_column(self.sort_by, value)
            self._check_new_data(value)
        super().__setattr__(name, value)
        if name == "sort_by" and value is not None:
            super().__setattr__("sort_table", True)

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> model = TableChart(pagination=False).serialize_model()
            >>> model["metadata"]["visualize"]["pagination"]
            {'enabled': False, 'position': 'top'}
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        visualize.update(
            {
                "perPage": self.per_page,
                "searchable": self.searchable,
                "sortTable": self.sort_table,
                "sortDirection": self.sort_direction,
                "showRank": self.show_rank,
                "striped": self.striped,
                "compactMode": self.compact_mode,
                "mobileFallback": self.mobile_fallback,
                "markdown": self.markdown,
                "mergeEmptyCells": self.merge_empty_cells,
                "firstColumnIsSticky": self.first_column_is_sticky,
                "firstRowIsHeader": self.first_row_is_header,
            }
        )
        # An old chart may hold true or false here; this replaces it.
        writable_section(visualize, "pagination").update(
            {"enabled": self.pagination, "position": self.pagination_position}
        )

        if self.sort_by is not None:
            visualize["sortBy"] = self.sort_by
        elif isinstance(visualize.get("sortBy"), str):
            # Leaving it out would not clear it: Datawrapper keeps the old value.
            visualize["sortBy"] = None

        self._write_columns(visualize)
        self._write_rows(visualize)
        self._write_heatmap(visualize)
        self._write_legend(visualize)
        self._check_legend(visualize)
        self._write_show_header(visualize)
        self.header.write(writable_section(visualize, "header"))

        return model

    def _write_columns(self, visualize: JsonObject) -> None:
        """Write the column settings, replacing the saved ones whole.

        The columns are checked again here, because the list and its entries can
        be edited in place. Nothing is written for a chart that has no column
        settings, was not given any and holds none from Datawrapper.

        Args:
            visualize: The ``visualize`` settings being written. Changed in place.

        Returns:
            None.

        Raises:
            ValueError: If a column is listed twice or is not in the data.

        Examples:
            >>> visualize = {}
            >>> chart = TableChart(columns=[TableColumn(column="a", sortable=False)])
            >>> chart._write_columns(visualize)
            >>> visualize
            {'columns': {'a': {'sortable': False}}}
        """
        self._check_columns(self.columns, self.data)
        saved = self._saved_columns()
        if not (
            self.columns or saved is not None or "columns" in self.model_fields_set
        ):
            return
        previous = SettingsReader(saved)
        entries: dict[str, JsonValue] = {
            entry.column: entry.serialize_model(
                previous.section(entry.column).as_dict()
            )
            for entry in self.columns
        }
        visualize["columns"] = entries

    def _write_rows(self, visualize: JsonObject) -> None:
        """Write the row settings, replacing the saved ones whole.

        The rows are checked again here, because the list and its entries can be
        edited in place. Saved entries that are not the settings of a data row are
        written back as they are. Nothing is written for a chart that has no row settings, was
        not given any and holds none from Datawrapper.

        Args:
            visualize: The ``visualize`` settings being written. Changed in place.

        Returns:
            None.

        Raises:
            ValueError: If a row is listed twice or is past the end of the data.

        Examples:
            >>> visualize = {}
            >>> TableChart(rows=[TableRow(row=0, sticky=True)])._write_rows(visualize)
            >>> visualize
            {'rows': {'row-0': {'sticky': True}}}
        """
        self._check_rows(self.rows, self.data)
        saved = self._saved_rows()
        if not (self.rows or saved is not None or "rows" in self.model_fields_set):
            return
        previous = SettingsReader(saved)
        entries: JsonObject = JsonObject(
            {
                name: deepcopy(entry)
                for name, entry in (saved or {}).items()
                if _row_number(name, entry) is None
            }
        )
        for row in self.rows:
            name = f"row-{row.row}"
            entries[name] = row.serialize_model(previous.section(name).as_dict())
        visualize["rows"] = entries

    def _write_heatmap(self, visualize: JsonObject) -> None:
        """Write the heatmap, complete when a column starts to use it.

        Nothing is written for a chart with no heatmap column, no saved heatmap
        and no heatmap setting.

        Args:
            visualize: The ``visualize`` settings being written. Changed in place.

        Returns:
            None.

        Raises:
            ValueError: If the class boundaries cannot work.

        Examples:
            >>> visualize = {}
            >>> chart = TableChart(columns=[TableColumn(column="a", heatmap=True)])
            >>> chart._write_heatmap(visualize)
            >>> visualize["heatmap"]["mode"]
            'continuous'
        """
        saved = SettingsReader(self.raw_metadata).section("visualize")
        saved_columns = saved.section("columns")
        used = [column.column for column in self.columns if column.heatmap]
        turned_on = bool(used) and (
            saved.get_dict("heatmap") is None
            or any(
                saved_columns.section(name).section("heatmap").get_bool("enabled")
                is not True
                for name in used
            )
        )
        had_section = isinstance(visualize.get("heatmap"), dict)
        if self._target_settings is not None and "heatmap" not in self.model_fields_set:
            # Keep the chart's own heatmap; only what was set in place changes it.
            target = SettingsReader(self._target_settings).section("heatmap")
            section = JsonObject(deepcopy(target.as_dict()))
            visualize["heatmap"] = section
            self.heatmap.write(section, complete=turned_on, keep_unset=True)
        else:
            section = writable_section(visualize, "heatmap")
            # With no saved copy, a heatmap the user gave replaces the chart's own,
            # and keys a source chart did not have would keep the other's values.
            given = not self.raw_metadata and "heatmap" in self.model_fields_set
            complete = turned_on or (self._lacks_copy() and (given or bool(section)))
            self.heatmap.write(section, complete=complete)
        if not section and not had_section:
            del visualize["heatmap"]

    def _lacks_copy(self) -> bool:
        """Say whether a save goes to a chart this object holds no settings of.

        Returns:
            ``True`` when there is a ``chart_id`` that this object never read or
            saved.

        Examples:
            >>> TableChart(chart_id="abc12")._lacks_copy()
            True
        """
        return bool(self.chart_id) and not self._has_saved_copy()

    def _write_legend(self, visualize: JsonObject) -> None:
        """Write the legend, turning it off when it was removed.

        Args:
            visualize: The ``visualize`` settings being written. Changed in place.

        Returns:
            None.

        Examples:
            >>> visualize = {}
            >>> TableChart(legend=None)._write_legend(visualize)
            >>> visualize
            {'legend': {'enabled': False}}
        """
        if self.legend is not None:
            section = writable_section(visualize, "legend")
            self.legend.write(section, complete=self._lacks_copy())
            return
        saved = SettingsReader(self.raw_metadata).section("visualize")
        was_on = saved.section("legend").get_bool("enabled") is True
        if was_on or "legend" in self.model_fields_set:
            writable_section(visualize, "legend")["enabled"] = False

    def _check_legend(self, visualize: JsonObject) -> None:
        """Raise when a changed legend cannot be drawn as asked.

        Settings that were not changed are never checked, so a chart read from
        Datawrapper always saves again.

        Args:
            visualize: The ``visualize`` settings being written.

        Returns:
            None.

        Raises:
            ValueError: If custom labels would be ignored, hide the legend or
                stop Datawrapper drawing the table.

        Examples:
            >>> TableChart(legend=TableLegend(custom_labels=["a"])).serialize_model()
            Traceback (most recent call last):
            ...
            ValueError: legend custom_labels are only for a stepped heatmap. ...
        """
        if self.legend is None or (
            self._lacks_copy()
            and self._target_settings is None
            and "heatmap" not in self.model_fields_set
        ):
            # With no legend, or an unread heatmap, there is nothing to compare.
            return
        sent = SettingsReader(visualize)
        saved = (
            SettingsReader(self.raw_metadata).section("visualize")
            if self._target_settings is None
            else SettingsReader(self._target_settings)
        )
        legend, old_legend = sent.section("legend"), saved.section("legend")
        heatmap, old_heatmap = sent.section("heatmap"), saved.section("heatmap")
        if legend.get_str("labels") != "custom":
            return
        texts = legend.get_list("customLabels") or []
        defaults = TableLegend._defaults()
        if heatmap.get_str("mode") != "discrete":
            if texts and _differs(legend, old_legend, defaults, ("customLabels",)):
                raise ValueError(
                    "legend custom_labels are only for a stepped heatmap. On a "
                    "smooth one use label_min, label_center and label_max."
                )
            return
        label_keys = ("labels", "customLabels", "labelMin", "labelCenter", "labelMax")
        if not texts:
            if _differs(legend, old_legend, defaults, label_keys) or _differs(
                heatmap, old_heatmap, TableHeatmap._defaults(), ("mode",)
            ):
                raise ValueError(
                    "A stepped heatmap needs custom_labels, one for each step, for "
                    "a legend with custom labels: without them Datawrapper draws no "
                    "legend. label_min, label_center and label_max are for smooth "
                    "heatmaps."
                )
            return
        if not (
            _differs(legend, old_legend, defaults)
            or _differs(heatmap, old_heatmap, TableHeatmap._defaults())
        ):
            return
        if heatmap.get_str("stops") == "pretty":
            raise ValueError(
                'legend custom_labels cannot be used with heatmap stops="pretty", '
                "which picks the number of steps from the data. Use other stops or "
                "custom_stops."
            )
        steps = _step_count(heatmap)
        if steps is None:
            return
        hidden = legend.get_list("hideItems") or []
        left_out = {int(str(item)) for item in hidden if str(item).isdecimal()}
        if any(step not in left_out for step in range(len(texts), steps)):
            raise ValueError(
                f"legend has {len(texts)} custom_labels, but the heatmap can have "
                f"{steps} steps. Give one label for each step: with too few, "
                "Datawrapper draws no table rows at all."
            )
        if len(hidden) == len(texts):
            raise ValueError(
                "legend hide_items has as many entries as custom_labels, so "
                "Datawrapper draws no legend. Give a label for every step, hidden "
                "ones too."
            )

    def _write_show_header(self, visualize: JsonObject) -> None:
        """Write the two settings that show or hide the header.

        Datawrapper hides the header when ``noHeader`` is true or ``showHeader``
        is false. A shown header always gets both, because Datawrapper keeps
        whichever one a save leaves out. A hidden header whose saved settings
        already hide it is left as it was saved.

        Args:
            visualize: The ``visualize`` settings being written. Changed in place.

        Returns:
            None.

        Examples:
            >>> visualize = {}
            >>> TableChart(show_header=False)._write_show_header(visualize)
            >>> visualize
            {'showHeader': False, 'noHeader': True}
        """
        saved = SettingsReader(self.raw_metadata).section("visualize")
        if not self.show_header and not self._header_is_shown(saved):
            return
        visualize["showHeader"] = self.show_header
        visualize["noHeader"] = not self.show_header

    @staticmethod
    def _header_is_shown(visualize: SettingsReader) -> bool:
        """Say whether saved settings show the header.

        Args:
            visualize: The saved ``visualize`` settings.

        Returns:
            ``False`` when either setting hides the header.

        Examples:
            >>> TableChart._header_is_shown(SettingsReader({"noHeader": True}))
            False
        """
        return (
            visualize.get_bool("noHeader") is not True
            and visualize.get_bool("showHeader") is not False
        )

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including table specific fields.

        A setting that is missing, ``null`` or the wrong kind of value is left
        out, so the field keeps its default. Old ways of saving a setting are
        read too: ``pagination`` as true or false, ``false`` for "no color" and a
        ``"0px"`` border for no line.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the TableChart model

        Examples:
            >>> data = TableChart.deserialize_model(
            ...     {"metadata": {"visualize": {"pagination": False}}}
            ... )
            >>> data["pagination"]
            False
        """
        init_data = super().deserialize_model(api_response)

        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        pages = visualize.section("pagination")
        paged = visualize.get_bool("pagination")
        per_page = visualize.get_number("perPage")
        sort_by = visualize.get_str("sortBy")
        sort_table = visualize.get_bool("sortTable")
        # A saved chart is read as it is: a sort column does not turn sorting on.
        if sort_table is None and sort_by is not None:
            sort_table = False

        init_data.update(
            drop_none(
                {
                    "pagination": pages.get_bool("enabled") if paged is None else paged,
                    "pagination_position": _read_choice(
                        pages, "position", get_args(PagePosition)
                    ),
                    "per_page": None if per_page is None else int(per_page),
                    "searchable": visualize.get_bool("searchable"),
                    "sort_table": sort_table,
                    "sort_by": sort_by,
                    "sort_direction": _read_choice(
                        visualize, "sortDirection", get_args(SortDirection)
                    ),
                    "show_rank": visualize.get_bool("showRank"),
                    "striped": visualize.get_bool("striped"),
                    "compact_mode": visualize.get_bool("compactMode"),
                    "mobile_fallback": visualize.get_bool("mobileFallback"),
                    "markdown": visualize.get_bool("markdown"),
                    "merge_empty_cells": visualize.get_bool("mergeEmptyCells"),
                    "first_column_is_sticky": visualize.get_bool("firstColumnIsSticky"),
                    "first_row_is_header": visualize.get_bool("firstRowIsHeader"),
                }
            )
        )
        if visualize.has("showHeader") or visualize.has("noHeader"):
            init_data["show_header"] = cls._header_is_shown(visualize)
        columns = visualize.get_dict("columns")
        if columns is not None:
            init_data["columns"] = [
                TableColumn.model_validate(
                    TableColumn.deserialize_model(name, entry),
                    context=_FROM_DATAWRAPPER,
                )
                for name, entry in columns.items()
                if isinstance(entry, dict)
            ]
        rows = visualize.get_dict("rows")
        if rows is not None:
            init_data["rows"] = [
                TableRow.model_validate(
                    TableRow.deserialize_model(number, entry),
                    context=_FROM_DATAWRAPPER,
                )
                for name, entry in rows.items()
                if (number := _row_number(name, entry)) is not None
                and isinstance(entry, dict)
            ]
        heatmap = visualize.section("heatmap").as_dict()
        init_data["heatmap"] = TableHeatmap.model_validate(
            TableHeatmap.deserialize_model(heatmap), context=_FROM_DATAWRAPPER
        )
        legend = visualize.section("legend")
        if legend.get_bool("enabled"):
            init_data["legend"] = TableLegend.model_validate(
                TableLegend.deserialize_model(legend.as_dict()),
                context=_FROM_DATAWRAPPER,
            )
        header = visualize.section("header").as_dict()
        init_data["header"] = TableHeader.model_validate(
            TableHeader.deserialize_model(header), context=_FROM_DATAWRAPPER
        )

        return init_data
