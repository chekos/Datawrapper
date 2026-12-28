"""Old symbol map settings win over the current ones next to them."""

from datawrapper.charts.models.symbols import convert_old_symbol_settings


def test_cluster_symbols_none_replaces_clustering() -> None:
    """``"none"`` still counts, and switches clustering off."""
    new = convert_old_symbol_settings(
        {"cluster-symbols": "none", "clustering": {"enabled": True, "size": 50}}
    )

    assert new["clustering"]["enabled"] is False
    assert "size" not in new["clustering"]


def test_an_empty_old_cluster_tooltip_replaces_the_current_one() -> None:
    """Datawrapper's drawing code takes an empty dictionary as present."""
    new = convert_old_symbol_settings(
        {"cluster-tooltip": {}, "clusterTooltip": {"enabled": True, "body": "x"}}
    )

    assert new == {
        "clusterTooltip": {
            "enabled": False,
            "sticky": True,
            "title": "",
            "body": "",
        }
    }
