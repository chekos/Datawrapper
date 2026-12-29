"""Requests sent for live data, unpublishing, deleting and restoring."""

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest

from datawrapper import Datawrapper, LineChart, LocatorMap, TableChart, restore_chart
from datawrapper.exceptions import FailedRequestError

URL = "https://example.com/live.csv"
CHARTS = "https://api.datawrapper.de/v3/charts"
CDN = "https://static.dwcdn.net/data/abc12.csv"
DATA = [{"a": 1, "b": 2}]


@pytest.fixture
def api() -> Iterator[MagicMock]:
    """Replace the client's request methods and record every call in order."""
    calls = MagicMock()
    calls.post.return_value = {"id": "abc12"}
    calls.patch.return_value = {"id": "abc12"}
    calls.put.return_value = True
    calls.delete.return_value = True
    with patch.multiple(
        Datawrapper,
        get=calls.get,
        post=calls.post,
        patch=calls.patch,
        put=calls.put,
        delete=calls.delete,
    ):
        yield calls


def names(api: MagicMock) -> list[str]:
    """List the kinds of requests made, in order."""
    return [call[0] for call in api.mock_calls]


def body(call: Any) -> dict[str, Any]:
    """Give the data sent with a request."""
    return call.kwargs["data"]


def saved_chart(cdn: bool, url: str = URL) -> dict[str, Any]:
    """Give the settings Datawrapper would answer with for a chart."""
    return {
        "id": "abc12",
        "type": "d3-lines",
        "metadata": {
            "data": {
                "upload-method": "external-data" if url else "copy",
                "external-data": url,
                "use-datawrapper-cdn": cdn,
            }
        },
    }


def get_live(api: MagicMock, cdn: bool = False) -> LineChart:
    """Load a live chart, then forget the requests that took."""
    api.get.side_effect = [saved_chart(cdn), Datawrapper()._data_reader.read("a\n1")]
    chart = LineChart.get("abc12", access_token="token")
    api.reset_mock()
    return chart


def test_create_without_cdn_sends_the_address_at_once(api: MagicMock) -> None:
    """One request holds the settings and the address; data goes as a start."""
    chart = LineChart(
        data=DATA,
        live_data_url=URL,
        transformations={"use_datawrapper_cdn": False},
    ).create(access_token="token")

    assert names(api) == ["post", "put"]
    sent = body(api.post.call_args)
    assert sent["externalData"] == URL
    assert sent["metadata"]["data"]["upload-method"] == "external-data"
    assert sent["metadata"]["data"]["external-data"] == URL
    assert api.put.call_args.kwargs["data"] == b"a,b\n1,2\n"
    assert chart.chart_id == "abc12"


def test_create_with_cdn_sends_the_address_after(api: MagicMock) -> None:
    """The served address needs the new chart's ID."""
    chart = LineChart(live_data_url=URL).create(access_token="token")

    assert names(api) == ["post", "patch"]
    assert "externalData" not in body(api.post.call_args)
    api.patch.assert_called_once_with(f"{CHARTS}/abc12", data={"externalData": CDN})
    assert chart.transformations.model_dump()["upload_method"] == "external-data"


def test_create_keeps_the_id_when_the_second_request_fails(api: MagicMock) -> None:
    """The chart exists, so the object knows its ID."""
    api.patch.side_effect = FailedRequestError(Mock(status_code=500, text="no"))
    chart = LineChart(live_data_url=URL)

    with pytest.raises(FailedRequestError):
        chart.create(access_token="token")

    assert chart.chart_id == "abc12"


def test_create_of_a_chart_that_is_not_live(api: MagicMock) -> None:
    """No address is sent and no second request is made."""
    LineChart(title="t").create(access_token="token")

    assert names(api) == ["post"]
    assert "externalData" not in body(api.post.call_args)


def test_update_of_a_live_chart_leaves_the_data_alone(api: MagicMock) -> None:
    """Only the settings are sent."""
    chart = get_live(api)
    chart.title = "New"
    chart.update()

    assert names(api) == ["patch"]
    assert body(api.patch.call_args)["externalData"] == URL


def test_update_of_a_live_table_leaves_the_data_alone(api: MagicMock) -> None:
    """The table's own update() skips the data too."""
    chart = TableChart(data=DATA, live_data_url=URL)
    chart.chart_id = "abc12"
    chart.update(access_token="token")

    assert names(api) == ["patch"]
    assert body(api.patch.call_args)["externalData"] == CDN


def test_turning_live_data_off_uploads_again(api: MagicMock) -> None:
    """The address is emptied and the data goes up, and only once."""
    chart = get_live(api)
    chart.live_data_url = ""
    chart.update()

    assert names(api) == ["patch", "put"]
    sent = body(api.patch.call_args)
    assert sent["externalData"] == ""
    assert sent["metadata"]["data"]["upload-method"] == "copy"
    assert sent["metadata"]["data"]["external-data"] == ""
    assert api.put.call_args.kwargs["data"] == b"a\n1\n"

    api.reset_mock()
    chart.update()
    assert "externalData" not in body(api.patch.call_args)


def test_turning_live_data_on_then_off_on_one_object(api: MagicMock) -> None:
    """Each save becomes what the next change is compared with."""
    chart = LineChart(data=DATA, live_data_url=URL).create(access_token="token")
    api.reset_mock()
    chart.live_data_url = ""
    chart.update()

    assert body(api.patch.call_args)["externalData"] == ""
    assert names(api) == ["patch", "put"]


def test_refresh_data_keeps_the_text_of_cells(api: MagicMock) -> None:
    """Datawrapper is asked to read the source, then the data is fetched."""
    chart = LineChart()
    chart.chart_id = "abc12"
    client = chart._get_client("token")
    with patch.object(LineChart, "_fetch_data") as fetch:
        fetch.return_value = LineChart.deserialize_data("code\n05001")
        returned = chart.refresh_data()

    assert returned is chart
    api.post.assert_called_once_with(f"{client._CHARTS_URL}/abc12/data/refresh")
    reader_client = fetch.call_args.args[0]
    assert reader_client._data_reader is LineChart.data_reader
    assert reader_client._access_token == "token"
    assert chart.data.to_dict("records") == [{"code": "05001"}]


def test_refresh_data_accepts_a_table_that_lost_a_column(api: MagicMock) -> None:
    """What Datawrapper has is taken as it is."""
    chart = TableChart(data=DATA, columns=[{"column": "a"}])
    chart.chart_id = "abc12"
    api.get.return_value = LineChart.deserialize_data("c\n3")

    chart.refresh_data(access_token="token")

    assert chart.data.to_dict("records") == [{"c": 3}]


def test_refresh_data_refuses_a_locator_map(api: MagicMock) -> None:
    """A marker file is not live data."""
    chart = LocatorMap()
    chart.chart_id = "abc12"
    with pytest.raises(ValueError, match="no live data"):
        chart.refresh_data(access_token="token")
    assert names(api) == []


@pytest.mark.parametrize(
    "method", ["refresh_data", "unpublish", "delete"], ids=lambda name: name
)
def test_methods_need_a_chart_id(method: str) -> None:
    """Nothing is sent for a chart that was never saved."""
    with pytest.raises(ValueError, match="No chart_id set"):
        getattr(LineChart(), method)(access_token="token")


@pytest.mark.parametrize("copy_method", ["duplicate", "fork"])
def test_copy_of_a_cdn_chart_gets_its_own_address(
    api: MagicMock, copy_method: str
) -> None:
    """The copy does not keep reading the original's file."""
    chart = get_live(api, cdn=True)
    api.post.return_value = {"id": "def34"}
    api.get.side_effect = [saved_chart(True), LineChart.deserialize_data("a\n1")]

    copy = getattr(chart, copy_method)(access_token="token")

    assert copy.chart_id == "def34"
    api.patch.assert_called_once_with(
        f"{CHARTS}/def34",
        data={"externalData": "https://static.dwcdn.net/data/def34.csv"},
    )


def test_copy_is_returned_when_its_address_cannot_be_set(api: MagicMock) -> None:
    """The copy exists, so it is not lost to the error."""
    chart = get_live(api, cdn=True)
    api.post.return_value = {"id": "def34"}
    api.get.side_effect = [saved_chart(True), LineChart.deserialize_data("a\n1")]
    api.patch.side_effect = FailedRequestError(Mock(status_code=500, text="no"))

    with pytest.warns(UserWarning, match="def34"):
        copy = chart.duplicate(access_token="token")

    assert copy.chart_id == "def34"


def test_unpublish(api: MagicMock) -> None:
    """The chart object is handed back and keeps its ID."""
    chart = LineChart()
    chart.chart_id = "abc12"

    assert chart.unpublish(access_token="token") is chart
    api.post.assert_called_once_with(f"{CHARTS}/abc12/unpublish")
    assert chart.chart_id == "abc12"


def test_delete_goes_to_the_trash(api: MagicMock) -> None:
    """By default nothing extra is asked for."""
    chart = LineChart()
    chart.chart_id = "abc12"

    assert chart.delete(access_token="token") is True
    api.delete.assert_called_once_with(f"{CHARTS}/abc12")
    assert chart.chart_id is None


def test_delete_for_good(api: MagicMock) -> None:
    """``permanent`` adds the query parameter."""
    chart = LineChart()
    chart.chart_id = "abc12"

    assert chart.delete(access_token="token", permanent=True) is True
    api.delete.assert_called_once_with(f"{CHARTS}/abc12", params={"permanent": "true"})
    assert chart.chart_id is None


def test_client_delete_passes_query_parameters() -> None:
    """The parameters reach the request."""
    with patch("datawrapper.__main__.r.delete") as delete:
        delete.return_value.ok = True
        Datawrapper(access_token="token").delete(
            f"{CHARTS}/abc12", params={"permanent": "true"}
        )

    assert delete.call_args.kwargs["params"] == {"permanent": "true"}


def test_restore_chart(api: MagicMock) -> None:
    """The chart is restored first, then fetched as its own class."""
    api.get.side_effect = [
        saved_chart(False, url=""),
        saved_chart(False, url=""),
        LineChart.deserialize_data("a\n1"),
    ]

    chart = restore_chart("abc12", access_token="token")

    assert names(api) == ["post", "get", "get", "get"]
    api.post.assert_called_once_with(f"{CHARTS}/abc12/restore")
    assert isinstance(chart, LineChart)
    assert chart.chart_id == "abc12"
