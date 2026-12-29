"""Real settings of BaseChart are accepted without a warning.

Misspelled ones are covered in ``test_known_settings.py``.
"""

import warnings

import pandas as pd

from datawrapper.charts.base import BaseChart


class TestBaseChartKnownFields:
    """BaseChart takes its own fields, by either name."""

    def test_valid_field_no_warning(self):
        """Valid field names should not trigger warnings."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Turn warnings into errors
            # Should not raise any warnings
            chart = BaseChart(
                chart_type="d3-lines",
                title="Test Chart",
                source_name="Test Source",
            )
            assert chart.title == "Test Chart"
            assert chart.source_name == "Test Source"

    def test_valid_alias_no_warning(self):
        """Valid field aliases should not trigger warnings."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Turn warnings into errors
            # Should not raise any warnings when using aliases
            chart = BaseChart(
                **{
                    "chart-type": "d3-lines",
                    "source-name": "Test Source",
                    "aria-description": "Test description",
                }
            )
            assert chart.source_name == "Test Source"
            assert chart.aria_description == "Test description"

    def test_private_attributes_no_warning(self):
        """Private attributes (starting with _) should not trigger warnings."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Turn warnings into errors
            # Should not raise any warnings for private attributes
            chart = BaseChart(
                chart_type="d3-lines",
                title="Test Chart",
                _private_attr="This is private",
            )
            assert chart.title == "Test Chart"

    def test_data_field_no_warning(self):
        """The data field should not trigger warnings."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Turn warnings into errors
            df = pd.DataFrame({"x": [1, 2, 3], "y": [4, 5, 6]})
            chart = BaseChart(
                chart_type="d3-lines",
                title="Test Chart",
                data=df,
            )
            assert isinstance(chart.data, pd.DataFrame)
            assert not chart.data.empty

    def test_transformations_field_no_warning(self):
        """The transformations field should not trigger warnings."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Turn warnings into errors
            chart = BaseChart(
                chart_type="d3-lines",
                title="Test Chart",
                transformations={"transpose": False},
            )
            assert chart.title == "Test Chart"

    def test_chart_id_excluded_field_no_warning(self):
        """The chart_id field (marked as exclude=True) should not trigger warnings."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # Turn warnings into errors
            chart = BaseChart(
                chart_type="d3-lines",
                title="Test Chart",
                chart_id="test123",
            )
            assert chart.chart_id == "test123"


class TestTransformationsUnknownKeys:
    """Known data settings, and everything Datawrapper sends, are accepted."""

    def test_known_keys_do_not_warn(self):
        """Both the aliases and the Python names are known keys."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            BaseChart(
                chart_type="d3-lines",
                transformations={"transpose": True, "upload-method": "copy"},
            )
            BaseChart(chart_type="d3-lines", transformations={"upload_method": "copy"})

    def test_reading_a_chart_does_not_warn(self):
        """Datawrapper sends many other keys in the data section; reading is silent."""
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            chart = BaseChart.deserialize_model(
                {
                    "type": "d3-lines",
                    "title": "t",
                    "metadata": {
                        "data": {"transpose": True, "somethingNew": 1, "other": "x"}
                    },
                }
            )
            BaseChart(**chart)
