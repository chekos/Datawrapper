"""The view and map layers of a locator map."""

from collections.abc import Iterable
from typing import ClassVar, Self

from pydantic import field_validator

from .kept_settings import (
    KeptSetting,
    SavedSection,
    read_amount,
    read_flag,
    read_numbers,
    read_object,
    saved_form,
)
from .marker_base import Position, check_latitude, check_longitude, setting
from .settings import InitData, JsonObject, JsonValue, SettingsReader


def read_list(reader: SettingsReader, key: str) -> list[JsonValue] | None:
    """Read a saved list that the library passes on as it is.

    Args:
        reader: The settings that hold the value.
        key: The setting's name in Datawrapper's JSON.

    Returns:
        A copy of the list, or ``None`` when the value is not one.

    Examples:
        >>> read_list(SettingsReader({"a": [1]}), "a")
        [1]
    """
    value = reader.get_list(key)
    return None if value is None else list(value)


def _wrap_longitude(value: float) -> float:
    """Bring a longitude that has gone round the world back into range.

    Args:
        value: Degrees east, such as the -346 some saved circles hold.

    Returns:
        The same place from -180 to 180.

    Examples:
        >>> _wrap_longitude(-346.0)
        14.0
    """
    if -180 <= value <= 180:
        return value
    return round((value + 180) % 360 - 180, 6)


def _width(places: Iterable[Position]) -> float:
    """Tell how many degrees some places stretch from west to east.

    Args:
        places: Longitude and latitude pairs, at least one.

    Returns:
        The distance between the lowest and the highest longitude.

    Examples:
        >>> _width([(170.0, 0.0), (190.0, 5.0)])
        20.0
    """
    longitudes = [place[0] for place in places]
    return max(longitudes) - min(longitudes)


class MapView(SavedSection):
    """The part of the world a locator map shows.

    Give the middle with ``longitude`` and ``latitude`` and how close with
    ``zoom``. A larger zoom is closer: about 2 for a continent and 14 for a
    neighborhood. Changing the middle or the zoom drops ``fit`` and ``bbox``,
    which would otherwise win over them.

    Examples:
        >>> section: JsonObject = {}
        >>> MapView(longitude=-73.97, latitude=40.78, zoom=12).write(section)
        >>> section
        {'zoom': 12, 'center': [-73.97, 40.78]}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "zoom": setting(read_amount, "zoom"),
        "height": setting(read_amount, "height"),
        "pitch": setting(read_amount, "pitch"),
        "bearing": setting(read_amount, "bearing"),
        "offset_x": setting(read_amount, "offset", "x"),
        "offset_y": setting(read_amount, "offset", "y"),
        "fit": setting(read_object, "fit"),
        "bbox": setting(read_list, "bbox"),
    }

    #: The longitude of the middle of the map
    longitude: float | None = None
    #: The latitude of the middle of the map
    latitude: float | None = None
    #: How close the view is
    zoom: float | None = None
    #: The map's height, as a percentage of its width
    height: float | None = None
    #: How far the map is tilted, in degrees
    pitch: float | None = None
    #: How far the map is turned, in degrees
    bearing: float | None = None
    #: How far the view is moved sideways, in pixels
    offset_x: float | None = None
    #: How far the view is moved up or down, in pixels
    offset_y: float | None = None
    #: The four places the map must show: ``top``, ``right``, ``bottom`` and
    #: ``left``, each ``[longitude, latitude]``. It wins over the middle and zoom.
    fit: JsonObject | None = None
    #: An older form of ``fit``
    bbox: list[JsonValue] | None = None

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, value: float | None) -> float | None:
        """Check the longitude.

        Args:
            value: The longitude.

        Returns:
            The value.

        Examples:
            >>> MapView.validate_longitude(10.0)
            10.0
        """
        return check_longitude(value)

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, value: float | None) -> float | None:
        """Check the latitude.

        Args:
            value: The latitude.

        Returns:
            The value.

        Examples:
            >>> MapView.validate_latitude(10.0)
            10.0
        """
        return check_latitude(value)

    def __setattr__(self, name: str, value: object) -> None:
        """Set a field, dropping ``fit`` when the middle or zoom changes.

        Args:
            name: The field's name.
            value: Its new value.

        Returns:
            None.

        Examples:
            >>> view = MapView(zoom=2, fit={"top": [0, 1]})
            >>> view.zoom = 3
            >>> view.fit is None
            True
        """
        moved = name in ("longitude", "latitude", "zoom") and (
            getattr(self, name) != value
        )
        super().__setattr__(name, value)
        if moved:
            super().__setattr__("fit", None)
            super().__setattr__("bbox", None)

    def write(self, section: JsonObject) -> None:
        """Write the view into the saved dictionary.

        Args:
            section: The saved ``view``. It is changed in place.

        Returns:
            None.

        Raises:
            ValueError: If only one of ``longitude`` and ``latitude`` is set.

        Examples:
            >>> section: JsonObject = {"fit": {}}
            >>> MapView(zoom=1).write(section)
            >>> section
            {'zoom': 1}
        """
        super().write(section)
        if (self.longitude is None) != (self.latitude is None):
            raise ValueError("A map view needs both longitude and latitude.")
        if self.longitude is not None and self.latitude is not None:
            center = KeptSetting(read_numbers, ("center",))
            center.write(section, saved_form([self.longitude, self.latitude]))
        for name in ("fit", "bbox"):
            if getattr(self, name) is None:
                section.pop(name, None)

    @classmethod
    def deserialize_model(cls, data: JsonObject) -> InitData:
        """Read a saved view.

        Args:
            data: The saved ``view``.

        Returns:
            The values to build the view from.

        Examples:
            >>> MapView.deserialize_model({"center": [1, 2]})["latitude"]
            2
        """
        values = super().deserialize_model(data)
        center = read_numbers(SettingsReader(data), "center")
        if (
            center is not None
            and len(center) == 2
            # A saved map is never refused; an impossible middle is left alone.
            and -180 <= center[0] <= 180
            and -90 <= center[1] <= 90
        ):
            values["longitude"], values["latitude"] = center
        return values

    @classmethod
    def around(cls, positions: Iterable[Position]) -> Self | None:
        """Make a view that shows every one of some places.

        A little room is left around them. A shape that crosses 180 degrees and
        counts past it is kept together. Other longitudes past 180 or -180 are
        brought back into that range. Places on both sides of the line that do not
        count past it are not handled; set the view yourself for those.

        Args:
            positions: Longitude and latitude pairs.

        Returns:
            The view, or ``None`` when there are no places.

        Examples:
            >>> view = MapView.around([(10.0, 59.9)])
            >>> view.longitude, view.latitude, view.zoom
            (10.0, 59.9, 12.0)
        """
        saved = list(positions)
        if not saved:
            return None
        places = [(_wrap_longitude(p[0]), p[1]) for p in saved]
        limit = 180
        if _width(saved) < _width(places):
            # The places cross 180 degrees, so they are closest as they were given.
            places, limit = saved, 540
        west, east = min(p[0] for p in places), max(p[0] for p in places)
        south, north = min(p[1] for p in places), max(p[1] for p in places)
        longitude = _wrap_longitude(round((west + east) / 2, 6))
        latitude = round((south + north) / 2, 6)
        if west == east and south == north:
            return cls(longitude=longitude, latitude=latitude, zoom=12)
        side, rise = (east - west) / 10, (north - south) / 10
        west, east = max(west - side, -limit), min(east + side, limit)
        south, north = max(south - rise, -90), min(north + rise, 90)
        return cls(
            longitude=longitude,
            latitude=latitude,
            fit={
                "top": [longitude, north],
                "right": [east, latitude],
                "bottom": [longitude, south],
                "left": [west, latitude],
            },
        )


class MapLayers(SavedSection):
    """Which parts of the world a locator map draws.

    Examples:
        >>> section: JsonObject = {}
        >>> MapLayers(roads=False).write(section)
        >>> section
        {'roads': False}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        name: setting(read_flag, name)
        for name in (
            "boundary_country",
            "boundary_state",
            "building",
            "building3d",
            "glaciers",
            "green",
            "mountains",
            "roads",
            "urban",
            "water",
        )
    }

    #: Country borders
    boundary_country: bool | None = None
    #: State and province borders
    boundary_state: bool | None = None
    #: Buildings
    building: bool | None = None
    #: Buildings drawn standing up
    building3d: bool | None = None
    #: Glaciers
    glaciers: bool | None = None
    #: Parks and forests
    green: bool | None = None
    #: Mountain shading
    mountains: bool | None = None
    #: Roads
    roads: bool | None = None
    #: Built-up areas
    urban: bool | None = None
    #: Lakes and other water
    water: bool | None = None
