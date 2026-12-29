from typing import ClassVar, Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat
from .models import CategoryLabelsOrderMixin, ColorByColumnMixin
from .models.colors import ColorValue, read_color
from .models.settings import (
    InitData,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .serializers import ColorCategory


class MultipleDonutChart(
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    BaseChart,
):
    """A multiple donut chart: how several wholes divide into the same parts, one donut each.

    Use it like ``MultiplePieChart``, when a number or note belongs in the middle of
    each ring. For more than about five parts, use ``StackedBarChart``.

    Data: One row per slice. The first column holds the names of the slices, and
    every number column after it is one donut, named by its header.

    A multiple donut chart draws one donut for each numeric column of the data. The
    rows are the slices, so each donut shows how one column splits into its parts.
    Datawrapper keeps most of its settings in small groups (the color key, the
    center label, the slice group). This class gives each setting its own field
    and writes them back into those groups.

    Examples:
        >>> chart = MultipleDonutChart(title="Wealth shares", donut_hole_size=40)
        >>> chart.donut_hole_size
        40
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
                    "chart-type": "d3-multiple-donuts",
                    "title": "Who owns the wealth?",
                    "source_name": "World Inequality Database",
                    "data": [
                        {"Group": "Bottom 50%", "France": 5, "Germany": 3},
                        {"Group": "Next 40%", "France": 35, "Germany": 29},
                        {"Group": "Top 10%", "France": 60, "Germany": 68},
                    ],
                    "show_percent": True,
                }
            ]
        },
    )

    #: Datawrapper gives this chart type a fixed height, so it does not size itself
    sizes_own_height: ClassVar[bool] = False

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-multiple-donuts"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-multiple-donuts",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Colors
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
        description="A mapping of slice names to colors (hex text or a palette number)",
    )

    #
    # The donuts
    #

    #: How big the hole in each donut is, as a percent of its width
    donut_hole_size: int = Field(
        default=50,
        description="How big the hole in each donut is, as a percent of its width",
    )

    #: The order of the slices:
    #: descending (largest first), ascending (smallest first) or original (as in the
    #: data)
    slice_order: Literal["descending", "ascending", "original"] = Field(
        default="descending",
        description="The order of the slices: descending (largest first), ascending (smallest first) or original (as in the data)",
    )

    #: The size of each donut, as a percent of the space it has, when labels are inside
    pie_size: int = Field(
        default=75,
        description="The size of each donut as a percent of its space, when the labels are inside",
    )

    #: The size of each donut, as a percent of the space it has, when labels are outside (not written unless set)
    pie_size_outside_labels: int | None = Field(
        default=None,
        description="The size of each donut as a percent of its space, when the labels are outside. Not saved unless set.",
    )

    #: The angle the first slice starts at (not written unless set)
    rotation_angle: int | None = Field(
        default=None,
        description="The angle the first slice starts at. Not saved unless set.",
    )

    #: The smallest width, in pixels, of one donut's cell in the grid
    min_column_width: int = Field(
        default=120,
        description="The smallest width, in pixels, of one donut's cell in the grid",
    )

    #
    # Grouping small slices
    #

    #: How many slices to show before the rest are grouped together
    group_num_slices: int = Field(
        default=5,
        description="How many slices to show before the rest are grouped together",
    )

    #: The name of the grouped slice (not written unless set)
    group_text: str | None = Field(
        default=None,
        description="The name of the slice that holds the grouped small slices. Not saved unless set.",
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

    #
    # Labels
    #

    #: Whether to show labels inside the slices
    inside_labels: bool = Field(
        default=True,
        description="Whether to show labels inside the slices",
    )

    #: Whether the labels show the slice names (not written unless set)
    label_text_slices: bool | None = Field(
        default=None,
        description="Whether the slice labels show the slice names. Not saved unless set.",
    )

    #: Whether the labels show the slice values (not written unless set)
    label_values_slices: bool | None = Field(
        default=None,
        description="Whether the slice labels show the slice values. Not saved unless set.",
    )

    #: Whether to show each slice as a percentage of the whole instead of its own
    #: number. Only matters when the labels show values
    show_percent: bool = Field(
        default=False,
        description="Whether to show each slice as a percentage of the whole instead of its own number. Only matters when the labels show values",
    )

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #
    # Color key
    #

    #: Whether to show the color key
    color_key: bool = Field(
        default=True,
        description="Whether to show the color key",
    )

    #: Where the color key goes, such as "top" or "left"
    color_key_position: str = Field(
        default="top",
        description="Where the color key goes, such as 'top' or 'left'",
    )

    #: Whether to stack the color key into a column
    color_key_stack: bool = Field(
        default=False,
        description="Whether to stack the color key into a column",
    )

    #: The slices to highlight, by name; the others are faded
    highlighted_series: list[str] = Field(
        default_factory=list,
        alias="highlighted-series",
        description="The slices to highlight, by name. The others are faded. Not saved unless set.",
    )

    #: Whether the color key shows the values (not written unless set)
    color_key_label_values: bool | None = Field(
        default=None,
        description="Whether the color key shows the values. Not saved unless set.",
    )

    #
    # Center label of each donut
    #

    #: Whether to write a label in the hole of each donut
    donut_center_label: bool = Field(
        default=False,
        description="Whether to write a label in the hole of each donut",
    )

    #: What the center label shows:
    #: "total" or "single" (one chosen row)
    donut_center_label_type: str = Field(
        default="total",
        description="What the center label shows: 'total' of the donut or a 'single' chosen row",
    )

    #: The text beside the total in the center label (not written unless set)
    donut_center_label_total_text: str | None = Field(
        default=None,
        description="The text beside the total in the center label. Not saved unless set.",
    )

    #: The row (counting from 0) the center label shows when its type is "single"
    donut_center_label_row: int | None = Field(
        default=None,
        description="The row, counting from 0, the center label shows when its type is 'single'",
    )

    #: Custom text for the center label (not written unless set)
    donut_center_label_custom_text: str | None = Field(
        default=None,
        description="Custom text for the center label. Not saved unless set.",
    )

    #
    # Group value label (the label above each donut)
    #

    #: Whether to write a value label above each donut
    group_value_label: bool = Field(
        default=False,
        description="Whether to write a value label above each donut",
    )

    #: What the value label above each donut shows:
    #: "total" or "single"
    group_value_label_type: str = Field(
        default="total",
        description="What the label above each donut shows: 'total' or a 'single' chosen row",
    )

    #: The text beside the total in the label above each donut (not written unless set)
    group_value_label_total_text: str | None = Field(
        default=None,
        description="The text beside the total in the label above each donut. Not saved unless set.",
    )

    #: The row (counting from 0) the label above each donut shows when its type is "single"
    group_value_label_row: int | None = Field(
        default=None,
        description="The row, counting from 0, the label above each donut shows when its type is 'single'",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> visualize = MultipleDonutChart(title="t").serialize_model()["metadata"][
            ...     "visualize"
            ... ]
            >>> visualize["donut_hole_size"], visualize["color_key"]["position"]
            (50, 'top')
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Settings that Datawrapper keeps in small groups
        color_key: JsonObject = {
            "enabled": self.color_key,
            "position": self.color_key_position,
            "stack": self.color_key_stack,
        }
        if self.color_key_label_values is not None:
            color_key["label_values"] = self.color_key_label_values

        center_label: JsonObject = {
            "enabled": self.donut_center_label,
            "type": self.donut_center_label_type,
        }
        for key, value in (
            ("single_selected_row", self.donut_center_label_row),
            ("total_text", self.donut_center_label_total_text),
            ("custom_text", self.donut_center_label_custom_text),
        ):
            if value is not None:
                center_label[key] = value

        group: JsonObject = {"num_slices": self.group_num_slices}
        if self.group_text is not None:
            group["text"] = self.group_text
        if self.group_color is not None:
            group["color"] = self.group_color

        value_label: JsonObject = {
            "enabled": self.group_value_label,
            "type": self.group_value_label_type,
        }
        for key, value in (
            ("single_selected_row", self.group_value_label_row),
            ("total_text", self.group_value_label_total_text),
        ):
            if value is not None:
                value_label[key] = value

        pie_size: JsonObject = {"inside_labels": self.pie_size}
        if self.pie_size_outside_labels is not None:
            pie_size["outside_labels"] = self.pie_size_outside_labels

        # Merge each group into what is already there, so entries Datawrapper
        # saved that this class has no field for are kept
        for name, values in (
            ("color_key", color_key),
            ("donut_center_label", center_label),
            ("group", group),
            ("inside_labels", {"enabled": self.inside_labels}),
            ("pie_size", pie_size),
        ):
            writable_section(visualize, name).update(values)
        small_multiples = writable_section(visualize, "small_multiples")
        small_multiples["min_col_grid_width"] = self.min_column_width
        writable_section(small_multiples, "group_value_label").update(value_label)

        visualize.update(
            {
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                "donut_hole_size": self.donut_hole_size,
                "show_percent": self.show_percent,
                "slice_order": self.slice_order,
                "value-label-format": self.value_label_format,
            }
        )

        # Only some charts save these, so each is written only when set
        self._write_when_used(
            visualize,
            "highlighted-series",
            "highlighted_series",
            list[JsonValue](self.highlighted_series),
        )
        if self.label_text_slices is not None:
            visualize["label_text_slices"] = self.label_text_slices
        if self.label_values_slices is not None:
            visualize["label_values_slices"] = self.label_values_slices
        if self.rotation_angle is not None:
            visualize["rotation_angle"] = self.rotation_angle

        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including multiple donut specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the MultipleDonutChart model

        Examples:
            >>> data = MultipleDonutChart.deserialize_model(
            ...     {"metadata": {"visualize": {"donut_hole_size": 40}}}
            ... )
            >>> data["donut_hole_size"]
            40
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        color_key = visualize.section("color_key")
        center_label = visualize.section("donut_center_label")
        group = visualize.section("group")
        pie_size = visualize.section("pie_size")
        small_multiples = visualize.section("small_multiples")
        value_label = small_multiples.section("group_value_label")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    "base_color": base_color,
                    "donut_hole_size": visualize.get_int("donut_hole_size"),
                    "slice_order": visualize.get_str("slice_order"),
                    "highlighted_series": visualize.get_list("highlighted-series"),
                    "pie_size": pie_size.get_int("inside_labels"),
                    "pie_size_outside_labels": pie_size.get_int("outside_labels"),
                    "rotation_angle": visualize.get_int("rotation_angle"),
                    "min_column_width": small_multiples.get_int("min_col_grid_width"),
                    "group_num_slices": group.get_int("num_slices"),
                    "group_text": group.get_str("text"),
                    "group_color": read_color(group, "color"),
                    "inside_labels": visualize.section("inside_labels").get_bool(
                        "enabled"
                    ),
                    "label_text_slices": visualize.get_bool("label_text_slices"),
                    "label_values_slices": visualize.get_bool("label_values_slices"),
                    "show_percent": visualize.get_bool("show_percent"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "color_key": color_key.get_bool("enabled"),
                    "color_key_position": color_key.get_str("position"),
                    "color_key_stack": color_key.get_bool("stack"),
                    "color_key_label_values": color_key.get_bool("label_values"),
                    "donut_center_label": center_label.get_bool("enabled"),
                    "donut_center_label_type": center_label.get_str("type"),
                    "donut_center_label_total_text": center_label.get_str("total_text"),
                    "donut_center_label_row": center_label.get_int(
                        "single_selected_row"
                    ),
                    "donut_center_label_custom_text": center_label.get_str(
                        "custom_text"
                    ),
                    "group_value_label": value_label.get_bool("enabled"),
                    "group_value_label_type": value_label.get_str("type"),
                    "group_value_label_total_text": value_label.get_str("total_text"),
                    "group_value_label_row": value_label.get_int("single_selected_row"),
                }
            )
        )

        # Parse color-category using utility
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]
        init_data["category_labels"] = color_data["category_labels"]
        init_data["category_order"] = color_data["category_order"]

        # Settings the shared mixin reads
        init_data.update(cls._deserialize_color_by_column(visualize.as_dict()))

        return init_data
