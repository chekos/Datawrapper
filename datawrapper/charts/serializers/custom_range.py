import math
from typing import Any

from .base import BaseSerializer


class CustomRange(BaseSerializer):
    """Utility class for serializing and deserializing custom axis ranges."""

    @staticmethod
    def serialize(range_values: list[Any] | tuple[Any, Any]) -> list[Any]:
        """Convert range values to API format.

        Args:
            range_values: List or tuple of [min, max] values

        Returns:
            List of two values for the API. ``None`` or an empty list gives a blank
            pair, ``["", ""]``.

        Raises:
            ValueError: If the values are given but are not exactly two.

        Example:
            >>> CustomRange.serialize([0, 100])
            [0, 100]
            >>> CustomRange.serialize(["", ""])
            ['', '']
            >>> CustomRange.serialize([0, ""])
            [0, '']
            >>> CustomRange.serialize(None)
            ['', '']
            >>> CustomRange.serialize([1, 2, 3])
            Traceback (most recent call last):
            ...
            ValueError: A custom range needs exactly two values, got 3: [1, 2, 3]
        """
        if not range_values:
            return ["", ""]
        if len(range_values) != 2:
            raise ValueError(
                f"A custom range needs exactly two values, got {len(range_values)}: "
                f"{list(range_values)}"
            )

        result = []
        for value in range_values:
            # Keep empty strings as-is
            if value == "":
                result.append("")
            else:
                result.append(value)

        return result

    @staticmethod
    def deserialize(range_values: list[Any] | None) -> list[Any]:
        """Parse range values from API format.

        Attempts to convert numeric strings to numbers, while preserving
        empty strings and non-numeric values. Text that Python reads as a
        special float, such as "nan" or "inf", stays text.

        Note:
            Text that looks like a number is read back as a number, so an axis
            limit saved as the text ``"2020"`` comes back as the number ``2020``,
            and saving it again sends the number. Datawrapper draws the same
            axis either way, but the saved value is not identical. Whether to
            keep this behavior is left to the maintainer.

        Args:
            range_values: List from API response

        Returns:
            List of (min, max) values with proper types

        Example:
            >>> CustomRange.deserialize([0, 100])
            [0, 100]
            >>> CustomRange.deserialize(["0", "100"])
            [0, 100]
            >>> CustomRange.deserialize(["", ""])
            ['', '']
            >>> CustomRange.deserialize([0, ""])
            [0, '']
            >>> CustomRange.deserialize(None)
            ['', '']
            >>> CustomRange.deserialize(["nan", "inf"])
            ['nan', 'inf']
            >>> CustomRange.deserialize(["2020", "2024"])
            [2020, 2024]
        """
        if not range_values or len(range_values) == 0:
            return ["", ""]

        result: list[Any] = []
        for value in range_values:
            # Keep empty strings as-is
            if value == "":
                result.append("")
            # Try to convert strings to numbers
            elif isinstance(value, str):
                try:
                    num = float(value)
                    if not math.isfinite(num):
                        # "nan" and "inf" are words, not axis limits
                        result.append(value)
                        continue
                    # If it's a whole number, convert to int
                    if num.is_integer():
                        result.append(int(num))
                    else:
                        result.append(num)
                except ValueError:
                    # Keep as string if conversion fails
                    result.append(value)
            else:
                # Keep numbers and other types as-is
                result.append(value)

        # Pad with empty strings if we have fewer than 2 values
        while len(result) < 2:
            result.append("")

        return result[:2]  # Return only first 2 values
