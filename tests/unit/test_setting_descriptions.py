"""Every field of every model explains itself.

The descriptions are what the documentation lists, and what AI tools read when they
ask for a class's JSON schema.
"""

import importlib
import inspect
import pkgutil
from collections.abc import Iterator

import pytest
from pydantic import BaseModel, Field

import datawrapper


def _subclasses(model: type[BaseModel]) -> Iterator[type[BaseModel]]:
    """Walk through every class built on a model.

    Args:
        model: The class to start from.

    Returns:
        Its subclasses, and theirs.

    Examples:
        >>> next(_subclasses(BaseModel)) is not BaseModel
        True
    """
    for child in model.__subclasses__():
        yield child
        yield from _subclasses(child)


def _package_models() -> list[type[BaseModel]]:
    """List the Pydantic models defined in the package.

    Returns:
        The models, sorted by name.

    Examples:
        >>> "BarChart" in [model.__name__ for model in _package_models()]
        True
    """
    for module in pkgutil.walk_packages(datawrapper.__path__, "datawrapper."):
        if not module.name.endswith("__main__"):
            importlib.import_module(module.name)
    models = {
        model
        for model in _subclasses(BaseModel)
        if model.__module__.startswith("datawrapper.")
    }
    return sorted(models, key=lambda model: (model.__name__, model.__module__))


def _unexplained(model: type[BaseModel]) -> list[str]:
    """Name the fields a model declares without a useful description.

    Args:
        model: The class to look at. Fields it inherits are left to their own class.

    Returns:
        The names of fields whose description is missing, is under three words, or
        admits to not knowing.

    Examples:
        >>> class Bad(BaseModel):
        ...     size: int = 1
        >>> _unexplained(Bad)
        ['size']
    """
    own = inspect.get_annotations(model)
    return [
        name
        for name, field in model.model_fields.items()
        if name in own
        and (
            len((field.description or "").split()) < 3
            or "don't know" in (field.description or "")
        )
    ]


@pytest.mark.parametrize("model", _package_models(), ids=lambda model: model.__name__)
def test_every_field_is_explained(model: type[BaseModel]) -> None:
    """A field needs a ``description``; a code comment does not reach the schema."""
    assert _unexplained(model) == []


def test_unexplained_fields_are_found() -> None:
    """The check notices missing, tiny and unhelpful descriptions, and passes a good one."""

    class Example(BaseModel):
        missing: int = 1
        tiny: int = Field(default=1, description="The size")
        unhelpful: int = Field(default=1, description="I don't know what this does")
        good: int = Field(default=1, description="The width of the bar, in pixels")

    assert _unexplained(Example) == ["missing", "tiny", "unhelpful"]
