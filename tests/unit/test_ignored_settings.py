"""Settings that a live Datawrapper render showed do nothing must say so.

Each field below changed no pixel in a live test on its chart type. The
fields stay (removing one would break existing code), so their descriptions
tell the reader that Datawrapper ignores them.
"""

import pytest

from datawrapper.charts import AreaChart, ArrowChart, MultipleColumnChart

IGNORED = "Datawrapper ignores this setting"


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
def test_ignored_setting_says_so(chart_class, field):
    """The description of a setting Datawrapper ignores says that it does."""
    description = chart_class.model_fields[field].description
    assert IGNORED in description


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("plot_height_mode", "grid_row_height_mode"),
        ("plot_height_fixed", "grid_row_height"),
        ("plot_height_ratio", "grid_row_height_ratio"),
    ],
)
def test_multiple_column_plot_height_points_to_row_height(field, replacement):
    """The plot height settings point to the row height settings that work."""
    description = MultipleColumnChart.model_fields[field].description
    assert f"Use {replacement} " in description
    assert replacement in MultipleColumnChart.model_fields


def test_ignored_settings_are_still_written():
    """Ignored settings are still saved, so existing charts keep their values."""
    chart = MultipleColumnChart(title="t", label_margin=40, label_colors=True)
    visualize = chart.serialize_model()["metadata"]["visualize"]
    assert visualize["label-margin"] == 40
    assert visualize["label-colors"] is True
    assert "plotHeightMode" in visualize


def test_area_chart_still_writes_category_labels():
    """The area chart keeps saving the color key label setting Datawrapper ignores."""
    visualize = AreaChart(title="t", show_color_key=False).serialize_model()[
        "metadata"
    ]["visualize"]
    assert visualize["categoryLabels"] == {"enabled": False, "position": "color-key"}
