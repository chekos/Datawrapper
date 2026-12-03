from collections.abc import Sequence
from typing import Any, ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart
from .enums import DateFormat, NumberFormat, ReplaceFlagsType
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
from .models.range_annotations import RangeAnnotation
from .models.text_annotations import TextAnnotation
from .models.validators import choice_validator, pair_validator
from .serializers import ColorCategory, CustomRange, CustomTicks, ReplaceFlags


class ArrowTextAnnotation(TextAnnotation):
    """A text annotation on an arrow chart.

    An arrow chart is a stack of rows, not a plot with a y axis. So instead of a
    ``y`` position, Datawrapper places the text with a ``group`` (the group of
    rows it sits in), a ``row_index`` (the row the offset counts from) and a
    ``row_offset`` (how many rows to move from there, negative is up). ``x`` is a
    position on the horizontal axis. ``y`` is only set for an arrow chart drawn
    against a y axis, such as one whose start and end are years; otherwise it
    stays ``None`` and is not written.

    Examples:
        >>> note = ArrowTextAnnotation(
        ...     text="Big jump", x=50, group="Europe", row_index=1, row_offset=-2
        ... )
        >>> note.serialize_model()["position"]
        {'x': 50, 'group': 'Europe', 'rowIndex': 1, 'rowOffset': -2}
    """

    #: The y position, only used by an arrow chart drawn against a y axis
    y: int | float | str | None = Field(  # ty: ignore[incompatible-attribute-override]
        default=None,
        description=(
            "The y position. Only used by an arrow chart drawn against a y axis; "
            "the usual stack of rows places text by group and row offset instead"
        ),
    )

    #: The group of rows the annotation sits in
    group: str | None = Field(
        default=None, description="The group of rows the annotation sits in"
    )

    #: The row the offset counts from
    row_index: int | None = Field(
        default=None,
        alias="rowIndex",
        description="The row, counting from the top of the group, the offset counts from",
    )

    #: How many rows to move from the row index (negative is up)
    row_offset: int | float | None = Field(
        default=None,
        alias="rowOffset",
        description="How many rows to move from the row index (negative is up)",
    )

    def serialize_model(self) -> dict[str, Any]:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary. Its ``position`` holds ``x`` plus the
            ``y``, ``group``, ``rowIndex`` and ``rowOffset`` that were set.

        Examples:
            >>> ArrowTextAnnotation(text="Hi", x=1, group="A").serialize_model()[
            ...     "position"
            ... ]
            {'x': 1, 'group': 'A'}
        """
        result = super().serialize_model()
        position: dict[str, Any] = {"x": self.x}
        # Only a chart drawn against an x and y axis (a time series of arrows)
        # stores a y; the usual stack of rows does not.
        if self.y is not None:
            position["y"] = self.y
        if self.group is not None:
            position["group"] = self.group
        if self.row_index is not None:
            position["rowIndex"] = self.row_index
        if self.row_offset is not None:
            position["rowOffset"] = self.row_offset
        result["position"] = position
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, dict[Any, Any]] | list[dict[Any, Any]] | None
    ) -> list[dict[str, Any]]:
        """Read arrow chart text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``ArrowTextAnnotation`` objects.

        Examples:
            >>> ArrowTextAnnotation.deserialize_model(
            ...     [
            ...         {
            ...             "text": "Hi",
            ...             "position": {"x": 1, "group": "A", "rowOffset": -2},
            ...         }
            ...     ]
            ... )[0]["group"]
            'A'
        """
        if not api_data:
            return []
        base_result = TextAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        result = []
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = original.get("position", {})
            if isinstance(position, dict):
                if "group" in position:
                    anno_dict["group"] = position["group"]
                if "rowIndex" in position:
                    anno_dict["rowIndex"] = position["rowIndex"]
                if "rowOffset" in position:
                    anno_dict["rowOffset"] = position["rowOffset"]
            result.append(anno_dict)
        return result


class ArrowRangeAnnotation(RangeAnnotation):
    """A range or line annotation on an arrow chart.

    An arrow chart draws one axis, so the range is between ``x0`` and ``x1``.
    ``group`` says which group of rows it is drawn in, and ``show_in_all_plots``
    says whether to draw it in every group instead.

    Examples:
        >>> note = ArrowRangeAnnotation(x0=10, x1=20, group="Europe")
        >>> note.serialize_model()["position"]
        {'x0': 10, 'x1': 20, 'group': 'Europe'}
    """

    #: The group of rows the annotation is drawn in
    group: str | None = Field(
        default=None, description="The group of rows the annotation is drawn in"
    )

    #: Whether to draw this annotation in every group
    show_in_all_plots: bool = Field(
        default=False,
        alias="showInAllPlots",
        description="Whether to draw this annotation in every group",
    )

    def serialize_model(self) -> dict[str, Any]:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with ``group`` inside ``position`` and
            ``showInAllPlots`` at the top.

        Examples:
            >>> ArrowRangeAnnotation(x0=1, x1=2).serialize_model()["showInAllPlots"]
            False
        """
        result = super().serialize_model()
        if self.group is not None:
            result["position"]["group"] = self.group
        result["showInAllPlots"] = self.show_in_all_plots
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, dict[Any, Any]] | list[dict[Any, Any]] | None
    ) -> list[dict[str, Any]]:
        """Read arrow chart range annotations as Datawrapper stores them.

        Args:
            api_data: The ``range-annotations`` setting, either a dictionary
                keyed by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``ArrowRangeAnnotation`` objects.

        Examples:
            >>> ArrowRangeAnnotation.deserialize_model(
            ...     [{"position": {"x0": 1, "x1": 2, "group": "A"}}]
            ... )[0]["group"]
            'A'
        """
        if not api_data:
            return []
        base_result = RangeAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        result = []
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = original.get("position", {})
            if isinstance(position, dict) and "group" in position:
                anno_dict["group"] = position["group"]
            anno_dict["showInAllPlots"] = original.get("showInAllPlots", False)
            result.append(anno_dict)
        return result


class ArrowChart(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A base class for the Datawrapper API's arrow chart.

    Annotations use ``ArrowTextAnnotation`` and ``ArrowRangeAnnotation``, which
    place text and ranges by group instead of by a y position.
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
                    "chart-type": "d3-arrow-plot",
                    "title": "Population Change by Region",
                    "source_name": "Census Bureau",
                    "data": [
                        {"Region": "North", "2020": 100, "2023": 110},
                        {"Region": "South", "2020": 150, "2023": 160},
                        {"Region": "East", "2020": 120, "2023": 115},
                        {"Region": "West", "2020": 90, "2023": 95},
                    ],
                    "start_column": "2020",
                    "end_column": "2023",
                    "thick_arrows": True,
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-arrow-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-arrow-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Customize arrows
    #

    #: The base color for the arrows
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The base color for the arrows",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Thicken the arrows
    thick_arrows: bool = Field(
        default=False,
        alias="thick-arrows",
        description="Thicken the arrows",
    )

    #: Show the y-axis grid lines (ignored by Datawrapper on this chart type)
    y_grid: str = Field(
        default="on",
        alias="y-grid",
        description=(
            "Show the y-axis grid lines. Datawrapper ignores this setting for this "
            "chart type: an arrow plot draws the same picture whether it is on, off "
            "or set to ticks."
        ),
    )

    #: Whether to replace country codes with flags (use ReplaceFlagsType enum or raw string)
    replace_flags: ReplaceFlagsType | str = Field(
        default="off",
        alias="replace-flags",
        description="Whether to replace country codes with flags. Use ReplaceFlagsType enum for type safety or provide raw strings.",
    )

    check_replace_flags = choice_validator("replace_flags", enum=ReplaceFlagsType)

    #
    # Sorting & ordering
    #

    #: Whether to sort the ranges
    sort_ranges: bool = Field(
        default=False,
        alias="sort-ranges",
        description="Whether to sort the ranges",
    )

    #: How to sort the ranges
    sort_by: Literal["end", "start", "difference", "change"] = Field(
        default="start",
        alias="sort-by",
        description="How to sort the ranges",
    )

    #: Reverse the order of the ranges
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Reverse the order of the ranges",
    )

    #
    # Labels & formatting
    #

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-label-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: The field you want to use for the value labels
    range_value_labels: str = Field(
        default="start",
        alias="range-value-labels",
        description="The field you want to use for the value labels",
    )

    #: The date format used for the labels (use DateFormat enum or custom format strings)
    date_label_format: DateFormat | str = Field(
        default="YYYY",
        alias="date-label-format",
        description="The date format used for the labels. Use DateFormat enum for common formats or provide custom format strings.",
    )

    #: On which side the labels are aligned
    label_alignment: Literal["left", "right"] = Field(
        default="left",
        alias="label-alignment",
        description="On which side the labels are aligned",
    )

    #: Whether to show the value labels
    show_value_labels: bool = Field(
        default=True,
        alias="show-value-labels",
        description="Whether to show the value labels",
    )

    #: Whether to show the group labels
    show_group_labels: bool = Field(
        default=True,
        alias="show-group-labels",
        description="Whether to show the group labels",
    )

    #
    # Axes
    #

    #: The format of the axis labels (use DateFormat or NumberFormat enum or custom format strings)
    axis_label_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Set custom grid lines
    custom_grid_lines: list[Any] = Field(
        default_factory=list,
        alias="custom-grid-lines",
        description="Set custom grid lines",
    )

    #: The position of the ticks
    tick_position: Literal["top", "bottom"] = Field(
        default="bottom",
        alias="tick-position",
        description="The position of the ticks",
    )

    #: The custom range for the x axis
    custom_range: list[Any] | tuple[Any, Any] = Field(
        default_factory=lambda: ["", ""],
        alias="custom-range",
        description="The custom range for the x axis",
    )

    check_custom_range = pair_validator("custom_range")

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[ArrowTextAnnotation | dict[Any, Any]]
    ) -> list[ArrowTextAnnotation]:
        """Turn dictionaries into ``ArrowTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``ArrowTextAnnotation``.

        Returns:
            The annotations, all as ``ArrowTextAnnotation`` objects.
        """
        return [
            ArrowTextAnnotation(**item) if isinstance(item, dict) else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[ArrowRangeAnnotation | dict[Any, Any]]
    ) -> list[ArrowRangeAnnotation]:
        """Turn dictionaries into ``ArrowRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``ArrowRangeAnnotation``.

        Returns:
            The annotations, all as ``ArrowRangeAnnotation`` objects.
        """
        return [
            ArrowRangeAnnotation(**item) if isinstance(item, dict) else item
            for item in v or []
        ]

    #: The type of range on the x-axis
    range_extent: Literal["nice", "custom", "data"] = Field(
        default="nice",
        alias="range-extent",
        description="The type of range on the x-axis",
    )

    #: The column that arrows should start at
    start_column: str | None = Field(
        default=None,
        description="The column that arrows should start at",
    )

    #: The column that arrows should end at
    end_column: str | None = Field(
        default=None,
        description="The column that arrows should end at",
    )

    #: The column to color by
    color_column: str | None = Field(
        default=None,
        description="The column to color by",
    )

    #: The column to label by
    label_column: str | None = Field(
        default=None,
        description="The column to label by",
    )

    #: The column to group arrows by
    groups_column: str | None = Field(
        default=None,
        description="The column to group arrows by",
    )

    #
    # Features
    #

    #: Label on the first arrow that shows column names
    arrow_key: bool = Field(
        default=False,
        alias="arrow-key",
        description="Label on the first arrow that shows column names",
    )

    def serialize_model(self) -> dict[str, Any]:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model = super().serialize_model()

        # Add chart specific properties to visualize section
        model["metadata"]["visualize"].update(
            {
                "y-grid": self.y_grid,
                "reverse-order": self.reverse_order,
                "thick-arrows": self.thick_arrows,
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
                "range-value-labels": self.range_value_labels,
                "sort-range": {
                    "by": self.sort_by,
                    "enabled": self.sort_ranges,
                },
                "custom-range": CustomRange.serialize(self.custom_range),
                "range-extent": self.range_extent,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "label-alignment": self.label_alignment,
                "show-value-labels": self.show_value_labels,
                "show-group-labels": self.show_group_labels,
                "axis-label-format": self.axis_label_format,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                "group-by-column": self._serialize_group_by_column(
                    bool(self.groups_column)
                ),
                "replace-flags": ReplaceFlags.serialize(self.replace_flags),
                "show-arrow-key": self.arrow_key,
                **self._serialize_annotations(
                    text_annotation_class=ArrowTextAnnotation,
                    range_annotation_class=ArrowRangeAnnotation,
                ),
            }
        )

        # Add axes section (separate from visualize) - only include non-None fields
        axes_dict = {}
        if self.start_column is not None:
            axes_dict["start"] = self.start_column
        if self.end_column is not None:
            axes_dict["end"] = self.end_column
        if self.color_column is not None:
            axes_dict["colors"] = self.color_column
        if self.label_column is not None:
            axes_dict["labels"] = self.label_column
        if self.groups_column is not None:
            axes_dict["groups"] = self.groups_column

        # Merge into the axes section, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            axes_dict,
            modelled=("start", "end", "colors", "labels", "groups"),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: dict[str, Any]) -> dict[str, Any]:
        """Parse Datawrapper API response including arrow chart specific fields.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the ArrowChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Extract arrow-specific sections
        metadata = api_response.get("metadata", {})
        visualize = metadata.get("visualize", {})
        axes = metadata.get("axes", {})

        # Customize arrows
        if "y-grid" in visualize:
            init_data["y_grid"] = visualize["y-grid"]
        if "reverse-order" in visualize:
            init_data["reverse_order"] = visualize["reverse-order"]
        if "thick-arrows" in visualize:
            init_data["thick_arrows"] = visualize["thick-arrows"]

        # Base color
        if "base-color" in visualize:
            init_data["base_color"] = visualize["base-color"]

        # Parse color-category using utility
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]
        init_data["category_labels"] = color_data["category_labels"]
        init_data["category_order"] = color_data["category_order"]
        init_data.update(cls._deserialize_color_by_column(visualize))
        init_data.update(cls._deserialize_group_by_column(visualize))
        init_data.update(
            cls._deserialize_annotations(
                visualize,
                text_annotation_class=ArrowTextAnnotation,
                range_annotation_class=ArrowRangeAnnotation,
            )
        )

        # Labels & formatting
        if "range-value-labels" in visualize:
            init_data["range_value_labels"] = visualize["range-value-labels"]
        if "value-label-format" in visualize:
            init_data["value_label_format"] = visualize["value-label-format"]

        if "date-label-format" in visualize:
            init_data["date_label_format"] = visualize["date-label-format"]
        if "label-alignment" in visualize:
            init_data["label_alignment"] = visualize["label-alignment"]
        if "show-value-labels" in visualize:
            init_data["show_value_labels"] = visualize["show-value-labels"]
        if "show-group-labels" in visualize:
            init_data["show_group_labels"] = visualize["show-group-labels"]

        # Sorting & ordering
        sort_range_obj = visualize.get("sort-range", {})
        if isinstance(sort_range_obj, dict):
            init_data["sort_by"] = sort_range_obj.get("by", "start")
            init_data["sort_ranges"] = sort_range_obj.get("enabled", False)
        else:
            init_data["sort_by"] = "start"
            init_data["sort_ranges"] = False

        # Parse replace-flags using utility
        if "replace-flags" in visualize:
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize["replace-flags"]
            )

        # Axes
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        # Datawrapper saves "no format" as null
        if visualize.get("axis-label-format") is not None:
            init_data["axis_label_format"] = visualize["axis-label-format"]
        # Custom grid lines come as a comma-separated string
        if visualize.get("custom-grid-lines"):
            init_data["custom_grid_lines"] = CustomTicks.deserialize(
                str(visualize["custom-grid-lines"])
            )
        if "tick-position" in visualize:
            init_data["tick_position"] = visualize["tick-position"]
        if "range-extent" in visualize:
            init_data["range_extent"] = visualize["range-extent"]

        # Parse axes section
        if "start" in axes:
            init_data["start_column"] = axes["start"]
        if "end" in axes:
            init_data["end_column"] = axes["end"]
        if "colors" in axes:
            init_data["color_column"] = axes["colors"]
        if "labels" in axes:
            init_data["label_column"] = axes["labels"]
        if "groups" in axes:
            init_data["groups_column"] = axes["groups"]

        # Features
        if "show-arrow-key" in visualize:
            init_data["arrow_key"] = visualize["show-arrow-key"]

        return init_data
