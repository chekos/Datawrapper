from collections.abc import Sequence
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import (
    DateFormat,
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
    GridFormatMixin,
)
from .models.range_annotations import RangeAnnotation
from .models.settings import (
    InitData,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import TextAnnotation
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import (
    ColorCategory,
    PlotHeight,
    ValueLabels,
)


class GroupedColumnChart(
    AnnotationsMixin,
    ColorByColumnMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A grouped column chart: clusters of columns side by side.

    Use it to compare two or three series at each of a few dates or categories. When
    the series add up to a total, use ``StackedColumnChart``. For more series, use
    ``MultipleColumnChart``.

    Data: Each row is one color and each column after the first is one cluster. For
    one cluster per row instead, set ``transformations={"transpose": True}``.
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
                    "chart-type": "grouped-column-chart",
                    "title": "Gold medals at three Olympics",
                    "source_name": "Olympedia",
                    "data": [
                        {"Games": "1984", "USA": 83, "China": 15},
                        {"Games": "2004", "USA": 36, "China": 32},
                        {"Games": "2024", "USA": 40, "China": 40},
                    ],
                    "series_padding": 40,
                    "show_value_labels": "always",
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["grouped-column-chart"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="grouped-column-chart",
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

    #: The space between groups of columns, from 0 (touching) to 100 (as far apart
    #: as possible)
    series_padding: int = Field(
        default=30,
        alias="series-padding",
        description="The space between groups of columns, from 0 (touching) to 100 (as far apart as possible)",
    )

    #: Whether to draw the horizontal grid lines
    y_grid: bool = Field(
        default=True,
        description=(
            "Whether to draw the horizontal grid lines. Also accepts "
            '"on" and "off", as the other column charts do'
        ),
    )

    #: The vertical grid lines:
    #: off, tick marks or full lines
    x_grid: Literal["off", "ticks", "lines"] = Field(
        default="off",
        description=(
            "The vertical grid lines: off, tick marks or full lines. Also accepts "
            'True and "on" for lines and False for off, as the other column charts do'
        ),
    )

    #: Whether to show the color key. It appears only when there is more than one
    #: column of values. Older charts keep a dictionary of series colors here,
    #: which is saved as it was read
    color_key: bool | JsonObject = Field(
        default=True,
        alias="color-key",
        description="Whether to show the color key. It appears only when there is more than one column of values. Older charts keep a dictionary of series colors here, which is saved as it was read",
    )

    #: Which bar of each group to sort by when sort_values is on:
    #: first or last
    sort_by: str = Field(
        default="first",
        alias="sort-by",
        description="Which bar of each group to sort by when sort_values is on: first or last",
    )

    #: Whether to hide value labels that would run into each other (not written unless set)
    value_labels_prevent_overlap: bool | None = Field(
        default=None,
        alias="valueLabels.preventOverlap",
        description="Whether to hide value labels that would run into each other. Not saved unless set.",
    )

    #: Whether or not to sort the columns by their values
    sort_values: bool = Field(
        default=False,
        alias="sort-values",
        description="Whether or not to sort the columns by their values",
    )

    #: Whether to flip the order of the groups, so the last one comes first
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to flip the order of the groups, so the last one comes first",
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

    @field_validator("x_grid", mode="before")
    @classmethod
    def _accept_usual_x_grid(cls, value: object) -> object:
        """Turn the grid values other column charts accept into this chart's own.

        Args:
            value: What the caller gave for ``x_grid``.

        Returns:
            ``"lines"`` for ``True`` or ``"on"``, ``"off"`` for ``False``, and the
            text of a ``GridDisplay`` value; anything else is returned as it was,
            so the usual check can reject it.

        Examples:
            >>> GroupedColumnChart(title="t", x_grid=True).x_grid
            'lines'
            >>> GroupedColumnChart(title="t", x_grid="on").x_grid
            'lines'
            >>> GroupedColumnChart(title="t", x_grid=False).x_grid
            'off'
        """
        value = getattr(value, "value", value)
        if value is True or value == "on":
            return "lines"
        if value is False:
            return "off"
        return value

    @field_validator("y_grid", mode="before")
    @classmethod
    def _accept_usual_y_grid(cls, value: object) -> object:
        """Turn the grid values other column charts accept into ``True`` or ``False``.

        Args:
            value: What the caller gave for ``y_grid``.

        Returns:
            ``True`` for ``"on"``, ``"show"``, ``"lines"`` or ``"ticks"``, ``False``
            for ``"off"``, and anything else as it was, so the usual check can
            reject it.

        Examples:
            >>> GroupedColumnChart(title="t", y_grid="on").y_grid
            True
            >>> GroupedColumnChart(title="t", y_grid="off").y_grid
            False
        """
        value = getattr(value, "value", value)
        if value in ("on", "show", "lines", "ticks"):
            return True
        if value == "off":
            return False
        return value

    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_show_value_labels = choice_validator(
        "show_value_labels", enum=ValueLabelDisplay
    )
    check_value_labels_placement = choice_validator(
        "value_labels_placement", enum=ValueLabelPlacement
    )
    check_series_padding = range_validator("series_padding", minimum=0)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    @classmethod
    def _deserialize_grid_config(cls, visualize: JsonObject) -> InitData:
        """Read the grid lines Datawrapper draws for a grouped column chart.

        Datawrapper draws the horizontal grid from ``grid-lines`` and the
        vertical one from ``grid-lines-x``. It hides the horizontal grid only
        when ``grid-lines`` is false, so ``"show"`` (its own default), true and
        any other text all read as on.

        Args:
            visualize: The visualize section from API response

        Returns:
            Dictionary with the ``x_grid`` and ``y_grid`` that were found.

        Examples:
            >>> GroupedColumnChart._deserialize_grid_config(
            ...     {
            ...         "grid-lines-x": {"type": "lines", "enabled": True},
            ...         "grid-lines": False,
            ...     }
            ... )
            {'x_grid': 'lines', 'y_grid': False}
            >>> GroupedColumnChart._deserialize_grid_config(
            ...     {"grid-lines-x": {"type": "ticks", "enabled": False}}
            ... )
            {'x_grid': 'off'}
        """
        reader = SettingsReader(visualize)
        result: InitData = {}
        grid_lines_x = reader.get_dict("grid-lines-x")
        if grid_lines_x is not None:
            grid_x = SettingsReader(grid_lines_x)
            grid_type = grid_x.get_str("type", "")
            result["x_grid"] = (
                grid_type if bool(grid_x.get("enabled")) and grid_type else "off"
            )
        if reader.has("grid-lines"):
            result["y_grid"] = reader.get("grid-lines") is not False
        return result

    def _serialize_grid_config(self) -> JsonObject:
        """Write the grid lines the way Datawrapper stores them.

        The horizontal grid is ``grid-lines``: ``"show"`` (Datawrapper's own
        word for on) or false. The vertical grid is ``grid-lines-x``, with the
        kind of line kept as ``"ticks"`` while it is off.

        Returns:
            Dictionary with ``grid-lines`` and ``grid-lines-x``.

        Examples:
            >>> GroupedColumnChart(title="t")._serialize_grid_config()
            {'grid-lines': 'show', 'grid-lines-x': {'type': 'ticks', 'enabled': False}}
            >>> GroupedColumnChart(
            ...     title="t", y_grid=False, x_grid="lines"
            ... )._serialize_grid_config()
            {'grid-lines': False, 'grid-lines-x': {'type': 'lines', 'enabled': True}}
        """
        enabled = self.x_grid != "off"
        return {
            "grid-lines": "show" if self.y_grid else False,
            "grid-lines-x": {
                "type": self.x_grid if enabled else "ticks",
                "enabled": enabled,
            },
        }

    def _serialize_custom_range(self) -> JsonObject:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom range config from the mixin
        result = super()._serialize_custom_range()

        # Rename custom-range-y to custom-range for GroupedColumnChart
        if "custom-range-y" in result:
            result["custom-range"] = result.pop("custom-range-y")

        return result

    @classmethod
    def _deserialize_custom_range(cls, visualize: JsonObject) -> InitData:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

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
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom ticks config from the mixin
        result = super()._serialize_custom_ticks()

        # Rename custom-ticks-y to custom-ticks for GroupedColumnChart
        if "custom-ticks-y" in result:
            result["custom-ticks"] = result.pop("custom-ticks-y")

        return result

    @classmethod
    def _deserialize_custom_ticks(cls, visualize: JsonObject) -> InitData:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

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
                "series-padding": self.series_padding,
                "color-key": self.color_key,
                "sort-by": self.sort_by,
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
                "rotate-labels": self.rotate_labels,
                "xGridAlignment": self.x_grid_alignment,
                **ValueLabels.serialize(
                    show=self.show_value_labels,
                    format_str=self.value_labels_format,
                    placement=self.value_labels_placement,
                    chart_type="column",
                    clear_format="value_labels_format" in self.model_fields_set,
                ),
            }
        )
        # The overlap setting lives inside the value labels block written above,
        # and is saved only when set because some published charts lack it.
        if self.value_labels_prevent_overlap is not None:
            writable_section(visualize, "valueLabels")["preventOverlap"] = (
                self.value_labels_prevent_overlap
            )

        visualize.update(
            self._serialize_annotations(
                range_annotation_class=RangeAnnotation,
            )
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
            Dictionary that can be used to initialize the GroupedColumnChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        y_axis_labels = visualize.get_dict("yAxisLabels")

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

        # A plain on/off, or the dictionary of series colors older charts keep
        color_key = visualize.get_bool("color-key")
        if color_key is None:
            color_key = visualize.get_dict("color-key")

        init_data.update(
            drop_none(
                {
                    "y_grid_labels": y_grid_labels,
                    "y_grid_label_align": y_grid_label_align,
                    # Appearance
                    "base_color": base_color,
                    "series_padding": visualize.get_int("series-padding"),
                    "color_key": color_key,
                    "sort_by": visualize.get_str("sort-by"),
                    # The overlap setting lives inside the value labels block
                    "value_labels_prevent_overlap": visualize.section(
                        "valueLabels"
                    ).get_bool("preventOverlap"),
                    # Labels
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "sort_values": visualize.get_bool("sort-values"),
                    "rotate_labels": visualize.get_str("rotate-labels"),
                    "x_grid_alignment": visualize.get_str("xGridAlignment"),
                }
            )
        )

        # Settings that need their own reader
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
                range_annotation_class=RangeAnnotation,
            )
        )

        return init_data
