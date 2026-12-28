"""Tests for :meth:`datawrapper.ChoroplethMap.check_regions`.

The replies in ``tests/fixtures/basemaps`` were saved from Datawrapper's base
map service (the list of a map's keys is trimmed to what is read). No test
uses the network: ``responses`` refuses any request without a saved reply.
"""

import json
from collections.abc import Iterator
from pathlib import Path

import pandas as pd
import pytest
import responses

import datawrapper as dw
from datawrapper.__main__ import Datawrapper
from datawrapper.charts.models.regions import RegionKey
from datawrapper.exceptions import FailedRequestError
from tests.utils.roundtrip import build_chart, load_sample

BASEMAPS = "https://api.datawrapper.de/v3/basemaps"
FIXTURES = Path(__file__).parents[1] / "fixtures" / "basemaps"


@pytest.fixture
def service() -> Iterator[responses.RequestsMock]:
    """Stand in for Datawrapper, refusing any request without a saved reply.

    Yields:
        The mock to add replies to.

    Examples:
        >>> def test(service):
        ...     reply(service, "us-states/NAME", "us-states-NAME")
    """
    with responses.RequestsMock() as mock:
        yield mock


def reply(mock: responses.RequestsMock, path: str, fixture: str) -> None:
    """Answer one address with a saved reply.

    Args:
        mock: The stand-in service.
        path: The address after ``/v3/basemaps/``.
        fixture: The name of the saved reply, without ``.json``.

    Returns:
        None.

    Examples:
        >>> reply(mock, "us-states", "us-states")  # doctest: +SKIP
    """
    saved = json.loads((FIXTURES / f"{fixture}.json").read_text())
    mock.get(f"{BASEMAPS}/{path}", json=saved)


def missing(mock: responses.RequestsMock, path: str) -> None:
    """Answer one address with "not found".

    Args:
        mock: The stand-in service.
        path: The address after ``/v3/basemaps/``.

    Returns:
        None.

    Examples:
        >>> missing(mock, "nope")  # doctest: +SKIP
    """
    mock.get(f"{BASEMAPS}/{path}", status=404, json={"error": "Not Found"})


def states(keys: list[str], **settings: object) -> dw.ChoroplethMap:
    """Make a map of US states.

    Args:
        keys: The key of each row.
        **settings: Other settings of the map.

    Returns:
        The map.

    Examples:
        >>> states(["Ohio"]).basemap
        'us-states'
    """
    values: dict[str, object] = {
        "data": pd.DataFrame({"State": keys, "Rate": range(1, len(keys) + 1)}),
        "basemap": "us-states",
        "basemap_key": "NAME",
        "key_column": "State",
        "value_column": "Rate",
    }
    values.update(settings)
    return dw.ChoroplethMap.model_validate(values)


def test_reports_unmatched_empty_and_repeated_keys(service):
    """Capitals and extra spaces are ignored; real mistakes are listed."""
    reply(service, "us-states/NAME", "us-states-NAME")
    keys = ["  oHIO ", "new   york", "Narnia", "Texas", "TEXAS"]

    report = states(keys).check_regions()

    assert report.unmatched_rows == ["Narnia"]
    assert report.repeated_keys == ["Texas"]
    assert len(report.empty_regions) == 51 - 3
    assert "Ohio" not in report.empty_regions
    assert (report.basemap_key, report.unknown_key, report.cannot_check) == (
        "NAME",
        None,
        None,
    )
    # Only the one key of the one base map was asked for.
    assert [call.request.url for call in service.calls] == [
        f"{BASEMAPS}/us-states/NAME"
    ]


@pytest.mark.parametrize("value", [None, "", "-", "null"])
def test_a_region_with_a_blank_value_has_no_data(service, value):
    """The last row of a region decides whether it has data."""
    reply(service, "us-states/NAME", "us-states-NAME")
    chart = states(
        ["Ohio", "Ohio"],
        data=[{"State": "Ohio", "Rate": "3"}, {"State": "Ohio", "Rate": value}],
    )

    assert "Ohio" in chart.check_regions().empty_regions


def test_rows_without_a_key_are_left_out(service):
    """A blank key is not a mismatch or a repeat."""
    reply(service, "us-states/NAME", "us-states-NAME")

    report = states(["", " ", "Ohio"]).check_regions()

    assert (report.unmatched_rows, report.repeated_keys) == ([], [])


@pytest.mark.parametrize("keys", [["16075", "016069"], [16075, 16069]])
def test_number_keys_are_compared_as_numbers(service, keys):
    """A leading zero makes no difference on a map with number keys."""
    reply(service, "germany-thuringa-kreise-2020/ags_num", "thuringia-ags_num")
    chart = states(keys, basemap="germany-thuringa-kreise-2020", basemap_key="ags_num")

    report = chart.check_regions()

    assert report.unmatched_rows == []
    assert len(report.empty_regions) == 23 - 2
    assert "16075" not in report.empty_regions


def test_number_keys_repeat_with_and_without_leading_zeros(service):
    """``016075`` and ``16075`` are one region; text is not a number."""
    reply(service, "germany-thuringa-kreise-2020/ags_num", "thuringia-ags_num")
    chart = states(
        ["16075", "016075", "Gotha"],
        basemap="germany-thuringa-kreise-2020",
        basemap_key="ags_num",
    )

    report = chart.check_regions()

    assert report.repeated_keys == ["16075"]
    assert report.unmatched_rows == ["Gotha"]


@pytest.mark.parametrize(
    ("column_type", "unmatched"), [("text", ["0001"]), ("auto", [])]
)
def test_a_key_column_read_as_numbers_loses_leading_zeros(
    service, column_type, unmatched
):
    """Text keeps the zeros; otherwise Datawrapper reads a number."""
    service.get(f"{BASEMAPS}/x/code", json={"value": "code", "values": ["1", "2"]})
    chart = states(
        ["0001"],
        basemap="x",
        basemap_key="code",
        transformations={"column-format": {"State": {"type": column_type}}},
    )

    assert chart.check_regions().unmatched_rows == unmatched


def test_text_keys_ignore_dashes_and_soft_hyphens():
    """Every kind of dash and space is read as one, as Datawrapper does."""
    key = RegionKey(value="NAME")

    assert key.match("Baden\u2013W\u00fcrt\u00adtemberg\u00a0 ") == (
        "baden-w\u00fcrttemberg"
    )


def test_an_unknown_key_name_falls_back_to_the_first(service):
    """Datawrapper uses the map's first key, so the check does too."""
    missing(service, "us-states/postal")
    reply(service, "us-states", "us-states")
    reply(service, "us-states/NAME", "us-states-NAME")

    report = states(["Ohio", "OH"], basemap_key="postal").check_regions()

    assert report.unknown_key == "postal"
    assert report.available_keys == ["NAME", "id", "NAME_ABBR"]
    assert report.basemap_key == "NAME"
    assert report.unmatched_rows == ["OH"]


def test_without_a_key_name_the_first_key_is_used(service):
    """A map with no ``basemap_key`` is compared with the map's first key."""
    reply(service, "us-states", "us-states")
    reply(service, "us-states/NAME", "us-states-NAME")

    report = states(["Ohio"], basemap_key=None).check_regions()

    assert (report.basemap_key, report.unknown_key) == ("NAME", None)
    assert report.unmatched_rows == []


def test_an_empty_list_of_keys_cannot_be_checked(service):
    """US counties have no list, so no row is called unmatched."""
    reply(service, "us-counties-2018/GEOID", "us-counties-GEOID")
    chart = states(["01001", "1001"], basemap="us-counties-2018", basemap_key="GEOID")

    report = chart.check_regions()

    assert report.cannot_check is not None
    assert "no region keys" in report.cannot_check
    assert (report.unmatched_rows, report.empty_regions) == ([], [])


def test_an_uploaded_base_map_cannot_be_checked(service):
    """An uploaded base map is reported without any request."""
    report = states(["a", "A"], basemap="custom_upload").check_regions()

    assert report.cannot_check is not None
    assert "uploaded" in report.cannot_check
    assert report.repeated_keys == ["a"]
    assert len(service.calls) == 0


def test_an_unknown_base_map_cannot_be_checked(service):
    """A base map name Datawrapper lacks is reported, not raised."""
    missing(service, "us-state/NAME")
    missing(service, "us-state")

    report = states(["Ohio"], basemap="us-state").check_regions()

    assert report.cannot_check == "Datawrapper has no base map named 'us-state'"


def test_another_error_is_raised(service):
    """A server error is not turned into a report."""
    service.get(f"{BASEMAPS}/us-states/NAME", status=500)

    with pytest.raises(FailedRequestError):
        states(["Ohio"]).check_regions()


def test_a_token_is_sent_when_there_is_one(service):
    """A team's own base map may need the token."""
    reply(service, "us-states/NAME", "us-states-NAME")

    states(["Ohio"]).check_regions(access_token="abc")

    assert service.calls[0].request.headers["Authorization"] == "Bearer abc"


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"basemap": None}, "Set basemap"),
        ({"key_column": None}, "Set key_column"),
        ({"key_column": "Nope"}, "not a column"),
    ],
)
def test_missing_settings_raise(service, settings, message):
    """Without a base map and a key column there is nothing to compare."""
    with pytest.raises(ValueError, match=message):
        states(["Ohio"], **settings).check_regions()


def test_building_and_saving_never_ask_for_the_base_map(service):
    """Only ``check_regions()`` uses the network."""
    states(["Narnia"]).serialize_model()

    assert len(service.calls) == 0


@pytest.mark.parametrize(
    ("sample", "path", "fixture", "empty"),
    [
        ("unemployment", "us-states/NAME", "us-states-NAME", []),
        (
            "voter-turnout",
            "europe/ADMIN",
            "europe-ADMIN",
            [
                "Aland",
                "Andorra",
                "Faroe Islands",
                "Guernsey",
                "Gibraltar",
                "Isle of Man",
                "Jersey",
                "Monaco",
                "Vatican",
            ],
        ),
    ],
)
def test_published_maps_match_their_base_maps(service, sample, path, fixture, empty):
    """Real maps, with editor corrections to their column names, check cleanly."""
    reply(service, path, fixture)
    response, text = load_sample("choropleth", sample)
    chart = build_chart(dw.ChoroplethMap, response, text)
    assert isinstance(chart, dw.ChoroplethMap)

    report = chart.check_regions()

    assert (report.unmatched_rows, report.repeated_keys) == ([], [])
    assert report.empty_regions == empty


def test_a_correction_changes_the_key_that_is_checked(service):
    """A corrected key matches; a correction of another value is not applied."""
    reply(service, "us-states/NAME", "us-states-NAME")
    chart = states(
        ["Ohioo", "Iowaa"],
        transformations={
            "changes": [
                {"row": 1, "column": 0, "value": "Ohio", "previous": "Ohioo"},
                {"row": 2, "column": 0, "value": "Iowa", "previous": "other"},
            ]
        },
    )

    assert chart.check_regions().unmatched_rows == ["Iowaa"]


def test_a_renamed_key_column_is_found_by_its_new_name(service):
    """A correction to row 0 renames a column."""
    reply(service, "us-states/NAME", "us-states-NAME")
    chart = states(
        ["Ohio"],
        key_column="Place",
        transformations={"changes": [{"row": 0, "column": 0, "value": "Place"}]},
    )

    assert chart.check_regions().unmatched_rows == []


def test_number_keys_of_zero_and_codes_that_are_not_numbers(service):
    """Zero matches, and a letter code on a number map matches no row."""
    service.get(
        f"{BASEMAPS}/x/code",
        json={"value": "code", "alphanum": False, "values": ["0", "AL"]},
    )

    report = states(["00", "AL"], basemap="x", basemap_key="code").check_regions()

    assert report.unmatched_rows == ["AL"]
    assert report.empty_regions == ["AL"]


def test_a_correction_datawrapper_ignores_is_not_applied(service):
    """An ignored correction leaves the cell as it was."""
    reply(service, "us-states/NAME", "us-states-NAME")
    chart = states(
        ["Ohioo"],
        transformations={
            "changes": [{"row": 1, "column": 0, "value": "Ohio", "ignored": True}]
        },
    )

    assert chart.check_regions().unmatched_rows == ["Ohioo"]


def test_a_loaded_map_asks_with_the_token_it_was_loaded_with(service):
    """A team's own base map needs the same token as the map that uses it."""
    reply(service, "us-states/NAME", "us-states-NAME")
    chart = states(["Ohio"])
    chart._client = Datawrapper(access_token="team")

    chart.check_regions()

    assert service.calls[0].request.headers["Authorization"] == "Bearer team"


def test_repeats_on_a_number_map_without_a_list_are_compared_as_numbers(service):
    """``01001`` and ``1001`` are one county, list or no list."""
    reply(service, "us-counties-2018/GEOID", "us-counties-GEOID")
    chart = states(["01001", "1001"], basemap="us-counties-2018", basemap_key="GEOID")

    assert chart.check_regions().repeated_keys == ["01001"]
