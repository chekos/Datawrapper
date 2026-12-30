from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
from .models.range_annotations import RangeAnnotation
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .models.text_annotations import RowTextAnnotation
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


class ArrowTextAnnotation(RowTextAnnotation):
    """A text annotation on an arrow chart.

    An arrow chart is a stack of rows, so it places text like any
    :class:`~datawrapper.charts.RowTextAnnotation` (``row_index``, ``row_offset``
    and ``group``). ``x`` is a position on the horizontal axis. ``y`` is only set
    for an arrow chart drawn against a y axis, such as one whose start and end are
    years; otherwise it stays ``None`` and is not written.

    Examples:
        >>> note = ArrowTextAnnotation(
        ...     text="Big jump", x=50, group="Europe", row_index=1, row_offset=-2
        ... )
        >>> note.serialize_model()["position"]
        {'x': 50, 'rowIndex': 1, 'rowOffset': -2, 'group': 'Europe'}
    """


class StoredConnectorArrowTextAnnotation(ArrowTextAnnotation):
    """An arrow text annotation that keeps a switched-off connector line as stored.

    Dot plots and range plots store a switched-off connector line on every text
    annotation. This turns on ``keep_disabled_connector_line``, so reading and
    saving such a chart does not drop it.

    Examples:
        >>> note = StoredConnectorArrowTextAnnotation(
        ...     text="Hi", x=1, connector_line={"enabled": False}
        ... )
        >>> note.serialize_model()["connectorLine"]["enabled"]
        False
    """

    keep_disabled_connector_line: ClassVar[bool] = True


class ArrowRangeAnnotation(RangeAnnotation):
    """A range or line annotation on an arrow chart.

    An arrow chart draws one axis, so the range is between ``x0`` and ``x1``.
    ``group`` says which group of rows it is drawn in, and ``show_in_all_plots``
    says whether to draw it in every group instead.

    Examples:
        >>> note = ArrowRangeAnnotation(x0=10, x1=20, group="Europe")
        >>> note.serialize_model()["position"]
        {'x0': 10, 'x1': 20, 'group': 'Europe'}
    """

    position_keys: ClassVar[tuple[str, ...]] = ("group",)

    #: The group of rows the annotation is drawn in
    group: str | None = Field(
        default=None, description="The group of rows the annotation is drawn in"
    )

    #: Whether to draw this annotation in every group
    show_in_all_plots: bool = Field(
        default=False,
        alias="showInAllPlots",
        description="Whether to draw this annotation in every group",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block: the range plus ``group`` when set.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> ArrowRangeAnnotation(x0=1, x1=2, group="A")._position()
            {'x0': 1, 'x1': 2, 'group': 'A'}
        """
        position = super()._position()
        if self.group is not None:
            position["group"] = self.group
        return position

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with ``group`` inside ``position`` and
            ``showInAllPlots`` at the top.

        Examples:
            >>> ArrowRangeAnnotation(x0=1, x1=2).serialize_model()["showInAllPlots"]
            False
        """
        result = super().serialize_model()
        result["showInAllPlots"] = self.show_in_all_plots
        return result


class ArrowChart(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """An arrow chart: how a number moved from one value to another for each item.

    Use it when the direction of the change matters, such as before and after. When
    only the gap matters, use ``RangePlot``. For more than two values per item, use
    ``DotPlot``.

    Data: One row per arrow. The first column holds the labels, the second where the
    arrow starts and the third where it ends. ``label_column``, ``start_column`` and
    ``end_column`` name others.

    Annotations use ``ArrowTextAnnotation`` and ``ArrowRangeAnnotation``, which
    place text and ranges by group instead of by a y position.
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
                    "chart-type": "d3-arrow-plot",
                    "title": "Population Change by Region",
                    "source_name": "Census Bureau",
                    "data": [
                        {"Region": "North", "2020": 100, "2023": 110},
                        {"Region": "South", "2020": 150, "2023": 160},
                        {"Region": "East", "2020": 120, "2023": 115},
                        {"Region": "West", "2020": 90, "2023": 95},
                    ],
                    "start_column": "2020",
                    "end_column": "2023",
                    "thick_arrows": True,
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-arrow-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-arrow-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Customize arrows
    #

    #: The color of arrows without a color of their own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of arrows without a color of their own: a palette number or a color such as #c71e1d",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Whether to draw thicker arrows, which makes the changes stand out
    thick_arrows: bool = Field(
        default=False,
        alias="thick-arrows",
        description="Whether to draw thicker arrows, which makes the changes stand out",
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
    sort_by: Literal["end", "start", "diff", "change"] = Field(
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
        default="",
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

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: Whether the color key entries are stacked on top of each other instead of side by side
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether the color key entries are stacked on top of each other instead of side by side",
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
    #: each arrow)
    label_alignment: Literal["left", "right", "direct"] = Field(
        default="left",
        alias="label-alignment",
        description="Where category labels line up: left (at the edge of the chart), right (next to the plot) or direct (next to each arrow)",
    )

    #: Whether to write numbers next to each arrow. range_value_labels picks which
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to write numbers next to each arrow. range_value_labels picks which",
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
    axis_label_format: DateFormat | NumberFormat | str = Field(
        default="",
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
    #: top (above the plot) or bottom (below it). Datawrapper says it is ignored when
    #: the arrow key is shown
    tick_position: Literal["top", "bottom"] = Field(
        default="bottom",
        alias="tick-position",
        description="Where the numbers of the value axis go: top (above the plot) or bottom (below it). Datawrapper says it is ignored when the arrow key is shown",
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

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[ArrowTextAnnotation | JsonObject]
    ) -> list[ArrowTextAnnotation]:
        """Turn dictionaries into ``ArrowTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``ArrowTextAnnotation``.

        Returns:
            The annotations, all as ``ArrowTextAnnotation`` objects.
        """
        return [
            ArrowTextAnnotation.model_validate(item) if isinstance(item, dict) else item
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

    #: The column that arrows should start at
    start_column: str | None = Field(
        default=None,
        description="The column that arrows should start at",
    )

    #: The column that arrows should end at
    end_column: str | None = Field(
        default=None,
        description="The column that arrows should end at",
    )

    #: The column to color by
    color_column: str | None = Field(
        default=None,
        description="The column to color by",
    )

    #: The column to label by
    label_column: str | None = Field(
        default=None,
        description="The column to label by",
    )

    #: The column to group arrows by
    groups_column: str | None = Field(
        default=None,
        description="The column to group arrows by",
    )

    #
    # Features
    #

    #: Label on the first arrow that shows column names
    arrow_key: bool = Field(
        default=False,
        alias="arrow-key",
        description="Label on the first arrow that shows column names",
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
                "thick-arrows": self.thick_arrows,
                "base-color": self.base_color,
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
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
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
                "replace-flags": ReplaceFlags.serialize(self.replace_flags),
                "show-arrow-key": self.arrow_key,
                **self._serialize_annotations(
                    text_annotation_class=ArrowTextAnnotation,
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
        if self.color_column is not None:
            axes_dict["colors"] = self.color_column
        if self.label_column is not None:
            axes_dict["labels"] = self.label_column
        if self.groups_column is not None:
            axes_dict["groups"] = self.groups_column

        # Merge into the axes section, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            axes_dict,
            modelled=("start", "end", "colors", "labels", "groups"),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including arrow chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the ArrowChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")
        sort_range = visualize.section("sort-range")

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
                    # Customize arrows
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "thick_arrows": visualize.get_bool("thick-arrows"),
                    "base_color": base_color,
                    # Labels & formatting
                    "range_value_labels": visualize.get_str("range-value-labels"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "value_label_format_percentage": visualize.get_str(
                        "valueLabelFormatPercentage"
                    ),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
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
                    "color_column": axes.get_str("colors"),
                    "label_column": axes.get_str("labels"),
                    "groups_column": axes.get_str("groups"),
                    # Features
                    "arrow_key": visualize.get_bool("show-arrow-key"),
                }
            )
        )

        # Sorting & ordering
        # Earlier versions of this library saved "difference", which Datawrapper does
        # not know and draws as "start"
        sort_by = sort_range.get_str("by", "start")
        init_data["sort_by"] = "start" if sort_by == "difference" else sort_by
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
                text_annotation_class=ArrowTextAnnotation,
                range_annotation_class=ArrowRangeAnnotation,
            )
        )

        return init_data
