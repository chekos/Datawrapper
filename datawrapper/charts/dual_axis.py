from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    field_validator,
    model_validator,
)

from datawrapper.charts.models.known_settings import KnownSettings

from .base import BaseChart
from .enums import (
    DateFormat,
    GridDisplay,
    GridLabelAlign,
    GridLabelPosition,
    LineInterpolation,
    NumberFormat,
)
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import StoredConnectorTextAnnotation
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import ColorCategory, CustomRange, CustomTicks


class DualAxisValueLabels(KnownSettings):
    """The value labels of a :class:`DualAxisChart`.

    Datawrapper saves this as the ``valueLabels`` setting. Settings
    Datawrapper sends that are not listed here are kept when it is saved.

    Examples:
        >>> DualAxisValueLabels(enabled=True).serialize_model()["placement"]
        'outside'
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        extra="allow",
    )

    #: Whether value labels are drawn
    enabled: bool = Field(default=False, description="Whether value labels are drawn")

    #: Where the labels are drawn, relative to the marks
    placement: str = Field(
        default="outside",
        description="Where the labels are drawn, relative to the marks",
    )

    #: Whether labels that would overlap are hidden
    prevent_overlap: bool = Field(
        default=True,
        alias="preventOverlap",
        description="Whether labels that would overlap are hidden",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the value labels to the shape Datawrapper stores.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> DualAxisValueLabels(prevent_overlap=False).serialize_model()
            {'enabled': False, 'placement': 'outside', 'preventOverlap': False}
        """
        serialized: JsonObject = self.model_dump(by_alias=True, exclude_none=True)
        return serialized


class DualAxisTextAnnotation(StoredConnectorTextAnnotation):
    """A text annotation of a :class:`DualAxisChart`.

    It works like the shared text annotation (and keeps a switched-off connector
    line as stored), and adds ``use_axis_color``: the samples save a
    ``useAxisColor`` flag on each annotation, and it is written only when set.
    The ``y_axis`` field says which axis (``"y"`` or ``"y2"``) the ``y`` value is
    read against.

    Examples:
        >>> note = DualAxisTextAnnotation(
        ...     text="Peak", x="2025/06", y=9, y_axis="y2", use_axis_color=True
        ... )
        >>> note.serialize_model()["useAxisColor"]
        True
        >>> "useAxisColor" in DualAxisTextAnnotation(
        ...     text="a", x=1, y=2
        ... ).serialize_model()
        False
    """

    #: Whether the annotation takes the color of the axis it belongs to
    use_axis_color: bool | None = Field(
        default=None,
        alias="useAxisColor",
        description="Whether the annotation takes the color of its axis. Not saved unless set",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation, adding ``useAxisColor`` when it is set.

        Returns:
            A dictionary in the format the Datawrapper API expects.

        Examples:
            >>> DualAxisTextAnnotation(
            ...     text="a", x=1, y=2, use_axis_color=False
            ... ).serialize_model()["useAxisColor"]
            False
        """
        model = super().serialize_model()
        if self.use_axis_color is not None:
            model["useAxisColor"] = self.use_axis_color
        return model


# The settings come from nine published example charts
# (``tests/samples/dual_axis/``) and are checked against Datawrapper's saved
# definition of the type. Where the library differs from that definition, a live
# check (``scripts/live_check_defaults.py DualAxisChart``) showed Datawrapper draws
# something else when nothing is saved, and the library follows what is drawn (see
# ``KNOWN_DIFFERENCES`` in the parity test). Settings that only some samples use are
# ``None`` and are written only when set.
class DualAxisChart(
    CategoryLabelsOrderMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    AnnotationsMixin,
    BaseChart,
):
    """A dual axis chart: two measures with different units, on a left and a right axis.

    Use it only when both units must share one chart, because readers can mistake
    where the lines cross for a finding. When the units match, use ``LineChart``.
    Two separate charts are often clearer.

    Data: The first column holds the dates or labels, and every other column is a
    series. ``y_columns`` lists the series on the left axis and ``y2_columns`` those
    on the right.

    A dual axis chart draws data columns against two vertical axes: a left axis
    (``y``) and a right axis (``y2``). Each column is drawn as columns, a line or
    an area. The samples set one axis to ``other_mark_type`` and
    ``other_mark_axis`` and give the columns of the other axis a ``lines`` entry;
    per-column settings live in :attr:`lines`.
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
                    "chart-type": "dual-axis",
                    "title": "Rainfall and temperature",
                    "data": [
                        {"Month": "2025/01", "Rainfall": 12, "Temperature": 24},
                        {"Month": "2025/02", "Rainfall": 20, "Temperature": 25},
                        {"Month": "2025/03", "Rainfall": 33, "Temperature": 22},
                    ],
                    "y_columns": ["Temperature"],
                    "y2_columns": ["Rainfall"],
                }
            ]
        },
    )

    #: False:
    #: the type's definition has ``supportsFitHeight``, so its height is fixed.
    sizes_own_height: ClassVar[bool] = False

    #: The type of datawrapper chart to create
    chart_type: Literal["dual-axis"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="dual-axis",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Columns on each axis
    #

    #: The data columns drawn against the left axis
    y_columns: list[str] | None = Field(
        default=None,
        description="The data columns drawn against the left axis. Left out unless set.",
    )

    #: The data columns drawn against the right axis
    y2_columns: list[str] | None = Field(
        default=None,
        description="The data columns drawn against the right axis. Left out unless set.",
    )

    #: How the columns of the 'other' axis are drawn
    other_mark_type: Literal["column", "line", "area"] | str = Field(
        default="column",
        alias="otherMarkType",
        description="How the columns of one axis (the one named by other_mark_axis) are drawn: column, line or area. In the samples the columns of the other axis are the ones set up as lines in `lines`.",
    )

    #: Which axis the columns drawn as other_mark_type belong to:
    #: y (left) or y2 (right)
    other_mark_axis: Literal["y", "y2"] | str = Field(
        default="y",
        alias="otherMarkAxis",
        description="Which axis the columns drawn as other_mark_type belong to: y (left) or y2 (right)",
    )

    #: How the stacked areas are ordered, from bottom to top
    sort_areas: Literal["keep", "asc", "desc"] = Field(
        default="keep",
        alias="sort-areas",
        description="Stacking order of areas, from bottom to top: keep (the order of the data columns), asc (smallest area at the bottom) or desc (largest area at the bottom)",
    )

    #: Whether stacked columns or areas are stacked on top of each other
    stack: bool = Field(
        default=True,
        description="Stack columns or areas (whichever is in other_mark_type) on top of each other. Turn it off to draw them side by side or overlapping",
    )

    #: Whether stacked values are shown as shares of 100%
    stack_to_100: bool = Field(
        default=False,
        alias="stack-to-100",
        description="Change the shown values of stacked columns or areas so that every total adds up to 100%",
    )

    #: Whether to write the total above each stack. It does nothing if some
    #: columns mix positive and negative numbers
    totals_labels: bool = Field(
        default=False,
        alias="totalsLabels",
        description="Whether to write the total above each stack. It does nothing if some columns mix positive and negative numbers",
    )

    #: Whether text labels on the horizontal axis are turned sideways
    rotate_labels: Literal["auto", "on", "off"] = Field(
        default="auto",
        alias="rotate-labels",
        description="Turn text labels on the horizontal axis sideways (by 90 degrees). With auto, they only turn when they would overlap otherwise",
    )

    #: Whether lines are drawn between stacked areas
    area_separator_lines: bool = Field(
        default=False,
        alias="area-separator-lines",
        description="Draw lines between stacked areas to set them apart. Only shows when the other marks are areas",
    )

    #: The color of the lines between stacked areas
    area_separator_color: str | int = Field(
        default=0,
        alias="area-separator-color",
        description="The color of the lines between stacked areas, when area_separator_lines is on. A hex color or a palette index",
    )

    #: How solid areas are
    area_opacity: float = Field(
        default=0.5,
        alias="area-opacity",
        description="How solid areas are, from 0 (see-through) to 1 (solid). Applies to areas when other_mark_type is area",
    )

    #
    # Marks
    #

    #: The space between columns, from 0 (as close as possible) to 100 (as far
    #: apart as possible)
    bar_padding: int | float = Field(
        default=60,
        alias="bar-padding",
        description="The space between columns, from 0 (as close as possible) to 100 (as far apart as possible)",
    )

    #: The interpolation method for lines on the left axis
    interpolation: LineInterpolation | str = Field(
        default="linear",
        description="The interpolation method to use when drawing lines on the left axis",
    )

    #: How lines and areas on the right axis are drawn between points, such as
    #: linear, step or monotone-x. The left axis has its own setting,
    #: interpolation
    interpolation_y2: LineInterpolation | str = Field(
        default="linear",
        alias="interpolation-y2",
        description="How lines and areas on the right axis are drawn between points, such as linear, step or monotone-x. The left axis has its own setting, interpolation",
    )

    #: Settings for individual columns, keyed by column name, as Datawrapper saves them
    lines: dict[str, JsonObject] = Field(
        default_factory=dict,
        description="Settings for individual columns, keyed by column name, in the shape Datawrapper saves them (for example width, symbols, valueLabels or interpolation)",
    )

    #
    # Colors
    #

    #: The color of everything on the left axis without a color of its own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of everything on the left axis without a color of its own: a palette number or a color such as #c71e1d",
    )

    #: The base color for the right axis
    base_color_y2: str | int | None = Field(
        default=None,
        alias="base-color-y2",
        description="The base color for the right axis (palette index or hex string). Left out unless set.",
    )

    #: Whether the base colors are used for the columns of each axis
    use_base_colors: bool = Field(
        default=True,
        alias="useBaseColors",
        description="Whether the base colors are used for the columns of each axis",
    )

    #: A mapping of column names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of column names to colors (hex strings or palette indexes)",
    )

    #: A list of columns to exclude from the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of columns to exclude from the color key",
    )

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: How the color key is laid out:
    #: horizontal (left axis names on the left, right axis names on the right),
    #: vertical (one line for each axis) or combined (all on one line). It does
    #: nothing when every column is on the same axis
    legend_split: str = Field(
        default="horizontal",
        alias="legendSplit",
        description="How the color key is laid out: horizontal (left axis names on the left, right axis names on the right), vertical (one line for each axis) or combined (all on one line). It does nothing when every column is on the same axis",
    )

    #: Whether the color key says which names belong to the left scale and which
    #: to the right. In a horizontal key this shows only when the names do not fit
    #: on one line
    legend_side_keys: bool = Field(
        default=True,
        alias="legendSideKeys",
        description="Whether the color key says which names belong to the left scale and which to the right. In a horizontal key this shows only when the names do not fit on one line",
    )

    #: Whether to stack the color legend
    stack_color_legend: bool | None = Field(
        default=None,
        alias="stack-color-legend",
        description="Whether to stack the color legend. Left out unless set.",
    )

    #: Whether value label colors follow the left-axis columns
    value_label_colors: bool = Field(
        default=True,
        alias="value-label-colors",
        description="Whether value labels on the left axis take the color of their column",
    )

    #: Whether value label colors follow the right-axis columns
    value_label_colors_y2: bool = Field(
        default=True,
        alias="value-label-colors-y2",
        description="Whether value labels on the right axis take the color of their column",
    )

    #
    # Axes
    #

    #: The left axis title
    axis_title_y: str = Field(
        default="",
        alias="axisTitleY",
        description="The title of the left axis",
    )

    #: The right axis title
    axis_title_y2: str = Field(
        default="",
        alias="axisTitleY2",
        description="The title of the right axis",
    )

    #: Whether each axis title takes the base color of its side. It does nothing
    #: on a side whose columns have different colors
    axis_titles_base_color: bool = Field(
        default=True,
        alias="axisTitlesBaseColor",
        description="Whether each axis title takes the base color of its side. It does nothing on a side whose columns have different colors",
    )

    #: Whether the axis titles are shown
    show_y_axis_titles: bool = Field(
        default=False,
        alias="showYAxisTitles",
        description="Whether the axis titles are shown",
    )

    #: Whether to line up the grid lines of the left and right axes. This can add
    #: empty space at the top or bottom. When off, each axis fits its own data
    dual_y_ticks_aligned: bool = Field(
        default=False,
        alias="dualYTicksAligned",
        description="Whether to line up the grid lines of the left and right axes. This can add empty space at the top or bottom. When off, each axis fits its own data",
    )

    #: Whether to line up the ranges of the left and right axes so that both grow
    #: at the same rate, which avoids misleading comparisons
    proportional_y_domains: bool = Field(
        default=False,
        alias="proportionalYDomains",
        description="Whether to line up the ranges of the left and right axes so that both grow at the same rate, which avoids misleading comparisons",
    )

    #: Custom range for the right axis
    custom_range_y2: list[JsonValue] | tuple[JsonValue, JsonValue] | None = Field(
        default=None,
        description="Custom range for the right axis as [min, max]. Left out unless set.",
    )

    #: Custom ticks for the right axis
    custom_ticks_y2: list[JsonValue] | None = Field(
        default=None,
        description="Custom tick positions for the right axis. Left out unless set.",
    )

    #: The grid of the right axis
    y2_grid: GridDisplay | str | bool | None = Field(
        default="ticks",
        description="Grid display setting of the right axis",
    )

    #: The format for the right axis grid labels
    y2_grid_format: NumberFormat | str | None = Field(
        default=None,
        description="Format string for the right axis grid labels. Left out unless set.",
    )

    #: Where the numbers of the vertical axis go:
    #: outside the plot, inside it (above the grid lines), off (hidden) or auto
    #: (outside when there is room, inside on narrow screens)
    y_grid_labels: GridLabelPosition | str = Field(
        default="auto",
        alias="y-grid-labels",
        description="Where the numbers of the vertical axis go: outside the plot, inside it (above the grid lines), off (hidden) or auto (outside when there is room, inside on narrow screens)",
    )

    #: Where the numbers of the right axis go:
    #: outside the plot, inside it (above the grid lines), off (hidden) or auto
    #: (outside when there is room, inside on narrow screens)
    y2_grid_labels: GridLabelPosition | str = Field(
        default="auto",
        alias="y2-grid-labels",
        description="Where the numbers of the right axis go: outside the plot, inside it (above the grid lines), off (hidden) or auto (outside when there is room, inside on narrow screens)",
    )

    #: Which side to put the y-axis labels on
    y_grid_label_align: GridLabelAlign | str = Field(
        default="left",
        alias="y-grid-label-align",
        description="Which side to put the y-axis labels on",
    )

    #
    # Height
    #

    #: How the height of the plot is set:
    #: fixed (a number of pixels) or ratio (a share of the chart's width)
    plot_height_mode: Literal["fixed", "ratio"] = Field(
        default="fixed",
        alias="plotHeightMode",
        description="How the height of the plot is set: fixed (a number of pixels) or ratio (a share of the chart's width)",
    )

    #: The fixed plot height
    plot_height_fixed: int | float | None = Field(
        default=None,
        alias="plotHeightFixed",
        description="The plot height when the mode is fixed. Left out unless set.",
    )

    #: The plot height as a ratio of the width
    plot_height_ratio: int | float = Field(
        default=0.5,
        alias="plotHeightRatio",
        description="The plot height as a ratio of the width, used when the mode is ratio",
    )

    #
    # Labels and tooltips
    #

    #: Whether to write numbers on the chart, and where they go. Set their format
    #: with value_labels_format
    value_labels: DualAxisValueLabels = Field(
        default_factory=DualAxisValueLabels,
        alias="valueLabels",
        description="Whether to write numbers on the chart, and where they go. Set their format with value_labels_format",
    )

    #: The number format of the value labels on the left axis, such as 0.0. Left
    #: out unless set. The right axis has its own setting, value_labels_format_y2
    value_labels_format: str | None = Field(
        default=None,
        alias="value-labels-format",
        description="The number format of the value labels on the left axis, such as 0.0. Left out unless set. The right axis has its own setting, value_labels_format_y2",
    )

    #: The number format of the right axis value labels
    value_labels_format_y2: str | None = Field(
        default=None,
        alias="value-labels-format-y2",
        description="The number format of the right axis value labels. Left out unless set.",
    )

    #: Whether pointing at a name in the color key makes its marks stand out
    hover_highlight: bool = Field(
        default=False,
        alias="hover-highlight",
        description="Whether pointing at a name in the color key makes its marks stand out",
    )

    #: Whether to show a box with the values when a reader points at the chart
    show_tooltips: bool = Field(
        default=True,
        alias="show-tooltips",
        description="Whether to show a box with the values when a reader points at the chart",
    )

    #: Whether the tooltip is headed by the value on the horizontal axis. When
    #: off, Datawrapper shows that value on the axis instead
    show_tooltip_title: bool = Field(
        default=True,
        alias="showTooltipTitle",
        description="Whether the tooltip is headed by the value on the horizontal axis. When off, Datawrapper shows that value on the axis instead",
    )

    #: Whether the tooltip leaves out rows with no data at that point. When off,
    #: they show a dash
    tooltip_auto_hide_no_data: bool = Field(
        default=True,
        alias="tooltipAutoHideNoData",
        description="Whether the tooltip leaves out rows with no data at that point. When off, they show a dash",
    )

    #: The format of the horizontal axis value in tooltips. Use DateFormat for
    #: dates, NumberFormat for numbers or a custom format string. When not set,
    #: the format of the horizontal axis is used
    tooltip_x_format: DateFormat | str | None = Field(
        default=None,
        alias="tooltip-x-format",
        description="The format of the horizontal axis value in tooltips. Use DateFormat for dates, NumberFormat for numbers or a custom format string. When not set, the format of the horizontal axis is used",
    )

    #: The format for the left axis values in tooltips
    tooltip_number_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="tooltip-number-format",
        description="The format for the left axis values in tooltips. Left out unless set.",
    )

    #: The format for the right axis values in tooltips
    tooltip_number_format_y2: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="tooltip-number-format-y2",
        description="The format for the right axis values in tooltips. Left out unless set.",
    )

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[DualAxisTextAnnotation | JsonObject]
    ) -> list[DualAxisTextAnnotation | JsonObject]:
        """Turn dictionary annotations into ``DualAxisTextAnnotation`` objects.

        Args:
            v: Annotation objects or dictionaries.

        Returns:
            The annotations as objects. Objects are kept as they are.
        """
        return [
            DualAxisTextAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    @model_validator(mode="before")
    @classmethod
    def _default_y_grid(cls, data: object) -> object:
        """Give ``y_grid`` the value Datawrapper draws when nothing is saved.

        The shared grid setting defaults to ``"on"``, but a live check
        (``scripts/live_check_defaults.py DualAxisChart``) showed Datawrapper draws
        ``"ticks"`` for dual-axis charts with no ``y-grid`` saved. A model field
        cannot be redefined over a mixin's, so the default is filled in here.

        Args:
            data: The values the chart is being built from.

        Returns:
            The same values, with ``y_grid`` set to ``"ticks"`` when it was not given.

        Example:
            >>> DualAxisChart(title="t").y_grid
            'ticks'
            >>> DualAxisChart(title="t", y_grid="off").y_grid
            'off'
        """
        if isinstance(data, dict) and "y_grid" not in data and "y-grid" not in data:
            return {**data, "y_grid": "ticks"}
        return data

    check_interpolation = choice_validator(
        "interpolation", "interpolation_y2", enum=LineInterpolation, extra=("natural",)
    )
    check_grid = choice_validator(
        "x_grid", "y_grid", "y2_grid", enum=GridDisplay, allow_bool=True
    )
    check_bar_padding = range_validator("bar_padding", minimum=0)
    check_area_opacity = range_validator("area_opacity", minimum=0, maximum=1)
    check_custom_ranges = pair_validator(
        "custom_range_x", "custom_range_y", "custom_range_y2"
    )

    # Settings written only when set: (field, Datawrapper key, how to read it)
    _OPTIONAL_TEXT: ClassVar[tuple[tuple[str, str], ...]] = (
        ("value_labels_format", "value-labels-format"),
        ("value_labels_format_y2", "value-labels-format-y2"),
        ("tooltip_x_format", "tooltip-x-format"),
        ("tooltip_number_format", "tooltip-number-format"),
        ("tooltip_number_format_y2", "tooltip-number-format-y2"),
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> chart = DualAxisChart(title="T", y2_columns=["Rain"])
            >>> chart.serialize_model()["metadata"]["axes"]
            {'y2': ['Rain']}
        """
        model: JsonObject = super().serialize_model()

        axes: JsonObject = {}
        if self.y_columns is not None:
            axes["y"] = list(self.y_columns)
        if self.y2_columns is not None:
            axes["y2"] = list(self.y2_columns)
        self._merge_axes(model, axes, modelled=("y", "y2"))

        visualize = writable_section(model, "metadata", "visualize")
        visualize.update(
            {
                # Columns and marks
                "otherMarkType": self.other_mark_type,
                "otherMarkAxis": self.other_mark_axis,
                "sort-areas": self.sort_areas,
                "stack": self.stack,
                "stack-to-100": self.stack_to_100,
                "totalsLabels": self.totals_labels,
                "rotate-labels": self.rotate_labels,
                "area-separator-lines": self.area_separator_lines,
                "area-opacity": self.area_opacity,
                "bar-padding": self.bar_padding,
                "interpolation": self.interpolation,
                "interpolation-y2": self.interpolation_y2,
                "lines": {name: {**line} for name, line in self.lines.items()},
                # Colors
                "base-color": self.base_color,
                "useBaseColors": self.use_base_colors,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    # Only written when set, so charts keep what they saved.
                    self.exclude_from_color_key or None,
                ),
                "show-color-key": self.show_color_key,
                "legendSplit": self.legend_split,
                "legendSideKeys": self.legend_side_keys,
                "value-label-colors": self.value_label_colors,
                "value-label-colors-y2": self.value_label_colors_y2,
                # Axes
                "axisTitleY": self.axis_title_y,
                "axisTitleY2": self.axis_title_y2,
                "axisTitlesBaseColor": self.axis_titles_base_color,
                "showYAxisTitles": self.show_y_axis_titles,
                "dualYTicksAligned": self.dual_y_ticks_aligned,
                "proportionalYDomains": self.proportional_y_domains,
                "y-grid-labels": self.y_grid_labels,
                "y2-grid-labels": self.y2_grid_labels,
                "y-grid-label-align": self.y_grid_label_align,
                **self._serialize_grid_config(),
                **self._serialize_grid_format(),
                **self._serialize_custom_range(),
                **self._serialize_custom_ticks(),
                # Height
                "plotHeightMode": self.plot_height_mode,
                "plotHeightRatio": self.plot_height_ratio,
                # Labels and tooltips
                "valueLabels": self.value_labels.serialize_model(),
                "hover-highlight": self.hover_highlight,
                "show-tooltips": self.show_tooltips,
                "showTooltipTitle": self.show_tooltip_title,
                "tooltipAutoHideNoData": self.tooltip_auto_hide_no_data,
                # Annotations
                **self._serialize_annotations(
                    text_annotation_class=DualAxisTextAnnotation
                ),
            }
        )

        # Written when changed, already saved, or set on purpose (so a reset is sent)
        if (
            self.area_separator_color != 0
            or "area-separator-color" in visualize
            or "area_separator_color" in self.model_fields_set
        ):
            visualize["area-separator-color"] = self.area_separator_color

        # Written only when set: the samples do not all have them.
        if self.base_color_y2 is not None:
            visualize["base-color-y2"] = self.base_color_y2
        if self.stack_color_legend is not None:
            visualize["stack-color-legend"] = self.stack_color_legend
        if self.plot_height_fixed is not None:
            visualize["plotHeightFixed"] = self.plot_height_fixed
        if self.y2_grid is not None:
            visualize["y2-grid"] = self._grid_text(self.y2_grid)
        if self.y2_grid_format is not None:
            visualize["y2-grid-format"] = self.y2_grid_format
        if self.custom_range_y2 is not None:
            visualize["custom-range-y2"] = CustomRange.serialize(self.custom_range_y2)
        if self.custom_ticks_y2 is not None:
            visualize["custom-ticks-y2"] = CustomTicks.serialize(self.custom_ticks_y2)
        for field, key in self._OPTIONAL_TEXT:
            value = getattr(self, field)
            if value is not None:
                visualize[key] = value
        return model

    @staticmethod
    def _grid_text(value: GridDisplay | str | bool) -> str:
        """Turn a grid setting into the text Datawrapper stores.

        Args:
            value: A ``GridDisplay`` member, text such as ``"on"``, or a boolean.

        Returns:
            The text to save: ``"on"`` or ``"off"`` for a boolean, otherwise the
            text of the value.

        Examples:
            >>> DualAxisChart._grid_text(True)
            'on'
            >>> DualAxisChart._grid_text("ticks")
            'ticks'
        """
        if isinstance(value, bool):
            return "on" if value else "off"
        if isinstance(value, GridDisplay):
            return value.value
        return value

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response, including dual axis settings.

        A setting that is missing, ``null`` or the wrong kind of value is left
        out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint.

        Returns:
            Dictionary that can be used to initialize the DualAxisChart model.

        Examples:
            >>> data = DualAxisChart.deserialize_model(
            ...     {"metadata": {"axes": {"y2": ["Rain"]}}}
            ... )
            >>> data["y2_columns"]
            ['Rain']
        """
        init_data = super().deserialize_model(api_response)

        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        shared = visualize.as_dict()

        axes = metadata.section("axes")
        init_data.update(
            drop_none(
                {
                    "y_columns": cls._column_names(axes.get("y")),
                    "y2_columns": cls._column_names(axes.get("y2")),
                }
            )
        )

        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(cls._read_marks_and_colors(visualize))
        init_data.update(cls._read_axes_and_labels(visualize))
        init_data.update(
            cls._deserialize_annotations(
                shared, text_annotation_class=DualAxisTextAnnotation
            )
        )
        return init_data

    @staticmethod
    def _column_names(value: object) -> list[str] | None:
        """Read a list of column names, or nothing if it is not one.

        Args:
            value: The ``axes.y`` or ``axes.y2`` value.

        Returns:
            The column names, or ``None`` when ``value`` is not a list of text.

        Examples:
            >>> DualAxisChart._column_names(["A", "B"])
            ['A', 'B']
            >>> DualAxisChart._column_names("A") is None
            True
        """
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            return [item for item in value if isinstance(item, str)]
        return None

    @staticmethod
    def _read_color(visualize: SettingsReader, key: str) -> str | int | None:
        """Read a color that is a hex text or a palette number.

        Args:
            visualize: The ``metadata.visualize`` settings.
            key: The setting name, such as ``"base-color"``.

        Returns:
            The text or whole number, or ``None`` when it is missing or another kind.

        Examples:
            >>> DualAxisChart._read_color(
            ...     SettingsReader({"base-color": 7}), "base-color"
            ... )
            7
            >>> DualAxisChart._read_color(SettingsReader({}), "base-color") is None
            True
        """
        text = visualize.get_str(key)
        return text if text is not None else visualize.get_int(key)

    @classmethod
    def _read_marks_and_colors(cls, visualize: SettingsReader) -> InitData:
        """Read how the columns are drawn and colored.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for these fields. Settings that are missing or
            the wrong kind are left out.

        Examples:
            >>> DualAxisChart._read_marks_and_colors(
            ...     SettingsReader({"otherMarkType": "line"})
            ... )["other_mark_type"]
            'line'
        """

        init_data: InitData = drop_none(
            {
                "other_mark_type": visualize.get_str("otherMarkType"),
                "other_mark_axis": visualize.get_str("otherMarkAxis"),
                "sort_areas": visualize.get_str("sort-areas"),
                "stack": visualize.get_bool("stack"),
                "stack_to_100": visualize.get_bool("stack-to-100"),
                "totals_labels": visualize.get_bool("totalsLabels"),
                "rotate_labels": visualize.get_str("rotate-labels"),
                "area_separator_lines": visualize.get_bool("area-separator-lines"),
                "area_separator_color": cls._read_color(
                    visualize, "area-separator-color"
                ),
                "area_opacity": visualize.get_number("area-opacity"),
                "bar_padding": visualize.get_number("bar-padding"),
                "interpolation": visualize.get_str("interpolation"),
                "interpolation_y2": visualize.get_str("interpolation-y2"),
                "base_color": cls._read_color(visualize, "base-color"),
                "base_color_y2": cls._read_color(visualize, "base-color-y2"),
                "use_base_colors": visualize.get_bool("useBaseColors"),
                "show_color_key": visualize.get_bool("show-color-key"),
                "legend_split": visualize.get_str("legendSplit"),
                "legend_side_keys": visualize.get_bool("legendSideKeys"),
                "stack_color_legend": visualize.get_bool("stack-color-legend"),
                "value_label_colors": visualize.get_bool("value-label-colors"),
                "value_label_colors_y2": visualize.get_bool("value-label-colors-y2"),
            }
        )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        init_data["lines"] = {
            name: config
            for name, config in visualize.section("lines").as_dict().items()
            if isinstance(config, dict)
        }
        return init_data

    @classmethod
    def _read_axes_and_labels(cls, visualize: SettingsReader) -> InitData:
        """Read the axis, height, label and tooltip settings.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for these fields. Settings that are missing or
            the wrong kind are left out.

        Examples:
            >>> DualAxisChart._read_axes_and_labels(
            ...     SettingsReader({"axisTitleY2": "Rain"})
            ... )["axis_title_y2"]
            'Rain'
        """
        init_data: InitData = drop_none(
            {
                "axis_title_y": visualize.get_str("axisTitleY"),
                "axis_title_y2": visualize.get_str("axisTitleY2"),
                "axis_titles_base_color": visualize.get_bool("axisTitlesBaseColor"),
                "show_y_axis_titles": visualize.get_bool("showYAxisTitles"),
                "dual_y_ticks_aligned": visualize.get_bool("dualYTicksAligned"),
                "proportional_y_domains": visualize.get_bool("proportionalYDomains"),
                "y_grid_labels": visualize.get_str("y-grid-labels"),
                "y2_grid_labels": visualize.get_str("y2-grid-labels"),
                "y_grid_label_align": visualize.get_str("y-grid-label-align"),
                "y2_grid": visualize.get_str("y2-grid"),
                "y2_grid_format": visualize.get_str("y2-grid-format"),
                "plot_height_mode": visualize.get_str("plotHeightMode"),
                "plot_height_fixed": visualize.get_number("plotHeightFixed"),
                "plot_height_ratio": visualize.get_number("plotHeightRatio"),
                "value_labels": visualize.get_dict("valueLabels"),
                "value_labels_format": visualize.get_str("value-labels-format"),
                "value_labels_format_y2": visualize.get_str("value-labels-format-y2"),
                "hover_highlight": visualize.get_bool("hover-highlight"),
                "show_tooltips": visualize.get_bool("show-tooltips"),
                "show_tooltip_title": visualize.get_bool("showTooltipTitle"),
                "tooltip_auto_hide_no_data": visualize.get_bool(
                    "tooltipAutoHideNoData"
                ),
                "tooltip_x_format": visualize.get_str("tooltip-x-format"),
                "tooltip_number_format": visualize.get_str("tooltip-number-format"),
                "tooltip_number_format_y2": visualize.get_str(
                    "tooltip-number-format-y2"
                ),
            }
        )
        if visualize.has("custom-range-y2"):
            init_data["custom_range_y2"] = CustomRange.deserialize(
                visualize.get("custom-range-y2")
            )
        ticks = visualize.get_str("custom-ticks-y2")
        if ticks is not None:
            init_data["custom_ticks_y2"] = CustomTicks.deserialize(ticks)
        return init_data
