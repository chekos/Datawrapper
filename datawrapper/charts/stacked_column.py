"""Stacked column chart implementation for Datawrapper API."""

from collections.abc import Sequence
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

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
from .models.range_annotations import RangeAnnotation
from .models.settings import (
    InitData,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import TextAnnotation
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import (
    ColorCategory,
    NegativeColor,
    PlotHeight,
    ValueLabels,
)


class StackedColumnChart(
    AnnotationsMixin,
    ColorByColumnMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A stacked column chart: how a total and its parts change, as vertical columns.

    Use it for parts of a total over a few dates. For many dates, use ``AreaChart``.
    For items with long names, use ``StackedBarChart``. To compare the parts
    themselves, use ``GroupedColumnChart``.

    Data: One row per layer, not per column. The first column holds the names of the
    layers, and every other column is one column of the chart, named by its header.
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
                    "chart-type": "stacked-column-chart",
                    "title": "Energy by Source",
                    "source_name": "Energy Agency",
                    "data": [
                        {"Year": "2020", "Coal": 40, "Gas": 35, "Wind": 25},
                        {"Year": "2021", "Coal": 35, "Gas": 35, "Wind": 30},
                        {"Year": "2022", "Coal": 30, "Gas": 33, "Wind": 37},
                    ],
                    "totals_labels": True,
                    "show_value_labels": "always",
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["stacked-column-chart"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="stacked-column-chart",
        alias="chart-type",
        description="The type of datawrapper chart to create",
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

    #: Which column of values to sort by when sort_values is on:
    #: first or last
    sort_by: Literal["first", "last"] = Field(
        default="first",
        alias="sort-by",
        description="Which column of values to sort by when sort_values is on: first or last",
    )

    #: Whether to write the total above each stack. It does nothing if some
    #: columns mix positive and negative numbers
    totals_labels: bool = Field(
        default=False,
        alias="totalsLabels",
        description="Whether to write the total above each stack. It does nothing if some columns mix positive and negative numbers",
    )

    #: Whether or not to stretch every stack to 100 percent
    normalize: bool = Field(
        default=False,
        description="Whether or not to stretch every stack to 100 percent",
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

    #: Whether or not to show the category names on the chart ("direct" labels)
    show_category_labels: bool = Field(
        default=True,
        alias="show-category-labels",
        description="Whether or not to show the names of the colored layers",
    )

    #: Where the layer names sit ("direct" puts them on the chart)
    category_labels_position: str = Field(
        default="direct",
        alias="category-labels-position",
        description="Where the layer names sit. 'direct' puts them next to the layers.",
    )

    #: The share of the chart's width kept free for direct labels, as a
    #: percentage. Datawrapper lists 10 to 50 as the limits. Used when
    #: category_labels_position is direct
    label_space: int | float | str = Field(
        default=30,
        alias="label-space",
        description="The share of the chart's width kept free for direct labels, as a percentage. Datawrapper lists 10 to 50 as the limits. Used when category_labels_position is direct",
    )

    #: Whether or not to reverse the order of the color legend
    reverse_color_legend: bool = Field(
        default=False,
        alias="reverse-color-legend",
        description="Whether or not to reverse the order of the color legend",
    )

    #: Whether or not to stack the color legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether or not to stack the color legend",
    )

    #: Whether to draw pale bands that connect each layer to the same layer in the next column (not written unless set)
    connect_bars: bool = Field(
        default=False,
        alias="connect-bars",
        description="Whether to draw pale bands that connect each layer to the same layer in the next column. Not saved unless set.",
    )

    #: Whether to write the layer names beside the last column in the color of their layer (not written unless set)
    label_colors: bool = Field(
        default=False,
        alias="label-colors",
        description="Whether to write the layer names beside the last column in the color of their layer. Not saved unless set.",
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

    #: Whether or not to hide value labels that would overlap each other
    value_labels_prevent_overlap: bool = Field(
        default=True,
        alias="value-labels-prevent-overlap",
        description="Whether or not to hide value labels that would overlap each other",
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

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[TextAnnotation | JsonObject]
    ) -> list[TextAnnotation]:
        """Turn dictionaries into ``TextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``TextAnnotation``.

        Returns:
            The annotations, all as ``TextAnnotation`` objects.
        """
        return [
            TextAnnotation.model_validate(item) if isinstance(item, dict) else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[RangeAnnotation | JsonObject]
    ) -> list[RangeAnnotation]:
        """Turn dictionaries into ``RangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``RangeAnnotation``.

        Returns:
            The annotations, all as ``RangeAnnotation`` objects.
        """
        return [
            RangeAnnotation.model_validate(item) if isinstance(item, dict) else item
            for item in v or []
        ]

    check_plot_height_mode = choice_validator("plot_height_mode", enum=PlotHeightMode)
    check_x_grid = choice_validator("x_grid", enum=GridDisplay, allow_bool=True)
    check_y_grid = choice_validator(
        "y_grid", enum=GridDisplay, extra=("show",), allow_bool=True
    )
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
        """Override to handle StackedColumnChart-specific grid fields.

        StackedColumnChart uses different API fields than other charts:
        - x_grid: Parsed from 'grid-lines-x' dict (not 'x-grid' string): the
          dict's type ("ticks" or "lines") when enabled, otherwise "off"
        - y_grid: Parsed from 'grid-lines' (not 'y-grid' string). Datawrapper
          hides the grid only when the value is false. True, False and "show"
          (its own default) are kept as they are; any other text draws the
          grid, so it reads as True.

        Args:
            visualize: The visualize section from API response

        Returns:
            Dictionary with the ``x_grid`` and ``y_grid`` that were found.

        Examples:
            >>> StackedColumnChart._deserialize_grid_config(
            ...     {
            ...         "grid-lines-x": {"type": "ticks", "enabled": True},
            ...         "grid-lines": "show",
            ...     }
            ... )
            {'x_grid': 'ticks', 'y_grid': 'show'}
            >>> StackedColumnChart._deserialize_grid_config(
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
            grid_lines = reader.get("grid-lines")
            if isinstance(grid_lines, bool) or grid_lines == "show":
                result["y_grid"] = grid_lines
            elif grid_lines is not None:
                result["y_grid"] = True

        return result

    def _serialize_grid_config(self) -> JsonObject:
        """Write the two grid settings Datawrapper reads for this chart.

        Datawrapper draws the y grid from a ``grid-lines`` true or false value and
        the x grid from a ``grid-lines-x`` dictionary (``type`` and ``enabled``).
        The older ``x-grid`` and ``y-grid`` text settings are not written.

        Returns:
            The serialized data as a dictionary.
        """
        # The mixin's x-grid and y-grid are not written: this chart draws its
        # grids from grid-lines and grid-lines-x only
        result: JsonObject = {}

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
                "type": x_grid if enabled else "ticks",
                "enabled": enabled,
            }

        # The y grid is drawn from grid-lines. True, False and the text "show"
        # are written as they are. "on" (this library's default) is written as
        # "show", which is what Datawrapper saves for a new chart; "off" is false.
        if self.y_grid is not None:
            y_grid = getattr(self.y_grid, "value", self.y_grid)
            if isinstance(y_grid, str) and y_grid.lower() == "on":
                y_grid = "show"
            elif isinstance(y_grid, str) and y_grid.lower() in ("lines", "ticks"):
                y_grid = True
            elif isinstance(y_grid, str) and y_grid.lower() == "off":
                y_grid = False
            result["grid-lines"] = y_grid

        return result

    def _serialize_custom_range(self) -> JsonObject:
        """Override to handle StackedColumnChart-specific field naming.

        StackedColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom range config from the mixin
        result = super()._serialize_custom_range()

        # Rename custom-range-y to custom-range for StackedColumnChart
        if "custom-range-y" in result:
            result["custom-range"] = result.pop("custom-range-y")

        return result

    @classmethod
    def _deserialize_custom_range(cls, visualize: JsonObject) -> InitData:
        """Override to handle StackedColumnChart-specific field naming.

        StackedColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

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
        """Override to handle StackedColumnChart-specific field naming.

        StackedColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom ticks config from the mixin
        result = super()._serialize_custom_ticks()

        # Rename custom-ticks-y to custom-ticks for StackedColumnChart
        if "custom-ticks-y" in result:
            result["custom-ticks"] = result.pop("custom-ticks-y")

        return result

    @classmethod
    def _deserialize_custom_ticks(cls, visualize: JsonObject) -> InitData:
        """Override to handle StackedColumnChart-specific field naming.

        StackedColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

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

    def _serialize_value_labels(self) -> JsonObject:
        """Write the value label settings, with the overlap switch inside.

        Returns:
            The ``valueLabels`` setting and the few top-level keys that go with it.
        """
        result = ValueLabels.serialize(
            show=self.show_value_labels,
            format_str=self.value_labels_format,
            placement=self.value_labels_placement,
            chart_type="column",
            clear_format="value_labels_format" in self.model_fields_set,
        )
        labels = writable_section(result, "valueLabels")
        labels["preventOverlap"] = self.value_labels_prevent_overlap
        # Datawrapper saves "no format" as null, not as empty text
        if labels.get("format") == "":
            labels["format"] = None
        return result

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
                "reverse-color-legend": self.reverse_color_legend,
                "totalsLabels": self.totals_labels,
                "normalize": self.normalize,
                "label-space": self.label_space,
                "category": self.category_labels_position,
                "categoryLabels": {
                    "enabled": self.show_category_labels,
                    "position": self.category_labels_position,
                },
                "reverse-order": self.reverse_order,
                "sort-values": self.sort_values,
                "sort-by": self.sort_by,
                "rotate-labels": self.rotate_labels,
                "xGridAlignment": self.x_grid_alignment,
                **self._serialize_value_labels(),
                # Annotations
                "highlighted-series": list[JsonValue](self.highlighted_series),
            }
        )
        visualize.update(self._serialize_annotations())

        # Saved only when used, so other charts are saved as before
        self._write_when_used(
            visualize, "connect-bars", "connect_bars", self.connect_bars
        )
        self._write_when_used(
            visualize, "label-colors", "label_colors", self.label_colors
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
            Dictionary that can be used to initialize the StackedColumnChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        y_axis_labels = visualize.get_dict("yAxisLabels")

        category_labels = visualize.section("categoryLabels")

        # The label room is a number, or a number saved as text
        label_space = visualize.get_number("label-space")
        if label_space is None:
            label_space = visualize.get_str("label-space")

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
                    "y_grid_labels": y_grid_labels,
                    "y_grid_label_align": y_grid_label_align,
                    # Appearance
                    "base_color": base_color,
                    "bar_padding": visualize.get_int("bar-padding"),
                    # Labels
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "reverse_color_legend": visualize.get_bool("reverse-color-legend"),
                    "connect_bars": visualize.get_bool("connect-bars"),
                    "label_colors": visualize.get_bool("label-colors"),
                    "totals_labels": visualize.get_bool("totalsLabels"),
                    "normalize": visualize.get_bool("normalize"),
                    "value_labels_prevent_overlap": visualize.section(
                        "valueLabels"
                    ).get_bool("preventOverlap"),
                    "label_space": label_space,
                    "show_category_labels": category_labels.get_bool("enabled"),
                    "category_labels_position": category_labels.get_str("position"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "sort_values": visualize.get_bool("sort-values"),
                    "sort_by": visualize.get_str("sort-by"),
                    "rotate_labels": visualize.get_str("rotate-labels"),
                    "x_grid_alignment": visualize.get_str("xGridAlignment"),
                    # Annotations
                    "highlighted_series": visualize.get_list("highlighted-series"),
                }
            )
        )

        # Settings that need their own reader
        if visualize.has("negativeColor"):
            init_data["negative_color"] = NegativeColor.deserialize(
                visualize.get("negativeColor")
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
        init_data.update(
            cls._deserialize_annotations(
                shared,
            )
        )

        return init_data
