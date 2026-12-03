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
    def deserialize(ticks_str: str) -> list[int | float | str]:
        """Parse comma-separated string to list of ticks from API.

        Each tick is read as a number when it is one: a whole number becomes an
        ``int`` and any other number a ``float``. Text stays a string, and a
        blank entry stays an empty string.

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
            >>> CustomTicks.deserialize("")
            []
        """
        if not ticks_str:
            return []

        result: list[int | float | str] = []
        for x in ticks_str.split(","):
            x = x.strip()
            if not x:
                result.append(x)
                continue
            try:
                # Try to read it as a number
                num = float(x)
                # If it's a whole number, convert to int
                if num.is_integer():
                    result.append(int(num))
                else:
                    result.append(num)
            except ValueError:
                # Keep as string if conversion fails
                result.append(x)
        return result
