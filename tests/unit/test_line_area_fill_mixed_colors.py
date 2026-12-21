"""A line chart writes back the ``useMixedColors`` value it read for an area fill."""

from datawrapper.charts import AreaFill, LineChart
from tests.utils.roundtrip import build_chart, load_sample


def _fills(name: str) -> list[dict]:
    metadata, csv = load_sample("line", name)
    chart = build_chart(LineChart, metadata, csv)
    return chart.serialize_model()["metadata"]["visualize"]["custom-area-fills"]


def test_false_with_a_negative_color_is_kept_for_land_temps():
    """land-temps stores colorNegative '#E31A1C' with useMixedColors false."""
    fills = _fills("land-temps")
    assert [f["useMixedColors"] for f in fills] == [False]
    assert fills[0]["colorNegative"] == "#E31A1C"


def test_false_with_a_negative_color_is_kept_for_covid():
    fills = _fills("covid")
    assert [f["useMixedColors"] for f in fills] == [False, False]


def test_a_new_fill_with_a_negative_color_still_turns_mixed_colors_on():
    fill = AreaFill(from_column="a", to_column="b", color_negative="#0000ff")
    assert fill.use_mixed_colors is True
    assert fill.serialize_model()["useMixedColors"] is True


def test_an_explicit_false_is_kept_on_a_new_fill():
    fill = AreaFill(
        from_column="a", to_column="b", color_negative="#0000ff", use_mixed_colors=False
    )
    assert fill.serialize_model()["useMixedColors"] is False
