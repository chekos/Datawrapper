"""Tests for ChartDataReader, which parses chart data the way Datawrapper stores it."""

from importlib import metadata
from io import StringIO
from unittest.mock import Mock, patch

import pandas as pd
import pytest

from datawrapper import BaseChart, Datawrapper
from datawrapper.chart_data import ChartDataReader

READER = ChartDataReader()


def test_comma():
    df = READER.read("Party,Seats\nA,24\nB,18\n")
    assert list(df.columns) == ["Party", "Seats"]
    assert df["Seats"].tolist() == [24, 18]


def test_semicolon_with_decimal_commas():
    """Spreadsheets in many locales export semicolon-separated CSV with decimal commas."""
    df = READER.read("Year;Rate\n2020;1,5\n2021;2,3\n")
    assert list(df.columns) == ["Year", "Rate"]
    assert df["Rate"].tolist() == ["1,5", "2,3"]


def test_semicolon_with_spaces_in_header():
    """Sniffing only the header line picked a wrong delimiter for this range plot data."""
    text = (
        "Event;Days before the vote;Vote day;Actor\n"
        "Brazil · 40 % tariff;-431;0;US government\n"
        "Brazil · Sanction;-354;0;US government\n"
    )
    df = READER.read(text)
    assert list(df.columns) == ["Event", "Days before the vote", "Vote day", "Actor"]
    assert df["Days before the vote"].tolist() == [-431, -354]


def test_tab():
    """The Datawrapper editor stores data pasted from a spreadsheet as TSV."""
    df = READER.read("City\t2022\t2026\nBogotá\t61.2\t58.4\nCali\t47.3\t52.1\n")
    assert list(df.columns) == ["City", "2022", "2026"]
    assert df["2026"].tolist() == [58.4, 52.1]


def test_quoted_commas_stay_in_their_cell():
    df = READER.read('Group,Victims\nTeens,"7,649"\n"Early; childhood","3,207"\n')
    assert list(df.columns) == ["Group", "Victims"]
    assert df["Victims"].tolist() == ["7,649", "3,207"]
    assert df["Group"].tolist() == ["Teens", "Early; childhood"]


def test_single_column_falls_back_to_comma():
    df = READER.read("Value\n3\n2\n")
    assert list(df.columns) == ["Value"]
    assert df["Value"].tolist() == [3, 2]


def test_blank_headers_get_datawrapper_names():
    """Settings such as axes refer to blank-header columns as X.1, X.2, ..."""
    df = READER.read("Item,,\nFunding,10,62%\nDebt,5,24%\n")
    assert list(df.columns) == ["Item", "X.1", "X.2"]


def test_blank_headers_are_numbered_in_order_not_by_position():
    """A donut whose axes.slices is "X.2" means the second blank column."""
    df = READER.read("\tShare\t\t\nA\t1\t2\t3\n")
    assert list(df.columns) == ["X.1", "Share", "X.2", "X.3"]


def test_whitespace_header_is_blank():
    df = READER.read("Item;  ;Value\nA;1;2\n")
    assert list(df.columns) == ["Item", "X.1", "Value"]


def test_header_taken_by_a_blank_column_gets_a_number():
    """Datawrapper's parser names the later "X.3" header "X.31"."""
    df = READER.read("X.1,X.2,,X.3\n1,2,3,4\n")
    assert list(df.columns) == ["X.1", "X.2", "X.3", "X.31"]


def test_a_column_really_named_unnamed_keeps_its_name():
    """pandas calls a blank header "Unnamed: 3", but a real column can have that name."""
    assert list(READER.read("Unnamed: 3,b\n1,2\n").columns) == ["Unnamed: 3", "b"]
    assert list(READER.read("Unnamed: 1,,b\n1,2,3\n").columns) == [
        "Unnamed: 1",
        "X.1",
        "b",
    ]


def test_name_blank_columns():
    names = ChartDataReader.name_blank_columns(["", "a", "  ", "Unnamed: 0", "X.1"])
    assert names == ["X.1", "a", "X.2", "Unnamed: 0", "X.11"]


def test_deserialize_data_guesses_the_delimiter():
    df = BaseChart.deserialize_data("a;b\n1;2\n")
    assert list(df.columns) == ["a", "b"]


def test_client_get_parses_semicolon_csv_responses():
    with patch("datawrapper.__main__.r.get") as mock_get:
        mock_response = Mock()
        mock_response.ok = True
        mock_response.headers = {"content-type": "text/csv; charset=utf-8"}
        mock_response.text = "a;b\n1;2\n3;4\n"
        mock_get.return_value = mock_response

        dw = Datawrapper(access_token="test_token")
        df = dw.get("https://api.datawrapper.de/v3/charts/abc12/data")

    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == ["a", "b"]
    assert df["b"].tolist() == [2, 4]


@pytest.mark.parametrize(
    ("text", "columns"),
    [
        pytest.param(
            "City\tPopulation, 2020, estimate\nParis\t2.1\nRome\t2.8\n",
            ["City", "Population, 2020, estimate"],
            id="tab, header has commas",
        ),
        pytest.param(
            "a\tb\tc\n1\t2\n3\n4\t5\t6\n",
            ["a", "b", "c"],
            id="tab, rows end in different numbers of empty cells",
        ),
        pytest.param(
            "name\tnote\nA\tred, green, blue, pink\nB\tx, y, z, w\nC\tone, two, three, four\n",
            ["name", "note"],
            id="tab, long notes full of commas",
        ),
        pytest.param(
            "year\tvalue\n2019\t1,000\n2020\t2,000\n2021\t3,000\n",
            ["year", "value"],
            id="tab, thousands separators",
        ),
        pytest.param("a|b|c\n1|2|3\n4|5|6\n", ["a", "b", "c"], id="pipe"),
        pytest.param(
            'a,b\n"x;y;z",2\n"p;q",3\n', ["a", "b"], id="comma, quoted semicolons"
        ),
        pytest.param(
            "Region,Widgets 2023,Widgets 2024\nNorth,120,135\nSouth,85,90\n",
            ["Region", "Widgets 2023", "Widgets 2024"],
            id="comma, spaces in header",
        ),
        pytest.param("a,b,c\n", ["a", "b", "c"], id="header only"),
    ],
)
def test_delimiter_is_guessed_for_tricky_data(text, columns):
    """Cases that a header-only count or the standard library sniffer get wrong."""
    assert list(READER.read(text).columns) == columns


def test_delimiter_is_guessed_from_the_first_lines_of_large_data():
    """Only the start of large data is read to guess, and the answer still holds."""
    rows = "\n".join(f"item {i}\t{i}\tsome, notes" for i in range(5000))
    df = READER.read("name\tvalue\tnote\n" + rows + "\n")
    assert list(df.columns) == ["name", "value", "note"]
    assert len(df) == 5000


@pytest.mark.parametrize("text", ["", "\n", "  \n \t\n"])
@pytest.mark.parametrize("reader", [READER, ChartDataReader(keep_text=True)])
def test_a_chart_with_no_data_reads_as_an_empty_table(reader, text):
    """Datawrapper returns empty text for a chart that has no data yet."""
    df = reader.read(text)
    assert isinstance(df, pd.DataFrame)
    assert df.empty
    assert list(df.columns) == []


def test_header_only_data_keeps_its_columns():
    df = READER.read("a,b\n")
    assert list(df.columns) == ["a", "b"]
    assert len(df) == 0


def test_chardet_stays_below_6_for_requests():
    """clevercsv needs chardet, and requests warns on import with chardet 6 or newer."""
    assert int(metadata.version("chardet").split(".")[0]) < 6


@pytest.mark.parametrize(
    ("text", "delimiter"),
    [
        ("a,b\n1,2\n", ","),
        ("a;b\n1;2\n", ";"),
        ("a\tb\n1\t2\n", "\t"),
        ("a|b\n1|2\n", "|"),
        ("City\tPopulation, 2020, estimate\nParis\t2.1\nRome\t2.8\n", "\t"),
        ("Party\nLabour\nTory\n", ","),
        ("", ","),
        ("\n\n", ","),
    ],
)
def test_guess_delimiter(text, delimiter):
    assert READER.guess_delimiter(text) == delimiter


def test_sniff_lines_limits_how_much_is_read():
    """With one line to go on, the guess comes from the header alone."""
    text = "a;b\n" + "1,2,3,4\n" * 50
    assert ChartDataReader(sniff_lines=1).guess_delimiter(text) == ";"


KEEP_TEXT = ChartDataReader(keep_text=True)


def test_codes_with_leading_zeros_stay_text():
    df = KEEP_TEXT.read("Code,Town,Value\n05001,Medellin,3\n11001,Bogota,4\n")
    assert df["Code"].tolist() == ["05001", "11001"]
    assert df["Value"].tolist() == [3, 4]


def test_labels_with_spaces_stay_text():
    """A chart's settings refer to the label as written, trailing space included."""
    df = KEEP_TEXT.read("Year|Births\n2025 |441537\n2026 |253175\n")
    assert df["Year"].tolist() == ["2025 ", "2026 "]
    assert df["Births"].tolist() == [441537, 253175]


def test_only_empty_cells_are_missing():
    df = KEEP_TEXT.read("Name,Note,Value\nA,N/A,1\nB,NA,\n")
    assert df["Note"].tolist() == ["N/A", "NA"]
    assert df["Value"].iloc[0] == 1
    assert pd.isna(df["Value"].iloc[1])


def test_default_read_is_unchanged():
    """Without keep_text, pandas' usual types and missing values apply."""
    df = READER.read("Code,Note\n05001,NA\n11001,x\n")
    assert df["Code"].tolist() == [5001, 11001]
    assert pd.isna(df["Note"].iloc[0])


def test_deserialize_data_keeps_text():
    df = BaseChart.deserialize_data("Code;Note\n05001;NA\n")
    assert df.iloc[0].tolist() == ["05001", "NA"]


def csv_response(text):
    response = Mock()
    response.ok = True
    response.headers = {"content-type": "text/csv; charset=utf-8"}
    response.text = text
    return response


def test_client_get_stays_typed():
    """Datawrapper.get() keeps pandas' types unless it is given a reader that does not."""
    with patch(
        "datawrapper.__main__.r.get", return_value=csv_response("a\n05001\nNA\n")
    ):
        df = Datawrapper(access_token="test_token").get("https://example.test/data")
    assert df["a"].iloc[0] == 5001
    assert pd.isna(df["a"].iloc[1])


def test_client_uses_the_reader_it_is_given():
    with patch(
        "datawrapper.__main__.r.get", return_value=csv_response("a\n05001\nNA\n")
    ):
        client = Datawrapper(access_token="test_token", data_reader=KEEP_TEXT)
        df = client.get("https://example.test/data")
    assert df["a"].tolist() == ["05001", "NA"]


def test_chart_get_keeps_text():
    metadata = {"id": "abc12", "type": "d3-bars", "title": "", "metadata": {}}

    def fake_get(url, **kwargs):
        if url.endswith("/data"):
            return csv_response("Code,Value\n05001,3\n")
        response = Mock()
        response.ok = True
        response.headers = {"content-type": "application/json"}
        response.json.return_value = metadata
        return response

    with patch("datawrapper.__main__.r.get", side_effect=fake_get):
        chart = BaseChart.get("abc12", access_token="test_token")
    assert chart.data.iloc[0].tolist() == ["05001", 3]


MESSY = (
    "county,fips,label,population,rate\n"
    "A,05001,2025 ,1200,20.50\n"
    "B,05002,2026 ,NA,3.10\n"
    "C,11001,2027 ,3000,7\n"
)


def test_messy_chart_data_is_uploaded_back_as_it_was_read():
    """Codes, padded labels and NA survive BaseChart.get() then update()."""
    metadata_response = {"id": "abc12", "type": "d3-bars", "title": "", "metadata": {}}

    def fake_get(url, **kwargs):
        if url.endswith("/data"):
            return csv_response(MESSY)
        response = Mock()
        response.ok = True
        response.headers = {"content-type": "application/json"}
        response.json.return_value = metadata_response
        return response

    with patch("datawrapper.__main__.r.get", side_effect=fake_get):
        chart = BaseChart.get("abc12", access_token="test_token")

    assert chart.data["fips"].tolist() == ["05001", "05002", "11001"]
    assert chart.data["label"].tolist() == ["2025 ", "2026 ", "2027 "]
    assert chart.data["population"].tolist() == ["1200", "NA", "3000"]

    # update() uploads chart.serialize_data(). Every column is the same text,
    # except the number column, whose numbers are written another way.
    uploaded = pd.read_csv(
        StringIO(chart.serialize_data()), dtype=str, keep_default_na=False
    )
    original = pd.read_csv(StringIO(MESSY), dtype=str, keep_default_na=False)
    text_columns = ["county", "fips", "label", "population"]
    assert uploaded[text_columns].equals(original[text_columns])
    assert [float(value) for value in uploaded["rate"]] == [20.5, 3.1, 7.0]


def test_chart_get_on_a_chart_with_no_data_returns_an_empty_table():
    metadata = {"id": "abc12", "type": "d3-bars", "title": "New", "metadata": {}}

    def fake_get(url, **kwargs):
        if url.endswith("/data"):
            return csv_response("")
        response = Mock()
        response.ok = True
        response.headers = {"content-type": "application/json"}
        response.json.return_value = metadata
        return response

    with patch("datawrapper.__main__.r.get", side_effect=fake_get):
        chart = BaseChart.get("abc12", access_token="test_token")
    assert chart.title == "New"
    assert chart.data.empty
    # update() uploads data only when there is some, so it cannot wipe a chart
    assert chart.serialize_data() is None


def test_client_get_on_a_chart_with_no_data_returns_an_empty_table():
    with patch("datawrapper.__main__.r.get", return_value=csv_response("")):
        df = Datawrapper(access_token="test_token").get("https://example.test/data")
    assert isinstance(df, pd.DataFrame)
    assert df.empty


@pytest.mark.parametrize("key", ["-9223372036854775808", "18446744073709551615"])
def test_exact_reader_keeps_large_integers_next_to_empty_cells(key: str) -> None:
    text = f"Key,Label\n,missing\n{key},present\n"
    frame = ChartDataReader(exact=True).read(text)

    assert pd.isna(frame.loc[0, "Key"])
    assert frame.to_csv(index=False, lineterminator="\n") == text
