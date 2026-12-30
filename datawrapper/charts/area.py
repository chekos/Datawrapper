from typing import Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import (
    DateFormat,
    GridDisplay,
    GridLabelAlign,
    GridLabelPosition,
    LineInterpolation,
    NumberFormat,
    PlotHeightMode,
)
from .models import (
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.mixins import StoredConnectorAnnotationsMixin
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .models.text_annotations import StoredConnectorTextAnnotation
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import (
    ColorCategory,
    PlotHeight,
)


class AreaChart(
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    StoredConnectorAnnotationsMixin,
    BaseChart,
):
    """An area chart: how a total, or the parts that make it up, change over time.

    Use it when the amount under the line matters, such as parts that add up to a
    total. To compare separate trends, use ``LineChart``. For a few dates, use
    ``StackedColumnChart``.

    Data: The first column is the x axis, usually dates, and every other column is
    an area.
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
                    "chart-type": "d3-area",
                    "title": "Population Growth Over Time",
                    "source_name": "Census Bureau",
                    "data": [
                        {"year": "2020", "Region A": 100, "Region B": 80},
                        {"year": "2021", "Region A": 120, "Region B": 90},
                        {"year": "2022", "Region A": 140, "Region B": 100},
                    ],
                    "stack_areas": True,
                    "area_opacity": 0.8,
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-area"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-area",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #: Where the numbers of the vertical axis go:
    #: outside the plot, inside it (above the grid lines), off (hidden) or auto
    #: (outside when there is room, inside on narrow screens)
    y_grid_labels: GridLabelPosition | str = Field(
        default="auto",
        alias="y-grid-labels",
        description="Where the numbers of the vertical axis go: outside the plot, inside it (above the grid lines), off (hidden) or auto (outside when there is room, inside on narrow screens)",
    )

    #: Which side the numbers of the vertical axis are on:
    #: left or right. The right suits charts where the latest values matter most
    y_grid_label_align: GridLabelAlign | str = Field(
        default="left",
        alias="y-grid-label-align",
        description="Which side the numbers of the vertical axis are on: left or right. The right suits charts where the latest values matter most",
    )

    #
    # Customize areas
    #

    #: The color of everything without a color of its own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of everything without a color of its own: a palette number or a color such as #c71e1d",
    )

    #: How solid the areas are, from 0 (invisible) to 1 (solid)
    area_opacity: float = Field(
        default=0.5,
        alias="area-opacity",
        description="How solid the areas are, from 0 (invisible) to 1 (solid)",
    )

    #: The interpolation method to use when drawing lines
    interpolation: LineInterpolation | str = Field(
        default="linear",
        description="The interpolation method to use when drawing lines",
    )

    #: The order of stacked areas, from the bottom:
    #: keep (as in the data), asc (smallest at the bottom) or desc (largest at the
    #: bottom)
    sort_areas: Literal["keep", "asc", "desc"] = Field(
        default="keep",
        alias="sort-areas",
        description="The order of stacked areas, from the bottom: keep (as in the data), asc (smallest at the bottom) or desc (largest at the bottom)",
    )

    #: Whether or not to stack areas
    stack_areas: bool = Field(
        default=True,
        alias="stack-areas",
        description="Whether or not to stack areas",
    )

    #: Whether to stretch the areas so they always add up to 100%, which shows
    #: shares instead of amounts
    stack_to_100: bool = Field(
        default=False,
        alias="stack-to-100",
        description="Whether to stretch the areas so they always add up to 100%, which shows shares instead of amounts",
    )

    #: Whether to draw lines between stacked areas. Set their color with
    #: area_separator_color
    area_separator_lines: bool = Field(
        default=False,
        alias="area-separator-lines",
        description="Whether to draw lines between stacked areas. Set their color with area_separator_color",
    )

    #: The color of the separator lines between areas
    area_separator_color: str | int = Field(
        default=0,
        alias="area-separator-color",
        description="The color of the separator lines between areas",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #
    # Labels
    #

    #: Whether or not to show the color key above the chart
    show_color_key: bool = Field(
        default=True,
        alias="show-color-key",
        description="Whether or not to show the color key above the chart",
    )

    #: Whether or not to stack the color legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether or not to stack the color legend",
    )

    #: Whether or not to reverse the order of the color legend
    reverse_color_legend: bool = Field(
        default=False,
        alias="reverse-color-legend",
        description="Whether or not to reverse the order of the color legend",
    )

    #
    # Tooltips
    #

    #: Whether to show a box with the values when a reader points at the chart
    show_tooltips: bool = Field(
        default=True,
        alias="show-tooltips",
        description="Whether to show a box with the values when a reader points at the chart",
    )

    #: The format of the horizontal axis value in tooltips. Use DateFormat for
    #: dates, NumberFormat for numbers or a custom format string. When not set,
    #: the format of the horizontal axis is used
    tooltip_x_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="tooltip-x-format",
        description="The format of the horizontal axis value in tooltips. Use DateFormat for dates, NumberFormat for numbers or a custom format string. When not set, the format of the horizontal axis is used",
    )

    #: The format of the number tooltip (use DateFormat or NumberFormat enum or custom format strings)
    tooltip_number_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="tooltip-number-format",
        description="The format of the number tooltip. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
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

    check_interpolation = choice_validator("interpolation", enum=LineInterpolation)
    check_plot_height_mode = choice_validator("plot_height_mode", enum=PlotHeightMode)
    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay, allow_bool=True)
    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_area_opacity = range_validator("area_opacity", minimum=0, maximum=1)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties
        visualize_data: JsonObject = {
            # Horizontal and vertical axis (from mixins)
            **self._serialize_grid_config(),
            **self._serialize_grid_format(),
            **self._serialize_custom_range(),
            **self._serialize_custom_ticks(),
            # Vertical axis (chart-specific)
            "y-grid-labels": self.y_grid_labels,
            "y-grid-label-align": self.y_grid_label_align,
            # Customize areas
            "area-opacity": self.area_opacity,
            "base-color": self.base_color,
            "interpolation": self.interpolation,
            "sort-areas": self.sort_areas,
            "stack-areas": self.stack_areas,
            "stack-to-100": self.stack_to_100,
            "area-separator-lines": self.area_separator_lines,
            "area-separator-color": self.area_separator_color,
            # Customize specific layers
            "color-category": ColorCategory.serialize(self.color_category),
            # Labels
            "show-color-key": self.show_color_key,
            # Datawrapper ignores this setting on an area chart (a live render looked
            # the same for every value), but it saves it, so we keep writing it.
            "categoryLabels": {"enabled": self.show_color_key, "position": "color-key"},
            "stack-color-legend": self.stack_color_legend,
            "reverse-color-legend": self.reverse_color_legend,
            # Tooltips
            "show-tooltips": self.show_tooltips,
            "tooltip-x-format": self.tooltip_x_format,
            "tooltip-number-format": self.tooltip_number_format,
            # Appearance
            **PlotHeight.serialize(
                self.plot_height_mode,
                self.plot_height_fixed,
                self.plot_height_ratio,
            ),
        }

        # Add the visualize data to the model
        visualize.update(visualize_data)

        # Add annotations from mixin
        visualize.update(
            self._serialize_annotations(
                text_annotation_class=StoredConnectorTextAnnotation
            )
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including area chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the AreaChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )

        # A color (text) or a palette index (a number)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")
        separator_color = visualize.get_str("area-separator-color")
        if separator_color is None:
            separator_color = visualize.get_int("area-separator-color")

        init_data.update(
            drop_none(
                {
                    # Vertical axis (chart-specific)
                    "y_grid_labels": visualize.get_str("y-grid-labels"),
                    "y_grid_label_align": visualize.get_str("y-grid-label-align"),
                    # Customize areas
                    "base_color": base_color,
                    "interpolation": visualize.get_str("interpolation"),
                    "sort_areas": visualize.get_str("sort-areas"),
                    "stack_areas": visualize.get_bool("stack-areas"),
                    "stack_to_100": visualize.get_bool("stack-to-100"),
                    "area_separator_lines": visualize.get_bool("area-separator-lines"),
                    "area_separator_color": separator_color,
                    # Labels
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "reverse_color_legend": visualize.get_bool("reverse-color-legend"),
                    # Tooltips
                    "show_tooltips": visualize.get_bool("show-tooltips"),
                    "tooltip_x_format": visualize.get_str("tooltip-x-format"),
                    "tooltip_number_format": visualize.get_str("tooltip-number-format"),
                }
            )
        )

        # The opacity may come as a number or as text. An opacity of 0 is a real
        # value, so only null or "" mean "not set" (and give the default, 0.5).
        if visualize.has("area-opacity"):
            opacity = visualize.get_number("area-opacity")
            if opacity is not None:
                init_data["area_opacity"] = float(opacity)
            else:
                # Text that is not a number (for example "high") is a wrong-kind
                # value, so it is ignored and the default applies.
                text = visualize.get_str("area-opacity")
                try:
                    init_data["area_opacity"] = float(text) if text is not None else 0.5
                except ValueError:
                    init_data["area_opacity"] = 0.5

        # Parse color-category using utility
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]

        # Settings the shared mixins and serializers read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(PlotHeight.deserialize(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared, text_annotation_class=StoredConnectorTextAnnotation
            )
        )

        return init_data
