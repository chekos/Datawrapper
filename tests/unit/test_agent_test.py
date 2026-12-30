"""Offline tests for scripts/agent_test.py. No AI tool is used."""

import doctest
import importlib.util
import sys
from pathlib import Path

import pytest

import datawrapper as dw
from tests.registry import CLASS_NAMES

SCRIPTS = Path(__file__).parent.parent.parent / "scripts"
spec = importlib.util.spec_from_file_location("agent_test", SCRIPTS / "agent_test.py")
tool = importlib.util.module_from_spec(spec)
sys.modules["agent_test"] = tool
spec.loader.exec_module(tool)

GOOD = """
import pandas as pd
import datawrapper as dw

prices = pd.read_csv("data.csv")
prices["Price"] = prices["Price"].str.replace(r"[$,]", "", regex=True).astype(int)
chart = dw.BarChart(
    title="Laptops cost the most",
    data=prices,
    sort_bars=True,
    value_label_format=dw.NumberFormat.CURRENCY_ABBREVIATED,
)
chart.create()
"""


@pytest.fixture
def judge(tmp_path, monkeypatch):
    """Give a function that judges a script as the answer to a request."""

    def judge(name: str, script: str) -> list[str]:
        (request,) = (request for request in tool.ASKED if request.name == name)
        (tmp_path / "data.csv").write_bytes(request.data.read_bytes())
        (tmp_path / "chart.py").write_text(script)
        monkeypatch.chdir(tmp_path)
        return tool.judge_here(name)

    return judge


def test_examples_in_the_docstrings():
    assert doctest.testmod(tool).failed == 0


@pytest.mark.parametrize("request_", tool.ASKED, ids=lambda request: request.name)
def test_each_request_is_complete(request_):
    assert "datawrapper" not in request_.words.lower()
    assert request_.expects
    assert set(request_.charts) <= set(CLASS_NAMES)


def test_each_request_has_its_own_data():
    headers = {
        request.name: request.data.read_text().splitlines()[0].split(",")
        for request in tool.ASKED
        if request.data
    }
    assert headers == {
        "town-lines": ["Month", "Town", "Jobless rate"],
        "price-bars": ["Item", "Price"],
        "energy-columns": ["Year", "Coal", "Gas", "Wind", "Solar"],
        "income-scatter": [
            "Country",
            "Region",
            "Income per person",
            "Life expectancy",
            "Population (millions)",
        ],
        "state-map": ["fips", "rate"],
        "city-symbols": ["City", "Latitude", "Longitude", "Visitors (millions)"],
        "school-table": [
            "School",
            "District",
            "Students",
            "Spending per student",
            "Change since 2020 (%)",
        ],
        "share-bars": ["Age group", "Share who voted"],
        "strike-notes": ["Date", "Riders (thousands)"],
    }


def test_a_good_answer(judge):
    assert judge("price-bars", GOOD) == []


SCATTER = """
import pandas as pd
import datawrapper as dw

data = pd.read_csv("data.csv")
data = data.rename(columns={"Population (millions)": "Population", "Region": "Area"})
chart = dw.ScatterPlot(
    title="Richer countries live longer",
    data=data,
    x_column="Income per person",
    y_column="Life expectancy",
    size_column="Population",
    color_column="Area",
)
chart.create()
"""


def test_columns_may_be_renamed(judge):
    assert judge("income-scatter", SCATTER) == []


def test_the_wrong_column_is_noticed(judge):
    wrong = SCATTER.replace('size_column="Population"', 'size_column="Life expectancy"')
    assert judge("income-scatter", wrong) == ["It should size the dots by population."]
    wrong = SCATTER.replace('color_column="Area"', 'color_column="Country"')
    assert judge("income-scatter", wrong) == ["It should color the dots by region."]


def test_text_prices_are_wrong(judge):
    found = judge("price-bars", GOOD.replace('prices["Price"] =', "ignored ="))
    assert "It should have the prices as numbers." in found
    assert any("are not drawn" in problem for problem in found)


def test_publishing_is_wrong(judge):
    found = judge("price-bars", GOOD + "chart.publish()")
    assert found == ["It published the chart, which nobody asked for."]


def test_only_what_was_saved_is_graded(judge):
    late = GOOD.replace("    sort_bars=True,\n", "") + "chart.sort_bars = True\n"
    missing = ["It should put the most expensive item first."]
    assert judge("price-bars", late) == missing
    assert judge("price-bars", late + "chart.update()") == []


@pytest.mark.parametrize(
    ("settings", "good"),
    [
        ('sort_by="Students"', True),
        ('sort_by="Students", sort_direction="asc"', False),
        ('sort_by="Students", sort_table=False', False),
        ('sort_by="School"', False),
    ],
)
def test_the_table_opens_with_the_largest_school(judge, settings, good):
    script = f"""
import pandas as pd
import datawrapper as dw

dw.TableChart(title="Schools", data=pd.read_csv("data.csv"), {settings}).create()
"""
    problem = "It should be sorted by students, largest first."
    assert (problem not in judge("school-table", script)) is good


def test_an_error_is_reported(judge):
    (found,) = judge("price-bars", GOOD.replace("sort_bars", "sort_bar"))
    assert found.startswith("chart.py stopped with ValidationError")


def test_the_library_is_put_back_afterwards(judge):
    real = dw.BarChart.create
    judge("price-bars", GOOD)
    assert dw.BarChart.create is real


def test_a_folder_in_use_is_left_alone(tmp_path):
    (tmp_path / "chart.py").write_text("mine")
    with pytest.raises(SystemExit, match="is not empty"):
        tool.Workspace(tmp_path).prepare()
    assert [path.name for path in tmp_path.iterdir()] == ["chart.py"]
