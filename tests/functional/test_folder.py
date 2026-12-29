"""Requests sent by the Folder class."""

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import requests

from datawrapper import Datawrapper, Folder
from datawrapper.exceptions import FailedRequestError

FOLDERS = "https://api.datawrapper.de/v3/folders"
CHARTS = "https://api.datawrapper.de/v3/charts"
JSON_HEADERS = {"content-type": "application/json"}


def folder_answer(**changes: Any) -> dict[str, Any]:
    """Give a team folder as Datawrapper answers with it."""
    return {
        "id": 12,
        "name": "Elections",
        "teamId": "news",
        "parentId": 3,
        "workspace": "desk",
        "somethingNew": {"a": 1},
        "children": [],
        "charts": [],
        **changes,
    }


@pytest.fixture
def api() -> Iterator[MagicMock]:
    """Replace the client's request methods and record every call in order."""
    calls = MagicMock()
    calls.get.return_value = folder_answer()
    calls.post.return_value = folder_answer()
    calls.patch.return_value = folder_answer()
    calls.delete.return_value = True
    with patch.multiple(
        Datawrapper,
        get=calls.get,
        post=calls.post,
        patch=calls.patch,
        delete=calls.delete,
    ):
        yield calls


def names(api: MagicMock) -> list[str]:
    """List the kinds of requests made, in order."""
    return [call[0] for call in api.mock_calls]


def elections(**changes: Any) -> Folder:
    """Give a folder that has already been read."""
    folder = Folder.from_api(folder_answer(**changes))
    folder._client = Datawrapper(access_token="secret-token")
    return folder


def bad_json() -> requests.JSONDecodeError:
    """Give the error raised for a successful answer that is not JSON."""
    return requests.JSONDecodeError("Expecting value", "", 0)


def test_get_reads_one_folder(api: MagicMock) -> None:
    """The facts come from the answer, and unknown keys are ignored."""
    folder = Folder.get(12, access_token="secret-token")

    api.get.assert_called_once_with(f"{FOLDERS}/12", timeout=60)
    assert folder.model_dump() == {
        "folder_id": 12,
        "name": "Elections",
        "parent_id": 3,
        "team_id": "news",
        "user_id": None,
        "workspace": "desk",
    }


def test_missing_and_null_keys_are_tolerated() -> None:
    """Only the ID is needed."""
    assert Folder.from_api({"id": 1, "name": None, "teamId": None}) == Folder(
        folder_id=1
    )
    with pytest.raises(ValueError, match="needs an id"):
        Folder.from_api({"name": "No ID"})


def test_the_token_is_never_shown(api: MagicMock) -> None:
    """Printing and serializing leave the token and client out."""
    folder = Folder.get(12, access_token="secret-token")

    for text in (repr(folder), str(folder), folder.model_dump_json()):
        assert "secret-token" not in text
        assert "client" not in text


def test_fields_cannot_be_set() -> None:
    """The facts are read-only."""
    with pytest.raises(ValueError, match="frozen"):
        elections().name = "Other"


def test_a_token_is_required() -> None:
    """Without a token nothing is requested."""
    with pytest.raises(ValueError, match="No Datawrapper access token"):
        Folder.get(12)


def test_create_sends_only_what_was_given(api: MagicMock) -> None:
    """A bare name makes a private, top-level folder."""
    api.post.return_value = {"id": 5, "name": "New"}

    folder = Folder.create("New", access_token="secret-token")

    api.post.assert_called_once_with(
        FOLDERS, data={"name": "New"}, extra_headers=JSON_HEADERS
    )
    assert folder == Folder(folder_id=5, name="New")


def test_create_in_a_place(api: MagicMock) -> None:
    """The place is sent, and kept when the answer leaves it out."""
    api.post.return_value = {"id": 5}

    folder = Folder.create(
        "New", parent_id=3, team_id="news", workspace="desk", access_token="t"
    )

    assert api.post.call_args.kwargs["data"] == {
        "name": "New",
        "parentId": 3,
        "teamId": "news",
        "workspace": "desk",
    }
    assert folder == Folder(
        folder_id=5, name="New", parent_id=3, team_id="news", workspace="desk"
    )


def test_create_without_an_id_in_the_answer(api: MagicMock) -> None:
    """The error warns that the folder may exist."""
    api.post.return_value = True

    with pytest.raises(ValueError, match="may have been created"):
        Folder.create("New", access_token="t")


def test_list_all_reads_every_owner_and_nested_folder(api: MagicMock) -> None:
    """A folder's place in the answer fills in what it does not say itself."""
    api.get.return_value = {
        "list": [
            {
                "type": "user",
                "folders": [{"id": 1, "name": "Mine", "folders": [{"id": 2}]}],
            },
            {
                "type": "team",
                "id": "news",
                "folders": [
                    {
                        "id": 3,
                        "name": "Team",
                        "children": [{"id": 4, "name": "Inside"}],
                    },
                    {"id": 4, "name": "Inside", "parentId": 3},
                ],
            },
            [],
        ]
    }

    folders = Folder.list_all(access_token="t")

    api.get.assert_called_once_with(FOLDERS, params={"compact": "true"}, timeout=60)
    assert folders == [
        Folder(folder_id=1, name="Mine"),
        Folder(folder_id=2, parent_id=1),
        Folder(folder_id=3, name="Team", team_id="news"),
        Folder(folder_id=4, name="Inside", parent_id=3, team_id="news"),
    ]


def test_list_all_of_a_workspace(api: MagicMock) -> None:
    """The workspace is sent and noted on each folder."""
    api.get.return_value = {
        "list": [{"type": "user", "folders": [{"id": 1, "name": "Mine"}]}]
    }

    folders = Folder.list_all(workspace="desk", access_token="t")

    assert api.get.call_args.kwargs["params"] == {
        "compact": "true",
        "workspace": "desk",
    }
    assert folders == [Folder(folder_id=1, name="Mine", workspace="desk")]


def test_list_all_rejects_an_answer_without_a_list(api: MagicMock) -> None:
    """An unexpected answer is not read as "no folders"."""
    api.get.return_value = {}

    with pytest.raises(ValueError, match="list of folders"):
        Folder.list_all(access_token="t")


@pytest.mark.parametrize("answer", [folder_answer(name="2028"), {}, bad_json()])
def test_rename(api: MagicMock, answer: Any) -> None:
    """The name is updated whatever Datawrapper answers on success."""
    if isinstance(answer, Exception):
        api.patch.side_effect = answer
    else:
        api.patch.return_value = answer
    folder = elections()

    assert folder.rename("2028") is folder

    api.patch.assert_called_once_with(f"{FOLDERS}/12", data={"name": "2028"})
    assert folder.name == "2028"
    assert folder.parent_id == 3


def test_a_failed_rename_changes_nothing(api: MagicMock) -> None:
    """The old name stays when the request fails."""
    api.patch.side_effect = FailedRequestError(MagicMock(status_code=403))
    folder = elections()

    with pytest.raises(FailedRequestError):
        folder.rename("2028")

    assert folder.name == "Elections"


def test_move_keeps_the_team_the_folder_has_now(api: MagicMock) -> None:
    """The team is read first: an empty one would mean the private archive."""
    api.get.return_value = folder_answer(teamId="graphics")
    folder = elections()

    assert folder.move(None) is folder

    assert names(api) == ["get", "patch"]
    api.patch.assert_called_once_with(
        f"{FOLDERS}/move",
        data={
            "destination": {
                "folderId": None,
                "teamId": "graphics",
                "workspace": "desk",
            },
            "folders": [12],
        },
    )
    assert (folder.parent_id, folder.team_id, folder.workspace) == (
        None,
        "graphics",
        "desk",
    )


def test_move_a_private_folder(api: MagicMock) -> None:
    """A private folder stays private."""
    api.get.return_value = {"id": 12, "name": "Mine", "userId": 9}
    folder = Folder(folder_id=12, user_id=9)
    folder._client = Datawrapper(access_token="t")

    folder.move(7)

    assert api.patch.call_args.kwargs["data"]["destination"] == {
        "folderId": 7,
        "teamId": None,
    }
    assert (folder.parent_id, folder.team_id, folder.user_id) == (7, None, 9)


def test_move_to_another_team(api: MagicMock) -> None:
    """The old workspace and owner are not assumed to carry over."""
    api.patch.side_effect = bad_json()
    folder = elections()

    folder.move(8, team_id="graphics")

    assert names(api) == ["patch"]
    assert api.patch.call_args.kwargs["data"]["destination"] == {
        "folderId": 8,
        "teamId": "graphics",
    }
    assert (folder.parent_id, folder.team_id, folder.workspace) == (8, "graphics", None)


def test_move_to_a_workspace(api: MagicMock) -> None:
    """A workspace that is given is sent and noted."""
    folder = elections()

    folder.move(None, team_id="news", workspace="other")

    assert api.patch.call_args.kwargs["data"]["destination"] == {
        "folderId": None,
        "teamId": "news",
        "workspace": "other",
    }
    assert folder.workspace == "other"


@pytest.mark.parametrize("answer", [{"id": 40}, [{"id": 40}]])
def test_copy_returns_the_folder_the_answer_names(
    api: MagicMock, answer: object
) -> None:
    """The new folder is read, with the same token."""
    api.post.return_value = answer
    api.get.side_effect = [folder_answer(), folder_answer(id=40, parentId=8)]
    folder = elections()

    new = folder.copy(8)

    api.post.assert_called_once_with(
        f"{FOLDERS}/copy",
        data={
            "destination": {"folderId": 8, "teamId": "news", "workspace": "desk"},
            "folders": [12],
        },
        extra_headers=JSON_HEADERS,
    )
    assert new == Folder(
        folder_id=40, name="Elections", parent_id=8, team_id="news", workspace="desk"
    )
    assert new is not None and new._get_client()._access_token == "secret-token"
    assert folder.parent_id == 3


@pytest.mark.parametrize("answer", [True, "ok", [1], {"id": 12}, bad_json()])
def test_copy_without_a_named_folder_gives_none(api: MagicMock, answer: Any) -> None:
    """Nothing is guessed."""
    if isinstance(answer, Exception):
        api.post.side_effect = answer
    else:
        api.post.return_value = answer

    assert elections().copy(None) is None


def test_delete_an_empty_folder(api: MagicMock) -> None:
    """It is read first, and cannot be used afterwards."""
    folder = elections()

    assert folder.delete() is True

    assert names(api) == ["get", "delete"]
    api.delete.assert_called_once_with(f"{FOLDERS}/12")
    with pytest.raises(ValueError, match="has been deleted"):
        folder.charts()


@pytest.mark.parametrize(
    ("answer", "problem"),
    [
        (folder_answer(charts=[{"id": "abc12"}]), "1 charts and 0 folders"),
        (folder_answer(children=[{"id": 13}]), "0 charts and 1 folders"),
        (folder_answer(charts=None), "did not say"),
        ({"id": 12}, "did not say"),
    ],
)
def test_delete_refuses_unless_the_folder_is_known_to_be_empty(
    api: MagicMock, answer: dict[str, Any], problem: str
) -> None:
    """A fresh read decides, not what the object last saw."""
    api.get.return_value = answer

    with pytest.raises(ValueError, match=problem):
        elections().delete()

    assert names(api) == ["get"]


def test_delete_with_its_contents(api: MagicMock) -> None:
    """The caller can choose to delete a folder that is not empty."""
    api.get.return_value = folder_answer(charts=[{"id": "abc12"}])

    assert elections().delete(include_contents=True) is True

    assert names(api) == ["delete"]


def test_charts_searches_the_folder_with_the_same_token() -> None:
    """The options are passed on to the chart search."""
    with patch.object(Datawrapper, "get", autospec=True) as get:
        get.return_value = {"list": [{"id": "abc12"}], "total": 1}

        charts = elections().charts(published=True, order="ASC", limit=5)

    assert [chart.chart_id for chart in charts] == ["abc12"]
    client = get.call_args.args[0]
    assert get.call_args.args[1] == CHARTS
    assert client._access_token == "secret-token"
    assert get.call_args.kwargs["params"] == {
        "folderId": 12,
        "published": "true",
        "order": "ASC",
        "orderBy": "createdAt",
        "limit": 5,
        "offset": 0,
    }


def test_folders_lists_only_those_directly_inside(api: MagicMock) -> None:
    """Deeper folders and other folders are left out."""
    api.get.return_value = {
        "list": [
            {
                "type": "team",
                "id": "news",
                "folders": [
                    {
                        "id": 12,
                        "name": "Elections",
                        "folders": [{"id": 13, "name": "In", "folders": [{"id": 14}]}],
                    },
                    {"id": 15, "name": "Elsewhere"},
                ],
            }
        ]
    }

    inside = elections().folders()

    assert [folder.folder_id for folder in inside] == [13]
    assert api.get.call_args.kwargs["params"] == {
        "compact": "true",
        "workspace": "desk",
    }
