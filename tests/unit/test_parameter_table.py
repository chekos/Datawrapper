"""The settings lists on the chart pages: how types and defaults are written."""

import sys
from enum import Enum
from pathlib import Path
from typing import Annotated, Literal

import pytest
from pydantic import BaseModel, Field

sys.path.append(str(Path(__file__).resolve().parents[2] / "docs" / "_ext"))

import parameter_format

from datawrapper.charts import BarChart, BaseChart, TextAnnotation, enums
from tests.registry import ENTRIES


class Shade(str, Enum):
    """A text enum, like the ones the chart classes use."""

    LIGHT = "l"


class Inner(BaseModel):
    """A model used as a default."""

    size: int = 1


class Sample(BaseModel):
    """One field for each kind of default."""

    needed: int
    names: list[str] = Field(default_factory=list)
    colors: dict[str, str] = Field(default_factory=dict)
    inner: Inner = Field(default_factory=Inner)
    shade: Shade = Shade.LIGHT
    label: str = "a|b"
    nothing: int | None = None


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("needed", "**Required**"),
        ("names", "``[]``"),
        ("colors", "``{}``"),
        ("inner", "``Inner()``"),
        ("shade", "``Shade.LIGHT``"),
        ("label", '``"a|b"``'),
        ("nothing", "``None``"),
    ],
)
def test_default_is_written_as_code(name: str, expected: str) -> None:
    """Each kind of default is shown as its real value."""
    assert parameter_format.format_default(Sample.model_fields[name]) == expected


@pytest.mark.parametrize(
    ("annotation", "expected"),
    [
        (list[int | float | str], "list[int or float or str]"),
        (list[int] | None, "list[int] or None"),
        (Literal["on", "off"] | None, '``"on"`` or ``"off"`` or None'),
        (list[Annotated[int | str, "note"]], "list[int or str]"),
        (Shade | str, "Shade or str"),
    ],
)
def test_type_is_written_in_words(annotation: object, expected: str) -> None:
    """Choices are joined with "or", even inside a list."""
    assert parameter_format.format_type(annotation) == expected


def test_chart_settings_are_split_from_shared_ones() -> None:
    """A chart's own settings and the shared ones do not overlap."""
    own, shared = parameter_format.split_fields(BarChart)

    assert set(shared) == set(BaseChart.model_fields)
    assert set(own) == set(BarChart.model_fields) - set(BaseChart.model_fields)
    assert "sort_bars" in own
    assert "title" in shared


def test_other_models_are_not_split() -> None:
    """A model that is not a chart has one list."""
    own, shared = parameter_format.split_fields(TextAnnotation)

    assert own == dict(TextAnnotation.model_fields)
    assert shared == {}


def test_table_rows_are_sorted_by_name() -> None:
    """Rows come out in name order."""
    lines = parameter_format.table_lines(dict(Sample.model_fields))

    names = [line.split("``")[1] for line in lines if line.startswith("   * - ``")]
    assert names == sorted(Sample.model_fields)


@pytest.mark.parametrize("entry", ENTRIES, ids=[e.name for e in ENTRIES])
def test_no_chart_shows_internal_names(entry) -> None:
    """No default or type leaks a name from inside Python or Pydantic."""
    for name, field_info in entry.chart_class.model_fields.items():
        default = parameter_format.format_default(field_info)
        kind = parameter_format.format_type(field_info.annotation)
        assert "PydanticUndefined" not in default, name
        assert "UnionType" not in kind, name


@pytest.mark.parametrize("name", enums.__all__)
def test_an_enum_says_what_each_choice_does(name):
    choices = getattr(enums, name)
    assert list(parameter_format.choice_notes(choices)) == list(choices.__members__)
