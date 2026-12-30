"""Offline tests for scripts/agent_test.py. No AI tool is used."""

import doctest
import importlib.util
import sys
from pathlib import Path

import pytest

import datawrapper as dw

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
    assert all(hasattr(dw, chart) for chart in request_.charts)
    assert request_.data is not None or "no data file" in request_.words


def test_a_good_answer(judge):
    assert judge("price-bars", GOOD) == []


def test_text_prices_are_wrong(judge):
    found = judge("price-bars", GOOD.replace('prices["Price"] =', "ignored ="))
    assert "It should have the prices as numbers." in found
    assert any("are not drawn" in problem for problem in found)


def test_publishing_is_wrong(judge):
    found = judge("price-bars", GOOD + "chart.publish()")
    assert found == ["It published the chart, which nobody asked for."]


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
