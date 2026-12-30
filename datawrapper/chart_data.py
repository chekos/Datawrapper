"""Read the data of a Datawrapper chart.

Datawrapper stores a chart's data as the text that was uploaded. The API returns
that text as it is, in whichever of four delimiters it was written. This module
turns that text into a DataFrame.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from io import StringIO
from itertools import islice
from typing import ClassVar

import clevercsv
import pandas as pd


@dataclass(frozen=True)
class ChartDataReader:
    r"""Reads the CSV text of a chart's data the way Datawrapper does.

    Datawrapper accepts comma, semicolon, tab and pipe separated data, and its
    editor stores data pasted from a spreadsheet as tab separated. The reader
    guesses which delimiter was used, so data in any of them loads the same way.

    Attributes:
        keep_text: Keep the text of the cells, for data that will be uploaded
            again. Only empty cells are missing values (not "NA" or "N/A"), and
            a column stays text if any cell has a leading or trailing space or a
            leading zero, so codes such as "05001" and labels such as "2025 "
            come back as written. Other numeric columns are read as numbers, so
            a number can come back written another way ("20.50" as "20.5",
            "10" as "10.0" next to a blank cell); the chart draws the same.
            ``BaseChart.get()`` uses it, because ``update()`` uploads the data it
            read.
        exact: Keep every row and every cell exactly as written, for data where
            a row's position matters, such as a table's. A blank line is read as
            a row of empty cells, and a column becomes numeric only when every
            cell writes back as the same text ("Inf" and "20.50" stay text). A
            whole-number column with empty cells is read as ``Int64``. It takes
            the place of ``keep_text``.
        sniff_lines: How many lines from the start of the data are looked at when
            guessing the delimiter. Large data is not read in full for this.

    Examples:
        >>> reader = ChartDataReader()
        >>> reader.read("Year;Rate\n2020;1.5\n2021;2.3\n")["Rate"].tolist()
        [1.5, 2.3]
        >>> reader.read("City\t2026\nBogotá\t58.4\n").columns.tolist()
        ['City', '2026']
        >>> keeping = ChartDataReader(keep_text=True)
        >>> keeping.read("Code,Value\n05001,3\n")["Code"].tolist()
        ['05001']
        >>> exact = ChartDataReader(exact=True)
        >>> exact.read("Year,Rate\n\n2020,Inf\n")["Rate"].tolist()
        [nan, 'Inf']
    """

    #: The delimiters Datawrapper accepts for chart data.
    DELIMITERS: ClassVar[tuple[str, ...]] = (",", ";", "\t", "|")

    #: Text a number would not write back the same way:
    #: a leading or trailing space, or a leading zero before another digit ("05001").
    _TEXT_A_NUMBER_WOULD_CHANGE: ClassVar[re.Pattern[str]] = re.compile(
        r"\s.*|.*\s|[+-]?0\d.*"
    )

    keep_text: bool = False
    exact: bool = False
    sniff_lines: int = 1000

    def read(self, text: str) -> pd.DataFrame:
        r"""Parse the text of a chart's data into a DataFrame.

        Columns with a blank header are named "X.1", "X.2", ... as Datawrapper
        names them in a chart's settings (``axes``, ``column-format``), instead
        of pandas' "Unnamed: <position>".

        A chart that has no data yet, which Datawrapper returns as empty text, is
        read as an empty DataFrame.

        Args:
            text: The chart data as returned by the API, in any of the
                delimiters Datawrapper accepts.

        Returns:
            The data as a DataFrame, with types inferred by pandas, or with the
            text kept when ``keep_text`` or ``exact`` is true.

        Raises:
            pandas.errors.ParserError: If ``text`` cannot be split into rows.

        Examples:
            >>> ChartDataReader().read("a,b\n1,2\n").to_dict("records")
            [{'a': 1, 'b': 2}]
            >>> ChartDataReader().read("").empty
            True
            >>> ChartDataReader().read(
            ...     "\t1950\t2017\nAfrica\t228\t1256\n"
            ... ).columns.tolist()
            ['X.1', '1950', '2017']
        """
        if not text.strip():
            return pd.DataFrame()
        sep = self.guess_delimiter(text)
        if self.exact:
            # Blank lines before the header are not rows of the data.
            text = text.lstrip("\r\n")
            df = self._read_exact(text, sep)
        elif self.keep_text:
            df = self._read_keeping_text(text, sep)
        else:
            df = pd.read_csv(StringIO(text), sep=sep)
        names = self._names_with_blanks_marked(text, sep, df.columns)
        df.columns = self.name_blank_columns(names)
        return df

    def _read_keeping_text(self, text: str, sep: str) -> pd.DataFrame:
        r"""Read the data as text, making a column numeric only if that is safe.

        Everything is read as text, where only empty cells are missing. A column
        becomes numeric when it has no cell with a leading or trailing space or a
        leading zero, so codes and labels like those stay text. A numeric column
        can still write a number another way ("20.50" as "20.5").
        Long decimals are parsed with ``astype(float)``, which is exact, where
        pandas' default float parser is off by one unit in the last place on
        some of them.

        Args:
            text: The chart data.
            sep: The delimiter of ``text``.

        Returns:
            The data as a DataFrame with the text of the cells kept.

        Raises:
            pandas.errors.EmptyDataError: If ``text`` has no data.
            pandas.errors.ParserError: If ``text`` cannot be split into rows.

        Examples:
            >>> df = ChartDataReader()._read_keeping_text("Code,N\n05001,3\n", ",")
            >>> df["Code"].tolist(), df["N"].tolist()
            (['05001'], [3])
        """
        df = pd.read_csv(
            StringIO(text), sep=sep, dtype=str, keep_default_na=False, na_values=[""]
        )
        for column in df.columns:
            values = df[column].dropna()
            if values.str.fullmatch(self._TEXT_A_NUMBER_WOULD_CHANGE).any():
                continue
            numbers = pd.to_numeric(df[column], errors="coerce")
            if numbers.notna().sum() == len(values):
                # to_numeric can be off by the last digit on long decimals;
                # astype(float) parses them exactly.
                df[column] = (
                    numbers
                    if pd.api.types.is_integer_dtype(numbers)
                    else df[column].astype(float)
                )
        return df

    def _read_exact(self, text: str, sep: str) -> pd.DataFrame:
        r"""Read every row and cell as written.

        Args:
            text: The chart data, starting with its header row.
            sep: The delimiter of ``text``.

        Returns:
            The data as a DataFrame, with a row for every line after the header
            (blank ones too). A column is numeric only if writing it out gives
            back the same text.

        Raises:
            pandas.errors.EmptyDataError: If ``text`` has no data.
            pandas.errors.ParserError: If ``text`` cannot be split into rows.

        Examples:
            >>> df = ChartDataReader()._read_exact("N,M\n1,1.50\n\n2,2\n", ",")
            >>> str(df["N"].dtype), df["M"].tolist()
            ('Int64', ['1.50', nan, '2'])
        """
        df = pd.read_csv(
            StringIO(text),
            sep=sep,
            dtype=str,
            keep_default_na=False,
            na_values=[""],
            skip_blank_lines=False,
        )
        for column in df.columns:
            numbers = self._as_numbers(df[column].dropna())
            if numbers is None:
                continue
            if len(numbers) < len(df) and pd.api.types.is_integer_dtype(numbers):
                # Reindexing plain integers with gaps promotes them to floats,
                # which can round large IDs. Preserve the sign and empty cells.
                unsigned = pd.api.types.is_unsigned_integer_dtype(numbers)
                numbers = numbers.astype("UInt64" if unsigned else "Int64")
            df[column] = numbers.reindex(df.index)
        return df

    @staticmethod
    def _as_numbers(values: pd.Series) -> pd.Series | None:
        """Turn text into numbers, only if the numbers write back as that text.

        Args:
            values: The cells of a column that are not empty.

        Returns:
            The numbers, or ``None`` when any cell would be written differently.

        Examples:
            >>> ChartDataReader._as_numbers(pd.Series(["1.5", "2.0"])).tolist()
            [1.5, 2.0]
            >>> ChartDataReader._as_numbers(pd.Series(["Inf"])) is None
            True
        """
        numbers = pd.Series(pd.to_numeric(values, errors="coerce"))
        if values.empty or numbers.isna().any():
            return None
        if not pd.api.types.is_integer_dtype(numbers):
            # astype(float) parses long decimals exactly; to_numeric may not.
            numbers = pd.Series(values.astype(float))
        return numbers if numbers.astype(str).tolist() == values.tolist() else None

    def _written_headers(self, text: str, sep: str) -> list[str]:
        r"""Read what the header row of the data says.

        Args:
            text: The chart data.
            sep: The delimiter of ``text``.

        Returns:
            The cells of the header row as written, with blank cells as empty
            text.

        Raises:
            pandas.errors.EmptyDataError: If ``text`` has no data.

        Examples:
            >>> ChartDataReader()._written_headers("a,,c\n1,2,3\n", ",")
            ['a', '', 'c']
        """
        row = pd.read_csv(
            StringIO(text),
            sep=sep,
            header=None,
            nrows=1,
            dtype=str,
            keep_default_na=False,
        )
        return [str(cell) for cell in row.iloc[0]]

    def _names_with_blanks_marked(
        self, text: str, sep: str, pandas_names: pd.Index
    ) -> list[str]:
        r"""Take pandas' column names, but make a header the file left blank ''.

        pandas calls a blank header "Unnamed: <position>", which a real column can
        be called too, so the file's own header row decides what is blank.

        Args:
            text: The chart data.
            sep: The delimiter of ``text``.
            pandas_names: The column names pandas gave the parsed data.

        Returns:
            The column names, with an empty string where the header was blank.

        Raises:
            pandas.errors.EmptyDataError: If ``text`` has no data.

        Examples:
            >>> reader = ChartDataReader()
            >>> names = pd.Index(["Unnamed: 3", "Unnamed: 1", "c"])
            >>> reader._names_with_blanks_marked("Unnamed: 3,,c\n1,2,3\n", ",", names)
            ['Unnamed: 3', '', 'c']
        """
        names = []
        # strict=False: when the data rows are wider than the header, pandas uses
        # the first column as the row index, so there can be fewer names.
        for written, from_pandas in zip(
            self._written_headers(text, sep), pandas_names, strict=False
        ):
            is_blank = written.strip() == ""
            names.append("" if is_blank else str(from_pandas))
        return names

    def guess_delimiter(self, text: str) -> str:
        r"""Guess the delimiter of chart data.

        Uses `CleverCSV <https://github.com/alan-turing-institute/CleverCSV>`_,
        which scores each candidate by how regular the rows and cells look. It
        copes with tab-separated data whose rows end in different numbers of
        empty cells (where ``csv.Sniffer`` fails) and with commas inside labels.
        Only the four delimiters Datawrapper accepts are considered, and only
        the first ``sniff_lines`` lines are read.

        Args:
            text: The chart data.

        Returns:
            The delimiter, or a comma when none of the candidates stands out, as
            happens with a single column of data.

        Examples:
            >>> reader = ChartDataReader()
            >>> reader.guess_delimiter("Event;Days before the vote\nA;-431\nB;12\n")
            ';'
            >>> reader.guess_delimiter(
            ...     "City\tPopulation, 2020\nParis\t2.1\nRome\t2.8\n"
            ... )
            '\t'
            >>> reader.guess_delimiter("Party\nLabour\nTory\n")
            ','
        """
        sample = "".join(islice(StringIO(text), self.sniff_lines))
        if not sample.strip():
            return ","
        dialect = clevercsv.Sniffer().sniff(sample, delimiters=self.DELIMITERS)
        return (
            dialect.delimiter
            if dialect and dialect.delimiter not in (None, "")
            else ","
        )

    @staticmethod
    def name_blank_columns(names: list[str]) -> list[str]:
        """Name columns with a blank header as Datawrapper does.

        Datawrapper's own CSV parser (``makeColumns`` in chart-core's
        ``dw/dataset/delimited.js``) gives each blank header, from left to right,
        the first of "X.1", "X.2", ... not taken by an earlier column, and adds a
        number to a header an earlier column already took. Chart settings such as
        ``axes`` refer to columns by those names.

        Args:
            names: Column names, where a blank header is an empty string or one
                of only spaces.

        Returns:
            The names with blank headers replaced, other names unchanged unless
            an earlier blank header took them.

        Examples:
            >>> ChartDataReader.name_blank_columns(["", "1950", ""])
            ['X.1', '1950', 'X.2']
            >>> ChartDataReader.name_blank_columns(["X.1", "X.2", "", "X.3"])
            ['X.1', 'X.2', 'X.3', 'X.31']
            >>> ChartDataReader.name_blank_columns(["Unnamed: 3", ""])
            ['Unnamed: 3', 'X.1']
        """
        taken: set[str] = set()
        result = []
        for name in names:
            if not name.strip():
                base, suffix = "X.", 1
            else:
                base, suffix = name, None
            while base + str(suffix or "") in taken:
                suffix = (suffix or 0) + 1
            taken.add(base + str(suffix or ""))
            result.append(base + str(suffix or ""))
        return result
