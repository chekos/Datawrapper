from typing import Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat
from .models import ColorByColumnMixin
from .models.colors import ColorValue, read_color
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .serializers import ColorCategory


class PieChart(ColorByColumnMixin, BaseChart):
    """A pie chart: how one whole divides into parts, as slices of a circle.

    Use it for a few parts of a single total. For more than about five parts, or to
    compare close values, use ``BarChart``. For a total in the middle, use
    ``DonutChart``. For several wholes, use ``MultiplePieChart`` or
    ``StackedBarChart``.

    Data: One row per slice. The first column holds the names and the first number
    column the sizes. ``slices_column`` names another. Only one number column is
    drawn.

    The first column holds the names of the slices and a number column sets the
    size of each one. A pie shows one number column only. To show several, use a
    multiple pies chart. Datawrapper's pie chart has no annotations.

    Examples:
        >>> chart = PieChart(title="Share of the vote")
        >>> chart.chart_type
        'd3-pies'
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
                    "chart-type": "d3-pies",
                    "title": "Web browser market share",
                    "source_name": "Example data",
                    "show_percent": True,
                    "data": [
                        {"Browser": "Chrome", "Share": 64},
                        {"Browser": "Safari", "Share": 18},
                        {"Browser": "Firefox", "Share": 5},
                    ],
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-pies"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-pies",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Data
    #

    #: The column with the numbers that set the size of the slices
    slices_column: str | None = Field(
        default=None,
        description=(
            "The column with the numbers that set the size of the slices. "
            "When not set, Datawrapper uses the first column of numbers."
        ),
    )

    #
    # Slices
    #

    #: The color of all slices (palette index or hex string), unless a slice has its own
    base_color: str | int | None = Field(
        default=None,
        alias="base-color",
        description=(
            "The color of all slices (palette index or hex string), unless a slice "
            "has its own color. Not saved unless set, so the theme's color applies."
        ),
    )

    #: The order of the slices
    slice_order: Literal["descending", "ascending", "original"] = Field(
        default="descending",
        description=(
            "The order of the slices: largest first (descending), smallest first "
            "(ascending), or as they are in the data (original)"
        ),
    )

    #: How much of the available space the pie takes up when it has inside labels, in percent
    inside_labels_size: int = Field(
        default=75,
        description=(
            "How much of the available space the pie takes up when the labels are "
            "inside the slices, in percent"
        ),
    )

    #: How much of the available space the pie takes up when it has outside labels, in percent
    outside_labels_size: int = Field(
        default=50,
        description=(
            "How much of the available space the pie takes up when the labels are "
            "outside the pie, in percent"
        ),
    )

    #: A mapping of slice names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of slice names to colors (hex text or a palette number)",
    )

    #: Dictionary mapping slice names to their display labels in the color key
    category_labels: dict[str, str] = Field(
        default_factory=dict,
        alias="category-labels",
        description="Dictionary mapping slice names to their display labels in the color key",
    )

    #: List defining the order in which slices appear in the color key
    category_order: list[str] = Field(
        default_factory=list,
        alias="category-order",
        description="List defining the order in which slices appear in the color key",
    )

    #: A list of slices to leave out of the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of slices to leave out of the color key",
    )

    #
    # Labels
    #

    #: The format of the numbers on the slices (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The format of the numbers on the slices. Use NumberFormat for common formats or provide custom format strings.",
    )

    #: Whether to show each slice as a percentage of the whole instead of its own
    #: number. Only matters when the labels show values
    show_percent: bool = Field(
        default=False,
        description="Whether to show each slice as a percentage of the whole instead of its own number. Only matters when the labels show values",
    )

    #: Whether to show labels inside the slices
    show_inside_labels: bool = Field(
        default=True,
        description="Whether to show labels inside the slices",
    )

    #: Whether to show the slice names in the inside labels
    label_text_slices: bool = Field(
        default=True,
        description="Whether to show the slice names in the inside labels",
    )

    #: Whether to show the numbers in the inside labels
    label_values_slices: bool = Field(
        default=True,
        description="Whether to show the numbers in the inside labels",
    )

    #: Whether to show labels outside the pie
    show_outside_labels: bool = Field(
        default=False,
        description="Whether to show labels outside the pie",
    )

    #: Whether the outside labels take the color of their slice
    outside_labels_color: bool = Field(
        default=False,
        description="Whether the outside labels take the color of their slice",
    )

    #: Whether to place the outside labels at the edge of the chart
    outside_labels_edge: bool = Field(
        default=False,
        description="Whether to place the outside labels at the edge of the chart",
    )

    #
    # Color key
    #

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=True,
        description="Whether to show the color key",
    )

    #: Where the color key sits
    color_key_position: Literal["top", "bottom", "left", "right"] = Field(
        default="top",
        description="Where the color key sits: top, bottom, left or right",
    )

    #: Whether to list the names in the color key below each other
    stack_color_key: bool = Field(
        default=False,
        description="Whether to list the names in the color key below each other",
    )

    #: Whether to add the value of each slice to the color key
    color_key_values: bool = Field(
        default=False,
        description="Whether to add the value of each slice to the color key",
    )

    #
    # Grouping
    #

    #: How many slices to show before the rest are grouped into one
    group_num_slices: int = Field(
        default=5,
        description="How many slices to show before the rest are grouped into one",
    )

    #: The name of the slice that holds the grouped slices
    group_text: str | None = Field(
        default=None,
        description=(
            "The name of the slice that holds the grouped slices. When not set, "
            "Datawrapper uses its own word for it, in the chart's language."
        ),
    )

    #: The color of the slice that holds the grouped slices (not written unless set)
    group_color: ColorValue | None = Field(
        default=None,
        description=(
            "The color of the slice that holds the grouped slices, as a hex "
            "color or a palette number. "
            "Drawn only when the colors come from a color map "
            "(color_category with color_by_column on). Not saved unless set."
        ),
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Raises:
            ValueError: If the input is not valid.

        Examples:
            >>> model = PieChart(title="Votes", show_percent=True).serialize_model()
            >>> model["metadata"]["visualize"]["show_percent"]
            True
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        visualize.update(
            {
                "slice_order": self.slice_order,
                "value-label-format": self.value_label_format,
                "show_percent": self.show_percent,
                "label_text_slices": self.label_text_slices,
                "label_values_slices": self.label_values_slices,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key,
                ),
            }
        )
        # Saved only when set: some published pies lack these. Datawrapper's own
        # loader turns on color-by-column for a chart that has a color map and no
        # flag, so leaving the flag out is safe.
        if self.base_color is not None:
            visualize["base-color"] = self.base_color
        if self.color_by_column is not None:
            visualize["color-by-column"] = self.color_by_column

        # The nested settings are written into what is already there, so entries
        # the library does not model survive.
        writable_section(visualize, "pie_size").update(
            {
                "inside_labels": self.inside_labels_size,
                "outside_labels": self.outside_labels_size,
            }
        )
        writable_section(visualize, "inside_labels")["enabled"] = (
            self.show_inside_labels
        )
        writable_section(visualize, "outside_labels").update(
            {
                "enabled": self.show_outside_labels,
                "color": self.outside_labels_color,
                "edge": self.outside_labels_edge,
            }
        )
        writable_section(visualize, "color_key").update(
            {
                "enabled": self.show_color_key,
                "position": self.color_key_position,
                "stack": self.stack_color_key,
                "label_values": self.color_key_values,
            }
        )
        group = writable_section(visualize, "group")
        group.update({"num_slices": self.group_num_slices, "text": self.group_text})
        if self.group_color is not None:
            group["color"] = self.group_color

        # The column that sets the slice sizes (Datawrapper's other entries are kept)
        axes_config: JsonObject = {}
        if self.slices_column is not None:
            axes_config["slices"] = self.slices_column
        self._merge_axes(model, axes_config, modelled=("slices",))

        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including pie chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the PieChart model

        Examples:
            >>> data = PieChart.deserialize_model(
            ...     {"metadata": {"visualize": {"show_percent": True}}}
            ... )
            >>> data["show_percent"]
            True
        """
        init_data = super().deserialize_model(api_response)

        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")
        pie_size = visualize.section("pie_size")
        inside = visualize.section("inside_labels")
        outside = visualize.section("outside_labels")
        color_key = visualize.section("color_key")
        group = visualize.section("group")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    "slices_column": axes.get_str("slices"),
                    "base_color": base_color,
                    "slice_order": visualize.get_str("slice_order"),
                    "inside_labels_size": pie_size.get_int("inside_labels"),
                    "outside_labels_size": pie_size.get_int("outside_labels"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "show_percent": visualize.get_bool("show_percent"),
                    "show_inside_labels": inside.get_bool("enabled"),
                    "label_text_slices": visualize.get_bool("label_text_slices"),
                    "label_values_slices": visualize.get_bool("label_values_slices"),
                    "show_outside_labels": outside.get_bool("enabled"),
                    "outside_labels_color": outside.get_bool("color"),
                    "outside_labels_edge": outside.get_bool("edge"),
                    "show_color_key": color_key.get_bool("enabled"),
                    "color_key_position": color_key.get_str("position"),
                    "stack_color_key": color_key.get_bool("stack"),
                    "color_key_values": color_key.get_bool("label_values"),
                    "group_num_slices": group.get_int("num_slices"),
                    "group_text": group.get_str("text"),
                    "group_color": read_color(group, "color"),
                }
            )
        )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        init_data.update(cls._deserialize_color_by_column(visualize.as_dict()))

        return init_data
