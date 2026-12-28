"""How check_points() reads the cells Datawrapper would not draw."""

from datawrapper import SymbolMap
from datawrapper.charts.models.transforms import Transform


def point_map(sizes: list[str], **settings: object) -> SymbolMap:
    """Build a map with one point for each size."""
    data = [{"lat": "59,9", "lon": "10,7", "size": size} for size in sizes]
    return SymbolMap(
        data=data,
        latitude_column="lat",
        longitude_column="lon",
        size_column="size",
        **settings,
    )


def test_cells_that_are_not_numbers_above_zero_are_listed() -> None:
    """Seen in test drawings: each of these rows is left out."""
    report = point_map(["10", "0%", "$0", "n/a", "50%", "-5"]).check_points()

    assert report.hidden_sizes == [2, 3, 4, 6]
    assert report.unreadable_coordinates == []
    assert report.impossible_coordinates == []


def test_arrows_hide_everything_but_negative_numbers() -> None:
    """The drawing code keeps only numbers below zero for arrows."""
    report = point_map(["-5", "0", "n/a", ""], symbol_shape="arrow").check_points()

    assert report.hidden_sizes == [2, 3, 4]


def test_a_column_with_no_numbers_is_reported_not_flagged() -> None:
    """Datawrapper reads it as text and draws every row."""
    report = point_map(["$100", "$0"]).check_points()

    assert report.hidden_sizes == []
    assert report.cannot_check_sizes


def test_a_column_set_to_text_is_not_checked() -> None:
    """Sizes are not read from a text column."""
    transforms = Transform(column_format=[{"column": "size", "type": "text"}])
    chart = point_map(["0"], transformations=transforms.model_dump(by_alias=True))

    report = chart.check_points()

    assert report.hidden_sizes == []
    assert report.cannot_check_sizes


def test_a_column_set_to_numbers_keeps_its_unreadable_sizes() -> None:
    """Datawrapper cannot take a declared number column for text."""
    chart = SymbolMap(
        data=[{"lat": 59.9, "lon": 10.7, "size": "n/a"}],
        latitude_column="lat",
        longitude_column="lon",
        size_column="size",
        transformations={"column-format": [{"column": "size", "type": "number"}]},
    )

    report = chart.check_points()

    assert report.hidden_sizes == [1]
    assert report.cannot_check_sizes is None
