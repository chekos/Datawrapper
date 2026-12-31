"""Tests for MultipleLineChart.independent_y_scales_extend_to_zero."""

from datawrapper.charts import MultipleLineChart


def _scales(chart):
    return chart.serialize_model()["metadata"]["visualize"]["independentYScales"]


def test_set_true_writes_true():
    chart = MultipleLineChart(
        title="t", independent_y_scales=True, independent_y_scales_extend_to_zero=True
    )
    assert _scales(chart)["extendToZero"] is True


def test_unset_writes_no_key():
    chart = MultipleLineChart(title="t", independent_y_scales=True)
    assert _scales(chart) == {"enabled": True, "rounded": True}


def _load(scales):
    chart = MultipleLineChart(title="t", independent_y_scales=True)
    model = chart.serialize_model()
    model["metadata"]["visualize"]["independentYScales"] = scales
    return MultipleLineChart(**MultipleLineChart.deserialize_model(model))


def test_loaded_key_is_kept():
    chart = _load({"enabled": True, "rounded": True, "extendToZero": True})
    assert chart.independent_y_scales_extend_to_zero is True
    assert _scales(chart)["extendToZero"] is True


def test_loaded_false_key_is_kept():
    chart = _load({"enabled": True, "rounded": True, "extendToZero": False})
    assert _scales(chart)["extendToZero"] is False


def test_loaded_without_key_stays_without():
    chart = _load({"enabled": True, "rounded": True})
    assert chart.independent_y_scales_extend_to_zero is None
    assert "extendToZero" not in _scales(chart)


def test_panel_unit_round_trips():
    """A panel keeps its own unit through save and load."""
    from datawrapper.charts import MultipleColumnPanel

    chart = MultipleLineChart(
        title="t",
        panels=[MultipleColumnPanel(column="Rain", override_format=True, append=" mm")],
    )
    model = chart.serialize_model()
    assert model["metadata"]["visualize"]["panels"]["Rain"] == {
        "overrideFormat": True,
        "append": " mm",
    }
    loaded = MultipleLineChart(**MultipleLineChart.deserialize_model(model))
    assert loaded.panels[0].append == " mm"
    assert loaded.panels[0].override_format is True
