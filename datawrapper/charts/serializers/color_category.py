from collections.abc import Mapping

from pydantic import JsonValue

from datawrapper.charts.models.settings import InitData, JsonObject, SettingsReader

from .base import BaseSerializer


class ColorCategory(BaseSerializer):
    """Utility class for serializing and deserializing color category structures."""

    @staticmethod
    def serialize(
        color_map: Mapping[str, str | int],
        category_labels: dict[str, str] | None = None,
        category_order: list[str] | None = None,
        exclude_from_key: list[str] | None = None,
    ) -> JsonObject:
        """Convert color category data to API format.

        Args:
            color_map: Mapping of layer names to colors (hex text or a palette number)
            category_labels: Optional mapping of category names to display labels
            category_order: Optional list defining category order in chart and legend
            exclude_from_key: Optional list of columns to exclude from color key

        Returns:
            Dictionary in API format with 'map' and optional additional fields

        Example:
            >>> ColorCategory.serialize({"A": "#ff0000", "B": "#00ff00"})
            {'map': {'A': '#ff0000', 'B': '#00ff00'}}
            >>> ColorCategory.serialize(
            ...     {"A": "#ff0000"},
            ...     category_labels={"A": "Category A"},
            ...     category_order=["A", "B"],
            ...     exclude_from_key=[],
            ... )
            {'map': {'A': '#ff0000'}, 'excludeFromKey': [], 'categoryLabels': {'A': 'Category A'}, 'categoryOrder': ['A', 'B']}
        """
        result: JsonObject = {"map": JsonObject(color_map)}

        # Only include excludeFromKey if explicitly provided (not None)
        if exclude_from_key is not None:
            result["excludeFromKey"] = list[JsonValue](exclude_from_key)

        # Only include category_labels and category_order if they're non-empty
        if category_labels not in (None, {}):
            result["categoryLabels"] = JsonObject(category_labels)
        if category_order not in (None, []):
            result["categoryOrder"] = list[JsonValue](category_order)

        return result

    @staticmethod
    def deserialize(color_category_obj: JsonValue) -> InitData:
        """Parse color category data from API format.

        Args:
            color_category_obj: The color-category object from API response

        Returns:
            Dictionary with keys: color_category, category_labels, category_order, exclude_from_color_key

        Example:
            >>> ColorCategory.deserialize({"map": {"A": "#ff0000"}})
            {'color_category': {'A': '#ff0000'}, 'category_labels': {}, 'category_order': [], 'exclude_from_color_key': []}
            >>> ColorCategory.deserialize(None)
            {'color_category': {}, 'category_labels': {}, 'category_order': [], 'exclude_from_color_key': []}
        """
        reader = SettingsReader(color_category_obj)
        return {
            "color_category": reader.get_dict("map", {}),
            "category_labels": reader.get_dict("categoryLabels", {}),
            "category_order": reader.get_list("categoryOrder", []),
            "exclude_from_color_key": reader.get_list("excludeFromKey", []),
        }
