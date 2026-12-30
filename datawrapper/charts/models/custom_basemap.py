"""Draw shapes of your own: an uploaded base map or a locator map's outline.

:class:`CustomBasemap` reads GeoJSON or TopoJSON and turns it into what
Datawrapper takes. :class:`ShapeUpload` sends the file to a chart, once.
"""

import json
import math
import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import NotRequired, TypedDict, cast

from pydantic import BaseModel, ConfigDict, Field

from datawrapper.__main__ import Datawrapper

from .settings import JsonObject, JsonValue

#: The largest file Datawrapper's editor accepts, in bytes
EDITOR_LIMIT = 2 * 1024 * 1024

#: The kinds of GeoJSON and TopoJSON shapes that can be drawn
_POLYGONS = ("Polygon", "MultiPolygon")

#: A step or width in longitude this close to 360 is a full turn, not a crossing
_FULL_TURN = 359.999

#: File types that are maps but cannot be read
_UNREADABLE = (".shp", ".zip", ".gpkg", ".kml", ".kmz", ".gdb")

#: What to say when a file is not GeoJSON or TopoJSON
_WRONG_FILE = (
    "Only GeoJSON and TopoJSON can be read. Convert a shapefile or other map file "
    "to GeoJSON first."
)

#: One point, as longitude and latitude
Position = list[float]

#: An outer ring followed by the rings of its holes
Polygon = list[list[Position]]


class _Geometry(TypedDict):
    """One polygon or multipolygon of a TopoJSON layer.

    ``arcs`` lists the arcs of each ring, or of each ring of each polygon.

    Examples:
        >>> _Geometry(type="Polygon", arcs=[[0]])["type"]
        'Polygon'
    """

    type: str
    arcs: list[JsonValue]
    properties: NotRequired[dict[str, JsonValue] | None]


def _position(value: object) -> Position:
    """Check one point and drop anything after its latitude.

    Args:
        value: The point as read from the file.

    Returns:
        The longitude and latitude.

    Raises:
        ValueError: If it is not a longitude and a latitude.

    Examples:
        >>> _position([10.5, 59.9, 120])
        [10.5, 59.9]
    """
    if isinstance(value, list) and len(value) >= 2:
        longitude, latitude = value[0], value[1]
        if (
            isinstance(longitude, int | float)
            and isinstance(latitude, int | float)
            # A little room for rounding in compressed TopoJSON.
            and abs(longitude) <= 180.000001
            and abs(latitude) <= 90.000001
        ):
            return [longitude, latitude]
    raise ValueError(
        f"The coordinates must be longitude and latitude, but one point is "
        f"{value!r}. Convert the file to WGS84 (EPSG:4326) first."
    )


def _unwrap(ring: Sequence[Position]) -> list[float]:
    """Give a ring's longitudes without the jump at 180 degrees.

    A step of more than half a turn is taken the short way round, so the numbers
    can pass 180. A step of a full turn, from one edge of the world to the
    other, is left as it is.

    Args:
        ring: The points of the ring, the first repeated at the end.

    Returns:
        One longitude for each point. The last is a turn away from the first when
        the ring goes around a pole.

    Examples:
        >>> _unwrap([[179, 0], [-179, 0]])
        [179, 181]
    """
    longitudes = [ring[0][0]]
    turns = 0
    for (before, _), (after, _) in pairwise(ring):
        step = after - before
        if 180 < abs(step) < _FULL_TURN:
            turns += -360 if step > 0 else 360
        longitudes.append(after + turns)
    return longitudes


def _path(ring: Sequence[Position]) -> list[Position]:
    """Give a ring as a flat shape, going by the pole if it goes around one.

    Args:
        ring: The points of the ring, the first repeated at the end.

    Returns:
        The points with unwrapped longitudes. A ring around a pole also gets the
        corners that close it along the nearer pole.

    Examples:
        >>> _path([[0, 80], [120, 80], [-120, 80], [0, 80]])[-2:]
        [[360, 90.0], [0, 90.0]]
    """
    longitudes = _unwrap(ring)
    path = [[x, y] for x, (_, y) in zip(longitudes, ring, strict=True)]
    if abs(longitudes[-1] - longitudes[0]) > 180:
        pole = math.copysign(90.0, sum(y for _, y in ring))
        path += [[longitudes[-1], pole], [longitudes[0], pole]]
    return path


def _is_clockwise(ring: Sequence[Position]) -> bool | None:
    """Say which way a ring runs, with longitude as x and latitude as y.

    A ring that crosses the line at 180 degrees is followed across it, and one
    around a pole is closed along the pole.

    Args:
        ring: The points of the ring, the first repeated at the end.

    Returns:
        ``True`` for clockwise, ``False`` for counterclockwise, or ``None`` when
        the ring encloses no area.

    Examples:
        >>> _is_clockwise([[0, 0], [0, 1], [1, 1], [0, 0]])
        True
        >>> _is_clockwise([[179, 0], [179, 1], [-179, 1], [-179, 0], [179, 0]])
        True
        >>> _is_clockwise([[0, 0], [1, 0], [1, 1], [0, 0]])
        False
    """
    if not ring:
        return None
    path = _path(ring)
    start_x, start_y = path[0]
    moved = [(x - start_x, y - start_y) for x, y in path]
    area = sum(x * next_y - next_x * y for (x, y), (next_x, next_y) in pairwise(moved))
    return None if area == 0 else area < 0


def _longitude_span(rings: Sequence[Sequence[Position]]) -> tuple[float, float]:
    """Give the narrowest range of longitude that holds every ring.

    It is the part of the circle left over by the widest empty stretch.

    Args:
        rings: The outer rings of the shapes.

    Returns:
        The west and east edges. West is greater than east when the range crosses
        180 degrees.

    Examples:
        >>> _longitude_span([[[177, 0], [179, 0]], [[-180, 0], [-179, 0]]])
        (177, -179)
    """
    spans: list[tuple[float, float]] = []
    for ring in rings:
        longitudes = [x for x, _ in _path(ring)]
        west, east = min(longitudes), max(longitudes)
        if east - west >= _FULL_TURN:
            return -180, 180
        if west < -180:
            west, east = west + 360, east + 360
        elif west >= 180:
            west, east = west - 360, east - 360
        if east > 180:
            spans += [(west, 180), (-180, east - 360)]
        else:
            spans.append((west, east))
    spans.sort()
    merged: list[tuple[float, float]] = [spans[0]]
    for west, east in spans[1:]:
        if west <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(east, merged[-1][1]))
        else:
            merged.append((west, east))
    # The empty stretch over 180 degrees comes first, so it wins a tie.
    west, east = merged[0][0], merged[-1][1]
    widest = west + 360 - east
    for (_, gap_start), (gap_end, _) in pairwise(merged):
        if gap_end - gap_start > widest:
            widest, west, east = gap_end - gap_start, gap_end, gap_start
    if widest <= 360 - _FULL_TURN:
        return -180, 180
    return west, east


def _must_reverse(ring: Sequence[Position], index: int) -> bool:
    """Say whether a ring runs the wrong way for Datawrapper.

    Datawrapper wants outer rings clockwise and holes counterclockwise. A ring
    that runs the other way covers the rest of the globe.

    Args:
        ring: The points of the ring.
        index: Its place in the polygon: 0 for the outer ring.

    Returns:
        ``True`` if the ring has to be turned around.

    Examples:
        >>> _must_reverse([[0, 0], [1, 0], [1, 1], [0, 0]], 0)
        True
    """
    clockwise = _is_clockwise(ring)
    return clockwise is not None and clockwise != (index == 0)


class _GeoJsonReader:
    """Turns GeoJSON into TopoJSON with one layer.

    Each ring is saved as its own arc, so nothing is rounded or moved.

    Examples:
        >>> reader = _GeoJsonReader()
        >>> reader.read({"type": "Polygon", "coordinates": []})
        Traceback (most recent call last):
        ...
        ValueError: A polygon has no rings.
    """

    def __init__(self) -> None:
        """Start with no shapes.

        Returns:
            None.

        Examples:
            >>> _GeoJsonReader().arcs
            []
        """
        #: The points of every ring
        self.arcs: list[list[Position]] = []

    def read(self, source: JsonObject) -> list[JsonValue]:
        """Read every shape of a GeoJSON object.

        Args:
            source: A FeatureCollection, Feature, GeometryCollection, Polygon or
                MultiPolygon.

        Returns:
            The TopoJSON geometries, one for each feature or geometry.

        Raises:
            ValueError: If a shape is not a polygon or a point is not a
                longitude and latitude.

        Examples:
            >>> ring = [[0, 0], [0, 1], [1, 1], [0, 0]]
            >>> _GeoJsonReader().read({"type": "Polygon", "coordinates": [ring]})
            [{'type': 'Polygon', 'arcs': [[0]]}]
        """
        kind = source.get("type")
        if kind == "FeatureCollection":
            features = cast("list[JsonValue]", source.get("features") or [])
            return [self._feature(item) for item in features]
        if kind == "Feature":
            return [self._feature(source)]
        if kind == "GeometryCollection":
            geometries = cast("list[JsonValue]", source.get("geometries") or [])
            return [self._geometry(item) for item in geometries]
        return [self._geometry(source)]

    def _feature(self, feature: JsonValue) -> JsonValue:
        """Read one feature, keeping its properties and id.

        Args:
            feature: The GeoJSON Feature.

        Returns:
            The TopoJSON geometry.

        Raises:
            ValueError: If it has no polygon.

        Examples:
            >>> ring = [[0, 0], [0, 1], [1, 1], [0, 0]]
            >>> _GeoJsonReader()._feature(
            ...     {
            ...         "type": "Feature",
            ...         "properties": {"name": "A"},
            ...         "geometry": {"type": "Polygon", "coordinates": [ring]},
            ...     }
            ... )["properties"]
            {'name': 'A'}
        """
        if not isinstance(feature, dict):
            raise ValueError(f"Every feature must be an object, not {feature!r}.")
        geometry = self._geometry(feature.get("geometry"))
        if "id" in feature:
            geometry["id"] = feature["id"]
        properties = feature.get("properties")
        if isinstance(properties, dict):
            geometry["properties"] = properties
        return geometry

    def _geometry(self, geometry: JsonValue) -> JsonObject:
        """Read one polygon or multipolygon.

        Args:
            geometry: The GeoJSON geometry.

        Returns:
            The TopoJSON geometry.

        Raises:
            ValueError: If it is another kind of shape.

        Examples:
            >>> _GeoJsonReader()._geometry({"type": "Point", "coordinates": [0, 0]})
            Traceback (most recent call last):
            ...
            ValueError: Only Polygon and MultiPolygon shapes can be drawn, not 'Point'.
        """
        kind = geometry.get("type") if isinstance(geometry, dict) else None
        if not isinstance(geometry, dict) or kind not in _POLYGONS:
            raise ValueError(
                f"Only Polygon and MultiPolygon shapes can be drawn, not {kind!r}."
            )
        coordinates = geometry.get("coordinates")
        if not isinstance(coordinates, list) or not coordinates:
            raise ValueError("A polygon has no rings.")
        if kind == "Polygon":
            return {"type": "Polygon", "arcs": self._polygon(coordinates)}
        parts: list[JsonValue] = [self._polygon(part) for part in coordinates]
        return {"type": "MultiPolygon", "arcs": parts}

    def _polygon(self, rings: JsonValue) -> list[JsonValue]:
        """Save the rings of one polygon as arcs, turned the right way.

        Args:
            rings: The GeoJSON rings, the outer one first.

        Returns:
            The arcs of each ring.

        Raises:
            ValueError: If there are no rings or one has fewer than three points.

        Examples:
            >>> _GeoJsonReader()._polygon([[[0, 0], [0, 1], [1, 1]]])
            [[0]]
        """
        if not isinstance(rings, list) or not rings:
            raise ValueError("A polygon has no rings.")
        result: list[JsonValue] = []
        for index, ring in enumerate(rings):
            points = [_position(p) for p in ring] if isinstance(ring, list) else []
            if points and points[0] != points[-1]:
                points.append(points[0])
            if len(points) < 4:
                raise ValueError("Every ring of a polygon needs at least three points.")
            if _must_reverse(points, index):
                points.reverse()
            arc: list[JsonValue] = [len(self.arcs)]
            result.append(arc)
            self.arcs.append(points)
        return result


class CustomBasemap(BaseModel):
    """Shapes of your own for Datawrapper to draw.

    Give it GeoJSON or TopoJSON, as a dictionary or the path of a file. The
    shapes must be polygons, in longitude and latitude. It is saved as TopoJSON
    with every ring turned the way Datawrapper needs, whichever way it ran.

    Give one to ``ChoroplethMap(custom_basemap=...)``,
    ``SymbolMap(custom_basemap=...)`` or ``LocatorInset(outline=...)``.

    Args:
        source: A GeoJSON or TopoJSON dictionary, or the path of a file.
        layer: For TopoJSON, the name of the object that holds the shapes. The
            first one with polygons is used if not given. For GeoJSON, the name
            to give the object, ``"regions"`` if not given.

    Returns:
        The shapes.

    Raises:
        ValueError: If the file cannot be drawn: it is empty, has shapes that are
            not polygons or points that are not longitude and latitude.

    Examples:
        >>> ring = [[0, 0], [1, 0], [1, 1], [0, 0]]
        >>> shapes = CustomBasemap(
        ...     {
        ...         "type": "Feature",
        ...         "properties": {"code": "A"},
        ...         "geometry": {"type": "Polygon", "coordinates": [ring]},
        ...     }
        ... )
        >>> shapes.property_names, shapes.values("code"), shapes.layer
        (['code'], ['A'], 'regions')
    """

    model_config = ConfigDict(frozen=True)

    #: The TopoJSON that is uploaded
    topology: JsonObject = Field(
        repr=False, description="The TopoJSON that is uploaded"
    )

    #: The name of the TopoJSON object that holds the shapes
    layer: str = Field(
        description="The name of the TopoJSON object that holds the shapes"
    )

    def __init__(
        self, source: JsonObject | str | Path, layer: str | None = None
    ) -> None:
        """Read the shapes and check that they can be drawn.

        Args:
            source: A GeoJSON or TopoJSON dictionary, or the path of a file.
            layer: The name of the object with the shapes.

        Returns:
            None.

        Raises:
            ValueError: If the shapes cannot be drawn.

        Examples:
            >>> CustomBasemap({"type": "FeatureCollection", "features": []})
            Traceback (most recent call last):
            ...
            ValueError: There are no shapes to draw.
        """
        if isinstance(source, str | Path):
            loaded = self._load(source)
        else:
            loaded = source
        # What model_dump() gives back.
        if isinstance(loaded, dict) and loaded.keys() == {"topology", "layer"}:
            loaded, layer = loaded["topology"], cast("str", loaded["layer"])
        if not isinstance(loaded, dict):
            raise ValueError("A base map must be a GeoJSON or TopoJSON object.")
        try:
            # A copy made of plain JSON values: tuples become lists.
            data = cast("JsonObject", json.loads(json.dumps(loaded, allow_nan=False)))
        except (TypeError, ValueError) as error:
            raise ValueError(f"The shapes are not valid JSON: {error}") from error
        if data.get("type") == "Topology":
            topology, layer = self._read_topology(data, layer)
        else:
            reader = _GeoJsonReader()
            geometries = reader.read(data)
            if not geometries:
                raise ValueError("There are no shapes to draw.")
            layer = layer or "regions"
            objects: JsonObject = {
                layer: {"type": "GeometryCollection", "geometries": geometries}
            }
            arcs = cast("list[JsonValue]", json.loads(json.dumps(reader.arcs)))
            topology = {"type": "Topology", "objects": objects, "arcs": arcs}
        super().__init__(topology=topology, layer=layer)
        size = len(self.to_bytes())
        if size > EDITOR_LIMIT:
            warnings.warn(
                f"The base map is {size / 1024 / 1024:.1f} MB. Datawrapper's editor "
                "takes files up to 2 MB, so consider simplifying the shapes.",
                UserWarning,
                stacklevel=2,
            )

    @staticmethod
    def _load(source: str | Path) -> JsonValue:
        """Read JSON from a file, or from text that starts with a brace.

        Args:
            source: The path of a file, or the JSON itself.

        Returns:
            What the JSON holds.

        Raises:
            ValueError: If it is a kind of file that cannot be read.
            FileNotFoundError: If there is no such file.

        Examples:
            >>> CustomBasemap._load('{"type": "Polygon"}')
            {'type': 'Polygon'}
        """
        if isinstance(source, str) and source.lstrip().startswith("{"):
            text = source
        else:
            path = Path(source)
            if path.suffix.lower() in _UNREADABLE:
                raise ValueError(f"Cannot read {path.name!r}. {_WRONG_FILE}")
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError as error:
                raise ValueError(f"Cannot read {path.name!r}. {_WRONG_FILE}") from error
        try:
            data = cast("JsonValue", json.loads(text))
        except json.JSONDecodeError as error:
            raise ValueError(
                f"This is not valid JSON: {error}. {_WRONG_FILE}"
            ) from error
        return data

    @classmethod
    def _read_topology(
        cls, data: JsonObject, layer: str | None
    ) -> tuple[JsonObject, str]:
        """Check a TopoJSON file and turn its rings the right way.

        Arcs are never changed, so borders that shapes share stay shared. A ring
        is turned around by listing its arcs backwards, each marked reversed.

        Args:
            data: The TopoJSON. It is changed in place.
            layer: The name of the object with the shapes, if chosen.

        Returns:
            The TopoJSON and the name of the object.

        Raises:
            ValueError: If there are no polygons to draw or the file is broken.

        Examples:
            >>> CustomBasemap._read_topology({"type": "Topology"}, None)
            Traceback (most recent call last):
            ...
            ValueError: The TopoJSON has no objects and arcs.
        """
        objects, arcs = data.get("objects"), data.get("arcs")
        if not isinstance(objects, dict) or not isinstance(arcs, list):
            raise ValueError("The TopoJSON has no objects and arcs.")
        if layer is None:
            layer = next(
                (name for name, item in objects.items() if cls._has_polygons(item)),
                None,
            )
            if layer is None:
                raise ValueError("There are no polygons to draw.")
        elif layer not in objects:
            raise ValueError(
                f"The TopoJSON has no object {layer!r}. It has: {', '.join(objects)}."
            )
        shapes = objects[layer]
        if isinstance(shapes, dict) and shapes.get("type") in _POLYGONS:
            wrapped: JsonObject = {
                "type": "GeometryCollection",
                "geometries": [shapes],
            }
            shapes = objects[layer] = wrapped
        geometries = shapes.get("geometries") if isinstance(shapes, dict) else None
        if not isinstance(geometries, list) or not geometries:
            raise ValueError("There are no shapes to draw.")
        for item in geometries:
            kind = item.get("type") if isinstance(item, dict) else None
            if kind not in _POLYGONS:
                raise ValueError(
                    f"Only Polygon and MultiPolygon shapes can be drawn, not {kind!r}."
                )
        try:
            decoded = cls._decode(data)
            for geometry in cast("list[_Geometry]", geometries):
                for rings in cls._rings(geometry):
                    for index, ring in enumerate(rings):
                        if _must_reverse(cls._join(decoded, ring), index):
                            rings[index] = [~arc for arc in reversed(ring)]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError(f"The TopoJSON is broken: {error!r}") from error
        return data, layer

    @staticmethod
    def _rings(geometry: _Geometry) -> list[list[list[int]]]:
        """Give the rings of each polygon of a TopoJSON geometry.

        Args:
            geometry: A polygon or multipolygon.

        Returns:
            For each polygon, the list itself that holds the arcs of each ring,
            so that changing it changes the geometry.

        Examples:
            >>> CustomBasemap._rings({"type": "Polygon", "arcs": [[0]]})
            [[[0]]]
        """
        parts = geometry["arcs"]
        polygons = [parts] if geometry["type"] == "Polygon" else parts
        return cast("list[list[list[int]]]", polygons)

    @staticmethod
    def _has_polygons(item: object) -> bool:
        """Say whether a TopoJSON object holds polygons.

        Args:
            item: One entry of ``objects``.

        Returns:
            ``True`` if it is a polygon or a collection with one.

        Examples:
            >>> CustomBasemap._has_polygons({"type": "LineString"})
            False
        """
        if not isinstance(item, dict):
            return False
        entries = cast("list[object]", item.get("geometries") or [])
        return item.get("type") in _POLYGONS or any(
            isinstance(entry, dict) and entry.get("type") in _POLYGONS
            for entry in entries
        )

    @staticmethod
    def _decode(topology: JsonObject) -> list[list[Position]]:
        """Give the longitude and latitude of the points of every arc.

        Args:
            topology: The TopoJSON, compressed with a ``transform`` or not.

        Returns:
            The points of each arc.

        Raises:
            ValueError: If a point is not a longitude and latitude.

        Examples:
            >>> CustomBasemap._decode(
            ...     {
            ...         "transform": {"scale": [0.5, 0.5], "translate": [10, 20]},
            ...         "arcs": [[[2, 2], [2, 0]]],
            ...     }
            ... )
            [[[11.0, 21.0], [12.0, 21.0]]]
        """
        transform = cast("dict[str, Position] | None", topology.get("transform"))
        decoded = []
        for arc in cast("list[list[Position]]", topology["arcs"]):
            x = y = 0.0
            points = []
            for point in arc:
                if transform not in (None, {}):
                    # Each point is saved as the step from the one before it.
                    scale, move = transform["scale"], transform["translate"]
                    x, y = x + point[0], y + point[1]
                    place = [x * scale[0] + move[0], y * scale[1] + move[1]]
                else:
                    place = point
                points.append(_position(place))
            decoded.append(points)
        return decoded

    @staticmethod
    def _join(arcs: list[list[Position]], ring: list[int]) -> list[Position]:
        """Put the arcs of a ring end to end.

        Args:
            arcs: The points of every arc.
            ring: The arcs of the ring. ``~i`` is arc ``i`` backwards.

        Returns:
            The points of the ring.

        Examples:
            >>> CustomBasemap._join([[[0, 0], [1, 0]], [[0, 0], [1, 0]]], [0, ~1])
            [[0, 0], [1, 0], [0, 0]]
        """
        points: list[Position] = []
        for index in ring:
            arc = arcs[index] if index >= 0 else arcs[~index][::-1]
            # Each arc starts where the one before it ended.
            points.extend(arc[1:] if points else arc)
        return points

    @property
    def _geometries(self) -> list[_Geometry]:
        """Give the shapes of the layer.

        Returns:
            The TopoJSON geometries.

        Examples:
            >>> len(shapes._geometries)  # doctest: +SKIP
            1
        """
        objects = cast("dict[str, JsonObject]", self.topology["objects"])
        return cast("list[_Geometry]", objects[self.layer]["geometries"])

    @property
    def property_names(self) -> list[str]:
        """Give the names of the properties on the shapes.

        Returns:
            Each name once, in the order first seen.

        Examples:
            >>> shapes.property_names  # doctest: +SKIP
            ['name', 'code']
        """
        names: dict[str, None] = {}
        for geometry in self._geometries:
            names.update(dict.fromkeys(geometry.get("properties") or {}))
        return list(names)

    def values(self, name: str) -> list[JsonValue]:
        """Give each shape's value of one property.

        Args:
            name: The property.

        Returns:
            The values, ``None`` for a shape without it.

        Examples:
            >>> shapes.values("code")  # doctest: +SKIP
            ['A', 'B']
        """
        return [
            (geometry.get("properties") or {}).get(name)
            for geometry in self._geometries
        ]

    def key_for(self, name: str | None, *, first: bool = False) -> str:
        """Choose the property that names each shape.

        Args:
            name: The property you chose, or ``None``.
            first: Whether to take the first property when none is chosen. If
                not, there must be only one.

        Returns:
            The property's name.

        Raises:
            ValueError: If the shapes do not have the property, or one has to be
                chosen.

        Examples:
            >>> shapes.key_for("nope")  # doctest: +SKIP
            Traceback (most recent call last):
            ...
            ValueError: ...
        """
        names = self.property_names
        if not names:
            raise ValueError(
                "The shapes of the base map have no properties. Datawrapper needs "
                "one, such as a name or a code, to tell them apart."
            )
        listed = ", ".join(repr(item) for item in names)
        if name is None:
            if first or len(names) == 1:
                return names[0]
            raise ValueError(
                f"Set basemap_key to the property that names each shape: {listed}."
            )
        if name not in names:
            raise ValueError(
                f"The basemap_key {name!r} is not a property of the shapes. They "
                f"have: {listed}."
            )
        return name

    def polygons(self) -> list[Polygon]:
        """Give every polygon of the layer as points.

        Returns:
            The polygons, each the outer ring and then its holes.

        Examples:
            >>> shapes.polygons()  # doctest: +SKIP
            [[[[0, 0], [1, 1], [1, 0], [0, 0]]]]
        """
        arcs = self._decode(self.topology)
        result = []
        for geometry in self._geometries:
            for rings in self._rings(geometry):
                result.append([self._join(arcs, ring) for ring in rings])
        return result

    def bounds(self) -> tuple[float, float, float, float]:
        """Give the rectangle around the shapes.

        Returns:
            The west, south, east and north edges in degrees. West is greater
            than east when the shapes cross 180 degrees.

        Examples:
            >>> shapes.bounds()  # doctest: +SKIP
            (0, 0, 1, 1)
        """
        rings = [polygon[0] for polygon in self.polygons()]
        west, east = _longitude_span(rings)
        latitudes = [y for ring in rings for _, y in _path(ring)]
        return west, min(latitudes), east, max(latitudes)

    def to_bytes(self) -> bytes:
        """Give the base map file to upload.

        Returns:
            The TopoJSON as UTF-8.

        Examples:
            >>> shapes.to_bytes()[:18]  # doctest: +SKIP
            b'{"type":"Topology"'
        """
        return self._encode(self.topology)

    def to_outline_bytes(self) -> bytes:
        """Give the outline file of a locator map's inset.

        Every polygon is put into one shape, named ``geom``. Borders between
        them are not removed.

        Returns:
            The TopoJSON as UTF-8.

        Examples:
            >>> b'"geom"' in shapes.to_outline_bytes()  # doctest: +SKIP
            True
        """
        arcs: list[list[Position]] = []
        parts = []
        for polygon in self.polygons():
            part = []
            for ring in polygon:
                part.append([len(arcs)])
                arcs.append(ring)
            parts.append(part)
        shape = {"type": "MultiPolygon", "arcs": parts}
        collection = {"type": "GeometryCollection", "geometries": [shape]}
        return self._encode(
            {"type": "Topology", "objects": {"geom": collection}, "arcs": arcs}
        )

    @staticmethod
    def _encode(topology: object) -> bytes:
        """Write JSON as compact UTF-8.

        Args:
            topology: The value to write.

        Returns:
            The bytes.

        Examples:
            >>> CustomBasemap._encode({"a": [1]})
            b'{"a":[1]}'
        """
        return json.dumps(topology, ensure_ascii=False, separators=(",", ":")).encode()


@dataclass
class ShapeUpload:
    """Sends one file of shapes to a chart, only when it is new.

    Attributes:
        suffix: ``"map"`` for a base map or ``"minimap"`` for an inset outline.
        sent: The chart and the file last sent, or ``None``.

    Examples:
        >>> ShapeUpload("map").sent is None
        True
    """

    suffix: str
    sent: tuple[str, bytes] | None = None

    def send(self, client: Datawrapper, chart_id: str, content: bytes) -> None:
        """Upload the file unless the chart already has it.

        Args:
            client: The API client to send with.
            chart_id: The chart.
            content: The file.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers with an error. The next
                call tries again.

        Examples:
            >>> ShapeUpload("map").send(client, "abc12", b"{}")  # doctest: +SKIP
        """
        if self.sent == (chart_id, content):
            return
        self.sent = None
        try:
            client.put(
                f"{client._CHARTS_URL}/{chart_id}/assets/{chart_id}.{self.suffix}.json",
                data=content,
                extra_headers={"content-type": "application/json"},
                dump_data=False,
            )
        except Exception as error:
            error.add_note(
                f"The shapes could not be uploaded to chart {chart_id}. The chart's "
                "other settings were saved, but it will not draw as asked. Call "
                "update() to try the upload again."
            )
            raise
        self.sent = (chart_id, content)
