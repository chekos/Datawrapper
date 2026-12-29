from typing import Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat
from .models import CategoryLabelsOrderMixin, ColorByColumnMixin
from .models.colors import ColorValue, read_color
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .serializers import ColorCategory


class MultiplePieChart(CategoryLabelsOrderMixin, ColorByColumnMixin, BaseChart):
    """A multiple pie chart: how several wholes divide into the same parts, one small pie each.

    Use it to compare a few places or groups with about five parts or fewer. For
    more parts, or to compare close values, use ``StackedBarChart``.

    Data: One row per slice. The first column holds the names of the slices, and
    every number column after it is one pie, named by its header.

    The first column holds the slice names (such as "Married" and "Single"). Every
    number column after it draws its own pie, so the pies can be compared side by
    side (such as Germany and Berlin).

    Examples:
        >>> chart = MultiplePieChart(title="Marital status")
        >>> chart.chart_type
        'd3-multiple-pies'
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
                    "chart-type": "d3-multiple-pies",
                    "title": "How people travel to work",
                    "source_name": "Example data",
                    "show_percent": True,
                    "data": [
                        {"Mode": "Car", "Town": 55, "City": 30},
                        {"Mode": "Bus", "Town": 25, "City": 30},
                        {"Mode": "Bike", "Town": 20, "City": 40},
                    ],
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-multiple-pies"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-multiple-pies",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Slices
    #

    #: How the slices are ordered inside each pie
    slice_order: Literal["descending", "ascending", "original"] = Field(
        default="descending",
        alias="slice_order",
        description="How the slices are ordered inside each pie: largest first (descending), smallest first (ascending) or as in the data (original)",
    )

    #: Whether to show each slice as a percentage of the whole instead of its own
    #: number. Only matters when the labels show values
    show_percent: bool = Field(
        default=False,
        description="Whether to show each slice as a percentage of the whole instead of its own number. Only matters when the labels show values",
    )

    #: How many slices to keep before the rest are joined in one group
    group_num_slices: int = Field(
        default=5,
        description="How many slices each pie keeps before the smaller ones are joined into one group",
    )

    #: The label of the joined group of small slices (Datawrapper writes "Other" in the language of the chart when it is blank)
    group_text: str | None = Field(
        default=None,
        description="The label of the group of joined small slices. Blank lets Datawrapper pick the word for the chart's language.",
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

    #: The angle in radians the slices are turned by (not written unless set)
    rotation_angle: int | float | None = Field(
        default=None,
        description="How far the slices are turned around the pie. Not saved unless set.",
    )

    #
    # Labels
    #

    #: The format of the value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The format of the value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to put labels on the slices
    inside_labels: bool = Field(
        default=True,
        description="Whether to put the labels inside the slices",
    )

    #: Whether to put labels outside the pie (not written unless set)
    outside_labels: bool | None = Field(
        default=None,
        description="Whether to put the labels outside the pie. Not saved unless set.",
    )

    #: Whether the outside labels sit at the edge of the pie (not written unless set)
    outside_labels_edge: bool | None = Field(
        default=None,
        description="Whether the outside labels sit at the edge of the pie. Not saved unless set.",
    )

    #: Whether the outside labels take the color of their slice (not written unless set)
    outside_labels_color: bool | None = Field(
        default=None,
        description="Whether the outside labels take the color of their slice. Not saved unless set.",
    )

    #: Whether to show the slice names in the labels (not written unless set)
    label_text_slices: bool | None = Field(
        default=None,
        description="Whether the labels show the slice names. Not saved unless set.",
    )

    #: Whether to show the slice values in the labels (not written unless set)
    label_values_slices: bool | None = Field(
        default=None,
        description="Whether the labels show the slice values. Not saved unless set.",
    )

    #
    # Size
    #

    #: The size of the pies when the labels are inside, as a percent of the space
    pie_size: int = Field(
        default=75,
        description="The size of each pie when the labels are inside, as a percent of the space it has",
    )

    #: The size of the pies when the labels are outside (not written unless set)
    outside_pie_size: int | None = Field(
        default=None,
        description="The size of each pie when the labels are outside. Not saved unless set.",
    )

    #: The narrowest a pie's column in the grid may be, in pixels
    min_col_grid_width: int = Field(
        default=120,
        description="The narrowest a pie's column in the grid may be, in pixels",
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

    #: A mapping of slice names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of slice names to colors (hex text or palette number)",
    )

    #: A list of slices to leave out of the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of slices to leave out of the color key",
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

    #: Whether to stack the color key
    stack_color_key: bool = Field(
        default=False,
        description="Whether to stack the color key",
    )

    #: Whether the color key shows values (not written unless set)
    color_key_label_values: bool | None = Field(
        default=None,
        description="Whether the color key shows the values. Not saved unless set.",
    )

    #
    # Group label above each pie
    #

    #: Whether each pie has a label showing a total or one row's value
    group_value_label_enabled: bool = Field(
        default=False,
        description="Whether each pie has a label showing a total or the value of one row",
    )

    #: What the group value label shows
    group_value_label_type: Literal["total", "single"] = Field(
        default="total",
        description="What the group value label shows: the total of the pie, or the value of one row",
    )

    #: The text beside the total in the group value label
    group_value_label_total_text: str | None = Field(
        default=None,
        description="The text beside the total in the group value label",
    )

    #: The row that the group value label shows when it shows a single row
    group_value_label_row: int | None = Field(
        default=None,
        description="The row (counting from 0) the group value label shows when it shows a single row",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Raises:
            ValueError: If the input is not valid.

        Examples:
            >>> model = MultiplePieChart(title="t", show_percent=True).serialize_model()
            >>> model["metadata"]["visualize"]["show_percent"]
            True
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        color_key: JsonObject = {
            "enabled": self.show_color_key,
            "position": self.color_key_position,
            "stack": self.stack_color_key,
        }
        if self.color_key_label_values is not None:
            color_key["label_values"] = self.color_key_label_values

        pie_size: JsonObject = {"inside_labels": self.pie_size}
        if self.outside_pie_size is not None:
            pie_size["outside_labels"] = self.outside_pie_size

        group_value_label: JsonObject = {
            "enabled": self.group_value_label_enabled,
            "type": self.group_value_label_type,
            "total_text": self.group_value_label_total_text,
            "single_selected_row": self.group_value_label_row,
        }

        visualize.update(
            {
                # Slices
                "slice_order": self.slice_order,
                "show_percent": self.show_percent,
                "group": {
                    "num_slices": self.group_num_slices,
                    "text": self.group_text,
                    **(
                        {"color": self.group_color}
                        if self.group_color is not None
                        else {}
                    ),
                },
                # Labels
                "value-label-format": self.value_label_format,
                "inside_labels": {"enabled": self.inside_labels},
                # Size
                "pie_size": pie_size,
                "small_multiples": {
                    "min_col_grid_width": self.min_col_grid_width,
                    "group_value_label": group_value_label,
                },
                # Color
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
                "color_key": color_key,
            }
        )

        # Saved only when set: Datawrapper's own definition of a new multiple pie
        # chart does not list these, and published charts differ on them.
        outside_labels: JsonObject = {
            key: value
            for key, value in (
                ("enabled", self.outside_labels),
                ("edge", self.outside_labels_edge),
                ("color", self.outside_labels_color),
            )
            if value is not None
        }
        if outside_labels:
            visualize["outside_labels"] = outside_labels
        if self.label_text_slices is not None:
            visualize["label_text_slices"] = self.label_text_slices
        if self.label_values_slices is not None:
            visualize["label_values_slices"] = self.label_values_slices
        if self.rotation_angle is not None:
            visualize["rotation_angle"] = self.rotation_angle

        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response including multiple pie settings.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the MultiplePieChart model
        """
        init_data = super().deserialize_model(api_response)

        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        group = visualize.section("group")
        pie_size = visualize.section("pie_size")
        color_key = visualize.section("color_key")
        outside = visualize.section("outside_labels")
        small_multiples = visualize.section("small_multiples")
        group_value_label = small_multiples.section("group_value_label")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    # Slices
                    "slice_order": visualize.get_str("slice_order"),
                    "show_percent": visualize.get_bool("show_percent"),
                    "group_num_slices": group.get_int("num_slices"),
                    "group_text": group.get_str("text"),
                    "group_color": read_color(group, "color"),
                    "rotation_angle": visualize.get_number("rotation_angle"),
                    # Labels
                    "value_label_format": visualize.get_str("value-label-format"),
                    "inside_labels": visualize.section("inside_labels").get_bool(
                        "enabled"
                    ),
                    "outside_labels": outside.get_bool("enabled"),
                    "outside_labels_edge": outside.get_bool("edge"),
                    "outside_labels_color": outside.get_bool("color"),
                    "label_text_slices": visualize.get_bool("label_text_slices"),
                    "label_values_slices": visualize.get_bool("label_values_slices"),
                    # Size
                    "pie_size": pie_size.get_int("inside_labels"),
                    "outside_pie_size": pie_size.get_int("outside_labels"),
                    "min_col_grid_width": small_multiples.get_int("min_col_grid_width"),
                    # Color
                    "base_color": base_color,
                    # Color key
                    "show_color_key": color_key.get_bool("enabled"),
                    "color_key_position": color_key.get_str("position"),
                    "stack_color_key": color_key.get_bool("stack"),
                    "color_key_label_values": color_key.get_bool("label_values"),
                    # Group label above each pie
                    "group_value_label_enabled": group_value_label.get_bool("enabled"),
                    "group_value_label_type": group_value_label.get_str("type"),
                    "group_value_label_total_text": group_value_label.get_str(
                        "total_text"
                    ),
                    "group_value_label_row": group_value_label.get_int(
                        "single_selected_row"
                    ),
                }
            )
        )

        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        init_data.update(cls._deserialize_color_by_column(visualize.as_dict()))

        return init_data
