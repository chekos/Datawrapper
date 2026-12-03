"""Tests for the requests the legacy client builds for folders, accounts, tokens and more."""

from __future__ import annotations

import pytest

from datawrapper.exceptions import InvalidRequestError

from .conftest import API, sent_json, sent_query


class TestGetRequests:
    """Each read method hits the right URL with exactly the right query."""

    @pytest.mark.parametrize(
        ("method", "kwargs", "path", "query"),
        [
            # Login tokens
            ("get_login_tokens", {}, "/v3/auth/login-tokens", {"limit": "100"}),
            (
                "get_login_tokens",
                {"limit": 5, "offset": 10},
                "/v3/auth/login-tokens",
                {"limit": "5", "offset": "10"},
            ),
            ("login", {"token": "tok1"}, "/v3/auth/login/tok1", {}),
            # API tokens
            ("get_api_tokens", {}, "/v3/auth/tokens", {"limit": "100"}),
            (
                "get_api_tokens",
                {"limit": 0, "offset": 3},
                "/v3/auth/tokens",
                {"offset": "3"},
            ),
            ("get_token_scopes", {}, "/v3/auth/token-scopes", {}),
            # Basemaps
            ("get_basemaps", {}, "/v3/basemaps", {}),
            (
                "get_basemap",
                {"basemap_id": "world"},
                "/v3/basemaps/world",
                {"wgs84": "False"},
            ),
            (
                "get_basemap",
                {"basemap_id": "world", "wgs84": True},
                "/v3/basemaps/world",
                {"wgs84": "True"},
            ),
            (
                "get_basemap_key",
                {"basemap_id": "world", "basemap_key": "iso"},
                "/v3/basemaps/world/iso",
                {},
            ),
            # Folders
            ("get_folders", {}, "/v3/folders", {}),
            ("get_folder", {"folder_id": 12}, "/v3/folders/12", {}),
            # Me
            ("get_my_account", {}, "/v3/me", {}),
            ("account_info", {}, "/v3/me", {}),
            (
                "get_my_recently_edited_charts",
                {},
                "/v3/me/recently-edited-charts",
                {"limit": "100"},
            ),
            (
                "get_my_recently_edited_charts",
                {"limit": 5, "offset": 2, "min_last_edit_step": 3},
                "/v3/me/recently-edited-charts",
                {"limit": "5", "offset": "2", "minLastEditStep": "3"},
            ),
            (
                "get_my_recently_edited_charts",
                {"workspace": "my-team", "limit": 3},
                "/v3/me/recently-edited-charts",
                {"limit": "3", "workspace": "my-team"},
            ),
            (
                "get_my_recently_published_charts",
                {"workspace": "my-team"},
                "/v3/me/recently-published-charts",
                {"limit": "100", "workspace": "my-team"},
            ),
            (
                "get_my_recently_published_charts",
                {"limit": 7, "offset": 1, "min_last_edit_step": 2},
                "/v3/me/recently-published-charts",
                {"limit": "7", "offset": "1", "minLastEditStep": "2"},
            ),
            (
                "get_my_recently_published_charts",
                {},
                "/v3/me/recently-published-charts",
                {"limit": "100"},
            ),
            # Oembed
            (
                "get_oembed",
                {"url": "https://datawrapper.dwcdn.net/abc12/"},
                "/v3/oembed",
                {"url": "https://datawrapper.dwcdn.net/abc12/", "format": "json"},
            ),
            (
                "get_oembed",
                {
                    "url": "https://datawrapper.dwcdn.net/abc12/",
                    "max_width": 500,
                    "max_height": 300,
                    "iframe": True,
                },
                "/v3/oembed",
                {
                    "url": "https://datawrapper.dwcdn.net/abc12/",
                    "format": "json",
                    "maxwidth": "500",
                    "maxheight": "300",
                    "iframe": "true",
                },
            ),
            # River
            ("get_river", {}, "/v3/river", {"limit": "100"}),
            (
                "get_river",
                {"approved": True, "limit": 10, "offset": 20, "search": "cats"},
                "/v3/river",
                {"approved": "true", "limit": "10", "offset": "20", "search": "cats"},
            ),
            ("get_river_chart", {"chart_id": "abc12"}, "/v3/river/abc12", {}),
            # Themes
            (
                "get_themes",
                {},
                "/v3/themes",
                {"limit": "100", "offset": "0", "deleted": "false"},
            ),
            (
                "get_themes",
                {"limit": 5, "offset": 5, "deleted": True},
                "/v3/themes",
                {"limit": "5", "offset": "5", "deleted": "true"},
            ),
            # Workspaces
            (
                "get_workspaces",
                {},
                "/v3/workspaces",
                {"order": "ASC", "orderBy": "name", "limit": "100"},
            ),
            (
                "get_workspaces",
                {
                    "search": "news",
                    "order": "DESC",
                    "order_by": "id",
                    "limit": 3,
                    "offset": 6,
                },
                "/v3/workspaces",
                {
                    "search": "news",
                    "order": "DESC",
                    "orderBy": "id",
                    "limit": "3",
                    "offset": "6",
                },
            ),
            ("get_workspace", {"workspace_slug": "ws"}, "/v3/workspaces/ws", {}),
            (
                "get_workspace_members",
                {"workspace_slug": "ws"},
                "/v3/workspaces/ws/members",
                {"order": "ASC", "orderBy": "name", "limit": "100"},
            ),
            (
                "get_workspace_members",
                {
                    "workspace_slug": "ws",
                    "search": "ann",
                    "role": "admin",
                    "include_invites": True,
                    "offset": 4,
                },
                "/v3/workspaces/ws/members",
                {
                    "search": "ann",
                    "order": "ASC",
                    "orderBy": "name",
                    "limit": "100",
                    "offset": "4",
                    "role": "admin",
                    "includeInvites": "True",
                },
            ),
            (
                "get_workspace_teams",
                {"workspace_slug": "ws", "search": "t", "offset": 2},
                "/v3/workspaces/ws/teams",
                {
                    "search": "t",
                    "order": "ASC",
                    "orderBy": "name",
                    "limit": "100",
                    "offset": "2",
                },
            ),
            (
                "get_workspace_team",
                {"workspace_slug": "ws", "team_id": "t1"},
                "/v3/workspaces/ws/teams/t1",
                {},
            ),
            (
                "get_workspace_team_members",
                {
                    "workspace_slug": "ws",
                    "team_id": "t1",
                    "search": "bo",
                    "role": "member",
                    "include_invites": True,
                    "offset": 1,
                },
                "/v3/workspaces/ws/teams/t1/members",
                {
                    "search": "bo",
                    "order": "ASC",
                    "orderBy": "name",
                    "limit": "100",
                    "offset": "1",
                    "role": "member",
                    "includeInvites": "True",
                },
            ),
            # Users
            (
                "get_users",
                {},
                "/v3/users",
                {"order": "ASC", "orderBy": "id", "limit": "100"},
            ),
            (
                "get_users",
                {"team_id": "t1", "search": "al", "offset": 9},
                "/v3/users",
                {
                    "teamId": "t1",
                    "search": "al",
                    "order": "ASC",
                    "orderBy": "id",
                    "limit": "100",
                    "offset": "9",
                },
            ),
            ("get_user", {"user_id": "42"}, "/v3/users/42", {}),
            (
                "get_recently_edited_charts",
                {"user_id": 42},
                "/v3/users/42/recently-edited-charts",
                {"limit": "100"},
            ),
            (
                "get_recently_edited_charts",
                {"user_id": 42, "limit": 5, "offset": 2, "min_last_edit_step": 3},
                "/v3/users/42/recently-edited-charts",
                {"limit": "5", "offset": "2", "minLastEditStep": "3"},
            ),
            (
                "get_recently_edited_charts",
                {"user_id": 42, "workspace": "my-team"},
                "/v3/users/42/recently-edited-charts",
                {"limit": "100", "workspace": "my-team"},
            ),
            (
                "get_recently_published_charts",
                {"user_id": "42", "workspace": "my-team", "offset": 8},
                "/v3/users/42/recently-published-charts",
                {"limit": "100", "offset": "8", "workspace": "my-team"},
            ),
            (
                "get_recently_published_charts",
                {"user_id": "42", "min_last_edit_step": 2},
                "/v3/users/42/recently-published-charts",
                {"limit": "100", "minLastEditStep": "2"},
            ),
            (
                "get_recently_published_charts",
                {"user_id": "42", "offset": 8},
                "/v3/users/42/recently-published-charts",
                {"limit": "100", "offset": "8"},
            ),
        ],
    )
    def test_get(self, dw_api, dw_client, method, kwargs, path, query):
        """The method issues a GET to the path with exactly this query."""
        dw_api.get(API + path, json={"marker": method})
        result = getattr(dw_client, method)(**kwargs)
        request = dw_api.calls[0].request
        assert result == {"marker": method}
        assert request.method == "GET"
        assert request.url.split("?")[0] == API + path
        assert sent_query(request) == query


class TestPostPatchPutDeleteRequests:
    """Each write method sends the right verb, URL and JSON body."""

    @pytest.mark.parametrize(
        ("method", "kwargs", "verb", "path", "body"),
        [
            ("create_login_token", {}, "POST", "/v3/auth/login-tokens", None),
            (
                "create_api_token",
                {"comment": "ci", "scopes": ["chart:read"]},
                "POST",
                "/v3/auth/tokens",
                {"comment": "ci", "scopes": ["chart:read"]},
            ),
            (
                "create_folder",
                {"name": "F"},
                "POST",
                "/v3/folders",
                {"name": "F"},
            ),
            (
                "create_folder",
                {"name": "F", "parent_id": 1, "team_id": 2},
                "POST",
                "/v3/folders",
                {"name": "F", "parentId": 1, "teamId": 2},
            ),
            (
                "create_workspace",
                {"name": "W", "slug": "w"},
                "POST",
                "/v3/workspaces",
                {"name": "W", "slug": "w"},
            ),
            (
                "create_workspace",
                {"name": "W"},
                "POST",
                "/v3/workspaces",
                {"name": "W"},
            ),
            (
                "create_workspace_team",
                {"workspace_slug": "ws", "name": "T"},
                "POST",
                "/v3/workspaces/ws/teams",
                {"name": "T", "isPrivate": False},
            ),
            (
                "create_workspace_team",
                {
                    "workspace_slug": "ws",
                    "name": "T",
                    "is_private": True,
                    "icon": "star",
                },
                "POST",
                "/v3/workspaces/ws/teams",
                {"name": "T", "isPrivate": True, "icon": "star"},
            ),
        ],
    )
    def test_post_returning_dict(
        self, dw_api, dw_client, method, kwargs, verb, path, body
    ):
        """POST helpers send the expected body and return the API's reply."""
        dw_api.add(verb, API + path, json={"id": "new"})
        assert getattr(dw_client, method)(**kwargs) == {"id": "new"}
        request = dw_api.calls[0].request
        assert request.method == verb
        assert request.url == API + path
        assert sent_json(request) == body
        assert request.headers["content-type"] == "application/json"

    def test_add_workspace_team_members(self, dw_api, dw_client):
        """Adding team members posts user ids and a role; an empty reply is True."""
        url = f"{API}/v3/workspaces/ws/teams/t1/members"
        dw_api.post(url, body="", status=201)
        assert dw_client.add_workspace_team_members("ws", "t1", [1, 2]) is True
        request = dw_api.calls[0].request
        assert request.url == url
        assert sent_json(request) == {"userIds": [1, 2], "role": "member"}

    @pytest.mark.parametrize(
        ("method", "kwargs", "path", "body"),
        [
            (
                "update_folder",
                {"folder_id": 3, "name": "N"},
                "/v3/folders/3",
                {"name": "N"},
            ),
            (
                "update_folder",
                {"folder_id": 3, "parent_id": 9},
                "/v3/folders/3",
                {"parentId": 9},
            ),
            (
                "update_folder",
                {
                    "folder_id": "3",
                    "name": "N",
                    "parent_id": 1,
                    "team_id": 2,
                    "user_id": 4,
                },
                "/v3/folders/3",
                {"name": "N", "parentId": 1, "teamId": 2, "userId": 4},
            ),
            (
                "update_my_settings",
                {"active_team": "t1"},
                "/v3/me/settings",
                {"activeTeam": "t1"},
            ),
            (
                "update_my_account",
                {"name": "N", "email": "a@b.c", "role": "editor", "language": "en-US"},
                "/v3/me",
                {"name": "N", "email": "a@b.c", "role": "editor", "language": "en-US"},
            ),
            (
                "update_my_account",
                {"password": "new", "old_password": "old"},
                "/v3/me",
                {"password": "new", "oldPassword": "old"},
            ),
            (
                "update_workspace",
                {
                    "workspace_slug": "ws",
                    "name": "N",
                    "slug": "s",
                    "settings": {"a": 1},
                    "secrets": {"b": 2},
                    "color": "#fff",
                },
                "/v3/workspaces/ws",
                {
                    "name": "N",
                    "slug": "s",
                    "settings": {"a": 1},
                    "secrets": {"b": 2},
                    "color": "#fff",
                },
            ),
            (
                "update_workspace_members",
                {"workspace_slug": "ws", "member_ids": [1, 2], "role": "admin"},
                "/v3/workspaces/ws/members",
                {"memberIds": [1, 2], "role": "admin"},
            ),
            (
                "update_workspace_team",
                {
                    "workspace_slug": "ws",
                    "team_id": "t1",
                    "name": "N",
                    "is_private": False,
                    "settings": {"a": 1},
                    "secrets": {"b": 2},
                    "icon": "star",
                },
                "/v3/workspaces/ws/teams/t1",
                {
                    "name": "N",
                    "isPrivate": False,
                    "settings": {"a": 1},
                    "secrets": {"b": 2},
                    "icon": "star",
                },
            ),
            (
                "update_workspace_team_members",
                {"workspace_slug": "ws", "team_id": "t1", "member_ids": [5]},
                "/v3/workspaces/ws/teams/t1/members",
                {"memberIds": [5], "role": "member"},
            ),
            (
                "update_user",
                {
                    "user_id": "42",
                    "name": "N",
                    "email": "a@b.c",
                    "role": "admin",
                    "language": "de-DE",
                    "activate_token": "act",
                },
                "/v3/users/42",
                {
                    "name": "N",
                    "email": "a@b.c",
                    "role": "admin",
                    "language": "de-DE",
                    "activateToken": "act",
                },
            ),
            (
                "update_user",
                {"user_id": "42", "password": "new", "old_password": "old"},
                "/v3/users/42",
                {"password": "new", "oldPassword": "old"},
            ),
            (
                "update_settings",
                {"user_id": 42, "active_team": "t1"},
                "/v3/users/42/settings",
                {"activeTeam": "t1"},
            ),
        ],
    )
    def test_patch(self, dw_api, dw_client, method, kwargs, path, body):
        """PATCH helpers send only the fields given, under their API names."""
        dw_api.patch(API + path, json={"ok": method})
        assert getattr(dw_client, method)(**kwargs) == {"ok": method}
        request = dw_api.calls[0].request
        assert request.method == "PATCH"
        assert request.url == API + path
        assert sent_json(request) == body

    def test_update_api_token(self, dw_api, dw_client):
        """update_api_token PUTs the comment and, if given, scopes."""
        url = f"{API}/v3/auth/tokens/9"
        dw_api.put(url, body="")
        assert dw_client.update_api_token(9, "new", scopes=["a", "b"]) is True
        request = dw_api.calls[0].request
        assert request.method == "PUT"
        assert sent_json(request) == {"comment": "new", "scopes": ["a", "b"]}

    def test_update_api_token_without_scopes(self, dw_api, dw_client):
        """Scopes are left out of the body when not given."""
        dw_api.put(f"{API}/v3/auth/tokens/9", body="")
        dw_client.update_api_token("9", "new")
        assert sent_json(dw_api.calls[0].request) == {"comment": "new"}

    def test_update_river_chart(self, dw_api, dw_client):
        """update_river_chart PUTs description, byline, tags and forkable."""
        url = f"{API}/v3/river/abc12"
        dw_api.put(url, body="")
        assert dw_client.update_river_chart("abc12", "d", "b", ["x", "y"], True) is True
        request = dw_api.calls[0].request
        assert request.url == url
        assert sent_json(request) == {
            "description": "d",
            "byline": "b",
            "tags": ["x", "y"],
            "forkable": "true",
        }

    @pytest.mark.parametrize(
        ("method", "kwargs", "path", "body"),
        [
            ("delete_login_token", {"token_id": 4}, "/v3/auth/login-tokens/4", None),
            ("delete_api_token", {"token_id": "9"}, "/v3/auth/tokens/9", None),
            ("delete_folder", {"folder_id": 12}, "/v3/folders/12", None),
            ("delete_workspace", {"workspace_slug": "ws"}, "/v3/workspaces/ws", None),
            (
                "remove_workspace_members",
                {"workspace_slug": "ws", "member_ids": [1, 2]},
                "/v3/workspaces/ws/members",
                {"memberIds": [1, 2]},
            ),
            (
                "delete_workspace_team",
                {"workspace_slug": "ws", "team_id": "t1"},
                "/v3/workspaces/ws/teams/t1",
                None,
            ),
            (
                "delete_workspace_team",
                {"workspace_slug": "ws", "team_id": "t1", "migration_team_id": "t2"},
                "/v3/workspaces/ws/teams/t1",
                {"migrationTeamId": "t2"},
            ),
            (
                "remove_workspace_team_members",
                {"workspace_slug": "ws", "team_id": "t1", "member_ids": [3]},
                "/v3/workspaces/ws/teams/t1/members",
                {"memberIds": [3]},
            ),
        ],
    )
    def test_delete(self, dw_api, dw_client, method, kwargs, path, body):
        """DELETE helpers hit the right URL with a body only when one is needed."""
        dw_api.delete(API + path, body="")
        assert getattr(dw_client, method)(**kwargs) is True
        request = dw_api.calls[0].request
        assert request.method == "DELETE"
        assert request.url == API + path
        assert sent_json(request) == body


class TestValidationBeforeRequest:
    """Bad input is rejected before anything goes over the wire."""

    @pytest.mark.parametrize(
        ("method", "kwargs", "message"),
        [
            ("update_my_account", {"password": "x"}, "old password"),
            ("update_my_account", {"old_password": "x"}, "new password"),
            ("update_my_settings", {}, "No updates submitted"),
            ("update_workspace", {"workspace_slug": "ws"}, "No parameters"),
            (
                "update_workspace_team",
                {"workspace_slug": "ws", "team_id": "t"},
                "No parameters",
            ),
            ("update_user", {"user_id": "1"}, "No parameters"),
            ("update_user", {"user_id": "1", "password": "x"}, "old password"),
            ("update_user", {"user_id": "1", "old_password": "x"}, "old password"),
            ("update_settings", {"user_id": 1}, "No updates submitted"),
        ],
    )
    def test_rejected(self, dw_api, dw_client, method, kwargs, message):
        """The call raises with a helpful message and makes no request."""
        with pytest.raises(InvalidRequestError, match=message):
            getattr(dw_client, method)(**kwargs)
        assert len(dw_api.calls) == 0


class TestWorkspaceTeamMembersRefusal:
    """Datawrapper refuses the team members list for an API token; say so clearly."""

    URL = f"{API}/v3/workspaces/ws/teams/t1/members"

    def test_login_only_refusal_raises_clear_error(self, dw_api, dw_client):
        """A 401 becomes InvalidRequestError that explains no token scope helps."""
        from datawrapper.exceptions import InvalidRequestError

        dw_api.get(self.URL, status=401, json={"message": "Session not found"})
        with pytest.raises(InvalidRequestError) as caught:
            dw_client.get_workspace_team_members("ws", "t1")
        assert "API token" in str(caught.value)
        assert "no token scope will fix it" in str(caught.value)

    def test_other_failures_pass_through(self, dw_api, dw_client):
        """Any other error status is still a FailedRequestError."""
        from datawrapper.exceptions import FailedRequestError

        dw_api.get(self.URL, status=500, json={"message": "boom"})
        with pytest.raises(FailedRequestError) as caught:
            dw_client.get_workspace_team_members("ws", "t1")
        assert caught.value.status_code == 500
