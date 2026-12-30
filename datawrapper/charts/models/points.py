"""Check which rows of a symbol map's data will not be drawn.

Datawrapper leaves a row it cannot place off the map, without any message.
:class:`PointReport` lists those rows.

Nothing here touches the network unless the base map's edges are asked for.
"""

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from urllib.parse import quote

from datawrapper.__main__ import Datawrapper
from datawrapper.exceptions import FailedRequestError

#: A number written with commas between the thousands, such as 1,234.5
_THOUSANDS = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")


def read_cell(text: str) -> float | None:
    """Read a number from a cell of the data, as far as Datawrapper is known to.

    A single comma is read as a decimal comma, as Datawrapper drew ``"39,5"``
    and ``"1,200"``. Commas are read as thousands separators when there are
    several, or a decimal point too.

    Args:
        text: The cell as written.

    Returns:
        The number, or ``None`` when the cell is not a plain number.

    Examples:
        >>> read_cell("39,5"), read_cell("1,234.5"), read_cell("$100")
        (39.5, 1234.5, None)
    """
    text = text.strip()
    if "_" in text:
        return None
    if _THOUSANDS.fullmatch(text) and ("." in text or text.count(",") > 1):
        text = text.replace(",", "")
    elif "." not in text and text.count(",") == 1:
        text = text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def read_size_cell(text: str) -> float | None:
    """Read a size, which may be written as a percentage.

    Args:
        text: The cell as written.

    Returns:
        The number, or ``None`` when the cell is not a number or percentage.

    Examples:
        >>> read_size_cell("50%"), read_size_cell("5 km")
        (50.0, None)
    """
    return read_cell(text.strip().removesuffix("%"))


@dataclass(frozen=True)
class PointReport:
    """The rows of a symbol map's data that will not be drawn.

    Rows are counted from 1, the first row below the column names.

    Attributes:
        unreadable_coordinates: Rows with a blank latitude or longitude, or one
            that is not a number.
        impossible_coordinates: Rows with a latitude outside -90 to 90 or a
            longitude outside -180 to 180. The two are often swapped.
        hidden_sizes: Rows whose size is blank, not a number, 0 or below zero.
            Arrow maps draw negative numbers, so those are not listed for them.
        outside_basemap: Rows outside the rectangle around the base map. This is
            a hint only: a base map's projection can leave out more places.
        cannot_check: Why the columns could not be checked, or ``None``.
        cannot_check_sizes: Why the sizes were not checked, or ``None``.
        cannot_check_bounds: Why the rows could not be compared with the base
            map, or ``None``.

    Examples:
        >>> PointReport().impossible_coordinates
        []
    """

    unreadable_coordinates: list[int] = field(default_factory=list)
    impossible_coordinates: list[int] = field(default_factory=list)
    hidden_sizes: list[int] = field(default_factory=list)
    outside_basemap: list[int] = field(default_factory=list)
    cannot_check: str | None = None
    cannot_check_sizes: str | None = None
    cannot_check_bounds: str | None = None


@dataclass
class PointCheck:
    """Looks through the rows of a symbol map for ones that will not be drawn.

    Attributes:
        rows: The latitude, longitude and size of each row, as written. The size
            is ``None`` when sizes are not to be checked.
        negatives_drawn: Whether sizes below zero are drawn, as on arrow maps.
        sizes_are_numbers: Whether the size column is declared as numbers, so
            Datawrapper cannot take it for text.

    Examples:
        >>> PointCheck([("59.9", "10.7", "0")]).run().hidden_sizes
        [1]
    """

    rows: Sequence[tuple[str, str, str | None]]
    negatives_drawn: bool = False
    sizes_are_numbers: bool = False

    def run(
        self, client: Datawrapper | None = None, basemap: str | None = None
    ) -> PointReport:
        """List the rows that will not be drawn.

        Args:
            client: The API client to ask for the base map's edges with. Leave it
                out to check nothing that needs the network.
            basemap: Datawrapper's name for the base map, needed with a client.

        Returns:
            The report.

        Raises:
            FailedRequestError: If Datawrapper answers with an error other than
                not found.

        Examples:
            >>> PointCheck([("120", "45", None)]).run().impossible_coordinates
            [1]
        """
        unreadable: list[int] = []
        impossible: list[int] = []
        hidden: list[int] = []
        places: list[tuple[int, float, float]] = []
        for number, (latitude, longitude, size) in enumerate(self.rows, start=1):
            north, east = read_cell(latitude), read_cell(longitude)
            if north is None or east is None:
                unreadable.append(number)
            elif not (-90 <= north <= 90 and -180 <= east <= 180):
                impossible.append(number)
            else:
                places.append((number, north, east))
            if size is None:
                continue
            value = read_size_cell(size)
            if value is None or value == 0 or (value < 0 and not self.negatives_drawn):
                hidden.append(number)
        sizes_reason: str | None = None
        written = [size for *_, size in self.rows if size is not None and size.strip()]
        unread = all(read_size_cell(size) is None for size in written)
        if written and unread and not self.sizes_are_numbers:
            hidden = []
            sizes_reason = (
                "no size is a plain number or percentage, so Datawrapper likely reads "
                "the column as text and draws every row at the same size"
            )
        outside: list[int] = []
        reason: str | None = None
        if client is not None and basemap is not None:
            bounds = self._bounds(client, basemap)
            if isinstance(bounds, str):
                reason = bounds
            else:
                west, south, east_edge, north_edge = bounds
                for number, north, east in places:
                    # Some rectangles run across the line where longitude wraps.
                    across = (
                        west <= east <= east_edge
                        if west <= east_edge
                        else east >= west or east <= east_edge
                    )
                    if not (across and south <= north <= north_edge):
                        outside.append(number)
        return PointReport(
            unreadable_coordinates=unreadable,
            impossible_coordinates=impossible,
            hidden_sizes=hidden,
            cannot_check_sizes=sizes_reason,
            outside_basemap=outside,
            cannot_check_bounds=reason,
        )

    @staticmethod
    def _bounds(
        client: Datawrapper, basemap: str
    ) -> tuple[float, float, float, float] | str:
        """Get the rectangle around a base map from Datawrapper.

        Args:
            client: The API client to ask with.
            basemap: Datawrapper's name for the base map.

        Returns:
            The west, south, east and north edges in degrees, or why they could
            not be read.

        Raises:
            FailedRequestError: If Datawrapper answers with an error other than
                not found.

        Examples:
            >>> PointCheck._bounds(client, "us-states")  # doctest: +SKIP
        """
        if basemap == "custom_upload":
            return (
                "this map uses an uploaded base map, whose edges Datawrapper does "
                "not list"
            )
        try:
            reply = client.get_basemap(quote(basemap, safe=""))
        except FailedRequestError as error:
            if error.status_code == 404:
                return f"Datawrapper has no base map named {basemap!r}"
            raise
        try:
            (west, south), (east, north) = reply["meta"]["bounds"]
            return float(west), float(south), float(east), float(north)
        except (KeyError, TypeError, ValueError):
            return f"Datawrapper lists no edges for {basemap!r}"
