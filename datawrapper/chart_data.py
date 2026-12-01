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
        """
        return pd.read_csv(StringIO(text), sep=self.guess_delimiter(text))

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
