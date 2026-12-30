"""Each rule of the table class, checked on the settings it saves."""

import csv as csv_module
import json
import warnings
from copy import deepcopy
from io import StringIO

import numpy as np
import pandas as pd
import pytest
import responses
from pydantic import ValidationError

from datawrapper.chart_data import ChartDataReader
from datawrapper.charts import (
    MiniColumn,
    MiniLine,
    TableBar,
    TableChart,
    TableColorStop,
    TableColumn,
    TableHeader,
    TableHeatmap,
    TableLegend,
    TableRow,
    TableTextStyle,
)
from datawrapper.charts.base import JsonObject
from datawrapper.exceptions import FailedRequestError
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


@pytest.mark.parametrize("as_frame", [False, True])
def test_csv_row_endings_are_independent_of_platform(monkeypatch, as_frame):
    """Rows end in LF even where pandas would use CRLF, and cell line breaks survive."""
    monkeypatch.setattr("os.linesep", "\r\n")
    rows = [{"label": "first\r\nsecond", "value": 5}]
    chart = TableChart(data=pd.DataFrame(rows) if as_frame else rows)
    assert chart.serialize_data() == 'label,value\n"first\r\nsecond",5\n'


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


def columns_saved(chart: TableChart) -> JsonObject:
    """Give the ``columns`` settings a chart saves.

    Args:
        chart: The chart to write out.

    Returns:
        The ``metadata.visualize.columns`` dictionary.

    Examples:
        ``columns_saved(loaded({"columns": {}}))`` is ``{}``.
    """
    return saved(chart)["columns"]


@pytest.mark.parametrize(
    ("field", "value", "key"),
    [
        ("alignment", "right", "alignment"),
        ("alignment_vertical", "top", "alignmentVertical"),
        ("format", "0.0", "format"),
        ("fixed_width", True, "fixedWidth"),
        ("min_width", 80, "minWidth"),
        ("border_left", "2px", "borderLeft"),
        ("border_left_color", "#ff0000", "borderLeftColor"),
        ("show_on_mobile", False, "showOnMobile"),
        ("show_on_desktop", False, "showOnDesktop"),
        ("sortable", False, "sortable"),
        ("replace_flags", True, "replaceFlags"),
        ("use_category_colors", True, "customColor"),
    ],
)
def test_column_setting_is_saved_and_read(field, value, key):
    """Only the one setting is written, under Datawrapper's name, and read back."""
    chart = TableChart(columns=[TableColumn(column="a", **{field: value})])
    assert columns_saved(chart) == {"a": {key: value}}
    assert getattr(loaded(saved(chart)).columns[0], field) == value


def test_a_column_with_nothing_set_is_an_empty_entry():
    """Datawrapper fills in what a column does not set."""
    assert columns_saved(TableChart(columns=[TableColumn(column="a")])) == {"a": {}}
    assert "columns" not in saved(TableChart())


def test_column_text_style_writes_only_what_is_set():
    """A column style is not filled out with defaults."""
    style = TableTextStyle(bold=True, color="#000000", font_size=0.9)
    chart = TableChart(columns=[TableColumn(column="a", style=style)])
    assert columns_saved(chart) == {
        "a": {"style": {"bold": True, "color": "#000000", "fontSize": 0.9}}
    }
    assert loaded(saved(chart)).columns[0].style == style


@pytest.mark.parametrize(
    ("given", "written"),
    [
        ({"width": 0.25}, {"width": 0.25, "fixedWidth": True}),
        ({"width": 0.25, "fixed_width": False}, {"width": 0.25, "fixedWidth": False}),
        ({"flag_style": "circle"}, {"flagStyle": "circle", "replaceFlags": True}),
        ({"color_by": "b"}, {"customColorBy": "b", "customColor": True}),
        (
            {"background_colors": {"x": "#000000"}},
            {
                "customColorBackground": {"x": "#000000"},
                "customColor": True,
                "customColorBy": "a",
            },
        ),
        (
            {"text_colors": {"x": 1}, "color_by": "b"},
            {"customColorText": {"x": 1}, "customColor": True, "customColorBy": "b"},
        ),
    ],
)
def test_settings_turn_on_the_switch_they_need(given, written):
    """Building or assigning a setting turns on what makes it show."""
    assert TableColumn(column="a", **given).serialize_model() == written
    if "fixed_width" not in given:
        column = TableColumn(column="a")
        for name, value in sorted(given.items()):
            setattr(column, name, value)
        assert column.serialize_model() == written


def test_loading_turns_no_switch_on():
    """Real tables often hold a width or a color column with the switch off."""
    entry = {"width": 0.4, "flagStyle": "circle", "customColorBy": "b"}
    chart = loaded({"columns": {"a": dict(entry)}})
    column = chart.columns[0]
    assert (column.fixed_width, column.replace_flags) == (None, None)
    assert column.use_category_colors is None
    assert columns_saved(chart) == {"a": entry}


def test_colors_added_to_a_loaded_column_follow_that_column():
    """A saved ``customColorBy`` of ``0`` means no column, so the name is filled in."""
    chart = loaded({"columns": {"a": {"customColorBy": 0, "customColor": False}}})
    chart.columns[0].background_colors = {"x": "#000000"}
    assert columns_saved(chart)["a"]["customColor"] is True
    assert columns_saved(chart)["a"]["customColorBy"] == "a"


def test_unchanged_old_spellings_load_and_stay_as_saved():
    """Markers, empty lists and ``false`` colors load and are not rewritten."""
    entry = {
        "borderLeft": "0px",
        "borderLeftColor": False,
        "customColorBy": 0,
        "customColorText": [],
        "customColorBackground": {"__object": True},
        "style": {"color": False, "background": False},
    }
    chart = loaded({"columns": {"a": deepcopy(entry)}})
    column = chart.columns[0]
    assert column.border_left == "none"
    assert column.border_left_color is None
    assert column.style.color is None
    assert column.background_colors == {}
    assert column.text_colors == {}
    assert columns_saved(chart) == {"a": entry}


def test_a_changed_color_map_is_saved_without_the_marker():
    """Writing a map writes the current form."""
    chart = loaded({"columns": {"a": {"customColorBackground": {"__object": True}}}})
    chart.columns[0].background_colors = {"x": "#000000"}
    assert columns_saved(chart)["a"]["customColorBackground"] == {"x": "#000000"}


KEPT: JsonObject = {
    "showAsBar": True,
    "barColor": 0,
    "sparkline": {"enabled": True, "new-setting": 1},
    "heatmap": {"enabled": True},
    "append": "",
    "style": {"bold": True, "italic": True, "new-style": 1},
    "width": 0.3,
    "sortable": False,
}


def test_removing_a_sub_setting_removes_it_and_keeps_the_rest():
    """Bars, mini charts, heatmaps and unknown keys come back unchanged."""
    chart = loaded({"columns": {"a": deepcopy(KEPT)}})
    chart.columns[0].sortable = None
    chart.columns[0].style.italic = None
    expected = deepcopy(KEPT)
    del expected["sortable"]
    del expected["style"]["italic"]
    assert columns_saved(chart) == {"a": expected}


def test_replacing_a_column_entry_drops_what_it_does_not_set():
    """A new entry replaces the settings this class has fields for, not the others."""
    chart = loaded({"columns": {"a": deepcopy(KEPT)}})
    chart.columns = [TableColumn(column="a", format="0%")]
    entry = columns_saved(chart)["a"]
    assert entry["format"] == "0%"
    assert "width" not in entry
    assert entry["style"] == {"new-style": 1}
    assert "sparkline" not in entry
    assert "showAsBar" not in entry and "barColor" not in entry


@pytest.mark.parametrize("change", ["assign", "in place"])
def test_removing_a_column_entry_removes_it(change):
    """Both assigning a new list and editing the list drop the entry."""
    chart = loaded({"columns": {"a": {"width": 0.3}, "b": {"width": 0.4}}})
    if change == "assign":
        chart.columns = chart.columns[1:]
    else:
        del chart.columns[0]
    assert columns_saved(chart) == {"b": {"width": 0.4}}


def test_column_names_with_dots_commas_and_spaces():
    """Names are used as they are."""
    names = ["a.b", "c, d", "e f"]
    chart = TableChart(
        data=pd.DataFrame({name: [1] for name in names}),
        columns=[TableColumn(column=name, sortable=False) for name in names],
    )
    assert list(columns_saved(chart)) == names
    assert [column.column for column in loaded(saved(chart)).columns] == names


@pytest.mark.parametrize(
    "column",
    [TableColumn(column="Typo"), TableColumn(column="a", color_by="Typo")],
)
def test_unknown_column_is_rejected(column):
    """A typo raises when building and when assigning."""
    message = "'Typo' is not in the data. Available columns: 'a'"
    data = pd.DataFrame({"a": [1]})
    with pytest.raises(ValueError, match=message):
        TableChart(data=data, columns=[column])
    chart = TableChart(data=data)
    with pytest.raises(ValueError, match=message):
        chart.columns = [column]
    assert chart.columns == []
    with pytest.raises(ValueError, match=message):
        TableChart(columns=[column]).data = data


def test_new_data_that_drops_a_column_with_settings_is_rejected():
    """Settings the user still holds must have a column."""
    chart = TableChart(data=[{"a": 1}], columns=[TableColumn(column="a")])
    with pytest.raises(ValueError, match="'a' is not in the data"):
        chart.data = pd.DataFrame({"b": [1]})


def test_a_column_listed_twice_is_rejected():
    """One entry would silently win over the other."""
    with pytest.raises(ValueError, match="'a' more than once"):
        TableChart(columns=[TableColumn(column="a"), TableColumn(column="a")])


@responses.activate
def test_a_saved_column_missing_from_the_data_never_blocks():
    """Loading, replacing the data and reassigning the list all work."""
    serve({"columns": {"gone": {"customColorBy": "gone too"}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.data = pd.DataFrame({"b": [2]})
    chart.columns = list(chart.columns)
    assert chart.columns[0].column == "gone"


@pytest.mark.parametrize("name", sample_names("table"))
def test_changing_one_column_leaves_every_other_setting(name):
    """On a real table, one change to one column changes only that."""
    metadata, csv = load_sample("table", name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        chart = build_chart(TableChart, metadata, csv)
    assert isinstance(chart, TableChart)
    original = metadata["metadata"]["visualize"]["columns"]
    assert columns_saved(chart) == original
    column = chart.columns[0]
    column.sortable = not column.sortable
    expected = deepcopy(original)
    expected[column.column]["sortable"] = column.sortable
    assert columns_saved(chart) == expected


def sent_requests() -> list[tuple[str, object]]:
    """Give the writing requests made, in order.

    Returns:
        For each, its method and, for an update of settings, the columns sent.

    Examples:
        ``sent_requests()[0]`` is ``("PATCH", {"a": None})`` after removing a.
    """
    sent: list[tuple[str, object]] = []
    for call in responses.calls:
        method = str(call.request.method)
        if method == "PATCH":
            body = json.loads(call.request.body)
            body = body["metadata"]["visualize"].get("columns", "no columns")
            sent.append((method, body))
        elif method != "GET":
            sent.append((method, None))
    return sent


@responses.activate
def test_updating_a_loaded_table_nulls_a_removed_column():
    """A removed column: one request with ``null`` for it, then the data."""
    serve({"columns": {"a": {"width": 0.3}, "b": {"width": 0.4}}}, "a,b\n1,2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    del chart.columns[0]
    chart.update()
    assert sent_requests() == [
        ("PATCH", {"a": None, "b": {"width": 0.4}}),
        ("PUT", None),
    ]


@pytest.mark.parametrize(
    "change",
    [
        lambda chart: None,
        lambda chart: setattr(chart, "theme", "other"),
        lambda chart: setattr(chart.columns[0], "width", 0.5),
        lambda chart: chart.columns.append(TableColumn(column="b")),
    ],
)
@responses.activate
def test_nothing_is_nulled_when_nothing_saved_is_left_out(change):
    """Adding or changing settings needs only the one request."""
    serve({"columns": {"a": {"width": 0.3, "style": {"bold": True}}}}, "a,b\n1,2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    change(chart)
    chart.update()
    assert "null" not in json.dumps(patched()[0]["columns"])
    assert [method for method, _ in sent_requests()] == ["PATCH", "PUT"]


@responses.activate
def test_removing_a_setting_deep_inside_a_column_nulls_it():
    """A missing name at any depth is sent as ``null``."""
    serve({"columns": {"a": {"style": {"bold": True, "italic": True}}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns[0].style.italic = None
    chart.update()
    assert patched()[0]["columns"]["a"]["style"] == {"bold": True, "italic": None}


@responses.activate
def test_removing_every_column_entry_nulls_them():
    """An empty list still removes what was saved."""
    serve({"columns": {"a": {"width": 0.3}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns.clear()
    chart.update()
    assert sent_requests()[0] == ("PATCH", {"a": None})


@responses.activate
def test_loaded_table_without_columns_clears_nothing():
    """There is nothing to replace."""
    serve({}, "a\n1\n")
    TableChart.get("abc12", access_token="test-token").update()
    assert sent_requests() == [("PATCH", "no columns"), ("PUT", None)]


@responses.activate
def test_a_hand_set_chart_id_without_columns_keeps_the_saved_ones():
    """A fresh object must not wipe settings made in the editor."""
    serve({}, "a\n1\n")
    chart = TableChart(title="t")
    chart.chart_id = "abc12"
    chart.update(access_token="test-token")
    assert sent_requests() == [("PATCH", "no columns")]


@pytest.mark.parametrize("columns", [[], [TableColumn(column="a", sortable=False)]])
@responses.activate
def test_a_hand_set_chart_id_with_columns_given_replaces_them(columns):
    """Giving the list, even an empty one, replaces what is saved."""
    serve({"columns": {"z": {"width": 0.5}}}, "a\n1\n")
    chart = TableChart(columns=columns)
    chart.chart_id = "abc12"
    chart.update(access_token="test-token")
    assert [call.request.method for call in responses.calls] == ["GET", "PATCH"]
    assert patched()[0]["columns"]["z"] is None


@responses.activate
def test_columns_saved_by_create_can_be_removed():
    """The object remembers what it saved."""
    serve({}, "a\n1\n")
    responses.add(responses.POST, CHART_URL.rsplit("/", 1)[0], json={"id": "abc12"})
    chart = TableChart()
    chart.columns.append(TableColumn(column="a", sortable=False))
    chart.create(access_token="test-token")
    chart.columns.clear()
    chart.update()
    assert sent_requests()[-1] == ("PATCH", {"a": None})


@responses.activate
def test_a_mistake_in_the_data_is_raised_before_anything_is_cleared(mocker):
    """Nothing is sent when the data cannot be written out."""
    serve({"columns": {"a": {}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns.clear()
    mocker.patch.object(TableChart, "serialize_data", side_effect=TypeError("bad"))
    with pytest.raises(TypeError, match="bad"):
        chart.update()
    assert sent_requests() == []


def answer_writes(*statuses: int | Exception) -> None:
    """Answer the settings requests in turn, before ``serve()`` can.

    Args:
        *statuses: For each request, its status code or the error it raises.

    Returns:
        None.

    Examples:
        ``answer_writes(200, 500)`` fails the second request.
    """
    for status in statuses:
        if isinstance(status, Exception):
            responses.add(responses.PATCH, CHART_URL, body=status)
        else:
            responses.add(
                responses.PATCH, CHART_URL, status=status, json={"id": "abc12"}
            )


OLD_COLUMNS: JsonObject = {"a": {"width": 0.3}, "b": {"width": 0.4}}


def patched() -> list[JsonObject]:
    """Give the ``visualize`` settings of every settings request.

    Returns:
        The settings, in order.

    Examples:
        ``patched()[0]`` is ``{"columns": None}`` after clearing.
    """
    return [
        json.loads(call.request.body)["metadata"]["visualize"]
        for call in responses.calls
        if call.request.method == "PATCH"
    ]


@pytest.mark.parametrize("failure", [500, TimeoutError("slow")])
@responses.activate
def test_a_failed_save_sends_nothing_more(failure):
    """There is one request, so a failure leaves nothing half done to repair."""
    answer_writes(failure)
    serve({"columns": OLD_COLUMNS}, "a,b\n1,2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    del chart.columns[0]
    with pytest.raises((FailedRequestError, TimeoutError)):
        chart.update()
    assert [method for method, _ in sent_requests()] == ["PATCH"]


@responses.activate
def test_a_failed_read_before_a_save_sends_nothing():
    """Without knowing what is saved, nothing is written."""
    responses.add(responses.GET, CHART_URL, status=500)
    chart = TableChart(columns=[TableColumn(column="a")])
    chart.chart_id = "abc12"
    with pytest.raises(FailedRequestError):
        chart.update(access_token="test-token")
    assert sent_requests() == []


@responses.activate
def test_the_call_after_a_failed_save_reads_what_is_saved():
    """A save that timed out may have been applied, so the chart is read again."""
    answer_writes(TimeoutError("slow"))
    serve({"columns": {"a": {}}}, "a,b\n1,2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns.append(TableColumn(column="b"))
    with pytest.raises(TimeoutError):
        chart.update()
    applied = {"metadata": {"visualize": {"columns": {"a": {}, "b": {}}}}}
    responses.replace(responses.GET, CHART_URL, json=applied)
    del chart.columns[1]
    chart.update()
    assert patched()[1]["columns"] == {"a": {}, "b": None}


@responses.activate
def test_a_failed_data_upload_leaves_the_new_settings():
    """Nothing is sent back and nothing claims the columns are gone."""
    responses.add(responses.PUT, f"{CHART_URL}/data", status=500)
    serve({"columns": OLD_COLUMNS}, "a,b\n1,2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    del chart.columns[0]
    with pytest.raises(FailedRequestError):
        chart.update()
    assert len(patched()) == 1
    assert patched()[0]["columns"] == {"a": None, "b": {"width": 0.4}}


def test_a_saved_entry_that_is_not_a_dictionary_still_loads():
    """One odd entry never stops a chart from loading."""
    chart = loaded({"columns": {"a": None, "b": {"width": "wide"}}})
    assert columns_saved(chart) == {"b": {"width": "wide"}}
    assert loaded({"columns": []}).columns == []


def rows_saved(chart: TableChart) -> JsonObject:
    """Give the ``rows`` settings a chart saves.

    Args:
        chart: The chart to write out.

    Returns:
        The ``metadata.visualize.rows`` dictionary.

    Examples:
        ``rows_saved(loaded({"rows": {}}))`` is ``{}``.
    """
    return saved(chart)["rows"]


def written_rows() -> list[object]:
    """Give the settings sent by each writing request about rows, in order.

    Returns:
        For each, its method and, for an update of settings, the rows sent.

    Examples:
        ``written_rows()[0]`` is ``("PATCH", {"row-0": None})`` after removing it.
    """
    sent: list[object] = []
    for call in responses.calls:
        method = str(call.request.method)
        if method == "PATCH":
            body = json.loads(call.request.body)
            body = body["metadata"]["visualize"].get("rows", "no rows")
            sent.append((method, body))
        elif method != "GET":
            sent.append((method, None))
    return sent


@pytest.mark.parametrize(
    ("field", "value", "key"),
    [
        ("border_top_color", "#ff0000", "borderTopColor"),
        ("border_bottom_color", "#00ff00", "borderBottomColor"),
        ("override_format", True, "overrideFormat"),
        ("sticky", True, "sticky"),
        ("move_row", True, "moveRow"),
    ],
)
def test_row_setting_is_saved_and_read(field, value, key):
    """Only the one setting is written, under Datawrapper's name, and read back."""
    chart = TableChart(rows=[TableRow(row=2, **{field: value})])
    assert rows_saved(chart) == {"row-2": {key: value}}
    assert getattr(loaded(saved(chart)).rows[0], field) == value


@pytest.mark.parametrize(
    ("given", "written"),
    [
        ({"format": "0%"}, {"format": "0%", "overrideFormat": True}),
        (
            {"format": "0%", "override_format": False},
            {"format": "0%", "overrideFormat": False},
        ),
        ({"move_to": "bottom"}, {"moveTo": "bottom", "moveRow": True}),
        ({"border_top": "1px"}, {"borderTop": "1px", "borderTopColor": "#333333"}),
        (
            {"border_bottom": "3px"},
            {"borderBottom": "3px", "borderBottomColor": "#333333"},
        ),
        (
            {"border_top": "1px", "border_top_color": "#ff0000"},
            {"borderTop": "1px", "borderTopColor": "#ff0000"},
        ),
        ({"border_top": "none"}, {"borderTop": "none"}),
    ],
)
def test_row_settings_fill_in_what_they_need(given, written):
    """Building or assigning a setting adds what makes it show."""
    assert TableRow(row=0, **given).serialize_model() == written
    if "override_format" not in given:
        row = TableRow(row=0)
        for name, value in sorted(given.items(), reverse=True):
            setattr(row, name, value)
        assert row.serialize_model() == written


def test_row_text_style_writes_only_what_is_set():
    """A row style is not filled out with defaults."""
    style = TableTextStyle(bold=True, underline=True, background="#eeeeee")
    chart = TableChart(rows=[TableRow(row=0, style=style)])
    assert rows_saved(chart) == {
        "row-0": {"style": {"bold": True, "underline": True, "background": "#eeeeee"}}
    }
    assert loaded(saved(chart)).rows[0].style == style


def test_loading_a_row_fills_nothing_in():
    """The editor saves a format with the switch off; it stays off."""
    entry = {"format": "0,0.[00]", "moveTo": "top", "borderTop": "1px"}
    chart = loaded({"rows": {"row-0": dict(entry)}})
    row = chart.rows[0]
    assert (row.override_format, row.move_row, row.border_top_color) == (
        None,
        None,
        None,
    )
    assert rows_saved(chart) == {"row-0": entry}
    row.format = "0,0.[00]"
    assert rows_saved(chart) == {"row-0": {**entry, "overrideFormat": True}}


def test_unchanged_old_row_spellings_load_and_stay_as_saved():
    """``false`` colors and ``0px`` borders load and are not rewritten."""
    entry = {
        "borderTop": "0px",
        "borderTopColor": False,
        "style": {"color": False, "background": False},
        "stickTo": "top",
    }
    chart = loaded({"rows": {"row-0": deepcopy(entry)}})
    row = chart.rows[0]
    assert (row.border_top, row.border_top_color, row.style.color) == (
        "none",
        None,
        None,
    )
    assert rows_saved(chart) == {"row-0": entry}


ODD_ROWS: JsonObject = {
    "row--1": {"sticky": True, "stickTo": "top"},
    "row-01": {"sticky": True},
    "row-3": None,
}


def test_entries_that_are_not_data_rows_are_kept():
    """The editor's ``row--1`` and other odd entries are written back."""
    chart = loaded({"rows": {**deepcopy(ODD_ROWS), "row-0": {"sticky": True}}})
    assert [row.row for row in chart.rows] == [0]
    chart.rows.clear()
    assert rows_saved(chart) == ODD_ROWS


@pytest.mark.parametrize("change", ["assign", "in place"])
def test_removing_a_row_entry_removes_it(change):
    """Both assigning a new list and editing the list drop the entry."""
    chart = loaded({"rows": {"row-0": {"sticky": True}, "row-1": {"sticky": True}}})
    if change == "assign":
        chart.rows = chart.rows[1:]
    else:
        del chart.rows[0]
    assert rows_saved(chart) == {"row-1": {"sticky": True}}


@pytest.mark.parametrize("name", sample_names("table"))
def test_changing_one_row_leaves_every_other_setting(name):
    """On a real table, one change to one row changes only that."""
    metadata, csv = load_sample("table", name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        chart = build_chart(TableChart, metadata, csv)
    assert isinstance(chart, TableChart)
    original = metadata["metadata"]["visualize"]["rows"]
    assert rows_saved(chart) == original
    if not chart.rows:
        return
    row = chart.rows[0]
    row.sticky = not row.sticky
    expected = deepcopy(original)
    expected[f"row-{row.row}"]["sticky"] = row.sticky
    assert rows_saved(chart) == expected


@pytest.mark.parametrize("data", [pd.DataFrame({"a": [1, 2]}), [{"a": 1}, {"a": 2}]])
def test_a_row_past_the_end_is_rejected(data):
    """A wrong row number raises when building, assigning and replacing data."""
    message = "row 2, but the data has 2 rows"
    with pytest.raises(ValueError, match=message):
        TableChart(data=data, rows=[TableRow(row=2)])
    chart = TableChart(data=data)
    with pytest.raises(ValueError, match=message):
        chart.rows = [TableRow(row=2)]
    assert chart.rows == []
    chart.rows = [TableRow(row=1)]
    with pytest.raises(ValueError, match="row 1, but the data has 1 rows"):
        chart.data = pd.DataFrame({"a": [1]})
    with pytest.raises(ValueError, match=message):
        TableChart(rows=[TableRow(row=2)]).data = data


def test_a_negative_row_is_rejected():
    """Rows count from 0."""
    with pytest.raises(ValidationError):
        TableRow(row=-1)


def test_a_row_listed_twice_is_rejected():
    """One entry would silently win over the other."""
    with pytest.raises(ValueError, match="row 0 more than once"):
        TableChart(rows=[TableRow(row=0), TableRow(row=0)])


@responses.activate
def test_a_saved_row_past_the_end_never_blocks():
    """Loading, replacing the data and reassigning the list all work."""
    serve({"rows": {"row-9": {"sticky": True}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.data = pd.DataFrame({"a": [2]})
    chart.rows = list(chart.rows)
    assert chart.rows[0].row == 9


@responses.activate
def test_updating_a_loaded_table_nulls_a_removed_row():
    """One request with ``null`` for the row, then the data."""
    rows = {"row--1": {"sticky": False}, "row-0": {"sticky": True}}
    serve({"rows": {**rows, "row-1": {"sticky": True}}}, "a\n1\n2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    del chart.rows[1]
    chart.update()
    sent = written_rows()
    assert [entry[0] for entry in sent] == ["PATCH", "PUT"]
    assert sum(value is None for value in sent[0][1].values()) == 1


@responses.activate
def test_columns_and_rows_are_nulled_in_one_request():
    """Both lists lose their entries together."""
    serve({"columns": {"a": {}}, "rows": {"row-0": {}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns.clear()
    chart.rows.clear()
    chart.update()
    assert [call.request.method for call in responses.calls][-2:] == ["PATCH", "PUT"]
    assert patched() == [patched()[0]]
    assert patched()[0]["columns"] == {"a": None}
    assert patched()[0]["rows"] == {"row-0": None}


@responses.activate
def test_a_hand_set_chart_id_without_rows_keeps_the_saved_ones():
    """A fresh object must not wipe row settings made in the editor."""
    serve({}, "a\n1\n")
    chart = TableChart(title="t")
    chart.chart_id = "abc12"
    chart.update(access_token="test-token")
    assert written_rows() == [("PATCH", "no rows")]


@responses.activate
def test_rows_saved_by_create_can_be_removed():
    """The object remembers what it saved."""
    serve({}, "a\n1\n")
    responses.add(responses.POST, CHART_URL.rsplit("/", 1)[0], json={"id": "abc12"})
    chart = TableChart(rows=[TableRow(row=0, sticky=True)])
    chart.create(access_token="test-token")
    chart.rows.clear()
    chart.update()
    assert written_rows()[-1] == ("PATCH", {"row-0": None})


@pytest.mark.parametrize(
    ("column", "message"),
    [
        (TableColumn(column="a"), "'a' more than once"),
        (TableColumn(column="Typo"), "'Typo' is not in the data"),
    ],
)
@responses.activate
def test_a_column_added_in_place_is_checked_when_saved(column, message):
    """``append`` skips the list's checks, so they run again before anything goes."""
    serve({"columns": {"a": {"width": 0.3}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns.append(column)
    with pytest.raises(ValueError, match=message):
        chart.update()
    assert sent_requests() == []


@pytest.mark.parametrize("field", ["sort_by", "columns", "color_by"])
def test_names_are_known_without_their_outer_spaces(field):
    """Datawrapper trims header names, so the trimmed name is the one to give."""
    data = pd.DataFrame({" book2": [1], "  ": [2]})

    def build(name: str) -> TableChart:
        """Build a table that names one column.

        Args:
            name: The column name to use.

        Returns:
            The chart.

        Examples:
            ``build("book2")``.
        """
        if field == "sort_by":
            return TableChart(data=data, sort_by=name)
        if field == "columns":
            return TableChart(data=data, columns=[TableColumn(column=name)])
        column = TableColumn(column="X.1", color_by=name)
        return TableChart(data=data, columns=[column])

    assert saved(build("book2"))
    with pytest.raises(ValueError, match=r"Available columns: 'book2', 'X\.1'"):
        build(" book2")


@responses.activate
def test_a_saved_name_with_spaces_never_blocks():
    """Loading and saving do not compare what is saved with the data."""
    visualize = {"sortBy": " a", "columns": {" a": {"customColorBy": " a"}}}
    serve(visualize, " a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.update()
    assert last_sent()["columns"] == visualize["columns"]


@pytest.mark.parametrize(
    "build",
    [
        lambda: TableTextStyle(color=1),
        lambda: TableTextStyle(background=1),
        lambda: TableColumn(column="a", border_left_color=1),
        lambda: TableColumn(column="a", style={"color": 1}),
        lambda: TableHeader(border_top_color=1),
        lambda: TableHeader(border_bottom_color=1),
    ],
)
def test_palette_numbers_are_refused_where_datawrapper_ignores_them(build):
    """Only category and bar colors are looked up in the palette."""
    with pytest.raises(ValidationError, match="only a text color"):
        build()


def test_saved_palette_numbers_load_and_stay():
    """A number already on a chart is not a reason to fail or to rewrite it."""
    visualize: JsonObject = {
        "columns": {"a": {"borderLeftColor": 1, "style": {"color": 2}}},
        "header": {
            "borderTopColor": 3,
            "borderBottomColor": 4,
            "style": {"background": 5},
        },
    }
    chart = loaded(deepcopy(visualize))
    chart.columns[0].sortable = False
    assert columns_saved(chart)["a"]["borderLeftColor"] == 1
    assert columns_saved(chart)["a"]["style"] == {"color": 2}
    header = saved(chart)["header"]
    assert (header["borderTopColor"], header["borderBottomColor"]) == (3, 4)
    assert header["style"]["background"] == 5


@responses.activate
def test_clearing_width_returns_the_column_to_automatic_width():
    """``fixedWidth`` goes with the width."""
    serve({"columns": {"a": {"width": 0.3, "fixedWidth": True}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns[0].width = None
    assert chart.columns[0].fixed_width is None
    chart.update()
    assert patched() == [patched()[0]]
    assert patched()[0]["columns"] == {"a": {"width": None, "fixedWidth": None}}


@pytest.mark.parametrize("width", [0.0, -0.1, 1.5, 25.0])
def test_a_new_width_outside_the_table_is_refused(width):
    """A width is a share: above 0 and at most 1."""
    with pytest.raises(ValidationError, match="above 0 and at most 1"):
        TableColumn(column="a", width=width)
    with pytest.raises(ValidationError, match="above 0 and at most 1"):
        TableColumn(column="a").width = width


def test_a_saved_width_outside_the_table_loads():
    """What is saved is not checked."""
    chart = loaded({"columns": {"a": {"width": 25}}})
    assert columns_saved(chart) == {"a": {"width": 25}}


@pytest.mark.parametrize(
    "column",
    [
        TableColumn(column="a", background_colors={"x": "#000000"}, color_by=None),
        TableColumn(column="a", use_category_colors=True, text_colors={"x": 1}),
    ],
)
def test_colors_with_no_color_by_follow_the_column(column):
    """Without a column to follow Datawrapper draws no colors."""
    assert column.serialize_model()["customColorBy"] == "a"


@pytest.mark.parametrize("empty", [[], {"__object": True}])
def test_filling_an_empty_color_map_in_place_turns_colors_on(empty):
    """Editing the map is as good as assigning it."""
    entry = {"customColor": False, "customColorBackground": empty}
    chart = loaded({"columns": {"a": entry}})
    colors = chart.columns[0].background_colors
    assert colors == {}
    colors["x"] = "#000000"
    assert columns_saved(chart)["a"] == {
        "customColor": True,
        "customColorBackground": {"x": "#000000"},
        "customColorBy": "a",
    }


def test_editing_a_filled_color_map_leaves_the_switch_off():
    """Colors switched off in the editor stay off."""
    entry = {"customColor": False, "customColorBackground": {"x": "#000000"}}
    chart = loaded({"columns": {"a": entry}})
    assert chart.columns[0].background_colors is not None
    chart.columns[0].background_colors["y"] = "#ffffff"
    assert columns_saved(chart)["a"]["customColor"] is False


@pytest.mark.parametrize("when", ["built", "assigned"])
def test_a_switch_set_by_the_user_is_left_alone(when):
    """An explicit off wins over a map filled in place."""
    if when == "built":
        column = TableColumn(column="a", use_category_colors=False, text_colors={})
    else:
        column = TableColumn(column="a", text_colors={})
        column.use_category_colors = False
    assert column.text_colors is not None
    column.text_colors["x"] = "#000000"
    assert column.serialize_model()["customColor"] is False


@responses.activate
def test_only_the_list_that_lost_something_is_nulled():
    """Removing a row leaves the column settings in place."""
    serve({"columns": {"a": {}}, "rows": {"row-0": {"sticky": True}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.rows.clear()
    chart.update()
    assert patched()[0]["rows"] == {"row-0": None}
    assert patched()[0]["columns"] == {"a": {}}


@pytest.mark.parametrize(
    ("row", "message"),
    [(0, "row 0 more than once"), (5, "row 5, but the data has 1 rows")],
)
@responses.activate
def test_a_row_added_in_place_is_checked_when_saved(row, message):
    """``append`` skips the list's checks, so they run again before anything goes."""
    serve({"rows": {"row-0": {"sticky": True}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.rows.append(TableRow(row=row))
    with pytest.raises(ValueError, match=message):
        chart.update()
    assert sent_requests() == []


def test_a_row_read_from_datawrapper_is_not_checked_without_the_saved_copy():
    """A stale row the chart was loaded with never stops it from being written."""
    visualize: JsonObject = {"rows": {"row-9": {"sticky": True}}}
    response: JsonObject = {"type": "tables", "metadata": {"visualize": visualize}}
    init = TableChart.deserialize_model(response)
    chart = TableChart(**{**init, "data": pd.DataFrame({"a": [1]})})
    chart.raw_metadata = {}
    assert rows_saved(chart) == visualize["rows"]


@pytest.mark.parametrize(
    "build",
    [
        lambda: TableRow(row=0, border_top_color=1),
        lambda: TableRow(row=0, border_bottom_color=1),
        lambda: TableRow(row=0, style={"background": 1}),
    ],
)
def test_palette_numbers_are_refused_for_rows(build):
    """Rows take text colors only."""
    with pytest.raises(ValidationError, match="only a text color"):
        build()


def test_saved_palette_numbers_on_a_row_load_and_stay():
    """A number already on a chart is not a reason to fail or to rewrite it."""
    entry = {"borderTopColor": 1, "borderBottomColor": 2, "style": {"color": 3}}
    chart = loaded({"rows": {"row-0": deepcopy(entry)}})
    chart.rows[0].sticky = True
    assert rows_saved(chart) == {"row-0": {**entry, "sticky": True}}


@pytest.mark.parametrize(
    ("field", "value", "key", "written"),
    [
        ("color", "#cf0048", "barColor", "#cf0048"),
        ("color", 0, "barColor", 0),
        ("negative_color", "#c71e1d", "barColorNegative", "#c71e1d"),
        ("negative_color", 2, "barColorNegative", 2),
        ("style", "slim", "barStyle", "slim"),
        ("range_min", -10, "barRangeMin", "-10"),
        ("range_max", 90000.0, "barRangeMax", "90000"),
        ("range_max", 2.5, "barRangeMax", "2.5"),
        ("show_background", False, "barNoBackground", True),
        ("show_background", True, "barNoBackground", False),
        ("use_category_colors", True, "customBarColor", True),
    ],
)
def test_bar_setting_is_saved_and_read(field, value, key, written):
    """A bar turns the switch on and writes only what was set."""
    bar = TableBar(**{field: value})
    chart = TableChart(columns=[TableColumn(column="a", bar=bar)])
    assert columns_saved(chart) == {"a": {key: written, "showAsBar": True}}
    read = loaded(saved(chart)).columns[0].bar
    assert read is not None
    assert getattr(read, field) == value


def test_a_bar_with_nothing_set_only_turns_bars_on():
    """Datawrapper draws its default bar."""
    chart = TableChart(columns=[TableColumn(column="a", bar=TableBar())])
    assert columns_saved(chart) == {"a": {"showAsBar": True}}


@pytest.mark.parametrize(
    ("given", "written"),
    [
        (
            {"category_colors": {"x": "#000000"}},
            {
                "customBarColor": True,
                "customBarColorBy": "a",
                "customColorBarBackground": {"x": "#000000"},
            },
        ),
        (
            {"category_colors": {"x": 8}, "color_by": "b"},
            {
                "customBarColor": True,
                "customBarColorBy": "b",
                "customColorBarBackground": {"x": 8},
            },
        ),
        (
            {"category_colors": {"x": 8}, "use_category_colors": False},
            {"customBarColor": False, "customColorBarBackground": {"x": 8}},
        ),
    ],
)
def test_bar_category_colors_turn_on_what_they_need(given, written):
    """Colors turn the switch on and follow the column when none is named."""
    chart = TableChart(columns=[TableColumn(column="a", bar=TableBar(**given))])
    assert columns_saved(chart)["a"] == {**written, "showAsBar": True}


def test_one_bar_can_be_shared_by_columns():
    """Writing a column does not change the bar it was given."""
    bar = TableBar(category_colors={"x": "#000000"})
    chart = TableChart(
        columns=[TableColumn(column="a", bar=bar), TableColumn(column="b", bar=bar)]
    )
    entries = columns_saved(chart)
    assert [entries[name]["customBarColorBy"] for name in "ab"] == ["a", "b"]
    assert bar.color_by is None


def test_filling_an_empty_bar_color_map_in_place_turns_colors_on():
    """The switch follows colors added after the column was built."""
    chart = TableChart(
        columns=[TableColumn(column="a", bar=TableBar(category_colors={}))]
    )
    bar = chart.columns[0].bar
    assert bar is not None and bar.category_colors is not None
    bar.category_colors["x"] = "#000000"
    entry = columns_saved(chart)["a"]
    assert (entry["customBarColor"], entry["customBarColorBy"]) == (True, "a")


SAVED_BAR: JsonObject = {
    "showAsBar": True,
    "barColor": 0,
    "barColorNegative": False,
    "barStyle": "normal",
    "barRangeMin": "",
    "barRangeMax": "45",
    "barNoBackground": False,
    "customBarColor": False,
    "customBarColorBy": 0,
    "customColorBarBackground": {"__object": True},
    "width": 0.3,
}


def test_an_unchanged_loaded_bar_stays_as_saved():
    """Blank ranges, ``false`` colors and markers are not rewritten."""
    chart = loaded({"columns": {"a": deepcopy(SAVED_BAR)}})
    bar = chart.columns[0].bar
    assert bar is not None
    assert (bar.color, bar.negative_color, bar.range_min) == (0, None, None)
    assert (bar.range_max, bar.color_by, bar.category_colors) == (45.0, None, {})
    assert columns_saved(chart) == {"a": SAVED_BAR}


def test_changing_and_clearing_a_loaded_bar_setting():
    """Only the setting that changed is touched."""
    chart = loaded({"columns": {"a": deepcopy(SAVED_BAR)}})
    bar = chart.columns[0].bar
    assert bar is not None
    bar.range_max = None
    bar.color = "#000000"
    expected = {**deepcopy(SAVED_BAR), "barColor": "#000000"}
    del expected["barRangeMax"]
    assert columns_saved(chart) == {"a": expected}


def test_removing_a_bar_removes_its_settings_and_nothing_else():
    """``bar = None`` turns the bars off."""
    chart = loaded({"columns": {"a": {**deepcopy(SAVED_BAR), "new-setting": 1}}})
    chart.columns[0].bar = None
    assert columns_saved(chart) == {"a": {"width": 0.3, "new-setting": 1}}


def test_bar_settings_of_a_column_without_bars_stay():
    """The editor saves bar settings on every column; they are left alone."""
    off: JsonObject = {**deepcopy(SAVED_BAR), "showAsBar": False}
    chart = loaded({"columns": {"a": deepcopy(off)}})
    assert chart.columns[0].bar is None
    assert columns_saved(chart) == {"a": off}


@responses.activate
def test_removing_a_bar_nulls_its_settings():
    """Leaving the settings out alone would keep the bars."""
    serve({"columns": {"a": {"showAsBar": True, "width": 0.3}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns[0].bar = None
    chart.update()
    assert [method for method, _ in sent_requests()] == ["PATCH", "PUT"]
    sent = patched()[0]["columns"]["a"]
    assert {key: value for key, value in sent.items() if value is not None} == {
        "width": 0.3
    }
    assert None in sent.values()


@pytest.mark.parametrize(
    "bad",
    [
        {"range_min": "0"},
        {"range_max": float("inf")},
        {"style": "thick"},
        {"color": True},
        {"unknown": 1},
    ],
)
def test_wrong_bar_values_are_rejected(bad):
    """Mistakes in what the user gives raise."""
    with pytest.raises(ValidationError):
        TableBar(**bad)


def test_unreadable_saved_bar_values_load_and_stay():
    """A chart being loaded never raises."""
    odd: JsonObject = {
        "showAsBar": True,
        "barStyle": "other",
        "barRangeMin": "abc",
        "barRangeMax": "inf",
    }
    chart = loaded({"columns": {"a": deepcopy(odd)}})
    bar = chart.columns[0].bar
    assert bar is not None
    assert (bar.style, bar.range_min, bar.range_max) == (None, None, None)
    assert columns_saved(chart) == {"a": odd}


def test_an_unknown_bar_color_by_column_is_rejected():
    """The column that picks bar colors has to be in the data."""
    column = TableColumn(column="a", bar=TableBar(color_by="Typo"))
    with pytest.raises(ValueError, match="color_by column 'Typo' is not in the data"):
        TableChart(data=[{"a": 1}], columns=[column])


@pytest.mark.parametrize(
    "extra",
    [
        {"raw_metadata": {"describe": {"computed-columns": [{"name": "total"}]}}},
        {
            "transformations": {
                "changes": [{"row": 0, "column": 0, "value": "total", "previous": "a"}]
            }
        },
    ],
)
def test_computed_and_retyped_column_names_are_known(extra):
    """Datawrapper draws these columns, though the data does not have them."""
    chart = TableChart(
        data=[{"a": 1}],
        columns=[TableColumn(column="total")],
        sort_by="total",
        **extra,
    )
    assert list(columns_saved(chart)) == ["total"]


def test_a_transposed_table_is_not_compared_with_its_data():
    """The uploaded columns and rows are not the ones drawn."""
    chart = TableChart(
        data=[{"year": "1820", "a": 1}],
        transformations={"transpose": True},
        columns=[TableColumn(column="1820")],
        rows=[TableRow(row=5)],
        sort_by="1820",
    )
    chart.data = pd.DataFrame({"year": ["1821"], "a": [2]})
    assert list(columns_saved(chart)) == ["1820"]
    assert list(rows_saved(chart)) == ["row-5"]


@responses.activate
def test_sort_by_may_name_a_loaded_column_missing_from_the_data():
    """A column with saved settings may be sorted by."""
    serve({"columns": {"gone": {}}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.sort_by = "gone"
    assert chart.sort_by == "gone"


@pytest.mark.parametrize(
    ("setting", "switch", "value"),
    [("format", "override_format", "0%"), ("move_to", "move_row", "top")],
)
def test_clearing_a_row_setting_clears_its_switch(setting, switch, value):
    """Nothing is left turned on for a setting that was removed."""
    row = TableRow(row=0, **{setting: value})
    setattr(row, setting, None)
    assert getattr(row, switch) is None
    assert row.serialize_model() == {}


@responses.activate
def test_a_changed_chart_id_is_not_compared_with_the_old_chart():
    """The other chart's settings are read and replaced."""
    other = "https://api.datawrapper.de/v3/charts/xyz34"
    theirs: JsonObject = {"columns": {"z": {"width": 0.5}}}
    serve({"columns": OLD_COLUMNS}, "a,b\n1,2\n")
    responses.add(responses.GET, other, json={"metadata": {"visualize": theirs}})
    responses.add(responses.PATCH, other, json={"id": "xyz34"})
    responses.add(responses.PUT, f"{other}/data", status=204)
    chart = TableChart.get("abc12", access_token="test-token")
    chart.chart_id = "xyz34"
    chart.update()
    assert patched()[0]["columns"] == {**OLD_COLUMNS, "z": None}


@pytest.mark.parametrize("number", [np.int64(2), np.uint8(2)])
def test_numpy_whole_numbers_are_rows(number):
    """Row numbers often come out of NumPy."""
    row = TableRow(row=number)
    assert row.row == 2
    assert type(row.row) is int
    row.row = np.int32(3)
    assert row.row == 3


@pytest.mark.parametrize("number", [True, np.True_, 1.0, np.float64(1), "1"])
def test_other_values_are_not_rows(number):
    """A boolean is not a row number."""
    with pytest.raises(ValidationError):
        TableRow(row=number)


@pytest.mark.parametrize(
    ("settings", "data", "message"),
    [
        ({"columns": [TableColumn(column="a")]}, {"b": [1]}, "'a' is not in"),
        ({"rows": [TableRow(row=1)]}, {"a": [1]}, "row 1, but the data has 1"),
    ],
)
@responses.activate
def test_shrinking_data_is_still_refused_after_a_save(settings, data, message):
    """What this object saved itself does not switch the check off."""
    serve({}, "a\n1\n")
    responses.add(responses.POST, CHART_URL.rsplit("/", 1)[0], json={"id": "abc12"})
    chart = TableChart(data=[{"a": 1}, {"a": 2}], **settings)
    chart.create(access_token="test-token")
    with pytest.raises(ValueError, match=message):
        chart.data = pd.DataFrame(data)


def test_a_bar_colored_by_a_computed_column_is_accepted():
    """Bar colors may follow a column Datawrapper computes."""
    chart = TableChart(
        data=[{"a": 1}],
        columns=[TableColumn(column="a", bar=TableBar(color_by="total"))],
        raw_metadata={"describe": {"computed-columns": [{"name": "total"}]}},
    )
    assert columns_saved(chart)["a"]["customBarColorBy"] == "total"


@pytest.mark.parametrize(
    ("kind", "field", "value", "key", "written"),
    [
        (MiniLine, "title", "Trend", "title", "Trend"),
        (MiniLine, "height", 30, "height", 30),
        (MiniLine, "height", 22.5, "height", 22.5),
        (MiniLine, "color", "#c71e1d", "color", "#c71e1d"),
        (MiniColumn, "color", 3, "color", 3),
        (MiniLine, "range_min", -10, "rangeMin", "-10"),
        (MiniColumn, "range_max", 2.5, "rangeMax", "2.5"),
        (MiniLine, "line_width", 1.5, "stroke", 1.5),
        (MiniLine, "area", True, "area", True),
        (MiniLine, "first_dot", False, "dotFirst", False),
        (MiniLine, "last_dot", False, "dotLast", False),
        (MiniLine, "label_difference", True, "labelDiff", True),
        (MiniLine, "format", "0.0", "format", "0.0"),
        (MiniColumn, "negative_color", "#18a1cd", "colorNeg", "#18a1cd"),
    ],
)
def test_mini_chart_setting_is_saved_and_read(kind, field, value, key, written):
    """A mini chart writes its type, turns on and writes only what was set."""
    chart = TableChart(
        columns=[TableColumn(column="a", mini_chart=kind(**{field: value}))]
    )
    spark = {key: written, "type": kind().type, "enabled": True}
    assert columns_saved(chart) == {"a": {"sparkline": spark}}
    read = loaded(saved(chart)).columns[0].mini_chart
    assert type(read) is kind
    assert getattr(read, field) == value


OLD_MINI: JsonObject = {
    "sparkline": {
        "enabled": True,
        "color": 0,
        "colorNeg": False,
        "height": 30,
        "stroke": "2",
        "rangeMin": "",
        "rangeMax": "9",
        "title": "",
        "dotMax": False,
        "baseline": False,
    },
    "width": 0.3,
}


def test_an_old_mini_chart_with_no_type_is_a_line_and_stays_as_saved():
    """Nothing is added to or rewritten in an unchanged column."""
    chart = loaded({"columns": {"a": deepcopy(OLD_MINI)}})
    mini = chart.columns[0].mini_chart
    assert isinstance(mini, MiniLine)
    assert (mini.height, mini.line_width, mini.range_min, mini.range_max) == (
        30,
        2,
        None,
        9,
    )
    assert columns_saved(chart) == {"a": OLD_MINI}


def test_changing_and_clearing_a_loaded_mini_chart_setting():
    """Only what changed is touched, and no type is added."""
    chart = loaded({"columns": {"a": deepcopy(OLD_MINI)}})
    mini = chart.columns[0].mini_chart
    assert mini is not None
    mini.range_max = None
    mini.height = 40
    expected = deepcopy(OLD_MINI)
    spark = expected["sparkline"]
    assert isinstance(spark, dict)
    del spark["rangeMax"]
    spark["height"] = 40
    assert columns_saved(chart) == {"a": expected}


def test_changing_the_kind_drops_the_settings_of_the_old_kind():
    """Unknown keys stay; line settings do not linger under a column chart."""
    line: JsonObject = {
        "sparkline": {"enabled": True, "type": "line", "area": True, "new-setting": 1}
    }
    chart = loaded({"columns": {"a": line}})
    chart.columns[0].mini_chart = MiniColumn()
    assert columns_saved(chart) == {
        "a": {"sparkline": {"enabled": True, "type": "columns", "new-setting": 1}}
    }


def test_removing_a_mini_chart_removes_its_settings_and_nothing_else():
    """``mini_chart = None`` turns the mini chart off."""
    chart = loaded({"columns": {"a": deepcopy(OLD_MINI)}})
    chart.columns[0].mini_chart = None
    assert columns_saved(chart) == {"a": {"width": 0.3}}


def test_mini_chart_settings_of_a_column_without_one_stay():
    """The editor saves them on every column; they are left alone."""
    off: JsonObject = {"sparkline": {"enabled": False, "height": 20}}
    chart = loaded({"columns": {"a": deepcopy(off)}})
    assert chart.columns[0].mini_chart is None
    assert columns_saved(chart) == {"a": off}


@responses.activate
def test_removing_a_mini_chart_nulls_its_settings():
    """Leaving the settings out alone would keep the mini chart."""
    serve({"columns": {"a": deepcopy(OLD_MINI)}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.columns[0].mini_chart = None
    chart.update()
    assert [method for method, _ in sent_requests()] == ["PATCH", "PUT"]
    sent = patched()[0]["columns"]["a"]
    assert {key: value for key, value in sent.items() if value is not None} == {
        "width": 0.3
    }
    assert None in sent.values()


@pytest.mark.parametrize(
    ("kind", "bad"),
    [
        (MiniLine, {"height": 0}),
        (MiniLine, {"line_width": -1}),
        (MiniLine, {"range_min": "0"}),
        (MiniColumn, {"range_max": float("nan")}),
        (MiniColumn, {"color": True}),
        (MiniColumn, {"area": True}),
        (MiniLine, {"negative_color": "#000000"}),
    ],
)
def test_wrong_mini_chart_values_are_rejected(kind, bad):
    """Mistakes in what the user gives raise."""
    with pytest.raises(ValidationError):
        kind(**bad)


def test_unreadable_saved_mini_chart_values_load_and_stay():
    """A chart being loaded never raises."""
    odd: JsonObject = {
        "sparkline": {
            "enabled": True,
            "type": "area",
            "height": 0,
            "stroke": "thick",
            "rangeMin": "abc",
        }
    }
    chart = loaded({"columns": {"a": deepcopy(odd)}})
    mini = chart.columns[0].mini_chart
    assert isinstance(mini, MiniLine)
    assert (mini.height, mini.line_width, mini.range_min) == (None, None, None)
    assert columns_saved(chart) == {"a": odd}


def mini_table(*columns: TableColumn, **settings: object) -> TableChart:
    """Build a table with data for the columns ``a``, ``b`` and ``c``.

    Args:
        *columns: The column settings.
        **settings: More fields of the chart.

    Returns:
        The table.

    Examples:
        >>> mini_table().columns
        []
    """
    return TableChart(
        data=[{"a": 1, "b": 2, "c": 3}], columns=list(columns), **settings
    )


def mini(column: str, **settings: object) -> TableColumn:
    """Give a column that shows a mini line chart.

    Args:
        column: The name of the column.
        **settings: The mini line chart's settings.

    Returns:
        The column.

    Examples:
        >>> mini("a").column
        'a'
    """
    return TableColumn(column=column, mini_chart=MiniLine.model_validate(settings))


def test_neighbors_with_different_settings_warn():
    """The warning names the columns and the settings that will not be used."""
    chart = mini_table(
        mini("a", title="Trend"),
        mini("b", title="Trend", height=40),
        TableColumn(column="c", mini_chart=MiniColumn(title="Trend")),
    )
    with pytest.warns(UserWarning) as caught:
        chart._warn_about_mini_charts()
    message = str(caught[0].message)
    assert "'b' differs from 'a' in height;" in message
    assert "'c' differs from 'a' in type." in message


@pytest.mark.parametrize(
    "chart",
    [
        # The same settings, one of them spelled out.
        mini_table(mini("a"), mini("b", height=20, color=0, area=False)),
        # A column between them.
        mini_table(mini("a"), mini("c", height=40)),
        # Hidden columns.
        mini_table(
            mini("a"),
            TableColumn(
                column="b",
                show_on_mobile=False,
                show_on_desktop=False,
                mini_chart=MiniLine(height=40),
            ),
            mini("c"),
        ),
        # Another column moved between them.
        mini_table(
            mini("a"),
            mini("b", height=40),
            transformations={"column-order": [0, 2, 1]},
        ),
        # Swapped rows and columns, so the neighbors are not known.
        mini_table(
            mini("a"), mini("b", height=40), transformations={"transpose": True}
        ),
    ],
)
def test_columns_that_datawrapper_does_not_join_do_not_warn(chart):
    """Warnings are errors in tests, so this fails on any warning."""
    chart._warn_about_mini_charts()


@pytest.mark.parametrize(
    "chart",
    [
        # A column hidden on both does not separate its neighbors.
        mini_table(
            mini("a"),
            TableColumn(column="b", show_on_mobile=False, show_on_desktop=False),
            mini("c", height=40),
        ),
        # Nor does an ignored column.
        mini_table(
            mini("a"),
            mini("c", height=40),
            transformations={"column-format": [{"column": "b", "ignore": True}]},
        ),
        # Columns moved next to each other are joined.
        mini_table(
            mini("a"),
            mini("c", height=40),
            transformations={"column-order": [0, 2, 1]},
        ),
    ],
)
def test_columns_that_datawrapper_joins_warn(chart):
    """Neighbors are taken in the order Datawrapper draws them."""
    with pytest.warns(UserWarning, match="'c' differs from 'a' in height"):
        chart._warn_about_mini_charts()


@responses.activate
def test_create_warns_once_and_an_unchanged_update_is_quiet():
    """What is already saved is not reported again."""
    serve({}, "a\n1\n")
    responses.add(responses.POST, CHART_URL.rsplit("/", 1)[0], json={"id": "abc12"})
    chart = mini_table(mini("a"), mini("b", height=40))
    with pytest.warns(UserWarning, match="'b' differs from 'a' in height") as caught:
        chart.create(access_token="test-token")
    ours = [warning for warning in caught if warning.category is UserWarning]
    assert [warning.filename for warning in ours] == [__file__]
    chart.update(access_token="test-token")


@responses.activate
def test_a_loaded_table_warns_only_for_a_new_difference():
    """Loading and saving saved differences is quiet; changing one warns."""
    columns: JsonObject = {
        "a": {"sparkline": {"enabled": True}},
        "b": {"sparkline": {"enabled": True, "height": 40}},
    }
    serve({"columns": columns}, "a,b\n1,2\n")
    chart = TableChart.get("abc12", access_token="test-token")
    chart.update()
    second = chart.columns[1].mini_chart
    assert second is not None
    second.height = 50
    with pytest.warns(UserWarning, match="'b' differs from 'a' in height"):
        chart.update()


@pytest.mark.parametrize("chart", [MiniLine(height=30), MiniColumn(height=30)])
def test_a_mini_chart_survives_being_written_as_plain_values(chart):
    """``type`` says which kind a dictionary is for."""
    column = TableColumn(column="a", mini_chart=chart)
    again = TableColumn.model_validate(column.model_dump())
    assert type(again.mini_chart) is type(chart)


def test_a_dictionary_with_no_type_is_a_mini_line():
    """Datawrapper draws a mini chart with no type as a line."""
    column = TableColumn.model_validate({"column": "a", "mini_chart": {}})
    assert type(column.mini_chart) is MiniLine


@pytest.mark.parametrize("colors", [{"x": "#000000"}, {}])
def test_a_switch_given_to_a_replacement_column_is_honoured(colors):
    """A new entry for a saved column keeps the switch the user turned off."""
    chart = loaded({"columns": {"a": {"width": 0.3}}})
    chart.columns = [
        TableColumn(column="a", background_colors=colors, use_category_colors=False)
    ]
    assert columns_saved(chart)["a"]["customColor"] is False


def test_a_switch_given_to_a_replacement_bar_is_honoured():
    """A new bar for a saved one keeps the switch the user turned off."""
    chart = loaded({"columns": {"a": {"showAsBar": True}}})
    bar = TableBar(category_colors={"x": "#000000"}, use_category_colors=False)
    chart.columns = [TableColumn(column="a", bar=bar)]
    assert columns_saved(chart)["a"]["customBarColor"] is False


def test_changing_a_loaded_column_does_not_count_as_giving_the_switch():
    """Colors added to a loaded column and bar still turn colors on."""
    chart = loaded({"columns": {"a": {"showAsBar": True, "customColor": False}}})
    column = chart.columns[0]
    assert column.bar is not None
    column.width = 0.5
    column.bar.color = "#000000"
    column.background_colors = {}
    column.background_colors["x"] = "#000000"
    column.bar.category_colors = {}
    column.bar.category_colors["x"] = "#000000"
    entry = columns_saved(chart)["a"]
    assert (entry["customColor"], entry["customBarColor"]) == (True, True)


@pytest.mark.parametrize("given_to", ["constructor", "assignment"])
@responses.activate
def test_a_table_built_from_saved_json_reads_the_chart_it_is_pointed_at(given_to):
    """The first chart id given to it is not taken as where its settings came from."""
    serve({"columns": OLD_COLUMNS}, "a,b\n1,2\n")
    response: JsonObject = {
        "type": "tables",
        "metadata": {"visualize": {"columns": {"a": {"width": 0.5}}}},
    }
    settings = TableChart.deserialize_model(response)
    if given_to == "constructor":
        chart = TableChart(**settings, chart_id="abc12")
    else:
        chart = TableChart(**settings)
        chart.chart_id = "abc12"
    chart.update(access_token="test-token")
    assert responses.calls[0].request.method == "GET"
    assert patched()[0]["columns"] == {"a": {"width": 0.5}, "b": None}


@pytest.mark.parametrize(
    "extra",
    [
        {"raw_metadata": {"describe": {"computed-columns": {"Column 1": " "}}}},
        {"transformations": {"horizontal-header": False}},
    ],
)
def test_names_of_older_computed_columns_and_headerless_data_are_accepted(extra):
    """These columns are drawn under names the data does not have."""
    name = "Column 1" if "raw_metadata" in extra else "X.1"
    chart = TableChart(
        data=[{"a": 1}],
        columns=[TableColumn(column=name)],
        sort_by=name,
        **extra,
    )
    assert list(columns_saved(chart)) == [name]


def test_the_column_order_is_unknown_when_the_first_row_is_not_names():
    """Mini chart neighbors cannot be told from the names in the data."""
    chart = TableChart(
        data=[{"a": 1, "b": 2}], transformations={"horizontal-header": False}
    )
    assert chart._drawn_order({}) == []


#: The colors a heatmap gets when none are given.
EDITOR_COLORS = [
    "#f0f9e8",
    "#b6e3bb",
    "#75c8c5",
    "#4ba8c9",
    "#2989bd",
    "#0a6aad",
    "#254b8c",
]

#: A complete heatmap with nothing set, without its colors.
PLAIN_HEATMAP = {
    "mode": "continuous",
    "interpolation": "equidistant",
    "stops": "equidistant",
    "stopCount": 5,
    "customStops": [],
    "rangeMin": "",
    "rangeMax": "",
    "rangeCenter": "",
    "hideValues": False,
    "valueTooltips": False,
}

#: A complete legend with nothing set.
PLAIN_LEGEND = {
    "enabled": True,
    "position": "above",
    "size": 170,
    "labels": "ranges",
    "customLabels": [],
    "labelMin": "low",
    "labelCenter": "medium",
    "labelMax": "high",
    "title": "",
    "titleEnabled": False,
    "reverse": False,
    "labelFormat": "",
    "hideItems": [],
}


def heated(**settings: object) -> TableChart:
    """Build a table whose one number column uses the heatmap.

    Args:
        **settings: More settings of the chart.

    Returns:
        The chart.

    Examples:
        ``heated().columns[0].heatmap`` is ``True``.
    """
    return TableChart(
        data=[{"a": 1}], columns=[TableColumn(column="a", heatmap=True)], **settings
    )


def test_a_heatmap_column_gets_complete_settings():
    """A heatmap column draws nothing without settings, so all are written."""
    visualize = saved(heated())
    heatmap = dict(visualize["heatmap"])
    colors = heatmap.pop("colors")
    assert heatmap == PLAIN_HEATMAP
    assert [stop["color"] for stop in colors] == EDITOR_COLORS
    assert [colors[0]["position"], colors[-1]["position"]] == [0, 1]
    assert visualize["columns"]["a"] == {"heatmap": {"enabled": True}}


def test_a_table_without_a_heatmap_writes_no_heatmap_or_legend():
    """Nothing is added to a table that uses neither."""
    visualize = saved(TableChart(data=[{"a": 1}]))
    assert "heatmap" not in visualize
    assert "legend" not in visualize


@pytest.mark.parametrize(
    ("given", "written"),
    [
        (
            {"colors": ["#ffffff", "#888888", "#000000"]},
            {
                "colors": [
                    {"color": "#ffffff", "position": 0.0},
                    {"color": "#888888", "position": 0.5},
                    {"color": "#000000", "position": 1.0},
                ]
            },
        ),
        (
            {
                "colors": [
                    TableColorStop(color="#ffffff", position=0.0),
                    TableColorStop(color="#000000", position=0.2),
                ]
            },
            {
                "colors": [
                    {"color": "#ffffff", "position": 0.0},
                    {"color": "#000000", "position": 0.2},
                ]
            },
        ),
        ({"mode": "discrete"}, {"mode": "discrete"}),
        (
            {"interpolation": "natural-9"},
            {"mode": "continuous", "interpolation": "natural-9"},
        ),
        ({"stops": "pretty"}, {"mode": "discrete", "stops": "pretty"}),
        ({"stop_count": 3}, {"mode": "discrete", "stopCount": 3}),
        (
            {"custom_stops": [1, 4.5]},
            {
                "mode": "discrete",
                "stops": "custom",
                "stopCount": 3,
                "customStops": [None, 1, 4.5, None],
            },
        ),
        ({"range_min": -78, "range_max": 7.5}, {"rangeMin": "-78", "rangeMax": "7.5"}),
        ({"range_center": 0}, {"rangeCenter": "0"}),
        ({"hide_values": True}, {"hideValues": True}),
        ({"value_tooltips": True}, {"hideValues": True, "valueTooltips": True}),
    ],
)
def test_heatmap_setting_is_saved_and_read(given, written):
    """Each heatmap setting is saved under Datawrapper's name and read back."""
    heatmap = saved(heated(heatmap=TableHeatmap(**given)))["heatmap"]
    assert {key: heatmap[key] for key in written} == written
    again = loaded({"heatmap": heatmap}).heatmap
    assert again._saved_values().items() >= written.items()


def test_heatmap_switches_given_by_the_user_stay():
    """A partner setting the user gives is left as given."""
    heatmap = TableHeatmap(value_tooltips=True, hide_values=False)
    assert heatmap.hide_values is False


def test_assigning_heatmap_settings_fills_in_partners():
    """Setting a field later turns on what it needs, as at the start."""
    heatmap = TableHeatmap()
    heatmap.custom_stops = [10.0]
    assert (heatmap.mode, heatmap.stops, heatmap.stop_count) == (
        "discrete",
        "custom",
        2,
    )
    heatmap.custom_stops = None
    assert heatmap.stops is None
    heatmap.interpolation = "quantiles-5"
    assert heatmap.mode == "continuous"


@pytest.mark.parametrize(
    "given",
    [
        {"colors": []},
        {"colors": ["#ffffff"]},
        {"colors": [1, 2]},
        {"colors": ["#ffffff", TableColorStop(color="#000000", position=1.0)]},
        {"custom_stops": []},
        {"custom_stops": [4, 1]},
        {"stop_count": 1},
    ],
)
def test_heatmap_settings_that_cannot_work_are_rejected(given):
    """A mistake in what the user gives raises."""
    with pytest.raises(ValidationError):
        TableHeatmap(**given)


@pytest.mark.parametrize("given", [{"color": 1, "position": 0.0}, {"position": 2.0}])
def test_color_stops_that_cannot_work_are_rejected(given):
    """A palette number draws black, and a position is from 0 to 1."""
    with pytest.raises(ValidationError):
        TableColorStop(**{"color": "#000000", **given})


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"stops": "custom"}, "needs custom_stops"),
        ({"custom_stops": [1], "stop_count": 7}, "not stop_count=7"),
    ],
)
def test_class_boundaries_that_do_not_match_are_rejected(given, message):
    """Boundaries and the number of steps are checked when saving."""
    with pytest.raises(ValueError, match=message):
        saved(heated(heatmap=TableHeatmap(**given)))


#: Heatmap settings as old charts hold them, with things the library cannot read.
OLD_HEATMAP = {
    "mode": "discrete",
    "stops": "custom",
    "stopCount": 3,
    "customStops": [None, "1", "", ""],
    "colors": [{"color": 1, "position": 2}],
    "rangeMin": "",
    "rangeMax": 9,
    "map": {"__object": True},
    "palette": 0,
}

#: A legend as old charts hold it.
OLD_LEGEND = {
    "enabled": True,
    "position": "mt",
    "labels": "custom",
    "interactive": True,
}


def test_old_heatmap_and_legend_settings_load_and_stay_as_saved():
    """Loading raises nothing and saving unchanged rewrites nothing."""
    visualize = {
        "columns": {"a": {"heatmap": {"enabled": True}}},
        "heatmap": OLD_HEATMAP,
        "legend": OLD_LEGEND,
    }
    chart = loaded(deepcopy(visualize))
    assert chart.heatmap.range_min is None
    assert chart.heatmap.range_max == 9.0
    assert chart.heatmap.custom_stops is None
    assert chart.legend is not None
    assert chart.legend.position == "above"
    again = saved(chart)
    assert again["heatmap"] == OLD_HEATMAP
    assert again["legend"] == OLD_LEGEND


def test_changing_a_loaded_heatmap_keeps_what_has_no_field():
    """Unknown keys stay, and a cleared setting is sent as the default."""
    chart = loaded(
        {
            "heatmap": {**PLAIN_HEATMAP, "rangeMin": "5", "new-setting": 1},
            "legend": {**PLAIN_LEGEND, "title": "Old", "interactive": True},
        }
    )
    chart.heatmap.range_min = None
    assert chart.legend is not None
    chart.legend.title = None
    visualize = saved(chart)
    assert visualize["heatmap"]["rangeMin"] == ""
    assert visualize["heatmap"]["new-setting"] == 1
    assert visualize["legend"]["title"] == ""
    assert visualize["legend"]["interactive"] is True


def test_replacing_a_loaded_heatmap_resets_what_it_does_not_set():
    """A new heatmap object takes the place of the saved one."""
    chart = loaded({"heatmap": {**PLAIN_HEATMAP, "mode": "discrete"}})
    chart.heatmap = TableHeatmap(hide_values=True)
    heatmap = saved(chart)["heatmap"]
    assert (heatmap["mode"], heatmap["hideValues"]) == ("continuous", True)


def test_turning_a_heatmap_on_completes_an_empty_saved_one():
    """A saved empty color list would draw gray, so it gets colors."""
    chart = loaded({"heatmap": {"colors": []}, "columns": {"a": {}}})
    chart.columns[0].heatmap = True
    heatmap = saved(chart)["heatmap"]
    assert [stop["color"] for stop in heatmap["colors"]] == EDITOR_COLORS
    assert heatmap["mode"] == "continuous"


@pytest.mark.parametrize("off", [False, None])
def test_turning_a_column_heatmap_off(off):
    """``False`` is sent, and ``None`` removes the switch."""
    chart = loaded({"columns": {"a": {"heatmap": {"enabled": True}}}})
    chart.columns[0].heatmap = off
    entry = saved(chart)["columns"]["a"]
    assert entry == ({"heatmap": {"enabled": False}} if off is False else {})


def test_a_legend_is_written_complete():
    """Datawrapper does not draw a legend with settings missing."""
    assert saved(heated(legend=TableLegend()))["legend"] == PLAIN_LEGEND


@pytest.mark.parametrize(
    ("given", "written"),
    [
        ({"position": "below"}, {"position": "below"}),
        ({"size": 240}, {"size": 240}),
        ({"labels": "ruler"}, {"labels": "ruler"}),
        (
            {"label_min": "a", "label_center": "b", "label_max": "c"},
            {"labels": "custom", "labelMin": "a", "labelCenter": "b", "labelMax": "c"},
        ),
        ({"title": "Percent"}, {"title": "Percent", "titleEnabled": True}),
        ({"reverse": True}, {"reverse": True}),
        ({"format": "0.0"}, {"labelFormat": "0.0"}),
        ({"hide_items": [0, 2]}, {"hideItems": [0, 2]}),
    ],
)
def test_legend_setting_is_saved_and_read(given, written):
    """Each legend setting is saved under Datawrapper's name and read back."""
    legend = saved(heated(legend=TableLegend(**given)))["legend"]
    assert {key: legend[key] for key in written} == written
    again = loaded({"legend": legend}).legend
    assert again is not None
    assert again._saved_values().items() >= written.items()


def test_hidden_legend_steps_must_be_whole_numbers():
    """Datawrapper does not hide a step named as text."""
    with pytest.raises(ValidationError):
        TableLegend(hide_items=["1"])


def test_removing_a_legend_turns_it_off_and_keeps_its_settings():
    """``legend = None`` turns the saved legend off."""
    chart = loaded({"legend": {**PLAIN_LEGEND, "title": "Old"}})
    chart.legend = None
    assert saved(chart)["legend"] == {
        **PLAIN_LEGEND,
        "title": "Old",
        "enabled": False,
    }


def test_a_switched_off_legend_loads_as_none_and_stays():
    """A legend that is off is left as saved."""
    chart = loaded({"legend": {"enabled": False, "size": 300}})
    assert chart.legend is None
    assert saved(chart)["legend"] == {"enabled": False, "size": 300}


def stepped(labels: list[str], hide: list[int] | None = None, **heatmap) -> TableChart:
    """Build a table with a stepped heatmap and a legend with custom labels.

    Args:
        labels: The legend's labels.
        hide: The steps the legend leaves out.
        **heatmap: The heatmap's settings.

    Returns:
        The chart.

    Examples:
        ``stepped(["a", "b"], custom_stops=[1])`` has two steps.
    """
    return heated(
        heatmap=TableHeatmap(**heatmap),
        legend=TableLegend(custom_labels=labels, hide_items=hide),
    )


@pytest.mark.parametrize(
    ("labels", "hide", "heatmap", "message"),
    [
        (["a", "b"], None, {"custom_stops": [1, 2]}, "3 steps"),
        (["a"], [2], {"custom_stops": [1, 2]}, "3 steps"),
        (["a", "b", "c"], None, {"stop_count": 4}, "4 steps"),
        (
            ["a", "b", "c", "d"],
            None,
            {"stops": "quantiles", "stop_count": 4, "range_min": 0},
            "5 steps",
        ),
        (["a", "b"], [2, 3], {"custom_stops": [1, 2, 3]}, "no legend"),
        (["a"] * 9, None, {"stops": "pretty"}, "pretty"),
    ],
)
def test_custom_labels_that_break_a_stepped_legend_raise(
    labels, hide, heatmap, message
):
    """Too few labels make Datawrapper draw no table rows at all."""
    with pytest.raises(ValueError, match=message):
        saved(stepped(labels, hide, **heatmap))


@pytest.mark.parametrize(
    ("labels", "hide", "heatmap"),
    [
        (["a", "b", "c"], None, {"custom_stops": [1, 2]}),
        (["a", "b", "c", "d"], None, {"custom_stops": [1, 2]}),
        (["a", "b", "c"], [3], {"custom_stops": [1, 2, 3]}),
        (["a", "b", "c", "d"], None, {"stops": "natural", "stop_count": 4}),
    ],
)
def test_enough_custom_labels_are_saved(labels, hide, heatmap):
    """Every step that is shown has a label."""
    legend = saved(stepped(labels, hide, **heatmap))["legend"]
    assert legend["customLabels"] == labels


#: A saved table whose legend has too few labels.
BROKEN_LEGEND: JsonObject = {
    "columns": {"a": {"heatmap": {"enabled": True}}},
    "heatmap": {"mode": "discrete", "stops": "pretty", "stopCount": 5},
    "legend": {"enabled": True, "labels": "custom", "customLabels": ["x"]},
}


def test_an_unchanged_loaded_legend_is_never_refused():
    """A chart read from Datawrapper saves again, however it is set up."""
    chart = loaded(deepcopy(BROKEN_LEGEND))
    assert saved(chart)["legend"] == BROKEN_LEGEND["legend"]


def test_a_changed_loaded_legend_is_checked():
    """A change to the legend is checked against the heatmap."""
    chart = loaded(deepcopy(BROKEN_LEGEND))
    assert chart.legend is not None
    chart.legend.title = "Percent"
    with pytest.raises(ValueError, match="pretty"):
        saved(chart)


@pytest.mark.parametrize(
    "edit",
    [
        lambda colors: colors.append("#ff0000"),
        lambda colors: colors.__setitem__(0, "#ff0000"),
    ],
)
def test_a_plain_color_put_into_the_list_is_not_dropped(edit):
    """A color without a place raises, so it is never left out quietly."""
    chart = heated(heatmap=TableHeatmap(colors=["#ffffff", "#000000"]))
    edit(chart.heatmap.colors)
    with pytest.raises(ValueError, match="assign the whole list"):
        saved(chart)


@pytest.mark.parametrize(
    ("heatmap", "legend", "message"),
    [
        ({"stop_count": 3}, {"label_min": "Less"}, "needs custom_labels"),
        ({"stop_count": 3}, {"labels": "custom"}, "needs custom_labels"),
        ({}, {"custom_labels": ["a", "b"]}, "only for a stepped"),
    ],
)
def test_custom_labels_on_the_wrong_scale_raise(heatmap, legend, message):
    """Such labels would be ignored or would hide the legend."""
    chart = heated(heatmap=TableHeatmap(**heatmap), legend=TableLegend(**legend))
    with pytest.raises(ValueError, match=message):
        saved(chart)


def test_clearing_custom_labels_goes_back_to_ranges():
    """With no custom label left, a legend does not stay ``custom``."""
    legend = {"enabled": True, "labels": "custom", "customLabels": ["x", "y", "z"]}
    chart = loaded(
        {
            "heatmap": {"mode": "discrete", "stops": "custom", "stopCount": 3},
            "legend": {**PLAIN_LEGEND, **legend},
        }
    )
    assert chart.legend is not None
    chart.legend.custom_labels = None
    assert saved(chart)["legend"]["labels"] == "ranges"


def test_clearing_custom_labels_keeps_other_custom_labels():
    """A label of the user's own still needs ``custom``."""
    legend = TableLegend(custom_labels=["x"], label_max="More")
    legend.custom_labels = None
    assert legend.labels == "custom"


#: The settings of another chart, with its own heatmap colors.
TARGET: JsonObject = {
    "columns": {"a": {"heatmap": {"enabled": True}}},
    "heatmap": {
        "mode": "discrete",
        "stops": "custom",
        "stopCount": 2,
        "customStops": [None, 5, None],
        "rangeMax": "90",
        "colors": [
            {"color": "#111111", "position": 0},
            {"color": "#222222", "position": 1},
        ],
    },
}


def sent_settings() -> list[JsonObject]:
    """Give the ``visualize`` settings of each request that changed the chart.

    Returns:
        The settings, in the order they were sent.

    Examples:
        ``sent_settings()[-1]["heatmap"]`` after ``chart.update()``.
    """
    return [
        json.loads(call.request.body)["metadata"]["visualize"]
        for call in responses.calls
        if call.request.method == "PATCH"
    ]


def aimed_at_target(**settings: object) -> TableChart:
    """Build a new object for the saved chart, with a heatmap column.

    Args:
        **settings: More settings of the chart.

    Returns:
        The chart.

    Examples:
        ``aimed_at_target().chart_id`` is ``"abc12"``.
    """
    return TableChart(
        chart_id="abc12",
        columns=[TableColumn(column="a", heatmap=True)],
        **settings,
    )


@responses.activate
def test_update_keeps_the_heatmap_of_a_chart_it_was_given_none_for():
    """The saved colors, range and steps stay, on this save and the next."""
    serve(deepcopy(TARGET), "a\n1\n")
    chart = aimed_at_target()
    chart.update(access_token="t")
    chart.update(access_token="t")
    for visualize in (sent_settings()[-2], sent_settings()[-1]):
        heatmap = visualize["heatmap"]
        assert {key: heatmap[key] for key in TARGET["heatmap"]} == TARGET["heatmap"]
        assert heatmap["hideValues"] is False


@responses.activate
@pytest.mark.parametrize("columns", [True, False])
def test_update_changes_only_the_heatmap_values_set_in_place(columns):
    """A value set on the default heatmap goes on top of the saved one."""
    serve(deepcopy(TARGET), "a\n1\n")
    chart = aimed_at_target() if columns else TableChart(chart_id="abc12")
    chart.heatmap.range_max = 50.0
    chart.update(access_token="t")
    heatmap = sent_settings()[-1]["heatmap"]
    assert heatmap["rangeMax"] == "50"
    assert heatmap["colors"] == TARGET["heatmap"]["colors"]


@responses.activate
def test_update_replaces_the_heatmap_when_one_is_given():
    """A heatmap the user gives takes the place of the saved one."""
    serve(deepcopy(TARGET), "a\n1\n")
    aimed_at_target(heatmap=TableHeatmap()).update(access_token="t")
    assert sent_settings()[-1]["heatmap"]["mode"] == "continuous"


@responses.activate
def test_legend_is_checked_against_the_saved_heatmap_before_a_clear():
    """A legend that cannot work raises with nothing sent."""
    serve(deepcopy(TARGET), "a\n1\n")
    chart = aimed_at_target(legend=TableLegend(custom_labels=["x"]))
    with pytest.raises(ValueError, match="2 steps"):
        chart.update(access_token="t")
    assert sent_settings() == []
    chart.legend = TableLegend(custom_labels=["x", "y"])
    chart.update(access_token="t")
    assert sent_settings()[-1]["legend"]["customLabels"] == ["x", "y"]


def test_a_loaded_table_sent_to_another_chart_fills_missing_settings():
    """A key the source lacks must not keep the other chart's value."""
    chart = loaded(
        {
            "columns": {"a": {"heatmap": {"enabled": True}}},
            "heatmap": {"mode": "continuous"},
            "legend": {"enabled": True},
        }
    )
    chart.chart_id = "other"
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["legend"]["labelFormat"] == ""
    assert visualize["heatmap"]["rangeMax"] == ""


@pytest.mark.parametrize("color_map", ["background_colors", "text_colors"])
@responses.activate
def test_colors_filled_in_place_stay_on_at_the_next_save(color_map):
    """A later save, even of the title only, does not switch the colors off."""
    entry = {
        "customColor": False,
        "customColorBackground": {},
        "customColorText": {},
    }
    serve({"columns": {"a": entry}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    column = chart.columns[0]
    getattr(column, color_map)["x"] = "#000000"
    chart.update()
    first = last_sent()["columns"]["a"]
    assert (first["customColor"], first["customColorBy"]) == (True, "a")
    assert (column.use_category_colors, column.color_by) == (True, "a")
    chart.title = "New title"
    chart.update()
    assert last_sent()["columns"]["a"] == first


@responses.activate
def test_bar_colors_filled_in_place_stay_on_at_the_next_save():
    """A later save, even of the title only, does not switch the colors off."""
    entry = {"showAsBar": True, "customBarColor": False, "customColorBarBackground": {}}
    serve({"columns": {"a": entry}}, "a\n1\n")
    chart = TableChart.get("abc12", access_token="test-token")
    bar = chart.columns[0].bar
    assert bar is not None and bar.category_colors is not None
    bar.category_colors["x"] = "#000000"
    chart.update()
    first = last_sent()["columns"]["a"]
    assert (first["customBarColor"], first["customBarColorBy"]) == (True, "a")
    assert bar.use_category_colors is True
    chart.title = "New title"
    chart.update()
    assert last_sent()["columns"]["a"] == first


@responses.activate
def test_a_given_heatmap_is_sent_in_full_with_no_columns():
    """An empty heatmap resets the saved colors, mode and ranges."""
    serve(deepcopy(TARGET), "a\n1\n")
    chart = TableChart(chart_id="abc12", heatmap=TableHeatmap())
    chart.update(access_token="t")
    chart.update(access_token="t")
    for visualize in sent_settings()[-2:]:
        assert visualize["heatmap"] == TableHeatmap._defaults()


@responses.activate
def test_a_legend_alone_is_checked_against_the_saved_heatmap():
    """Too few labels would leave the table with no rows."""
    serve(deepcopy(TARGET), "a\n1\n")
    chart = TableChart(chart_id="abc12", legend=TableLegend(custom_labels=["x"]))
    with pytest.raises(ValueError, match="2 steps"):
        chart.update(access_token="t")
    assert sent_settings() == []
    chart.legend = TableLegend(custom_labels=["x", "y"])
    chart.update(access_token="t")
    chart.update(access_token="t")
    for visualize in sent_settings()[-2:]:
        assert visualize["legend"]["customLabels"] == ["x", "y"]
        heatmap = visualize["heatmap"]
        assert {key: heatmap[key] for key in TARGET["heatmap"]} == TARGET["heatmap"]


UNDRAWN_COLUMN = [
    ("border_right", "2px", "borderRight"),
    ("prepend", "about ", "prepend"),
    ("append", " km", "append"),
    ("compact_mode", True, "compactMode"),
]
UNDRAWN_MINI = [
    ("min_dot", True, "dotMin"),
    ("max_dot", True, "dotMax"),
    ("baseline", True, "baseline"),
    ("baseline_at", 2.5, "baselineAt"),
]


@pytest.mark.parametrize(("field", "value", "key"), UNDRAWN_COLUMN)
def test_column_settings_with_no_visible_effect(field, value, key):
    """They are saved, read back, and left out when not set."""
    entry = TableColumn(column="a", **{field: value}).serialize_model()
    assert entry == {key: value}
    assert TableColumn.deserialize_model("a", entry)[field] == value
    assert TableColumn(column="a").serialize_model() == {}


def test_row_stick_to():
    """A row's ``stick_to`` is saved and read back, and turns nothing else on."""
    entry = TableRow(row=0, stick_to="top").serialize_model()
    assert entry == {"stickTo": "top"}
    assert TableRow.deserialize_model(0, entry)["stick_to"] == "top"


@pytest.mark.parametrize("kind", [MiniLine, MiniColumn])
@pytest.mark.parametrize(("field", "value", "key"), UNDRAWN_MINI)
def test_mini_chart_settings_with_no_visible_effect(kind, field, value, key):
    """They are saved and read back, and never cause a mismatch warning."""
    chart = kind(**{field: value})
    entry: JsonObject = {}
    chart.write(entry)
    assert entry["sparkline"][key] == value
    assert kind.deserialize_model(entry["sparkline"])[field] == value
    assert chart._drawn() == kind()._drawn()


def test_a_whole_baseline_is_saved_without_a_decimal():
    """``baseline_at`` is saved as ``5``, not ``5.0``, as the editor does."""
    entry: JsonObject = {}
    MiniLine(baseline_at=5).write(entry)
    assert repr(entry["sparkline"]["baselineAt"]) == "5"


def test_heatmap_palette_is_saved_only_when_set():
    """A new heatmap holds no ``palette``, and clearing one writes the default."""
    plain: JsonObject = {}
    TableHeatmap().write(plain, complete=True)
    assert "palette" not in plain
    section: JsonObject = {}
    TableHeatmap(palette=3).write(section, complete=True)
    assert section["palette"] == 3
    heatmap = TableHeatmap(**TableHeatmap.deserialize_model(section))
    assert heatmap.palette == 3
    heatmap.palette = None
    heatmap.write(section, complete=False)
    assert section["palette"] == 0


def test_legend_settings_with_no_visible_effect():
    """They are saved only when set, and read back."""
    plain: JsonObject = {}
    TableLegend().write(plain)
    assert not {"interactive", "showTitle"} & set(plain)
    section: JsonObject = {}
    TableLegend(interactive=True, old_show_title=False).write(section)
    assert (section["interactive"], section["showTitle"]) == (True, False)
    read = TableLegend.deserialize_model(section)
    assert (read["interactive"], read["old_show_title"]) == (True, False)


@pytest.mark.parametrize(("title", "shown"), [("Rate", True), ("", False)])
def test_changing_an_old_legend_keeps_its_title(title, shown):
    """A legend saved with no title switch shows its title, so an edit keeps it on."""
    chart = loaded({"legend": {"enabled": True, "title": title, "size": 170}})
    chart.legend.size = 200
    legend = chart.serialize_model()["metadata"]["visualize"]["legend"]
    assert (legend["size"], legend["titleEnabled"]) == (200, shown)
