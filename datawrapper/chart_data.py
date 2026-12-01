"""Read the data of a Datawrapper chart.

Datawrapper stores a chart's data as the text that was uploaded. The API returns
that text as it is, in whichever of four delimiters it was written. This module
turns that text into a DataFrame.
"""

from __future__ import annotations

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
        sniff_lines: How many lines from the start of the data are looked at when
            guessing the delimiter. Large data is not read in full for this.

    Examples:
        >>> reader = ChartDataReader()
        >>> reader.read("Year;Rate\n2020;1.5\n2021;2.3\n")["Rate"].tolist()
        [1.5, 2.3]
        >>> reader.read("City\t2026\nBogotá\t58.4\n").columns.tolist()
        ['City', '2026']
    """

    #: The delimiters Datawrapper accepts for chart data.
    DELIMITERS: ClassVar[tuple[str, ...]] = (",", ";", "\t", "|")

    sniff_lines: int = 1000

    def read(self, text: str) -> pd.DataFrame:
        r"""Parse the text of a chart's data into a DataFrame.

        Columns with a blank header are named "X.1", "X.2", ... as Datawrapper
        names them in a chart's settings (``axes``, ``column-format``), instead
        of pandas' "Unnamed: <position>".

        Args:
            text: The chart data as returned by the API, in any of the
                delimiters Datawrapper accepts.

        Returns:
            The data as a DataFrame, with types inferred by pandas.

        Raises:
            pandas.errors.EmptyDataError: If ``text`` has no data.
            pandas.errors.ParserError: If ``text`` cannot be split into rows.

        Examples:
            >>> ChartDataReader().read("a,b\n1,2\n").to_dict("records")
            [{'a': 1, 'b': 2}]
            >>> ChartDataReader().read(
            ...     "\t1950\t2017\nAfrica\t228\t1256\n"
            ... ).columns.tolist()
            ['X.1', '1950', '2017']
        """
        sep = self.guess_delimiter(text)
        df = pd.read_csv(StringIO(text), sep=sep)
        names = self._names_with_blanks_marked(text, sep, df.columns)
        df.columns = self.name_blank_columns(names)
        return df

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
        return dialect.delimiter if dialect and dialect.delimiter else ","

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
