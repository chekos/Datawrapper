"""Settings that Datawrapper ignores are not fields on the chart classes.

Live Datawrapper renders showed that each setting below changed no pixel, so
the fields were removed. The area chart's ``categoryLabels`` is kept on purpose.
"""

import pytest

from datawrapper.charts import AreaChart, ArrowChart, MultipleColumnChart


@pytest.mark.parametrize(
    ("chart_class", "field"),
    [
        (MultipleColumnChart, "plot_height_mode"),
        (MultipleColumnChart, "plot_height_fixed"),
        (MultipleColumnChart, "plot_height_ratio"),
        (MultipleColumnChart, "label_colors"),
        (MultipleColumnChart, "label_margin"),
        (ArrowChart, "y_grid"),
    ],
)
def test_ignored_setting_is_gone(chart_class, field):
    """A removed setting is no longer a field."""
    assert field not in chart_class.model_fields


def test_removed_settings_are_not_written():
    """The removed settings are not saved to Datawrapper."""
    multiple = MultipleColumnChart(title="t").serialize_model()["metadata"]["visualize"]
    arrow = ArrowChart(title="t").serialize_model()["metadata"]["visualize"]
    for key in ("plotHeightMode", "plot-height-mode", "label-colors", "label-margin"):
        assert key not in multiple
    assert "y-grid" not in arrow


def test_multiple_column_row_height_settings_exist():
    """The settings that do set the panel height are still there."""
    for field in ("grid_row_height_mode", "grid_row_height", "grid_row_height_ratio"):
        assert field in MultipleColumnChart.model_fields


def test_area_chart_still_writes_category_labels():
    """The area chart keeps saving the color key label setting Datawrapper ignores."""
    visualize = AreaChart(title="t", show_color_key=False).serialize_model()[
        "metadata"
    ]["visualize"]
    assert visualize["categoryLabels"] == {"enabled": False, "position": "color-key"}
