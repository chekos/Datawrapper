from typing import ClassVar, Literal

from pydantic import ConfigDict, Field

from .base import BaseChart, JsonObject
from .enums import NumberFormat
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .serializers import ColorCategory


class ElectionDonutChart(BaseChart):
    """An election donut: a half donut that shows seats won by each party.

    Each row of the data is one party (or group) and its number of seats. The slices
    add up to the whole house, so values are shown as seats, not as percentages.
    Use ``color_category`` to give each party its own color.

    Note:
        This class was built from only two published examples, because Datawrapper
        publishes only two election donuts on its own help pages. Other chart classes
        in this library were built from at least four. It models the few settings
        those two examples use and, in a later change, the ones Datawrapper's own
        definition of the chart lists.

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

    #: The format of the numbers (use NumberFormat enum or custom format strings)
    number_format: NumberFormat | str = Field(
        default="0,0.[00]",
        alias="number-format",
        description="The format of the numbers. Use NumberFormat or provide a custom format string.",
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

    #
    # Color key
    #

    #: Whether to show a color key (not written unless set)
    show_color_key: bool | None = Field(
        default=None,
        alias="show-color-key",
        description="Whether to show a color key. Not saved unless set.",
    )

    #: Whether the color key also shows each party's seats (not written unless set)
    color_key_label_values: bool | None = Field(
        default=None,
        alias="color-key-label-values",
        description="Whether the color key also shows each party's seats. Not saved unless set.",
    )

    #: Whether to stack the color key (not written unless set)
    color_key_stack: bool | None = Field(
        default=None,
        alias="color-key-stack",
        description="Whether to stack the color key. Not saved unless set.",
    )

    #
    # Appearance
    #

    #: The color of slices without a color of their own (palette index or hex string)
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of slices without a color of their own (palette index or hex string)",
    )

    #: A mapping of party names to colors
    color_category: dict[str, str] = Field(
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
        # Datawrapper writes them under the names label_text_slices,
        # label_values_slices and color_key.
        if self.label_text_slices is not None:
            visualize["label_text_slices"] = self.label_text_slices
        if self.label_values_slices is not None:
            visualize["label_values_slices"] = self.label_values_slices
        color_key: JsonObject = {}
        if self.show_color_key is not None:
            color_key["enabled"] = self.show_color_key
        if self.color_key_label_values is not None:
            color_key["label_values"] = self.color_key_label_values
        if self.color_key_stack is not None:
            color_key["stack"] = self.color_key_stack
        if color_key:
            visualize["color_key"] = color_key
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
                    "number_format": visualize.get_str("number-format"),
                    "base_color": base_color,
                    "label_text_slices": visualize.get_bool("label_text_slices"),
                    "label_values_slices": visualize.get_bool("label_values_slices"),
                    "show_color_key": color_key.get_bool("enabled"),
                    "color_key_label_values": color_key.get_bool("label_values"),
                    "color_key_stack": color_key.get_bool("stack"),
                }
            )
        )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        return init_data
