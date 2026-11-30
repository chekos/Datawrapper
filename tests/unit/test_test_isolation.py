"""The test suite keeps a real access token and test layers out of the tests."""

import os

from datawrapper import Datawrapper


def test_environment_token_is_removed():
    """No test sees the developer's real token, even when the shell has one."""
    assert "DATAWRAPPER_ACCESS_TOKEN" not in os.environ


def test_client_default_token_is_not_the_import_time_token():
    """The token the client captured at import time is reset for each test."""
    assert Datawrapper()._access_token is None


def test_directory_sets_the_layer_marker(request):
    """A test in tests/unit/ is marked unit without saying so itself."""
    assert request.node.get_closest_marker("unit") is not None
    assert request.node.get_closest_marker("functional") is None
