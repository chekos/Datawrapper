from collections.abc import Sequence
from typing import ClassVar, Literal, cast

from pydantic import (
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
)

from datawrapper.charts.models.known_settings import FROM_DATAWRAPPER, KnownSettings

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
from .models.validators import choice_validator, pair_validator, range_validator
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


class BarOverlay(KnownSettings):
    """A base class for the Datawrapper API's 'bar-overlay' attribute."""

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "to_column": "column",
                }
            ]
        },
    )

    #: What the overlay marks:
    #: value (one number) or range (the span between two numbers)
    type: Literal["value", "range"] = Field(
        default="value",
        description="What the overlay marks: value (one number) or range (the span between two numbers)",
    )

    #: The title of the overlay. Defaults to the column name.
    title: str = Field(
        default="", description="The title of the overlay. Defaults to the column name."
    )

    #: The column to draw ranges to or to label, depending on the type
    to_column: str = Field(
        min_length=1,
        alias="to",
        description="The column to draw ranges to or to label, depending on the type",
    )

    #: The column to draw ranges from
    from_column: str = Field(
        default="--zero-baseline--",  # This is datawrapper's default string value for zero
        alias="from",
        description="The column to draw ranges from",
    )

    #: The color of the overlay
    color: str | int = Field(
        default="#4682b4",
        description="The color of the overlay (palette index or hex string)",
    )

    #: How solid the overlay is, from 0 (invisible) to 1 (solid)
    opacity: float = Field(
        default=0.6,
        description="How solid the overlay is, from 0 (invisible) to 1 (solid)",
    )

    #: The pattern of the overlay when the type is 'range'
    pattern: Literal["solid", "diagonal-up", "diagonal-down"] = Field(
        default="solid",
        description="The pattern of the overlay when the type is 'range'",
    )

    check_opacity = range_validator("opacity", minimum=0, maximum=1)

    #: Whether or not to show the overlay in the color key
    show_in_color_key: bool = Field(
        default=True,
        alias="showInColorKey",
        description="Whether or not to show the overlay in the color key",
    )

    #: Whether or not to show the overlay directly on the bar
    label_directly: bool = Field(
        default=True,
        alias="labelDirectly",
        description="Whether or not to show the overlay directly on the bar",
    )

    #: When true, the overlay is hidden. Left out of the saved chart unless set.
    invisible: bool | None = Field(
        default=None,
        description="When true, the overlay is hidden",
    )

    @model_serializer(mode="wrap")
    def _leave_out_unset_invisible(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, object]:
        """Write ``invisible`` only when it is set.

        Returns:
            The overlay as a dictionary, without an unset ``invisible``.
        """
        data = cast("dict[str, object]", handler(self))
        if data.get("invisible") is None:
            data.pop("invisible", None)
        return data


class BarChart(AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin, BaseChart):
    """A bar chart: one number compared across categories, as horizontal bars.

    Use it to rank or compare items, above all when their names are long. For
    several numbers per item, use ``GroupedBarChart``, ``SplitBarChart`` or
    ``StackedBarChart``. For change over time, use ``ColumnChart`` or ``LineChart``.

    Data: One row per bar. The first column holds the labels and the first number
    column the lengths. Other columns are not drawn. ``label_column`` and
    ``bar_column`` name others.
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
                    "chart-type": "d3-bars",
                    "title": "European countries with lowest &amp; highest voter turnout",
                    "source_name": "Parties & Elections, 2024",
                    "source_url": "https://parties-and-elections.eu/",
                    "highlighted-series": [
                        "Malta (2022)",
                        "Turkey (2023)",
                        "Belgium (2024)",
                        "Romania (2020)",
                        "Bulgaria (2024)",
                        "Albania (2021)",
                    ],
                    "custom-range": [0, 100],
                    "background": True,
                    "sort-bars": True,
                    "tick-position": "top",
                    "data": [
                        {"Country": "Malta (2022)", "turnout": "85.6"},
                        {"Country": "Turkey (2023)", "turnout": "87.0"},
                        {"Country": "Belgium (2024)", "turnout": "88.5"},
                        {"Country": "Romania (2020)", "turnout": "33.2"},
                        {"Country": "Bulgaria (2024)", "turnout": "33.4"},
                        {"Country": "Albania (2021)", "turnout": "46.3"},
                        {"Country": "United Kingdom (2024)", "turnout": "60.0"},
                        {"Country": "Germany (2021)", "turnout": "76.4"},
                        {"Country": "Sweden (2022)", "turnout": "83.8"},
                        {"Country": "Spain (2023)", "turnout": "66.0"},
                        {"Country": "France (2024)", "turnout": "66.7"},
                    ],
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-bars"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-bars",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Labels
    #

    #: The column with the labels for the bars
    label_column: str = Field(
        default="",
        alias="label-column",
        description="The column with the labels for the bars",
    )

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

    #: The alignment of the value labels
    value_label_alignment: ValueLabelAlignment | str = Field(
        default="left",
        alias="value-label-alignment",
        description="The alignment of the value labels",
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

    check_value_label_alignment = choice_validator(
        "value_label_alignment", enum=ValueLabelAlignment
    )

    #: The format of the value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-label-format",
        description="The format of the value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The date format used for the labels (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="YYYY",
        alias="date-label-format",
        description="The date format used for the labels. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: Whether to swap the places of the category labels and the value labels
    swap_labels: bool = Field(
        default=False,
        alias="swap-labels",
        description="Whether to swap the places of the category labels and the value labels",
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

    #: A list of column to exclude from the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of column to exclude from the color key",
    )

    #
    # Horizontal axis
    #

    #: The column with the value for the bars
    bar_column: str = Field(
        default="",
        alias="bar-column",
        description="The column with the value for the bars",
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

    #: The name of the column with the color for the bars
    color_column: str = Field(
        default="",
        alias="color-column",
        description="The name of the column with the color for the bars",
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

    #: Whether to sort the bars by their value instead of keeping the order of the
    #: data
    sort_bars: bool = Field(
        default=False,
        alias="sort-bars",
        description="Whether to sort the bars by their value instead of keeping the order of the data",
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

    #: Whether to label each bar. Only matters when the bars are grouped by a
    #: column. If you hide the labels, use colors and a color key to say what each
    #: bar is
    show_category_labels: bool = Field(
        default=True,
        alias="show-category-labels",
        description="Whether to label each bar. Only matters when the bars are grouped by a column. If you hide the labels, use colors and a color key to say what each bar is",
    )

    #
    # Overlays
    #

    #: A list of bar overlays
    overlays: list[BarOverlay | JsonObject] = Field(
        default_factory=list,
        description="A list of bar overlays",
    )

    #
    # Annotations
    #

    #: A list of the highlighted series
    highlighted_series: list[str] = Field(
        default_factory=list,
        alias="highlighted-series",
        description="A list of the highlighted series",
    )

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

        # The overlays, if any, as the dictionaries Datawrapper saves
        overlays: list[JsonValue] = []
        for overlay in self.overlays:
            # If the overlay is a dictionary, validate it and convert it to a BarOverlay object
            overlay_obj = (
                BarOverlay.model_validate(overlay)
                if isinstance(overlay, dict)
                else overlay
            )
            # If the overlay is neither, raise an error
            if not isinstance(overlay_obj, BarOverlay):
                raise ValueError("Overlays must be BarOverlay objects or dicts")
            overlays.append(overlay_obj.model_dump(by_alias=True))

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
                "swap-labels": self.swap_labels,
                "replace-flags": ReplaceFlags.serialize(self.replace_flags),
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                # Horizontal axis
                "custom-range": CustomRange.serialize(self.custom_range),
                "force-grid": self.force_grid,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                "axis-label-format": self.axis_label_format,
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
                "show-category-labels": self.show_category_labels,
                # Overlays
                "overlays": overlays,
                # Annotations
                "highlighted-series": list[JsonValue](self.highlighted_series),
            }
        )

        # Add annotations
        visualize.update(
            self._serialize_annotations(
                text_annotation_class=RowTextAnnotation,
                range_annotation_class=RowRangeAnnotation,
            )
        )

        # Add axes configuration to metadata
        axes_config: JsonObject = {
            "colors": self.color_column or self.label_column,
            "bars": self.bar_column,
            "labels": self.label_column,
        }

        # Only add groups if it's set
        if self.groups_column not in (None, ""):
            axes_config["groups"] = self.groups_column

        self._merge_axes(
            model, axes_config, modelled=("colors", "bars", "labels", "groups")
        )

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
            Dictionary that can be used to initialize the BarChart model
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

        # Saving writes colors = color_column or label_column, so a "colors" entry
        # that equals the label column means no color column was set.
        label_column = axes.get_str("labels")
        color_column = axes.get_str("colors")
        if color_column == label_column:
            color_column = None

        # Datawrapper may save a lone grid line as a number, so the text of
        # whatever is there is read.
        grid_lines = visualize.get("custom-grid-lines")

        init_data.update(
            drop_none(
                {
                    # Labels
                    "label_column": label_column,
                    "label_alignment": visualize.get_str("label-alignment"),
                    "block_labels": visualize.get_bool("block-labels"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "value_label_alignment": visualize.get_str("value-label-alignment"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "swap_labels": visualize.get_bool("swap-labels"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    # Horizontal axis
                    "bar_column": axes.get_str("bars"),
                    "force_grid": visualize.get_bool("force-grid"),
                    "tick_position": visualize.get_str("tick-position"),
                    "axis_label_format": visualize.get_str("axis-label-format"),
                    # Appearance
                    "base_color": base_color,
                    "color_column": color_column,
                    "rules": visualize.get_bool("rules"),
                    "thick_bars": visualize.get_bool("thick"),
                    "background": visualize.get_bool("background"),
                    # Sorting and grouping
                    "sort_bars": visualize.get_bool("sort-bars"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "groups_column": axes.get_str("groups"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    "show_category_labels": visualize.get_bool("show-category-labels"),
                    # Annotations
                    "highlighted_series": visualize.get_list("highlighted-series"),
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

        # Overlays: a list, or a dictionary keyed by ID
        overlays = visualize.get("overlays")
        if isinstance(overlays, dict):
            overlays = list(overlays.values())
        if isinstance(overlays, list):
            init_data["overlays"] = [
                BarOverlay.model_validate(overlay, context=FROM_DATAWRAPPER)
                for overlay in overlays
            ]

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
