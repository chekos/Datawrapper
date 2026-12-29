"""Tests for custom base maps and the outline of a locator map's inset."""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

import datawrapper as dw
from datawrapper.__main__ import Datawrapper
from datawrapper.exceptions import FailedRequestError

CHARTS = "https://api.datawrapper.de/v3/charts"

#: A square that runs counterclockwise, as GeoJSON says it should
COUNTERCLOCKWISE = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
#: The same square, the way Datawrapper needs it
CLOCKWISE = COUNTERCLOCKWISE[::-1]
#: A hole inside it, clockwise
HOLE = [[2, 2], [2, 4], [4, 4], [4, 2], [2, 2]]


def geojson(*rings: list, **properties: object) -> dict:
    """Build a FeatureCollection with one polygon.

    Args:
        *rings: The rings, the outer one first.
        **properties: The feature's properties.

    Returns:
        The GeoJSON.

    Examples:
        >>> geojson(COUNTERCLOCKWISE)["type"]
        'FeatureCollection'
    """
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": properties,
                "geometry": {"type": "Polygon", "coordinates": list(rings)},
            }
        ],
    }


def client_mock() -> Mock:
    """Build a client that answers like Datawrapper.

    Returns:
        The mock.

    Examples:
        >>> client_mock()._CHARTS_URL
        'https://api.datawrapper.de/v3/charts'
    """
    client = Mock(spec=Datawrapper)
    client._CHARTS_URL = CHARTS
    client._access_token = "test-token"
    client.create_chart.return_value = {"id": "abc12"}
    client.put.return_value = True
    return client


def failure() -> FailedRequestError:
    """Build the error of a refused request.

    Returns:
        The error.

    Examples:
        >>> failure().status_code
        500
    """
    return FailedRequestError(Mock(status_code=500, content=b"nope"))


def test_geojson_becomes_topojson_with_rings_turned_around() -> None:
    """Outer rings become clockwise, holes counterclockwise, properties stay."""
    shapes = dw.CustomBasemap(geojson(COUNTERCLOCKWISE, HOLE, name="A"))

    assert json.loads(shapes.to_bytes()) == {
        "type": "Topology",
        "objects": {
            "regions": {
                "type": "GeometryCollection",
                "geometries": [
                    {
                        "type": "Polygon",
                        "arcs": [[0], [1]],
                        "properties": {"name": "A"},
                    }
                ],
            }
        },
        "arcs": [CLOCKWISE, HOLE[::-1]],
    }


def test_rings_that_already_run_the_right_way_are_kept() -> None:
    """A clockwise outer ring is not turned around."""
    shapes = dw.CustomBasemap(geojson(CLOCKWISE, HOLE[::-1]))

    assert shapes.topology["arcs"] == [CLOCKWISE, HOLE[::-1]]


@pytest.mark.parametrize("transform", [False, True])
def test_topojson_rings_are_turned_by_listing_arcs_backwards(transform: bool) -> None:
    """The arcs stay as they are; the ring lists them reversed."""
    if transform:
        # Steps of 10 degrees: up the left side then along; the rest of the way.
        arcs = [[[0, 0], [1, 0], [0, 1]], [[1, 1], [-1, 0], [0, -1]]]
    else:
        arcs = [[[0, 0], [10, 0], [10, 10]], [[10, 10], [0, 10], [0, 0]]]
    topology = {
        "type": "Topology",
        "objects": {
            "borders": {"type": "LineString", "arcs": [0]},
            "districts": {
                "type": "GeometryCollection",
                "geometries": [
                    {"type": "Polygon", "arcs": [[0, 1]], "properties": {"id": 1}}
                ],
            },
        },
        "arcs": arcs,
    }
    if transform:
        topology["transform"] = {"scale": [10, 10], "translate": [0, 0]}

    shapes = dw.CustomBasemap(topology)

    assert shapes.layer == "districts"
    geometry = shapes.topology["objects"]["districts"]["geometries"][0]
    assert geometry["arcs"] == [[-2, -1]]
    assert shapes.topology["arcs"] == arcs
    assert shapes.polygons() == [[CLOCKWISE]]


def test_a_ring_across_180_degrees_is_followed_across() -> None:
    """A shape on both sides of the date line is not taken for the whole world."""
    ring = [[179, 0], [-179, 0], [-179, 1], [179, 1], [179, 0]]

    shapes = dw.CustomBasemap(geojson(ring))

    assert shapes.topology["arcs"] == [ring[::-1]]


def test_reads_a_file(tmp_path: Path) -> None:
    """A path is read as JSON."""
    path = tmp_path / "shapes.geojson"
    path.write_text(json.dumps(geojson(COUNTERCLOCKWISE, code="x")), encoding="utf-8")

    shapes = dw.CustomBasemap(path)

    assert shapes.values("code") == ["x"]
    assert shapes.bounds() == (0, 0, 10, 10)


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ({"type": "FeatureCollection", "features": []}, "no shapes"),
        ({"type": "Point", "coordinates": [0, 0]}, "not 'Point'"),
        (geojson([[500000, 0], [500001, 0], [500001, 1]]), "longitude and latitude"),
        (geojson([[0, 0], [1, 1]]), "three points"),
        ({"type": "Topology", "objects": {}, "arcs": []}, "no polygons"),
        (
            {
                "type": "Topology",
                "objects": {"a": {"type": "Polygon", "arcs": [[5]]}},
                "arcs": [],
            },
            "broken",
        ),
    ],
)
def test_shapes_that_cannot_be_drawn_are_refused(source: dict, message: str) -> None:
    """Each problem has its own message."""
    with pytest.raises(ValueError, match=message):
        dw.CustomBasemap(source)


def test_a_large_file_warns() -> None:
    """Over 2 MB is allowed, with a warning."""
    with pytest.warns(UserWarning, match="2 MB"):
        dw.CustomBasemap(geojson(COUNTERCLOCKWISE, note="x" * 2_100_000))


@pytest.mark.parametrize("chart_class", [dw.ChoroplethMap, dw.SymbolMap])
def test_a_custom_basemap_sets_what_datawrapper_needs(chart_class: type) -> None:
    """The settings name the upload, the key, the projection and the layer."""
    chart = chart_class(custom_basemap=geojson(COUNTERCLOCKWISE, name="A"))

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert visualize["basemap"] == "custom_upload"
    assert visualize["map-key-attr"] == "name"
    assert visualize["basemapProjection"] == "geoMercator"
    assert visualize["basemapRegions"] == "regions"


def test_a_projection_you_choose_is_kept() -> None:
    """The default does not replace your own."""
    chart = dw.ChoroplethMap(
        custom_basemap=geojson(COUNTERCLOCKWISE, name="A"),
        basemap_projection="geoAzimuthalEqualArea",
    )

    visualize = chart.serialize_model()["metadata"]["visualize"]

    assert visualize["basemapProjection"] == "geoAzimuthalEqualArea"


def test_assigning_a_custom_basemap_replaces_the_built_in_one() -> None:
    """A map that had another base map now draws yours."""
    chart = dw.ChoroplethMap(basemap="us-states")

    chart.custom_basemap = dw.CustomBasemap(geojson(COUNTERCLOCKWISE, name="A"))

    assert chart.basemap == "custom_upload"


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"basemap": "us-states", "basemap_key": "name"}, "custom_upload"),
        ({"basemap_key": "NAME"}, "'NAME' is not a property.*'name', 'code'"),
        ({}, "Set basemap_key.*'name', 'code'"),
    ],
)
def test_settings_that_would_not_draw_are_refused(options: dict, message: str) -> None:
    """A wrong key or a second base map raises before anything is sent."""
    chart = dw.ChoroplethMap(
        custom_basemap=geojson(COUNTERCLOCKWISE, name="A", code="1"), **options
    )

    with pytest.raises(ValueError, match=message):
        chart.serialize_model()


def test_check_regions_uses_your_shapes_without_a_request() -> None:
    """The rows are compared with the file's values."""
    chart = dw.ChoroplethMap(
        custom_basemap=geojson(COUNTERCLOCKWISE, name="Alpha"),
        key_column="area",
        value_column="n",
        data=[{"area": " alpha ", "n": 1}, {"area": "Beta", "n": 2}],
    )

    report = chart.check_regions()

    assert report.basemap_key == "name"
    assert report.unmatched_rows == ["Beta"]
    assert report.empty_regions == []
    assert report.cannot_check is None


def upload_calls(client: Mock) -> list[tuple]:
    """Give the URL, body and headers of each upload.

    Args:
        client: The mocked client.

    Returns:
        One tuple for each PUT.

    Examples:
        >>> upload_calls(client_mock())
        []
    """
    return [
        (
            call.args[0],
            call.kwargs["data"],
            call.kwargs["extra_headers"],
            call.kwargs["dump_data"],
        )
        for call in client.put.call_args_list
    ]


def test_create_uploads_once_and_update_only_a_new_map() -> None:
    """The file goes to the chart's own address, and again only when it changes."""
    client = client_mock()
    chart = dw.ChoroplethMap(custom_basemap=geojson(COUNTERCLOCKWISE, name="A"))
    chart._client = client

    chart.create()
    chart.title = "New title"
    chart.update()

    expected = (
        f"{CHARTS}/abc12/assets/abc12.map.json",
        chart.custom_basemap.to_bytes(),
        {"content-type": "application/json"},
        False,
    )
    assert upload_calls(client) == [expected]

    chart.custom_basemap = geojson(HOLE, name="B")
    chart.update()

    assert upload_calls(client)[1][1] == chart.custom_basemap.to_bytes()


def test_a_failed_upload_is_tried_again() -> None:
    """The error says what happened, and the next save uploads."""
    client = client_mock()
    client.put.side_effect = [failure(), True]
    chart = dw.SymbolMap(custom_basemap=geojson(COUNTERCLOCKWISE, name="A"))
    chart._client = client

    with pytest.raises(FailedRequestError) as raised:
        chart.create()

    assert chart.chart_id == "abc12"
    assert "Call update() to try the upload again" in raised.value.__notes__[0]
    chart.update()
    chart.update()
    assert client.put.call_count == 2


def test_a_loaded_map_leaves_its_file_alone() -> None:
    """Nothing is downloaded or uploaded for a map read from Datawrapper."""
    client = client_mock()
    response = {
        "type": "d3-maps-choropleth",
        "title": "Loaded",
        "metadata": {
            "visualize": {"basemap": "custom_upload", "map-key-attr": "name"},
        },
    }
    chart = dw.ChoroplethMap(**dw.ChoroplethMap.deserialize_model(response))
    chart.chart_id = "abc12"
    chart._client = client

    chart.update()

    assert chart.custom_basemap is None
    assert chart.basemap_key == "name"
    client.put.assert_not_called()
    client.get.assert_not_called()


def test_an_outline_sets_the_inset_and_bounds() -> None:
    """The kind, the switch and the rectangle are worked out."""
    inset = dw.LocatorInset(outline=geojson(COUNTERCLOCKWISE, name="Square"))

    section: dict = {}
    inset.write(section)

    assert section["opt"] == "boundary"
    assert section["enabled"] is True
    assert section["bounds"]["bbox2"] == [0, 0, 10, 10]
    assert section["bounds"]["name"] == "Square"
    assert json.loads(section["bounds"]["bbox"]) == {
        "type": "Polygon",
        "coordinates": [[[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]]],
    }


def test_an_outline_is_not_for_a_globe() -> None:
    """A kind that cannot draw it is refused."""
    with pytest.raises(ValueError, match="boundary"):
        dw.LocatorInset(kind="globe", outline=geojson(COUNTERCLOCKWISE))


def test_a_locator_map_uploads_its_outline_once() -> None:
    """The outline is one merged shape named geom, sent after create()."""
    client = client_mock()
    shapes = {
        "type": "MultiPolygon",
        "coordinates": [[COUNTERCLOCKWISE, HOLE], [COUNTERCLOCKWISE]],
    }
    chart = dw.LocatorMap(inset=dw.LocatorInset(outline=shapes))
    chart._client = client

    chart.create()
    chart.update()

    [(url, body, headers, dump)] = upload_calls(client)
    assert url == f"{CHARTS}/abc12/assets/abc12.minimap.json"
    assert headers == {"content-type": "application/json"}
    assert dump is False
    assert json.loads(body) == {
        "type": "Topology",
        "objects": {
            "geom": {
                "type": "GeometryCollection",
                "geometries": [{"type": "MultiPolygon", "arcs": [[[0], [1]], [[2]]]}],
            }
        },
        "arcs": [CLOCKWISE, HOLE[::-1], CLOCKWISE],
    }


def test_a_failed_outline_upload_is_tried_again() -> None:
    """update() sends the outline after create() could not."""
    client = client_mock()
    client.put.side_effect = [failure(), True, True]
    chart = dw.LocatorMap(inset=dw.LocatorInset(outline=geojson(COUNTERCLOCKWISE)))
    chart._client = client

    with pytest.raises(FailedRequestError):
        chart.create()
    chart.update()

    urls = [call[0] for call in upload_calls(client)]
    assert urls == [f"{CHARTS}/abc12/assets/abc12.minimap.json"] * 2
