"""The stored connector line classes import from both public packages."""

import pytest

import datawrapper
import datawrapper.charts
from datawrapper.charts.models import text_annotations

NAMES = ["StoredConnectorLine", "StoredConnectorTextAnnotation"]


@pytest.mark.parametrize("package", [datawrapper, datawrapper.charts])
@pytest.mark.parametrize("name", NAMES)
def test_name_is_exported(package: object, name: str) -> None:
    """Each name is the same class in both packages and listed in ``__all__``."""
    assert name in package.__all__
    assert getattr(package, name) is getattr(text_annotations, name)
