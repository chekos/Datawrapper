from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType, ValueLabelAlignment
from .models import AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin
from .models.text_annotations import TextAnnotation
from .models.validators import choice_validator, pair_validator
from .serializers import ColorCategory, CustomRange, CustomTicks, ReplaceFlags


def _empty_range() -> list[int | float | str]:
    """Give the default axis range, two empty ends that let Datawrapper choose.

    Returns:
        A new list with two empty strings.

    Examples:
        >>> _empty_range()
        ['', '']
    """
    return ["", ""]


class GroupedBarTextAnnotation(TextAnnotation):
    """A text annotation on a grouped bar chart.

    A grouped bar chart is a stack of rows, so Datawrapper places the text with
    a ``row_index`` (the row the offset counts from) and a ``row_offset`` (how
    many rows to move from there, negative is up). ``x`` is a position on the
    value axis. ``y_axis`` and ``y`` are only written when they are set.

    Examples:
        >>> note = GroupedBarTextAnnotation(
        ...     text="Big jump", x="63.8", row_index=4, row_offset=-26
        ... )
        >>> note.serialize_model()["position"]
        {'x': '63.8', 'rowIndex': 4, 'rowOffset': -26}
    """

    #: The y position, not used by the usual stack of rows
    y: int | float | str | None = Field(  # ty: ignore[incompatible-attribute-override]
        default=None,
        description=(
            "The y position. Grouped bars place text by row index and row "
            "offset instead, so this is usually not set"
        ),
    )

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    #: The row the offset counts from
    row_index: int | None = Field(
        default=None,
        alias="rowIndex",
        description="The row, counting from the top, the offset counts from",
    )

    #: How many rows to move from the row index (negative is up)
    row_offset: int | float | None = Field(
        default=None,
        alias="rowOffset",
        description="How many rows to move from the row index (negative is up)",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with its ``id`` if it has one. Its
            ``position`` holds ``x`` plus the ``y``, ``yAxis``, ``rowIndex`` and
            ``rowOffset`` that were set.

        Examples:
            >>> GroupedBarTextAnnotation(text="Hi", x=1, y_axis="y").serialize_model()[
            ...     "position"
            ... ]
            {'x': 1, 'yAxis': 'y'}
        """
        result = super().serialize_model()
        # Datawrapper saves grouped bar annotations as a list, with each id inside
        # the entry, so the id is kept (the base class leaves it out because other
        # charts use it as a dictionary key).
        if self.id is not None:
            result["id"] = self.id
        position: JsonObject = {"x": self.x}
        if self.y is not None:
            position["y"] = self.y
        if self.y_axis is not None:
            position["yAxis"] = self.y_axis
        if self.row_index is not None:
            position["rowIndex"] = self.row_index
        if self.row_offset is not None:
            position["rowOffset"] = self.row_offset
        result["position"] = position
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Read grouped bar text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``GroupedBarTextAnnotation``
            objects.

        Examples:
            >>> GroupedBarTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "rowOffset": -2}}]
            ... )[0]["rowOffset"]
            -2
        """
        if not api_data:
            return []
        base_result = TextAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        result = []
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = original.get("position", {})
            if isinstance(position, dict):
                for key in ("yAxis", "rowIndex", "rowOffset"):
                    if key in position:
                        anno_dict[key] = position[key]
            result.append(anno_dict)
        return result


class GroupedBarChart(
    AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin, BaseChart
):
    """A grouped bar chart: one cluster of bars for each row of the data.

    Each data column after the first is a series; Datawrapper draws the series for
    a row side by side as one group.

    Examples:
        >>> chart = GroupedBarChart(title="Meat eaten per person")
        >>> chart.chart_type
        'd3-bars-grouped'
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
                    "chart-type": "d3-bars-grouped",
                    "title": "Meat eaten per person, by income group",
                    "source_name": "Our World in Data",
                    "source_url": "https://ourworldindata.org/meat-production",
                    "custom-range": [0, 120],
                    "rules": True,
                    "thick": True,
                    "data": [
                        {"Country": "High income", "1990": "78", "2020": "100"},
                        {"Country": "Middle income", "1990": "25", "2020": "45"},
                        {"Country": "Low income", "1990": "9", "2020": "10"},
                    ],
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-bars-grouped"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-bars-grouped",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Labels
    #

    #: On which side are the labels aligned
    label_alignment: Literal["left", "right"] = Field(
        default="left",
        alias="label-alignment",
        description="On which side are the labels aligned",
    )

    #: Whether to move labels to a separate line
    block_labels: bool = Field(
        default=False,
        alias="block-labels",
        description="Whether to move labels to a separate line",
    )

    #: Whether or not to show value labels with the bars
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether or not to show value labels with the bars",
    )

    #: The alignment of the value labels
    value_label_alignment: ValueLabelAlignment | str = Field(
        default="left",
        alias="value-label-alignment",
        description="The alignment of the value labels",
    )

    check_value_label_alignment = choice_validator(
        "value_label_alignment", enum=ValueLabelAlignment
    )

    #: The format of the value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The format of the value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The date format used for the labels (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="YYYY",
        alias="date-label-format",
        description="The date format used for the labels. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: When the value labels are visible
    value_label_visibility: Literal["always", "hover"] = Field(
        default="always",
        alias="value-label-visibility",
        description="When the value labels are visible: always, or only on hover",
    )

    #: Whether to swap labels and values (not written unless set)
    swap_labels: bool | None = Field(
        default=None,
        alias="swap-labels",
        description="Whether to swap labels and values. Not saved unless set.",
    )

    #: Whether to replace country codes with flag
    replace_flags: ReplaceFlagsType | str = Field(
        default="off",
        alias="replace-flags",
        description="Whether to replace country codes with flag",
    )

    check_replace_flags = choice_validator("replace_flags", enum=ReplaceFlagsType)

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=True,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: Whether to stack the color key
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether to stack the color key",
    )

    #
    # Horizontal axis
    #

    #: The custom range for the x axis
    custom_range: (
        list[int | float | str] | tuple[int | float | str, int | float | str]
    ) = Field(
        default_factory=_empty_range,
        alias="custom-range",
        description="The custom range for the x axis",
    )

    check_custom_range = pair_validator("custom_range")

    #: Whether or not to show the x grid
    force_grid: bool = Field(
        default=False,
        alias="force-grid",
        description="Whether or not to show the x grid",
    )

    #: Set custom grid lines
    custom_grid_lines: list[int | float | str] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Set custom grid lines",
    )

    #: The position of the ticks
    tick_position: Literal["top", "bottom"] = Field(
        default="top", alias="tick-position", description="The position of the ticks"
    )

    #: The format of the axis labels (use DateFormat or NumberFormat enum or custom format strings)
    axis_label_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #
    # Appearance
    #

    #: The default color for the chart (palette index or hex string)
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The default color for the chart (palette index or hex string)",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str] = Field(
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

    #: A list of series to leave out of the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of series to leave out of the color key",
    )

    #: Draw a separating line between bars
    rules: bool = Field(
        default=False, alias="rules", description="Draw a separating line between bars"
    )

    #: Make the bars thicker
    thick_bars: bool = Field(
        default=False, alias="thick", description="Make the bars thicker"
    )

    #: Fill the background of the bar's full potential with a light color
    background: bool = Field(
        default=False,
        alias="background",
        description="Fill the background of the bar's full potential with a light color",
    )

    #
    # Sorting and grouping
    #

    #: Whether to sort the bars
    sort_bars: bool = Field(
        default=False, alias="sort-bars", description="Whether to sort the bars"
    )

    #: Whether to reverse the sort order
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to reverse the sort order",
    )

    #: The column to use for grouping bars
    groups_column: str | None = Field(
        default=None,
        alias="groups-column",
        description="The column to use for grouping bars",
    )

    #: Whether to show the group labels
    show_group_labels: bool = Field(
        default=True,
        alias="show-group-labels",
        description="Whether to show the group labels",
    )

    #: Whether to show the category labels (not written unless set)
    show_category_labels: bool | None = Field(
        default=None,
        alias="show-category-labels",
        description="Whether to show the category labels. Not saved unless set.",
    )

    def _serialize_replace_flags(self) -> JsonObject:
        """Write the replace-flags setting the way Datawrapper does.

        Datawrapper keeps its default flag style ("4x3") even while flags are off,
        so the style is written then too.

        Returns:
            The ``enabled`` and ``style`` pair for ``replace-flags``.

        Examples:
            >>> GroupedBarChart(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> GroupedBarChart(
            ...     title="t", replace_flags="1x1"
            ... )._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if not flags["enabled"]:
            flags["style"] = "4x3"
        return flags

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[GroupedBarTextAnnotation | JsonObject]
    ) -> list[GroupedBarTextAnnotation]:
        """Turn dictionaries into ``GroupedBarTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``GroupedBarTextAnnotation``.

        Returns:
            The annotations, all as ``GroupedBarTextAnnotation`` objects.
        """
        return [
            GroupedBarTextAnnotation(**item) if isinstance(item, dict) else item
            for item in v or []
        ]

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Raises:
            ValueError: If the input is not valid.
        """
        # Call the parent class's serialize_model method
        model = super().serialize_model()

        # Add chart specific properties
        model["metadata"]["visualize"].update(
            {
                # Labels
                "label-alignment": self.label_alignment,
                "block-labels": self.block_labels,
                "show-value-labels": self.show_value_labels,
                "value-label-alignment": self.value_label_alignment,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "value-label-visibility": self.value_label_visibility,
                "replace-flags": self._serialize_replace_flags(),
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                # Horizontal axis
                "custom-range": CustomRange.serialize(self.custom_range),
                "force-grid": self.force_grid,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                "axis-label-format": self.axis_label_format,
                # Appearance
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
                "rules": self.rules,
                "thick": self.thick_bars,
                "background": self.background,
                # Sorting and grouping
                "sort-bars": self.sort_bars,
                "reverse-order": self.reverse_order,
                "group-by-column": self._serialize_group_by_column(
                    bool(self.groups_column)
                ),
                "show-group-labels": self.show_group_labels,
            }
        )

        # These two are saved only when set: Datawrapper's own definition of a new
        # grouped bar chart does not list them, and some published charts lack them.
        if self.swap_labels is not None:
            model["metadata"]["visualize"]["swap-labels"] = self.swap_labels
        if self.show_category_labels is not None:
            model["metadata"]["visualize"]["show-category-labels"] = (
                self.show_category_labels
            )

        # Add annotations
        model["metadata"]["visualize"].update(
            self._serialize_annotations(text_annotation_class=GroupedBarTextAnnotation)
        )

        # Add axes configuration to metadata
        # (Only the grouping column; the others are chosen by Datawrapper and kept as read.)
        axes_config = {}
        if self.groups_column:
            axes_config["groups"] = self.groups_column

        self._merge_axes(model, axes_config, modelled=("groups",))

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> JsonObject:
        """Parse Datawrapper API response including bar chart specific fields.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the GroupedBarChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Extract bar-specific sections
        metadata = api_response.get("metadata", {})
        visualize = metadata.get("visualize", {})
        axes = metadata.get("axes", {})

        # Datawrapper saves "not set" as null for text settings, so a null keeps
        # the default instead of failing validation.
        # Labels
        if visualize.get("label-alignment") is not None:
            init_data["label_alignment"] = visualize["label-alignment"]
        if "block-labels" in visualize:
            init_data["block_labels"] = visualize["block-labels"]
        if "show-value-labels" in visualize:
            init_data["show_value_labels"] = visualize["show-value-labels"]
        if visualize.get("value-label-alignment") is not None:
            init_data["value_label_alignment"] = visualize["value-label-alignment"]
        if visualize.get("value-label-format") is not None:
            init_data["value_label_format"] = visualize["value-label-format"]
        if visualize.get("value-label-visibility") is not None:
            init_data["value_label_visibility"] = visualize["value-label-visibility"]
        if "swap-labels" in visualize:
            init_data["swap_labels"] = visualize["swap-labels"]

        # Replace flags
        if "replace-flags" in visualize:
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize["replace-flags"]
            )

        if visualize.get("date-label-format") is not None:
            init_data["date_label_format"] = visualize["date-label-format"]
        if "show-color-key" in visualize:
            init_data["show_color_key"] = visualize["show-color-key"]
        if "stack-color-legend" in visualize:
            init_data["stack_color_legend"] = visualize["stack-color-legend"]

        # Horizontal axis
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        if "force-grid" in visualize:
            init_data["force_grid"] = visualize["force-grid"]

        # Parse custom grid lines (comes as comma-separated string)
        if "custom-grid-lines" in visualize:
            grid_lines_str = visualize["custom-grid-lines"]
            if grid_lines_str:
                # Whole numbers stay ints, other numbers become floats, and text
                # (or a blank entry) is kept as it is instead of raising.
                init_data["custom_grid_lines"] = CustomTicks.deserialize(
                    str(grid_lines_str)
                )

        if visualize.get("tick-position") is not None:
            init_data["tick_position"] = visualize["tick-position"]
        if visualize.get("axis-label-format") is not None:
            init_data["axis_label_format"] = visualize["axis-label-format"]

        # Appearance
        if visualize.get("base-color") is not None:
            init_data["base_color"] = visualize["base-color"]

        # Parse color-category using utility
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        init_data.update(cls._deserialize_color_by_column(visualize))
        init_data.update(cls._deserialize_group_by_column(visualize))

        if "rules" in visualize:
            init_data["rules"] = visualize["rules"]
        if "thick" in visualize:
            init_data["thick_bars"] = visualize["thick"]
        if "background" in visualize:
            init_data["background"] = visualize["background"]

        # Sorting and grouping
        if "sort-bars" in visualize:
            init_data["sort_bars"] = visualize["sort-bars"]
        if "reverse-order" in visualize:
            init_data["reverse_order"] = visualize["reverse-order"]
        if "groups" in axes:
            init_data["groups_column"] = axes["groups"]
        if "show-group-labels" in visualize:
            init_data["show_group_labels"] = visualize["show-group-labels"]
        if "show-category-labels" in visualize:
            init_data["show_category_labels"] = visualize["show-category-labels"]

        # Annotations
        init_data.update(
            cls._deserialize_annotations(
                visualize, text_annotation_class=GroupedBarTextAnnotation
            )
        )

        return init_data
