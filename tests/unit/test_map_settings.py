"""Settings that choropleth and symbol maps share, found missing by the gallery."""

from unittest.mock import Mock

import pytest

import datawrapper as dw
from datawrapper.charts.map_base import MapBase

MAPS = [dw.ChoroplethMap, dw.SymbolMap]
every_map = pytest.mark.parametrize("map_class", MAPS)


def saved(chart: MapBase) -> dict:
    """Give the ``visualize`` settings a map would save.

    Args:
        chart: The map.

    Returns:
        The settings.

    Examples:
        >>> saved(dw.ChoroplethMap(zoomable=True))["zoomable"]
        True
    """
    return chart.serialize_model()["metadata"]["visualize"]


def loaded(map_class: type[MapBase], visualize: dict) -> MapBase:
    """Load a map with these settings, the way ``get()`` does.

    Args:
        map_class: The class of the map.
        visualize: Its saved settings.

    Returns:
        The map.

    Examples:
        >>> loaded(dw.SymbolMap, {"zoomable": True}).zoomable
        True
    """
    chart_type = map_class.model_fields["chart_type"].default
    values = map_class.deserialize_model(
        {"type": chart_type, "metadata": {"visualize": visualize}}
    )
    chart = map_class(**values)
    chart.chart_id = "abc12"
    chart._note_written_settings()
    return chart


def sent(chart: MapBase) -> dict:
    """Give the ``visualize`` settings ``update()`` would send.

    Args:
        chart: A loaded map.

    Returns:
        The settings, with ``None`` for each one that is removed.

    Examples:
        >>> sent(loaded(dw.SymbolMap, {"zoomable": True}))["zoomable"]
        True
    """
    client = Mock()
    client._access_token = "test-token"
    chart._client = client
    chart.update()
    return client.update_chart.call_args.kwargs["metadata"]["visualize"]


def place(**settings: object) -> dw.MapPlaceLabel:
    """Make a place label.

    Args:
        **settings: Settings besides the name and location.

    Returns:
        The label.

    Examples:
        >>> place(visible=False).visible
        False
    """
    return dw.MapPlaceLabel(text="Oslo", longitude=10.75, latitude=59.91, **settings)


#
# The key of a smooth scale
#


@every_map
def test_a_smooth_key_with_your_own_words_is_complete(map_class) -> None:
    """Datawrapper needs a mode to show the words, and a middle to place them."""
    chart = map_class(
        color_scale=dw.MapColorScale(range_min=1, range_max=3.5),
        color_legend=dw.MapColorLegend(label_min="1°C", label_max="3.5°C"),
    )
    assert saved(chart)["colorscale"] == {
        "mode": "continuous",
        "rangeMin": "1",
        "rangeMax": "3.5",
        "rangeCenter": "",
    }


@every_map
def test_a_key_with_your_own_words_needs_no_scale(map_class) -> None:
    """The words show even when the map uses Datawrapper's own colors."""
    chart = map_class(color_legend=dw.MapColorLegend(label_max="High"))
    assert saved(chart)["colorscale"] == {"mode": "continuous", "rangeCenter": ""}


def test_a_middle_value_you_gave_is_kept() -> None:
    """An empty one is only for a scale without one."""
    chart = dw.ChoroplethMap(
        color_scale=dw.MapColorScale(range_center=0),
        color_legend=dw.MapColorLegend(label_center="No change"),
    )
    assert saved(chart)["colorscale"] == {"mode": "continuous", "rangeCenter": "0"}


@pytest.mark.parametrize(
    ("scale", "legend"),
    [
        ({}, {"title": "Rate"}),
        ({}, {"size": 120}),
        ({}, {"label_max": "High", "enabled": False}),
        ({"custom_stops": [5]}, {"custom_labels": ["Low", "High"]}),
        ({"stop_count": 4}, {"size": 120}),
    ],
)
def test_other_keys_add_nothing_to_the_scale(scale: dict, legend: dict) -> None:
    """A plain, hidden or stepped key saves only what was given."""
    color_scale = dw.MapColorScale(**scale)
    alone = saved(dw.ChoroplethMap(color_scale=color_scale))
    chart = dw.ChoroplethMap(
        color_scale=color_scale, color_legend=dw.MapColorLegend(**legend)
    )
    assert saved(chart).get("colorscale") == alone.get("colorscale")


OLD_KEY = {
    "colorscale": {"rangeMin": "1"},
    "legends": {"color": {"labels": "custom", "labelMax": "High"}},
}


@every_map
def test_a_loaded_key_is_left_alone_until_it_changes(map_class) -> None:
    """Saving a map again does not change how it looks."""
    chart = loaded(map_class, OLD_KEY)
    assert sent(chart)["colorscale"] == {"rangeMin": "1"}

    assert chart.color_legend is not None
    chart.color_legend.label_max = "Highest"
    assert sent(chart)["colorscale"] == {
        "rangeMin": "1",
        "mode": "continuous",
        "rangeCenter": "",
    }


def test_removing_the_middle_of_a_loaded_scale_empties_it() -> None:
    """A removed middle would push the last word out of the key."""
    settings = {**OLD_KEY, "colorscale": {"mode": "continuous", "rangeCenter": "26"}}
    chart = loaded(dw.ChoroplethMap, settings)
    assert chart.color_scale is not None
    chart.color_scale.range_center = None
    for _ in range(2):
        assert sent(chart)["colorscale"] == {
            "mode": "continuous",
            "rangeCenter": "",
        }


def test_removing_the_mode_of_a_loaded_scale_makes_it_smooth() -> None:
    """The stepped mode it was read with does not stay."""
    settings = {**OLD_KEY, "colorscale": {"mode": "discrete"}}
    chart = loaded(dw.ChoroplethMap, settings)
    assert chart.color_scale is not None
    chart.color_scale.mode = None
    for _ in range(2):
        assert sent(chart)["colorscale"] == {
            "mode": "continuous",
            "rangeCenter": "",
        }


def test_removing_a_whole_stepped_scale_makes_it_smooth() -> None:
    """Nothing of the old scale changes how the key is drawn."""
    settings = {**OLD_KEY, "colorscale": {"mode": "discrete", "rangeCenter": "5"}}
    chart = loaded(dw.ChoroplethMap, settings)
    chart.color_scale = None
    for _ in range(2):
        assert sent(chart)["colorscale"] == {
            "mode": "continuous",
            "rangeCenter": "",
        }


@pytest.mark.parametrize("scale", [None, dw.MapColorScale(range_min=1)])
def test_a_stepped_scale_given_as_metadata_stays_stepped(scale) -> None:
    """It was never in a field, so no field removed it."""
    stepped = {"mode": "discrete", "rangeCenter": "5"}
    key = {"labels": "custom", "customLabels": list("abcde")}
    chart = dw.ChoroplethMap(
        metadata={"visualize": {"colorscale": stepped, "legends": {"color": key}}},
        color_scale=scale,
        color_legend=dw.MapColorLegend(title="Rate"),
    )
    chart.chart_id = "abc12"
    chart._note_written_settings()
    for _ in range(2):
        written = sent(chart)["colorscale"]
        assert (written["mode"], written["rangeCenter"]) == ("discrete", "5")


#
# Padding saved as text
#


@every_map
@pytest.mark.parametrize(("text", "number"), [("15", 15), ("0", 0), ("2.5", 2.5)])
def test_padding_saved_as_text_is_read(map_class, text: str, number: float) -> None:
    """It is kept as it was saved until it changes."""
    chart = loaded(map_class, {"map-padding": text})
    assert chart.map_padding == number
    assert sent(chart)["map-padding"] == text
    chart.map_padding = 4
    assert sent(chart)["map-padding"] == 4


#
# Whether labels are drawn
#


@every_map
def test_place_labels_can_be_kept_but_not_drawn(map_class) -> None:
    """The labels are saved, and switched off."""
    chart = map_class(place_labels=[place()], show_labels=False)
    labels = saved(chart)["labels"]
    assert (labels["enabled"], labels["type"]) == (False, "places")
    assert [entry["text"] for entry in labels["places"]] == ["Oslo"]


def test_column_labels_can_be_kept_but_not_drawn() -> None:
    """The same switch works for labels from a column."""
    chart = dw.ChoroplethMap(label_column="name", show_labels=False)
    assert saved(chart)["labels"] == {"enabled": False, "type": "column"}


@every_map
def test_loaded_labels_can_be_switched_on_and_off(map_class) -> None:
    """The labels themselves do not change."""
    places = [place().serialize_model()]
    settings = {"labels": {"enabled": True, "type": "places", "places": places}}
    chart = loaded(map_class, settings)
    assert chart.show_labels is True
    for choice in (False, True):
        chart.show_labels = choice
        assert sent(chart)["labels"] == {
            "enabled": choice,
            "type": "places",
            "places": places,
        }


@every_map
def test_a_label_added_to_a_loaded_map_is_drawn_unless_you_say_no(map_class) -> None:
    """Datawrapper saves labels as off on a map that has none."""
    chart = loaded(map_class, {"labels": {"enabled": False, "places": []}})
    assert chart.show_labels is False
    chart.place_labels = [place()]
    assert sent(chart)["labels"]["enabled"] is True

    chart.show_labels = False
    assert sent(chart)["labels"]["enabled"] is False


#
# Whose label it is
#


def test_a_new_label_is_saved_as_added_by_you() -> None:
    """It is unless you say otherwise."""
    assert place().serialize_model()["custom"] is True
    assert place(custom=False).serialize_model()["custom"] is False
    assert "custom" not in place(custom=None).serialize_model()


def test_a_loaded_label_keeps_whose_it_is() -> None:
    """A label saved without the setting does not gain it."""
    picked = {**place().serialize_model(), "custom": False}
    unmarked = {key: value for key, value in picked.items() if key != "custom"}
    for entry in (picked, unmarked):
        label = dw.MapPlaceLabel.read(entry)
        assert label.custom is entry.get("custom")
        assert label.serialize_model() == entry
