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
