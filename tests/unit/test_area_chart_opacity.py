"""An area chart's opacity of 0 is a real setting and must not read back as 0.8."""

import pytest

from datawrapper.charts import AreaChart


def _read(value: object) -> dict:
    """Read an API response whose only visualize setting is ``area-opacity``."""
    return AreaChart.deserialize_model(
        {
            "type": "d3-area",
            "title": "t",
            "metadata": {"visualize": {"area-opacity": value}},
        }
    )


@pytest.mark.parametrize(
    ("api_value", "expected"),
    [
        (0, 0.0),
        (0.0, 0.0),
        ("0", 0.0),
        (0.3, 0.3),
        ("0.5", 0.5),
        ("", 0.8),
        (None, 0.8),
    ],
)
def test_area_opacity_read_back(api_value: object, expected: float) -> None:
    """Zero stays zero; a missing or empty value gives the default of 0.8."""
    assert _read(api_value)["area_opacity"] == expected


def test_zero_opacity_round_trips() -> None:
    """AreaChart(area_opacity=0) is saved and read back as 0."""
    saved = AreaChart(title="t", data=[{"a": 1}], area_opacity=0).serialize_model()
    assert saved["metadata"]["visualize"]["area-opacity"] == 0
    assert AreaChart.deserialize_model(saved)["area_opacity"] == 0.0
