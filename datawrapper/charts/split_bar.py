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


class SplitBarTextAnnotation(RowTextAnnotation):
    """A text annotation on a split bar chart.

    A split bar chart draws one panel for each data column, so on top of the row
    position of a :class:`~datawrapper.charts.RowTextAnnotation` (``row_index``
    and ``row_offset``) Datawrapper places the text with the ``column`` and
    ``plot`` (panel) it belongs to. ``x`` is a position on the value axis.

    Examples:
        >>> note = SplitBarTextAnnotation(
        ...     text="Big jump", x="63.8", column="Women", row_index=4, row_offset=-2
        ... )
        >>> note.serialize_model()["position"]
        {'x': '63.8', 'rowIndex': 4, 'rowOffset': -2, 'column': 'Women'}
    """

    position_keys: ClassVar[tuple[str, ...]] = (
        *RowTextAnnotation.position_keys,
        "plot",
        "column",
    )

    #: The data column (panel) the annotation sits in
    column: str | None = Field(
        default=None,
        description="The name of the data column (panel) the annotation sits in",
    )

    #: The panel the annotation is drawn in
    plot: str | None = Field(
        default=None,
        description="The name of the panel the annotation is drawn in",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block: the row position plus ``plot`` and ``column``.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> SplitBarTextAnnotation(text="Hi", x=1, plot="Men")._position()
            {'x': 1, 'plot': 'Men'}
        """
        position = super()._position()
        if self.plot is not None:
            position["plot"] = self.plot
        if self.column is not None:
            position["column"] = self.column
        return position


class SplitBarRangeAnnotation(RowRangeAnnotation):
    """A range or line annotation on a split bar chart.

    A split bar chart draws one panel for each data column, so on top of the
    ``group`` of a :class:`~datawrapper.charts.RowRangeAnnotation` Datawrapper
    places the annotation with the ``column`` it belongs to.

    Examples:
        >>> note = SplitBarRangeAnnotation(x0=2, x1=4, column="Women")
        >>> note.serialize_model()["position"]
        {'x0': 2, 'x1': 4, 'column': 'Women'}
    """

    position_keys: ClassVar[tuple[str, ...]] = (
        *RowRangeAnnotation.position_keys,
        "column",
    )

    #: The data column (panel) the annotation sits in
    column: str | None = Field(
        default=None,
        description="The name of the data column (panel) the annotation sits in",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block: the range plus ``group`` and ``column``.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> SplitBarRangeAnnotation(x0=1, x1=2, column="Men")._position()
            {'x0': 1, 'x1': 2, 'column': 'Men'}
        """
        position = super()._position()
        if self.column is not None:
            position["column"] = self.column
        return position


class SplitBarChart(
    AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin, BaseChart
):
    """A split bar chart: one panel of bars for each data column, with the rows lined up.

    Use it to compare items within each of several numbers, or for a population
    pyramid. To compare the numbers within each item, use ``GroupedBarChart``.

    Data: One row per item. The first column holds the labels, and every other
    column is one panel.

    Each data column after the first gets its own panel, side by side, with the
    bars of every row lined up. With ``mirror_bars`` the first panel is flipped to
    face the second, which makes a population pyramid.

    Examples:
        >>> chart = SplitBarChart(title="Population by age")
        >>> chart.chart_type
        'd3-bars-split'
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
                    "chart-type": "d3-bars-split",
                    "title": "Population by age and sex",
                    "source_name": "Destatis",
                    "source_url": "https://www.destatis.de/",
                    "mirror-bars": True,
                    "data": [
                        {"Age": "0-30", "Men": "20", "Women": "19"},
                        {"Age": "30-60", "Men": "22", "Women": "22"},
                        {"Age": "60-90", "Men": "12", "Women": "15"},
                    ],
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-bars-split"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-bars-split",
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

    #: Whether to move labels to a separate line
    block_labels: bool = Field(
        default=False,
        alias="block-labels",
        description="Whether to move labels to a separate line",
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

    #: Whether or not to show the x grid
    force_grid: bool = Field(
        default=False,
        alias="force-grid",
        description="Whether or not to show the x grid",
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
        description="A mapping of layer names to colors (a hex string, or a palette index)",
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
        description="The rows to highlight, by name. The others are faded. The name of a panel instead sets its title in bold. Not saved unless set.",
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

    #: Whether to shorten the group labels so they take less room
    compact_group_labels: bool = Field(
        default=False,
        alias="compact-group-labels",
        description="Whether to shorten the group labels so they take less room",
    )

    #
    # Panels
    #

    #: Whether each panel gets its own value axis. This shows the pattern in each
    #: panel, but bar lengths can no longer be compared between panels. It does
    #: nothing when mirror_bars is on
    independent_scales: bool = Field(
        default=False,
        alias="independent-scales",
        description="Whether each panel gets its own value axis. This shows the pattern in each panel, but bar lengths can no longer be compared between panels. It does nothing when mirror_bars is on",
    )

    #: Whether the first two panels grow away from each other from a shared
    #: middle, as in a population pyramid. Datawrapper says it needs exactly two
    #: columns of numbers
    mirror_bars: bool = Field(
        default=False,
        alias="mirror-bars",
        description="Whether the first two panels grow away from each other from a shared middle, as in a population pyramid. Datawrapper says it needs exactly two columns of numbers",
    )

    #: The space between the panels, in pixels
    space_between_cols: int | float | str = Field(
        default=10,
        alias="space-between-cols",
        description=(
            "The space between the panels, in pixels. Datawrapper sometimes "
            "saves it as text, such as '8', and that is kept as it is."
        ),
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
            >>> SplitBarChart(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> SplitBarChart(title="t", replace_flags="1x1")._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if flags["enabled"] is False:
            flags["style"] = "4x3"
        return flags

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[SplitBarTextAnnotation | JsonObject]
    ) -> list[SplitBarTextAnnotation]:
        """Turn dictionaries into ``SplitBarTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``SplitBarTextAnnotation``.

        Returns:
            The annotations, all as ``SplitBarTextAnnotation`` objects.
        """
        return [
            SplitBarTextAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[SplitBarRangeAnnotation | JsonObject]
    ) -> list[SplitBarRangeAnnotation]:
        """Turn dictionaries into ``SplitBarRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``SplitBarRangeAnnotation``.

        Returns:
            The annotations, all as ``SplitBarRangeAnnotation`` objects.
        """
        return [
            SplitBarRangeAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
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
                "compact-group-labels": self.compact_group_labels,
                # Panels
                "independent-scales": self.independent_scales,
                "mirror-bars": self.mirror_bars,
                "space-between-cols": self.space_between_cols,
            }
        )

        # These two are saved only when set: Datawrapper's own definition of a new
        # split bar chart does not list them, and some published charts lack them.
        if self.swap_labels is not None:
            visualize["swap-labels"] = self.swap_labels
        if self.show_category_labels is not None:
            visualize["show-category-labels"] = self.show_category_labels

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
                text_annotation_class=SplitBarTextAnnotation,
                range_annotation_class=SplitBarRangeAnnotation,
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
            Dictionary that can be used to initialize the SplitBarChart model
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

        # Datawrapper saves the space between panels as a number or as text
        space_between_cols = visualize.get_number("space-between-cols")
        if space_between_cols is None:
            space_between_cols = visualize.get_str("space-between-cols")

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
                    "compact_group_labels": visualize.get_bool("compact-group-labels"),
                    # Panels
                    "independent_scales": visualize.get_bool("independent-scales"),
                    "mirror_bars": visualize.get_bool("mirror-bars"),
                    "space_between_cols": space_between_cols,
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
                text_annotation_class=SplitBarTextAnnotation,
                range_annotation_class=SplitBarRangeAnnotation,
            )
        )

        return init_data
