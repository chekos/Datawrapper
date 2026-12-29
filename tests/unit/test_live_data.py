"""What a chart with live data writes and reads, without any requests."""

import pytest

from datawrapper import BaseChart, LineChart, LocatorMap, TableChart, Transform
from datawrapper.charts.registry import CHART_CLASSES

URL = "https://example.com/live.csv"
OTHER = "https://example.com/other.csv"


def data_settings(chart: BaseChart) -> tuple[str, str, bool]:
    """Give the three live data settings a chart would save."""
    data = chart.serialize_model()["metadata"]["data"]
    return (data["upload-method"], data["external-data"], data["use-datawrapper-cdn"])


def loaded(url: str = URL, cdn: bool = False) -> LineChart:
    """Build a live chart the way get() leaves it."""
    saved = {
        "type": "d3-lines",
        "metadata": {
            "data": {
                "upload-method": "external-data",
                "external-data": url,
                "use-datawrapper-cdn": cdn,
            }
        },
    }
    chart = LineChart(**LineChart.deserialize_model(saved))
    chart.chart_id = "abc12"
    chart._saved_live_url = chart.live_data_url
    return chart


def test_chart_without_live_data_sends_no_external_data() -> None:
    """A chart that is not live is written as before."""
    chart = LineChart(title="t")
    assert "externalData" not in chart.serialize_model()
    assert data_settings(chart) == ("copy", "", True)


def test_empty_live_url_on_a_new_chart_changes_nothing() -> None:
    """Passing the default on purpose does not add the key."""
    assert "externalData" not in LineChart(live_data_url="").serialize_model()


@pytest.mark.parametrize(
    "chart_class", CHART_CLASSES.values(), ids=lambda c: c.__name__
)
def test_every_chart_class_with_a_table_writes_live_settings(
    chart_class: type[BaseChart],
) -> None:
    """Every class but the locator map sends the address."""
    chart = chart_class(
        live_data_url=URL, transformations={"use_datawrapper_cdn": False}
    )
    if chart_class is LocatorMap:
        with pytest.raises(ValueError, match="cannot use live_data_url"):
            chart.serialize_model()
        return
    assert chart.serialize_model()["externalData"] == URL
    assert data_settings(chart) == ("external-data", URL, False)


def test_locator_map_of_base_chart_refuses_live_data() -> None:
    """The check follows the chart type, not the class."""
    chart = BaseChart(chart_type="locator-map", live_data_url=URL)
    with pytest.raises(ValueError, match="not a table"):
        chart.serialize_model()


def test_cdn_address_waits_for_the_chart_id() -> None:
    """With Datawrapper's servers, the address needs the chart's ID."""
    chart = LineChart(live_data_url=URL)
    assert "externalData" not in chart.serialize_model()
    chart.chart_id = "xyz99"
    assert (
        chart.serialize_model()["externalData"]
        == "https://static.dwcdn.net/data/xyz99.csv"
    )


def test_live_data_set_only_through_transformations() -> None:
    """The older way of setting it sends the address too."""
    chart = LineChart(
        transformations=Transform(
            upload_method="external-data",
            external_data=URL,
            use_datawrapper_cdn=False,
        )
    )
    assert chart.serialize_model()["externalData"] == URL
    assert data_settings(chart) == ("external-data", URL, False)


def test_live_url_field_wins_over_transformations() -> None:
    """A new chart with both uses the field."""
    chart = LineChart(
        live_data_url=OTHER,
        transformations={"upload_method": "copy", "external_data": URL},
    )
    assert data_settings(chart) == ("external-data", OTHER, True)


def test_loading_fills_the_field() -> None:
    """A saved live chart reads its address back."""
    assert loaded().live_data_url == URL


def test_saved_address_of_a_copy_chart_is_not_live() -> None:
    """An address left over on an uploaded chart does not make it live."""
    saved = {
        "type": "d3-lines",
        "metadata": {"data": {"upload-method": "copy", "external-data": URL}},
    }
    chart = LineChart(**LineChart.deserialize_model(saved))
    assert chart.live_data_url == ""
    assert "externalData" not in chart.serialize_model()
    assert data_settings(chart) == ("copy", URL, True)


def test_clearing_the_field_turns_live_data_off() -> None:
    """All three settings are emptied."""
    chart = loaded()
    chart.live_data_url = ""
    assert chart.serialize_model()["externalData"] == ""
    assert data_settings(chart) == ("copy", "", False)


def test_changing_the_field_on_a_loaded_chart() -> None:
    """The new address wins over the one in transformations."""
    chart = loaded()
    chart.live_data_url = OTHER
    assert chart.serialize_model()["externalData"] == OTHER
    assert data_settings(chart) == ("external-data", OTHER, False)


def test_changing_transformations_on_a_loaded_chart() -> None:
    """With the field untouched, transformations decides."""
    chart = loaded()
    assert isinstance(chart.transformations, Transform)
    chart.transformations.external_data = OTHER
    assert chart.serialize_model()["externalData"] == OTHER


def test_turning_off_through_transformations() -> None:
    """Switching the upload method back empties the address at the top."""
    chart = loaded()
    assert isinstance(chart.transformations, Transform)
    chart.transformations.upload_method = "copy"
    assert chart.serialize_model()["externalData"] == ""


def test_table_reads_the_live_address() -> None:
    """Classes with their own reading keep the field."""
    settings = TableChart.deserialize_model(
        {
            "type": "tables",
            "metadata": {
                "data": {"upload-method": "external-data", "external-data": URL}
            },
        }
    )
    assert settings["live_data_url"] == URL
