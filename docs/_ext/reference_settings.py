"""Check and tidy the class pages of the API reference.

Sphinx lists a setting only when a ``#:`` comment sits above it, and says nothing about
the ones it leaves out. This extension:

* gives a warning, which stops the build, when a public setting is missing;
* leaves out the methods that only check or convert settings, such as
  ``validate_chart_type``, because nobody calls them.
"""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel
from pydantic.fields import FieldInfo
from sphinx.util import logging

import datawrapper
from datawrapper.charts import models

if TYPE_CHECKING:
    from sphinx.application import Sphinx

logger = logging.getLogger(__name__)


def public_models() -> dict[str, type[BaseModel]]:
    """Collect the Pydantic models people can import.

    Returns:
        Class name to class.

    Example:
        >>> "BarChart" in public_models()
        True
    """
    found = {}
    for package in (datawrapper, models):
        for name in package.__all__:
            value = getattr(package, name)
            if inspect.isclass(value) and issubclass(value, BaseModel):
                found[name] = value
    return found


def checker_names(cls: type[BaseModel]) -> set[str]:
    """List the methods Pydantic runs by itself to check or convert settings.

    Args:
        cls: A Pydantic model.

    Returns:
        The names of the methods.

    Example:
        >>> "validate_chart_type" in checker_names(datawrapper.BarChart)
        True
    """
    decorators = cls.__pydantic_decorators__
    return {
        name
        for kind in (
            decorators.field_validators,
            decorators.model_validators,
            decorators.field_serializers,
            decorators.model_serializers,
        )
        for name in kind
    }


MODELS = public_models()
CHECKERS = {name for cls in MODELS.values() for name in checker_names(cls)} - {
    "serialize_model"
}
"""``serialize_model`` stays, because people call it to see what would be sent."""


def skip_member(
    app: Sphinx, what: str, name: str, obj: object, skip: bool, options: Any
) -> bool | None:
    """Leave the checking methods out of a class page.

    Args:
        app: The Sphinx application.
        what: The kind of object the page is about.
        name: The member's name.
        obj: The member.
        skip: Whether Sphinx would leave it out.
        options: The options of the directive.

    Returns:
        ``True`` to leave it out, or ``None`` to let Sphinx decide.

    Example:
        >>> skip_member(None, "class", "validate_chart_type", None, False, None)
        True
    """
    if isinstance(obj, FieldInfo):
        # A mixin's setting: do not print Pydantic's long description of it as a value.
        options.no_value = True
    return True if what == "class" and name in CHECKERS else None


def missing_settings(documented: set[str]) -> list[str]:
    """List the public settings with no entry in the reference.

    Args:
        documented: The full name of everything in the reference.

    Returns:
        The missing settings, such as ``BarChart.data``. A setting a class inherits
        counts as present when the class it comes from is in the reference.

    Example:
        >>> "BarChart.data" in missing_settings(set())
        True
    """
    short = {".".join(name.split(".")[-2:]) for name in documented}
    return sorted(
        f"{name}.{field}"
        for name, cls in MODELS.items()
        for field in cls.model_fields
        if not any(f"{base.__name__}.{field}" in short for base in cls.__mro__)
    )


def check_settings(app: Sphinx, env: Any) -> None:
    """Warn about settings the reference lacks.

    Args:
        app: The Sphinx application.
        env: What Sphinx knows about the pages.

    Example:
        Sphinx calls this once it has read every page.
    """
    missing = missing_settings(set(env.domaindata["py"]["objects"]))
    if missing:
        logger.warning(
            "The API reference has no entry for: %s. Add a '#:' comment above each one.",
            ", ".join(missing),
        )


def setup(app: Sphinx) -> dict[str, Any]:
    """Setup the Sphinx extension.

    Args:
        app: The Sphinx application.

    Returns:
        What Sphinx may do in parallel.

    Example:
        Listing ``"reference_settings"`` in ``extensions`` in ``conf.py`` calls this.
    """
    app.connect("autodoc-skip-member", skip_member)
    app.connect("env-check-consistency", check_settings)
    return {"version": "0.1", "parallel_read_safe": True, "parallel_write_safe": True}
