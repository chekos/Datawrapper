"""Requests sent for chart information, moving, creating in a place and publishing."""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, Mock, patch

import pytest
import requests

from datawrapper import (
    BarChart,
    ChartInfo,
    ChoroplethMap,
    Datawrapper,
    LineChart,
    LocatorMap,
    TableChart,
)
from datawrapper.exceptions import FailedRequestError

CHARTS = "https://api.datawrapper.de/v3/charts"
JSON_HEADERS = {"content-type": "application/json"}


def full_chart(**changes: Any) -> dict[str, Any]:
    """Give a chart as Datawrapper answers with it, never published."""
    return {
        "id": "abc12",
        "type": "d3-lines",
        "title": "Visitors",
        "folderId": 7,
        "organizationId": "news",
        "workspace": "desk",
        "authorId": 42,
        "createdAt": "2025-10-01T13:42:52.000Z",
        "lastModifiedAt": "2025-10-01T13:43:04.000Z",
        "publicVersion": 0,
        "somethingNew": {"a": 1},
        "metadata": {},
        **changes,
    }


def published_chart(**changes: Any) -> dict[str, Any]:
    """Give a chart as Datawrapper answers with it once published."""
    return full_chart(
        **{
            "publishedAt": "2025-10-02T09:00:00.000Z",
            "publicUrl": "https://datawrapper.dwcdn.net/abc12/1/",
            "publicVersion": 1,
            **changes,
        }
    )


@pytest.fixture
def api() -> Iterator[MagicMock]:
    """Replace the client's request methods and record every call in order."""
    calls = MagicMock()
    calls.get.return_value = full_chart()
    calls.post.return_value = full_chart()
    calls.patch.return_value = full_chart()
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


def get_chart(api: MagicMock, response: dict[str, Any] | None = None) -> LineChart:
    """Load a chart, then forget the requests that took."""
    api.get.side_effect = [
        response or full_chart(),
        Datawrapper()._data_reader.read(""),
    ]
    chart = LineChart.get("abc12", access_token="token")
    api.get.side_effect = None
    api.reset_mock()
    return chart


def info_of(chart: LineChart) -> ChartInfo:
    """Give the chart's information, which must be there."""
    info = chart.info
    assert info is not None
    return info


def test_get_reads_the_information(api: MagicMock) -> None:
    """Every field comes from the answer, and unknown keys are ignored."""
    assert get_chart(api).info == ChartInfo(
        chart_id="abc12",
        title="Visitors",
        chart_type="d3-lines",
        folder_id=7,
        team_id="news",
        workspace="desk",
        author_id=42,
        created_at=datetime(2025, 10, 1, 13, 42, 52, tzinfo=UTC),
        last_modified_at=datetime(2025, 10, 1, 13, 43, 4, tzinfo=UTC),
        public_version=0,
    )


def test_unpublished_chart_has_no_address() -> None:
    """Datawrapper still lists the old address after unpublishing."""
    info = ChartInfo.from_api(published_chart(publishedAt=None, publicVersion=0))

    assert info.public_url is None
    assert not info.is_published


def test_missing_and_null_keys_are_none() -> None:
    """A short answer, such as a search result, can still be read."""
    info = ChartInfo.from_api(
        {"id": "abc12", "title": None, "folderId": None, "publishedAt": None}
    )

    assert info == ChartInfo(chart_id="abc12")
    assert info.title == ""
    assert not info.is_published


@pytest.mark.parametrize(
    ("changes", "published"),
    [
        ({"publishedAt": "2025-10-02T09:00:00.000Z"}, True),
        ({"publishedAt": None, "publicVersion": 2}, False),
        ({"publicVersion": 0}, False),
    ],
)
def test_is_published_goes_by_the_date(
    changes: dict[str, Any], published: bool
) -> None:
    """A version number alone does not make a chart published."""
    assert ChartInfo.from_api(full_chart(**changes)).is_published is published


def test_information_is_not_sent_back(api: MagicMock) -> None:
    """Saving a chart sends none of it."""
    chart = get_chart(api)
    chart.update(access_token="token")

    sent = api.patch.call_args.kwargs["data"]
    assert sorted(sent) == ["language", "metadata", "theme", "title", "type"]
    assert "info" not in chart.model_dump()


def test_update_takes_the_new_information(api: MagicMock) -> None:
    """The answer to the save replaces what was read."""
    chart = get_chart(api)
    api.patch.return_value = full_chart(lastModifiedAt="2025-11-01T00:00:00.000Z")

    chart.update()

    assert info_of(chart).last_modified_at == datetime(2025, 11, 1, tzinfo=UTC)
    assert names(api) == ["patch"]


def test_another_chart_id_hides_the_information(api: MagicMock) -> None:
    """It described the chart that was read."""
    chart = get_chart(api)
    chart.chart_id = "def34"

    assert chart.info is None


def test_delete_clears_the_information(api: MagicMock) -> None:
    """Nothing is kept about a deleted chart, even if the ID is typed in again."""
    chart = get_chart(api)
    chart.delete()
    chart.chart_id = "abc12"

    assert chart.info is None


@pytest.mark.parametrize(
    "chart_class", [BarChart, TableChart, LocatorMap, ChoroplethMap]
)
def test_create_in_a_team_and_workspace(
    api: MagicMock, chart_class: type[BarChart]
) -> None:
    """The API's names are used, with every kind of chart class."""
    chart = chart_class().create(
        access_token="token", folder_id=7, team_id="news", workspace="desk"
    )

    sent = api.post.call_args_list[0].kwargs["data"]
    assert sent["folderId"] == 7
    assert sent["organizationId"] == "news"
    assert sent["workspace"] == "desk"
    assert chart.info is not None
    assert chart.info.folder_id == 7


def test_create_without_a_place(api: MagicMock) -> None:
    """Nothing about a place is sent."""
    LineChart().create(access_token="token")

    sent = api.post.call_args.kwargs["data"]
    assert not {"folderId", "organizationId", "workspace"} & set(sent)
    assert names(api) == ["post"]


@pytest.mark.parametrize(
    ("options", "patch_sent"),
    [
        ({"folder_id": 9}, {"folderId": 9}),
        ({"folder_id": None}, {"folderId": None}),
        (
            {"folder_id": 9, "team_id": "sport", "workspace": "other"},
            {"folderId": 9, "teamId": "sport", "workspace": "other"},
        ),
    ],
)
def test_move_request(
    api: MagicMock, options: dict[str, Any], patch_sent: dict[str, Any]
) -> None:
    """One request is made, and only the places given are named."""
    chart = get_chart(api)
    api.patch.return_value = [full_chart(folderId=options["folder_id"])]

    assert chart.move(**options) is chart

    api.patch.assert_called_once_with(
        CHARTS, data={"ids": ["abc12"], "patch": patch_sent}
    )
    assert names(api) == ["patch"]
    assert info_of(chart).folder_id == options["folder_id"]


def test_move_without_the_chart_in_the_answer(api: MagicMock) -> None:
    """The places asked for are noted."""
    chart = get_chart(api)
    api.patch.return_value = []

    chart.move(None, team_id="sport")

    info = info_of(chart)
    assert (info.folder_id, info.team_id, info.workspace) == (None, "sport", "desk")


def test_failed_move_keeps_the_information(api: MagicMock) -> None:
    """The chart is where it was."""
    chart = get_chart(api)
    api.patch.side_effect = FailedRequestError(Mock(status_code=403, text="no"))

    with pytest.raises(FailedRequestError):
        chart.move(9)

    assert info_of(chart).folder_id == 7


@pytest.mark.parametrize(
    "method", ["move", "get_publish_status"], ids=lambda name: name
)
def test_new_methods_need_a_chart_id(method: str) -> None:
    """Nothing is sent for a chart that was never saved."""
    with pytest.raises(ValueError, match="No chart_id set"):
        getattr(LineChart(), method)(1, access_token="token")


def test_publish_without_options_sends_what_it_always_has(api: MagicMock) -> None:
    """No body and no extra header."""
    chart = get_chart(api)
    api.post.return_value = {"data": published_chart(), "version": 1}

    chart.publish()

    api.post.assert_called_once_with(f"{CHARTS}/abc12/publish")
    assert names(api) == ["post"]


@pytest.mark.parametrize(
    ("options", "sent"),
    [
        ({"wait_for_images": True}, {"waitForImages": True}),
        ({"call_webhooks": False}, {"callWebhooks": False}),
        (
            {"wait_for_images": False, "call_webhooks": True},
            {"waitForImages": False, "callWebhooks": True},
        ),
    ],
)
def test_publish_options(
    api: MagicMock, options: dict[str, bool], sent: dict[str, bool]
) -> None:
    """The API's names are sent as JSON."""
    chart = get_chart(api)
    api.post.return_value = {"data": published_chart(), "version": 1}

    chart.publish(**options)

    api.post.assert_called_once_with(
        f"{CHARTS}/abc12/publish", data=sent, extra_headers=JSON_HEADERS
    )


def test_publish_takes_the_answer(api: MagicMock) -> None:
    """The version and address at the top of the answer win."""
    chart = get_chart(api)
    api.post.return_value = {
        "data": published_chart(publicVersion=1),
        "version": 2,
        "url": "https://datawrapper.dwcdn.net/abc12/2/",
    }

    chart.publish()

    info = info_of(chart)
    assert info.is_published
    assert info.public_version == 2
    assert info.public_url == "https://datawrapper.dwcdn.net/abc12/2/"
    assert names(api) == ["post"]


def test_publish_reads_the_chart_when_the_answer_has_no_date(api: MagicMock) -> None:
    """A published chart is never reported as not published."""
    chart = get_chart(api)
    api.post.return_value = {"data": full_chart(), "version": 1}
    api.get.return_value = published_chart()

    chart.publish()

    assert names(api) == ["post", "get"]
    api.get.assert_called_once_with(f"{CHARTS}/abc12")
    assert info_of(chart).is_published


@pytest.mark.parametrize(
    "error",
    [
        FailedRequestError(Mock(status_code=500, text="no")),
        requests.ConnectionError("down"),
    ],
)
def test_publish_succeeds_when_the_chart_cannot_be_read(
    api: MagicMock, error: Exception
) -> None:
    """The chart is published, and its information is unknown."""
    chart = get_chart(api)
    api.post.return_value = {"version": 1}
    api.get.side_effect = error

    assert chart.publish() is chart
    assert chart.info is None


def test_unpublish_updates_the_information(api: MagicMock) -> None:
    """No request is needed to know the chart is offline."""
    chart = get_chart(api, published_chart())
    api.post.return_value = True

    chart.unpublish()

    info = info_of(chart)
    assert not info.is_published
    assert info.public_url is None
    assert info.public_version == 0
    assert names(api) == ["post"]


@pytest.mark.parametrize(("version", "asked"), [(None, 1), (3, 3), (0, 0)])
def test_publish_status(api: MagicMock, version: int | None, asked: int) -> None:
    """The known version is asked about unless one is given."""
    chart = get_chart(api, published_chart())
    api.get.return_value = {"progress": ["preparing", "done"]}

    assert chart.get_publish_status(version) == ["preparing", "done"]
    api.get.assert_called_once_with(f"{CHARTS}/abc12/publish/status/{asked}")


@pytest.mark.parametrize("response", [None, full_chart()])
def test_publish_status_without_a_known_version(
    api: MagicMock, response: dict[str, Any] | None
) -> None:
    """Nothing is sent for a chart never read, or never published."""
    chart = LineChart(chart_id="abc12")
    if response:
        chart = get_chart(api, response)

    with pytest.raises(ValueError, match="No published version"):
        chart.get_publish_status(access_token="token")

    assert names(api) == []


def test_publish_status_refuses_an_odd_answer(api: MagicMock) -> None:
    """An answer without steps is not reported as no progress."""
    chart = get_chart(api, published_chart())
    api.get.return_value = {}

    with pytest.raises(ValueError, match="Unexpected publish status"):
        chart.get_publish_status()
