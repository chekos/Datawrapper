"""A locator map's data is a JSON marker file, not a table."""

import json
from unittest.mock import patch

import pandas as pd
import pytest
import responses
from pydantic import ValidationError

from datawrapper import BarChart, BaseChart, Datawrapper

CHART_URL = "https://api.datawrapper.de/v3/charts/abc12"
MARKERS = {"markers": [{"id": "m1", "type": "point", "title": "Zürich, 東京"}]}
#: One line, as compact as an export, and spread over several lines.
ONE_LINE = json.dumps(MARKERS, ensure_ascii=False)
SEVERAL_LINES = json.dumps(MARKERS, ensure_ascii=False, indent=2)


def load(body: str, content_type: str | None) -> BaseChart:
    """Load a locator map whose data address answers with ``body``."""
    responses.get(
        CHART_URL,
        json={"id": "abc12", "type": "locator-map", "title": "A map", "metadata": {}},
    )
    responses.get(
        f"{CHART_URL}/data", body=body.encode("utf-8"), content_type=content_type
    )
    return BaseChart.get("abc12", access_token="token")


def uploads() -> list[str]:
    """Give the text of every data upload made so far."""
    return [
        call.request.body.decode("utf-8")
        for call in responses.calls
        if call.request.method == "PUT"
    ]


def allow_saving() -> None:
    """Accept the requests update() makes."""
    responses.patch(CHART_URL, json={"id": "abc12"})
    responses.put(f"{CHART_URL}/data", status=204)


@responses.activate
@pytest.mark.parametrize(
    "content_type",
    ["text/csv", "application/json", "text/plain", "application/octet-stream", None],
)
@pytest.mark.parametrize("body", [ONE_LINE, SEVERAL_LINES])
def test_marker_file_is_kept_as_sent_and_not_uploaded_again(body, content_type):
    chart = load(body, content_type)
    allow_saving()

    chart.title = "New title"
    chart.update()

    assert chart.data == body
    assert uploads() == []


@responses.activate
def test_marker_file_sent_as_a_json_string_is_unwrapped():
    chart = load(json.dumps(ONE_LINE), "application/json")

    assert chart.data == ONE_LINE


@responses.activate
@pytest.mark.parametrize("content_type", ["text/csv", "application/json"])
@pytest.mark.parametrize("body", ["", "\n", "null", '""'])
def test_map_without_data_loads_and_uploads_nothing(body, content_type):
    chart = load(body, content_type)
    allow_saving()

    chart.update()

    assert chart.data == ""
    assert uploads() == []


@responses.activate
@pytest.mark.parametrize("body", ["{}", "[]", '{"markers": []}', "a,b\n1,2\n", '"x'])
def test_unexpected_answers_are_never_uploaded_back(body):
    chart = load(body, "text/csv")
    allow_saving()

    chart.update()

    assert chart.data == body
    assert uploads() == []


@responses.activate
def test_changed_markers_are_uploaded_once():
    chart = load(ONE_LINE, "text/csv")
    allow_saving()

    chart.data = '{"markers": []}'
    chart.update()
    chart.update()
    chart.data = ONE_LINE
    chart.update()

    assert uploads() == ['{"markers": []}', ONE_LINE]


@responses.activate
def test_markers_are_uploaded_again_after_a_failed_save():
    chart = load(ONE_LINE, "text/csv")
    responses.patch(CHART_URL, json={"id": "abc12"})
    responses.put(f"{CHART_URL}/data", status=500)
    responses.put(f"{CHART_URL}/data", status=204)
    chart.data = SEVERAL_LINES

    with pytest.raises(Exception, match="500"):
        chart.update()
    chart.update()

    assert uploads() == [SEVERAL_LINES, SEVERAL_LINES]


@responses.activate
def test_copying_markers_to_another_chart_uploads_them():
    chart = load(ONE_LINE, "text/csv")
    other = "https://api.datawrapper.de/v3/charts/xyz99"
    responses.patch(other, json={"id": "xyz99"})
    responses.put(f"{other}/data", status=204)

    chart.chart_id = "xyz99"
    chart.update()

    assert uploads() == [ONE_LINE]


def test_created_map_uploads_markers_then_leaves_them_alone():
    chart = BaseChart(chart_type="locator-map", title="A map", data=ONE_LINE)
    chart._client = Datawrapper(access_token="token")

    with (
        patch.object(Datawrapper, "create_chart", return_value={"id": "abc12"}) as new,
        patch.object(Datawrapper, "update_chart") as save,
    ):
        chart.create()
        chart.update()

    assert new.call_args.kwargs["data"] == ONE_LINE
    assert save.call_args.kwargs["data"] is None


@pytest.mark.parametrize(
    "make",
    [
        lambda: BarChart(data=ONE_LINE),
        lambda: BaseChart(chart_type="d3-maps-symbols", data=ONE_LINE),
    ],
)
def test_text_data_is_refused_for_charts_that_take_a_table(make):
    with pytest.raises(ValidationError, match="DataFrame"):
        make()


def test_table_data_is_still_accepted():
    chart = BarChart(data=pd.DataFrame({"a": [1]}))

    assert chart.serialize_data() == "a\n1\n"
