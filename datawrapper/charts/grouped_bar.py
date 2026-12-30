from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType, ValueLabelAlignment
from .models import AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin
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


class GroupedBarChart(
    AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin, BaseChart
):
    """A grouped bar chart: one cluster of bars for each row of the data.

    Use it to compare two or three numbers within each item. To compare items within
    each number, use ``SplitBarChart``. When the numbers add up to a total, use
    ``StackedBarChart``.

    Data: One row per cluster. The first column holds the labels, and every other
    column is one bar in the cluster.

    Examples:
        >>> chart = GroupedBarChart(title="Meat eaten per person")
        >>> chart.chart_type
        'd3-bars-grouped'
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
                    "chart-type": "d3-bars-grouped",
                    "title": "Meat eaten per person, by income group",
                    "source_name": "Our World in Data",
                    "source_url": "https://ourworldindata.org/meat-production",
                    "custom-range": [0, 120],
                    "rules": True,
                    "thick": True,
                    "data": [
                        {"Country": "High income", "1990": "78", "2020": "100"},
                        {"Country": "Middle income", "1990": "25", "2020": "45"},
                        {"Country": "Low income", "1990": "9", "2020": "10"},
                    ],
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-bars-grouped"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-bars-grouped",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Labels
    #

    #: Where category labels line up:
    #: left (at the edge of the chart) or right (next to the bars)
    label_alignment: Literal["left", "right"] = Field(
        default="left",
        alias="label-alignment",
        description="Where category labels line up: left (at the edge of the chart) or right (next to the bars)",
    )

    #: Whether to put each category label on its own line above its bar, which
    #: leaves more room for long labels
    block_labels: bool = Field(
        default=False,
        alias="block-labels",
        description="Whether to put each category label on its own line above its bar, which leaves more room for long labels",
    )

    #: Whether to write the number next to each bar
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to write the number next to each bar",
    )

    #: Where the numbers sit on the bars:
    #: left, right or diverging (at the left end of every bar, even when the number
    #: is below zero)
    value_label_alignment: ValueLabelAlignment | str = Field(
        default="left",
        alias="value-label-alignment",
        description="Where the numbers sit on the bars: left, right or diverging (at the left end of every bar, even when the number is below zero)",
    )

    check_value_label_alignment = choice_validator(
        "value_label_alignment", enum=ValueLabelAlignment
    )

    #: The format of the value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The format of the value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The date format used for the labels (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="YYYY",
        alias="date-label-format",
        description="The date format used for the labels. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: When the value labels are visible
    value_label_visibility: Literal["always", "hover"] = Field(
        default="always",
        alias="value-label-visibility",
        description="When the value labels are visible: always, or only on hover",
    )

    #: Whether to swap labels and values (not written unless set)
    swap_labels: bool | None = Field(
        default=None,
        alias="swap-labels",
        description="Whether to swap labels and values. Not saved unless set.",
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

    #
    # Horizontal axis
    #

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

    #: Where to draw grid lines on the value axis, as a list of numbers such as
    #: [0, 50, 100]. When empty, Datawrapper picks them
    custom_grid_lines: list[int | float | str] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Where to draw grid lines on the value axis, as a list of numbers such as [0, 50, 100]. When empty, Datawrapper picks them",
    )

    #: The number format of the labels along the value axis, such as 0,0. When not
    #: set, Datawrapper formats them automatically
    axis_label_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="axis-label-format",
        description="The number format of the labels along the value axis, such as 0,0. When not set, Datawrapper formats them automatically",
    )

    #: Where the numbers of the value axis go:
    #: top (above the plot) or bottom (below it)
    tick_position: Literal["top", "bottom"] = Field(
        default="top",
        alias="tick-position",
        description="Where the numbers of the value axis go: top (above the plot) or bottom (below it)",
    )

    #
    # Appearance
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

    #: A list of series to leave out of the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of series to leave out of the color key",
    )

    #: The rows to highlight, by name; the others are faded
    highlighted_series: list[str] = Field(
        default_factory=list,
        alias="highlighted-series",
        description="The rows to highlight, by name. The others are faded. Not saved unless set.",
    )

    #: Draw a separating line between bars
    rules: bool = Field(
        default=False, alias="rules", description="Draw a separating line between bars"
    )

    #: Whether to draw thicker bars, which suits charts with few rows
    thick_bars: bool = Field(
        default=False,
        alias="thick",
        description="Whether to draw thicker bars, which suits charts with few rows",
    )

    #: Fill the background of the bar's full potential with a light color
    background: bool = Field(
        default=False,
        alias="background",
        description="Fill the background of the bar's full potential with a light color",
    )

    #
    # Sorting and grouping
    #

    #: Whether to sort the rows. Nothing is sorted until sort_by names a column
    sort_bars: bool = Field(
        default=False,
        alias="sort-bars",
        description="Whether to sort the rows. Nothing is sorted until sort_by names a column",
    )

    #: The column to sort by when sort_bars is on (not written unless set)
    sort_by: str | None = Field(
        default=None,
        alias="sort-by",
        description="The column to sort the rows by. Only matters when sort_bars is on, and sort_bars does nothing without it. Not saved unless set.",
    )

    #: Whether to flip the order of the rows, so the last one comes first
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to flip the order of the rows, so the last one comes first",
    )

    #: The column to use for grouping bars
    groups_column: str | None = Field(
        default=None,
        alias="groups-column",
        description="The column to use for grouping bars",
    )

    #: Whether to show a heading above each group. Only matters when the rows are
    #: grouped by a column
    show_group_labels: bool = Field(
        default=True,
        alias="show-group-labels",
        description="Whether to show a heading above each group. Only matters when the rows are grouped by a column",
    )

    #: Whether to show the category labels (not written unless set)
    show_category_labels: bool | None = Field(
        default=None,
        alias="show-category-labels",
        description="Whether to show the category labels. Not saved unless set.",
    )

    def _serialize_replace_flags(self) -> JsonObject:
        """Write the replace-flags setting the way Datawrapper does.

        Datawrapper keeps its default flag style ("4x3") even while flags are off,
        so the style is written then too.

        Returns:
            The ``enabled`` and ``style`` pair for ``replace-flags``.

        Examples:
            >>> GroupedBarChart(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> GroupedBarChart(
            ...     title="t", replace_flags="1x1"
            ... )._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if flags["enabled"] is False:
            flags["style"] = "4x3"
        return flags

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

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Raises:
            ValueError: If the input is not valid.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties
        visualize.update(
            {
                # Labels
                "label-alignment": self.label_alignment,
                "block-labels": self.block_labels,
                "show-value-labels": self.show_value_labels,
                "value-label-alignment": self.value_label_alignment,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "value-label-visibility": self.value_label_visibility,
                "replace-flags": self._serialize_replace_flags(),
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                # Horizontal axis
                "custom-range": CustomRange.serialize(self.custom_range),
                "force-grid": self.force_grid,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                # Appearance
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key,
                ),
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                "rules": self.rules,
                "thick": self.thick_bars,
                "background": self.background,
                # Sorting and grouping
                "sort-bars": self.sort_bars,
                "reverse-order": self.reverse_order,
                "group-by-column": self._serialize_group_by_column(
                    bool(self.groups_column)
                ),
                "show-group-labels": self.show_group_labels,
            }
        )

        # These two are saved only when set: Datawrapper's own definition of a new
        # grouped bar chart does not list them, and some published charts lack them.
        if self.swap_labels is not None:
            visualize["swap-labels"] = self.swap_labels
        if self.show_category_labels is not None:
            visualize["show-category-labels"] = self.show_category_labels

        # Written when set, already saved, or set on purpose (so a reset is sent)
        if (
            self.axis_label_format is not None
            or "axis-label-format" in visualize
            or "axis_label_format" in self.model_fields_set
        ):
            visualize["axis-label-format"] = self.axis_label_format

        # Saved only when used, so other charts are saved as before
        self._write_when_used(
            visualize,
            "highlighted-series",
            "highlighted_series",
            list[JsonValue](self.highlighted_series),
        )
        self._write_when_used(visualize, "sort-by", "sort_by", self.sort_by)

        # Add annotations
        visualize.update(
            self._serialize_annotations(
                text_annotation_class=RowTextAnnotation,
                range_annotation_class=RowRangeAnnotation,
            )
        )

        # Add axes configuration to metadata
        # (Only the grouping column; the others are chosen by Datawrapper and kept as read.)
        axes_config: JsonObject = {}
        if self.groups_column not in (None, ""):
            axes_config["groups"] = self.groups_column

        self._merge_axes(model, axes_config, modelled=("groups",))

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including bar chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the GroupedBarChart model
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
                    # Labels
                    "label_alignment": visualize.get_str("label-alignment"),
                    "block_labels": visualize.get_bool("block-labels"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "value_label_alignment": visualize.get_str("value-label-alignment"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "value_label_visibility": visualize.get_str(
                        "value-label-visibility"
                    ),
                    "swap_labels": visualize.get_bool("swap-labels"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    # Horizontal axis
                    "force_grid": visualize.get_bool("force-grid"),
                    "tick_position": visualize.get_str("tick-position"),
                    # Datawrapper saves "no format" as null
                    "axis_label_format": visualize.get_str("axis-label-format"),
                    # Appearance
                    "base_color": base_color,
                    "rules": visualize.get_bool("rules"),
                    "thick_bars": visualize.get_bool("thick"),
                    "background": visualize.get_bool("background"),
                    # Sorting and grouping
                    "sort_bars": visualize.get_bool("sort-bars"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "groups_column": axes.get_str("groups"),
                    "sort_by": visualize.get_str("sort-by"),
                    "highlighted_series": visualize.get_list("highlighted-series"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    "show_category_labels": visualize.get_bool("show-category-labels"),
                }
            )
        )

        # Settings that need their own reader
        if visualize.has("replace-flags"):
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize.get("replace-flags")
            )
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        if CustomTicks.has_ticks(grid_lines):
            # Whole numbers stay ints, other numbers become floats, and text
            # (or a blank entry) is kept as it is instead of raising.
            init_data["custom_grid_lines"] = CustomTicks.deserialize(str(grid_lines))
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))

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
