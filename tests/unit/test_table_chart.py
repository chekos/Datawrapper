"""Each rule of the table class, checked on the settings it saves."""

import csv as csv_module
import json
import warnings
from io import StringIO

import pandas as pd
import pytest
import responses
from pydantic import ValidationError

from datawrapper.chart_data import ChartDataReader
from datawrapper.charts import TableChart, TableHeader, TableTextStyle
from datawrapper.charts.base import JsonObject
from tests.utils.roundtrip import build_chart, load_sample, sample_names


def saved(chart: TableChart) -> JsonObject:
    """Give the ``visualize`` settings a chart saves.

    Args:
        chart: The chart to write out.

    Returns:
        The ``metadata.visualize`` dictionary.

    Examples:
        ``saved(TableChart())["perPage"]`` is ``20``.
    """
    return chart.serialize_model()["metadata"]["visualize"]


def loaded(visualize: JsonObject) -> TableChart:
    """Build a table from saved ``visualize`` settings, as ``get()`` would.

    Args:
        visualize: The settings as Datawrapper sends them.

    Returns:
        The chart.

    Examples:
        ``loaded({"striped": True}).striped`` is ``True``.
    """
    response: JsonObject = {"type": "tables", "metadata": {"visualize": visualize}}
    return TableChart(**TableChart.deserialize_model(response))


@pytest.mark.parametrize(
    ("field", "value", "key"),
    [
        ("per_page", 7, "perPage"),
        ("show_rank", True, "showRank"),
        ("searchable", True, "searchable"),
        ("sort_table", True, "sortTable"),
        ("sort_direction", "asc", "sortDirection"),
        ("striped", True, "striped"),
        ("compact_mode", True, "compactMode"),
        ("mobile_fallback", True, "mobileFallback"),
        ("markdown", True, "markdown"),
        ("merge_empty_cells", True, "mergeEmptyCells"),
        ("first_column_is_sticky", True, "firstColumnIsSticky"),
        ("first_row_is_header", True, "firstRowIsHeader"),
    ],
)
def test_simple_setting_is_saved_and_read(field, value, key):
    """Each simple setting is written under Datawrapper's name and read back."""
    visualize = saved(TableChart(**{field: value}))
    assert visualize[key] == value
    assert getattr(loaded(visualize), field) == value


def test_paging_is_saved_as_one_object():
    """Paging on/off and position share one setting."""
    chart = TableChart(pagination=False, pagination_position="bottom")
    assert saved(chart)["pagination"] == {"enabled": False, "position": "bottom"}


@pytest.mark.parametrize("old", [True, False])
def test_old_paging_spelling_loads_and_saves_the_current_form(old):
    """``pagination: true`` or ``false`` becomes the object form."""
    chart = loaded({"pagination": old})
    assert chart.pagination is old
    assert saved(chart)["pagination"] == {"enabled": old, "position": "top"}


def test_false_color_means_no_color():
    """Old charts save ``false`` for no color; it stays ``false``."""
    chart = loaded(
        {"header": {"style": {"bold": True, "color": False, "background": False}}}
    )
    assert chart.header.style.color is None
    style = saved(chart)["header"]["style"]
    assert style["color"] is False
    assert style["background"] is False


def test_sort_by_turns_sorting_on():
    """Datawrapper ignores ``sortBy`` unless ``sortTable`` is on."""
    assert saved(TableChart(sort_by="a"))["sortTable"] is True
    chart = TableChart()
    chart.sort_by = "a"
    assert saved(chart)["sortTable"] is True
    assert saved(chart)["sortBy"] == "a"


def test_sort_table_given_as_off_stays_off():
    """An explicit ``sort_table=False`` is not overridden when building."""
    assert TableChart(sort_by="a", sort_table=False).sort_table is False


@pytest.mark.parametrize("extra", [{"sortTable": False}, {}])
def test_loading_does_not_turn_sorting_on(extra):
    """A saved sort column with sorting off is read as it is."""
    chart = loaded({"sortBy": "a", **extra})
    assert chart.sort_table is False
    assert saved(chart)["sortTable"] is False


def test_clearing_sort_by_sends_null():
    """A missing key keeps the old value on the server, so ``null`` is sent."""
    chart = loaded({"sortBy": "a", "sortTable": True})
    chart.sort_by = None
    assert saved(chart)["sortBy"] is None


@pytest.mark.parametrize("shown", [True, False])
def test_show_header_writes_both_settings(shown):
    """A new chart writes ``showHeader`` and ``noHeader`` to match."""
    visualize = saved(TableChart(show_header=shown))
    assert visualize["showHeader"] is shown
    assert visualize["noHeader"] is not shown


@pytest.mark.parametrize(
    "visualize", [{"noHeader": True, "showHeader": True}, {"showHeader": False}]
)
def test_either_saved_setting_hides_the_header(visualize):
    """A loaded chart is left as saved, and turning the header on rewrites both."""
    chart = loaded(visualize)
    assert chart.show_header is False
    assert {k: saved(chart).get(k) for k in visualize} == visualize
    chart.show_header = True
    assert saved(chart)["showHeader"] is True
    assert saved(chart)["noHeader"] is False


def test_header_defaults_match_datawrapper():
    """An untouched header saves Datawrapper's defaults."""
    assert saved(TableChart())["header"] == {
        "style": {"bold": True, "italic": False, "fontSize": 1.1},
        "borderTop": "none",
        "borderTopColor": "#333333",
        "borderBottom": "2px",
        "borderBottomColor": "#333333",
    }


def test_header_style_keeps_the_defaults_it_does_not_set():
    """Setting one style leaves the header bold and at its usual size."""
    chart = TableChart(header=TableHeader(style=TableTextStyle(italic=True)))
    assert saved(chart)["header"]["style"] == {
        "bold": True,
        "italic": True,
        "fontSize": 1.1,
    }


def test_header_accepts_a_dictionary():
    """A plain dictionary works in place of ``TableHeader``."""
    chart = TableChart(header={"style": {"color": "#000000"}, "border_top": "1px"})
    assert saved(chart)["header"]["style"]["color"] == "#000000"
    assert saved(chart)["header"]["borderTop"] == "1px"


def test_clearing_a_header_style_sends_false():
    """A missing key keeps the old value on the server, so ``false`` is sent."""
    old = {"color": 0, "background": "#ffffff", "underline": True}
    chart = loaded({"header": {"style": dict(old)}})
    for name in old:
        setattr(chart.header.style, name, None)
    style = saved(chart)["header"]["style"]
    assert [style[name] for name in old] == [False, False, False]


def test_new_table_sends_nothing_to_clear():
    """A table that never had a setting does not send a value to clear it."""
    visualize = saved(TableChart())
    assert "sortBy" not in visualize
    assert not {"color", "background", "underline"} & set(visualize["header"]["style"])


def test_unknown_border_width_is_rejected():
    """Only the widths Datawrapper offers are accepted."""
    with pytest.raises(ValidationError):
        TableHeader(border_top="4px")


def test_settings_without_fields_survive():
    """Column, row, heatmap and legend settings are written back as loaded."""
    kept = {
        "columns": {"a.b": {"width": 0.3}},
        "rows": {"row-0": {"sticky": True}},
        "heatmap": {"mode": "discrete"},
        "legend": {"enabled": True, "new-setting": 1},
    }
    visualize = saved(loaded(dict(kept)))
    assert {key: visualize[key] for key in kept} == kept


def test_data_with_awkward_column_names_is_sent_as_is():
    """Dots, commas and spaces in column names reach the data upload."""
    frame = pd.DataFrame({"a.b": [1], "c, d": [2], "e f": [3]})
    assert TableChart(data=frame).serialize_data() == 'a.b,"c, d",e f\n1,2,3\n'


@pytest.mark.parametrize("name", sample_names("table"))
def test_loading_and_changing_one_setting_leaves_the_rest(name):
    """Change one setting on a real table: nothing else saved changes."""
    metadata, csv = load_sample("table", name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        chart = build_chart(TableChart, metadata, csv)
    assert isinstance(chart, TableChart)
    before = saved(chart)
    chart.striped = not chart.striped
    after = saved(chart)
    assert after == {**before, "striped": chart.striped}
    original = metadata["metadata"]["visualize"]
    for key in ("columns", "rows", "heatmap", "legend"):
        assert after.get(key) == original.get(key)


CHART_URL = "https://api.datawrapper.de/v3/charts/abc12"


def rows_of(text: str, delimiter: str) -> list[list[str]]:
    """Split CSV text into rows as wide as the header.

    A short or blank line has empty cells where nothing was written.

    Args:
        text: The CSV text.
        delimiter: Its delimiter.

    Returns:
        The rows, the header first.

    Examples:
        ``rows_of("a,b\\n\\n", ",")`` is ``[["a", "b"], ["", ""]]``.
    """
    rows = list(csv_module.reader(StringIO(text), delimiter=delimiter))
    return [row + [""] * (len(rows[0]) - len(row)) for row in rows]


def serve(visualize: JsonObject, data: str) -> None:
    """Answer the requests that load and update a table.

    Args:
        visualize: The saved ``visualize`` settings.
        data: The saved CSV text.

    Returns:
        None.

    Examples:
        ``serve({}, "a\\n1\\n")`` inside ``@responses.activate``.
    """
    metadata = {"visualize": visualize}
    chart = {"id": "abc12", "type": "tables", "title": "t", "metadata": metadata}
    responses.add(responses.GET, CHART_URL, json=chart)
    responses.add(
        responses.GET,
        f"{CHART_URL}/data",
        body=data,
        content_type="text/csv; charset=utf-8",
    )
    responses.add(responses.PUT, f"{CHART_URL}/data", status=204)
    responses.add(responses.PATCH, CHART_URL, json=chart)


def last_sent() -> JsonObject:
    """Give the ``visualize`` settings of the latest update.

    Returns:
        The settings as they were sent.

    Examples:
        ``last_sent()["noHeader"]`` after ``chart.update()``.
    """
    body = [c.request.body for c in responses.calls if c.request.method == "PATCH"]
    return json.loads(body[-1])["metadata"]["visualize"]


@pytest.mark.parametrize("name", sample_names("table"))
@responses.activate
def test_data_of_a_loaded_table_is_uploaded_unchanged(name):
    """Every row and cell comes back, including blank rows and text like "Inf"."""
    metadata, text = load_sample("table", name)
    serve(metadata["metadata"]["visualize"], text)
    chart = TableChart.get("abc12", access_token="test-token")
    uploaded = chart.serialize_data()
    delimiter = ChartDataReader().guess_delimiter(text)
    assert rows_of(uploaded, ",") == rows_of(text, delimiter)


@responses.activate
def test_loaded_table_keeps_blank_rows_and_useful_types():
    """A blank row stays a row, and number columns are still numbers."""
    serve({}, "year,rate,x\n\n1976,1.5,Inf\n")
    chart = TableChart.get("abc12", access_token="test-token")
    assert chart.data["year"].tolist() == [pd.NA, 1976]
    assert chart.data["rate"].dtype == float
    assert chart.serialize_data() == "year,rate,x\n,,\n1976,1.5,Inf\n"


@responses.activate
def test_showing_the_header_again_on_the_same_object():
    """``noHeader: false`` is sent even though the loaded chart never had it."""
    serve({"showHeader": True}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    for shown in (False, True, False):
        chart.show_header = shown
        chart.update()
        assert last_sent()["showHeader"] is shown
        assert last_sent()["noHeader"] is not shown


@responses.activate
def test_hiding_the_header_again_on_the_same_object():
    """A table loaded hidden can be shown and then hidden again."""
    serve({"showHeader": False, "noHeader": True}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    for shown in (True, False):
        chart.show_header = shown
        chart.update()
        assert last_sent()["noHeader"] is not shown


@responses.activate
def test_a_new_table_can_clear_what_it_saved():
    """Settings sent by ``create()`` are cleared by a later ``update()``."""
    serve({}, "a\n1\n")
    responses.add(responses.POST, CHART_URL.rsplit("/", 1)[0], json={"id": "abc12"})
    chart = TableChart(
        data=[{"a": 1}],
        sort_by="a",
        header=TableHeader(style=TableTextStyle(color="#000000")),
    )
    chart.create(access_token="test-token")
    chart.sort_by = None
    chart.header.style.color = None
    chart.update()
    assert last_sent()["sortBy"] is None
    assert last_sent()["header"]["style"]["color"] is False


@pytest.mark.parametrize(
    "data", [pd.DataFrame({"a": [1], "b": [2]}), [{"a": 1}, {"b": 2}]]
)
def test_unknown_sort_column_is_rejected(data):
    """A typo in ``sort_by`` raises and lists the columns there are."""
    message = "'Typo' is not in the data. Available columns: 'a', 'b'"
    with pytest.raises(ValueError, match=message):
        TableChart(data=data, sort_by="Typo")
    chart = TableChart(data=data)
    with pytest.raises(ValueError, match=message):
        chart.sort_by = "Typo"
    assert chart.sort_by is None
    chart.sort_by = "b"
    with pytest.raises(ValueError, match="'b' is not in the data"):
        chart.data = pd.DataFrame({"a": [1]})


@responses.activate
def test_a_saved_sort_column_missing_from_the_data_still_loads():
    """Loading never fails on what is already saved."""
    serve({"sortBy": "gone", "sortTable": True}, "a\n1\n")
    assert TableChart.get("abc12", access_token="test-token").sort_by == "gone"


@pytest.mark.parametrize(
    ("visualize", "field", "value"),
    [
        ({"sortDirection": ""}, "sort_direction", "desc"),
        ({"pagination": {"position": ""}}, "pagination_position", "top"),
    ],
)
def test_wrong_saved_words_are_left_out(visualize, field, value):
    """A saved value the field does not take gives the default."""
    assert getattr(loaded(visualize), field) == value


@pytest.mark.parametrize(("width", "read"), [("0px", "none"), ("9px", "2px")])
def test_wrong_saved_border_widths_load(width, read):
    """``"0px"`` is no line, and an unknown width gives the default."""
    assert loaded({"header": {"borderBottom": width}}).header.border_bottom == read
