"""Settings that are saved only when a chart uses them (issue #936)."""

from typing import Any

import pytest

from datawrapper import (
    BulletBarChart,
    ColumnChart,
    GroupedBarChart,
    MultipleDonutChart,
    MultipleLineChart,
    SplitBarChart,
    StackedBarChart,
    StackedColumnChart,
)

# Chart class, field, the name Datawrapper saves, a value, and the starting value
SETTINGS: list[tuple[Any, str, str, Any, Any]] = [
    *[
        (chart_class, "highlighted_series", "highlighted-series", ["B"], [])
        for chart_class in (
            BulletBarChart,
            GroupedBarChart,
            MultipleDonutChart,
            SplitBarChart,
            StackedBarChart,
        )
    ],
    *[
        (chart_class, "sort_by", "sort-by", "Women", None)
        for chart_class in (BulletBarChart, GroupedBarChart, SplitBarChart)
    ],
    (BulletBarChart, "axis_label_format", "axis-label-format", "0a", None),
    (
        StackedBarChart,
        "value_label_alignment",
        "value-label-alignment",
        "right",
        "left",
    ),
    (StackedColumnChart, "connect_bars", "connect-bars", True, False),
    (StackedColumnChart, "label_colors", "label-colors", True, False),
]

# Chart class, field, and the name of the part the column plays
COLUMNS: list[tuple[Any, str, str]] = [
    (ColumnChart, "value_column", "column"),
    (MultipleLineChart, "x_column", "x"),
]


@pytest.mark.parametrize(("chart_class", "field", "key", "value", "start"), SETTINGS)
def test_setting_is_left_out_until_used(
    chart_class: Any, field: str, key: str, value: Any, start: Any
) -> None:
    """A new chart does not save the setting, and saves it once it is set."""
    chart = chart_class(title="t")
    assert getattr(chart, field) == start
    assert key not in chart.serialize_model()["metadata"]["visualize"]

    setattr(chart, field, value)
    assert chart.serialize_model()["metadata"]["visualize"][key] == value


@pytest.mark.parametrize(("chart_class", "field", "key", "value", "start"), SETTINGS)
def test_setting_is_read_and_can_be_turned_off(
    chart_class: Any, field: str, key: str, value: Any, start: Any
) -> None:
    """A saved setting is read into the field, and its starting value is sent back."""
    chart = chart_class(
        **chart_class.deserialize_model({"metadata": {"visualize": {key: value}}})
    )
    assert getattr(chart, field) == value

    setattr(chart, field, start)
    assert chart.serialize_model()["metadata"]["visualize"][key] == start


@pytest.mark.parametrize(("chart_class", "field", "part"), COLUMNS)
def test_column_choice_is_saved_and_cleared(
    chart_class: Any, field: str, part: str
) -> None:
    """The chosen column is saved in ``axes``, beside any other entries."""
    assert "axes" not in chart_class(title="t").serialize_model()["metadata"]

    saved = {"metadata": {"axes": {part: "B", "other": "C"}, "visualize": {}}}
    chart = chart_class(**chart_class.deserialize_model(saved))
    assert getattr(chart, field) == "B"
    chart.raw_metadata = saved["metadata"]
    assert chart.serialize_model()["metadata"]["axes"] == {part: "B", "other": "C"}

    setattr(chart, field, None)
    assert chart.serialize_model()["metadata"]["axes"] == {"other": "C"}


@pytest.mark.parametrize(
    "chart_class",
    [
        BulletBarChart,
        GroupedBarChart,
        MultipleDonutChart,
        SplitBarChart,
        StackedBarChart,
    ],
)
def test_name_added_to_a_new_charts_list_is_saved(chart_class: Any) -> None:
    """Adding to the list in place counts as using the setting."""
    chart = chart_class(title="t")
    chart.highlighted_series.append("B")

    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["highlighted-series"] == ["B"]
