"""Requests sent when searching for charts and opening a result."""

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from datawrapper import ChartInfo, Datawrapper, find_charts
from datawrapper.exceptions import FailedRequestError

CHARTS = "https://api.datawrapper.de/v3/charts"


def page(*ids: str, total: int | None = None, **extra: Any) -> dict[str, Any]:
    """Give one page of search results as Datawrapper answers with it."""
    response: dict[str, Any] = {"list": [{"id": chart_id} for chart_id in ids], **extra}
    if total is not None:
        response["total"] = total
    return response


@pytest.fixture
def get() -> Iterator[MagicMock]:
    """Replace the client's GET requests; each call records the client used."""
    with patch.object(Datawrapper, "get", autospec=True) as get:
        yield get


def queries(get: MagicMock) -> list[dict[str, Any]]:
    """List the query parameters of every request, checking the address."""
    assert all(call.args[1] == CHARTS for call in get.call_args_list)
    return [call.kwargs["params"] for call in get.call_args_list]


def ids(charts: list[ChartInfo]) -> list[str]:
    """List the IDs of the charts found."""
    return [chart.chart_id for chart in charts]


def test_default_search_is_newest_first_without_filters(get: MagicMock) -> None:
    """Nothing is filtered unless asked, including by publish state."""
    get.return_value = page("a", total=1)

    assert find_charts(access_token="token") == [ChartInfo(chart_id="a")]
    assert queries(get) == [
        {"order": "DESC", "orderBy": "createdAt", "limit": 100, "offset": 0}
    ]
    assert get.call_args.args[0]._access_token == "token"


def test_every_filter_is_sent(get: MagicMock) -> None:
    """Each argument becomes Datawrapper's query parameter."""
    get.return_value = page(total=0)

    find_charts(
        "votes",
        folder_id=7,
        team_id="news",
        workspace="desk",
        author_id=42,
        published=True,
        deleted=True,
        order_by="title",
        order="ASC",
        limit=5,
    )

    assert queries(get) == [
        {
            "search": "votes",
            "folderId": 7,
            "teamId": "news",
            "workspace": "desk",
            "authorId": 42,
            "published": "true",
            "deleted": "true",
            "order": "ASC",
            "orderBy": "title",
            "limit": 5,
            "offset": 0,
        }
    ]


@pytest.mark.parametrize(
    ("arguments", "key", "value"),
    [
        ({"author_id": "me"}, "authorId", "me"),
        ({"order_by": "custom_desk-name"}, "orderBy", "custom_desk-name"),
    ],
)
def test_special_values(
    get: MagicMock, arguments: dict[str, Any], key: str, value: str
) -> None:
    """Values that are not sent as they are typed."""
    get.return_value = page(total=0)

    find_charts(**arguments)

    assert queries(get)[0][key] == value


def test_token_comes_from_the_environment(
    get: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without a token argument the environment variable is used."""
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "from-environment")
    get.return_value = page(total=0)

    find_charts()

    assert get.call_args.args[0]._access_token == "from-environment"


def test_empty_search_is_left_out_but_zero_ids_are_sent(get: MagicMock) -> None:
    """Empty text is no filter, while an ID of 0 is still one."""
    get.return_value = page(total=0)

    find_charts("", folder_id=0, author_id=0, team_id="", published=None)

    assert queries(get) == [
        {
            "folderId": 0,
            "authorId": 0,
            "teamId": "",
            "order": "DESC",
            "orderBy": "createdAt",
            "limit": 100,
            "offset": 0,
        }
    ]


def test_without_a_total_a_full_page_is_followed(get: MagicMock) -> None:
    """A full page may not be the last, even with no next link."""
    full = [str(number) for number in range(500)]
    get.side_effect = [page(*full), page("last")]

    assert ids(find_charts(limit=None)) == [*full, "last"]
    assert [q["offset"] for q in queries(get)] == [0, 500]


def test_broken_result_is_numbered_across_pages(get: MagicMock) -> None:
    """The number in the message counts the results of earlier pages."""
    get.side_effect = [page("a", "b", total=4), {"list": [{"id": "c"}, {}], "total": 4}]

    with pytest.raises(ValueError, match="Search result number 4 has no id"):
        find_charts(limit=None)


def test_fetches_pages_until_the_total(get: MagicMock) -> None:
    """The next page starts after the charts already received."""
    get.side_effect = [page("a", "b", total=3), page("c", total=3)]

    assert ids(find_charts(limit=None)) == ["a", "b", "c"]
    assert [(q["limit"], q["offset"]) for q in queries(get)] == [(500, 0), (500, 2)]


def test_stops_at_the_limit_and_trims(get: MagicMock) -> None:
    """A limit above one page takes several and never returns more."""
    first = [str(number) for number in range(500)]
    second = [str(number) for number in range(500, 1000)]
    get.side_effect = [page(*first, total=2000), page(*second, total=2000)]

    assert ids(find_charts(limit=600)) == (first + second)[:600]
    assert [(q["limit"], q["offset"]) for q in queries(get)] == [(500, 0), (500, 500)]


def test_unpublished_charts_are_picked_out(get: MagicMock) -> None:
    """Datawrapper ignores published=false, so published charts are left out here.

    A page with only published charts does not end the search.
    """
    live = {"publishedAt": "2025-10-02T09:00:00.000Z"}
    get.side_effect = [
        {"list": [{"id": "a", **live}, {"id": "b", **live}], "total": 6},
        {"list": [{"id": "c"}, {"id": "d", **live}], "total": 6},
        {"list": [{"id": "e"}, {"id": "f"}], "total": 6},
    ]

    assert ids(find_charts(published=False, limit=2)) == ["c", "e"]
    assert [(q["limit"], q["offset"]) for q in queries(get)] == [
        (500, 0),
        (500, 2),
        (500, 4),
    ]
    assert all("published" not in query for query in queries(get))


def test_a_slow_search_is_given_time(get: MagicMock) -> None:
    """Searching a large archive can take longer than most requests."""
    get.return_value = page(total=0)

    find_charts()

    assert get.call_args.kwargs["timeout"] == 60


def test_shifted_results_are_listed_once(get: MagicMock) -> None:
    """A chart pushed onto the next page is not returned twice."""
    get.side_effect = [page("a", "b", total=4), page("b", "c", total=4)]

    assert ids(find_charts(limit=None)) == ["a", "b", "c"]
    assert len(queries(get)) == 2


@pytest.mark.parametrize("second", [page(total=9), page("a", "b", total=9)])
def test_empty_or_repeated_page_stops(get: MagicMock, second: dict[str, Any]) -> None:
    """A total that is never reached cannot make the search go on for ever."""
    get.side_effect = [page("a", "b", total=9), second]

    assert ids(find_charts(limit=None)) == ["a", "b"]
    assert len(queries(get)) == 2


def test_without_a_total_a_short_last_page_ends(get: MagicMock) -> None:
    """A next link is followed, and a short page without one is the end."""
    get.side_effect = [page("a", next="more"), page("b")]

    assert ids(find_charts(limit=None)) == ["a", "b"]
    assert len(queries(get)) == 2


@pytest.mark.parametrize("limit", [0, -1])
def test_limit_below_one(get: MagicMock, limit: int) -> None:
    """A limit that asks for nothing is a mistake."""
    with pytest.raises(ValueError, match="limit must be 1 or more"):
        find_charts(limit=limit)
    get.assert_not_called()


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"order_by": "name"}, "Cannot sort charts by 'name'"),
        ({"order_by": "custom_"}, "Cannot sort charts by 'custom_'"),
    ],
)
def test_arguments_that_make_no_sense(
    get: MagicMock, arguments: dict[str, Any], message: str
) -> None:
    """Mistakes are reported before anything is sent."""
    with pytest.raises(ValueError, match=message):
        find_charts(**arguments)
    get.assert_not_called()


@pytest.mark.parametrize("bad", [{"title": "No id"}, {"id": ""}, None])
def test_result_without_an_id(get: MagicMock, bad: object) -> None:
    """A broken result is reported, not left out."""
    get.return_value = {"list": [{"id": "a"}, bad], "total": 2}

    with pytest.raises(ValueError, match="Search result number 2 has no id"):
        find_charts()


@pytest.mark.parametrize("response", [{}, {"list": None}, []])
def test_answer_without_a_list(get: MagicMock, response: object) -> None:
    """An unexpected answer is not mistaken for no results."""
    get.return_value = response

    with pytest.raises(ValueError, match="did not answer with a list of charts"):
        find_charts()


def test_request_errors_are_passed_on(get: MagicMock) -> None:
    """A failed request raises rather than returning part of the results."""
    refused = FailedRequestError(MagicMock(status_code=403))
    get.side_effect = [page("a", total=2), refused]

    with pytest.raises(FailedRequestError, match="403"):
        find_charts(limit=None)


def test_result_opens_as_its_chart_class() -> None:
    """A result is opened by its ID with the token given."""
    with patch("datawrapper.chart_factory.get_chart") as factory:
        chart = ChartInfo(chart_id="abc12").get_chart(access_token="token")

    factory.assert_called_once_with("abc12", access_token="token")
    assert chart is factory.return_value
