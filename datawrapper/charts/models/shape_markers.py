"""Area and line markers of a locator map.

Both hold their shape as GeoJSON, as a plain dictionary, with places written as
longitude then latitude.
"""

from collections.abc import Iterator
from typing import ClassVar, Literal, Self, cast

from pydantic import Field, field_validator, model_validator

from .kept_settings import (
    KeptSetting,
    read_amount,
    read_flag,
    read_one_of,
    read_text,
)
from .marker_base import (
    DetailedMarker,
    MarkerPart,
    Position,
    check_position,
    plain_values,
    read_json,
    setting,
)
from .point_markers import MarkerIcon
from .settings import JsonObject

#: The dashes Datawrapper draws; ``"none"`` is a solid line. Any other value stops
#: the map from drawing the shapes after it.
DashPattern = Literal["none", "0.2,1", "1,1", "1,2", "1,2.2"]


def _check_path(path: object, fewest: int, closed: bool) -> list[Position]:
    """Check one line or ring of places.

    Args:
        path: A list of longitude and latitude pairs.
        fewest: The smallest number of places it can have.
        closed: Whether it has to end where it starts.

    Returns:
        The places.

    Raises:
        ValueError: If there are too few, one is not a place or the ring is open.

    Examples:
        >>> _check_path([(1, 2), (3, 4)], 2, False)
        [(1, 2), (3, 4)]
    """
    if not isinstance(path, list | tuple) or len(path) < fewest:
        raise ValueError(f"A shape needs at least {fewest} places, not {path!r}.")
    places = [check_position(position) for position in path]
    if closed and places[0] != places[-1]:
        raise ValueError("A ring of an area must end at the place it starts at.")
    return places


class ShapeMarker(DetailedMarker):
    """What area and line markers share: a GeoJSON shape.

    Set the shape with ``feature`` or with the shortcut ``coordinates``. A shape
    you give is checked; a loaded one is kept as it is.
    """

    #: The GeoJSON geometry types of this kind of marker:
    #: single and many
    GEOMETRIES: ClassVar[tuple[str, str]] = ("", "")

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **DetailedMarker._SETTINGS,
        "feature": setting(read_json, "feature"),
        "size": setting(read_amount, "size"),
        "exact_shape": setting(read_flag, "exactShape"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        **DetailedMarker._PARTS,
        "icon": (MarkerIcon, "icon"),
    }

    #: The shape:
    #: a GeoJSON Feature, or a FeatureCollection
    feature: JsonObject | None = Field(
        default=None, description="The shape: a GeoJSON Feature, or a FeatureCollection"
    )
    #: A shortcut to set ``feature`` from places. It always reads as ``None``.
    coordinates: list[object] | None = Field(
        default=None,
        repr=False,
        description="A shortcut to set feature from places. It always reads as None",
    )
    #: How large Datawrapper's editor measured the shape
    size: float | None = Field(
        default=None, description="How large Datawrapper's editor measured the shape"
    )
    #: Whether the shape is drawn without smoothing
    exact_shape: bool | None = Field(
        default=None, description="Whether the shape is drawn without smoothing"
    )
    #: The symbol the editor shows for the marker in its list
    icon: MarkerIcon | None = Field(
        default=None,
        description="The symbol the editor shows for the marker in its list",
    )

    @field_validator("feature", "coordinates", mode="before")
    @classmethod
    def _make_plain(cls, value: object) -> object:
        """Take tuples and numpy values, such as shapely's ``mapping()`` gives.

        Args:
            value: The shape or places being set.

        Returns:
            The same content as plain lists and numbers.

        Examples:
            >>> LineMarker._make_plain(((1, 2), (3, 4)))
            [[1, 2], [3, 4]]
        """
        return plain_values(value)

    def __setattr__(self, name: str, value: object) -> None:
        """Change a field, refusing to take a shape away.

        Args:
            name: The field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the value is not one the field takes, or it would
                leave the marker with no shape.

        Examples:
            >>> route = LineMarker(coordinates=[(1, 2), (3, 4)])
            >>> route.size = 2
            >>> route.size
            2.0
        """
        if name == "feature" and value is None and self.feature is not None:
            raise ValueError("A shape needs `coordinates` or a GeoJSON `feature`.")
        super().__setattr__(name, value)

    @field_validator("feature")
    @classmethod
    def check_feature(cls, feature: JsonObject | None) -> JsonObject | None:
        """Check a shape and wrap a bare geometry in a Feature.

        Args:
            feature: A GeoJSON geometry, Feature or FeatureCollection.

        Returns:
            A Feature or FeatureCollection.

        Raises:
            ValueError: If it is not a shape this kind of marker draws.

        Examples:
            >>> line = {"type": "LineString", "coordinates": [[1, 2], [3, 4]]}
            >>> LineMarker.check_feature(line)["type"]
            'Feature'
        """
        if feature is None:
            return None
        kind = feature.get("type")
        if kind == "FeatureCollection":
            features = feature.get("features")
            if not isinstance(features, list) or not features:
                raise ValueError("A FeatureCollection needs at least one Feature.")
            for item in features:
                if not isinstance(item, dict) or item.get("type") != "Feature":
                    raise ValueError("A FeatureCollection holds Features.")
                cls._check_geometry(item.get("geometry"))
            return feature
        if kind == "Feature":
            cls._check_geometry(feature.get("geometry"))
            return feature
        cls._check_geometry(feature)
        return {"type": "Feature", "properties": {}, "geometry": feature}

    @classmethod
    def _check_geometry(cls, geometry: object) -> None:
        """Check one GeoJSON geometry.

        Args:
            geometry: The geometry.

        Returns:
            None.

        Raises:
            ValueError: If it is not a shape this kind of marker draws.

        Examples:
            >>> LineMarker._check_geometry(
            ...     {"type": "LineString", "coordinates": [[1, 2], [3, 4]]}
            ... )
        """
        single, many = cls.GEOMETRIES
        kind = geometry.get("type") if isinstance(geometry, dict) else None
        if not isinstance(geometry, dict) or kind not in cls.GEOMETRIES:
            raise ValueError(f"This marker draws a {single} or {many}, not {kind!r}.")
        coordinates = geometry.get("coordinates")
        if kind == single:
            cls._check_shape(coordinates)
        elif isinstance(coordinates, list | tuple) and coordinates:
            for part in coordinates:
                cls._check_shape(part)
        else:
            raise ValueError(f"A {many} needs at least one part.")

    @classmethod
    def _check_shape(cls, coordinates: object) -> None:
        """Check the places of one polygon or line.

        Args:
            coordinates: The places, as GeoJSON holds them.

        Returns:
            None.

        Raises:
            NotImplementedError: Each kind of marker says what it needs.

        Examples:
            >>> LineMarker._check_shape([[1, 2], [3, 4]])
        """
        raise NotImplementedError

    @classmethod
    def _geometry(cls, coordinates: list[object]) -> JsonObject:
        """Make a geometry from the ``coordinates`` shortcut.

        Args:
            coordinates: The places.

        Returns:
            The geometry.

        Raises:
            NotImplementedError: Each kind of marker says how.

        Examples:
            >>> LineMarker._geometry([(1, 2), (3, 4)])["type"]
            'LineString'
        """
        raise NotImplementedError

    @model_validator(mode="after")
    def _use_coordinates(self) -> Self:
        """Turn the ``coordinates`` shortcut into the shape.

        Returns:
            The marker.

        Raises:
            ValueError: If the places do not make a shape.

        Examples:
            >>> LineMarker(coordinates=[(1, 2), (3, 4)]).coordinates is None
            True
        """
        if self.coordinates is not None:
            feature = self.check_feature(self._geometry(self.coordinates))
            self.__dict__.update(feature=feature, coordinates=None)
            self.__pydantic_fields_set__.add("feature")
        if self._saved is None and self.feature is None:
            raise ValueError("A shape needs `coordinates` or a GeoJSON `feature`.")
        return self

    @classmethod
    def from_geojson(cls, geojson: JsonObject, **settings: object) -> Self:
        """Make a marker from GeoJSON.

        Args:
            geojson: A geometry, Feature or FeatureCollection.
            **settings: The marker's other fields.

        Returns:
            The marker.

        Raises:
            ValueError: If it is not a shape this kind of marker draws.

        Examples:
            >>> line = {"type": "LineString", "coordinates": [[1, 2], [3, 4]]}
            >>> LineMarker.from_geojson(line, color="#000000").color
            '#000000'
        """
        return cls.model_validate({**settings, "feature": geojson})

    def positions(self) -> list[Position]:
        """Give the places of the shape.

        Returns:
            Longitude and latitude pairs.

        Examples:
            >>> LineMarker(coordinates=[(1, 2), (3, 4)]).positions()
            [(1, 2), (3, 4)]
        """
        return list(_walk_places(self.feature))


def _walk_places(value: object) -> Iterator[Position]:
    """Find every place in a piece of GeoJSON.

    Args:
        value: A Feature, collection, geometry or list of places.

    Yields:
        Longitude and latitude pairs.

    Examples:
        >>> list(_walk_places({"coordinates": [[1, 2]]}))
        [(1, 2)]
    """
    if isinstance(value, dict):
        for key in ("features", "geometry", "coordinates"):
            yield from _walk_places(value.get(key))
    elif isinstance(value, list | tuple):
        if len(value) >= 2 and all(isinstance(n, int | float) for n in value[:2]):
            yield cast("Position", (value[0], value[1]))
        else:
            for item in value:
                yield from _walk_places(item)


class AreaMarker(ShapeMarker):
    """A filled or outlined shape, such as a park or a district.

    ``coordinates`` takes one ring of places, or a list of rings where the later
    ones are holes. A ring ends where it starts.

    Examples:
        >>> park = AreaMarker(
        ...     coordinates=[(0, 0), (1, 0), (1, 1), (0, 0)],
        ...     fill="#15607a",
        ...     fill_opacity=0.2,
        ... )
        >>> park.to_json()["properties"]
        {'fill': '#15607a', 'fill-opacity': 0.2}
    """

    KIND: ClassVar[str] = "area"
    GEOMETRIES: ClassVar[tuple[str, str]] = ("Polygon", "MultiPolygon")

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **ShapeMarker._SETTINGS,
        "show_fill": setting(read_flag, "fill"),
        "show_stroke": setting(read_flag, "stroke"),
        "highlight": setting(read_flag, "highlight"),
        "fill": setting(read_text, "properties", "fill"),
        "fill_opacity": setting(read_amount, "properties", "fill-opacity"),
        "stroke": setting(read_text, "properties", "stroke"),
        "stroke_width": setting(read_amount, "properties", "stroke-width"),
        "stroke_opacity": setting(read_amount, "properties", "stroke-opacity"),
        "stroke_dasharray": setting(
            read_one_of(DashPattern), "properties", "stroke-dasharray"
        ),
        "pattern": setting(read_text, "properties", "pattern"),
        "pattern_line_width": setting(read_amount, "properties", "pattern-line-width"),
        "pattern_line_gap": setting(read_amount, "properties", "pattern-line-gap"),
    }

    #: Whether the inside is filled
    show_fill: bool | None = Field(
        default=None, description="Whether the inside is filled"
    )
    #: Whether there is an outline
    show_stroke: bool | None = Field(
        default=None, description="Whether there is an outline"
    )
    #: Whether the editor made the area to highlight a region
    highlight: bool | None = Field(
        default=None,
        description="Whether the editor made the area to highlight a region",
    )
    #: The color inside
    fill: str | None = Field(default=None, description="The color inside the area")
    #: How solid the inside is, from 0 to 1
    fill_opacity: float | None = Field(
        default=None, ge=0, le=1, description="How solid the inside is, from 0 to 1"
    )
    #: The color of the outline
    stroke: str | None = Field(default=None, description="The color of the outline")
    #: The width of the outline in pixels
    stroke_width: float | None = Field(
        default=None, ge=0, description="The width of the outline in pixels"
    )
    #: How solid the outline is, from 0 to 1
    stroke_opacity: float | None = Field(
        default=None, ge=0, le=1, description="How solid the outline is, from 0 to 1"
    )
    #: The dashes of the outline; ``"none"`` for solid
    stroke_dasharray: DashPattern | None = Field(
        default=None,
        description="The pattern of dashes in the outline, such as 1,2. The word none draws a solid line",
    )
    #: ``"solid"``, ``"diagonal-up"``, ``"diagonal-down"`` and so on
    pattern: str | None = Field(
        default=None,
        description="The pattern inside the area, such as solid, diagonal-up or diagonal-down",
    )
    #: The width of the pattern's lines in pixels
    pattern_line_width: float | None = Field(
        default=None, ge=0, description="The width of the pattern's lines in pixels"
    )
    #: The gap between the pattern's lines in pixels
    pattern_line_gap: float | None = Field(
        default=None, ge=0, description="The gap between the pattern's lines in pixels"
    )

    @classmethod
    def _check_shape(cls, coordinates: object) -> None:
        """Check the rings of one polygon.

        Args:
            coordinates: A list of rings.

        Returns:
            None.

        Raises:
            ValueError: If a ring is short, open or has a bad place.

        Examples:
            >>> AreaMarker._check_shape([[[0, 0], [1, 0], [1, 1], [0, 0]]])
        """
        if not isinstance(coordinates, list | tuple) or not coordinates:
            raise ValueError("A Polygon needs at least one ring of places.")
        for ring in coordinates:
            _check_path(ring, 4, closed=True)

    @classmethod
    def _geometry(cls, coordinates: list[object]) -> JsonObject:
        """Make a Polygon from one ring or a list of rings.

        Args:
            coordinates: The ring or rings.

        Returns:
            The geometry.

        Raises:
            ValueError: If there are no places.

        Examples:
            >>> AreaMarker._geometry([(0, 0), (1, 0), (1, 1), (0, 0)])["type"]
            'Polygon'
        """
        if not coordinates:
            raise ValueError("An area needs places.")
        first = coordinates[0]
        one_ring = isinstance(first, list | tuple) and isinstance(
            first[0] if first else None, int | float
        )
        rings = [coordinates] if one_ring else coordinates
        return {
            "type": "Polygon",
            "coordinates": [
                [list(position) for position in _check_path(ring, 4, closed=True)]
                for ring in rings
            ],
        }


class LineMarker(ShapeMarker):
    """A line through places, such as a route.

    ``coordinates`` takes the places in order.

    Examples:
        >>> route = LineMarker(coordinates=[(0, 0), (1, 1)], color="#000", width=3)
        >>> route.to_json()["properties"]
        {'stroke': '#000', 'stroke-width': 3}
    """

    KIND: ClassVar[str] = "line"
    GEOMETRIES: ClassVar[tuple[str, str]] = ("LineString", "MultiLineString")

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **ShapeMarker._SETTINGS,
        "color": setting(read_text, "properties", "stroke"),
        "width": setting(read_amount, "properties", "stroke-width"),
        "opacity": setting(read_amount, "properties", "stroke-opacity"),
        "dasharray": setting(
            read_one_of(DashPattern), "properties", "stroke-dasharray"
        ),
    }

    #: The color of the line
    color: str | None = Field(default=None, description="The color of the line")
    #: The width of the line in pixels
    width: float | None = Field(
        default=None, ge=0, description="The width of the line in pixels"
    )
    #: How solid the line is, from 0 to 1
    opacity: float | None = Field(
        default=None, ge=0, le=1, description="How solid the line is, from 0 to 1"
    )
    #: The dashes; ``"none"`` for a solid line
    dasharray: DashPattern | None = Field(
        default=None,
        description="The pattern of dashes, such as 1,2. The word none draws a solid line",
    )

    @classmethod
    def _check_shape(cls, coordinates: object) -> None:
        """Check the places of one line.

        Args:
            coordinates: The places.

        Returns:
            None.

        Raises:
            ValueError: If there are fewer than two or one is bad.

        Examples:
            >>> LineMarker._check_shape([[1, 2], [3, 4]])
        """
        _check_path(coordinates, 2, closed=False)

    @classmethod
    def _geometry(cls, coordinates: list[object]) -> JsonObject:
        """Make a LineString from places.

        Args:
            coordinates: The places.

        Returns:
            The geometry.

        Raises:
            ValueError: If there are fewer than two or one is bad.

        Examples:
            >>> LineMarker._geometry([(1, 2), (3, 4)])["coordinates"]
            [[1, 2], [3, 4]]
        """
        places = _check_path(coordinates, 2, closed=False)
        return {"type": "LineString", "coordinates": [list(p) for p in places]}


__all__ = ["AreaMarker", "DashPattern", "LineMarker", "ShapeMarker"]
