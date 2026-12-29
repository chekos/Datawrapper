"""The library's own calls must not raise deprecation warnings at its users."""

from __future__ import annotations

import warnings

import pandas as pd
import pytest

import datawrapper as dw

from .conftest import API

CHARTS = f"{API}/v3/charts"
INFO = {"id": "abc12", "type": "d3-lines", "title": "t", "metadata": {}}


@pytest.fixture
def no_deprecations():
    """Turn every DeprecationWarning into an error for the test."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        yield


def test_create_get_and_update_do_not_warn(dw_api, no_deprecations):
    """create(), dw.get_chart() and update() finish without a DeprecationWarning."""
    dw_api.post(CHARTS, json=INFO)
    dw_api.put(f"{CHARTS}/abc12/data", json={})
    dw_api.patch(f"{CHARTS}/abc12", json=INFO)
    dw_api.get(f"{CHARTS}/abc12", json=INFO)
    dw_api.get(f"{CHARTS}/abc12/data", body="a,b\n1,2\n", content_type="text/csv")

    df = pd.DataFrame({"a": [1], "b": [2]})
    created = dw.LineChart(title="t", data=df).create(access_token="x")
    assert created.chart_id == "abc12"

    chart = dw.get_chart("abc12", access_token="x")
    assert chart.chart_id == "abc12"

    chart.update(access_token="x")


def test_public_legacy_methods_still_warn(dw_api, dw_client):
    """Calling the legacy client directly still raises the warnings."""
    dw_api.get(f"{CHARTS}/abc12", json=INFO)
    with pytest.warns(DeprecationWarning, match=r"get_chart\(\) is deprecated"):
        dw_client.get_chart("abc12")
