from pydantic import JsonValue

from datawrapper.charts.models.settings import JsonObject

from .base import BaseSerializer


class NegativeColor(BaseSerializer):
    """Utility class for serializing and deserializing negative color configuration.

    The Datawrapper API uses a nested object format for the negativeColor field:
    {
        "enabled": bool,
        "value": str  # hex color code like "#E31A1C"
    }

    But in our Python models, we use a simpler optional string format:
    - None = disabled
    - "#E31A1C" or any color string = enabled with that color

    This utility handles the conversion between these formats.
    """

    @staticmethod
    def serialize(color: str | int | None) -> JsonObject:
        """Convert an optional color to API nested object format.

        Args:
            color: The color, as text or a number from the theme's palette. None turns
                it off.

        Returns:
            Dictionary with "enabled" and "value" keys for the API

        Example:
            >>> NegativeColor.serialize("#FF0000")
            {'value': '#FF0000', 'enabled': True}
            >>> NegativeColor.serialize(0)
            {'value': 0, 'enabled': True}
            >>> NegativeColor.serialize(None)
            {'value': '', 'enabled': False}
        """
        return {
            "value": "" if color is None else color,
            "enabled": color is not None,
        }

    @staticmethod
    def deserialize(api_obj: JsonValue) -> str | int | None:
        """Convert API nested object format to an optional color.

        Args:
            api_obj: The API object with "enabled" and "value" keys, or None

        Returns:
            The color if enabled, None if disabled

        Example:
            >>> NegativeColor.deserialize({"enabled": True, "value": "#FF0000"})
            '#FF0000'
            >>> NegativeColor.deserialize({"enabled": True, "value": 3})
            3
            >>> print(NegativeColor.deserialize({"enabled": False, "value": "#E31A1C"}))
            None
            >>> print(NegativeColor.deserialize(None))
            None
        """
        if not isinstance(api_obj, dict):
            return None

        enabled = api_obj.get("enabled", False)
        color_value = api_obj.get("value", "")

        # Ignore anything that is not text or a number, which can only be bad API data
        if (
            not bool(enabled)
            or isinstance(color_value, bool)
            or not isinstance(color_value, str | int)
        ):
            return None
        return color_value
