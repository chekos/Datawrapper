from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .arrow import ArrowRangeAnnotation, ArrowTextAnnotation
from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
)
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .models.text_annotations import StoredConnectorLine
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


class DotTextAnnotation(ArrowTextAnnotation):
    """A text annotation on a dot plot.

    A dot plot is a stack of rows, so Datawrapper places the text with a
    ``row_index`` (the row the offset counts from) and a ``row_offset`` (how many
    rows to move from there, negative is up). ``x`` is a position on the value
    axis. It works like ``ArrowTextAnnotation``, and adds ``y_axis``, which
    Datawrapper saves in the position of a dot plot annotation, and keeps the
    annotation's ``id`` because a dot plot saves annotations as a list.

    Examples:
        >>> note = DotTextAnnotation(
        ...     text="Big jump", x="51.9", y_axis="y", row_index=2, row_offset=-7
        ... )
        >>> note.serialize_model()["position"]
        {'x': '51.9', 'rowIndex': 2, 'rowOffset': -7, 'yAxis': 'y'}
    """

    #: Keep a switched-off connector line as Datawrapper stored it
    keep_disabled_connector_line: ClassVar[bool] = True

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    @field_validator("connector_line", mode="before")
    @classmethod
    def parse_connector_line(cls, v: object) -> object:
        """Turn a stored connector line dict into a ``StoredConnectorLine``.

        Real dot plots store a switched-off connector line on every annotation.
        It is kept as stored, so reading and saving a chart does not drop it.

        Args:
            v: A ``StoredConnectorLine``, a dict as the API stores it, or None.

        Returns:
            A ``StoredConnectorLine`` for a non-empty dict, otherwise ``v``.
        """
        if isinstance(v, dict) and v:
            return StoredConnectorLine.model_validate(v)
        return v

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with its ``id`` if it has one. Its
            ``position`` holds ``x`` plus the ``y``, ``group``, ``rowIndex``,
            ``rowOffset`` and ``yAxis`` that were set.

        Examples:
            >>> DotTextAnnotation(text="Hi", x=1, y_axis="y").serialize_model()[
            ...     "position"
            ... ]
            {'x': 1, 'yAxis': 'y'}
        """
        result = super().serialize_model()
        # Datawrapper saves dot plot annotations as a list with each id inside
        # the entry, so the id is kept (the base class leaves it out because other
        # charts use it as a dictionary key).
        if self.id is not None:
            result["id"] = self.id
        if self.y_axis is not None:
            writable_section(result, "position")["yAxis"] = self.y_axis
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Read dot plot text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``DotTextAnnotation`` objects.

        Examples:
            >>> DotTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "yAxis": "y"}}]
            ... )[0]["yAxis"]
            'y'
        """
        if not api_data:
            return []
        # Read with this class, so a switched-off connector line is kept
        result = super(ArrowTextAnnotation, cls).deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        for anno_dict, original in zip(result, originals, strict=True):
            position = SettingsReader(original).section("position")
            for key in ("group", "rowIndex", "rowOffset", "yAxis"):
                if position.has(key):
                    anno_dict[key] = position.get(key)
        return result


class DotPlot(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A base class for the Datawrapper API's dot plot.

    A dot plot draws one row per item with a dot for each value column. Annotations
    use ``DotTextAnnotation`` and ``ArrowRangeAnnotation``, which place text and
    ranges by group and row instead of by a y position.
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
                    "chart-type": "d3-dot-plot",
                    "title": "Median Age by Country",
                    "source_name": "United Nations",
                    "data": [
                        {"Country": "Japan", "Male": 46.0, "Female": 48.7},
                        {"Country": "Italy", "Male": 44.4, "Female": 46.5},
                        {"Country": "Brazil", "Male": 32.0, "Female": 34.3},
                    ],
                    "highlight_range": True,
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-dot-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-dot-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Customize dots
    #

    #: The base color for the dots
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The base color for the dots",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Whether to shade the range between the lowest and highest dot in each row
    highlight_range: bool = Field(
        default=False,
        alias="highlight-range",
        description="Whether to shade the range between the lowest and highest dot in each row",
    )

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: Whether to stack the color key
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether to stack the color key",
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

    #: Whether to sort the rows (not written unless set)
    sort_bars: bool | None = Field(
        default=None,
        alias="sort-bars",
        description="Whether to sort the rows. Not saved unless set.",
    )

    #: The column to sort the rows by (not written unless set)
    sort_by: str | None = Field(
        default=None,
        alias="sort-by",
        description="The name of the column to sort the rows by. Not saved unless set.",
    )

    #: Reverse the order of the rows
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Reverse the order of the rows",
    )

    #
    # Labels & formatting
    #

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_label_format: DateFormat | NumberFormat | str = Field(
        default="0,0.[00]",
        alias="value-label-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: When the value labels are visible, such as "always" or "hover" (not written unless set)
    value_label_visibility: str | None = Field(
        default=None,
        alias="value-label-visibility",
        description="When the value labels are visible, such as 'always', 'show' or 'hover'. Not saved unless set.",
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

    #: Set custom grid lines
    custom_grid_lines: list[int | float | str] = Field(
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
    custom_range: (
        list[int | float | str] | tuple[int | float | str, int | float | str]
    ) = Field(
        default_factory=_empty_range,
        alias="custom-range",
        description="The custom range for the x axis",
    )

    check_custom_range = pair_validator("custom_range")

    def _serialize_replace_flags(self) -> JsonObject:
        """Write the replace-flags setting the way Datawrapper does.

        Datawrapper keeps its default flag style ("4x3") even while flags are off,
        so the style is written then too.

        Returns:
            The ``enabled`` and ``style`` pair for ``replace-flags``.

        Examples:
            >>> DotPlot(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> DotPlot(title="t", replace_flags="1x1")._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if not flags["enabled"]:
            flags["style"] = "4x3"
        return flags

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[DotTextAnnotation | JsonObject]
    ) -> list[DotTextAnnotation]:
        """Turn dictionaries into ``DotTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``DotTextAnnotation``.

        Returns:
            The annotations, all as ``DotTextAnnotation`` objects.
        """
        return [
            DotTextAnnotation.model_validate(item) if isinstance(item, dict) else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[ArrowRangeAnnotation | JsonObject]
    ) -> list[ArrowRangeAnnotation]:
        """Turn dictionaries into ``ArrowRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``ArrowRangeAnnotation``.

        Returns:
            The annotations, all as ``ArrowRangeAnnotation`` objects.
        """
        return [
            ArrowRangeAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    #: The format of the axis labels (not written unless set)
    axis_label_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings. Not saved unless set.",
    )

    #: The type of range on the x-axis
    range_extent: Literal["nice", "custom", "data"] = Field(
        default="nice",
        alias="range-extent",
        description="The type of range on the x-axis",
    )

    #: The column that the range starts at
    start_column: str | None = Field(
        default=None,
        description="The column that the range starts at",
    )

    #: The column that the range ends at
    end_column: str | None = Field(
        default=None,
        description="The column that the range ends at",
    )

    #: The column to label by
    label_column: str | None = Field(
        default=None,
        description="The column to label by",
    )

    #: The column to group rows by
    groups_column: str | None = Field(
        default=None,
        description="The column to group rows by",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties to visualize section
        visualize.update(
            {
                "reverse-order": self.reverse_order,
                "highlight-range": self.highlight_range,
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                "base-color": self.base_color,
                "color-category": ColorCategory.serialize(
                    self.color_category, self.category_labels, self.category_order
                ),
                "custom-range": CustomRange.serialize(self.custom_range),
                "range-extent": self.range_extent,
                "value-label-format": self.value_label_format,
                "date-label-format": self.date_label_format,
                "label-alignment": self.label_alignment,
                "show-value-labels": self.show_value_labels,
                "show-group-labels": self.show_group_labels,
                "custom-grid-lines": ",".join(str(t) for t in self.custom_grid_lines),
                "tick-position": self.tick_position,
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                "group-by-column": self._serialize_group_by_column(
                    bool(self.groups_column)
                ),
                "replace-flags": self._serialize_replace_flags(),
                **self._serialize_annotations(
                    text_annotation_class=DotTextAnnotation,
                    range_annotation_class=ArrowRangeAnnotation,
                ),
            }
        )

        # Only some dot plots save a sort setting, so write each only when set
        if self.sort_bars is not None:
            visualize["sort-bars"] = self.sort_bars
        if self.sort_by is not None:
            visualize["sort-by"] = self.sort_by
        if self.axis_label_format is not None:
            visualize["axis-label-format"] = self.axis_label_format
        if self.value_label_visibility is not None:
            visualize["value-label-visibility"] = self.value_label_visibility

        # Add axes section (separate from visualize) - only include non-None fields
        axes_dict: JsonObject = {}
        if self.start_column is not None:
            axes_dict["start"] = self.start_column
        if self.end_column is not None:
            axes_dict["end"] = self.end_column
        if self.label_column is not None:
            axes_dict["labels"] = self.label_column
        if self.groups_column is not None:
            axes_dict["groups"] = self.groups_column

        # Merge into the axes section, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            axes_dict,
            modelled=("start", "end", "labels", "groups"),
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including dot plot specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the DotPlot model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        # Datawrapper may save a lone grid line as a number, so the text of
        # whatever is there is read.
        grid_lines = visualize.get("custom-grid-lines")

        init_data.update(
            drop_none(
                {
                    # Customize dots
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "highlight_range": visualize.get_bool("highlight-range"),
                    "axis_label_format": visualize.get_str("axis-label-format"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "sort_bars": visualize.get_bool("sort-bars"),
                    "sort_by": visualize.get_str("sort-by"),
                    "value_label_visibility": visualize.get_str(
                        "value-label-visibility"
                    ),
                    "base_color": base_color,
                    # Labels & formatting
                    "value_label_format": visualize.get_str("value-label-format"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "label_alignment": visualize.get_str("label-alignment"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    # Axes (Datawrapper saves "no format" as null)
                    "tick_position": visualize.get_str("tick-position"),
                    "range_extent": visualize.get_str("range-extent"),
                    # Columns
                    "start_column": axes.get_str("start"),
                    "end_column": axes.get_str("end"),
                    "label_column": axes.get_str("labels"),
                    "groups_column": axes.get_str("groups"),
                }
            )
        )

        # Parse color-category using utility
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]
        init_data["category_labels"] = color_data["category_labels"]
        init_data["category_order"] = color_data["category_order"]

        # Settings that need their own reader
        if visualize.has("replace-flags"):
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize.get("replace-flags")
            )
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        # Custom grid lines come as a comma-separated string
        if grid_lines:
            init_data["custom_grid_lines"] = CustomTicks.deserialize(str(grid_lines))

        # Settings the shared mixins read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(cls._deserialize_group_by_column(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=DotTextAnnotation,
                range_annotation_class=ArrowRangeAnnotation,
            )
        )

        return init_data
