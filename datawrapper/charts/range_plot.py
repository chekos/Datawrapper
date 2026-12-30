from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import (
    ConfigDict,
    Field,
    field_validator,
)

from .arrow import ArrowRangeAnnotation, StoredConnectorArrowTextAnnotation
from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
from .models.colors import ColorValue, read_color
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .models.validators import choice_validator, pair_validator
from .serializers import ColorCategory, CustomRange, CustomTicks, ReplaceFlags


def _empty_range() -> list[int | float | str]:
    """Give the default axis range, two empty ends that let Datawrapper choose.

    Returns:
        A new list with two empty strings.

    Examples:
        >>> _empty_range()
        ['', '']
    """
    return ["", ""]


class RangePlot(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A range plot: the gap between two numbers for each item, as a line between two dots.

    Use it for lows and highs, or for the gap between two groups. When the change
    has a direction, use ``ArrowChart``. For more than two values per item, use
    ``DotPlot``.

    Data: One row per item, with a column of labels and two of numbers.
    ``start_column`` and ``end_column`` name the two numbers.

    A range plot draws one row for each item, with a dot at the start value, a dot
    at the end value and a bold line between them. Annotations use
    ``StoredConnectorArrowTextAnnotation`` and ``ArrowRangeAnnotation``, which place text and
    ranges by group and row instead of by a y position.

    Examples:
        >>> chart = RangePlot(
        ...     title="Pay gap",
        ...     data=[{"Degree": "BA", "Women": 60, "Men": 80}],
        ...     start_column="Women",
        ...     end_column="Men",
        ... )
        >>> chart.chart_type
        'd3-range-plot'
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
                    "chart-type": "d3-range-plot",
                    "title": "Median pay by degree",
                    "source_name": "Census Bureau",
                    "data": [
                        {"Degree": "High school", "Women": 38000, "Men": 50000},
                        {"Degree": "Bachelor's", "Women": 62000, "Men": 82000},
                        {"Degree": "Master's", "Women": 78000, "Men": 100000},
                    ],
                    "start_column": "Women",
                    "end_column": "Men",
                    "range_color": "gradient",
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-range-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-range-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Customize ranges
    #

    #: The color of the start dots:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of the start dots: a palette number or a color such as #c71e1d",
    )

    #: The color of the end dots, a palette index or a color (written only when set)
    base_color2: str | int | None = Field(
        default=None,
        alias="base-color2",
        description=(
            "The color of the end dots, a palette index or a color. Datawrapper's "
            "definition says 3, but a chart with nothing saved draws a different "
            "color, so it is not saved unless set"
        ),
    )

    #: How the line between the dots is colored
    range_color: Literal["fixed", "gradient", "highest", "lowest"] = Field(
        default="fixed",
        alias="range-color",
        description=(
            "How the line between the dots is colored: one fixed color, a gradient "
            "from the start color to the end color, or the color of the higher or "
            "lower end"
        ),
    )

    #: The color of the line when ``range_color`` is ``"fixed"``
    fixed_range_color: str | int = Field(
        default="#cccccc",
        alias="fixed-range-color",
        description='The color of the line when "range_color" is "fixed"',
    )

    #: A color for the end of the range, written only when set
    range_end_color: ColorValue | None = Field(
        default=None,
        alias="range-end-color",
        description="A color for the end of the range. Left out unless set",
    )

    #: Meant to shade the space between the dots. No effect was seen on range
    #: plots, which already shade it
    highlight_range: bool = Field(
        default=False,
        alias="highlight-range",
        description="Meant to shade the space between the dots. No effect was seen on range plots, which already shade it",
    )

    #: Whether to draw a dot or line at each end of the range
    show_range_ends: bool = Field(
        default=True,
        description="Whether to draw a mark at each end of the range",
    )

    #: The shape of the mark at each end of the range
    range_end_shape: Literal["circle", "line"] = Field(
        default="circle",
        description="The shape of the mark at each end of the range",
    )

    #: A mapping of column names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of column names to colors",
    )

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: How the chart explains its dots:
    #: colorKey (a separate color key) or labelFirstRange (names written on the first
    #: row)
    legend_type: str = Field(
        default="labelFirstRange",
        alias="legendType",
        description="How the chart explains its dots: colorKey (a separate color key) or labelFirstRange (names written on the first row)",
    )

    #: Turns country codes such as
    #: :de: into flags of this shape: 4x3, 1x1 or circle. With off, the codes stay as
    #: text. Use ReplaceFlagsType or the text
    replace_flags: ReplaceFlagsType | str = Field(
        default="off",
        alias="replace-flags",
        description="Turns country codes such as :de: into flags of this shape: 4x3, 1x1 or circle. With off, the codes stay as text. Use ReplaceFlagsType or the text",
    )

    check_replace_flags = choice_validator("replace_flags", enum=ReplaceFlagsType)

    #
    # Sorting & ordering
    #

    #: Whether to sort the ranges
    sort_ranges: bool = Field(
        default=False,
        alias="sort-ranges",
        description="Whether to sort the ranges",
    )

    #: How to sort the ranges
    sort_by: Literal["start", "end", "diff", "change"] = Field(
        default="start",
        alias="sort-by",
        description="How to sort the ranges",
    )

    #: Whether to flip the order of the rows, so the last one comes first
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to flip the order of the rows, so the last one comes first",
    )

    #
    # Labels & formatting
    #

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The number format of percentage-change labels, such as 0.[0]%. Used when
    #: range_value_labels is change
    value_label_format_percentage: str = Field(
        default="0.[0]%",
        alias="valueLabelFormatPercentage",
        description="The number format of percentage-change labels, such as 0.[0]%. Used when range_value_labels is change",
    )

    #: Which numbers to show when show_value_labels is on:
    #: start, end, both, diff (the difference) or change (the percentage change).
    #: diff and change do not work with dates
    range_value_labels: str = Field(
        default="start",
        alias="range-value-labels",
        description="Which numbers to show when show_value_labels is on: start, end, both, diff (the difference) or change (the percentage change). diff and change do not work with dates",
    )

    #: The date format used for the labels (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="YYYY",
        alias="date-label-format",
        description="The date format used for the labels. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: Where category labels line up:
    #: left (at the edge of the chart), right (next to the plot) or direct (next to
    #: each range)
    label_alignment: Literal["left", "right", "direct"] = Field(
        default="left",
        alias="label-alignment",
        description="Where category labels line up: left (at the edge of the chart), right (next to the plot) or direct (next to each range)",
    )

    #: Whether to write numbers next to each range. range_value_labels picks which
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to write numbers next to each range. range_value_labels picks which",
    )

    #: Whether to show a heading above each group. Only matters when the rows are
    #: grouped by a column
    show_group_labels: bool = Field(
        default=True,
        alias="show-group-labels",
        description="Whether to show a heading above each group. Only matters when the rows are grouped by a column",
    )

    #
    # Axes
    #

    #: The format of the axis labels (use DateFormat or NumberFormat enum or custom format strings)
    axis_label_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Where to draw grid lines on the value axis, as a list of numbers such as
    #: [0, 50, 100]. When empty, Datawrapper picks them
    custom_grid_lines: list[int | float | str] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Where to draw grid lines on the value axis, as a list of numbers such as [0, 50, 100]. When empty, Datawrapper picks them",
    )

    #: Where the numbers of the value axis go:
    #: top (above the plot) or bottom (below it). Ignored when legend_type is
    #: labelFirstRange
    tick_position: Literal["top", "bottom"] = Field(
        default="bottom",
        alias="tick-position",
        description="Where the numbers of the value axis go: top (above the plot) or bottom (below it). Ignored when legend_type is labelFirstRange",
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

    def _serialize_replace_flags(self) -> JsonObject:
        """Write the replace-flags setting the way Datawrapper does.

        Datawrapper keeps its default flag style ("4x3") even while flags are off,
        so the style is written then too.

        Returns:
            The ``enabled`` and ``style`` pair for ``replace-flags``.

        Examples:
            >>> RangePlot(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> RangePlot(title="t", replace_flags="1x1")._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if flags["enabled"] is False:
            flags["style"] = "4x3"
        return flags

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[StoredConnectorArrowTextAnnotation | JsonObject]
    ) -> list[StoredConnectorArrowTextAnnotation]:
        """Turn dictionaries into ``StoredConnectorArrowTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``StoredConnectorArrowTextAnnotation``.

        Returns:
            The annotations, all as ``StoredConnectorArrowTextAnnotation`` objects.
        """
        return [
            StoredConnectorArrowTextAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[ArrowRangeAnnotation | JsonObject]
    ) -> list[ArrowRangeAnnotation]:
        """Turn dictionaries into ``ArrowRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``ArrowRangeAnnotation``.

        Returns:
            The annotations, all as ``ArrowRangeAnnotation`` objects.
        """
        return [
            ArrowRangeAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    #: How the value axis is fitted:
    #: nice (rounded to tidy numbers), data (exactly the lowest and highest values)
    #: or custom (the numbers in custom_range)
    range_extent: Literal["nice", "custom", "data"] = Field(
        default="nice",
        alias="range-extent",
        description="How the value axis is fitted: nice (rounded to tidy numbers), data (exactly the lowest and highest values) or custom (the numbers in custom_range)",
    )

    #: The column that ranges should start at
    start_column: str | None = Field(
        default=None,
        description="The column that ranges should start at",
    )

    #: The column that ranges should end at
    end_column: str | None = Field(
        default=None,
        description="The column that ranges should end at",
    )

    #: The column to label by
    label_column: str | None = Field(
        default=None,
        description="The column to label by",
    )

    #: The column to group ranges by
    groups_column: str | None = Field(
        default=None,
        description="The column to group ranges by",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties to visualize section
        visualize.update(
            {
                "reverse-order": self.reverse_order,
                "base-color": self.base_color,
                "range-color": self.range_color,
                "fixed-range-color": self.fixed_range_color,
                "highlight-range": self.highlight_range,
                "range-ends": {
                    "enabled": self.show_range_ends,
                    "shape": self.range_end_shape,
                },
                "show-color-key": self.show_color_key,
                "legendType": self.legend_type,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
                "range-value-labels": self.range_value_labels,
                "sort-range": {
                    "by": self.sort_by,
                    "enabled": self.sort_ranges,
                },
                "custom-range": CustomRange.serialize(self.custom_range),
                "range-extent": self.range_extent,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "label-alignment": self.label_alignment,
                "show-value-labels": self.show_value_labels,
                "show-group-labels": self.show_group_labels,
                "axis-label-format": self.axis_label_format,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                "group-by-column": self._serialize_group_by_column(
                    bool(self.groups_column)
                ),
                "replace-flags": self._serialize_replace_flags(),
                **self._serialize_annotations(
                    text_annotation_class=StoredConnectorArrowTextAnnotation,
                    range_annotation_class=ArrowRangeAnnotation,
                ),
            }
        )

        # Written when changed, already saved, or set on purpose (so a reset is sent)
        if (
            self.value_label_format_percentage != "0.[0]%"
            or "valueLabelFormatPercentage" in visualize
            or "value_label_format_percentage" in self.model_fields_set
        ):
            visualize["valueLabelFormatPercentage"] = self.value_label_format_percentage

        # Add axes section (separate from visualize) - only include non-None fields
        axes_dict: JsonObject = {}
        if self.start_column is not None:
            axes_dict["start"] = self.start_column
        if self.end_column is not None:
            axes_dict["end"] = self.end_column
        if self.label_column is not None:
            axes_dict["labels"] = self.label_column
        if self.groups_column is not None:
            axes_dict["groups"] = self.groups_column

        if self.base_color2 is not None:
            visualize["base-color2"] = self.base_color2
        if self.range_end_color is not None:
            visualize["range-end-color"] = self.range_end_color

        # Merge into the axes section, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            axes_dict,
            modelled=("start", "end", "labels", "groups"),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including range plot specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the RangePlot model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")
        sort_range = visualize.section("sort-range")
        range_ends = visualize.section("range-ends")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        # Datawrapper may save a lone grid line as a number, so the text of
        # whatever is there is read.
        grid_lines = visualize.get("custom-grid-lines")

        # A palette index (a number) or a color (text)
        base_color2 = visualize.get_str("base-color2")
        if base_color2 is None:
            base_color2 = visualize.get_int("base-color2")
        fixed_range_color = visualize.get_str("fixed-range-color")
        if fixed_range_color is None:
            fixed_range_color = visualize.get_int("fixed-range-color")

        init_data.update(
            drop_none(
                {
                    # Customize ranges
                    "base_color2": base_color2,
                    "range_color": visualize.get_str("range-color"),
                    "fixed_range_color": fixed_range_color,
                    "range_end_color": read_color(visualize, "range-end-color"),
                    "highlight_range": visualize.get_bool("highlight-range"),
                    "show_range_ends": range_ends.get_bool("enabled"),
                    "range_end_shape": range_ends.get_str("shape"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "legend_type": visualize.get_str("legendType"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "base_color": base_color,
                    # Labels & formatting
                    "range_value_labels": visualize.get_str("range-value-labels"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "value_label_format_percentage": visualize.get_str(
                        "valueLabelFormatPercentage"
                    ),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "label_alignment": visualize.get_str("label-alignment"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    # Axes (Datawrapper saves "no format" as null)
                    "axis_label_format": visualize.get_str("axis-label-format"),
                    "tick_position": visualize.get_str("tick-position"),
                    "range_extent": visualize.get_str("range-extent"),
                    # Columns
                    "start_column": axes.get_str("start"),
                    "end_column": axes.get_str("end"),
                    "label_column": axes.get_str("labels"),
                    "groups_column": axes.get_str("groups"),
                }
            )
        )

        # Sorting & ordering
        init_data["sort_by"] = sort_range.get_str("by", "start")
        init_data["sort_ranges"] = sort_range.get_bool("enabled", False)

        # Parse color-category using utility
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]
        init_data["category_labels"] = color_data["category_labels"]
        init_data["category_order"] = color_data["category_order"]

        # Settings that need their own reader
        if visualize.has("replace-flags"):
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize.get("replace-flags")
            )
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        # Custom grid lines come as a comma-separated string
        if CustomTicks.has_ticks(grid_lines):
            init_data["custom_grid_lines"] = CustomTicks.deserialize(str(grid_lines))

        # Settings the shared mixins read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(cls._deserialize_group_by_column(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=StoredConnectorArrowTextAnnotation,
                range_annotation_class=ArrowRangeAnnotation,
            )
        )

        return init_data
