"""Stacked bar chart implementation for Datawrapper API."""

from typing import Any, ClassVar, Literal

from pydantic import ConfigDict, Field

from .base import BaseChart
from .enums import DateFormat, NumberFormat, ReplaceFlagsType, ValueLabelMode
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
from .models.validators import choice_validator, pair_validator
from .serializers import (
    ColorCategory,
    CustomRange,
    CustomTicks,
    NegativeColor,
    ReplaceFlags,
)


class StackedBarChart(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A Pydantic model for the Datawrapper API's stacked bar chart."""

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        validate_assignment=True,
        validate_default=True,
        use_enum_values=True,
        json_schema_extra={
            "examples": [
                {
                    "chart-type": "d3-bars-stacked",
                    "title": "Share of Energy by Source",
                    "source_name": "Energy Agency",
                    "data": [
                        {"Country": "France", "Nuclear": 65, "Wind": 10, "Other": 25},
                        {"Country": "Germany", "Nuclear": 5, "Wind": 25, "Other": 70},
                        {"Country": "Spain", "Nuclear": 20, "Wind": 22, "Other": 58},
                    ],
                    "thick_bars": True,
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-bars-stacked"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-bars-stacked",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Whether to replace country codes with flags (use ReplaceFlagsType enum or raw string)
    replace_flags: ReplaceFlagsType | str = Field(
        default="off",
        alias="replace-flags",
        description="Whether to replace country codes with flags. Use ReplaceFlagsType enum for type safety or provide raw strings.",
    )

    check_replace_flags = choice_validator("replace_flags", enum=ReplaceFlagsType)

    #: Whether to use thick bars
    thick_bars: bool = Field(
        default=False,
        alias="thick-bars",
        description="Whether to use thick bars",
    )

    #: Reverse the order of the ranges
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Reverse the order of the ranges",
    )

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-label-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The date format (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="",
        alias="date-label-format",
        description="The date format. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: The field you want to use for the value labels
    range_value_labels: str = Field(
        default="",
        alias="range-value-labels",
        description="The field you want to use for the value labels",
    )

    #: Enables the legend
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Enables the legend",
    )

    #: How to place the over-bar labels (use ValueLabelMode enum or raw string)
    value_label_mode: ValueLabelMode | str = Field(
        default="left",
        alias="value-label-mode",
        description="How to place the over-bar labels. Use ValueLabelMode enum for type safety or provide raw strings.",
    )

    check_value_label_mode = choice_validator("value_label_mode", enum=ValueLabelMode)

    # Additional fields found in sample data

    #: Whether to display values as percentages
    stack_percentages: bool = Field(
        default=False,
        alias="stack-percentages",
        description="Whether to display values as percentages",
    )

    #: Whether to sort bars
    sort_bars: bool = Field(
        default=False,
        alias="sort-bars",
        description="Whether to sort bars",
    )

    #: Which column to sort by
    sort_by: str = Field(
        default="",
        alias="sort-by",
        description="Which column to sort by",
    )

    #: The base color (can be hex string or palette index)
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The base color (can be hex string or palette index)",
    )

    #: Whether to show a total at the end of each stack
    totals_labels: bool = Field(
        default=False,
        alias="totals-labels",
        description="Whether to show a total label for each stack",
    )

    #: Where the total label sits relative to its stack
    totals_labels_position: Literal["before", "after"] = Field(
        default="before",
        alias="totals-labels-position",
        description="Where the total label sits relative to its stack",
    )

    #: Whether to show value labels on the stacks
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to show value labels on the stacks",
    )

    #: When the value labels are visible
    value_label_visibility: Literal["always", "hover"] = Field(
        default="always",
        alias="value-label-visibility",
        description="When the value labels are visible: always, or only on hover",
    )

    #: Whether to show absolute values next to percentages
    stack_show_absolute: bool = Field(
        default=False,
        alias="stack-show-absolute",
        description="Whether to show absolute values next to percentages. Only has an effect when stack_percentages is on.",
    )

    #: On which side the labels are aligned
    label_alignment: Literal["left", "right"] = Field(
        default="left",
        alias="label-alignment",
        description="On which side the labels are aligned",
    )

    #: Whether to swap labels and values
    swap_labels: bool = Field(
        default=False,
        alias="swap-labels",
        description="Whether to swap labels and values",
    )

    #: Whether to show the group labels
    show_group_labels: bool = Field(
        default=True,
        alias="show-group-labels",
        description="Whether to show the group labels",
    )

    #: Whether to draw rules between the bars
    rules: bool = Field(
        default=False,
        alias="rules",
        description="Whether to draw rules between the bars",
    )

    #: Whether to stack the color key
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether to stack the color key. Only has an effect when the color key is shown.",
    )

    #: The custom range for the x axis
    custom_range: list[Any] | tuple[Any, Any] = Field(
        default_factory=lambda: ["", ""],
        alias="custom-range",
        description="The custom range for the x axis",
    )

    check_custom_range = pair_validator("custom_range")

    #: Whether or not to show the x grid
    force_grid: bool = Field(
        default=False,
        alias="force-grid",
        description="Whether or not to show the x grid",
    )

    #: Set custom grid lines
    custom_grid_lines: list[Any] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Set custom grid lines. Shown when the x grid is on.",
    )

    #: The position of the ticks
    tick_position: Literal["top", "bottom"] = Field(
        default="top", alias="tick-position", description="The position of the ticks"
    )

    #: The format of the axis labels (use DateFormat or NumberFormat enum or custom format strings)
    axis_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to use block labels
    block_labels: bool = Field(
        default=False,
        alias="block-labels",
        description="Whether to use block labels",
    )

    #: The negative color to use, if you want one
    negative_color: str | None = Field(
        default=None,
        alias="negative-color",
        description="The negative color to use, if you want one",
    )

    #: The column to use for grouping
    groups_column: str | None = Field(
        default=None,
        alias="groups-column",
        description="The column to use for grouping",
    )

    def serialize_model(self) -> dict[str, Any]:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model = super().serialize_model()

        # Add stacked bar specific properties to visualize section
        model["metadata"]["visualize"].update(
            {
                "reverse-order": self.reverse_order,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
                "range-value-labels": self.range_value_labels,
                "show-color-key": self.show_color_key,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                "group-by-column": self._serialize_group_by_column(
                    bool(self.groups_column)
                ),
                "thick": self.thick_bars,
                "replace-flags": ReplaceFlags.serialize(self.replace_flags),
                "value-label-mode": self.value_label_mode,
                "stack-percentages": self.stack_percentages,
                "sort-bars": self.sort_bars,
                "sort-by": self.sort_by,
                "base-color": self.base_color,
                "block-labels": self.block_labels,
                "totals-labels": self.totals_labels,
                "totals-labels-position": self.totals_labels_position,
                "show-value-labels": self.show_value_labels,
                "value-label-visibility": self.value_label_visibility,
                "stack-show-absolute": self.stack_show_absolute,
                "label-alignment": self.label_alignment,
                "swap-labels": self.swap_labels,
                "show-group-labels": self.show_group_labels,
                "rules": self.rules,
                "stack-color-legend": self.stack_color_legend,
                "custom-range": CustomRange.serialize(self.custom_range),
                "force-grid": self.force_grid,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                "axis-label-format": self.axis_label_format,
                "negativeColor": NegativeColor.serialize(self.negative_color),
            }
        )

        # Add annotations
        model["metadata"]["visualize"].update(self._serialize_annotations())

        # Add the groups column to the axes, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            {"groups": self.groups_column} if self.groups_column else {},
            modelled=("groups",),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: dict[str, Any]) -> dict[str, Any]:
        """Parse Datawrapper API response including stacked bar specific fields.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the StackedBarChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Extract stacked bar specific sections
        metadata = api_response.get("metadata", {})
        visualize = metadata.get("visualize", {})
        axes = metadata.get("axes", {})

        # Parse stacked bar specific fields
        if "reverse-order" in visualize:
            init_data["reverse_order"] = visualize["reverse-order"]

        # Parse color-category using utility
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]
        init_data["category_labels"] = color_data["category_labels"]
        init_data["category_order"] = color_data["category_order"]
        init_data.update(cls._deserialize_color_by_column(visualize))
        init_data.update(cls._deserialize_group_by_column(visualize))

        if "range-value-labels" in visualize:
            init_data["range_value_labels"] = visualize["range-value-labels"]
        if "show-color-key" in visualize:
            init_data["show_color_key"] = visualize["show-color-key"]
        if "value-label-format" in visualize:
            init_data["value_label_format"] = visualize["value-label-format"]
        if "date-label-format" in visualize:
            init_data["date_label_format"] = visualize["date-label-format"]
        if "thick" in visualize:
            init_data["thick_bars"] = visualize["thick"]

        # Parse replace-flags using utility
        if "replace-flags" in visualize:
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize["replace-flags"]
            )

        if "value-label-mode" in visualize:
            init_data["value_label_mode"] = visualize["value-label-mode"]
        if "stack-percentages" in visualize:
            init_data["stack_percentages"] = visualize["stack-percentages"]
        if "sort-bars" in visualize:
            init_data["sort_bars"] = visualize["sort-bars"]
        if "sort-by" in visualize:
            init_data["sort_by"] = visualize["sort-by"]
        if "base-color" in visualize:
            init_data["base_color"] = visualize["base-color"]
        if "block-labels" in visualize:
            init_data["block_labels"] = visualize["block-labels"]
        if "totals-labels" in visualize:
            init_data["totals_labels"] = visualize["totals-labels"]
        if "totals-labels-position" in visualize:
            init_data["totals_labels_position"] = visualize["totals-labels-position"]
        if "show-value-labels" in visualize:
            init_data["show_value_labels"] = visualize["show-value-labels"]
        if "value-label-visibility" in visualize:
            init_data["value_label_visibility"] = visualize["value-label-visibility"]
        if "stack-show-absolute" in visualize:
            init_data["stack_show_absolute"] = visualize["stack-show-absolute"]
        if "label-alignment" in visualize:
            init_data["label_alignment"] = visualize["label-alignment"]
        if "swap-labels" in visualize:
            init_data["swap_labels"] = visualize["swap-labels"]
        if "show-group-labels" in visualize:
            init_data["show_group_labels"] = visualize["show-group-labels"]
        if "rules" in visualize:
            init_data["rules"] = visualize["rules"]
        if "stack-color-legend" in visualize:
            init_data["stack_color_legend"] = visualize["stack-color-legend"]
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        if "force-grid" in visualize:
            init_data["force_grid"] = visualize["force-grid"]
        # Custom grid lines come as a comma-separated string
        if visualize.get("custom-grid-lines"):
            init_data["custom_grid_lines"] = CustomTicks.deserialize(
                str(visualize["custom-grid-lines"])
            )
        if "tick-position" in visualize:
            init_data["tick_position"] = visualize["tick-position"]
        # Datawrapper saves "no format" as null
        if visualize.get("axis-label-format") is not None:
            init_data["axis_label_format"] = visualize["axis-label-format"]

        # Parse negativeColor
        if "negativeColor" in visualize:
            init_data["negative_color"] = NegativeColor.deserialize(
                visualize["negativeColor"]
            )

        # Parse groups column from axes
        if isinstance(axes, dict) and "groups" in axes:
            init_data["groups_column"] = axes["groups"]

        init_data.update(cls._deserialize_annotations(visualize))

        return init_data
