"""A base for models that refuse settings they do not have.

A misspelled setting would otherwise be dropped without a word, and the chart would
be made without it. What Datawrapper sends is treated differently: it can hold
settings this library does not know yet, and a chart that has them must still open.
"""

from collections.abc import Generator, Iterable
from contextlib import contextmanager
from contextvars import ContextVar
from difflib import get_close_matches
from functools import cache
from typing import TYPE_CHECKING, Self, get_args, get_origin

from pydantic import BaseModel, ValidationInfo, model_validator
from pydantic.annotated_handlers import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue

from .exact_schema import ExactSchema

if TYPE_CHECKING:
    # Pydantic only defines this name for type checkers.
    from pydantic.json_schema import CoreSchemaOrField

#: The context to validate with when the values come from a saved chart
FROM_DATAWRAPPER = {"saved": True}

#: Whether a chart is being built from what Datawrapper sent
_reading: ContextVar[bool] = ContextVar("reading_from_datawrapper", default=False)

#: A class with no more settings than this has them all listed in the error
_SHORT_LIST = 20


@contextmanager
def reading_from_datawrapper() -> Generator[None]:
    """Let unknown settings through while a fetched chart is built.

    Returns:
        A context manager that gives nothing.

    Examples:
        >>> class Dot(KnownSettings):
        ...     size: int = 1
        >>> with reading_from_datawrapper():
        ...     Dot.model_validate({"size": 2, "new": 1}).size
        2
    """
    token = _reading.set(True)
    try:
        yield
    finally:
        _reading.reset(token)


def _plain(name: str) -> str:
    """Write a name the way Python names are written.

    Args:
        name: A setting's name.

    Returns:
        The name in lower case, with underscores for hyphens.

    Examples:
        >>> _plain("Sort-Bars")
        'sort_bars'
    """
    return name.replace("-", "_").lower()


@cache
def _known_names(model: type[BaseModel]) -> dict[str, str]:
    """List every name a model's settings can be given by.

    Args:
        model: The class to look at.

    Returns:
        Each accepted name, with the Python name of its field.

    Examples:
        >>> from pydantic import Field
        >>> class Dot(BaseModel):
        ...     size: int = Field(default=1, alias="dot-size")
        >>> _known_names(Dot)
        {'size': 'size', 'dot-size': 'size'}
    """
    names: dict[str, str] = {}
    for field, info in model.model_fields.items():
        names[field] = field
        if info.alias is not None:
            names[info.alias] = field
    return names


def _suggest(name: str, names: dict[str, str]) -> str | None:
    """Find the setting someone most likely meant.

    Args:
        name: The name that was given.
        names: The accepted names, from ``_known_names``.

    Returns:
        The Python name of the closest setting, or ``None`` if none is close.

    Examples:
        >>> _suggest("sort_bar", {"sort_bars": "sort_bars", "title": "title"})
        'sort_bars'
        >>> _suggest("zzz", {"title": "title"}) is None
        True
    """
    plain = {_plain(known): field for known, field in names.items()}
    close = get_close_matches(_plain(name), plain, n=1)
    return plain[close[0]] if close else None


def _refuse_unknown(model: type[BaseModel], given: Iterable[object]) -> None:
    """Raise an error if a name is not one of a model's settings.

    Names that start with an underscore are left alone, as they always were.

    Args:
        model: The class the settings are for.
        given: The names that were given.

    Returns:
        None.

    Raises:
        ValueError: If a name is not a setting of the class.

    Examples:
        >>> class Dot(BaseModel):
        ...     size: int = 1
        >>> _refuse_unknown(Dot, ["sizes"])
        Traceback (most recent call last):
        ValueError: Dot has no setting 'sizes'. Did you mean 'size'?
    """
    names = _known_names(model)
    unknown = [str(name) for name in given if name not in names]
    problems = []
    no_match = False
    for name in sorted(name for name in unknown if not name.startswith("_")):
        problem = f"{model.__name__} has no setting {name!r}."
        closest = _suggest(name, names)
        if closest is not None:
            problem += f" Did you mean {closest!r}?"
        else:
            no_match = True
        problems.append(problem)
    if not problems:
        return
    fields = sorted(set(names.values()))
    if no_match and len(fields) <= _SHORT_LIST:
        problems.append(f"Its settings are {', '.join(fields)}.")
    raise ValueError(" ".join(problems))


@cache
def _dictionary_models(model: type[BaseModel]) -> dict[str, type[BaseModel]]:
    """Find the fields that take either a model or a plain dictionary.

    Pydantic keeps such a dictionary as it is when the model refuses it, so its
    names have to be checked again.

    Args:
        model: The class to look at.

    Returns:
        The name of each such field, with the model it takes.

    Examples:
        >>> class Dot(KnownSettings):
        ...     size: int = 1
        >>> class Plot(BaseModel):
        ...     dots: list[Dot | dict[str, int]] = []
        ...     title: str = ""
        >>> _dictionary_models(Plot) == {"dots": Dot}
        True
    """

    def model_beside_dictionary(annotation: object) -> type[BaseModel] | None:
        parts = get_args(annotation)
        if any(part is dict or get_origin(part) is dict for part in parts):
            for part in parts:
                if isinstance(part, type) and issubclass(part, KnownSettings):
                    return part
        return next(filter(None, map(model_beside_dictionary, parts)), None)

    found = {
        name: model_beside_dictionary(info.annotation)
        for name, info in model.model_fields.items()
    }
    return {name: entry for name, entry in found.items() if entry is not None}


class KnownSettings(BaseModel):
    """A model that raises an error for a setting it does not have.

    The error names the closest real setting. A chart fetched from Datawrapper is
    let through, because it may hold settings this library does not know yet.

    Examples:
        >>> class Dot(KnownSettings):
        ...     size: int = 1
        >>> Dot(size=2).size
        2
        >>> Dot.model_validate({"sizes": 2})
        Traceback (most recent call last):
        pydantic_core._pydantic_core.ValidationError: 1 validation error for Dot
          Value error, Dot has no setting 'sizes'. Did you mean 'size'? ...
    """

    @model_validator(mode="before")
    @classmethod
    def _check_names(cls, data: object, info: ValidationInfo) -> object:
        """Refuse a setting the class does not have.

        Args:
            data: The values the object is built from.
            info: Pydantic's details, which say if the values are a saved chart's.

        Returns:
            The values, unchanged.

        Raises:
            ValueError: If a name is not a setting of the class.
        """
        saved = _reading.get() or info.context == FROM_DATAWRAPPER
        if isinstance(data, dict) and not saved:
            _refuse_unknown(cls, data)
        return data

    @model_validator(mode="after")
    def _check_dictionaries(self, info: ValidationInfo) -> Self:
        """Refuse unknown settings in dictionaries that were kept as they are.

        Args:
            info: Pydantic's details, which say if the values are a saved chart's.

        Returns:
            The object, unchanged.

        Raises:
            ValueError: If a dictionary has a name that its model does not have.
        """
        if _reading.get() or info.context == FROM_DATAWRAPPER:
            return self
        for field, model in _dictionary_models(type(self)).items():
            value = self.__dict__.get(field)
            entries = value if isinstance(value, list | tuple) else [value]
            for entry in entries:
                if isinstance(entry, dict):
                    _refuse_unknown(model, entry)
        return self

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: "CoreSchemaOrField", handler: GetJsonSchemaHandler, /
    ) -> JsonSchemaValue:
        """Write a JSON Schema that says exactly what the class accepts.

        Args:
            core_schema: Pydantic's own description of the class.
            handler: Pydantic's helper, which turns it into a JSON Schema.

        Returns:
            The schema. It refuses unknown settings, and lists the allowed values of
            settings that have a fixed set of choices.

        Examples:
            >>> class Dot(KnownSettings):
            ...     size: int = 1
            >>> Dot.model_json_schema()["additionalProperties"]
            False
        """
        schema = handler(core_schema)
        return ExactSchema(cls).tighten(schema, handler, _dictionary_models(cls))

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, refusing a name the class does not have.

        A setting that Datawrapper sent and the class has no field for can still be
        changed.

        Args:
            name: The name of the field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the class has no such setting.

        Examples:
            >>> class Dot(KnownSettings):
            ...     size: int = 1
            >>> dot = Dot()
            >>> dot.sizes = 2
            Traceback (most recent call last):
            ValueError: Dot has no setting 'sizes'. Did you mean 'size'?
        """
        known = (
            name.startswith("_")
            or name in type(self).model_fields
            or name in (self.model_extra or {})
            or hasattr(type(self), name)
        )
        if not known:
            _refuse_unknown(type(self), [name])
        super().__setattr__(name, value)
