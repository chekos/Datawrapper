"""Each rule of the table class, checked on the settings it saves."""

import warnings

import pandas as pd
import pytest
from pydantic import ValidationError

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
    """Old charts save ``false`` for no color; it is not written back."""
    chart = loaded(
        {"header": {"style": {"bold": True, "color": False, "background": False}}}
    )
    assert chart.header.style.color is None
    style = saved(chart)["header"]["style"]
    assert "color" not in style
    assert "background" not in style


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


def test_clearing_sort_by_removes_it():
    """``sort_by = None`` also clears the saved setting."""
    chart = loaded({"sortBy": "a", "sortTable": True})
    chart.sort_by = None
    assert "sortBy" not in saved(chart)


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


def test_clearing_a_header_color_removes_it():
    """A color set to ``None`` does not come back from the loaded settings."""
    chart = loaded({"header": {"style": {"color": "#000000", "underline": True}}})
    chart.header.style.color = None
    chart.header.style.underline = None
    assert saved(chart)["header"]["style"] == {
        "bold": True,
        "italic": False,
        "fontSize": 1.1,
    }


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
