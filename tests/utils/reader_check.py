"""The check that the chart data reader agrees with the older parser.

The sample tests and ``scripts/capture_sample.py`` both use this, so a sample that
will fail the test is found when it is captured.
"""

from __future__ import annotations

import re
from io import StringIO

import pandas as pd

from datawrapper.chart_data import ChartDataReader


def reader_difference(text: str) -> str | None:
    r"""Say how ``ChartDataReader`` and the older parser read a table differently.

    The older parser is ``pandas.read_csv`` with ``sep=None`` and the python engine.
    The two must agree on column names (a blank header is named by the reader, so
    the older parser's ``Unnamed: N`` is renamed first), column types, gaps and
    values. A real chart can fail this when its header is tab separated and the
    older parser's sniffer misreads it.

    Args:
        text: The text of a chart's data table.

    Returns:
        ``None`` when both read the table the same way, otherwise a short plain
        sentence saying what differs. A table one of them cannot read at all is
        also reported.

    Example:
        >>> reader_difference("a,b\n1,2\n3,4\n") is None
        True
        >>> reader_difference("a,b\n1,2\n3,4\n")
        >>> isinstance(reader_difference(""), str)
        True
    """
    try:
        previous = pd.read_csv(StringIO(text), sep=None, engine="python")
    except Exception as error:
        return f"the older parser cannot read it ({error})"
    try:
        frame = ChartDataReader().read(text)
    except Exception as error:
        return f"the chart data reader cannot read it ({error})"
    previous.columns = ChartDataReader.name_blank_columns(
        [
            "" if re.fullmatch(r"Unnamed: \d+", str(name)) else str(name)
            for name in previous.columns
        ]
    )
    if list(frame.columns) != list(previous.columns):
        return (
            f"the reader finds columns {list(frame.columns)} but the older parser "
            f"finds {list(previous.columns)}"
        )
    if frame.dtypes.tolist() != previous.dtypes.tolist():
        return "the reader and the older parser give the columns different types"
    try:
        pd.testing.assert_frame_equal(frame.isna(), previous.isna())
        pd.testing.assert_frame_equal(
            frame.astype(object).where(frame.notna(), None),
            previous.astype(object).where(previous.notna(), None),
        )
    except AssertionError:
        return "the reader and the older parser read different values"
    return None
