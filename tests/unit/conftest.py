"""Shared fixtures and helpers for tests that fake the Datawrapper HTTP layer."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
import responses

from datawrapper import Datawrapper

API = "https://api.datawrapper.de"
TOKEN = "test-token"


@pytest.fixture
def dw_api() -> Iterator[responses.RequestsMock]:
    """Fake the Datawrapper web API and fail if a registered route is never hit."""
    with responses.RequestsMock(assert_all_requests_are_fired=True) as rsps:
        yield rsps


@pytest.fixture
def dw_client() -> Datawrapper:
    """A legacy client with a known token."""
    return Datawrapper(access_token=TOKEN)


def sent_query(request: Any) -> dict[str, str]:
    """Return the query string of a recorded request as a flat dictionary."""
    return {k: v[0] for k, v in parse_qs(urlsplit(request.url).query).items()}


def sent_json(request: Any) -> Any:
    """Return the JSON body of a recorded request, or None if it had no body."""
    body = request.body
    if body is None:
        return None
    if isinstance(body, bytes):
        body = body.decode("utf-8")
    return json.loads(body)
