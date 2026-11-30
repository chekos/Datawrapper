"""Tests for the legacy client's HTTP verbs, headers, timeouts and error mapping."""

from __future__ import annotations

import pandas as pd
import pytest
import requests

from datawrapper import Datawrapper
from datawrapper.exceptions import FailedRequestError, RateLimitError

from .conftest import API, TOKEN, sent_json, sent_query

URL = f"{API}/v3/things"


class TestAuthAndHeaders:
    """Every request carries the bearer token and an accept header."""

    @pytest.mark.parametrize("verb", ["get", "post", "patch", "put", "delete"])
    def test_authorization_header(self, dw_api, dw_client, verb):
        """The access token is sent as a Bearer token on every verb."""
        dw_api.add(verb.upper(), URL, json={"ok": True})
        getattr(dw_client, verb)(URL)
        headers = dw_api.calls[0].request.headers
        assert headers["Authorization"] == f"Bearer {TOKEN}"
        assert headers["accept"] == "*/*"

    def test_get_auth_header(self, dw_client):
        """The helper returns exactly the bearer header."""
        assert dw_client._get_auth_header() == {"Authorization": f"Bearer {TOKEN}"}

    def test_get_auth_header_returns_a_fresh_copy(self, dw_client):
        """Changing a returned header does not leak into later requests."""
        dw_client._get_auth_header()["content-type"] = "text/csv"
        assert "content-type" not in dw_client._get_auth_header()

    def test_explicit_token_is_used(self, dw_api):
        """A token passed to the constructor wins over the environment."""
        dw_api.get(URL, json={})
        Datawrapper(access_token="other").get(URL)
        assert dw_api.calls[0].request.headers["Authorization"] == "Bearer other"

    @pytest.mark.parametrize("verb", ["post", "patch", "put", "delete"])
    def test_extra_headers_override_defaults(self, dw_api, dw_client, verb):
        """Extra headers are merged in and can replace the defaults."""
        dw_api.add(verb.upper(), URL, json={})
        getattr(dw_client, verb)(
            URL, extra_headers={"accept": "text/csv", "x-test": "1"}
        )
        headers = dw_api.calls[0].request.headers
        assert headers["accept"] == "text/csv"
        assert headers["x-test"] == "1"
        assert headers["Authorization"] == f"Bearer {TOKEN}"


class TestGet:
    """GET parses the response by content type."""

    def test_json_and_params(self, dw_api, dw_client):
        """JSON responses are parsed and params land in the query string."""
        dw_api.get(URL, json={"a": 1})
        result = dw_client.get(URL, params={"limit": 5, "q": "x y"})
        request = dw_api.calls[0].request
        assert result == {"a": 1}
        assert request.method == "GET"
        assert sent_query(request) == {"limit": "5", "q": "x y"}
        assert request.body is None

    def test_csv_becomes_dataframe(self, dw_api, dw_client):
        """CSV responses come back as a DataFrame."""
        dw_api.get(URL, body="a,b\n1,2\n3,4\n", content_type="text/csv")
        result = dw_client.get(URL)
        pd.testing.assert_frame_equal(result, pd.DataFrame({"a": [1, 3], "b": [2, 4]}))

    def test_other_content_is_raw_bytes(self, dw_api, dw_client):
        """Anything else (such as a PNG) is returned as raw bytes."""
        dw_api.get(URL, body=b"\x89PNG", content_type="image/png")
        assert dw_client.get(URL) == b"\x89PNG"


class TestWriteVerbs:
    """POST, PATCH, PUT and DELETE bodies and return values."""

    def test_post_sends_json_string_and_returns_dict(self, dw_api, dw_client):
        """POST serialises data to JSON and parses the reply."""
        dw_api.post(URL, json={"id": "x"})
        assert dw_client.post(URL, data={"a": [1, 2]}) == {"id": "x"}
        request = dw_api.calls[0].request
        assert request.method == "POST"
        assert sent_json(request) == {"a": [1, 2]}

    def test_post_empty_reply_is_true(self, dw_api, dw_client):
        """A POST with an empty reply body returns True and sends no body."""
        dw_api.post(URL, body="", status=204)
        assert dw_client.post(URL) is True
        assert dw_api.calls[0].request.body is None

    def test_patch_sets_json_content_type(self, dw_api, dw_client):
        """PATCH always declares JSON and returns the parsed reply."""
        dw_api.patch(URL, json={"id": "x", "title": "t"})
        result = dw_client.patch(URL, data={"title": "t"})
        request = dw_api.calls[0].request
        assert result == {"id": "x", "title": "t"}
        assert request.headers["content-type"] == "application/json"
        assert sent_json(request) == {"title": "t"}

    def test_put_json(self, dw_api, dw_client):
        """PUT serialises a dict by default and returns True."""
        dw_api.put(URL, body="")
        assert dw_client.put(URL, data={"a": 1}) is True
        request = dw_api.calls[0].request
        assert request.method == "PUT"
        assert sent_json(request) == {"a": 1}

    def test_put_raw_bytes(self, dw_api, dw_client):
        """With dump_data off, bytes are sent untouched."""
        dw_api.put(URL, body="")
        dw_client.put(
            URL,
            data=b"a,b\n1,2\n",
            extra_headers={"content-type": "text/csv"},
            dump_data=False,
        )
        request = dw_api.calls[0].request
        assert request.body == b"a,b\n1,2\n"
        assert request.headers["content-type"] == "text/csv"

    def test_delete_with_json_body(self, dw_api, dw_client):
        """DELETE can carry a JSON body and returns True."""
        dw_api.delete(URL, body="")
        assert dw_client.delete(URL, data={"memberIds": [1, 2]}) is True
        request = dw_api.calls[0].request
        assert request.method == "DELETE"
        assert sent_json(request) == {"memberIds": [1, 2]}

    def test_delete_without_body(self, dw_api, dw_client):
        """DELETE without data sends no body."""
        dw_api.delete(URL, body="")
        assert dw_client.delete(URL) is True
        assert dw_api.calls[0].request.body is None


class TestTimeouts:
    """Timeouts are passed straight through to requests."""

    @pytest.mark.parametrize(
        ("verb", "default"),
        [("get", 15), ("post", 30), ("patch", 15), ("put", 15), ("delete", 15)],
    )
    def test_default_timeouts(self, dw_api, dw_client, verb, default):
        """Each verb has its documented default timeout."""
        dw_api.add(verb.upper(), URL, json={})
        getattr(dw_client, verb)(URL)
        assert dw_api.calls[0].request.req_kwargs["timeout"] == default

    @pytest.mark.parametrize("verb", ["get", "post", "patch", "put", "delete"])
    def test_custom_timeout(self, dw_api, dw_client, verb):
        """A caller-supplied timeout replaces the default."""
        dw_api.add(verb.upper(), URL, json={})
        getattr(dw_client, verb)(URL, timeout=3)
        assert dw_api.calls[0].request.req_kwargs["timeout"] == 3

    @pytest.mark.parametrize("verb", ["get", "post", "patch", "put", "delete"])
    def test_timeout_error_propagates(self, dw_api, dw_client, verb):
        """A requests timeout is not swallowed or remapped."""
        dw_api.add(verb.upper(), URL, body=requests.exceptions.Timeout("slow"))
        with pytest.raises(requests.exceptions.Timeout):
            getattr(dw_client, verb)(URL)


class TestErrorMapping:
    """Failed responses become the library's own exceptions."""

    @pytest.mark.parametrize("verb", ["get", "post", "patch", "put", "delete"])
    @pytest.mark.parametrize("status", [400, 401, 403, 404, 422, 500, 502])
    def test_failure_status_raises_failed_request(
        self, dw_api, dw_client, verb, status
    ):
        """Any non-429 error status raises FailedRequestError, not RateLimitError."""
        dw_api.add(verb.upper(), URL, body="nope", status=status)
        with pytest.raises(FailedRequestError) as info:
            getattr(dw_client, verb)(URL)
        assert not isinstance(info.value, RateLimitError)
        assert str(info.value) == (
            f"Request failed with status code {status}. Response content: b'nope'"
        )

    @pytest.mark.parametrize("verb", ["get", "post", "patch", "put", "delete"])
    def test_429_raises_rate_limit_with_api_message(self, dw_api, dw_client, verb):
        """A 429 raises RateLimitError carrying the API's message."""
        dw_api.add(verb.upper(), URL, json={"message": "Slow down"}, status=429)
        with pytest.raises(RateLimitError) as info:
            getattr(dw_client, verb)(URL)
        assert info.value.status_code == 429
        assert info.value.error_message == "Slow down"
        assert str(info.value) == "Rate limit exceeded. Slow down"

    def test_429_with_unparseable_body_uses_default_message(self, dw_api, dw_client):
        """A 429 whose body is not JSON still raises with a default message."""
        dw_api.get(URL, body="<html>", status=429)
        with pytest.raises(RateLimitError) as info:
            dw_client.get(URL)
        assert info.value.error_message == "Rate limit exceeded"

    def test_rate_limit_is_a_failed_request(self):
        """Callers catching FailedRequestError also catch rate limits."""
        assert issubclass(RateLimitError, FailedRequestError)

    def test_rate_limit_names_resource_type(self):
        """The optional resource type appears in the message."""
        response = requests.Response()
        response.status_code = 429
        response._content = b'{"message": "Too many"}'
        error = RateLimitError(response, resource_type="workspaces")
        assert str(error) == "Rate limit exceeded for workspaces. Too many"
        assert error.resource_type == "workspaces"
