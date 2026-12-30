from typing import Literal

from pydantic import ConfigDict, Field

from .bar import BarOverlay
from .base import BaseChart, JsonObject
from .enums import (
    DateFormat,
    GridDisplay,
    GridLabelAlign,
    GridLabelPosition,
    NumberFormat,
    PlotHeightMode,
    ValueLabelDisplay,
    ValueLabelPlacement,
)
from .models import (
    AnnotationsMixin,
    ColorByColumnMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.settings import (
    InitData,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.validators import choice_validator, pair_validator, range_validator
from .overlays import deserialize_overlays, serialize_overlays
from .serializers import (
    ColorCategory,
    NegativeColor,
    PlotHeight,
    ValueLabels,
)


class ColumnChart(
    AnnotationsMixin,
    ColorByColumnMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A column chart: one number compared across dates or categories, as vertical columns.

    Use it for one series over a few dates, or for a few categories with short
    names. For long names, use ``BarChart``. For several series, use
    ``MultipleColumnChart``, ``GroupedColumnChart`` or ``StackedColumnChart``.

    Data: One row per column. The first column holds the labels and the second the
    heights. Other columns are not drawn.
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
                    "chart-type": "column-chart",
                    "title": "Unemployment Rate Over Time",
                    "source_name": "Bureau of Labor Statistics",
                    "data": [
                        {"date": "2020/01", "Value": 4.0},
                        {"date": "2020/02", "Value": 3.8},
                        {"date": "2020/03", "Value": 4.5},
                    ],
                    "y_grid": True,
                    "show_value_labels": "always",
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["column-chart"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="column-chart",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #: The column with the values to draw (the first number column when not set)
    value_column: str | None = Field(
        default=None,
        alias="value-column",
        description="The column with the values to draw. When not set, Datawrapper draws the first column of numbers. Only matters when disable_tabs is on, which it is unless you turn it off.",
    )

    #
    # Vertical axis (Y-axis) - chart-specific fields
    #

    #: The labeling of the y grid labels
    y_grid_labels: GridLabelPosition | str = Field(
        default="outside",
        alias="y-grid-labels",
        description="The labeling of the y grid labels",
    )

    #: Which side to put the y-axis labels on
    y_grid_label_align: GridLabelAlign | str = Field(
        default="left",
        alias="y-grid-label-align",
        description="Which side to put the y-axis labels on",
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

    #: The negative color to use, if you want one
    negative_color: str | int | None = Field(
        default=None,
        alias="negative-color",
        description="The negative color to use, if you want one (palette index or hex string)",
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

    #: The space between columns, from 0 (as close as possible) to 100 (as far
    #: apart as possible)
    bar_padding: int = Field(
        default=30,
        alias="bar-padding",
        description="The space between columns, from 0 (as close as possible) to 100 (as far apart as possible)",
    )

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

    #: Whether or not to sort the columns by their values
    sort_values: bool = Field(
        default=False,
        alias="sort-values",
        description="Whether or not to sort the columns by their values",
    )

    #: Saved as first or last, but no effect was seen:
    #: Datawrapper sorts by the column of values it draws
    sort_by: Literal["first", "last"] = Field(
        default="first",
        alias="sort-by",
        description="Saved as first or last, but no effect was seen: Datawrapper sorts by the column of values it draws",
    )

    #: Whether to draw two columns of values side by side, such as before and
    #: after
    compare: bool = Field(
        default=False,
        description="Whether to draw two columns of values side by side, such as before and after",
    )

    #: Whether or not to label the difference when comparing
    compare_difference_label: bool = Field(
        default=True,
        description="Whether or not to label the difference when comparing. Only matters when compare is on.",
    )

    #: Whether to hide the tabs that let readers switch between columns of values.
    #: When on, only one column of values is drawn. When off, absolute_scale keeps
    #: the scale the same on every tab
    disable_tabs: bool = Field(
        default=True,
        alias="disable-tabs",
        description="Whether to hide the tabs that let readers switch between columns of values. When on, only one column of values is drawn. When off, absolute_scale keeps the scale the same on every tab",
    )

    #: Whether the tabs share one scale so column heights stay comparable
    absolute_scale: bool = Field(
        default=False,
        alias="absolute-scale",
        description="When several value columns are shown as reader-switchable tabs (see disable_tabs), use one shared scale across all tabs so column heights stay comparable. No effect when tabs are disabled or there is only one value column.",
    )

    #: Colored bars or ranges drawn behind or over the columns
    overlays: list[BarOverlay | JsonObject] = Field(
        default_factory=list,
        description="Colored bars or ranges drawn behind or over the columns",
    )

    #: Whether to flip the order of the columns, so the last one comes first
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to flip the order of the columns, so the last one comes first",
    )

    #
    # Labels
    #

    #: Whether or not to show the color key above the chart
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether or not to show the color key above the chart",
    )

    #: Whether or not to stack the color legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether or not to stack the color legend",
    )

    #: Whether or not to show value labels
    show_value_labels: ValueLabelDisplay | str = Field(
        default="hover",
        alias="show-value-labels",
        description="Whether or not to show value labels",
    )

    #: Where the labels under the columns go when some values are negative:
    #: baseline (along the zero line) or bottom (under the whole chart)
    x_grid_alignment: Literal["baseline", "bottom"] = Field(
        default="baseline",
        alias="xGridAlignment",
        description="Where the labels under the columns go when some values are negative: baseline (along the zero line) or bottom (under the whole chart)",
    )

    #: Whether the labels under the columns are turned sideways:
    #: auto (only when they do not fit), on (always) or off (never)
    rotate_labels: Literal["auto", "on", "off"] = Field(
        default="auto",
        alias="rotate-labels",
        description="Whether the labels under the columns are turned sideways: auto (only when they do not fit), on (always) or off (never)",
    )

    #: How to format the value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_labels_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-labels-format",
        description="How to format the value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Where to place the value labels
    value_labels_placement: ValueLabelPlacement | str = Field(
        default="outside",
        alias="value-labels-placement",
        description="Where to place the value labels",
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

    check_plot_height_mode = choice_validator("plot_height_mode", enum=PlotHeightMode)
    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay, allow_bool=True)
    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_show_value_labels = choice_validator(
        "show_value_labels", enum=ValueLabelDisplay
    )
    check_value_labels_placement = choice_validator(
        "value_labels_placement", enum=ValueLabelPlacement
    )
    check_bar_padding = range_validator("bar_padding", minimum=0)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    @classmethod
    def _deserialize_grid_config(cls, visualize: JsonObject) -> InitData:
        """Override to handle ColumnChart-specific grid fields.

        ColumnChart uses different API fields than other charts:
        - x_grid: Parsed from 'grid-lines-x' dict (not 'x-grid' string): the
          dict's type ("ticks" or "lines") when enabled, otherwise "off"
        - y_grid: Parsed from 'grid-lines' (not 'y-grid' string). Datawrapper
          hides the grid only when the value is false: true, "show" (its own
          default) and any other text all draw it, so they read as True.

        Args:
            visualize: The visualize section from API response

        Returns:
            Dictionary with the ``x_grid`` and ``y_grid`` that were found.

        Examples:
            >>> ColumnChart._deserialize_grid_config(
            ...     {
            ...         "grid-lines-x": {"type": "ticks", "enabled": True},
            ...         "grid-lines": "show",
            ...     }
            ... )
            {'x_grid': 'ticks', 'y_grid': True}
            >>> ColumnChart._deserialize_grid_config(
            ...     {"grid-lines-x": {"enabled": False}}
            ... )
            {'x_grid': 'off'}
        """
        reader = SettingsReader(visualize)
        result: InitData = {}

        # Parse grid-lines-x (dict with type/enabled)
        grid_lines_x = reader.get_dict("grid-lines-x")
        if grid_lines_x is not None:
            grid_x = SettingsReader(grid_lines_x)
            grid_type = grid_x.get_str("type", "")
            result["x_grid"] = (
                grid_type if bool(grid_x.get("enabled")) and grid_type else "off"
            )

        # Parse grid-lines (boolean)
        if reader.has("grid-lines"):
            result["y_grid"] = reader.get("grid-lines") is not False

        return result

    def _serialize_grid_config(self) -> JsonObject:
        """Override to add ColumnChart-specific grid-lines field.

        ColumnChart uses both the standard x-grid and y-grid fields (from mixin)
        and two fields that Datawrapper actually reads: a ``grid-lines``
        boolean that mirrors the y-grid on/off state, and a ``grid-lines-x``
        dict (``type`` and ``enabled``) for the x grid. A live check showed
        Datawrapper ignores ``x-grid`` for column charts.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard grid config from the mixin
        result = super()._serialize_grid_config()

        # The x grid is drawn from grid-lines-x: "ticks" and "lines" draw it,
        # anything else is off. "on" means full lines.
        if self.x_grid is not None:
            x_grid = self.x_grid
            if isinstance(x_grid, bool):
                x_grid = "lines" if x_grid else "off"
            x_grid = str(getattr(x_grid, "value", x_grid)).lower()
            if x_grid == "on":
                x_grid = "lines"
            enabled = x_grid in ("ticks", "lines")
            result["grid-lines-x"] = {
                "type": x_grid if enabled else "",
                "enabled": enabled,
            }

        # Add the ColumnChart-specific grid-lines boolean field
        # This mirrors the y_grid on/off state
        if self.y_grid is not None:
            from .enums import GridDisplay

            # Convert to boolean: "on" or True -> True, "off" or False -> False
            if isinstance(self.y_grid, GridDisplay):
                result["grid-lines"] = self.y_grid == GridDisplay.ON
            elif isinstance(self.y_grid, bool):
                result["grid-lines"] = self.y_grid
            else:
                result["grid-lines"] = self.y_grid.lower() == "on"

        return result

    def _serialize_custom_range(self) -> JsonObject:
        """Override to handle ColumnChart-specific field naming.

        ColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom range config from the mixin
        result = super()._serialize_custom_range()

        # Rename custom-range-y to custom-range for ColumnChart
        if "custom-range-y" in result:
            result["custom-range"] = result.pop("custom-range-y")

        return result

    @classmethod
    def _deserialize_custom_range(cls, visualize: JsonObject) -> InitData:
        """Override to handle ColumnChart-specific field naming.

        ColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

        Args:
            visualize: The visualize section from API response

        Returns:
            The settings found, ready to start the chart.
        """
        # Create a modified visualize dict with renamed field
        modified_visualize = visualize.copy()
        if "custom-range" in modified_visualize:
            modified_visualize["custom-range-y"] = modified_visualize.pop(
                "custom-range"
            )

        # Call the parent deserializer with the modified dict
        return super()._deserialize_custom_range(modified_visualize)

    def _serialize_custom_ticks(self) -> JsonObject:
        """Override to handle ColumnChart-specific field naming.

        ColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom ticks config from the mixin
        result = super()._serialize_custom_ticks()

        # Rename custom-ticks-y to custom-ticks for ColumnChart
        if "custom-ticks-y" in result:
            result["custom-ticks"] = result.pop("custom-ticks-y")

        return result

    @classmethod
    def _deserialize_custom_ticks(cls, visualize: JsonObject) -> InitData:
        """Override to handle ColumnChart-specific field naming.

        ColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

        Args:
            visualize: The visualize section from API response

        Returns:
            The settings found, ready to start the chart.
        """
        # Create a modified visualize dict with renamed field
        modified_visualize = visualize.copy()
        if "custom-ticks" in modified_visualize:
            modified_visualize["custom-ticks-y"] = modified_visualize.pop(
                "custom-ticks"
            )

        # Call the parent deserializer with the modified dict
        return super()._deserialize_custom_ticks(modified_visualize)

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties
        visualize.update(
            {
                # Horizontal and vertical axis (from mixins)
                **self._serialize_grid_config(),
                **self._serialize_grid_format(),
                **self._serialize_custom_range(),
                **self._serialize_custom_ticks(),
                # Vertical axis (chart-specific)
                "yAxisLabels": {
                    "enabled": self.y_grid_labels != "off",
                    "alignment": self.y_grid_label_align,
                    # Datawrapper keeps its own "outside" while the labels are off
                    "placement": "outside"
                    if self.y_grid_labels == "off"
                    else self.y_grid_labels,
                },
                # Appearance
                "base-color": self.base_color,
                "negativeColor": NegativeColor.serialize(self.negative_color),
                "bar-padding": self.bar_padding,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key,
                ),
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                **PlotHeight.serialize(
                    self.plot_height_mode,
                    self.plot_height_fixed,
                    self.plot_height_ratio,
                ),
                # Labels
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                "reverse-order": self.reverse_order,
                "sort-values": self.sort_values,
                "compare": {
                    "enabled": self.compare,
                    "differenceLabel": self.compare_difference_label,
                },
                "disable-tabs": self.disable_tabs,
                "absolute-scale": self.absolute_scale,
                "overlays": list[JsonValue](serialize_overlays(self.overlays)),
                "rotate-labels": self.rotate_labels,
                "xGridAlignment": self.x_grid_alignment,
                **ValueLabels.serialize(
                    show=self.show_value_labels,
                    format_str=self.value_labels_format,
                    placement=self.value_labels_placement,
                    chart_type="column",
                    clear_format="value_labels_format" in self.model_fields_set,
                ),
                # Annotations
                "highlighted-series": list[JsonValue](self.highlighted_series),
            }
        )
        visualize.update(self._serialize_annotations())

        self._write_when_used(
            writable_section(writable_section(model, "metadata"), "visualize"),
            "sort-by",
            "sort_by",
            self.sort_by,
        )

        # Set the drawn column in the axes, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            {"column": self.value_column}
            if self.value_column not in (None, "")
            else {},
            modelled=("column",),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including column chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the ColumnChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        y_axis_labels = visualize.get_dict("yAxisLabels")
        compare = visualize.section("compare")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        # Vertical axis labels: placement when on, "off" when not
        y_grid_labels = None
        y_grid_label_align = None
        if y_axis_labels is not None:
            labels = SettingsReader(y_axis_labels)
            placement = labels.get_str("placement", "outside")
            y_grid_labels = placement if labels.get_bool("enabled", True) else "off"
            y_grid_label_align = labels.get_str("alignment")

        init_data.update(
            drop_none(
                {
                    "value_column": metadata.section("axes").get_str("column"),
                    "y_grid_labels": y_grid_labels,
                    "y_grid_label_align": y_grid_label_align,
                    # Appearance
                    "base_color": base_color,
                    "bar_padding": visualize.get_int("bar-padding"),
                    # Labels
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "sort_values": visualize.get_bool("sort-values"),
                    "disable_tabs": visualize.get_bool("disable-tabs"),
                    "absolute_scale": visualize.get_bool("absolute-scale"),
                    "rotate_labels": visualize.get_str("rotate-labels"),
                    "x_grid_alignment": visualize.get_str("xGridAlignment"),
                    # Annotations
                    "highlighted_series": visualize.get_list("highlighted-series"),
                }
            )
        )

        # Settings that need their own reader
        if visualize.get_str("sort-by") in ("first", "last"):
            init_data["sort_by"] = visualize.get_str("sort-by")
        if visualize.has("negativeColor"):
            init_data["negative_color"] = NegativeColor.deserialize(
                visualize.get("negativeColor")
            )
        if visualize.get_dict("compare") is not None:
            init_data["compare"] = compare.get_bool("enabled", False)
            init_data["compare_difference_label"] = compare.get_bool(
                "differenceLabel", True
            )
        if visualize.has("overlays"):
            init_data["overlays"] = deserialize_overlays(
                visualize.get_entries("overlays")
            )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))

        # Settings the shared mixins and serializers read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(PlotHeight.deserialize(shared))
        init_data.update(ValueLabels.deserialize(shared, chart_type="column"))
        init_data.update(cls._deserialize_annotations(shared))

        return init_data
