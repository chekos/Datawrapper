from collections.abc import Sequence
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import (
    DateFormat,
    GridLabelAlign,
    GridLabelPosition,
    NumberFormat,
    PlotHeightMode,
    ValueLabelDisplay,
    ValueLabelPlacement,
)
from .models import (
    AnnotationsMixin,
    ColorByColumnMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    GridFormatMixin,
)
from .models.range_annotations import RangeAnnotation
from .models.settings import (
    InitData,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import TextAnnotation
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import (
    ColorCategory,
    PlotHeight,
    ValueLabels,
)


class GroupedColumnTextAnnotation(TextAnnotation):
    """A text annotation on a grouped column chart.

    Datawrapper saves these annotations as a list, with each ``id`` inside its
    entry, and says which y axis the position is measured on (``yAxis``).

    Examples:
        >>> note = GroupedColumnTextAnnotation(
        ...     text="Big jump", x="1.2", y="85", y_axis="y"
        ... )
        >>> note.serialize_model()["position"]
        {'x': '1.2', 'y': '85', 'yAxis': 'y'}
    """

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with its ``id`` if it has one and
            ``yAxis`` inside ``position`` if it was set.

        Examples:
            >>> GroupedColumnTextAnnotation(text="Hi", x=1, y=2).serialize_model()[
            ...     "position"
            ... ]
            {'x': 1, 'y': 2}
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
        """Read grouped column text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``GroupedColumnTextAnnotation``
            objects.

        Examples:
            >>> GroupedColumnTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "y": 2, "yAxis": "y"}}]
            ... )[0]["yAxis"]
            'y'
        """
        if not api_data:
            return []
        base_result = TextAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        result = []
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = SettingsReader(original).section("position")
            if position.has("yAxis"):
                anno_dict["yAxis"] = position.get("yAxis")
            result.append(anno_dict)
        return result


class GroupedColumnRangeAnnotation(RangeAnnotation):
    """A range or line annotation on a grouped column chart.

    Datawrapper saves these as a list with each ``id`` inside its entry, says
    which y axis the position is measured on (``yAxis``), and can fill a range
    with a striped ``pattern``.

    Examples:
        >>> note = GroupedColumnRangeAnnotation(x0=1, x1=2, y_axis="y")
        >>> note.serialize_model()["position"]
        {'x0': 1, 'x1': 2, 'yAxis': 'y'}
    """

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    #: The stripes that fill the range (``type``, ``width`` and ``gap``)
    pattern: JsonObject | None = Field(
        default=None,
        description="The stripes that fill the range, with a type, a width and a gap",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with its ``id`` if it has one, its
            ``pattern`` if it has one and ``yAxis`` inside ``position`` if set.

        Examples:
            >>> GroupedColumnRangeAnnotation(x0=1, x1=2).serialize_model()["position"]
            {'x0': 1, 'x1': 2}
        """
        result = super().serialize_model()
        if self.id is not None:
            result["id"] = self.id
        if self.pattern is not None:
            result["pattern"] = self.pattern
        if self.y_axis is not None:
            writable_section(result, "position")["yAxis"] = self.y_axis
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Read grouped column range annotations as Datawrapper stores them.

        Args:
            api_data: The ``range-annotations`` setting, either a dictionary
                keyed by annotation ID or a list.

        Returns:
            A list of dictionaries that can start
            ``GroupedColumnRangeAnnotation`` objects.

        Examples:
            >>> GroupedColumnRangeAnnotation.deserialize_model(
            ...     [{"position": {"x0": 1, "x1": 2, "yAxis": "y"}}]
            ... )[0]["yAxis"]
            'y'
        """
        if not api_data:
            return []
        base_result = RangeAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        result = []
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = SettingsReader(original).section("position")
            if position.has("yAxis"):
                anno_dict["yAxis"] = position.get("yAxis")
            result.append(anno_dict)
        return result


class GroupedColumnChart(
    AnnotationsMixin,
    ColorByColumnMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A grouped column chart: clusters of columns side by side.

    By default each row of the data is one color in the color key and each other
    column is one cluster; set ``transformations={"transpose": True}`` to draw one
    cluster for each row instead.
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
                    "chart-type": "grouped-column-chart",
                    "title": "Gold medals at three Olympics",
                    "source_name": "Olympedia",
                    "data": [
                        {"Games": "1984", "USA": 83, "China": 15},
                        {"Games": "2004", "USA": 36, "China": 32},
                        {"Games": "2024", "USA": 40, "China": 40},
                    ],
                    "series_padding": 40,
                    "show_value_labels": "always",
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["grouped-column-chart"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="grouped-column-chart",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Vertical axis (Y-axis) - chart-specific fields
    #

    #: The labeling of the y grid labels
    y_grid_labels: GridLabelPosition | str = Field(
        default="outside",
        alias="y-grid-labels",
        description="The labeling of the y grid labels",
    )

    #: Which side to put the y-axis labels on
    y_grid_label_align: GridLabelAlign | str = Field(
        default="left",
        alias="y-grid-label-align",
        description="Which side to put the y-axis labels on",
    )

    #
    # Appearance
    #

    #: The base color for the chart (palette index or hex string)
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The base color for the chart (palette index or hex string)",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str | int] = Field(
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

    #: A list of columns to exclude from the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of columns to exclude from the color key",
    )

    #: How to set the plot height
    plot_height_mode: PlotHeightMode | str = Field(
        default="fixed",
        alias="plot-height-mode",
        description="How to set the plot height",
    )

    #: The fixed height of the plot
    plot_height_fixed: int | float = Field(
        default=300,
        alias="plot-height-fixed",
        description="The fixed height of the plot",
    )

    #: The ratio of the plot height
    plot_height_ratio: float = Field(
        default=0.5,
        alias="plot-height-ratio",
        description="The ratio of the plot height",
    )

    #: The space between the groups of columns, as a percentage of the group width
    series_padding: int = Field(
        default=30,
        alias="series-padding",
        description="The space between the groups of columns, as a percentage of the group width",
    )

    #: Whether to draw the horizontal grid lines
    y_grid: bool = Field(
        default=True,
        description="Whether to draw the horizontal grid lines",
    )

    #: The vertical grid lines: off, tick marks or full lines
    x_grid: Literal["off", "ticks", "lines"] = Field(
        default="off",
        description="The vertical grid lines: off, tick marks or full lines",
    )

    #: Whether or not to show the color key
    color_key: bool | JsonObject = Field(
        default=True,
        alias="color-key",
        description="Whether or not to show the color key. Older charts keep a dictionary of series colors here, which is saved as it was read.",
    )

    #: Which series the groups are sorted by when sorting is on
    sort_by: str = Field(
        default="first",
        alias="sort-by",
        description="Which series the groups are sorted by when sorting is on, such as 'first' or 'last'",
    )

    #: Whether to hide value labels that would run into each other (not written unless set)
    value_labels_prevent_overlap: bool | None = Field(
        default=None,
        alias="valueLabels.preventOverlap",
        description="Whether to hide value labels that would run into each other. Not saved unless set.",
    )

    #: Whether or not to sort the columns by their values
    sort_values: bool = Field(
        default=False,
        alias="sort-values",
        description="Whether or not to sort the columns by their values",
    )

    #: Whether or not to reverse the order of the columns
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether or not to reverse the order of the columns",
    )

    #
    # Labels
    #

    #: Whether or not to show the color key above the chart
    show_color_key: bool = Field(
        default=False,
        alias="show-color-key",
        description="Whether or not to show the color key above the chart",
    )

    #: Whether or not to stack the color legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether or not to stack the color legend",
    )

    #: Whether or not to show value labels
    show_value_labels: ValueLabelDisplay | str = Field(
        default="hover",
        alias="show-value-labels",
        description="Whether or not to show value labels",
    )

    #: Whether the labels under the columns are turned to fit ("auto") or kept flat ("off")
    rotate_labels: Literal["auto", "off"] = Field(
        default="auto",
        alias="rotate-labels",
        description="Whether the labels under the columns are turned to fit (auto) or kept flat (off)",
    )

    #: How to format the value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_labels_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-labels-format",
        description="How to format the value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Where to place the value labels
    value_labels_placement: ValueLabelPlacement | str = Field(
        default="outside",
        alias="value-labels-placement",
        description="Where to place the value labels",
    )

    #
    # Annotations
    #

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[GroupedColumnTextAnnotation | JsonObject]
    ) -> list[GroupedColumnTextAnnotation]:
        """Turn dictionaries into ``GroupedColumnTextAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``GroupedColumnTextAnnotation``.

        Returns:
            The annotations, all as ``GroupedColumnTextAnnotation`` objects.
        """
        return [
            GroupedColumnTextAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[GroupedColumnRangeAnnotation | JsonObject]
    ) -> list[GroupedColumnRangeAnnotation]:
        """Turn dictionaries into ``GroupedColumnRangeAnnotation`` objects.

        Args:
            v: Annotations, each a dictionary or a ``GroupedColumnRangeAnnotation``.

        Returns:
            The annotations, all as ``GroupedColumnRangeAnnotation`` objects.
        """
        return [
            GroupedColumnRangeAnnotation.model_validate(item)
            if isinstance(item, dict)
            else item
            for item in v or []
        ]

    check_plot_height_mode = choice_validator("plot_height_mode", enum=PlotHeightMode)
    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_show_value_labels = choice_validator(
        "show_value_labels", enum=ValueLabelDisplay
    )
    check_value_labels_placement = choice_validator(
        "value_labels_placement", enum=ValueLabelPlacement
    )
    check_series_padding = range_validator("series_padding", minimum=0)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    @classmethod
    def _deserialize_grid_config(cls, visualize: JsonObject) -> InitData:
        """Read the grid lines Datawrapper draws for a grouped column chart.

        Datawrapper draws the horizontal grid from ``grid-lines`` and the
        vertical one from ``grid-lines-x``. It hides the horizontal grid only
        when ``grid-lines`` is false, so ``"show"`` (its own default), true and
        any other text all read as on.

        Args:
            visualize: The visualize section from API response

        Returns:
            Dictionary with the ``x_grid`` and ``y_grid`` that were found.

        Examples:
            >>> GroupedColumnChart._deserialize_grid_config(
            ...     {
            ...         "grid-lines-x": {"type": "lines", "enabled": True},
            ...         "grid-lines": False,
            ...     }
            ... )
            {'x_grid': 'lines', 'y_grid': False}
            >>> GroupedColumnChart._deserialize_grid_config(
            ...     {"grid-lines-x": {"type": "ticks", "enabled": False}}
            ... )
            {'x_grid': 'off'}
        """
        reader = SettingsReader(visualize)
        result: InitData = {}
        grid_lines_x = reader.get_dict("grid-lines-x")
        if grid_lines_x is not None:
            grid_x = SettingsReader(grid_lines_x)
            grid_type = grid_x.get_str("type", "")
            result["x_grid"] = (
                grid_type if grid_x.get("enabled") and grid_type else "off"
            )
        if reader.has("grid-lines"):
            result["y_grid"] = reader.get("grid-lines") is not False
        return result

    def _serialize_grid_config(self) -> JsonObject:
        """Write the grid lines the way Datawrapper stores them.

        The horizontal grid is ``grid-lines``: ``"show"`` (Datawrapper's own
        word for on) or false. The vertical grid is ``grid-lines-x``, with the
        kind of line kept as ``"ticks"`` while it is off.

        Returns:
            Dictionary with ``grid-lines`` and ``grid-lines-x``.

        Examples:
            >>> GroupedColumnChart(title="t")._serialize_grid_config()
            {'grid-lines': 'show', 'grid-lines-x': {'type': 'ticks', 'enabled': False}}
            >>> GroupedColumnChart(
            ...     title="t", y_grid=False, x_grid="lines"
            ... )._serialize_grid_config()
            {'grid-lines': False, 'grid-lines-x': {'type': 'lines', 'enabled': True}}
        """
        enabled = self.x_grid != "off"
        return {
            "grid-lines": "show" if self.y_grid else False,
            "grid-lines-x": {
                "type": self.x_grid if enabled else "ticks",
                "enabled": enabled,
            },
        }

    def _serialize_custom_range(self) -> JsonObject:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom range config from the mixin
        result = super()._serialize_custom_range()

        # Rename custom-range-y to custom-range for GroupedColumnChart
        if "custom-range-y" in result:
            result["custom-range"] = result.pop("custom-range-y")

        return result

    @classmethod
    def _deserialize_custom_range(cls, visualize: JsonObject) -> InitData:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-range' (not 'custom-range-y') for Y-axis custom range.

        Args:
            visualize: The visualize section from API response

        Returns:
            The settings found, ready to start the chart.
        """
        # Create a modified visualize dict with renamed field
        modified_visualize = visualize.copy()
        if "custom-range" in modified_visualize:
            modified_visualize["custom-range-y"] = modified_visualize.pop(
                "custom-range"
            )

        # Call the parent deserializer with the modified dict
        return super()._deserialize_custom_range(modified_visualize)

    def _serialize_custom_ticks(self) -> JsonObject:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

        Returns:
            The serialized data as a dictionary.
        """
        # Get the standard custom ticks config from the mixin
        result = super()._serialize_custom_ticks()

        # Rename custom-ticks-y to custom-ticks for GroupedColumnChart
        if "custom-ticks-y" in result:
            result["custom-ticks"] = result.pop("custom-ticks-y")

        return result

    @classmethod
    def _deserialize_custom_ticks(cls, visualize: JsonObject) -> InitData:
        """Override to handle GroupedColumnChart-specific field naming.

        GroupedColumnChart uses 'custom-ticks' (not 'custom-ticks-y') for Y-axis custom ticks.

        Args:
            visualize: The visualize section from API response

        Returns:
            The settings found, ready to start the chart.
        """
        # Create a modified visualize dict with renamed field
        modified_visualize = visualize.copy()
        if "custom-ticks" in modified_visualize:
            modified_visualize["custom-ticks-y"] = modified_visualize.pop(
                "custom-ticks"
            )

        # Call the parent deserializer with the modified dict
        return super()._deserialize_custom_ticks(modified_visualize)

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        # Add chart specific properties
        visualize.update(
            {
                # Horizontal and vertical axis (from mixins)
                **self._serialize_grid_config(),
                **self._serialize_grid_format(),
                **self._serialize_custom_range(),
                **self._serialize_custom_ticks(),
                # Vertical axis (chart-specific)
                "yAxisLabels": {
                    "enabled": self.y_grid_labels != "off",
                    "alignment": self.y_grid_label_align,
                    # Datawrapper keeps its own "outside" while the labels are off
                    "placement": "outside"
                    if self.y_grid_labels == "off"
                    else self.y_grid_labels,
                },
                # Appearance
                "base-color": self.base_color,
                "series-padding": self.series_padding,
                "color-key": self.color_key,
                "sort-by": self.sort_by,
                "color-category": ColorCategory.serialize(
                    self.color_category,
                    self.category_labels,
                    self.category_order,
                    self.exclude_from_color_key,
                ),
                "color-by-column": self._serialize_color_by_column(
                    bool(self.color_category)
                ),
                **PlotHeight.serialize(
                    self.plot_height_mode,
                    self.plot_height_fixed,
                    self.plot_height_ratio,
                ),
                # Labels
                "show-color-key": self.show_color_key,
                "stack-color-legend": self.stack_color_legend,
                "reverse-order": self.reverse_order,
                "sort-values": self.sort_values,
                "rotate-labels": self.rotate_labels,
                **ValueLabels.serialize(
                    show=self.show_value_labels,
                    format_str=self.value_labels_format,
                    placement=self.value_labels_placement,
                    chart_type="column",
                ),
            }
        )
        # The overlap setting lives inside the value labels block written above,
        # and is saved only when set because some published charts lack it.
        if self.value_labels_prevent_overlap is not None:
            writable_section(visualize, "valueLabels")["preventOverlap"] = (
                self.value_labels_prevent_overlap
            )

        visualize.update(
            self._serialize_annotations(
                text_annotation_class=GroupedColumnTextAnnotation,
                range_annotation_class=GroupedColumnRangeAnnotation,
            )
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including column chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the GroupedColumnChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")
        y_axis_labels = visualize.get_dict("yAxisLabels")

        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        # Vertical axis labels: placement when on, "off" when not
        y_grid_labels = None
        y_grid_label_align = None
        if y_axis_labels is not None:
            labels = SettingsReader(y_axis_labels)
            placement = labels.get_str("placement", "outside")
            y_grid_labels = placement if labels.get_bool("enabled", True) else "off"
            y_grid_label_align = labels.get_str("alignment")

        # A plain on/off, or the dictionary of series colors older charts keep
        color_key = visualize.get_bool("color-key")
        if color_key is None:
            color_key = visualize.get_dict("color-key")

        init_data.update(
            drop_none(
                {
                    "y_grid_labels": y_grid_labels,
                    "y_grid_label_align": y_grid_label_align,
                    # Appearance
                    "base_color": base_color,
                    "series_padding": visualize.get_int("series-padding"),
                    "color_key": color_key,
                    "sort_by": visualize.get_str("sort-by"),
                    # The overlap setting lives inside the value labels block
                    "value_labels_prevent_overlap": visualize.section(
                        "valueLabels"
                    ).get_bool("preventOverlap"),
                    # Labels
                    "show_color_key": visualize.get_bool("show-color-key"),
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "reverse_order": visualize.get_bool("reverse-order"),
                    "sort_values": visualize.get_bool("sort-values"),
                    "rotate_labels": visualize.get_str("rotate-labels"),
                }
            )
        )

        # Settings that need their own reader
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))

        # Settings the shared mixins and serializers read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(PlotHeight.deserialize(shared))
        init_data.update(ValueLabels.deserialize(shared, chart_type="column"))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=GroupedColumnTextAnnotation,
                range_annotation_class=GroupedColumnRangeAnnotation,
            )
        )

        return init_data
