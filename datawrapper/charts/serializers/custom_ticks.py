import math
from collections.abc import Sequence

from pydantic import JsonValue

from .base import BaseSerializer


class CustomTicks(BaseSerializer):
    """Utility class for serializing and deserializing custom tick marks."""

    @staticmethod
    def serialize(ticks: Sequence[JsonValue]) -> str:
        """Convert list of ticks to comma-separated string for API.

        Args:
            ticks: List of tick values (can be numbers, strings, or mixed)

        Returns:
            Comma-separated string representation of ticks

        Example:
            >>> CustomTicks.serialize([0, 10, 20, 30])
            '0,10,20,30'
            >>> CustomTicks.serialize(["2020", "2021", "2022"])
            '2020,2021,2022'
        """
        return ",".join(str(tick) for tick in ticks)

    @staticmethod
    def has_ticks(saved: JsonValue) -> bool:
        """Say whether a saved setting holds any ticks to read.

        Datawrapper may save a lone tick as a number, and 0 is a real tick.

        Args:
            saved: The value Datawrapper saved.

        Returns:
            ``False`` when nothing was saved or it is empty, else ``True``.

        Example:
            >>> CustomTicks.has_ticks(0), CustomTicks.has_ticks("")
            (True, False)
        """
        return saved is not False and saved not in (None, "", [], {})

    @staticmethod
    def deserialize(ticks_str: str) -> list[int | float | str]:
        """Parse comma-separated string to list of ticks from API.

        An entry becomes a number only when writing that number back gives the
        very same text. So ``"20"`` becomes the int 20 and ``"1.5"`` the float
        1.5, but ``"150e3"``, ``"1.50"`` and ``"1_000"`` stay text, exactly as
        Datawrapper saved them. This keeps a chart read from Datawrapper and
        saved again the same as the original. Spaces around an entry are
        dropped, and a blank entry stays an empty string.

        Args:
            ticks_str: Comma-separated string of tick values

        Returns:
            List of tick values (ints, floats or strings)

        Example:
            >>> CustomTicks.deserialize("0,10,20,30")
            [0, 10, 20, 30]
            >>> CustomTicks.deserialize("2020,2021,2022")
            [2020, 2021, 2022]
            >>> CustomTicks.deserialize("0.5, 1.5, low, ")
            [0.5, 1.5, 'low', '']
            >>> CustomTicks.deserialize("0, 150e3, 1.50")
            [0, '150e3', '1.50']
            >>> CustomTicks.deserialize("")
            []
        """
        if not ticks_str:
            return []
        return [CustomTicks._read_one(x.strip()) for x in ticks_str.split(",")]

    @staticmethod
    def _read_one(text: str) -> int | float | str:
        """Read one entry as a number only if it is written the plain way.

        Args:
            text: One entry with no spaces around it.

        Returns:
            An int or float when writing it back gives ``text``, else ``text``.

        Example:
            >>> CustomTicks._read_one("42")
            42
            >>> CustomTicks._read_one("-0.25")
            -0.25
            >>> CustomTicks._read_one("1e6")
            '1e6'
        """
        for kind in (int, float):
            try:
                number = kind(text)
            except ValueError:
                continue
            if math.isfinite(number) and str(number) == text:
                return number
        return text
