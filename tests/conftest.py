"""Pytest configuration and global fixtures for datawrapper-api-classes tests."""

from typing import Any, cast

import pandas as pd
import pytest
from faker import Faker
from pydantic import BaseModel

# Import our modules
from datawrapper import (
    BarChart,
    Datawrapper,
    RangeAnnotation,
    TextAnnotation,
)

# Init the faker
fake = Faker()

# ============================================================================
# Test Data Factories
# ============================================================================


class DataFrameFactory:
    """Factory for creating test DataFrames."""

    @classmethod
    def simple_bar_data(cls, rows: int = 5) -> pd.DataFrame:
        """Create simple bar chart data."""
        return pd.DataFrame(
            {
                "labels": [f"Category {i}" for i in range(1, rows + 1)],
                "values": [fake.random_int(min=10, max=100) for _ in range(rows)],
            }
        )

    @classmethod
    def large_dataset(cls, rows: int = 1000) -> pd.DataFrame:
        """Create large dataset for performance testing."""
        return pd.DataFrame(
            {
                "category": [f"Cat_{i % 20}" for i in range(rows)],
                "value": [fake.random_int(min=1, max=1000) for _ in range(rows)],
                "date": [
                    fake.date_between(start_date="-1y", end_date="today")
                    for _ in range(rows)
                ],
            }
        )


class ChartFactory:
    """Factory for creating test charts."""

    @classmethod
    def simple_bar_chart(cls, **kwargs) -> BarChart:
        """Create a simple bar chart."""
        defaults = {
            "title": fake.sentence(nb_words=4),
            "data": DataFrameFactory.simple_bar_data(),
            "label_column": "labels",
            "bar_column": "values",
        }
        defaults.update(kwargs)
        return BarChart(**defaults)

    @classmethod
    def bar_chart_with_annotations(cls, **kwargs) -> BarChart:
        """Create bar chart with annotations."""
        defaults = {
            "title": fake.sentence(nb_words=4),
            "data": DataFrameFactory.simple_bar_data(),
            "label_column": "labels",
            "bar_column": "values",
            "text_annotations": [
                TextAnnotation(text="Test annotation", x=10, y=20),
                TextAnnotation(text="Another annotation", x=30, y=40),
            ],
            "range_annotations": [
                RangeAnnotation(x0=0, x1=50, y0=0, y1=100),
                RangeAnnotation(x0=50, x1=100, y0=0, y1=100),
            ],
        }
        defaults.update(kwargs)
        return BarChart(**defaults)


class AnnotationFactory:
    """Factory for creating test annotations."""

    @classmethod
    def text_annotation(cls, **kwargs) -> TextAnnotation:
        """Create a text annotation."""
        defaults = {
            "text": fake.sentence(),
            "x": fake.random_int(min=0, max=100),
            "y": fake.random_int(min=0, max=100),
        }
        defaults.update(kwargs)
        return TextAnnotation(**cast(Any, defaults))

    @classmethod
    def range_annotation(cls, **kwargs) -> RangeAnnotation:
        """Create a range annotation."""
        x0 = fake.random_int(min=0, max=50)
        x1 = x0 + fake.random_int(min=10, max=50)
        defaults = {
            "x0": x0,
            "x1": x1,
            "y0": fake.random_int(min=0, max=50),
            "y1": fake.random_int(min=50, max=100),
            "type": "x",  # Use valid literal type
            "color": "#ff0000",  # Use valid color string
            "display": "line",  # Use valid literal type
            "strokeType": "solid",  # Use valid literal type
            "strokeWidth": 1,  # Use valid literal type
        }
        defaults.update(kwargs)
        return RangeAnnotation(**cast(Any, defaults))


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    """Provide a standard test DataFrame."""
    return DataFrameFactory.simple_bar_data()


@pytest.fixture
def large_dataframe() -> pd.DataFrame:
    """Provide a large DataFrame for performance testing."""
    return DataFrameFactory.large_dataset()


@pytest.fixture
def simple_bar_chart() -> BarChart:
    """Provide a simple bar chart for testing."""
    return ChartFactory.simple_bar_chart()


@pytest.fixture
def bar_chart_with_annotations() -> BarChart:
    """Provide a bar chart with annotations."""
    return ChartFactory.bar_chart_with_annotations()


@pytest.fixture
def text_annotation() -> TextAnnotation:
    """Provide a text annotation."""
    return AnnotationFactory.text_annotation()


@pytest.fixture
def range_annotation() -> RangeAnnotation:
    """Provide a range annotation."""
    return AnnotationFactory.range_annotation()


@pytest.fixture
def env_with_token(monkeypatch):
    """Set up environment with Datawrapper token."""
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-env-token")


@pytest.fixture
def invalid_data_samples():
    """Provide samples of invalid data for testing validation."""
    return {
        "empty_dataframe": pd.DataFrame(),
        "missing_columns": pd.DataFrame({"wrong_col": [1, 2, 3]}),
        "null_values": pd.DataFrame(
            {"labels": [None, "B", "C"], "values": [1, None, 3]}
        ),
        "wrong_types": pd.DataFrame({"labels": [1, 2, 3], "values": ["a", "b", "c"]}),
        "duplicate_labels": pd.DataFrame(
            {"labels": ["A", "A", "B"], "values": [1, 2, 3]}
        ),
    }


@pytest.fixture
def chart_metadata_samples():
    """Provide sample chart metadata for testing."""
    return {
        "minimal": {"title": "Test Chart", "type": "d3-bars"},
        "complete": {
            "title": "Complete Test Chart",
            "type": "d3-bars",
            "metadata": {
                "describe": {
                    "source-name": "Test Source",
                    "source-url": "https://example.com",
                    "byline": "Test Author",
                },
                "visualize": {"text-annotations": [], "range-annotations": []},
            },
        },
    }


# ============================================================================
# Test Utilities
# ============================================================================


@pytest.fixture
def assert_valid_serialization():
    """Utility function to assert serialization validity."""

    def _assert_valid_serialization(obj: BaseModel):
        """Assert that a Pydantic model serializes correctly."""
        # Test Python dict serialization
        python_dict = obj.model_dump(by_alias=True)
        assert isinstance(python_dict, dict)

        # Test JSON serialization
        json_str = obj.model_dump_json(by_alias=True)
        assert isinstance(json_str, str)

        # Test round-trip
        reconstructed = obj.__class__.model_validate_json(json_str)
        assert reconstructed == obj

    return _assert_valid_serialization


# ============================================================================
# Isolation between tests
# ============================================================================


@pytest.fixture(autouse=True)
def isolate_datawrapper_token(request, monkeypatch):
    """Stop the real access token from leaking into tests.

    The package reads ``DATAWRAPPER_ACCESS_TOKEN`` in two places:

    * ``os.getenv`` each time a chart or ``get_chart`` needs a client, and
    * once at import time, when ``Datawrapper.__init__`` captures it as the
      default value of its ``access_token`` argument.

    A developer's real token in the shell (or in ``.env``) would silently make
    tests that expect "no token" pass or fail depending on the machine, and
    the import-time copy is not reachable with ``monkeypatch.setenv``. So for
    every test we remove the variable and reset the captured default to
    ``None``. Tests that want a token set it themselves (``env_with_token`` or
    ``monkeypatch.setenv``). Tests marked ``api`` talk to the real service and
    keep the real token.

    Args:
        request: The pytest request, used to read the test's markers.
        monkeypatch: The pytest monkeypatch fixture, which undoes every change
            after the test.
    """
    if request.node.get_closest_marker("api"):
        return
    monkeypatch.delenv("DATAWRAPPER_ACCESS_TOKEN", raising=False)
    # Reset only the token default, the first one, and keep the other defaults.
    monkeypatch.setattr(
        Datawrapper.__init__,
        "__defaults__",
        (None, *Datawrapper.__init__.__defaults__[1:]),
    )


# ============================================================================
# Markers come from the directory
# ============================================================================

# Each test directory under tests/ owns exactly one marker. The marker is added
# automatically, so test files never need to (and must not contradict it).
DIRECTORY_MARKERS = {
    "unit": "unit",
    "integration": "integration",
    "functional": "functional",
    "type_checking": "type_checking",
}
# The markers that name a test layer. A test may carry only the one that
# matches its directory.
LAYER_MARKERS = {"unit", "integration", "functional", "type_checking"}


def pytest_collection_modifyitems(config, items):
    """Apply the directory marker to each test and reject misplaced tests.

    Collection stops with a clear message when a test file is outside the
    directories in ``DIRECTORY_MARKERS``, or when a test carries a layer marker
    that disagrees with its directory. Docstring examples collected with
    ``--doctest-modules`` are not test functions and are left alone.

    Args:
        config: The pytest config, used to find the ``tests`` directory.
        items: The collected test items, changed in place.

    Raises:
        pytest.UsageError: If any test is misplaced or mislabelled.
    """
    tests_dir = config.rootpath / "tests"
    problems = []
    for item in items:
        if not isinstance(item, pytest.Function):
            continue
        try:
            relative = item.path.relative_to(tests_dir)
        except ValueError:
            problems.append(f"{item.nodeid}: is not under tests/")
            continue
        layer = (
            DIRECTORY_MARKERS.get(relative.parts[0])
            if len(relative.parts) > 1
            else None
        )
        if layer is None:
            problems.append(
                f"{item.nodeid}: test files must live in one of "
                f"tests/{{{', '.join(DIRECTORY_MARKERS)}}}/"
            )
            continue
        explicit = {m.name for m in item.iter_markers()} & LAYER_MARKERS
        wrong = explicit - {layer}
        if wrong:
            problems.append(
                f"{item.nodeid}: lives in tests/{relative.parts[0]}/ so it is "
                f"'{layer}', but it is also marked {sorted(wrong)}. "
                "Remove the marker or move the file."
            )
            continue
        item.add_marker(getattr(pytest.mark, layer))
    if problems:
        raise pytest.UsageError(
            "Test layout rules broken (see CONTRIBUTING.md):\n  "
            + "\n  ".join(problems)
        )
