"""The old client method names still work and tell the caller what to use instead."""

from __future__ import annotations

import logging

import pytest

API = "https://api.datawrapper.de/v3"


@pytest.mark.parametrize(
    ("old_name", "args", "url", "new_name"),
    [
        ("chart_properties", ("abc12",), f"{API}/charts/abc12", "get_chart"),
        ("chart_data", ("abc12",), f"{API}/charts/abc12/data", "get_data"),
        pytest.param(
            "account_info",
            (),
            f"{API}/me",
            "get_my_account",
            marks=pytest.mark.xfail(
                strict=True,
                reason="The warning names get_account_info, which does not exist.",
            ),
        ),
    ],
)
def test_alias_logs_replacement_and_makes_the_same_request(
    dw_api, dw_client, caplog, old_name, args, url, new_name
):
    """Each old alias logs a warning that names its replacement and then calls it."""
    dw_api.get(url, json={"id": "abc12"}, content_type="application/json")
    with caplog.at_level(logging.WARNING, logger="datawrapper"):
        getattr(dw_client, old_name)(*args)
    assert "deprecated" in caplog.text
    assert f"Use {new_name} instead" in caplog.text
    assert dw_api.calls[0].request.url == url


def test_update_metadata_alias_logs_replacement(dw_api, dw_client, caplog):
    """update_metadata warns and names update_chart."""
    dw_api.patch(f"{API}/charts/abc12", json={"id": "abc12"})
    with caplog.at_level(logging.WARNING, logger="datawrapper"):
        dw_client.update_metadata("abc12", {"k": "v"})
    assert "deprecated" in caplog.text
    assert "update_chart" in caplog.text
