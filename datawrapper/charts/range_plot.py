import re
from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
)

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
from .models.text_annotations import StoredConnectorLine, StoredConnectorTextAnnotation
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


def _read_grid_lines(text: str) -> list[int | float | str]:
    """Read custom grid lines, keeping a value written like ``150e3`` as text.

    Datawrapper accepts a short form such as ``-20e3`` for -20000 and saves it as
    typed. Turning it into a number would change what is saved, so those stay text.

    Args:
        text: The saved grid lines, separated by commas.

    Returns:
        The grid lines, numbers where they are plain numbers.

    Examples:
        >>> _read_grid_lines("0, 150e3, 200000")
        [0, '150e3', 200000]
    """
    ticks = CustomTicks.deserialize(text)
    tokens = [token.strip() for token in text.split(",")]
    return [
        token if re.fullmatch(r"-?\d+(\.\d+)?e-?\d+", token, re.IGNORECASE) else tick
        for token, tick in zip(tokens, ticks, strict=True)
    ]


class RangePlotConnectorLine(StoredConnectorLine):
    """A connector line that can be switched off and can follow the axis color.

    Datawrapper saves a switched-off connector line as a full block and, on a range
    plot, adds ``useAxisColor``. Both are kept as they were read, and
    ``use_axis_color`` is written only when it is set.

    Examples:
        >>> line = RangePlotConnectorLine(enabled=False, use_axis_color=False)
        >>> line.model_dump(by_alias=True)["useAxisColor"]
        False
        >>> "useAxisColor" in RangePlotConnectorLine().model_dump(by_alias=True)
        False
    """

    #: Whether the line takes the color of the axis (written only when set)
    use_axis_color: bool | None = Field(
        default=None,
        alias="useAxisColor",
        description="Whether the line takes the color of the axis. Not saved unless set",
    )

    @model_serializer(mode="wrap")
    def drop_unset_axis_color(
        self, handler: SerializerFunctionWrapHandler
    ) -> dict[str, JsonValue]:
        """Leave ``useAxisColor`` out when it was never set.

        Args:
            handler: Pydantic's own serializer for the model.

        Returns:
            The connector line as a dictionary.
        """
        data: dict[str, JsonValue] = dict(handler(self))
        if data.get("useAxisColor", ...) is None:
            data.pop("useAxisColor", None)
        return data


class RangePlotTextAnnotation(ArrowTextAnnotation):
    """A text annotation on a range plot.

    A range plot places text like an arrow chart does (by group, row index and row
    offset). Datawrapper also saves the annotation's own ``id`` inside the entry and
    the ``yAxis`` its position is measured on, so both are kept.

    Examples:
        >>> note = RangePlotTextAnnotation(
        ...     text="Gap", x=50, row_index=1, row_offset=-2, y_axis="y"
        ... )
        >>> note.serialize_model()["position"]
        {'x': 50, 'rowIndex': 1, 'rowOffset': -2, 'yAxis': 'y'}
    """

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    @field_validator("connector_line", mode="before")
    @classmethod
    def parse_connector_line(cls, v: object) -> object:
        """Turn a stored connector line dict into a ``RangePlotConnectorLine``.

        Args:
            v: A connector line object, a dict as the API stores it, or None.

        Returns:
            A ``RangePlotConnectorLine`` for a non-empty dict, otherwise ``v``.
        """
        if isinstance(v, dict) and v:
            return RangePlotConnectorLine.model_validate(v)
        return v

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with its ``id`` if it has one and
            ``yAxis`` inside ``position`` if it is set.

        Examples:
            >>> RangePlotTextAnnotation(text="Hi", x=1, id="a1").serialize_model()["id"]
            'a1'
        """
        result = super().serialize_model()
        if self.id is not None:
            result["id"] = self.id
        if self.y_axis is not None:
            writable_section(result, "position")["yAxis"] = self.y_axis
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Read range plot text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``RangePlotTextAnnotation`` objects.

        Examples:
            >>> RangePlotTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "yAxis": "y"}}]
            ... )[0]["yAxis"]
            'y'
        """
        if not api_data:
            return []
        # The stored class keeps a switched-off connector line as it was saved
        result = StoredConnectorTextAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        for anno_dict, original in zip(result, originals, strict=True):
            position = SettingsReader(original).section("position")
            for key in ("group", "rowIndex", "rowOffset", "yAxis"):
                if position.has(key):
                    anno_dict[key] = position.get(key)
        return result


class RangePlotRangeAnnotation(ArrowRangeAnnotation):
    """A range or line annotation on a range plot.

    On top of the arrow chart's group settings, Datawrapper saves the annotation's
    own ``id`` inside the entry, the ``yAxis`` of its position, whether it shows on
    desktop and mobile, and whether it is valid. They are written only when set.

    Examples:
        >>> note = RangePlotRangeAnnotation(x0=1, x1=2, y_axis="y", show_mobile=True)
        >>> note.serialize_model()["showMobile"]
        True
    """

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    #: Whether to show the annotation on desktop (written only when set)
    show_desktop: bool | None = Field(
        default=None,
        alias="showDesktop",
        description="Whether to show the annotation on desktop. Not saved unless set",
    )

    #: Whether to show the annotation on mobile (written only when set)
    show_mobile: bool | None = Field(
        default=None,
        alias="showMobile",
        description="Whether to show the annotation on mobile. Not saved unless set",
    )

    #: Whether Datawrapper marked the annotation valid (written only when set)
    is_valid: bool | None = Field(
        default=None,
        alias="isValid",
        description="Whether Datawrapper marked the annotation valid. Not saved unless set",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with the settings above written only
            when they are set.

        Examples:
            >>> "isValid" in RangePlotRangeAnnotation(x0=1, x1=2).serialize_model()
            False
        """
        result = super().serialize_model()
        if self.id is not None:
            result["id"] = self.id
        if self.y_axis is not None:
            writable_section(result, "position")["yAxis"] = self.y_axis
        if self.show_desktop is not None:
            result["showDesktop"] = self.show_desktop
        if self.show_mobile is not None:
            result["showMobile"] = self.show_mobile
        if self.is_valid is not None:
            result["isValid"] = self.is_valid
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Read range plot range annotations as Datawrapper stores them.

        Args:
            api_data: The ``range-annotations`` setting, either a dictionary
                keyed by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``RangePlotRangeAnnotation``
            objects.

        Examples:
            >>> RangePlotRangeAnnotation.deserialize_model(
            ...     [{"position": {"x0": 1, "x1": 2, "yAxis": "y"}, "isValid": True}]
            ... )[0]["isValid"]
            True
        """
        if not api_data:
            return []
        result = ArrowRangeAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        for anno_dict, original in zip(result, originals, strict=True):
            reader = SettingsReader(original)
            position = reader.section("position")
            if position.has("yAxis"):
                anno_dict["yAxis"] = position.get("yAxis")
            for key in ("showDesktop", "showMobile", "isValid"):
                if reader.has(key):
                    anno_dict[key] = reader.get(key)
        return result


class RangePlot(
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GroupByColumnMixin,
    BaseChart,
):
    """A class for the Datawrapper API's range plot.

    A range plot draws one row for each item, with a dot at the start value, a dot
    at the end value and a bold line between them. Annotations use
    ``RangePlotTextAnnotation`` and ``RangePlotRangeAnnotation``, which place text and
    ranges by group and row instead of by a y position.

    Examples:
        >>> chart = RangePlot(
        ...     title="Pay gap",
        ...     data=[{"Degree": "BA", "Women": 60, "Men": 80}],
        ...     start_column="Women",
        ...     end_column="Men",
        ... )
        >>> chart.chart_type
        'd3-range-plot'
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
                    "chart-type": "d3-range-plot",
                    "title": "Median pay by degree",
                    "source_name": "Census Bureau",
                    "data": [
                        {"Degree": "High school", "Women": 38000, "Men": 50000},
                        {"Degree": "Bachelor's", "Women": 62000, "Men": 82000},
                        {"Degree": "Master's", "Women": 78000, "Men": 100000},
                    ],
                    "start_column": "Women",
                    "end_column": "Men",
                    "range_color": "gradient",
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-range-plot"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-range-plot",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Customize ranges
    #

    #: The color of the start dots, a palette index or a color
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of the start dots, a palette index or a color",
    )

    #: The color of the end dots, a palette index or a color (written only when set)
    base_color2: str | int | None = Field(
        default=None,
        alias="base-color2",
        description=(
            "The color of the end dots, a palette index or a color. Datawrapper's "
            "definition says 3, but a chart with nothing saved draws a different "
            "color, so it is not saved unless set"
        ),
    )

    #: How the line between the dots is colored
    range_color: Literal["fixed", "gradient", "highest", "lowest"] = Field(
        default="fixed",
        alias="range-color",
        description=(
            "How the line between the dots is colored: one fixed color, a gradient "
            "from the start color to the end color, or the color of the higher or "
            "lower end"
        ),
    )

    #: The color of the line when ``range_color`` is ``"fixed"``
    fixed_range_color: str | int = Field(
        default="#cccccc",
        alias="fixed-range-color",
        description='The color of the line when "range_color" is "fixed"',
    )

    #: A color for the end of the range, written only when set
    range_end_color: str | None = Field(
        default=None,
        alias="range-end-color",
        description="A color for the end of the range. Left out unless set",
    )

    #: Whether to bold the lines and labels of the highlighted rows
    highlight_range: bool = Field(
        default=False,
        alias="highlight-range",
        description="Whether to emphasize the range lines",
    )

    #: Whether to draw a dot or line at each end of the range
    show_range_ends: bool = Field(
        default=True,
        description="Whether to draw a mark at each end of the range",
    )

    #: The shape of the mark at each end of the range
    range_end_shape: Literal["circle", "line"] = Field(
        default="circle",
        description="The shape of the mark at each end of the range",
    )

    #: A mapping of column names to colors
    color_category: dict[str, str] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of column names to colors",
    )

    #: Whether to show the color key
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether to show the color key",
    )

    #: Where the color key puts its first label
    legend_type: str = Field(
        default="labelFirstRange",
        alias="legendType",
        description="How the color key and the first range's labels are laid out",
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
    sort_by: Literal["start", "end", "diff"] = Field(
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
        default="0,0.[00]",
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
    label_alignment: Literal["left", "right", "direct"] = Field(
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
    axis_label_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="axis-label-format",
        description="The format of the axis labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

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
            >>> RangePlot(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> RangePlot(title="t", replace_flags="1x1")._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if not flags["enabled"]:
            flags["style"] = "4x3"
        return flags

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[RangePlotTextAnnotation | JsonObject]
    ) -> list[RangePlotTextAnnotation]:
        """Turn dictionaries into ``RangePlotTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``RangePlotTextAnnotation``.

        Returns:
            The annotations, all as ``RangePlotTextAnnotation`` objects.
        """
        return [
            RangePlotTextAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[RangePlotRangeAnnotation | JsonObject]
    ) -> list[RangePlotRangeAnnotation]:
        """Turn dictionaries into ``RangePlotRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or an ``RangePlotRangeAnnotation``.

        Returns:
            The annotations, all as ``RangePlotRangeAnnotation`` objects.
        """
        return [
            RangePlotRangeAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    #: The type of range on the x-axis
    range_extent: Literal["nice", "custom", "data"] = Field(
        default="nice",
        alias="range-extent",
        description="The type of range on the x-axis",
    )

    #: The column that ranges should start at
    start_column: str | None = Field(
        default=None,
        description="The column that ranges should start at",
    )

    #: The column that ranges should end at
    end_column: str | None = Field(
        default=None,
        description="The column that ranges should end at",
    )

    #: The column to label by
    label_column: str | None = Field(
        default=None,
        description="The column to label by",
    )

    #: The column to group ranges by
    groups_column: str | None = Field(
        default=None,
        description="The column to group ranges by",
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
                "base-color": self.base_color,
                "range-color": self.range_color,
                "fixed-range-color": self.fixed_range_color,
                "highlight-range": self.highlight_range,
                "range-ends": {
                    "enabled": self.show_range_ends,
                    "shape": self.range_end_shape,
                },
                "show-color-key": self.show_color_key,
                "legendType": self.legend_type,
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
                "replace-flags": self._serialize_replace_flags(),
                **self._serialize_annotations(
                    text_annotation_class=RangePlotTextAnnotation,
                    range_annotation_class=RangePlotRangeAnnotation,
                ),
            }
        )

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

        if self.base_color2 is not None:
            visualize["base-color2"] = self.base_color2
        if self.range_end_color is not None:
            visualize["range-end-color"] = self.range_end_color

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
        """Parse Datawrapper API response including range plot specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the RangePlot model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        axes = metadata.section("axes")
        sort_range = visualize.section("sort-range")
        range_ends = visualize.section("range-ends")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        # Datawrapper may save a lone grid line as a number, so the text of
        # whatever is there is read.
        grid_lines = visualize.get("custom-grid-lines")

        # A palette index (a number) or a color (text)
        base_color2 = visualize.get_str("base-color2")
        if base_color2 is None:
            base_color2 = visualize.get_int("base-color2")
        fixed_range_color = visualize.get_str("fixed-range-color")
        if fixed_range_color is None:
            fixed_range_color = visualize.get_int("fixed-range-color")

        init_data.update(
            drop_none(
                {
                    # Customize ranges
                    "base_color2": base_color2,
                    "range_color": visualize.get_str("range-color"),
                    "fixed_range_color": fixed_range_color,
                    "range_end_color": visualize.get_str("range-end-color"),
                    "highlight_range": visualize.get_bool("highlight-range"),
                    "show_range_ends": range_ends.get_bool("enabled"),
                    "range_end_shape": range_ends.get_str("shape"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "legend_type": visualize.get_str("legendType"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "base_color": base_color,
                    # Labels & formatting
                    "range_value_labels": visualize.get_str("range-value-labels"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "label_alignment": visualize.get_str("label-alignment"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    # Axes (Datawrapper saves "no format" as null)
                    "axis_label_format": visualize.get_str("axis-label-format"),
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

        # Sorting & ordering
        init_data["sort_by"] = sort_range.get_str("by", "start")
        init_data["sort_ranges"] = sort_range.get_bool("enabled", False)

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
            init_data["custom_grid_lines"] = _read_grid_lines(str(grid_lines))

        # Settings the shared mixins read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(cls._deserialize_group_by_column(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=RangePlotTextAnnotation,
                range_annotation_class=RangePlotRangeAnnotation,
            )
        )

        return init_data
