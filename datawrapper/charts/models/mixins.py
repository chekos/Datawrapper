"""Mixin classes for shared chart visualization patterns."""

from collections.abc import Sequence
from typing import Any

from pydantic import Field, field_validator

from datawrapper.charts.enums import DateFormat, GridDisplay, NumberFormat
from datawrapper.charts.serializers import CustomRange, CustomTicks, ModelListSerializer

from .range_annotations import RangeAnnotation
from .settings import InitData, JsonObject, SettingsReader
from .text_annotations import StoredConnectorTextAnnotation, TextAnnotation


class GridDisplayMixin:
    """Mixin for charts that support grid display configuration.

    Provides x_grid and y_grid fields for controlling grid line visibility,
    along with serialization/deserialization methods.

    Default values:
    - x_grid: "off" (no vertical grid lines by default)
    - y_grid: "on" (horizontal grid lines shown by default)

    A grid setting can be given as a ``GridDisplay`` value, as text such as
    ``"on"``, or as a boolean for backwards compatibility. When saving to the
    API:
    - True → "on"
    - False → "off"
    - A ``GridDisplay`` value or text is sent as its text value

    When reading from the API, the value is kept exactly as Datawrapper sent it
    (for example "on" stays "on"; it is not turned into True).
    """

    #: X-axis grid display setting. Controls vertical grid lines.
    x_grid: GridDisplay | str | bool | None = Field(
        default="off",
        description="X-axis grid display setting. Controls vertical grid lines.",
    )
    #: Y-axis grid display setting. Controls horizontal grid lines.
    y_grid: GridDisplay | str | bool | None = Field(
        default="on",
        description="Y-axis grid display setting. Controls horizontal grid lines.",
    )

    def _serialize_grid_config(self) -> JsonObject:
        """Serialize grid configuration to API format.

        Handles conversion of boolean values to "on"/"off" strings for backwards compatibility.

        Returns:
            dict: Grid configuration in API format with keys:
                - x-grid: X-axis grid display setting
                - y-grid: Y-axis grid display setting
        """
        result: JsonObject = {}
        if self.x_grid is not None:
            # Handle boolean values for backwards compatibility
            if isinstance(self.x_grid, bool):
                result["x-grid"] = "on" if self.x_grid else "off"
            elif isinstance(self.x_grid, GridDisplay):
                result["x-grid"] = self.x_grid.value
            else:
                result["x-grid"] = self.x_grid
        if self.y_grid is not None:
            # Handle boolean values for backwards compatibility
            if isinstance(self.y_grid, bool):
                result["y-grid"] = "on" if self.y_grid else "off"
            elif isinstance(self.y_grid, GridDisplay):
                result["y-grid"] = self.y_grid.value
            else:
                result["y-grid"] = self.y_grid
        return result

    @classmethod
    def _deserialize_grid_config(cls, visualize: JsonObject) -> InitData:
        """Deserialize grid configuration from API format.

        Preserves original API values without conversion.

        Args:
            visualize: The visualize section from API response

        Returns:
            dict: Grid configuration in Python format with keys:
                - x_grid: X-axis grid display setting (preserves API type)
                - y_grid: Y-axis grid display setting (preserves API type)
        """
        reader = SettingsReader(visualize)
        result: InitData = {}
        if reader.has("x-grid"):
            result["x_grid"] = reader.get("x-grid")
        if reader.has("y-grid"):
            result["y_grid"] = reader.get("y-grid")
        return result


class GridFormatMixin:
    """Mixin for charts that support grid label formatting.

    Provides x_grid_format and y_grid_format fields for controlling how grid labels
    are displayed, along with serialization/deserialization methods.

    Used by: LineChart, AreaChart, ColumnChart, MultipleColumnChart
    """

    #: Format string for X-axis grid labels. Supports date and number formats.
    x_grid_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        description="Format string for X-axis grid labels. Supports date and number formats.",
    )
    #: Format string for Y-axis grid labels. Supports number formats.
    y_grid_format: NumberFormat | str | None = Field(
        default=None,
        description="Format string for Y-axis grid labels. Supports number formats.",
    )

    def _serialize_grid_format(self) -> JsonObject:
        """Serialize grid format configuration to API format.

        Returns:
            dict: Grid format configuration in API format with keys:
                - x-grid-format: X-axis grid label format
                - y-grid-format: Y-axis grid label format
        """
        result: JsonObject = {}
        if self.x_grid_format is not None:
            result["x-grid-format"] = (
                self.x_grid_format.value
                if isinstance(self.x_grid_format, (DateFormat, NumberFormat))
                else self.x_grid_format
            )
        if self.y_grid_format is not None:
            result["y-grid-format"] = (
                self.y_grid_format.value
                if isinstance(self.y_grid_format, NumberFormat)
                else self.y_grid_format
            )
        return result

    @classmethod
    def _deserialize_grid_format(cls, visualize: JsonObject) -> InitData:
        """Deserialize grid format configuration from API format.

        Args:
            visualize: The visualize section from API response

        Returns:
            dict: Grid format configuration in Python format with keys:
                - x_grid_format: X-axis grid label format
                - y_grid_format: Y-axis grid label format
        """
        reader = SettingsReader(visualize)
        result: InitData = {}
        if reader.has("x-grid-format"):
            result["x_grid_format"] = reader.get("x-grid-format")
        if reader.has("y-grid-format"):
            result["y_grid_format"] = reader.get("y-grid-format")
        return result


class CustomRangeMixin:
    """Mixin for charts that support custom axis ranges.

    Provides custom_range_x and custom_range_y fields for setting explicit min/max
    values for axes, along with serialization/deserialization methods.
    """

    # Kept as Any: axis limits may be numbers, numpy numbers or dates, and a
    # JSON-only type would reject the numpy numbers and dates accepted today.
    #: Custom range for X-axis as [min, max]. Overrides automatic range calculation.
    custom_range_x: list[Any] | tuple[Any, Any] | None = Field(
        default=None,
        description="Custom range for X-axis as [min, max]. Overrides automatic range calculation.",
    )
    #: Custom range for Y-axis as [min, max]. Overrides automatic range calculation.
    custom_range_y: list[Any] | tuple[Any, Any] | None = Field(
        default=None,
        description="Custom range for Y-axis as [min, max]. Overrides automatic range calculation.",
    )

    def _serialize_custom_range(self) -> JsonObject:
        """Serialize custom range configuration to API format.

        Returns:
            dict: Custom range configuration in API format with keys:
                - custom-range-x: X-axis custom range [min, max]
                - custom-range-y: Y-axis custom range [min, max]
        """
        result: JsonObject = {}
        if self.custom_range_x is not None:
            result["custom-range-x"] = CustomRange.serialize(self.custom_range_x)
        if self.custom_range_y is not None:
            result["custom-range-y"] = CustomRange.serialize(self.custom_range_y)
        return result

    @classmethod
    def _deserialize_custom_range(cls, visualize: JsonObject) -> InitData:
        """Deserialize custom range configuration from API format.

        Args:
            visualize: The visualize section from API response

        Returns:
            dict: Custom range configuration in Python format with keys:
                - custom_range_x: X-axis custom range [min, max]
                - custom_range_y: Y-axis custom range [min, max]
        """
        reader = SettingsReader(visualize)
        result: InitData = {}
        if reader.has("custom-range-x"):
            result["custom_range_x"] = CustomRange.deserialize(
                reader.get("custom-range-x")
            )
        if reader.has("custom-range-y"):
            result["custom_range_y"] = CustomRange.deserialize(
                reader.get("custom-range-y")
            )
        return result


class CustomTicksMixin:
    """Mixin for charts that support custom tick marks.

    Provides custom_ticks_x and custom_ticks_y fields for setting explicit tick mark
    positions on axes, along with serialization/deserialization methods.
    """

    # Kept as Any for the same reason as the custom ranges above.
    #: Custom tick mark positions for X-axis. List of values where ticks should appear.
    custom_ticks_x: list[Any] | None = Field(
        default=None,
        description="Custom tick mark positions for X-axis. List of values where ticks should appear.",
    )
    #: Custom tick mark positions for Y-axis. List of values where ticks should appear.
    custom_ticks_y: list[Any] | None = Field(
        default=None,
        description="Custom tick mark positions for Y-axis. List of values where ticks should appear.",
    )

    def _serialize_custom_ticks(self) -> JsonObject:
        """Serialize custom ticks configuration to API format.

        Returns:
            dict: Custom ticks configuration in API format with keys:
                - custom-ticks-x: X-axis custom tick positions
                - custom-ticks-y: Y-axis custom tick positions
        """
        result: JsonObject = {}
        if self.custom_ticks_x is not None:
            result["custom-ticks-x"] = CustomTicks.serialize(self.custom_ticks_x)
        if self.custom_ticks_y is not None:
            result["custom-ticks-y"] = CustomTicks.serialize(self.custom_ticks_y)
        return result

    @classmethod
    def _deserialize_custom_ticks(cls, visualize: JsonObject) -> InitData:
        """Deserialize custom ticks configuration from API format.

        Args:
            visualize: The visualize section from API response

        Returns:
            dict: Custom ticks configuration in Python format with keys:
                - custom_ticks_x: X-axis custom tick positions
                - custom_ticks_y: Y-axis custom tick positions
        """
        reader = SettingsReader(visualize)
        result: InitData = {}
        if reader.has("custom-ticks-x"):
            result["custom_ticks_x"] = CustomTicks.deserialize(
                reader.get_str("custom-ticks-x", "")
            )
        if reader.has("custom-ticks-y"):
            result["custom_ticks_y"] = CustomTicks.deserialize(
                reader.get_str("custom-ticks-y", "")
            )
        return result


class AnnotationsMixin:
    """Mixin for charts that support text and range annotations.

    Provides text_annotations and range_annotations fields for adding annotations
    to charts, along with serialization/deserialization methods.

    Supports custom annotation classes via optional parameters in helper methods,
    allowing MultipleColumnChart to use its custom annotation subclasses while
    other charts use the base classes.

    Used by: LineChart, AreaChart, ColumnChart, MultipleColumnChart, BarChart, ScatterPlot
    """

    # dict[Any, Any], not JsonObject: a typed dictionary changes which side of the
    # union pydantic picks, and the round-trip changes. Kept as it was.
    #: A list of text annotations to display on the chart
    text_annotations: Sequence[TextAnnotation | dict[Any, Any]] = Field(
        default_factory=list,
        alias="text-annotations",
        description="A list of text annotations to display on the chart",
    )
    #: A list of range annotations to display on the chart
    range_annotations: Sequence[RangeAnnotation | dict[Any, Any]] = Field(
        default_factory=list,
        alias="range-annotations",
        description="A list of range annotations to display on the chart",
    )

    def _serialize_annotations(
        self,
        text_annotation_class: type[TextAnnotation] = TextAnnotation,
        range_annotation_class: type[RangeAnnotation] = RangeAnnotation,
    ) -> JsonObject:
        """Serialize annotations to API format.

        Uses ModelListSerializer to serialize annotation lists without generating IDs.
        Datawrapper handles ID generation server-side.

        Args:
            text_annotation_class: The class to use for text annotations (default: TextAnnotation)
            range_annotation_class: The class to use for range annotations (default: RangeAnnotation)

        Returns:
            dict: Annotations in API format with keys:
                - text-annotations: List of text annotation dicts (always present, may be empty)
                - range-annotations: List of range annotation dicts (always present, may be empty)
        """
        result: JsonObject = {}

        # Always include annotation keys, even when empty
        result["text-annotations"] = (
            ModelListSerializer.serialize(self.text_annotations, text_annotation_class)
            if self.text_annotations
            else []
        )

        result["range-annotations"] = (
            ModelListSerializer.serialize(
                self.range_annotations, range_annotation_class
            )
            if self.range_annotations
            else []
        )

        return result

    @classmethod
    def _deserialize_annotations(
        cls,
        visualize: JsonObject,
        text_annotation_class: type[TextAnnotation] = TextAnnotation,
        range_annotation_class: type[RangeAnnotation] = RangeAnnotation,
    ) -> InitData:
        """Deserialize annotations from API format.

        Args:
            visualize: The visualize section from API response
            text_annotation_class: The class to use for text annotations (default: TextAnnotation)
            range_annotation_class: The class to use for range annotations (default: RangeAnnotation)

        Returns:
            dict: Annotations in Python format with keys:
                - text_annotations: List of text annotation dicts with 'id' field
                - range_annotations: List of range annotation dicts with 'id' field
        """
        reader = SettingsReader(visualize)
        result: InitData = {}

        if reader.has("text-annotations"):
            result["text_annotations"] = text_annotation_class.deserialize_model(
                reader.get_entries("text-annotations")
            )

        if reader.has("range-annotations"):
            result["range_annotations"] = range_annotation_class.deserialize_model(
                reader.get_entries("range-annotations")
            )

        return result


class StoredConnectorAnnotationsMixin(AnnotationsMixin):
    """Annotations that keep a switched-off connector line as stored.

    Works like ``AnnotationsMixin``, but text annotations are
    ``StoredConnectorTextAnnotation`` objects, so a connector line that
    Datawrapper stores as switched off is read and written back unchanged.

    Used by: AreaChart, ScatterPlot. Pass ``text_annotation_class=StoredConnectorTextAnnotation``
    to ``_serialize_annotations()`` and ``_deserialize_annotations()``.
    """

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(cls, v: Sequence[object]) -> list[object]:
        """Turn dict annotations into ``StoredConnectorTextAnnotation`` objects.

        Args:
            v: Annotation objects or dicts.

        Returns:
            A list of annotation objects. Objects are kept as they are.
        """
        return [
            StoredConnectorTextAnnotation(**item) if isinstance(item, dict) else item
            for item in v or []
        ]


class ColorByColumnMixin:
    """Mixin for charts that can color their data by a column.

    Datawrapper stores whether the colors come from a column in
    ``color-by-column``, separately from the ``color-category`` map of custom
    colors. A chart can have a color map and still have the flag off, and turning
    it on changes how the chart is drawn, so the flag is kept as it was read.

    When it is not set, the flag is on if the chart has a color map, as before.
    """

    #: Whether the colors come from a column of the data. When not set, it is on if the
    #: chart has a color map.
    color_by_column: bool | None = Field(
        default=None,
        description=(
            "Whether the colors come from a column of the data. When not set, "
            "it is on if the chart has a color map."
        ),
    )

    def _serialize_color_by_column(self, has_color_map: bool) -> bool:
        """Work out the value of ``color-by-column`` to write.

        Args:
            has_color_map: Whether the chart has a map of custom colors, which
                decides the flag when ``color_by_column`` is not set.

        Returns:
            ``color_by_column`` when it is set, otherwise ``has_color_map``.

        Examples:
            >>> class Chart(ColorByColumnMixin):
            ...     color_by_column = None
            >>> Chart()._serialize_color_by_column(True)
            True
            >>> Chart.color_by_column = False
            >>> Chart()._serialize_color_by_column(True)
            False
        """
        if self.color_by_column is not None:
            return self.color_by_column
        return has_color_map

    @staticmethod
    def _deserialize_color_by_column(visualize: JsonObject) -> InitData:
        """Read ``color-by-column`` from the API's visualize settings.

        Args:
            visualize: The ``visualize`` section of the chart's metadata.

        Returns:
            ``{"color_by_column": value}`` when the flag is a true or false value,
            otherwise an empty dict.

        Examples:
            >>> ColorByColumnMixin._deserialize_color_by_column(
            ...     {"color-by-column": False}
            ... )
            {'color_by_column': False}
            >>> ColorByColumnMixin._deserialize_color_by_column({})
            {}
        """
        value = SettingsReader(visualize).get_bool("color-by-column")
        return {} if value is None else {"color_by_column": value}


class GroupByColumnMixin:
    """Mixin for charts that can group their data by a column.

    Datawrapper stores the grouping column in ``axes.groups`` and, separately,
    whether grouping is on in ``group-by-column``. A chart can have a grouping
    column chosen and grouping switched off, and switching it on changes how the
    chart is drawn, so the flag is kept as it was read.

    When it is not set, grouping is on if a grouping column is set, as before.
    """

    #: Whether the data is grouped by the grouping column. When not set, it is on if a
    #: grouping column is set.
    group_by_column: bool | None = Field(
        default=None,
        description=(
            "Whether the data is grouped by the grouping column. When not set, "
            "it is on if a grouping column is set."
        ),
    )

    def _serialize_group_by_column(self, has_groups_column: bool) -> bool:
        """Work out the value of ``group-by-column`` to write.

        Args:
            has_groups_column: Whether a grouping column is set, which decides the
                flag when ``group_by_column`` is not set.

        Returns:
            ``group_by_column`` when it is set, otherwise ``has_groups_column``.

        Examples:
            >>> class Chart(GroupByColumnMixin):
            ...     group_by_column = None
            >>> Chart()._serialize_group_by_column(True)
            True
            >>> Chart.group_by_column = False
            >>> Chart()._serialize_group_by_column(True)
            False
        """
        if self.group_by_column is not None:
            return self.group_by_column
        return has_groups_column

    @staticmethod
    def _deserialize_group_by_column(visualize: JsonObject) -> InitData:
        """Read ``group-by-column`` from the API's visualize settings.

        Args:
            visualize: The ``visualize`` section of the chart's metadata.

        Returns:
            ``{"group_by_column": value}`` when the flag is a true or false value,
            otherwise an empty dict.

        Examples:
            >>> GroupByColumnMixin._deserialize_group_by_column(
            ...     {"group-by-column": False}
            ... )
            {'group_by_column': False}
            >>> GroupByColumnMixin._deserialize_group_by_column({})
            {}
        """
        value = SettingsReader(visualize).get_bool("group-by-column")
        return {} if value is None else {"group_by_column": value}


class CategoryLabelsOrderMixin:
    """Mixin for charts that can relabel and reorder the categories in the color key.

    Datawrapper stores these in the ``color-category`` setting, as
    ``categoryLabels`` and ``categoryOrder``. They are only written when they
    are not empty, so a chart that does not use them saves exactly what it did
    before.
    """

    #: Dictionary mapping category names to their display labels in the color legend
    category_labels: dict[str, str] = Field(
        default_factory=dict,
        alias="category-labels",
        description="Dictionary mapping category names to their display labels in the color legend",
    )

    #: List defining the order in which categories appear in the chart and legend
    category_order: list[str] = Field(
        default_factory=list,
        alias="category-order",
        description="List defining the order in which categories appear in the chart and legend",
    )
