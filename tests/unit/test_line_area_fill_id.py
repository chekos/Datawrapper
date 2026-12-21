"""A line chart keeps the id of each custom area fill it reads."""

from datawrapper.charts import AreaFill, LineChart
from tests.utils.roundtrip import build_chart, load_sample


def _fills(name: str) -> list[dict]:
    metadata, csv = load_sample("line", name)
    chart = build_chart(LineChart, metadata, csv)
    return chart.serialize_model()["metadata"]["visualize"]["custom-area-fills"]


def test_land_temps_fill_keeps_its_id():
    assert [f["id"] for f in _fills("land-temps")] == ["1c1c1c1c1c"]


def test_covid_fills_keep_their_ids_in_order():
    assert [f["id"] for f in _fills("covid")] == ["h94bv979wx", "caym9qr917"]


def test_a_fill_without_an_id_is_written_without_one():
    fill = AreaFill(from_column="a", to_column="b")
    assert fill.id is None
    assert "id" not in fill.serialize_model()


def test_an_id_given_on_a_new_fill_is_written():
    fill = AreaFill(id="abcde12345", from_column="a", to_column="b")
    assert fill.serialize_model()["id"] == "abcde12345"
