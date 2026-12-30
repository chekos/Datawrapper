from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .arrow import ArrowRangeAnnotation, StoredConnectorArrowTextAnnotation
from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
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


class DotPlot(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A dot plot: several numbers for each item, as dots along one shared axis.

    Use it to compare two or more values per item when the axis need not start at
    zero. To stress the gap between two values, use ``RangePlot``, and to stress the
    direction of a change, ``ArrowChart``.

    Data: One row per item. The first column holds the labels, and every other
    column is a set of dots. ``label_column`` names another column of labels.

    Annotations use ``StoredConnectorArrowTextAnnotation`` and
    ``ArrowRangeAnnotation``, which place text and ranges by group and row instead of
    by a y position.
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
                    "chart-type": "d3-dot-plot",
                    "title": "Median Age by Country",
                    "source_name": "United Nations",
                    "data": [
                        {"Country": "Japan", "Male": 46.0, "Female": 48.7},
                        {"Country": "Italy", "Male": 44.4, "Female": 46.5},
                        {"Country": "Brazil", "Male": 32.0, "Female": 34.3},
                    ],
                    "highlight_range": True,
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-dot-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-dot-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Customize dots
    #

    #: The color of everything without a color of its own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of everything without a color of its own: a palette number or a color such as #c71e1d",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Whether to shade the range between the lowest and highest dot in each row
    highlight_range: bool = Field(
        default=False,
        alias="highlight-range",
        description="Whether to shade the range between the lowest and highest dot in each row",
    )

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: Whether to list the names in the color key one below another instead of
    #: side by side
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether to list the names in the color key one below another instead of side by side",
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

    #: Whether to sort the rows (not written unless set)
    sort_bars: bool | None = Field(
        default=None,
        alias="sort-bars",
        description="Whether to sort the rows. Not saved unless set.",
    )

    #: The column to sort the rows by (not written unless set)
    sort_by: str | None = Field(
        default=None,
        alias="sort-by",
        description="The name of the column to sort the rows by. Not saved unless set.",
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

    #: When the value labels are visible, such as "always" or "hover" (not written unless set)
    value_label_visibility: str | None = Field(
        default=None,
        alias="value-label-visibility",
        description="When the value labels are visible, such as 'always', 'show' or 'hover'. Not saved unless set.",
    )

    #: The date format used for the labels (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="YYYY",
        alias="date-label-format",
        description="The date format used for the labels. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: Where category labels line up:
    #: left (at the edge of the chart) or right (next to the plot)
    label_alignment: Literal["left", "right"] = Field(
        default="left",
        alias="label-alignment",
        description="Where category labels line up: left (at the edge of the chart) or right (next to the plot)",
    )

    #: Whether to write the number next to each dot. Datawrapper shows them only
    #: when a reader points at the dot
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to write the number next to each dot. Datawrapper shows them only when a reader points at the dot",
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

    #: Where to draw grid lines on the value axis, as a list of numbers such as
    #: [0, 50, 100]. When empty, Datawrapper picks them
    custom_grid_lines: list[int | float | str] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Where to draw grid lines on the value axis, as a list of numbers such as [0, 50, 100]. When empty, Datawrapper picks them",
    )

    #: Where the numbers of the value axis go:
    #: top (above the plot) or bottom (below it)
    tick_position: Literal["top", "bottom"] = Field(
        default="bottom",
        alias="tick-position",
        description="Where the numbers of the value axis go: top (above the plot) or bottom (below it)",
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
            >>> DotPlot(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> DotPlot(title="t", replace_flags="1x1")._serialize_replace_flags()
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

    #: The format of the axis labels (not written unless set)
    axis_label_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings. Not saved unless set.",
    )

    #: How the value axis is fitted:
    #: nice (rounded to tidy numbers), data (exactly the lowest and highest values)
    #: or custom (the numbers in custom_range)
    range_extent: Literal["nice", "custom", "data"] = Field(
        default="nice",
        alias="range-extent",
        description="How the value axis is fitted: nice (rounded to tidy numbers), data (exactly the lowest and highest values) or custom (the numbers in custom_range)",
    )

    #: The column that the range starts at
    start_column: str | None = Field(
        default=None,
        description="The column that the range starts at",
    )

    #: The column that the range ends at
    end_column: str | None = Field(
        default=None,
        description="The column that the range ends at",
    )

    #: The column to label by
    label_column: str | None = Field(
        default=None,
        description="The column to label by",
    )

    #: The column to group rows by
    groups_column: str | None = Field(
        default=None,
        description="The column to group rows by",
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
                "highlight-range": self.highlight_range,
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
                "custom-range": CustomRange.serialize(self.custom_range),
                "range-extent": self.range_extent,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "label-alignment": self.label_alignment,
                "show-value-labels": self.show_value_labels,
                "show-group-labels": self.show_group_labels,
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

        # Only some dot plots save a sort setting, so write each only when set
        if self.sort_bars is not None:
            visualize["sort-bars"] = self.sort_bars
        if self.sort_by is not None:
            visualize["sort-by"] = self.sort_by
        if self.axis_label_format is not None:
            visualize["axis-label-format"] = self.axis_label_format
        if self.value_label_visibility is not None:
            visualize["value-label-visibility"] = self.value_label_visibility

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
        """Parse Datawrapper API response including dot plot specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the DotPlot model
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

        # Datawrapper may save a lone grid line as a number, so the text of
        # whatever is there is read.
        grid_lines = visualize.get("custom-grid-lines")

        init_data.update(
            drop_none(
                {
                    # Customize dots
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "highlight_range": visualize.get_bool("highlight-range"),
                    "axis_label_format": visualize.get_str("axis-label-format"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "sort_bars": visualize.get_bool("sort-bars"),
                    "sort_by": visualize.get_str("sort-by"),
                    "value_label_visibility": visualize.get_str(
                        "value-label-visibility"
                    ),
                    "base_color": base_color,
                    # Labels & formatting
                    "value_label_format": visualize.get_str("value-label-format"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "label_alignment": visualize.get_str("label-alignment"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    # Axes (Datawrapper saves "no format" as null)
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
