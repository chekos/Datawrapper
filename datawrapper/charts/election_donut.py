from typing import ClassVar, Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import NumberFormat
from .models.colors import ColorValue, read_color
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .serializers import ColorCategory


# This class was built from only two published examples, because Datawrapper
# publishes only two election donuts on its own help pages. Other chart classes in
# this library were built from at least four. It models the few settings those two
# examples use and, in a later change, the ones Datawrapper's own definition of the
# chart lists.
class ElectionDonutChart(BaseChart):
    """An election donut: the seats each party won, as slices of a half ring.

    Use it only for seats in a chamber or similar whole numbers that add up to it.
    For shares of the vote, use ``BarChart`` or ``DonutChart``.

    Data: One row per party. The first column holds the party names and the second
    the number of seats, not percentages.

    Each row of the data is one party (or group) and its number of seats. The slices
    add up to the whole house, so values are shown as seats, not as percentages.
    Use ``color_category`` to give each party its own color.

    Examples:
        >>> chart = ElectionDonutChart(title="Seats in the House")
        >>> chart.chart_type
        'election-donut-chart'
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
                    "chart-type": "election-donut-chart",
                    "title": "Seats won in the House",
                    "source_name": "Example data",
                    "color_category": {
                        "Democrats": "#5da1be",
                        "Republicans": "#e0615e",
                    },
                    "data": [
                        {"Party": "Democrats", "Seats": "254"},
                        {"Party": "Republicans", "Seats": "163"},
                    ],
                }
            ]
        },
    )

    #: This chart type sizes its own height from its width
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["election-donut-chart"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="election-donut-chart",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Slices
    #

    #: Whether to put the biggest slice first
    sort_values: bool = Field(
        default=True,
        alias="sort-values",
        description="Whether to put the biggest slice first",
    )

    #: How many slices to show before the rest are grouped into one slice
    group_after: int = Field(
        default=5,
        alias="group-after",
        description="How many slices to show before the rest are grouped into one slice",
    )

    #: The label of the slice that holds the grouped rest (not written unless set)
    group_label: str | None = Field(
        default=None,
        alias="group-label",
        description="The label of the slice that holds the grouped rest. Not saved unless set.",
    )

    #: The color of the slice that holds the grouped rest (not written unless set)
    group_color: ColorValue | None = Field(
        default=None,
        alias="group-color",
        description="The color of the slice that holds the grouped rest, as a hex color or a palette number. Drawn only when the party colors are on (color_category with color_by_column on). Not saved unless set.",
    )

    #: The format of the numbers in the labels, such as 0,0. Use NumberFormat or a
    #: custom format string
    number_format: NumberFormat | str = Field(
        default="0,0.[00]",
        alias="number-format",
        description="The format of the numbers in the labels, such as 0,0. Use NumberFormat or a custom format string",
    )

    #: Whether to write the party name on each slice (not written unless set)
    label_text_slices: bool | None = Field(
        default=None,
        alias="label-text-slices",
        description="Whether to write the party name on each slice. Not saved unless set.",
    )

    #: Whether to write the number of seats on each slice (not written unless set)
    label_values_slices: bool | None = Field(
        default=None,
        alias="label-values-slices",
        description="Whether to write the number of seats on each slice. Not saved unless set.",
    )

    #: The shape of the donut:
    #: "extended-arc" (Datawrapper's default) or "semicircle", which has a flat
    #: bottom edge. Any other text draws the default (not written unless set)
    donut_shape: str | None = Field(
        default=None,
        alias="donut-shape",
        description='The shape of the donut: "extended-arc" (the default) or "semicircle", which has a flat bottom edge. Any other text draws the default. Not saved unless set.',
    )

    #: Whether slices take their color from a data column (not written unless set)
    color_by_column: bool | None = Field(
        default=None,
        alias="color-by-column",
        description="Whether the party colors in color_category are used. Datawrapper turns it on itself when there is a color map, so only set it to turn the colors off. Not saved unless set.",
    )

    #: Whether the line that marks a majority is shown (not written unless set)
    majority_line_enabled: bool | None = Field(
        default=None,
        alias="majority-line-enabled",
        description="Whether the majority line is drawn. It bisects the donut and shows the number of seats needed. Not saved unless set.",
    )

    #: The text next to the majority line (not written unless set)
    majority_line_label: str | None = Field(
        default=None,
        alias="majority-line-label",
        description="The text next to the majority line. Drawn only when majority_line_show_label is on; blank text draws Datawrapper's own word, Majority. Not saved unless set.",
    )

    #: Whether the label next to the majority line is shown (not written unless set)
    majority_line_show_label: bool | None = Field(
        default=None,
        alias="majority-line-show-label",
        description="Whether the label next to the majority line is shown. Not saved unless set.",
    )

    #: Whether the number at the majority line is shown (not written unless set)
    majority_line_show_value: bool | None = Field(
        default=None,
        alias="majority-line-show-value",
        description="Whether the number at the majority line is shown. Not saved unless set.",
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

    #: A mapping of party names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of party names to colors",
    )

    #: Dictionary mapping category names to their display labels
    category_labels: dict[str, str] = Field(
        default_factory=dict,
        alias="category-labels",
        description="Dictionary mapping category names to their display labels",
    )

    #: List defining the order in which categories appear
    category_order: list[str] = Field(
        default_factory=list,
        alias="category-order",
        description="List defining the order in which categories appear",
    )

    #: A list of series to leave out of the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of series to leave out of the color key",
    )

    #
    # Color key
    #

    #: Whether to show a color legend (only when a slice has a custom color)
    show_color_key: bool = Field(
        default=False,
        description=(
            "Whether to show a color legend. It appears only when at least one "
            "slice has a custom color."
        ),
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

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Raises:
            ValueError: If the input is not valid.

        Examples:
            >>> chart = ElectionDonutChart(title="Seats", sort_values=False)
            >>> visualize = chart.serialize_model()["metadata"]["visualize"]
            >>> visualize["sort-values"]
            False
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        group: JsonObject = {"num_slices": self.group_after}
        if self.group_label is not None:
            group["text"] = self.group_label
        if self.group_color is not None:
            group["color"] = self.group_color

        visualize.update(
            {
                "sort-values": self.sort_values,
                "group": group,
                "number-format": self.number_format,
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key,
                ),
            }
        )

        # These are saved only when set: no published example has them, and
        # Datawrapper writes them under the names label_text_slices and
        # label_values_slices. A live render showed that each changes the picture.
        if self.donut_shape is not None:
            visualize["donut-shape"] = self.donut_shape
        if self.color_by_column is not None:
            visualize["color-by-column"] = self.color_by_column
        majority_line: JsonObject = {}
        for key, value in (
            ("enabled", self.majority_line_enabled),
            ("label", self.majority_line_label),
            ("showLabel", self.majority_line_show_label),
            ("showValue", self.majority_line_show_value),
        ):
            if value is not None:
                majority_line[key] = value
        if majority_line:
            visualize["majorityLine"] = majority_line
        if self.label_text_slices is not None:
            visualize["label_text_slices"] = self.label_text_slices
        if self.label_values_slices is not None:
            visualize["label_values_slices"] = self.label_values_slices

        # Each color key setting is written when on, already saved, or set on
        # purpose (so a reset is sent). Datawrapper's own charts often lack them.
        existing = visualize.get("color_key")
        saved: JsonObject = existing if isinstance(existing, dict) else {}
        for key, field, value in (
            ("enabled", "show_color_key", self.show_color_key),
            ("stack", "stack_color_key", self.stack_color_key),
            ("label_values", "color_key_values", self.color_key_values),
        ):
            if value or key in saved or field in self.model_fields_set:
                writable_section(visualize, "color_key")[key] = value
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response including election donut settings.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the ElectionDonutChart model

        Examples:
            >>> data = ElectionDonutChart.deserialize_model(
            ...     {"metadata": {"visualize": {"group": {"num_slices": 9}}}}
            ... )
            >>> data["group_after"]
            9
        """
        init_data = super().deserialize_model(api_response)

        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        group = visualize.section("group")
        majority_line = visualize.section("majorityLine")
        color_key = visualize.section("color_key")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    "sort_values": visualize.get_bool("sort-values"),
                    "group_after": group.get_int("num_slices"),
                    "group_label": group.get_str("text"),
                    "group_color": read_color(group, "color"),
                    "donut_shape": visualize.get_str("donut-shape"),
                    "color_by_column": visualize.get_bool("color-by-column"),
                    "majority_line_enabled": majority_line.get_bool("enabled"),
                    "majority_line_label": majority_line.get_str("label"),
                    "majority_line_show_label": majority_line.get_bool("showLabel"),
                    "majority_line_show_value": majority_line.get_bool("showValue"),
                    "number_format": visualize.get_str("number-format"),
                    "base_color": base_color,
                    "label_text_slices": visualize.get_bool("label_text_slices"),
                    "label_values_slices": visualize.get_bool("label_values_slices"),
                    "show_color_key": color_key.get_bool("enabled"),
                    "stack_color_key": color_key.get_bool("stack"),
                    "color_key_values": color_key.get_bool("label_values"),
                }
            )
        )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        return init_data
