"""A setting that does not exist raises an error that suggests the right one.

Charts fetched from Datawrapper are the exception. They can hold settings this
library does not know yet, and must still open.
"""

import json
from collections.abc import Iterator
from copy import deepcopy
from pathlib import Path
from typing import Any, TypeVar

import pytest
from pydantic import BaseModel, ValidationError

from datawrapper import BarChart, Datawrapper, LineChart, MultipleColumnChart
from datawrapper.charts.models.known_settings import (
    KnownSettings,
    _dictionary_models,
    reading_from_datawrapper,
)
from datawrapper.charts.models.transforms import ColumnFormatList, DataChangeList
from datawrapper.charts.multiple_column import MultipleColumnPanel
from tests.registry import SAMPLE_CLASSES

Model = TypeVar("Model", bound=BaseModel)

SAMPLES = Path(__file__).parent.parent / "samples"
FIRST_SAMPLES = [
    pytest.param(sorted((SAMPLES / folder).glob("*.json"))[0], id=folder)
    for folder in SAMPLE_CLASSES
]


def _subclasses(model: type[Model]) -> Iterator[type[Model]]:
    """Walk through the classes built on a model.

    Args:
        model: The class to start from.

    Returns:
        Its subclasses, and theirs.

    Examples:
        >>> BarChart in list(_subclasses(KnownSettings))
        True
    """
    for child in model.__subclasses__():
        yield child
        yield from _subclasses(child)


# These take a dictionary keyed by column or by change, so any key is allowed
KEYED_BY_THE_USER = {ColumnFormatList, DataChangeList}

CLASSES = sorted(
    {
        model
        for model in _subclasses(KnownSettings)
        if model.__module__.startswith("datawrapper.")
    },
    key=lambda model: model.__qualname__,
)


@pytest.mark.parametrize(
    "model",
    [model for model in CLASSES if model not in KEYED_BY_THE_USER],
    ids=lambda model: model.__name__,
)
def test_every_class_refuses_a_setting_it_does_not_have(model):
    with pytest.raises(
        ValidationError, match=f"{model.__name__} has no setting 'zzz_unknown'"
    ):
        model.model_validate({"zzz_unknown": 1})


def test_every_class_a_user_fills_in_checks_its_names():
    """These four hold what Datawrapper or the library worked out, not settings."""
    unchecked = {
        model.__name__
        for model in _subclasses(BaseModel)
        if model.__module__.startswith("datawrapper.")
        and not issubclass(model, KnownSettings)
    }
    assert unchecked == {"ChartInfo", "CustomBasemap", "Folder", "RegionKey"}


@pytest.mark.parametrize(
    ("given", "meant"),
    [
        ("sort_bar", "sort_bars"),
        ("sort-bar", "sort_bars"),
        ("colour_category", "color_category"),
        ("Title", "title"),
    ],
)
def test_the_closest_setting_is_suggested(given, meant):
    with pytest.raises(ValidationError, match=f"Did you mean '{meant}'"):
        BarChart.model_validate({given: True})


def test_every_unknown_setting_is_named_and_real_ones_are_not():
    with pytest.raises(ValidationError) as caught:
        BarChart.model_validate({"titel": "T", "sort_bar": True, "intro": "I"})
    message = caught.value.errors()[0]["msg"]
    assert "'titel'. Did you mean 'title'?" in message
    assert "'sort_bar'. Did you mean 'sort_bars'?" in message
    assert "intro" not in message


def test_a_small_class_lists_its_settings_when_nothing_is_close():
    with pytest.raises(ValidationError, match="Its settings are append, column, "):
        MultipleColumnPanel.model_validate({"column": "a", "zzz": 1})


@pytest.mark.parametrize("name", ["sort_bars", "sort-bars"])
def test_both_names_of_a_setting_are_accepted(name):
    assert BarChart.model_validate({name: True}).sort_bars is True


DICTIONARY_FIELDS = [
    pytest.param(model, field, entry, id=f"{model.__name__}-{field}")
    for model in CLASSES
    for field, entry in _dictionary_models(model).items()
]


@pytest.mark.parametrize(("model", "field", "entry"), DICTIONARY_FIELDS)
def test_a_typo_in_a_dictionary_inside_a_chart_is_refused(model, field, entry):
    """Pydantic keeps the dictionary when the class refuses it, so it is checked again."""
    typo = {"zzz_unknown": 1}
    takes_list = "list[" in str(model.model_fields[field].annotation) or (
        "Sequence[" in str(model.model_fields[field].annotation)
    )
    needed = {name: 1 for name in ("x", "y") if name in model.model_fields}
    if "text" in model.model_fields:
        needed["text"] = "a"
    with pytest.raises(ValidationError, match="has no setting 'zzz_unknown'"):
        model.model_validate({**needed, field: [typo] if takes_list else typo})


def test_a_typo_inside_a_line_is_refused():
    with pytest.raises(ValidationError, match="Did you mean 'color'"):
        LineChart.model_validate({"lines": [{"column": "a", "colour": "#fff"}]})


def test_assigning_a_misspelled_setting_is_refused():
    chart = BarChart(title="T")
    with pytest.raises(ValueError, match="Did you mean 'sort_bars'"):
        chart.sort_bar = True  # ty: ignore[unresolved-attribute]
    panel = MultipleColumnPanel(column="a")
    with pytest.raises(ValueError, match="Did you mean 'title'"):
        panel.titel = "T"  # ty: ignore[unresolved-attribute]


def test_unknown_settings_pass_only_while_a_chart_is_read():
    with reading_from_datawrapper():
        assert BarChart.model_validate({"title": "T", "brand_new": 1}).title == "T"
    with pytest.raises(ValidationError):
        BarChart.model_validate({"title": "T", "brand_new": 1})


def _add_unknown(value: Any) -> Any:
    """Add a made-up setting to every entry of every list of dictionaries.

    Args:
        value: Part of a saved chart.

    Returns:
        A copy with the setting added.

    Examples:
        >>> _add_unknown({"a": [{"b": 1}]})
        {'a': [{'b': 1, 'brandNew': 'x'}]}
    """
    if isinstance(value, dict):
        return {key: _add_unknown(item) for key, item in value.items()}
    if isinstance(value, list):
        return [
            {**_add_unknown(item), "brandNew": "x"} if isinstance(item, dict) else item
            for item in value
        ]
    return value


@pytest.mark.parametrize("path", FIRST_SAMPLES)
def test_a_fetched_chart_with_unknown_settings_opens_and_saves(path, monkeypatch):
    saved = json.loads(path.read_text(encoding="utf-8"))["chart"]["crdt"]["data"]
    metadata = saved["metadata"]
    metadata["visualize"] = {**_add_unknown(metadata["visualize"]), "brandNew": "x"}
    metadata["data"] = {**metadata.get("data", {}), "brandNew": "x"}
    csv = path.with_suffix(".csv")  # a locator map has markers, not a table
    table = csv.read_text(encoding="utf-8") if csv.exists() else ""
    monkeypatch.setattr(
        Datawrapper,
        "get",
        lambda self, url, **_: table if url.endswith("/data") else deepcopy(saved),
    )
    monkeypatch.setattr(Datawrapper, "_get_text", lambda self, url: '{"markers": []}')

    chart = SAMPLE_CLASSES[path.parent.name].get("abc12", access_token="test")
    chart.title = "New"
    result = chart.serialize_model()

    assert result["title"] == "New"
    assert "brandNew" in json.dumps(result["metadata"]["visualize"])


def test_a_fetched_panel_keeps_a_setting_the_library_does_not_know():
    saved = {
        "type": "multiple-columns",
        "metadata": {"visualize": {"panels": {"a": {"brandNew": 1}}}},
    }
    with reading_from_datawrapper():
        chart = MultipleColumnChart(**MultipleColumnChart.deserialize_model(saved))
    panels = chart.serialize_model()["metadata"]["visualize"]["panels"]
    assert panels["a"]["brandNew"] == 1


@pytest.mark.parametrize("path", FIRST_SAMPLES)
def test_saved_settings_can_be_read_without_fetching_the_chart(path):
    saved = json.loads(path.read_text(encoding="utf-8"))["chart"]["crdt"]["data"]
    saved["metadata"]["visualize"] = _add_unknown(saved["metadata"]["visualize"])
    settings = SAMPLE_CLASSES[path.parent.name].deserialize_model(saved)
    assert settings["title"] == saved["title"]


def test_saved_line_settings_can_be_read_without_fetching_the_chart():
    switched_on = {"enabled": True, "brandNew": 1}
    settings = LineChart.deserialize_model(
        {
            "type": "d3-lines",
            "metadata": {
                "visualize": {
                    "lines": {
                        "a": {"symbols": switched_on, "valueLabels": switched_on}
                    },
                    "custom-area-fills": [{"from": "a", "to": "b", "brandNew": 1}],
                }
            },
        }
    )
    line = settings["lines"][0]
    line = line if isinstance(line, dict) else line.model_dump()
    assert line["symbols"]
    assert line["value_labels"]
    assert settings["area_fills"][0].from_column == "a"
