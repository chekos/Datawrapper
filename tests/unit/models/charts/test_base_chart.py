import pytest

import datawrapper
from tests.utils import assert_examples_round_trip


def test_annotate():
    assert_examples_round_trip(datawrapper.Annotate)


def test_column_format():
    assert_examples_round_trip(datawrapper.ColumnFormat)

    # Expect an error when no column is provided
    with pytest.raises(ValueError):
        datawrapper.ColumnFormat.model_validate({})

    # Expect an error when the column is empty
    with pytest.raises(ValueError):
        datawrapper.ColumnFormat.model_validate({"column": ""})

    # Expect an error when the column is None
    with pytest.raises(ValueError):
        datawrapper.ColumnFormat.model_validate({"column": None})

    # Expect an error when the column is not a string
    with pytest.raises(ValueError):
        datawrapper.ColumnFormat.model_validate({"column": 123})

    # Expect an error when the type is not one of the allowed values
    with pytest.raises(ValueError):
        datawrapper.ColumnFormat.model_validate({"column": "sales", "type": "invalid"})


def test_transform():
    assert_examples_round_trip(datawrapper.Transform)

    # Expect an error when upload_method isn't in the literal
    with pytest.raises(ValueError):
        datawrapper.Transform(upload_method="foobar").model_validate()

    # Expect an error if you passed a malformed column_format
    with pytest.raises(ValueError):
        datawrapper.Transform(column_format={"foo": "bar"}).model_validate()


def test_describe():
    assert_examples_round_trip(datawrapper.Describe)


def test_base_chart():
    assert_examples_round_trip(datawrapper.BaseChart)

    # Expect an error when base chart types are provided
    with pytest.raises(ValueError):
        datawrapper.BaseChart.model_validate({})

    with pytest.raises(ValueError):
        datawrapper.BaseChart.model_validate({"chart_type": ""})

    with pytest.raises(ValueError):
        datawrapper.BaseChart.model_validate({"chart_type": None})

    with pytest.raises(ValueError):
        datawrapper.BaseChart.model_validate({"chart_type": 123})

    chart = datawrapper.BaseChart.model_validate({"chart_type": "d3-maps-choropleth"})
    assert chart.chart_type == "d3-maps-choropleth"
