"""Unit tests for ColumnFormat model."""

from typing import ClassVar

import pytest
from pydantic import ValidationError

import datawrapper
from tests.utils import assert_examples_round_trip


class TestColumnFormat:
    """Test ColumnFormat model validation and serialization."""

    def test_column_format_basic_validation(self):
        """Test basic ColumnFormat validation."""
        assert_examples_round_trip(datawrapper.ColumnFormat)

    def test_column_format_defaults(self):
        """Test ColumnFormat default values."""
        col_format = datawrapper.ColumnFormat(column="sales")

        # Check defaults
        assert col_format.column == "sales"
        assert col_format.type == "auto"
        assert col_format.ignore is False
        assert col_format.number_prepend == ""
        assert col_format.number_append == ""

    def test_column_format_with_valid_data(self):
        """Test ColumnFormat with valid data."""
        col_format = datawrapper.ColumnFormat(
            column="revenue",
            type="number",
            ignore=True,
            **{"number-prepend": "$"},  # Use alias
            **{"number-append": "M"},  # Use alias
        )

        assert col_format.column == "revenue"
        assert col_format.type == "number"
        assert col_format.ignore is True
        assert col_format.number_prepend == "$"
        assert col_format.number_append == "M"

    def test_column_format_all_types(self):
        """Test ColumnFormat with all valid types."""
        valid_types = ["auto", "text", "number", "date"]

        for col_type in valid_types:
            col_format = datawrapper.ColumnFormat(column="test", type=col_type)
            assert col_format.type == col_type

    def test_column_format_invalid_type(self):
        """Test ColumnFormat with invalid type."""
        with pytest.raises(ValidationError) as exc_info:
            datawrapper.ColumnFormat(column="sales", type="invalid")

        assert "type" in str(exc_info.value)

    def test_column_format_empty_column_string(self):
        """Test ColumnFormat with empty column string."""
        with pytest.raises(ValidationError):
            datawrapper.ColumnFormat(column="")

    def test_column_format_required_column(self):
        """Test ColumnFormat requires column."""
        with pytest.raises(ValidationError):
            datawrapper.ColumnFormat()

    def test_column_format_serialization(self):
        """Test ColumnFormat serialization."""
        col_format = datawrapper.ColumnFormat(
            column="sales",
            type="number",
            ignore=False,
            **{"number-prepend": "$"},
            **{"number-append": "K"},
        )

        # Test model_dump
        data = col_format.model_dump(by_alias=True)
        assert isinstance(data, dict)

        # Test JSON serialization
        json_str = col_format.model_dump_json(by_alias=True)
        assert isinstance(json_str, str)

        # Test round-trip
        reconstructed = datawrapper.ColumnFormat.model_validate_json(json_str)
        assert reconstructed == col_format

    def test_column_format_field_aliases(self):
        """Test ColumnFormat field aliases work correctly."""
        # Create with alias field names
        col_format = datawrapper.ColumnFormat(
            column="sales", **{"number-prepend": "$"}, **{"number-append": "M"}
        )

        # Serialize with aliases
        data = col_format.model_dump(by_alias=True)

        # Should contain API field names (aliases)
        assert "number-prepend" in data
        assert "number-append" in data
        assert data["number-prepend"] == "$"
        assert data["number-append"] == "M"

    def test_column_format_validation_edge_cases(self):
        """Test ColumnFormat validation edge cases."""
        # Test with whitespace-only strings for column (allowed by min_length=1)
        col_format = datawrapper.ColumnFormat(column="   ")
        assert col_format.column == "   "

        # Test with numeric values for column (should fail)
        with pytest.raises(ValidationError):
            datawrapper.ColumnFormat(column=123)

        # Test with boolean values for column (should fail)
        with pytest.raises(ValidationError):
            datawrapper.ColumnFormat(column=True)

    def test_column_format_boolean_ignore(self):
        """Test ColumnFormat ignore field validation."""
        # Valid boolean values should work
        col_format = datawrapper.ColumnFormat(column="sales", ignore=True)
        assert col_format.ignore is True

        col_format = datawrapper.ColumnFormat(column="sales", ignore=False)
        assert col_format.ignore is False

        # String values should fail
        with pytest.raises(ValidationError):
            datawrapper.ColumnFormat(column="sales", ignore="true")

    def test_column_format_prepend_append_strings(self):
        """Test ColumnFormat prepend and append string fields."""
        col_format = datawrapper.ColumnFormat(
            column="sales",
            **{"number-prepend": "USD "},
            **{"number-append": " million"},
        )

        assert col_format.number_prepend == "USD "
        assert col_format.number_append == " million"

        # Empty strings should work
        col_format = datawrapper.ColumnFormat(
            column="sales", **{"number-prepend": ""}, **{"number-append": ""}
        )

        assert col_format.number_prepend == ""
        assert col_format.number_append == ""


class TestEmptyListColumnFormat:
    """Datawrapper sometimes saves a column with no format as an empty list."""

    SAVED: ClassVar[dict[str, object]] = {"code": {"type": "text"}, "country": []}

    def test_empty_list_means_no_format(self):
        """An empty list reads the same as an empty dictionary."""
        formats = datawrapper.ColumnFormatList.model_validate(self.SAVED)

        assert [(f.column, f.type) for f in formats] == [
            ("code", "text"),
            ("country", "auto"),
        ]
        assert formats.model_dump() == {"code": {"type": "text"}, "country": {}}

    @pytest.mark.parametrize("value", [["text"], "text", None, 1])
    def test_other_non_dictionaries_are_still_refused(self, value):
        """Only an empty list is accepted in place of a dictionary."""
        with pytest.raises(ValidationError, match="for column 'country'"):
            datawrapper.ColumnFormatList.model_validate({"country": value})

    @pytest.mark.parametrize(
        ("chart_class", "chart_type"),
        [
            (datawrapper.BaseChart, "d3-maps-choropleth"),
            (datawrapper.LineChart, "d3-lines"),
        ],
    )
    def test_chart_loads_and_saves(self, chart_class, chart_type):
        """A chart holding an empty list loads, and saves its other formats."""
        response = {
            "type": chart_type,
            "title": "Internet use",
            "metadata": {"data": {"column-format": self.SAVED}},
        }

        chart = chart_class(**chart_class.deserialize_model(response))

        saved = chart.serialize_model()["metadata"]["data"]["column-format"]
        assert saved == {"code": {"type": "text"}, "country": {}}

    def test_format_for_a_blank_column_name_is_left_out_when_loading(self):
        """Datawrapper ignores a format saved under a blank name, so we skip it."""
        saved = {"": {"type": "text"}, "2017": {"type": "number"}, "Units": []}
        response = {
            "type": "d3-maps-choropleth",
            "title": "Unemployment",
            "metadata": {"data": {"column-format": saved}},
        }

        chart = datawrapper.BaseChart(
            **datawrapper.BaseChart.deserialize_model(response)
        )

        written = chart.serialize_model()["metadata"]["data"]["column-format"]
        assert written == {"2017": {"type": "number"}, "Units": {}}
        assert "" in saved, "the reply passed in must not be changed"

    def test_blank_column_name_from_a_user_is_still_refused(self):
        """A blank name typed by a person is a mistake worth reporting."""
        with pytest.raises(ValidationError, match="at least 1 character"):
            datawrapper.BaseChart(
                chart_type="d3-lines",
                title="T",
                transformations={"column-format": {"": {"type": "text"}}},
            )
