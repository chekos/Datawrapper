"""Stacked bar chart implementation for Datawrapper API."""

from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import (
    DateFormat,
    NumberFormat,
    ReplaceFlagsType,
    ValueLabelAlignment,
    ValueLabelMode,
)
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
from .models.range_annotations import RowRangeAnnotation
from .models.settings import (
    InitData,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import RowTextAnnotation
from .models.validators import choice_validator, pair_validator
from .serializers import (
    ColorCategory,
    CustomRange,
    CustomTicks,
    NegativeColor,
    ReplaceFlags,
)


def _empty_range() -> list[int | float | str]:
    """Give the default axis range, two empty ends that let Datawrapper choose.

    Returns:
        A new list with two empty strings.

    Examples:
        >>> _empty_range()
        ['', '']
    """
    return ["", ""]


class StackedBarChart(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A stacked bar chart: how the total of each item splits into parts, as horizontal bars.

    Use it for shares or parts of a total across several items. To compare the parts
    themselves, use ``GroupedBarChart`` or ``SplitBarChart``. For change over time,
    use ``StackedColumnChart``.

    Data: One row per bar. The first column holds the labels, and every other column
    is one segment of the bar.
    """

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
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Turns country codes such as
    #: :de: into flags of this shape: 4x3, 1x1 or circle. With off, the codes stay as
    #: text. Use ReplaceFlagsType or the text
    replace_flags: ReplaceFlagsType | str = Field(
        default="off",
        alias="replace-flags",
        description="Turns country codes such as :de: into flags of this shape: 4x3, 1x1 or circle. With off, the codes stay as text. Use ReplaceFlagsType or the text",
    )

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[RowTextAnnotation | JsonObject]
    ) -> list[RowTextAnnotation]:
        """Turn dictionaries into ``RowTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``RowTextAnnotation``.

        Returns:
            The annotations, all as ``RowTextAnnotation`` objects.
        """
        return [
            RowTextAnnotation.model_validate(item) if isinstance(item, dict) else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[RowRangeAnnotation | JsonObject]
    ) -> list[RowRangeAnnotation]:
        """Turn dictionaries into ``RowRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``RowRangeAnnotation``.

        Returns:
            The annotations, all as ``RowRangeAnnotation`` objects.
        """
        return [
            RowRangeAnnotation.model_validate(item) if isinstance(item, dict) else item
            for item in v or []
        ]

    check_replace_flags = choice_validator("replace_flags", enum=ReplaceFlagsType)

    #: Whether to use thick bars
    thick_bars: bool = Field(
        default=False,
        alias="thick-bars",
        description="Whether to use thick bars",
    )

    #: Whether to flip the order of the rows, so the last one comes first
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to flip the order of the rows, so the last one comes first",
    )

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-label-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The format of category labels that are dates, such as YYYY. Use DateFormat
    #: or a custom format string
    date_label_format: DateFormat | str = Field(
        default="",
        alias="date-label-format",
        description="The format of category labels that are dates, such as YYYY. Use DateFormat or a custom format string",
    )

    #: Whether to show a key that says what each color stands for
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show a key that says what each color stands for",
    )

    #: How to place the over-bar labels (use ValueLabelMode enum or raw string)
    value_label_mode: ValueLabelMode | str = Field(
        default="left",
        alias="value-label-mode",
        description="How to place the over-bar labels. Use ValueLabelMode enum for type safety or provide raw strings.",
    )

    check_value_label_mode = choice_validator("value_label_mode", enum=ValueLabelMode)

    # Additional fields found in sample data

    #: Whether to stretch every bar to 100%, so the parts show shares instead of
    #: amounts
    stack_percentages: bool = Field(
        default=False,
        alias="stack-percentages",
        description="Whether to stretch every bar to 100%, so the parts show shares instead of amounts",
    )

    #: Whether to sort the bars by their value instead of keeping the order of the
    #: data
    sort_bars: bool = Field(
        default=False,
        alias="sort-bars",
        description="Whether to sort the bars by their value instead of keeping the order of the data",
    )

    #: Which column to sort by
    sort_by: str = Field(
        default="",
        alias="sort-by",
        description="Which column to sort by",
    )

    #: The color of everything without a color of its own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of everything without a color of its own: a palette number or a color such as #c71e1d",
    )

    #: Whether to show a total at the end of each stack
    totals_labels: bool = Field(
        default=False,
        alias="totals-labels",
        description="Whether to show a total label for each stack",
    )

    #: Where the total of each bar goes:
    #: before the bar or after its end
    totals_labels_position: Literal["before", "after"] = Field(
        default="before",
        alias="totals-labels-position",
        description="Where the total of each bar goes: before the bar or after its end",
    )

    #: Whether to write the number on each part of the bars
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to write the number on each part of the bars",
    )

    #: When the value labels are visible
    value_label_visibility: Literal["always", "hover"] = Field(
        default="always",
        alias="value-label-visibility",
        description="When the value labels are visible: always, or only on hover",
    )

    #: On which side the value labels are aligned (no visible effect is known)
    value_label_alignment: ValueLabelAlignment | str = Field(
        default="left",
        alias="value-label-alignment",
        description="On which side the value labels are aligned. Datawrapper saves it, but no visible effect on stacked bars is known. Not saved unless set.",
    )

    check_value_label_alignment = choice_validator(
        "value_label_alignment", enum=ValueLabelAlignment
    )

    #: Whether to show absolute values next to percentages
    stack_show_absolute: bool = Field(
        default=False,
        alias="stack-show-absolute",
        description="Whether to show absolute values next to percentages. Only has an effect when stack_percentages is on.",
    )

    #: Where category labels line up:
    #: left (at the edge of the chart) or right (next to the bars)
    label_alignment: Literal["left", "right"] = Field(
        default="left",
        alias="label-alignment",
        description="Where category labels line up: left (at the edge of the chart) or right (next to the bars)",
    )

    #: Whether to swap the places of the category labels and the value labels
    swap_labels: bool = Field(
        default=False,
        alias="swap-labels",
        description="Whether to swap the places of the category labels and the value labels",
    )

    #: Whether to show a heading above each group. Only matters when the rows are
    #: grouped by a column
    show_group_labels: bool = Field(
        default=True,
        alias="show-group-labels",
        description="Whether to show a heading above each group. Only matters when the rows are grouped by a column",
    )

    #: The rows to highlight, by name; the others are faded
    highlighted_series: list[str] = Field(
        default_factory=list,
        alias="highlighted-series",
        description="The rows to highlight, by name. The others are faded. Not saved unless set.",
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

    #: The lowest and highest values on the value axis, such as [0, 100]. An empty
    #: string at either end fits that end to the data
    custom_range: (
        list[int | float | str] | tuple[int | float | str, int | float | str]
    ) = Field(
        default_factory=_empty_range,
        alias="custom-range",
        description="The lowest and highest values on the value axis, such as [0, 100]. An empty string at either end fits that end to the data",
    )

    check_custom_range = pair_validator("custom_range")

    #: Whether to show the value axis grid even when value labels are shown.
    #: Without it, the grid is left out when the bars have labels
    force_grid: bool = Field(
        default=False,
        alias="force-grid",
        description="Whether to show the value axis grid even when value labels are shown. Without it, the grid is left out when the bars have labels",
    )

    #: Set custom grid lines
    custom_grid_lines: list[int | float | str] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Set custom grid lines. Shown when the x grid is on.",
    )

    #: Where the numbers of the value axis go:
    #: top (above the plot) or bottom (below it)
    tick_position: Literal["top", "bottom"] = Field(
        default="top",
        alias="tick-position",
        description="Where the numbers of the value axis go: top (above the plot) or bottom (below it)",
    )

    #: The format of the axis labels (use DateFormat or NumberFormat enum or custom format strings)
    axis_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to put each category label on its own line above its bar, which
    #: leaves more room for long labels
    block_labels: bool = Field(
        default=False,
        alias="block-labels",
        description="Whether to put each category label on its own line above its bar, which leaves more room for long labels",
    )

    #: The negative color to use, if you want one
    negative_color: str | int | None = Field(
        default=None,
        alias="negative-color",
        description="The negative color to use, if you want one (palette index or hex string)",
    )

    #: The column to use for grouping
    groups_column: str | None = Field(
        default=None,
        alias="groups-column",
        description="The column to use for grouping",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add stacked bar specific properties to visualize section
        visualize.update(
            {
                "reverse-order": self.reverse_order,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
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

        # Saved only when used, so other charts are saved as before
        self._write_when_used(
            visualize,
            "highlighted-series",
            "highlighted_series",
            list[JsonValue](self.highlighted_series),
        )
        self._write_when_used(
            visualize,
            "value-label-alignment",
            "value_label_alignment",
            self.value_label_alignment,
        )

        # Add annotations
        visualize.update(
            self._serialize_annotations(
                text_annotation_class=RowTextAnnotation,
                range_annotation_class=RowRangeAnnotation,
            )
        )

        # Add the groups column to the axes, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            {"groups": self.groups_column}
            if self.groups_column not in (None, "")
            else {},
            modelled=("groups",),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including stacked bar specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the StackedBarChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        # Custom grid lines come as a comma-separated string (a lone line may be
        # saved as a number, so the text of whatever is there is read)
        grid_lines = visualize.get("custom-grid-lines")

        init_data.update(
            drop_none(
                {
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "thick_bars": visualize.get_bool("thick"),
                    "value_label_mode": visualize.get_str("value-label-mode"),
                    "stack_percentages": visualize.get_bool("stack-percentages"),
                    "sort_bars": visualize.get_bool("sort-bars"),
                    "sort_by": visualize.get_str("sort-by"),
                    "base_color": base_color,
                    "block_labels": visualize.get_bool("block-labels"),
                    "totals_labels": visualize.get_bool("totals-labels"),
                    "totals_labels_position": visualize.get_str(
                        "totals-labels-position"
                    ),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "value_label_visibility": visualize.get_str(
                        "value-label-visibility"
                    ),
                    "stack_show_absolute": visualize.get_bool("stack-show-absolute"),
                    "label_alignment": visualize.get_str("label-alignment"),
                    "swap_labels": visualize.get_bool("swap-labels"),
                    "highlighted_series": visualize.get_list("highlighted-series"),
                    "value_label_alignment": visualize.get_str("value-label-alignment"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    "rules": visualize.get_bool("rules"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "force_grid": visualize.get_bool("force-grid"),
                    "tick_position": visualize.get_str("tick-position"),
                    # Datawrapper saves "no format" as null
                    "axis_label_format": visualize.get_str("axis-label-format"),
                    "groups_column": axes.get_str("groups"),
                }
            )
        )

        # Settings that need their own reader
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]
        init_data["category_labels"] = color_data["category_labels"]
        init_data["category_order"] = color_data["category_order"]
        if visualize.has("replace-flags"):
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize.get("replace-flags")
            )
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        if CustomTicks.has_ticks(grid_lines):
            init_data["custom_grid_lines"] = CustomTicks.deserialize(str(grid_lines))
        if visualize.has("negativeColor"):
            init_data["negative_color"] = NegativeColor.deserialize(
                visualize.get("negativeColor")
            )

        # Settings the shared mixins read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(cls._deserialize_group_by_column(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=RowTextAnnotation,
                range_annotation_class=RowRangeAnnotation,
            )
        )

        return init_data
