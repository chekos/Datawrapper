"""Look over a chart for likely mistakes before it is sent to Datawrapper.

Datawrapper accepts many charts that make no sense, and says nothing about them. A
color for a column that does not exist is ignored, and numbers written as ``"$30"``
are not drawn. :class:`ChartChecker` looks for such mistakes on this computer, without
a token or the network. Read its findings with ``chart.check()``.
"""

import csv
import io
import math
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from difflib import get_close_matches
from enum import Enum
from functools import cache, cached_property
from html import unescape
from importlib.resources import files
from typing import TYPE_CHECKING, ClassVar

import pandas as pd
from pydantic import BaseModel

if TYPE_CHECKING:
    from datawrapper.charts.base import BaseChart


@dataclass(frozen=True)
class ChartProblem:
    """A likely mistake in a chart, in plain language.

    Attributes:
        setting: Where the mistake is, such as ``"lines[0].column"`` or ``"data"``.
        message: What is wrong and what to do about it.

    Examples:
        >>> print(ChartProblem("data", "The chart has no data."))
        data: The chart has no data.
    """

    setting: str
    message: str

    def __str__(self) -> str:
        """Write the problem on one line.

        Returns:
            The setting, a colon and the message.

        Examples:
            >>> str(ChartProblem("basemap", "Not found."))
            'basemap: Not found.'
        """
        return f"{self.setting}: {self.message}"


@dataclass(frozen=True)
class GivenSetting:
    """One setting of a chart, wherever it sits inside the chart's other settings.

    Attributes:
        path: How to reach it, such as ``"lines[0].color"``.
        name: Its own name, such as ``"color"``.
        value: What it is set to.

    Examples:
        >>> setting = GivenSetting("lines[0].color", "color", "#c71e1d")
        >>> setting.name
        'color'
    """

    path: str
    name: str
    value: object

    @classmethod
    def find_all(cls, value: object, path: str = "") -> Iterator["GivenSetting"]:
        """Give every setting inside a chart, a settings object or a dictionary.

        Args:
            value: What to look through.
            path: How the value itself is reached. Empty for the chart.

        Returns:
            The settings, each one followed by those inside it.

        Examples:
            >>> found = GivenSetting.find_all({"lines": [{"color": "red"}]})
            >>> [setting.path for setting in found]
            ['lines', 'lines[0].color']
        """
        if isinstance(value, list | tuple):
            for number, item in enumerate(value):
                yield from cls.find_all(item, f"{path}[{number}]")
            return
        items: Iterable[tuple[object, object]] = ()
        if isinstance(value, BaseModel):
            items = ((name, getattr(value, name)) for name in type(value).model_fields)
        elif isinstance(value, Mapping):
            items = value.items()
        for key, item in items:
            if not path and key in ChartChecker.NOT_LOOKED_AT:
                continue
            here = f"{path}.{key}" if path else str(key)
            yield cls(here, str(key).replace("-", "_"), item)
            yield from cls.find_all(item, here)


@dataclass(frozen=True)
class ChartTable:
    """A chart's data as Datawrapper reads it.

    Attributes:
        header: The column names.
        rows: The cells below them, as text.
        old_header: The column names before they were corrected in Datawrapper's
            editor. Settings go on using them. Empty when that did not happen.

    Examples:
        >>> table = ChartTable(["Year", "Bus"], [["2024", "5"], ["2025", ""]])
        >>> table.column(1)
        ['5']
        >>> table.numbers(1)
        [5.0]
    """

    header: list[str]
    rows: list[list[str]]
    old_header: list[str] = field(default_factory=list)

    @staticmethod
    def plain(name: str) -> str:
        r"""Write a name so that two spellings Datawrapper treats alike are equal.

        Args:
            name: A column name or a cell.

        Returns:
            The name with single spaces and with ``&lt;`` and the like as signs.

        Examples:
            >>> ChartTable.plain(" Under &lt;30\n years ")
            'Under <30 years'
        """
        return " ".join(unescape(name).split())

    def column(self, number: int) -> list[str]:
        """Give the cells of a column that are not empty.

        Args:
            number: The column's place, counted from 0.

        Returns:
            The cells, without spaces around them.

        Examples:
            >>> ChartTable(["a"], [[" x "], [""]]).column(0)
            ['x']
        """
        cells = (row[number].strip() for row in self.rows if number < len(row))
        return [cell for cell in cells if cell]

    def numbers(self, number: int) -> list[float]:
        """Give the numbers in a column.

        Args:
            number: The column's place, counted from 0.

        Returns:
            The numbers, or an empty list when any cell is something else.

        Examples:
            >>> ChartTable(["a"], [["1"], ["2.5"]]).numbers(0)
            [1.0, 2.5]
            >>> ChartTable(["a"], [["1"], ["Rome"]]).numbers(0)
            []
        """
        try:
            found = [float(cell) for cell in self.column(number)]
        except ValueError:
            return []
        return found if all(map(math.isfinite, found)) else []

    @property
    def columns(self) -> list[str]:
        """The names a setting can use for a column, as ``plain`` writes them.

        Returns:
            The names in order, then any from before a correction.

        Examples:
            >>> ChartTable([" Year ", "Bus"], []).columns
            ['Year', 'Bus']
        """
        names = [self.plain(name) for name in [*self.header, *self.old_header]]
        return list(dict.fromkeys(names))

    @cached_property
    def words(self) -> set[str]:
        """Every column name and every cell.

        Returns:
            The texts, written the way ``plain`` writes them.

        Examples:
            >>> sorted(ChartTable(["City"], [["Rome"]]).words)
            ['City', 'Rome']
        """
        return {self.plain(cell) for row in self.rows for cell in row} | set(
            self.columns
        )

    def series_span(self) -> tuple[float, float] | None:
        """Give the lowest and highest value a chart of this table could draw.

        The first column holds labels or dates, so it is left out. Values in a row
        are also added up, because some charts stack them. Zero is always included.

        Returns:
            The two values, or ``None`` when there are no numbers.

        Examples:
            >>> ChartTable(["Year", "a", "b"], [["2024", "5", "7"]]).series_span()
            (0.0, 12.0)
        """
        columns = [self.numbers(place) for place in range(1, len(self.header))]
        columns = [column for column in columns if column]
        if not columns:
            return None
        low = sum(min(0.0, *column) for column in columns)
        high = sum(max(0.0, *column) for column in columns)
        return low, high


class ChartChecker:
    """Looks for likely mistakes in one chart.

    It reports only what it can tell from the chart itself. A chart without
    findings can still look wrong, so look at a picture too.

    Args:
        chart: The chart to look over.

    Examples:
        >>> import datawrapper as dw
        >>> chart = dw.LineChart(
        ...     title="Trips",
        ...     data=[{"Year": 2024, "Bus": 5}, {"Year": 2025, "Bus": 6}],
        ...     lines=[dw.Line(column="bus")],
        ... )
        >>> for problem in ChartChecker(chart).problems():
        ...     print(problem)
        lines[0].column: "bus" is not a column of the data. Did you mean "Bus"? The columns are "Year" and "Bus".
    """

    #: Settings of the chart that hold no choices of the user's to check here
    NOT_LOOKED_AT: ClassVar[frozenset[str]] = frozenset(
        {
            "color_key",
            "computed_columns",
            "custom",
            "custom_basemap",
            "data",
            "metadata",
            "raw_metadata",
            "tooltip_legacy",
        }
    )

    #: Settings that name one column or a list of columns. So does any other setting
    #: that ends in "_column", apart from those in NOT_COLUMNS.
    COLUMNS: ClassVar[frozenset[str]] = frozenset(
        {"column", "y_columns", "y2_columns", "plot", "additional_columns", "color_by"}
    )

    #: Settings that sound like they name a column but do not
    NOT_COLUMNS: ClassVar[frozenset[str]] = frozenset(
        {"color_by_column", "group_by_column", "grid_column", "legacy_colors_column"}
    )

    #: What some settings take instead of a column: the zero line, or nothing
    NO_COLUMN: ClassVar[frozenset[str]] = frozenset({"--zero-baseline--", "--"})

    #: Settings with "color" in their name that take one of a few words
    NOT_COLORS: ClassVar[frozenset[str]] = frozenset({"range_color", "patterns.color"})

    #: Words that are not colors but that a color setting can take
    COLOR_WORDS: ClassVar[frozenset[str]] = frozenset(
        {"transparent", "currentcolor", "auto", "inherit", "none", "background"}
    )

    #: Charts whose notes have a value as "y", and those with a date or value as "x"
    VALUES_ON_Y: ClassVar[frozenset[str]] = frozenset(
        {
            "d3-lines",
            "d3-area",
            "column-chart",
            "stacked-column-chart",
            "grouped-column-chart",
            "multiple-columns",
            "multiple-lines",
        }
    )
    DATES_ON_X: ClassVar[frozenset[str]] = frozenset(
        {"d3-lines", "d3-area", "multiple-lines", "dual-axis-lines"}
    )

    #: Charts that can add values up to 100 percent
    SHARES: ClassVar[frozenset[str]] = frozenset({"d3-area", "stacked-column-chart"})

    #: Charts that print the cells as they are, so text such as "$30" is fine
    PRINTS_CELLS: ClassVar[frozenset[str]] = frozenset({"tables"})

    #: A color Datawrapper draws: a hex number, a function such as rgb(), or a
    #: palette number
    COLOR: ClassVar[re.Pattern[str]] = re.compile(
        r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})"
        r"|(rgb|hsl|hwb|lab|lch|oklab|oklch|color)a?\(.+\)|\d+"
    )

    #: A number with a currency sign, a unit or both
    WITH_UNIT: ClassVar[re.Pattern[str]] = re.compile(
        r"[-\u2212(]?\s*[$\u20ac\u00a3\u00a5\u20b9]?\s*[-\u2212]?\d[\d.,\s]*"
        r"(\s*([$\u20ac\u00a3\u00a5\u20b9]|[kmbt]n?|million|billion|trillion|percent))?\)?",
        re.IGNORECASE,
    )

    #: Thousands separated by one comma, which Datawrapper can read as decimals
    ONE_COMMA: ClassVar[re.Pattern[str]] = re.compile(r"-?\d{1,3}(,\d{3})?")

    #: A number format from Python or D3, such as ",.0f", or a date format from Python
    OTHER_FORMAT: ClassVar[re.Pattern[str]] = re.compile(
        r"\{.*\}|[,$+(~]*\.\d+~?[a-z%]|,?[fr]|,d|.*%-?[YymdBbHIMpAaj](?![a-z]).*"
    )

    def __init__(self, chart: "BaseChart") -> None:
        """Remember the chart and read its data.

        Args:
            chart: The chart to look over.

        Returns:
            None.

        Examples:
            >>> import datawrapper as dw
            >>> ChartChecker(dw.BarChart(title="Trips")).table is None
            True
        """
        self.chart = chart
        self.settings = list(GivenSetting.find_all(chart))
        self.table = self._read_table(chart.data)
        self.opened_table = self._read_table(chart._opened_data)
        self.saved_texts = (
            self._texts(chart.raw_metadata) if self.opened_table else set()
        )

    def problems(self) -> list[ChartProblem]:
        """List the likely mistakes.

        Returns:
            The mistakes, or an empty list when none were found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(title="Trips", data=[{"City": "Rome", "Trips": 5}])
            >>> ChartChecker(chart).problems()
            []
        """
        return [
            *self._check_data(),
            *self._check_columns(),
            *self._check_color_names(),
            *self._check_colors(),
            *self._check_formats(),
            *self._check_ranges(),
            *self._check_notes(),
            *self._check_basemap(),
        ]

    #
    # Reading the chart
    #

    def _read_table(self, data: object) -> ChartTable | None:
        """Read data the way Datawrapper will for this chart.

        Args:
            data: The chart's data, now or when it was opened.

        Returns:
            The table, or ``None`` when its columns cannot be known here: there is
            no data, it is loaded from an address, it is not a table, or rows and
            columns are swapped.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(title="Trips", data=[{"City": "Rome", "Trips": 5}])
            >>> ChartChecker(chart)._read_table(chart.data)
            ChartTable(header=['City', 'Trips'], rows=[['Rome', '5']], old_header=[])
        """
        chart = self.chart
        if chart.chart_type in chart.text_data_chart_types or chart._live_url():
            return None
        if not chart._first_row_names_columns():
            return None
        if data is not chart.data:
            chart = chart.model_copy(update={"data": data})
        header, *rows = chart._drawn_table()
        if not header or not rows:
            return None
        sent = next(csv.reader(io.StringIO(chart.serialize_data() or "")))
        return ChartTable(header, rows, sent if sent != header else [])

    def _is_left_over(self, name: str, now: set[str], before: set[str]) -> bool:
        """Say whether a name was already out of use when the chart was opened.

        Datawrapper keeps the settings of a column after the column is renamed or
        removed, so most charts made in its editor have some. They do no harm.

        Args:
            name: The name a setting uses, as ``ChartTable.plain`` writes it.
            now: The names in the data.
            before: The names in the data the chart was opened with.

        Returns:
            ``True`` for a name that is saved in Datawrapper and was not in the
            data then or now.

        Examples:
            >>> import datawrapper as dw
            >>> checker = ChartChecker(dw.BarChart(title="Trips"))
            >>> checker._is_left_over("Bus", now=set(), before=set())
            False
        """
        return name in self.saved_texts and name not in now | before

    @classmethod
    def _texts(cls, value: object) -> set[str]:
        """Collect every text in saved settings, both names and values.

        Args:
            value: The settings.

        Returns:
            The texts, written the way ``ChartTable.plain`` writes them.

        Examples:
            >>> sorted(ChartChecker._texts({"lines": {"Bus": {"dash": "style1"}}}))
            ['Bus', 'dash', 'lines', 'style1']
        """
        if isinstance(value, str):
            return {ChartTable.plain(value)}
        if isinstance(value, Mapping):
            return cls._texts([*value.keys(), *value.values()])
        if isinstance(value, list | tuple):
            return {text for item in value for text in cls._texts(item)}
        return set()

    def _columns(self) -> list[str]:
        """List the names a setting can use for a column.

        Returns:
            The columns of the data and those Datawrapper computes.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(title="Trips", data=[{"City": "Rome", "Trips": 5}])
            >>> ChartChecker(chart)._columns()
            ['City', 'Trips']
        """
        columns = self.table.columns if self.table else []
        return [*columns, *self.chart._computed_names()]

    def _panel_names(self) -> list[str]:
        """List the panels that grouped data makes.

        A multiple line chart with the grouped layout names each panel in the
        second column of the data, so settings such as a note's ``plot`` and a
        panel's ``column`` may use those names.

        Returns:
            The panel names, or an empty list when the chart does not read its data
            that way.

        Examples:
            >>> import datawrapper as dw
            >>> data = [{"Year": 1, "Panel": "Rain", "Rome": 3}]
            >>> chart = dw.MultipleLineChart(title="Weather", data=data)
            >>> ChartChecker(chart)._panel_names()
            ['Rain']
            >>> chart = dw.BarChart(title="Trips", data=data)
            >>> ChartChecker(chart)._panel_names()
            []
        """
        if (
            self.table is None
            or getattr(self.chart, "chart_type", None) != "multiple-lines"
            or getattr(self.chart, "dataset_type", None) == "wide"
        ):
            return []
        # Datawrapper saves the HTML in a panel name with double quotes, and the data
        # may spell it with single quotes, so both spellings count.
        cells = [ChartTable.plain(cell) for cell in self.table.column(1)]
        names = [name for cell in cells for name in (cell, cell.replace("'", '"'))]
        return list(dict.fromkeys(names))

    @staticmethod
    @cache
    def _listed(file_name: str) -> tuple[str, ...]:
        """Read one of the lists of names that are part of this package.

        Args:
            file_name: The file in ``datawrapper/charts``.

        Returns:
            The names.

        Examples:
            >>> "us-states" in ChartChecker._listed("basemap_names.txt")
            True
            >>> "teal" in ChartChecker._listed("color_names.txt")
            True
        """
        listed = files("datawrapper.charts").joinpath(file_name)
        return tuple(listed.read_text(encoding="utf-8").split())

    @staticmethod
    def _quote(names: Iterable[str]) -> str:
        """Write a list of names as part of a sentence.

        Args:
            names: The names. Only the first eight are written.

        Returns:
            The names in quotation marks.

        Examples:
            >>> ChartChecker._quote(["Year", "Bus", "Train"])
            '"Year", "Bus" and "Train"'
        """
        quoted = [f'"{name}"' for name in names]
        if len(quoted) > 8:
            quoted = [*quoted[:8], f"{len(quoted) - 8} more"]
        return " and ".join(filter(None, [", ".join(quoted[:-1]), quoted[-1]]))

    @staticmethod
    def _did_you_mean(name: str, known: Iterable[str]) -> str:
        """Suggest the name someone most likely meant.

        Args:
            name: The name that was given.
            known: The names that exist.

        Returns:
            A question with a space before it, or empty text when none is close.

        Examples:
            >>> ChartChecker._did_you_mean("train", ["Bus", "Train"])
            ' Did you mean "Train"?'
        """
        plain = {item.lower(): item for item in known}
        close = get_close_matches(name.strip().lower(), plain, n=1)
        return f' Did you mean "{plain[close[0]]}"?' if close else ""

    #
    # The checks
    #

    def _check_data(self) -> Iterator[ChartProblem]:
        """Look for data that is missing or that Datawrapper cannot draw.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(
            ...     title="Prices", data=[{"Item": "Desk", "Price": "$30"}]
            ... )
            >>> [problem.setting for problem in ChartChecker(chart)._check_data()]
            ['data']
        """
        chart = self.chart
        if chart.chart_type in chart.text_data_chart_types or chart._live_url():
            return
        if chart.serialize_data() is None:
            yield ChartProblem("data", "The chart has no data.")
            return
        data = chart.data
        if isinstance(data, pd.DataFrame) and self._index_has_values(data):
            name = f' ("{data.index.name}")' if data.index.name is not None else ""
            yield ChartProblem(
                "data",
                f"The index of the DataFrame{name} is not sent. If the chart needs "
                "it, call reset_index() on the data first.",
            )
        if self.table and chart.chart_type not in self.PRINTS_CELLS:
            for place in range(1, len(self.table.header)):
                yield from self._check_numbers(place)

    @staticmethod
    def _index_has_values(data: pd.DataFrame) -> bool:
        """Say whether a DataFrame's index seems to hold part of the data.

        Args:
            data: The chart's data.

        Returns:
            ``True`` for an index with a name, or one that is not plain numbers.

        Examples:
            >>> table = pd.DataFrame({"Bus": [5, 6]})
            >>> ChartChecker._index_has_values(table)
            False
            >>> ChartChecker._index_has_values(table.set_axis(["2024", "2025"]))
            True
        """
        named = any(name is not None for name in data.index.names)
        return named or not pd.api.types.is_integer_dtype(data.index.dtype)

    def _check_numbers(self, place: int) -> Iterator[ChartProblem]:
        """Look for a column of numbers that are written as text.

        Datawrapper's own code was tried with each of these. ``"30%"`` and
        ``"3 000"`` are read as numbers. ``"$30"`` and ``"30m"`` are not, and
        ``"3,000"`` is read as 3 when nothing in the column shows that the comma
        does not start the decimals.

        Args:
            place: The column's place in the data, counted from 0.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(
            ...     title="Trips", data=[{"City": "Rome", "Trips": "3,000"}]
            ... )
            >>> [str(problem)[:36] for problem in ChartChecker(chart)._check_numbers(1)]
            ['data: The numbers in "Trips" have co']
        """
        if self.table is None:
            return
        name = self.table.header[place].strip()
        formats = self.chart._column_formats().get(name)
        if formats is not None and (formats.ignore or formats.type == "text"):
            return
        cells = self.table.column(place)
        if not cells:
            return
        if all(map(self.ONE_COMMA.fullmatch, cells)):
            if any("," in cell for cell in cells):
                yield ChartProblem(
                    "data",
                    f'The numbers in "{name}" have commas, such as "'
                    f'{next(cell for cell in cells if "," in cell)}". Datawrapper can '
                    "read that comma as the start of the decimals. Take the commas "
                    "out, and add them back with a number format.",
                )
            return
        marked = [cell for cell in cells if re.search(r"[^\d.,\s\u2212-]", cell)]
        if marked and all(map(self.WITH_UNIT.fullmatch, cells)):
            yield ChartProblem(
                "data",
                f'The numbers in "{name}" are text, such as "{marked[0]}", so they '
                "are not drawn. Keep only the number, and add the sign or unit back "
                "with a number format.",
            )

    def _names_a_column(self, name: str) -> bool:
        """Say whether a setting's value is the name of a column.

        Args:
            name: The setting's name.

        Returns:
            Whether it names one column or a list of them.

        Examples:
            >>> import datawrapper as dw
            >>> checker = ChartChecker(dw.BarChart(title="Trips"))
            >>> checker._names_a_column("label_column")
            True
            >>> checker._names_a_column("group_by_column")
            False
        """
        if name in self.NOT_COLUMNS:
            return False
        return name in self.COLUMNS or name.endswith("_column")

    def _check_columns(self) -> Iterator[ChartProblem]:
        """Look for settings that name a column the data does not have.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(
            ...     title="Trips",
            ...     data=[{"City": "Rome", "Trips": 5}],
            ...     bar_column="Trip",
            ... )
            >>> [problem.setting for problem in ChartChecker(chart)._check_columns()]
            ['bar_column']
        """
        if self.table is None:
            return
        columns = self._columns()
        before = set(self.opened_table.columns) if self.opened_table else set()
        for setting in self.settings:
            names: list[object] = []
            if self._names_a_column(setting.name):
                value = setting.value
                names = list(value) if isinstance(value, list) else [value]
            elif setting.path == "lines" and isinstance(setting.value, dict):
                names = list(setting.value)
            texts = [ChartTable.plain(name) for name in names if isinstance(name, str)]
            # Only a note's plot and a panel's column may name a panel of grouped data.
            panels = (
                self._panel_names()
                if setting.name == "plot" or setting.path.endswith("].column")
                else []
            )
            for name in filter(None, texts):
                if name in columns or name in panels or name in self.NO_COLUMN:
                    continue
                if self._is_left_over(name, set(columns), before):
                    continue
                yield ChartProblem(
                    setting.path,
                    f'"{name}" is not a column of the data.'
                    f"{self._did_you_mean(name, columns)} "
                    f"The columns are {self._quote(columns)}.",
                )

    def _check_color_names(self) -> Iterator[ChartProblem]:
        """Look for colors given to a name that is nowhere in the data.

        Some charts color columns and others color rows, so a name counts as found
        when it is a column or a cell.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.PieChart(
            ...     title="Trips",
            ...     data=[{"Kind": "Bus", "Trips": 5}],
            ...     color_category={"bus": "#c71e1d"},
            ... )
            >>> print(*ChartChecker(chart)._check_color_names())
            color_category: "bus" is not in the data, so its color is not used. Did you mean "Bus"?
        """
        given = getattr(self.chart, "color_category", None)
        if self.table is None or not isinstance(given, dict):
            return
        known = self.table.words | set(self.chart._computed_names())
        before = self.opened_table.words if self.opened_table else set()
        for name in given:
            plain = ChartTable.plain(name)
            if plain not in known and not self._is_left_over(plain, known, before):
                yield ChartProblem(
                    "color_category",
                    f'"{name}" is not in the data, so its color is not used.'
                    f"{self._did_you_mean(name, known)}",
                )

    def _check_colors(self) -> Iterator[ChartProblem]:
        """Look for text that is not a color.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.LineChart(title="Trips", base_color="c71e1d")
            >>> print(*ChartChecker(chart)._check_colors())
            base_color: "c71e1d" is not a color, so Datawrapper may draw nothing. Did you mean "#c71e1d"?
        """
        for setting in self.settings:
            if "color" not in setting.name or setting.path in self.NOT_COLORS:
                continue
            if self._names_a_column(setting.name) or not self._holds_colors(setting):
                continue
            value = setting.value
            colors: Iterable[object] = [value]
            if isinstance(value, dict):
                colors = value.values()
            elif isinstance(value, list):
                colors = value
            for color in colors:
                if not isinstance(color, str) or self._is_color(color):
                    continue
                hint = (
                    f' Did you mean "#{color}"?' if self._is_color(f"#{color}") else ""
                )
                hint = hint or self._did_you_mean(
                    color, self._listed("color_names.txt")
                )
                yield ChartProblem(
                    setting.path,
                    f'"{color}" is not a color, so Datawrapper may draw nothing.{hint}',
                )

    @staticmethod
    def _holds_colors(setting: GivenSetting) -> bool:
        """Say whether a setting with "color" in its name holds colors.

        Args:
            setting: The setting.

        Returns:
            ``False`` for settings about colors, such as ``color_key_position``.

        Examples:
            >>> ChartChecker._holds_colors(GivenSetting("base_color", "base_color", 1))
            True
            >>> place = GivenSetting("color_key_position", "color_key_position", "top")
            >>> ChartChecker._holds_colors(place)
            False
        """
        last = r"colors?|color2|color_(category|negative|positive|total|outline|y2)"
        return re.search(rf"(^|_)({last})$", setting.name) is not None

    def _is_color(self, text: str) -> bool:
        """Say whether Datawrapper can draw a text as a color.

        Args:
            text: The text.

        Returns:
            ``True`` for a color. Empty text counts, because it means the default.

        Examples:
            >>> import datawrapper as dw
            >>> checker = ChartChecker(dw.BarChart(title="Trips"))
            >>> [checker._is_color(text) for text in ("#c00", "red", "blurple")]
            [True, True, False]
        """
        plain = text.strip().lower()
        return (
            not plain
            or plain in self.COLOR_WORDS
            or plain in self._listed("color_names.txt")
            or self.COLOR.fullmatch(plain) is not None
        )

    def _check_formats(self) -> Iterator[ChartProblem]:
        """Look for number and date formats that Datawrapper does not understand.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.LineChart(title="Trips", y_grid_format=",.0f")
            >>> print(*ChartChecker(chart)._check_formats())
            y_grid_format: ",.0f" is a format from Python or D3. Datawrapper has its own, such as "0,0.[0]" for numbers and "YYYY" for dates. Use a name from dw.NumberFormat or dw.DateFormat.
        """
        small = self._only_shares()
        for setting in self.settings:
            value = setting.value
            if isinstance(value, Enum):
                value = value.value
            named_format = re.search(r"(^|_)format(_y2)?$", setting.name)
            if not named_format or not isinstance(value, str):
                continue
            if self.OTHER_FORMAT.fullmatch(value.strip()):
                yield ChartProblem(
                    setting.path,
                    f'"{value}" is a format from Python or D3. Datawrapper has its own, '
                    'such as "0,0.[0]" for numbers and "YYYY" for dates. Use a name '
                    "from dw.NumberFormat or dw.DateFormat.",
                )
            elif small and "%" in value and "0" in value:
                yield ChartProblem(
                    setting.path,
                    f'"{value}" adds a percent sign but does not multiply by 100, and '
                    "no number in the data is above 1. If they are shares, multiply "
                    "them by 100 first.",
                )

    def _only_shares(self) -> bool:
        """Say whether every number in the data is between -1 and 1.

        Returns:
            ``False`` also when there are no numbers or only whole ones, for charts
            that work out percentages by themselves, and when a column format
            multiplies the numbers.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.BarChart(
            ...     title="Share", data=[{"City": "Rome", "Share": 0.4}]
            ... )
            >>> ChartChecker(chart)._only_shares()
            True
        """
        works_out = bool(getattr(self.chart, "stack_percentages", False)) or (
            re.search("pie|donut", self.chart.chart_type) is not None
        )
        multiplied = any(
            str(getattr(item.number_divisor, "value", item.number_divisor))[:1] == "-"
            for item in self.chart._column_formats().values()
        )
        if self.table is None or works_out or multiplied:
            return False
        places = range(1, len(self.table.header))
        numbers = [value for place in places for value in self.table.numbers(place)]
        return all(abs(value) <= 1 for value in numbers) and any(
            value % 1 for value in numbers
        )

    def _check_ranges(self) -> Iterator[ChartProblem]:
        """Look for axis ranges that run from high to low.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.LineChart(title="Trips", custom_range_y=[100, 0])
            >>> print(*ChartChecker(chart)._check_ranges())
            custom_range_y: The range runs from 100 down to 0, which can turn the axis around. Write the lower number first, unless you want that.
        """
        for setting in self.settings:
            value = setting.value
            if not re.fullmatch(r"custom_range(_[xy]2?)?|[xy]_range", setting.name):
                continue
            if not isinstance(value, list | tuple) or len(value) != 2:
                continue
            low, high = (self._as_number(end) for end in value)
            if low is None or high is None or low < high:
                continue
            if low == high:
                message = f"The range starts and ends at {value[0]}."
            else:
                message = (
                    f"The range runs from {value[0]} down to {value[1]}, which can turn "
                    "the axis around. Write the lower number first, unless you want that."
                )
            yield ChartProblem(setting.path, message)

    @staticmethod
    def _as_number(value: object) -> float | None:
        """Read a number that may be written as text.

        Args:
            value: The value.

        Returns:
            The number, or ``None`` for anything else.

        Examples:
            >>> ChartChecker._as_number("5"), ChartChecker._as_number("2024-01-01")
            (5.0, None)
        """
        if isinstance(value, bool) or not isinstance(value, int | float | str):
            return None
        try:
            return float(value)
        except ValueError:
            return None

    def _check_notes(self) -> Iterator[ChartProblem]:
        """Look for text notes placed far outside the data.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.LineChart(
            ...     title="Trips",
            ...     data=[{"Year": 2024, "Bus": 5}, {"Year": 2025, "Bus": 6}],
            ...     text_annotations=[dw.TextAnnotation(text="Peak", x=2025, y=600)],
            ... )
            >>> print(*ChartChecker(chart)._check_notes())
            text_annotations[0].y: 600 is far outside the data, which runs from 0 to 6, so the note may not be seen.
        """
        if self.table is None:
            return
        chart_type = self.chart.chart_type
        spans: dict[str, tuple[float, float]] = {}
        values = self.table.series_span()
        if chart_type in self.VALUES_ON_Y and values:
            low, high = values
            top = max(high, 100.0) if chart_type in self.SHARES else high
            spans["y"] = (low, top)
        labels = self.table.numbers(0)
        if chart_type in self.DATES_ON_X and labels:
            spans["x"] = (min(labels), max(labels))
        for setting in self.settings:
            if not re.fullmatch(r"text_annotations\[\d+\]\.[xy]", setting.path):
                continue
            span = self._widen(spans.get(setting.name), setting.name)
            place = self._as_number(setting.value)
            if span is None or place is None:
                continue
            room = span[1] - span[0] or abs(span[1]) or 1.0
            if not span[0] - room <= place <= span[1] + room:
                yield ChartProblem(
                    setting.path,
                    f"{setting.value} is far outside the data, which runs from "
                    f"{span[0]:g} to {span[1]:g}, so the note may not be seen.",
                )

    def _widen(
        self, span: tuple[float, float] | None, axis: str
    ) -> tuple[float, float] | None:
        """Stretch the range of the data to the range set for the axis.

        Args:
            span: The lowest and highest value of the data.
            axis: ``"x"`` or ``"y"``.

        Returns:
            The range that is drawn, or ``None`` when ``span`` is.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.LineChart(title="Trips", custom_range_y=[0, 100])
            >>> ChartChecker(chart)._widen((2, 5), "y")
            (0.0, 100.0)
        """
        if span is None:
            return None
        ends = getattr(self.chart, f"custom_range_{axis}", None) or []
        numbers = [self._as_number(end) for end in ends]
        known = [number for number in numbers if number is not None]
        return min([span[0], *known]), max([span[1], *known])

    def _check_basemap(self) -> Iterator[ChartProblem]:
        """Look for a base map that Datawrapper does not have.

        The names come from a list that is part of this package.

        Returns:
            The problems found.

        Examples:
            >>> import datawrapper as dw
            >>> chart = dw.ChoroplethMap(title="States", basemap="us-state")
            >>> [problem.setting for problem in ChartChecker(chart)._check_basemap()]
            ['basemap']
        """
        name = getattr(self.chart, "basemap", None)
        if (
            name in (None, "", "custom_upload")
            or getattr(self.chart, "custom_basemap", None) is not None
        ):
            return
        known = self._listed("basemap_names.txt")
        if name not in known:
            yield ChartProblem(
                "basemap",
                f'"{name}" is not in the list of base maps that came with this version '
                f"of the library.{self._did_you_mean(name, known)} "
                "dw.Datawrapper().get_basemaps() has the newest list.",
            )
