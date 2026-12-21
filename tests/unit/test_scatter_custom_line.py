"""The custom trend line on a scatter plot."""

import pandas as pd
import pytest
from pydantic import ValidationError

from datawrapper.charts import RegressionMethod, ScatterCustomLine, ScatterPlot

DATA = pd.DataFrame({"X": [1, 2, 3], "Y": [4, 5, 6]})


def visualize(chart: ScatterPlot) -> dict:
    """The saved visualize block of a chart."""
    return chart.serialize_model()["metadata"]["visualize"]


def read_back(chart: ScatterPlot) -> ScatterPlot:
    """Write a chart out and read it in again."""
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-scatter-plot",
        **chart.serialize_model(),
    }
    return ScatterPlot(**ScatterPlot.deserialize_model(response))


def test_model_takes_two_item_points():
    line = ScatterCustomLine(pt_from=(1, 1), pt_to=("2020", 10.5))
    assert line.pt_from == (1, 1)
    assert line.pt_to == ("2020", 10.5)
    assert line.unlimited is False


def test_model_defaults_to_empty_points():
    line = ScatterCustomLine()
    assert line.pt_from == ("", "")
    assert line.pt_to == ("", "")


def test_model_accepts_datawrapper_keys_and_lists():
    line = ScatterCustomLine.model_validate(
        {"pt-from": [1, 9], "pt-to": [6, 2], "unlimited": True}
    )
    assert line.pt_from == (1, 9)
    assert line.pt_to == (6, 2)
    assert line.unlimited is True


def test_model_rejects_a_point_that_is_not_two_items():
    with pytest.raises(ValidationError):
        ScatterCustomLine(pt_from=(1, 2, 3))


def test_model_rejects_a_point_that_is_not_text_or_a_number():
    with pytest.raises(ValidationError):
        ScatterCustomLine(pt_to=(None, 1))


def test_custom_is_an_accepted_regression_method():
    chart = ScatterPlot(title="t", data=DATA, regression_method="custom")
    assert chart.regression_method == "custom"
    assert RegressionMethod.CUSTOM.value == "custom"


def test_not_written_when_unset():
    chart = ScatterPlot(title="t", data=DATA)
    assert chart.custom_line is None
    assert "custom-line" not in visualize(chart)


def test_written_from_the_model():
    chart = ScatterPlot(
        title="t",
        data=DATA,
        regression=True,
        regression_method="custom",
        custom_line=ScatterCustomLine(pt_from=(1, 1), pt_to=(6, 10)),
    )
    saved = visualize(chart)
    assert saved["custom-line"] == {
        "pt-from": [1, 1],
        "pt-to": [6, 10],
        "unlimited": False,
    }
    assert saved["regression-method"] == "custom"


def test_written_from_a_dictionary():
    chart = ScatterPlot(
        title="t",
        data=DATA,
        custom_line={"pt-from": [1, 9], "pt-to": [6, 2], "unlimited": True},
    )
    assert isinstance(chart.custom_line, ScatterCustomLine)
    assert visualize(chart)["custom-line"] == {
        "pt-from": [1, 9],
        "pt-to": [6, 2],
        "unlimited": True,
    }


def test_set_after_creation():
    chart = ScatterPlot(title="t", data=DATA)
    chart.custom_line = {"pt_from": (0, 0), "pt_to": (3, 3)}
    assert visualize(chart)["custom-line"]["pt-to"] == [3, 3]


def test_read_back_from_a_loaded_chart():
    chart = ScatterPlot(
        title="t",
        data=DATA,
        custom_line=ScatterCustomLine(pt_from=(1, 1), pt_to=("a", 10), unlimited=True),
    )
    loaded = read_back(chart)
    assert loaded.custom_line == ScatterCustomLine(
        pt_from=(1, 1), pt_to=("a", 10), unlimited=True
    )
    assert visualize(loaded)["custom-line"]["unlimited"] is True


def test_default_object_from_datawrapper_reads_as_empty_points():
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-scatter-plot",
        **ScatterPlot(title="t", data=DATA).serialize_model(),
    }
    response["metadata"]["visualize"]["custom-line"] = {
        "pt-from": ["", ""],
        "pt-to": ["", ""],
        "unlimited": False,
    }
    loaded = ScatterPlot(**ScatterPlot.deserialize_model(response))
    assert loaded.custom_line == ScatterCustomLine()


def test_unreadable_saved_value_is_left_out():
    response = {
        "id": "abc12",
        "title": "t",
        "type": "d3-scatter-plot",
        **ScatterPlot(title="t", data=DATA).serialize_model(),
    }
    response["metadata"]["visualize"]["custom-line"] = {"pt-from": [1]}
    loaded = ScatterPlot(**ScatterPlot.deserialize_model(response))
    assert loaded.custom_line is None
