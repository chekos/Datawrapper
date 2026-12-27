"""Datawrapper's table: the chart type ``tables``.

This module holds :class:`TableChart` and the two small models that style its
header, :class:`TableHeader` and :class:`TableTextStyle`.
"""

from typing import ClassVar, Literal, get_args

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from datawrapper.chart_data import ChartDataReader

from .base import BaseChart, JsonObject
from .models.settings import InitData, SettingsReader, drop_none, writable_section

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


class TableTextStyle(BaseModel):
    """How the text in part of a table looks.

    Every setting is optional. One that is left as ``None`` is not saved, so
    Datawrapper's own default applies.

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
        description="The color of the text (hex string or palette number)",
    )

    #: The color behind the text
    background: ColorValue | None = Field(
        default=None,
        description="The color behind the text (hex string or palette number)",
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
    def _false_is_no_color(cls, value: object) -> object:
        """Read ``False``, the old way of saying "no color", as ``None``.

        Args:
            value: The color as given.

        Returns:
            ``None`` in place of ``False``, and anything else unchanged.

        Examples:
            >>> TableTextStyle(color=False).color is None
            True
        """
        return None if value is False else value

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
                    TableTextStyle.deserialize_model(style)
                ),
                "border_top": _read_border(header, "borderTop"),
                "border_top_color": _read_color(header, "borderTopColor"),
                "border_bottom": _read_border(header, "borderBottom"),
                "border_bottom_color": _read_color(header, "borderBottomColor"),
            }
        )


class TableChart(BaseChart):
    """A table: the rows of your data, which readers can search, sort and page through.

    Settings for single columns and rows, heatmaps and legends do not have fields
    yet. A chart read from Datawrapper keeps them when it is saved again.
    Datawrapper's table has no annotations.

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

    # pydantic accepts any field as a keyword, so the keywords are passed on as is.
    def __init__(self, **data: object) -> None:
        """Build a table, checking that ``sort_by`` names a column of the data.

        A sort column that matches the chart's saved settings is not checked, so
        a chart read from Datawrapper always loads.

        Args:
            **data: The chart's fields.

        Returns:
            None.

        Raises:
            ValueError: If ``sort_by`` is not a column of ``data``.

        Examples:
            >>> TableChart(data=[{"a": 1}], sort_by="b")
            Traceback (most recent call last):
            ...
            ValueError: sort_by column 'b' is not in the data. Available columns: 'a'.
        """
        super().__init__(**data)
        saved = SettingsReader(self.raw_metadata).section("visualize")
        if self.sort_by != saved.get_str("sortBy"):
            self._check_sort_column(self.sort_by, self.data)

    @staticmethod
    def _check_sort_column(sort_by: object, data: object) -> None:
        """Raise when the sort column is not one of the data's columns.

        Nothing is checked when there is no sort column or no columns yet.

        Args:
            sort_by: The name of the sort column.
            data: The chart's data, as a DataFrame or a list of rows.

        Returns:
            None.

        Raises:
            ValueError: If the column is not in the data.

        Examples:
            >>> TableChart._check_sort_column("a", [{"a": 1}])
        """
        if isinstance(data, pd.DataFrame):
            columns = list(data.columns)
        elif isinstance(data, list):
            columns = list(
                dict.fromkeys(k for row in data if isinstance(row, dict) for k in row)
            )
        else:
            return
        names = ChartDataReader.name_blank_columns([str(column) for column in columns])
        if isinstance(sort_by, str) and names and sort_by not in names:
            available = ", ".join(repr(name) for name in names)
            raise ValueError(
                f"sort_by column {sort_by!r} is not in the data. "
                f"Available columns: {available}."
            )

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
        super().create(access_token=access_token, folder_id=folder_id)
        self._remember_saved()
        return self

    def update(self, access_token: str | None = None) -> "TableChart":
        """Update the table in Datawrapper and remember what was saved there.

        Args:
            access_token: Optional Datawrapper API access token.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> TableChart.get("abc12").update()  # doctest: +SKIP
        """
        super().update(access_token=access_token)
        self._remember_saved()
        return self

    def _remember_saved(self) -> None:
        """Keep the settings just sent, so the next save can clear them.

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

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, turning on ``sort_table`` when ``sort_by`` is given.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the new ``sort_by`` or ``data`` leaves the sort column
                out of the data.

        Examples:
            >>> chart = TableChart()
            >>> chart.sort_by = "Name"
            >>> chart.sort_table
            True
        """
        if name == "sort_by":
            self._check_sort_column(value, self.data)
        elif name == "data":
            self._check_sort_column(self.sort_by, value)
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

        self._write_show_header(visualize)
        self.header.write(writable_section(visualize, "header"))

        return model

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
        header = visualize.section("header").as_dict()
        init_data["header"] = TableHeader.model_validate(
            TableHeader.deserialize_model(header)
        )

        return init_data
