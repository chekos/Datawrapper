"""ChartDataReader on the data of real charts stored in tests/samples.

The samples are comma and tab separated, which the old parser
(``sep=None`` with the python engine) already read correctly. ChartDataReader
must read them the same way, so sniffing more delimiters changes nothing
for data that loaded before.
"""

import json
import re
from io import StringIO
from pathlib import Path

import pandas as pd
import pytest

from datawrapper import BaseChart
from datawrapper.chart_data import ChartDataReader

SAMPLES_DIR = Path(__file__).parent.parent / "samples"
SAMPLE_CSVS = sorted(SAMPLES_DIR.glob("*/*.csv"))


@pytest.mark.parametrize(
    "path", SAMPLE_CSVS, ids=[f"{p.parent.name}/{p.stem}" for p in SAMPLE_CSVS]
)
def test_reader_matches_previous_parser(path):
    text = path.read_text(encoding="utf-8")
    previous = pd.read_csv(StringIO(text), sep=None, engine="python")
    df = ChartDataReader().read(text)
    # Only blank headers are named differently ("Unnamed: 0" becomes "X.1").
    previous.columns = ChartDataReader.name_blank_columns(
        [
            "" if re.fullmatch(r"Unnamed: \d+", str(name)) else str(name)
            for name in previous.columns
        ]
    )
    assert list(df.columns) == list(previous.columns)
    assert df.dtypes.tolist() == previous.dtypes.tolist()
    # The python engine marks blank text cells None and the C engine NaN;
    # both are missing values, so compare the gaps and then the values.
    pd.testing.assert_frame_equal(df.isna(), previous.isna())
    pd.testing.assert_frame_equal(
        df.astype(object).where(df.notna(), None),
        previous.astype(object).where(previous.notna(), None),
    )


def test_blank_header_matches_the_chart_settings():
    """The population chart's first column has no header; its axes call it X.1."""
    text = (SAMPLES_DIR / "area" / "population.csv").read_text(encoding="utf-8")
    with (SAMPLES_DIR / "area" / "population.json").open(encoding="utf-8") as f:
        metadata = json.load(f)["chart"]["crdt"]["data"]["metadata"]
    assert metadata["axes"]["x"] == "X.1"
    assert ChartDataReader().read(text).columns[0] == "X.1"


def test_samples_found():
    assert len(SAMPLE_CSVS) > 0


def cells(text, sep=","):
    """The cells of a CSV as written, blank cells as empty strings."""
    return pd.read_csv(StringIO(text), sep=sep, dtype=str, keep_default_na=False)


@pytest.mark.parametrize(
    "path", SAMPLE_CSVS, ids=[f"{p.parent.name}/{p.stem}" for p in SAMPLE_CSVS]
)
def test_fetched_chart_data_uploads_back_unchanged(path):
    """BaseChart.get() reads the data that update() uploads again.

    Every cell must come back as the same text, or as the same number written
    another way ("100" as "100.0", "244.000" as "244.0").
    """
    text = path.read_text(encoding="utf-8")
    df = BaseChart.deserialize_data(text)
    uploaded = cells(df.to_csv(index=False, encoding="utf-8"))
    original = cells(text, sep=ChartDataReader().guess_delimiter(text))
    assert uploaded.shape == original.shape
    changed = [
        (before, after)
        for before, after in zip(
            original.to_numpy().ravel(), uploaded.to_numpy().ravel(), strict=True
        )
        if before != after and not same_number(before, after)
    ]
    assert changed == []


def same_number(before, after):
    """Both cells are plain numbers of equal value.

    float() would also accept "05001" for "5001" and "2025 " for "2025", which
    are exactly the changes this test must catch, so cells with a leading zero
    or a space at either end never count as the same number.
    """
    written_differently = re.compile(r"\s.*|.*\s|[+-]?0\d.*")
    if written_differently.fullmatch(before) or written_differently.fullmatch(after):
        return False
    try:
        return float(before) == float(after)
    except ValueError:
        return False


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ("100", "100.0", True),
        ("05001", "5001", False),
        ("2025 ", "2025", False),
        ("NA", "", False),
    ],
)
def test_same_number(before, after, expected):
    assert same_number(before, after) is expected
