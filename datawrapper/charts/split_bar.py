from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import DateFormat, NumberFormat, ReplaceFlagsType, ValueLabelAlignment
from .models import AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin
from .models.settings import InitData, SettingsReader, drop_none, writable_section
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


class SplitBarTextAnnotation(TextAnnotation):
    """A text annotation on a split bar chart.

    A split bar chart draws one panel for each data column, so Datawrapper places
    the text with the ``column`` (and ``plot``) it belongs to, a ``row_index`` (the
    row the offset counts from) and a ``row_offset`` (how many rows to move from
    there, negative is up). ``x`` is a position on the value axis.

    Examples:
        >>> note = SplitBarTextAnnotation(
        ...     text="Big jump", x="63.8", column="Women", row_index=4, row_offset=-2
        ... )
        >>> note.serialize_model()["position"]
        {'x': '63.8', 'column': 'Women', 'rowIndex': 4, 'rowOffset': -2}
    """

    #: The y position, not used by the usual stack of rows
    y: int | float | str | None = Field(  # ty: ignore[incompatible-attribute-override]
        default=None,
        description=(
            "The y position. Split bars place text by row index and row "
            "offset instead, so this is usually not set"
        ),
    )

    #: The data column (panel) the annotation sits in
    column: str | None = Field(
        default=None,
        description="The name of the data column (panel) the annotation sits in",
    )

    #: The panel the annotation is drawn in
    plot: str | None = Field(
        default=None,
        description="The name of the panel the annotation is drawn in",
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
            ``position`` holds ``x`` plus the ``y``, ``plot``, ``column``,
            ``rowIndex`` and ``rowOffset`` that were set.

        Examples:
            >>> SplitBarTextAnnotation(text="Hi", x=1, plot="Men").serialize_model()[
            ...     "position"
            ... ]
            {'x': 1, 'plot': 'Men'}
        """
        result = super().serialize_model()
        # Datawrapper saves split bar annotations as a list, with each id inside
        # the entry, so the id is kept (the base class leaves it out because other
        # charts use it as a dictionary key).
        if self.id is not None:
            result["id"] = self.id
        position: JsonObject = {"x": self.x}
        if self.y is not None:
            position["y"] = self.y
        if self.plot is not None:
            position["plot"] = self.plot
        if self.column is not None:
            position["column"] = self.column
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
        """Read split bar text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``SplitBarTextAnnotation``
            objects.

        Examples:
            >>> SplitBarTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "column": "Men"}}]
            ... )[0]["column"]
            'Men'
        """
        if not api_data:
            return []
        base_result = TextAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        result = []
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = SettingsReader(original).section("position")
            for key in ("plot", "column", "rowIndex", "rowOffset"):
                if position.has(key):
                    anno_dict[key] = position.get(key)
            result.append(anno_dict)
        return result


class SplitBarChart(
    AnnotationsMixin, ColorByColumnMixin, GroupByColumnMixin, BaseChart
):
    """A split bar chart: one panel of bars for each data column.

    Each data column after the first gets its own panel, side by side, with the
    bars of every row lined up. With ``mirror_bars`` the first panel is flipped to
    face the second, which makes a population pyramid.

    Examples:
        >>> chart = SplitBarChart(title="Population by age")
        >>> chart.chart_type
        'd3-bars-split'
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
                    "chart-type": "d3-bars-split",
                    "title": "Population by age and sex",
                    "source_name": "Destatis",
                    "source_url": "https://www.destatis.de/",
                    "mirror-bars": True,
                    "data": [
                        {"Age": "0-30", "Men": "20", "Women": "19"},
                        {"Age": "30-60", "Men": "22", "Women": "22"},
                        {"Age": "60-90", "Men": "12", "Women": "15"},
                    ],
                }
            ]
        },
    )

    #: This chart type sizes its own height from its data
    sizes_own_height: ClassVar[bool] = True

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-bars-split"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-bars-split",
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
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors (a hex string, or a palette index)",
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

    #: Whether to shorten the group labels so they take less room
    compact_group_labels: bool = Field(
        default=False,
        alias="compact-group-labels",
        description="Whether to shorten the group labels so they take less room",
    )

    #
    # Panels
    #

    #: Whether each panel gets its own value axis scale
    independent_scales: bool = Field(
        default=False,
        alias="independent-scales",
        description="Whether each panel gets its own value axis scale",
    )

    #: Whether to flip the first panel to face the second (a population pyramid)
    mirror_bars: bool = Field(
        default=False,
        alias="mirror-bars",
        description="Whether to flip the first panel to face the second",
    )

    #: The space between the panels, in pixels
    space_between_cols: int | float | str = Field(
        default=10,
        alias="space-between-cols",
        description=(
            "The space between the panels, in pixels. Datawrapper sometimes "
            "saves it as text, such as '8', and that is kept as it is."
        ),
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
            >>> SplitBarChart(title="t")._serialize_replace_flags()
            {'enabled': False, 'style': '4x3'}
            >>> SplitBarChart(title="t", replace_flags="1x1")._serialize_replace_flags()
            {'enabled': True, 'style': '1x1'}
        """
        flags = ReplaceFlags.serialize(self.replace_flags)
        if not flags["enabled"]:
            flags["style"] = "4x3"
        return flags

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[SplitBarTextAnnotation | JsonObject]
    ) -> list[SplitBarTextAnnotation]:
        """Turn dictionaries into ``SplitBarTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``SplitBarTextAnnotation``.

        Returns:
            The annotations, all as ``SplitBarTextAnnotation`` objects.
        """
        return [
            SplitBarTextAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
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
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties
        visualize.update(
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
                "compact-group-labels": self.compact_group_labels,
                # Panels
                "independent-scales": self.independent_scales,
                "mirror-bars": self.mirror_bars,
                "space-between-cols": self.space_between_cols,
            }
        )

        # These two are saved only when set: Datawrapper's own definition of a new
        # split bar chart does not list them, and some published charts lack them.
        if self.swap_labels is not None:
            visualize["swap-labels"] = self.swap_labels
        if self.show_category_labels is not None:
            visualize["show-category-labels"] = self.show_category_labels

        # Add annotations
        visualize.update(
            self._serialize_annotations(text_annotation_class=SplitBarTextAnnotation)
        )

        # Add axes configuration to metadata
        # (Only the grouping column; the others are chosen by Datawrapper and kept as read.)
        axes_config: JsonObject = {}
        if self.groups_column:
            axes_config["groups"] = self.groups_column

        self._merge_axes(model, axes_config, modelled=("groups",))

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including bar chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the SplitBarChart model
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

        # Datawrapper saves the space between panels as a number or as text
        space_between_cols = visualize.get_number("space-between-cols")
        if space_between_cols is None:
            space_between_cols = visualize.get_str("space-between-cols")

        # Datawrapper may save a lone grid line as a number, so the text of
        # whatever is there is read.
        grid_lines = visualize.get("custom-grid-lines")

        init_data.update(
            drop_none(
                {
                    # Labels
                    "label_alignment": visualize.get_str("label-alignment"),
                    "block_labels": visualize.get_bool("block-labels"),
                    "show_value_labels": visualize.get_bool("show-value-labels"),
                    "value_label_alignment": visualize.get_str("value-label-alignment"),
                    "value_label_format": visualize.get_str("value-label-format"),
                    "value_label_visibility": visualize.get_str(
                        "value-label-visibility"
                    ),
                    "swap_labels": visualize.get_bool("swap-labels"),
                    "date_label_format": visualize.get_str("date-label-format"),
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    # Horizontal axis
                    "force_grid": visualize.get_bool("force-grid"),
                    "tick_position": visualize.get_str("tick-position"),
                    # Appearance
                    "base_color": base_color,
                    "rules": visualize.get_bool("rules"),
                    "thick_bars": visualize.get_bool("thick"),
                    "background": visualize.get_bool("background"),
                    # Sorting and grouping
                    "sort_bars": visualize.get_bool("sort-bars"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "groups_column": axes.get_str("groups"),
                    "show_group_labels": visualize.get_bool("show-group-labels"),
                    "compact_group_labels": visualize.get_bool("compact-group-labels"),
                    # Panels
                    "independent_scales": visualize.get_bool("independent-scales"),
                    "mirror_bars": visualize.get_bool("mirror-bars"),
                    "space_between_cols": space_between_cols,
                    "show_category_labels": visualize.get_bool("show-category-labels"),
                }
            )
        )

        # Settings that need their own reader
        if visualize.has("replace-flags"):
            init_data["replace_flags"] = ReplaceFlags.deserialize(
                visualize.get("replace-flags")
            )
        init_data["custom_range"] = CustomRange.deserialize(
            visualize.get("custom-range")
        )
        if grid_lines:
            # Whole numbers stay ints, other numbers become floats, and text
            # (or a blank entry) is kept as it is instead of raising.
            init_data["custom_grid_lines"] = CustomTicks.deserialize(str(grid_lines))
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))

        # Settings the shared mixins read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(cls._deserialize_group_by_column(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared, text_annotation_class=SplitBarTextAnnotation
            )
        )

        return init_data
