from typing import Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat
from .models import ColorByColumnMixin
from .models.colors import ColorValue, read_color
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .serializers import ColorCategory


class DonutChart(ColorByColumnMixin, BaseChart):
    """A donut chart: how one whole divides into parts, as slices of a ring.

    Use it for a few parts of a single total, when the total or a short note belongs
    in the middle. To compare close values, use ``BarChart``. For several wholes,
    use ``MultipleDonutChart``.

    Data: One row per slice. The first column holds the names and the second the
    sizes.

    The first column of the data names the slices and a number column gives their
    sizes. Datawrapper draws the biggest slices first, joins the smallest ones
    into one "Other" slice, and can print a total in the hole.

    Examples:
        >>> chart = DonutChart(title="Land use in Germany")
        >>> chart.chart_type
        'd3-donuts'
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
                    "chart-type": "d3-donuts",
                    "title": "Land use in Germany",
                    "source_name": "Umweltbundesamt",
                    "donut_hole_size": 45,
                    "show_percent": True,
                    "center_label": True,
                    "data": [
                        {"Kind of land": "Agriculture", "square km": "182637"},
                        {"Kind of land": "Forest", "square km": "114190"},
                        {"Kind of land": "Housing & traffic", "square km": "49254"},
                    ],
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-donuts"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-donuts",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Shape
    #

    #: How big the hole is, as a percent of the donut's width
    donut_hole_size: int = Field(
        default=50,
        description="How big the hole is, as a percent of the donut's width",
    )

    #: How big the donut is when the labels sit inside the slices (percent)
    size_with_inside_labels: int = Field(
        default=75,
        description="How big the donut is when the labels sit inside the slices (percent)",
    )

    #: How big the donut is when the labels sit outside the slices (percent)
    size_with_outside_labels: int = Field(
        default=50,
        description="How big the donut is when the labels sit outside the slices (percent)",
    )

    #: The order of the slices:
    #: descending (largest first), ascending (smallest first) or original (as in the
    #: data)
    slice_order: str = Field(
        default="descending",
        description="The order of the slices: descending (largest first), ascending (smallest first) or original (as in the data)",
    )

    #: How many slices are drawn before the rest are joined into one
    group_num_slices: int = Field(
        default=5,
        description="How many slices are drawn before the rest are joined into one",
    )

    #: The label of the joined slice (not written unless set)
    group_text: str | None = Field(
        default=None,
        description="The label of the joined slice. Not saved unless set.",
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

    #: The format of the values (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The format of the values. Use NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to show each slice as a percentage of the whole instead of its own
    #: number. Only matters when the labels show values
    show_percent: bool = Field(
        default=False,
        description="Whether to show each slice as a percentage of the whole instead of its own number. Only matters when the labels show values",
    )

    #: Whether to print the name of each slice
    label_text_slices: bool = Field(
        default=True,
        description="Whether to print the name of each slice",
    )

    #: Whether to print the value of each slice
    label_values_slices: bool = Field(
        default=True,
        description="Whether to print the value of each slice",
    )

    #: Whether to put labels inside the slices
    inside_labels: bool = Field(
        default=True,
        description="Whether to put labels inside the slices",
    )

    #: Whether to put labels outside the ring, joined to their slices by lines.
    #: Datawrapper then hides the color key
    outside_labels: bool = Field(
        default=False,
        description="Whether to put labels outside the ring, joined to their slices by lines. Datawrapper then hides the color key",
    )

    #: Whether the outside labels take the color of their slice
    outside_labels_color: bool = Field(
        default=False,
        description="Whether the outside labels take the color of their slice",
    )

    #: Whether the outside labels line up at the edge of the chart
    outside_labels_edge: bool = Field(
        default=False,
        description="Whether the outside labels line up at the edge of the chart",
    )

    #
    # Hole label
    #

    #: Whether to print a label in the hole
    center_label: bool = Field(
        default=False,
        description="Whether to print a label in the hole",
    )

    #: What the hole label shows:
    #: 'total', 'single' (one row) or 'custom' (your text)
    center_label_type: str = Field(
        default="total",
        description="What the hole label shows: 'total', 'single' (one row) or 'custom' (your text)",
    )

    #: The text for the total in the hole (not written unless set)
    center_label_total_text: str | None = Field(
        default=None,
        description="The text next to the total in the hole. Not saved unless set.",
    )

    #: The text in the hole when the type is 'custom' (not written unless set)
    center_label_custom_text: str | None = Field(
        default=None,
        description="The text in the hole when the type is 'custom'. Not saved unless set.",
    )

    #: The row shown in the hole when the type is 'single' (not written unless set)
    center_label_row: int | None = Field(
        default=None,
        description="The row (counting from 0) shown in the hole when the type is 'single'. Not saved unless set.",
    )

    #
    # Color key
    #

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=True,
        description="Whether to show the color key",
    )

    #: Where the color key goes
    color_key_position: str = Field(
        default="top",
        description="Where the color key goes, such as 'top' or 'right'",
    )

    #: Whether to stack the color key
    stack_color_key: bool = Field(
        default=False,
        description="Whether to stack the color key",
    )

    #: Whether to show the values in the color key
    color_key_values: bool = Field(
        default=False,
        description="Whether to show the values in the color key",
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

    #: A mapping of slice names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of slice names to colors",
    )

    #: Dictionary mapping category names to their display labels in the color key
    category_labels: dict[str, str] = Field(
        default_factory=dict,
        alias="category-labels",
        description="Dictionary mapping category names to their display labels in the color key",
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

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Raises:
            ValueError: If the input is not valid.
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        visualize.update(
            {
                "value-label-format": self.value_label_format,
                "donut_hole_size": self.donut_hole_size,
                "slice_order": self.slice_order,
                "show_percent": self.show_percent,
                "label_text_slices": self.label_text_slices,
                "label_values_slices": self.label_values_slices,
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key or None,
                ),
            }
        )
        # Saved only when set: one of Datawrapper's own examples has a color map and
        # no flag at all, so the flag is never worked out from the map.
        if self.color_by_column is not None:
            visualize["color-by-column"] = self.color_by_column

        # Settings Datawrapper keeps in small groups. Each group is updated in place,
        # so any key of the group this class does not know stays as it was read.
        writable_section(visualize, "pie_size").update(
            {
                "inside_labels": self.size_with_inside_labels,
                "outside_labels": self.size_with_outside_labels,
            }
        )
        writable_section(visualize, "inside_labels")["enabled"] = self.inside_labels
        writable_section(visualize, "outside_labels").update(
            {
                "enabled": self.outside_labels,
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
        group["num_slices"] = self.group_num_slices
        if self.group_text is not None:
            group["text"] = self.group_text
        if self.group_color is not None:
            group["color"] = self.group_color

        center = writable_section(visualize, "donut_center_label")
        center["enabled"] = self.center_label
        center["type"] = self.center_label_type
        if self.center_label_total_text is not None:
            center["total_text"] = self.center_label_total_text
        if self.center_label_custom_text is not None:
            center["custom_text"] = self.center_label_custom_text
        if self.center_label_row is not None:
            center["single_selected_row"] = self.center_label_row

        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response including the donut chart fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the DonutChart model
        """
        init_data = super().deserialize_model(api_response)

        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        pie_size = visualize.section("pie_size")
        outside = visualize.section("outside_labels")
        color_key = visualize.section("color_key")
        group = visualize.section("group")
        center = visualize.section("donut_center_label")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    "value_label_format": visualize.get_str("value-label-format"),
                    "donut_hole_size": visualize.get_int("donut_hole_size"),
                    "slice_order": visualize.get_str("slice_order"),
                    "show_percent": visualize.get_bool("show_percent"),
                    "label_text_slices": visualize.get_bool("label_text_slices"),
                    "label_values_slices": visualize.get_bool("label_values_slices"),
                    "base_color": base_color,
                    "size_with_inside_labels": pie_size.get_int("inside_labels"),
                    "size_with_outside_labels": pie_size.get_int("outside_labels"),
                    "inside_labels": visualize.section("inside_labels").get_bool(
                        "enabled"
                    ),
                    "outside_labels": outside.get_bool("enabled"),
                    "outside_labels_color": outside.get_bool("color"),
                    "outside_labels_edge": outside.get_bool("edge"),
                    "show_color_key": color_key.get_bool("enabled"),
                    "color_key_position": color_key.get_str("position"),
                    "stack_color_key": color_key.get_bool("stack"),
                    "color_key_values": color_key.get_bool("label_values"),
                    "group_num_slices": group.get_int("num_slices"),
                    "group_text": group.get_str("text"),
                    "group_color": read_color(group, "color"),
                    "center_label": center.get_bool("enabled"),
                    "center_label_type": center.get_str("type"),
                    "center_label_total_text": center.get_str("total_text"),
                    "center_label_custom_text": center.get_str("custom_text"),
                    "center_label_row": center.get_int("single_selected_row"),
                }
            )
        )

        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        init_data.update(cls._deserialize_color_by_column(visualize.as_dict()))

        return init_data
