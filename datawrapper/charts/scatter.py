import contextlib
from typing import Any, Literal, cast

from pydantic import ConfigDict, Field, ValidationError, field_validator

from datawrapper.charts.models.known_settings import FROM_DATAWRAPPER, KnownSettings

from .base import BaseChart
from .enums import (
    DateFormat,
    NumberFormat,
    PlotHeightMode,
    RegressionMethod,
    ScatterAxisPosition,
    ScatterGridLines,
    ScatterShape,
    ScatterSize,
)
from .models import ColorByColumnMixin
from .models.colors import ColorValue, read_color
from .models.mixins import StoredConnectorAnnotationsMixin
from .models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import StoredConnectorTextAnnotation
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import ColorCategory, CustomRange, PlotHeight


class ScatterCustomLine(KnownSettings):
    """The two end points of a custom trend line, for the Datawrapper API's 'custom-line' attribute.

    Datawrapper draws the line when ``ScatterPlot.regression`` is on and
    ``ScatterPlot.regression_method`` is ``"custom"``.

    Examples:
        >>> line = ScatterCustomLine(pt_from=(1, 2), pt_to=(6, 10))
        >>> line.pt_to
        (6, 10)
        >>> line.unlimited
        False
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={"examples": [{"pt_from": [1, 1], "pt_to": [6, 10]}]},
    )

    #: Where the line starts, as an x value and a y value
    pt_from: tuple[str | int | float, str | int | float] = Field(
        default=("", ""),
        alias="pt-from",
        description="Where the line starts, as an x value and a y value",
    )

    #: Where the line ends, as an x value and a y value
    pt_to: tuple[str | int | float, str | int | float] = Field(
        default=("", ""),
        alias="pt-to",
        description="Where the line ends, as an x value and a y value",
    )

    #: Whether the line runs on past its two end points to the edges of the plot
    unlimited: bool = Field(
        default=False,
        description="Whether the line runs on past its two end points to the edges of the plot",
    )

    @field_validator("pt_from", "pt_to", mode="before")
    @classmethod
    def points_from_lists(cls, value: object) -> object:
        """Accept a list, which is how Datawrapper saves a point, as a pair.

        Args:
            value: The point as given.

        Returns:
            A tuple when a list was given, otherwise the value unchanged.

        Examples:
            >>> ScatterCustomLine.points_from_lists([1, 2])
            (1, 2)
        """
        return tuple(value) if isinstance(value, list) else value


class ScatterPlot(StoredConnectorAnnotationsMixin, ColorByColumnMixin, BaseChart):
    """A scatter plot: how two numbers relate, with one dot for each row.

    Use it to look for a pattern between two measures, or for rows that do not fit
    it. It is the only chart here with a number on each axis. To compare values item
    by item, use ``DotPlot`` or ``BarChart``.

    Data: One row per dot. The first number column is the x axis and the second the
    y axis. ``x_column`` and ``y_column`` name others, and ``size_column``,
    ``color_column``, ``shape_column`` and ``label_column`` use more columns.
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
                    "chart-type": "d3-scatter-plot",
                    "title": "GDP vs Life Expectancy",
                    "data": [
                        {
                            "Country": "USA",
                            "GDP": 60000,
                            "Life Expectancy": 79,
                            "Population": 330,
                        },
                        {
                            "Country": "China",
                            "GDP": 15000,
                            "Life Expectancy": 76,
                            "Population": 1400,
                        },
                        {
                            "Country": "India",
                            "GDP": 7000,
                            "Life Expectancy": 69,
                            "Population": 1380,
                        },
                    ],
                    "x_column": "GDP",
                    "y_column": "Life Expectancy",
                    "size_column": "Population",
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-scatter-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-scatter-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Horizontal axis
    #

    #: The column to use for the x-axis
    x_column: str | None = Field(
        default=None,
        alias="x-column",
        description="The column to use for the x-axis",
    )

    #: The range for the x-axis
    # Any: limits may be numbers, numpy numbers or dates, which a JSON-only type rejects.
    #: The range for the x-axis
    x_range: tuple[Any, Any] | list[Any] = Field(
        default=("", ""),
        alias="x-range",
        description="The range for the x-axis",
    )

    #: Custom ticks for the x-axis
    # Any: ticks may be numbers, numpy numbers or dates, which a JSON-only type rejects.
    #: Custom ticks for the x-axis
    x_ticks: list[Any] = Field(
        default_factory=list,
        alias="x-ticks",
        description="Custom ticks for the x-axis",
    )

    #: Set the x-axis on a Logarithmic scale
    x_log: bool = Field(
        default=False,
        alias="x-log",
        description="Set the x-axis on a Logarithmic scale",
    )

    #: Format of the x-axis ticks (use DateFormat or NumberFormat enum or custom format strings)
    x_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="x-format",
        description="Format of the x-axis ticks. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The position of the x-axis ticks and labels
    x_position: ScatterAxisPosition | str = Field(
        default="bottom",
        alias="x-position",
        description="The position of the x-axis ticks and labels",
    )

    #: How to display x-axis grid lines
    x_grid_lines: ScatterGridLines | str = Field(
        default="on",
        alias="x-grid-lines",
        description="How to display x-axis grid lines",
    )

    #
    # Vertical axis
    #

    #: The column to use for the y-axis
    y_column: str | None = Field(
        default=None,
        alias="y-column",
        description="The column to use for the y-axis",
    )

    #: The range for the y-axis
    # Any: limits may be numbers, numpy numbers or dates, which a JSON-only type rejects.
    #: The range for the y-axis
    y_range: tuple[Any, Any] | list[Any] = Field(
        default=("", ""),
        alias="y-range",
        description="The range for the y-axis",
    )

    #: Custom ticks for the y-axis
    # Any: ticks may be numbers, numpy numbers or dates, which a JSON-only type rejects.
    #: Custom ticks for the y-axis
    y_ticks: list[Any] = Field(
        default_factory=list,
        alias="y-ticks",
        description="Custom ticks for the y-axis",
    )

    #: Set the y-axis on a Logarithmic scale
    y_log: bool = Field(
        default=False,
        alias="y-log",
        description="Set the y-axis on a Logarithmic scale",
    )

    #: Format of the y-axis ticks (use DateFormat or NumberFormat enum or custom format strings)
    y_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="y-format",
        description="Format of the y-axis ticks. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The position of the y-axis ticks and labels
    y_position: ScatterAxisPosition | str = Field(
        default="left",
        alias="y-position",
        description="The position of the y-axis ticks and labels",
    )

    #: How to display y-axis grid lines
    y_grid_lines: ScatterGridLines | str = Field(
        default="on",
        alias="y-grid-lines",
        description="How to display y-axis grid lines",
    )

    #
    # Color
    #

    #: The color of everything without a color of its own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of everything without a color of its own: a palette number or a color such as #c71e1d",
    )

    #: How solid the points are, from 0 (invisible) to 1 (solid)
    opacity: float = Field(
        default=1.0,
        description="How solid the points are, from 0 (invisible) to 1 (solid)",
    )

    #: Whether to show an outline stroke on points
    outlines: bool = Field(
        default=False,
        description="Whether to show an outline stroke on points",
    )

    #: The color of the outline stroke
    color_outline: ColorValue = Field(
        default="#fff",
        alias="color-outline",
        description="The color of the outline stroke (palette index or hex string)",
    )

    #: Whether to stack the color key above the size legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether to stack the color key and the size legend on top of one another instead of side by side",
    )

    #: Whether the legend is interactive and highlights the matching points on hover
    hover_highlight: bool = Field(
        default=True,
        alias="hover-highlight",
        description="Whether hovering over the legend highlights the matching points in the chart",
    )

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: The column with the color for the points
    color_column: str = Field(
        default="",
        alias="color-column",
        description="The column with the color for the points",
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

    #: A list of columns to exclude from the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of columns to exclude from the color key",
    )

    #
    # Size
    #

    #: How the size is set
    size: ScatterSize | str = Field(
        default="fixed",
        description="How the size is set: 'fixed' or 'dynamic'. If you set size_column and leave this unset, the chart is saved with 'dynamic', as Datawrapper does. Otherwise the default is 'fixed'.",
    )

    #: The fixed size, if it's set that way
    fixed_size: int | float = Field(
        default=5,
        alias="fixed-size",
        description="The fixed size, if it's set that way",
    )

    #: The dynamic column to size with
    size_column: str | None = Field(
        default=None,
        alias="size-column",
        description="The dynamic column to size with",
    )

    #: The maximum size of a dynamic setting
    max_size: int | float = Field(
        default=10,
        alias="max-size",
        description="The maximum size of a dynamic setting",
    )

    #: Which version of the point size scale to use
    shape_size_version: Literal[0, 1, 2] | None = Field(
        default=1,
        alias="shape-size-version",
        description="Which version of the point size scale to use. New charts use 1, as in Datawrapper. None leaves the setting out. A chart that was saved without it is read as None and stays that way, because Datawrapper draws its points at a different size.",
    )

    #: Whether to reduce the size on mobile phones
    responsive_symbol_size: bool = Field(
        default=False,
        alias="responsive-symbol-size",
        description="Whether to reduce the size on mobile phones",
    )

    #: Whether to show a legend that says which number each symbol size stands for
    show_size_legend: bool = Field(
        default=False,
        alias="show-size-legend",
        description="Whether to show a legend that says which number each symbol size stands for",
    )

    #: Where the size legend sits:
    #: above, below or in a corner of the plot, such as inside-left-top
    size_legend_position: Literal[
        "above",
        "below",
        "inside-left-top",
        "inside-center-top",
        "inside-right-top",
        "inside-left-bottom",
        "inside-center-bottom",
        "inside-right-bottom",
    ] = Field(
        default="above",
        alias="size-legend-position",
        description="Where the size legend sits: above, below or in a corner of the plot, such as inside-left-top",
    )

    #: The percentage offset of the size legend on the x-axis
    legend_offset_x: int = Field(
        default=0,
        alias="legend-offset-x",
        description="The percentage offset of the size legend on the x-axis",
    )

    #: The percentage offset of the size legend on the y-axis
    legend_offset_y: int = Field(
        default=0,
        alias="legend-offset-y",
        description="The percentage offset of the size legend on the y-axis",
    )

    #: How to format the values of the size legend
    size_legend_values_format: Literal["auto", "custom"] = Field(
        default="auto",
        alias="size-legend-values-format",
        description="How to format the values of the size legend",
    )

    #: The list of values to include in the size legend
    size_legend_values: list[int | float] | None = Field(
        default=None,
        alias="size-legend-values",
        description=(
            "The list of values to include in the size legend, used when "
            "size_legend_values_format is 'custom'. Datawrapper's own default is "
            "null, so it is saved as null when not set."
        ),
    )

    #: How the circles in the size legend are drawn
    size_legend_type: Literal["stacked", "nested"] = Field(
        default="stacked",
        alias="size-legend-type",
        description="How the circles in the size legend are drawn: 'stacked' side by side, or 'nested' inside one another",
    )

    #: Where to put the value labels on the size legend
    size_legend_label_position: Literal["below", "right"] = Field(
        default="right",
        alias="size-legend-label-position",
        description="Where to put the value labels on the size legend",
    )

    #: How to format the size legend label values (use DateFormat or NumberFormat enum or custom format strings)
    size_legend_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="size-legend-label-format",
        description="How to format the size legend label values. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to show a size legend title
    size_legend_title_enabled: bool = Field(
        default=True,
        alias="size-legend-title-enabled",
        description="Whether to show a size legend title",
    )

    #: What to put in the size legend title
    size_legend_title: str = Field(
        default="",
        alias="size-legend-title",
        description="What to put in the size legend title",
    )

    #: Where to put the size legend title
    size_legend_title_position: Literal["left", "right", "above", "below"] = Field(
        default="left",
        alias="size-legend-title-position",
        description="Where to put the size legend title",
    )

    #: The maximum width of the size legend title in pixels
    size_legend_title_width: int | float = Field(
        default=200,
        alias="size-legend-title-width",
        description="The maximum width of the size legend title in pixels",
    )

    #
    # Shape
    #

    #: Where the shape of each point comes from:
    #: fixed (every point takes fixed_shape) or dynamic (a column of the data picks
    #: it, using symbol)
    shape: ScatterShape | str = Field(
        default="fixed",
        description="Where the shape of each point comes from: fixed (every point takes fixed_shape) or dynamic (a column of the data picks it, using symbol)",
    )

    #: The shape of every point when shape is fixed, such as symbolCircle. Use
    #: ScatterShape for the choices
    fixed_shape: ScatterShape | str = Field(
        default="symbolCircle",
        alias="fixed-symbol",
        description="The shape of every point when shape is fixed, such as symbolCircle. Use ScatterShape for the choices",
    )

    #: Which shape each category gets when the shape comes from a column, such as
    #: {'Before': 1, 'After': 2}. The shapes are 0 circle, 1 cross, 2 diamond, 3
    #: square, 4 star, 5 triangle, 6 three-pointed Y and 7 upside-down triangle
    symbol: dict[str, int] = Field(
        default_factory=dict,
        description="Which shape each category gets when the shape comes from a column, such as {'Before': 1, 'After': 2}. The shapes are 0 circle, 1 cross, 2 diamond, 3 square, 4 star, 5 triangle, 6 three-pointed Y and 7 upside-down triangle",
    )

    #: The columns to get the variable shapes for
    shape_column: str | None = Field(
        default=None,
        alias="shape-column",
        description="The columns to get the variable shapes for",
    )

    #
    # Trend line
    #

    #: Whether or not to show a regression line
    regression: bool = Field(
        default=False,
        description="Whether or not to show a regression line",
    )

    #: The regression method to use
    regression_method: RegressionMethod | str = Field(
        default="linear",
        alias="regression-method",
        description="The regression method to use",
    )

    #: The end points of a custom trend line
    custom_line: ScatterCustomLine | None = Field(
        default=None,
        alias="custom-line",
        description="The two end points of a custom trend line. Datawrapper draws it when regression is on and regression_method is 'custom'. Takes a ScatterCustomLine or a dictionary such as {'pt-from': [1, 1], 'pt-to': [6, 10]}",
    )

    #
    # Appearance
    #

    #: How to set the plot height
    plot_height_mode: PlotHeightMode | str = Field(
        default="fixed",
        alias="plot-height-mode",
        description="How to set the plot height",
    )

    #: The fixed height of the plot
    plot_height_fixed: int | float = Field(
        default=300,
        alias="plot-height-fixed",
        description="The fixed height of the plot",
    )

    #: The ratio of the plot height
    plot_height_ratio: float = Field(
        default=0.5,
        alias="plot-height-ratio",
        description="The ratio of the plot height",
    )

    check_plot_height_mode = choice_validator("plot_height_mode", enum=PlotHeightMode)
    check_axis_positions = choice_validator(
        "x_position", "y_position", enum=ScatterAxisPosition
    )
    check_grid_lines = choice_validator(
        "x_grid_lines", "y_grid_lines", enum=ScatterGridLines
    )
    check_size = choice_validator("size", enum=ScatterSize)
    check_fixed_shape = choice_validator("fixed_shape", enum=ScatterShape)
    check_regression_method = choice_validator(
        "regression_method",
        enum=RegressionMethod,
        extra=("polynomial-2", "polynomial-3"),
    )
    check_opacity = range_validator("opacity", minimum=0, maximum=1)
    check_ranges = pair_validator("x_range", "y_range")

    @field_validator("custom_line", mode="before")
    @classmethod
    def custom_line_from_dict(cls, value: object) -> object:
        """Turn a plain dictionary into a ``ScatterCustomLine``.

        Args:
            value: The custom line as given.

        Returns:
            A ``ScatterCustomLine`` when a dictionary was given, otherwise the
            value unchanged.

        Examples:
            >>> ScatterPlot.custom_line_from_dict({"pt-to": [6, 10]}).pt_to
            (6, 10)
        """
        if isinstance(value, dict):
            return ScatterCustomLine.model_validate(value)
        return value

    #
    # Annotations
    #

    #: Extra lines and shapes to draw on the plot, written in Datawrapper's own
    #: text format. See
    #: https://www.datawrapper.de/docs/scatterplots-add-custom-lines-and-areas
    custom_lines: str = Field(
        default="",
        alias="custom-lines",
        description="Extra lines and shapes to draw on the plot, written in Datawrapper's own text format. See https://www.datawrapper.de/docs/scatterplots-add-custom-lines-and-areas",
    )

    #
    # Labeling
    #

    #: The column to use for the labels
    label_column: str | None = Field(
        default=None,
        alias="label-column",
        description="The column to use for the labels",
    )

    #: Whether to label points wherever there is room. When off, only the points
    #: in add_labels get labels
    auto_labels: bool = Field(
        default=True,
        alias="auto-labels",
        description="Whether to label points wherever there is room. When off, only the points in add_labels get labels",
    )

    #: Points that always get a label, named by their text in the label column.
    #: Set the column with label_column
    add_labels: list[Any] = Field(
        default_factory=list,
        alias="add-labels",
        description="Points that always get a label, named by their text in the label column. Set the column with label_column",
    )

    #: Whether to highlight labeled symbols
    highlight_labeled: bool = Field(
        default=True,
        alias="highlight-labeled",
        description="Whether to highlight labeled symbols",
    )

    #: How to format the values shown as point labels
    label_format: DateFormat | NumberFormat | str = Field(
        default="auto",
        alias="label-format",
        description="How to format the values shown as point labels, when the label column holds numbers or dates. Use DateFormat for dates, NumberFormat for numbers, or a custom format string such as 'YYYY'.",
    )

    #
    # Tooltips
    #

    #: Whether to show a box of details when a reader points at the chart
    tooltip_enabled: bool = Field(
        default=True,
        alias="tooltip-enabled",
        description="Whether to show a box of details when a reader points at the chart",
    )

    #: The heading of the tooltip. Put a column name in double braces to fill in its
    #: value, in lower case with underscores for spaces, such as
    #: ``{{ minimum_wage }}`` for ``Minimum wage``
    tooltip_title: str = Field(
        default="",
        alias="tooltip-title",
        description="The heading of the tooltip. Put a column name in double braces to fill in its value, in lower case with underscores for spaces, such as {{ minimum_wage }} for Minimum wage",
    )

    #: The text of the tooltip. Put a column name in double braces to fill in its
    #: value, in lower case with underscores for spaces, such as
    #: ``{{ minimum_wage }}`` for ``Minimum wage``
    tooltip_body: str = Field(
        default="",
        alias="tooltip-body",
        description="The text of the tooltip. Put a column name in double braces to fill in its value, in lower case with underscores for spaces, such as {{ minimum_wage }} for Minimum wage",
    )

    #: Whether the tooltip is sticky on click
    tooltip_sticky: bool = Field(
        default=False,
        alias="tooltip-sticky",
        description="Whether the tooltip is sticky on click",
    )

    #: The old-style tooltip Datawrapper keeps beside the current one
    tooltip_legacy: dict[str, object] | None = Field(
        default=None,
        alias="tooltip-legacy",
        description=(
            "The old-style tooltip that Datawrapper keeps in tooltip.legacy on "
            "charts made before tooltips changed. It holds the old title and body "
            "text and a fields map with one entry per data column. The library "
            "does not use it: it is kept only so reading and saving a chart does "
            "not lose it, and it is written back exactly as read. Leave it as None "
            "on new charts."
        ),
    )

    def _saved_size(self) -> str:
        """Pick the size mode to save.

        Datawrapper draws points sized by the size column when one is set and
        the size mode was never chosen. To match, a chart with a size column
        and no explicit ``size`` is saved as "dynamic".

        Returns:
            The size mode to save, "dynamic" or "fixed" (or the value set).

        Example:
            >>> import pandas as pd
            >>> data = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
            >>> ScatterPlot(title="t", data=data, size_column="c")._saved_size()
            'dynamic'
            >>> ScatterPlot(title="t", data=data)._saved_size()
            'fixed'
            >>> ScatterPlot(
            ...     title="t", data=data, size_column="c", size="fixed"
            ... )._saved_size()
            'fixed'
        """
        if self.size_column not in (None, "") and "size" not in self.model_fields_set:
            return "dynamic"
        return self.size

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Set the axes setting
        axes: JsonObject = {}
        if self.x_column not in (None, ""):
            axes["x"] = self.x_column
        if self.y_column not in (None, ""):
            axes["y"] = self.y_column
        if self.size_column not in (None, ""):
            axes["size"] = self.size_column
        if self.shape_column not in (None, ""):
            axes["shape"] = self.shape_column
        if self.label_column not in (None, ""):
            axes["labels"] = self.label_column
        if self.color_column:
            axes["color"] = self.color_column

        # Add axes to metadata
        self._merge_axes(
            model,
            axes,
            modelled=("x", "y", "size", "shape", "labels", "color"),
        )

        # The old-style tooltip is written back only when it was read
        tooltip: JsonObject = {
            "body": self.tooltip_body,
            "title": self.tooltip_title,
            "sticky": self.tooltip_sticky,
            "enabled": self.tooltip_enabled,
            "migrated": True,
        }
        if self.tooltip_legacy is not None:
            # Held as plain objects so tuples are accepted; they save as lists.
            tooltip["legacy"] = cast("JsonObject", self.tooltip_legacy)

        # Written when changed, already saved, or set on purpose (so a reset is sent)
        if (
            not self.hover_highlight
            or "hover-highlight" in visualize
            or "hover_highlight" in self.model_fields_set
        ):
            visualize["hover-highlight"] = self.hover_highlight

        # Written only when set (a chart read back from Datawrapper sets it)
        if self.custom_line is not None:
            visualize["custom-line"] = {
                "pt-from": [*self.custom_line.pt_from],
                "pt-to": [*self.custom_line.pt_to],
                "unlimited": self.custom_line.unlimited,
            }

        # Left out when None: adding it to a chart saved without it resizes its points
        if self.shape_size_version is not None:
            visualize["shape-size-version"] = self.shape_size_version

        # Add chart specific properties to visualize section
        visualize.update(
            {
                # Horizontal axis
                "x-axis": {
                    "log": self.x_log,
                    "range": CustomRange.serialize(self.x_range),
                    "ticks": self.x_ticks,
                },
                "x-format": self.x_format,
                "x-pos": self.x_position,
                "x-grid-lines": self.x_grid_lines,
                # Vertical axis
                "y-axis": {
                    "log": self.y_log,
                    "range": CustomRange.serialize(self.y_range),
                    "ticks": self.y_ticks,
                },
                "y-format": self.y_format,
                "y-pos": self.y_position,
                "y-grid-lines": self.y_grid_lines,
                # Colors
                "base-color": self.base_color,
                "opacity": self.opacity,
                "outlines": self.outlines,
                "color-outline": self.color_outline,
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key,
                ),
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                # Size
                "size": self._saved_size(),
                "fixed-size": self.fixed_size,
                "max-size": self.max_size,
                "responsive-symbol-size": self.responsive_symbol_size,
                "show-size-legend": self.show_size_legend,
                "size-legend-position": self.size_legend_position,
                "legend-offset-x": self.legend_offset_x,
                "legend-offset-y": self.legend_offset_y,
                "size-legend-type": self.size_legend_type,
                "size-legend-values-setting": self.size_legend_values_format,
                "size-legend-values": (
                    None
                    if self.size_legend_values is None
                    else [*self.size_legend_values]
                ),
                "size-legend-label-position": self.size_legend_label_position,
                "size-legend-label-format": self.size_legend_label_format,
                "size-legend-title-enabled": self.size_legend_title_enabled,
                "size-legend-title": self.size_legend_title,
                "size-legend-title-position": self.size_legend_title_position,
                "size-legend-title-width": self.size_legend_title_width,
                # Shapes
                "shape": self.shape,
                "fixed-symbol": self.fixed_shape,
                "symbol": {**self.symbol},
                # Trend line
                "regression": self.regression,
                "regression-method": self.regression_method,
                # Appearance
                **PlotHeight.serialize(
                    self.plot_height_mode,
                    self.plot_height_fixed,
                    self.plot_height_ratio,
                ),
                # Annotations
                **self._serialize_annotations(
                    text_annotation_class=StoredConnectorTextAnnotation
                ),
                "custom-lines": self.custom_lines,
                # Labeling
                "auto-labels": self.auto_labels,
                "add-labels": self.add_labels,
                "highlight-labeled": self.highlight_labeled,
                "label-format": self.label_format,
                # Tooltips
                "tooltip": tooltip,
            }
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including scatter plot specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default. The one
        exception is ``shape_size_version``, which becomes ``None``.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the ScatterPlot model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read the sections once, then each area with its own helper
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")

        # Axes columns. A column that is not there is read as None, which is the
        # field's default.
        init_data.update(
            {
                "x_column": axes.get_str("x"),
                "y_column": axes.get_str("y"),
                "size_column": axes.get_str("size"),
                "shape_column": axes.get_str("shape"),
                "label_column": axes.get_str("labels"),
            }
        )
        color_column = axes.get_str("color")
        if color_column is not None:
            init_data["color_column"] = color_column

        init_data.update(cls._read_axis(visualize, "x"))
        init_data.update(cls._read_axis(visualize, "y"))
        init_data.update(cls._read_colors(visualize))
        init_data.update(cls._read_size(visualize))
        # None when missing: Datawrapper draws larger points for a chart saved without
        # a scale than for one saved with the default of 1.
        init_data["shape_size_version"] = visualize.get_int("shape-size-version")
        init_data.update(cls._read_shapes_and_labels(visualize))
        init_data.update(cls._read_tooltip(visualize.section("tooltip")))

        # Settings the shared mixins and serializers read
        shared = visualize.as_dict()
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(PlotHeight.deserialize(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared, text_annotation_class=StoredConnectorTextAnnotation
            )
        )

        return init_data

    @classmethod
    def _read_axis(cls, visualize: SettingsReader, axis: str) -> InitData:
        """Read the settings of one axis.

        Args:
            visualize: The ``metadata.visualize`` settings.
            axis: Which axis to read, ``"x"`` or ``"y"``.

        Returns:
            The starting values for that axis (``x_log``, ``x_range``,
            ``x_ticks``, ``x_format``, ``x_position`` and ``x_grid_lines``, or
            the ``y_`` versions). A missing or odd axis block gives the usual
            defaults: not logarithmic, no range, no ticks.

        Examples:
            >>> ScatterPlot._read_axis(
            ...     SettingsReader({"x-axis": {"log": True}, "x-pos": "top"}), "x"
            ... )
            {'x_log': True, 'x_range': ['', ''], 'x_ticks': [], 'x_position': 'top'}
        """
        settings = visualize.section(f"{axis}-axis")
        axis_range = settings.get_list("range")
        init_data: InitData = {
            f"{axis}_log": settings.get_bool("log", False),
            f"{axis}_range": ["", ""] if axis_range is None else axis_range,
            f"{axis}_ticks": settings.get_list("ticks", []),
        }
        init_data.update(
            drop_none(
                {
                    f"{axis}_format": visualize.get_str(f"{axis}-format"),
                    f"{axis}_position": visualize.get_str(f"{axis}-pos"),
                    f"{axis}_grid_lines": visualize.get_str(f"{axis}-grid-lines"),
                }
            )
        )
        return init_data

    @classmethod
    def _read_colors(cls, visualize: SettingsReader) -> InitData:
        """Read the color settings.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the color fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> ScatterPlot._read_colors(SettingsReader({"base-color": "#ff0000"}))
            {'base_color': '#ff0000'}
        """
        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")
        return drop_none(
            {
                "base_color": base_color,
                "opacity": visualize.get_float("opacity"),
                "outlines": visualize.get_bool("outlines"),
                "color_outline": read_color(visualize, "color-outline"),
                "show_color_key": visualize.get_bool("show-color-key"),
                "stack_color_legend": visualize.get_bool("stack-color-legend"),
                "hover_highlight": visualize.get_bool("hover-highlight"),
            }
        )

    @classmethod
    def _read_size(cls, visualize: SettingsReader) -> InitData:
        """Read the symbol size settings and the size legend.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the size fields. Settings that are missing
            or the wrong kind are left out. ``deserialize_model`` reads
            ``shape_size_version`` itself, since a missing one becomes ``None``.

        Examples:
            >>> ScatterPlot._read_size(SettingsReader({"max-size": 12}))
            {'max_size': 12}
        """
        return drop_none(
            {
                "size": visualize.get_str("size"),
                "fixed_size": visualize.get_number("fixed-size"),
                "max_size": visualize.get_number("max-size"),
                "responsive_symbol_size": visualize.get_bool("responsive-symbol-size"),
                "show_size_legend": visualize.get_bool("show-size-legend"),
                "size_legend_position": visualize.get_str("size-legend-position"),
                "legend_offset_x": visualize.get_int("legend-offset-x"),
                "legend_offset_y": visualize.get_int("legend-offset-y"),
                "size_legend_type": visualize.get_str("size-legend-type"),
                "size_legend_values_format": visualize.get_str(
                    "size-legend-values-setting"
                ),
                "size_legend_values": visualize.get_list("size-legend-values"),
                "size_legend_label_position": visualize.get_str(
                    "size-legend-label-position"
                ),
                "size_legend_label_format": visualize.get_str(
                    "size-legend-label-format"
                ),
                "size_legend_title_enabled": visualize.get_bool(
                    "size-legend-title-enabled"
                ),
                "size_legend_title": visualize.get_str("size-legend-title"),
                "size_legend_title_position": visualize.get_str(
                    "size-legend-title-position"
                ),
                "size_legend_title_width": visualize.get_number(
                    "size-legend-title-width"
                ),
            }
        )

    @classmethod
    def _read_shapes_and_labels(cls, visualize: SettingsReader) -> InitData:
        """Read the shapes, trend line, custom lines and point labels.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for these fields. Settings that are missing or
            the wrong kind are left out. ``symbol`` is always set: Datawrapper
            saves an empty map as an empty list, which is read as ``{}``.

        Examples:
            >>> ScatterPlot._read_shapes_and_labels(SettingsReader({"symbol": []}))
            {'symbol': {}}
        """
        init_data: InitData = drop_none(
            {
                # Shapes
                "shape": visualize.get_str("shape"),
                "fixed_shape": visualize.get_str("fixed-symbol"),
                # Trend line
                "regression": visualize.get_bool("regression"),
                "regression_method": visualize.get_str("regression-method"),
                "custom_lines": visualize.get_str("custom-lines"),
                # Labeling
                "auto_labels": visualize.get_bool("auto-labels"),
                "add_labels": visualize.get_list("add-labels"),
                "highlight_labeled": visualize.get_bool("highlight-labeled"),
                "label_format": visualize.get_str("label-format"),
            }
        )
        init_data["symbol"] = visualize.get_dict("symbol", {})
        custom_line = visualize.get_dict("custom-line")
        if custom_line is not None:
            # Points that are not text or numbers can only be bad API data
            with contextlib.suppress(ValidationError):
                init_data["custom_line"] = ScatterCustomLine.model_validate(
                    custom_line, context=FROM_DATAWRAPPER
                )
        return init_data

    @classmethod
    def _read_tooltip(cls, tooltip: SettingsReader) -> InitData:
        """Read the tooltip settings.

        Args:
            tooltip: The ``tooltip`` settings inside ``metadata.visualize``.

        Returns:
            The starting values for the tooltip fields. A missing tooltip gives
            the usual defaults. ``tooltip_legacy`` is set only when the old-style
            tooltip is there.

        Examples:
            >>> ScatterPlot._read_tooltip(SettingsReader({"title": "Hi"}))[
            ...     "tooltip_title"
            ... ]
            'Hi'
        """
        init_data: InitData = {
            "tooltip_enabled": tooltip.get_bool("enabled", True),
            "tooltip_title": tooltip.get_str("title", ""),
            "tooltip_body": tooltip.get_str("body", ""),
            "tooltip_sticky": tooltip.get_bool("sticky", False),
        }
        legacy = tooltip.get_dict("legacy")
        if legacy is not None:
            init_data["tooltip_legacy"] = legacy
        return init_data
