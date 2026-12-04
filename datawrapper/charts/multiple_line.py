from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from .base import BaseChart
from .enums import (
    DateFormat,
    GridDisplay,
    GridLabelAlign,
    GridLabelPosition,
    LineInterpolation,
    NumberFormat,
    SymbolDisplay,
    SymbolShape,
    SymbolStyle,
)
from .line import AreaFill
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.validators import choice_validator, pair_validator, range_validator
from .multiple_column import (
    MultipleColumnPanel,
    MultipleColumnRangeAnnotation,
    MultipleColumnTextAnnotation,
)
from .serializers import (
    ColorCategory,
    ModelListSerializer,
)


class MultipleLineTextAnnotation(MultipleColumnTextAnnotation):
    """A text annotation on a multiple lines chart.

    It is a :class:`MultipleColumnTextAnnotation` (it can name the ``plot``, or
    panel, it belongs to) that also keeps its ``id`` and the ``y_axis`` Datawrapper
    saves with it, because Datawrapper stores these annotations as a list with
    each ``id`` inside the entry.

    Examples:
        >>> note = MultipleLineTextAnnotation(text="Hi", x=1, y=2, plot="Oslo")
        >>> note.serialize_model()["position"]
        {'x': 1, 'y': 2, 'plot': 'Oslo'}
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
            The annotation as a dictionary, with its ``id`` and the ``yAxis``
            inside ``position`` when they are set.

        Examples:
            >>> MultipleLineTextAnnotation(
            ...     id="a1", text="Hi", x=1, y=2, y_axis="y"
            ... ).serialize_model()["id"]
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
        """Read multiple lines text annotations as Datawrapper stores them.

        Args:
            api_data: The ``text-annotations`` setting, either a dictionary keyed
                by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``MultipleLineTextAnnotation``
            objects.

        Examples:
            >>> MultipleLineTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "y": 2, "yAxis": "y"}}]
            ... )[0]["yAxis"]
            'y'
        """
        if not api_data:
            return []
        base_result = MultipleColumnTextAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        for anno_dict, original in zip(base_result, originals, strict=True):
            position = SettingsReader(original).section("position")
            if position.has("yAxis"):
                anno_dict["yAxis"] = position.get("yAxis")
        return base_result


class MultipleLineRangeAnnotation(MultipleColumnRangeAnnotation):
    """A range or line annotation on a multiple lines chart.

    It is a :class:`MultipleColumnRangeAnnotation` (it can name the ``plot``, or
    panel, it belongs to) that also keeps the ``id``, ``y_axis``, ``show_mobile``,
    ``show_desktop`` and ``is_valid`` values Datawrapper saves with it. The last
    four are only written when they are set.

    Examples:
        >>> note = MultipleLineRangeAnnotation(type="x", x0="2019", x1="2020")
        >>> note.serialize_model()["position"]
        {'x0': '2019', 'x1': '2020'}
    """

    #: Which y axis the annotation is measured on
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'",
    )

    #: Whether the annotation shows on mobile layouts
    show_mobile: bool | None = Field(
        default=None,
        alias="showMobile",
        description="Whether the annotation shows on mobile layouts",
    )

    #: Whether the annotation shows on desktop layouts
    show_desktop: bool | None = Field(
        default=None,
        alias="showDesktop",
        description="Whether the annotation shows on desktop layouts",
    )

    #: Whether Datawrapper's editor found the annotation valid
    is_valid: bool | None = Field(
        default=None,
        alias="isValid",
        description="Whether Datawrapper's editor found the annotation valid",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to the format Datawrapper stores.

        Returns:
            The annotation as a dictionary, with its ``id``, ``showMobile``,
            ``showDesktop`` and ``isValid`` and the ``yAxis`` inside ``position``
            when they are set.

        Examples:
            >>> MultipleLineRangeAnnotation(
            ...     type="x", x0="2019", x1="2020", show_mobile=False
            ... ).serialize_model()["showMobile"]
            False
        """
        result = super().serialize_model()
        if self.id is not None:
            result["id"] = self.id
        if self.show_mobile is not None:
            result["showMobile"] = self.show_mobile
        if self.show_desktop is not None:
            result["showDesktop"] = self.show_desktop
        if self.is_valid is not None:
            result["isValid"] = self.is_valid
        if self.y_axis is not None:
            writable_section(result, "position")["yAxis"] = self.y_axis
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Read multiple lines range annotations as Datawrapper stores them.

        Args:
            api_data: The ``range-annotations`` setting, either a dictionary
                keyed by annotation ID or a list.

        Returns:
            A list of dictionaries that can start ``MultipleLineRangeAnnotation``
            objects. A list entry keeps the ``id`` it was saved with.

        Examples:
            >>> MultipleLineRangeAnnotation.deserialize_model(
            ...     [{"id": "a1", "position": {"x0": "2019", "x1": "2020"}}]
            ... )[0]["id"]
            'a1'
        """
        if not api_data:
            return []
        result = MultipleColumnRangeAnnotation.deserialize_model(api_data)
        originals = list(api_data.values()) if isinstance(api_data, dict) else api_data
        for anno_dict, original in zip(result, originals, strict=True):
            reader = SettingsReader(original)
            if isinstance(api_data, list):
                saved_id = reader.get_str("id")
                if saved_id is not None:
                    anno_dict["id"] = saved_id
            position = reader.section("position")
            if position.has("yAxis"):
                anno_dict["yAxis"] = position.get("yAxis")
        return result


class MultipleLineAreaFill(BaseModel):
    """The area fill under every line of a :class:`MultipleLineChart`.

    Datawrapper saves this as the ``areaFill`` setting. The fill is drawn from
    each line down to the ``to`` value (by default the zero baseline, or the
    name of another column to fill the space between two lines).

    Unknown extra fields are kept so new Datawrapper options survive a round trip.

    Examples:
        >>> MultipleLineAreaFill(enabled=True, opacity=0.5).serialize_model()["enabled"]
        True
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        extra="allow",
    )

    #: Whether the area under each line is filled
    enabled: bool = Field(
        default=False,
        description="Whether the area under each line is filled",
    )

    #: Where the fill reaches to: the zero baseline or the name of a column
    to: str = Field(
        default="--zero-baseline--",
        description="Where the fill reaches to: '--zero-baseline--' or the name of a column",
    )

    #: The fill color (hex string or palette index). Left out unless set.
    color: str | int | None = Field(
        default=None,
        description="The fill color (hex string or palette index)",
    )

    #: How see-through the fill is, from 0 to 1
    opacity: int | float = Field(
        default=0.3,
        description="How see-through the fill is, from 0 to 1",
    )

    #: Whether each fill takes the color of its line
    use_line_color: bool = Field(
        default=False,
        alias="useLineColor",
        description="Whether each fill takes the color of its line",
    )

    #: The fill color below the baseline when mixed colors are on
    color_negative: str | int = Field(
        default="#E31A1C",
        alias="colorNegative",
        description="The fill color below the baseline when use_mixed_colors is on",
    )

    #: Whether the fill changes color below the baseline
    use_mixed_colors: bool = Field(
        default=False,
        alias="useMixedColors",
        description="Whether the fill changes color below the baseline",
    )

    check_opacity = range_validator("opacity", minimum=0, maximum=1)

    def serialize_model(self) -> JsonObject:
        """Serialize the fill to the shape Datawrapper stores.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> MultipleLineAreaFill().serialize_model()["to"]
            '--zero-baseline--'
        """
        serialized: JsonObject = self.model_dump(by_alias=True, exclude_none=True)
        return serialized


class MultipleLineSymbols(BaseModel):
    """The point symbols drawn on the lines of a :class:`MultipleLineChart`.

    Datawrapper saves this as the ``symbols`` setting. Unknown extra fields are
    kept so new Datawrapper options survive a round trip.

    Examples:
        >>> MultipleLineSymbols(enabled=True, shape="square").serialize_model()["shape"]
        'square'
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        extra="allow",
    )

    #: Whether symbols are drawn
    enabled: bool = Field(default=False, description="Whether symbols are drawn")

    #: Where the symbols are drawn: on every point, the first, the last or both ends
    on: SymbolDisplay | str = Field(
        default="both",
        description="Where the symbols are drawn",
    )

    #: Whether the symbols are also drawn on the repeated background lines
    on_repeated_lines: bool = Field(
        default=True,
        alias="onRepeatedLines",
        description="Whether the symbols are also drawn on the repeated background lines",
    )

    #: How see-through the symbols are, from 0 to 1
    opacity: int | float = Field(
        default=1,
        description="How see-through the symbols are, from 0 to 1",
    )

    #: The shape of the symbols
    shape: SymbolShape | str = Field(
        default="circle",
        description="The shape of the symbols",
    )

    #: The size of the symbols
    size: int | float = Field(
        default=3.5,
        description="The size of the symbols",
    )

    #: Whether the symbols are filled or hollow
    style: SymbolStyle | str = Field(
        default="fill",
        description="Whether the symbols are filled or hollow",
    )

    check_opacity = range_validator("opacity", minimum=0, maximum=1)

    def serialize_model(self) -> JsonObject:
        """Serialize the symbols to the shape Datawrapper stores.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> MultipleLineSymbols().serialize_model()["size"]
            3.5
        """
        serialized: JsonObject = self.model_dump(
            by_alias=True, exclude_none=True, mode="json"
        )
        return serialized


class MultipleLineChart(
    CategoryLabelsOrderMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    AnnotationsMixin,
    BaseChart,
):
    """A base class for the Datawrapper API's multiple lines chart.

    The multiple lines chart draws one small line chart (a panel) for each
    data column. Panels and annotations reuse the multiple columns chart's
    :class:`MultipleColumnPanel`, because the two charts save panels the same
    way. Annotations use :class:`MultipleLineTextAnnotation` and
    :class:`MultipleLineRangeAnnotation`, which can name the panel (or "plot")
    they belong to.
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
                    "chart-type": "multiple-lines",
                    "title": "Regional Sales Comparison",
                    "data": [
                        {"Year": 2020, "North": 100, "South": 90, "East": 80},
                        {"Year": 2021, "North": 110, "South": 95, "East": 85},
                        {"Year": 2022, "North": 120, "South": 100, "East": 90},
                        {"Year": 2023, "North": 130, "South": 105, "East": 95},
                    ],
                    "grid_column": 3,
                    "grid_row_height": 140,
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["multiple-lines"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="multiple-lines",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #: Panels configuration
    panels: list[MultipleColumnPanel] = Field(
        default_factory=list,
        description="Panel configurations for the chart",
    )

    @field_validator("panels", mode="before")
    @classmethod
    def convert_panels(
        cls,
        value: (
            dict[str, MultipleColumnPanel | JsonObject]
            | Sequence[MultipleColumnPanel | JsonObject]
            | None
        ),
    ) -> list[MultipleColumnPanel]:
        """Convert API and list panel inputs to MultipleColumnPanel objects.

        Accepts both the Datawrapper API's keyed dictionary shape and a list of
        dictionaries.

        Args:
            value: The panels, keyed by column name or as a list.

        Returns:
            The panels as a list of MultipleColumnPanel objects.

        Raises:
            TypeError: If the input is not valid.
        """
        if not value:
            return []

        if isinstance(value, dict):
            result = []
            for column, panel in value.items():
                if isinstance(panel, MultipleColumnPanel):
                    result.append(panel.model_copy(update={"column": column}))
                elif isinstance(panel, dict):
                    panel_data = {**panel, "column": column}
                    result.append(MultipleColumnPanel.model_validate(panel_data))
                else:
                    raise TypeError(
                        "panels keyed-dict values must be MultipleColumnPanel "
                        f"or dict instances, got {type(panel).__name__}"
                    )
            return result

        result = []
        for item in value:
            if isinstance(item, MultipleColumnPanel):
                result.append(item)
            elif isinstance(item, dict):
                result.append(MultipleColumnPanel.model_validate(item))
            else:
                raise TypeError(
                    "panels list items must be MultipleColumnPanel or dict "
                    f"instances, got {type(item).__name__}"
                )
        return result

    #
    # Layout
    #

    #: Fixed vs auto layout. If minimumWidth is selected it's auto layout
    grid_layout: Literal["fixedCount", "minimumWidth"] = Field(
        default="fixedCount",
        alias="grid-layout",
        description="Fixed vs auto layout",
    )

    #: How the panels are laid out on desktop
    grid_column: int = Field(
        default=4,
        alias="grid-column",
        description="How the panels are laid out on desktop",
    )

    #: How the panels are laid out on mobile
    grid_column_mobile: int = Field(
        default=2,
        alias="grid-column-mobile",
        description="How the panels are laid out on mobile",
    )

    #: How the panels are laid out - only changed if layout is not fixedCount
    grid_column_width: int = Field(
        default=200,
        alias="grid-column-width",
        description="Minimum width for auto layout",
    )

    #: Height of rows
    grid_row_height: int = Field(
        default=140,
        alias="grid-row-height",
        description="Height of rows",
    )

    #: How the height of the rows is set: a fixed height or a ratio of the panel width
    grid_row_height_mode: Literal["fixed", "ratio"] = Field(
        default="fixed",
        alias="gridRowHeightMode",
        description="How the height of the rows is set: a fixed height (grid_row_height) or a ratio of the panel width (grid_row_height_ratio)",
    )

    #: The height of rows as a ratio of the panel width, used when the mode is "ratio"
    grid_row_height_ratio: int | float = Field(
        default=1,
        alias="gridRowHeightRatio",
        description="The height of rows as a ratio of the panel width, used when grid_row_height_mode is ratio",
    )

    #: Whether each panel gets its own y axis scale
    independent_y_scales: bool = Field(
        default=False,
        alias="independentYScales",
        description="Whether each panel gets its own y axis scale instead of one shared scale",
    )

    #: Whether the independent y axis scales are rounded to tidy numbers
    independent_y_scales_rounded: bool = Field(
        default=True,
        description="Whether the independent y axis scales are rounded to tidy numbers. Only matters when independent_y_scales is on.",
    )

    #: Whether to color the panel titles like the lines
    color_panel_titles: bool = Field(
        default=False,
        alias="colorPanelTitles",
        description="Whether to color the panel titles like the lines",
    )

    #: The position of each panel, keyed by column name
    panel_sort_indexes: dict[str, int] = Field(
        default_factory=dict,
        alias="panelSortIndexes",
        description="The position of each panel, keyed by column name. Lower numbers come first.",
    )

    #: Sort of the panels
    sort: bool = Field(
        default=False,
        description="Whether to sort the panels",
    )

    #: Whether to sort the panels in reverse order
    sort_reverse: bool = Field(
        default=False,
        alias="sort-reverse",
        description="Whether to sort the panels in reverse order",
    )

    #: How to sort the panels
    sort_by: Literal["start", "end", "range", "diff", "change", "title"] = Field(
        default="end",
        alias="sort-by",
        description="How to sort the panels",
    )

    #: How the data columns are read: one column per line ("wide") or detected ("auto")
    dataset_type: str | None = Field(
        default=None,
        alias="datasetType",
        description="How the data columns are read: one column per line (wide) or detected (auto). Left out unless set.",
    )

    #
    # Horizontal axis
    #

    #: Show the x axis labels on every panel instead of only the bottom row
    x_grid_label_all: bool = Field(
        default=False,
        alias="x-grid-label-all",
        description="Show the x axis labels on every panel instead of only the bottom row",
    )

    #
    # Vertical axis
    #

    #: The labeling of the y grid labels
    y_grid_labels: GridLabelPosition | str = Field(
        default="inside",
        alias="y-grid-labels",
        description="The labeling of the y grid labels",
    )

    #: Which side to put the y-axis labels on
    y_grid_label_align: GridLabelAlign | str = Field(
        default="left",
        alias="y-grid-label-align",
        description="Which side to put the y-axis labels on",
    )

    #: Show the y axis labels on every panel instead of only the first column
    y_grid_label_all: bool = Field(
        default=False,
        alias="y-grid-label-all",
        description="Show the y axis labels on every panel instead of only the first column",
    )

    #: The scale of the y axis
    scale_y: Literal["linear", "log"] = Field(
        default="linear",
        alias="scale-y",
        description="The scale of the y axis",
    )

    #
    # Lines
    #

    #: The base color for the chart (palette index or hex string)
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The base color for the chart (palette index or hex string)",
    )

    #: A mapping of line names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of line names to colors (hex strings or palette indexes)",
    )

    #: A list of columns to exclude from the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of columns to exclude from the color key",
    )

    #: The interpolation method to use when drawing lines
    interpolation: LineInterpolation | str = Field(
        default="linear",
        description="The interpolation method to use when drawing lines",
    )

    #: Settings for individual lines, keyed by column name, in the shape Datawrapper saves them
    lines: dict[str, JsonObject] = Field(
        default_factory=dict,
        description="Settings for individual lines, keyed by column name, in the shape Datawrapper saves them (for example title, width, symbols or repeat)",
    )

    #: The point symbols on the lines
    symbols: MultipleLineSymbols = Field(
        default_factory=MultipleLineSymbols,
        description="The point symbols on the lines",
    )

    #: The fill under the lines
    area_fill: MultipleLineAreaFill = Field(
        default_factory=MultipleLineAreaFill,
        alias="areaFill",
        description="The fill under the lines",
    )

    #: Custom fills between two lines
    custom_area_fills: list[
        Annotated[AreaFill | JsonObject, Field(union_mode="left_to_right")]
    ] = Field(
        default_factory=list,
        alias="custom-area-fills",
        description="Custom fills between two lines",
    )

    check_interpolation = choice_validator("interpolation", enum=LineInterpolation)
    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay, allow_bool=True)
    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_grid_columns = range_validator("grid_column", "grid_column_mobile", minimum=1)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[MultipleLineTextAnnotation | JsonObject]
    ) -> list[MultipleLineTextAnnotation]:
        """Convert dict annotations to MultipleLineTextAnnotation instances.

        This ensures that when annotations are passed as dicts, they are converted
        to the proper annotation class so that serialize_model() includes the plot field.

        Args:
            v: The text annotations, as objects or dictionaries.

        Returns:
            The annotations as MultipleLineTextAnnotation objects.
        """
        if not v:
            return []

        result = []
        for item in v:
            if isinstance(item, dict):
                result.append(MultipleLineTextAnnotation.model_validate(item))
            else:
                result.append(item)
        return result

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[MultipleLineRangeAnnotation | JsonObject]
    ) -> list[MultipleLineRangeAnnotation]:
        """Convert dict annotations to MultipleLineRangeAnnotation instances.

        This ensures that when annotations are passed as dicts, they are converted
        to the proper annotation class so that serialize_model() includes the plot field.

        Args:
            v: The range annotations, as objects or dictionaries.

        Returns:
            The annotations as MultipleLineRangeAnnotation objects.
        """
        if not v:
            return []

        result = []
        for item in v:
            if isinstance(item, dict):
                result.append(MultipleLineRangeAnnotation.model_validate(item))
            else:
                result.append(item)
        return result

    #
    # Tooltips and labels
    #

    #: Whether or not to show tooltips on hover
    show_tooltips: bool = Field(
        default=True,
        alias="show-tooltips",
        description="Whether or not to show tooltips on hover",
    )

    #: Whether to show tooltips synchronously across all panels
    sync_multiple_tooltips: bool = Field(
        default=True,
        alias="syncMultipleTooltips",
        description="Whether to show tooltips synchronously across all panels",
    )

    #: The format for the x values in tooltips (use DateFormat or a custom format string)
    tooltip_x_format: DateFormat | str | None = Field(
        default=None,
        alias="tooltip-x-format",
        description="The format for the x values in tooltips. Use DateFormat for dates, or provide a custom format string.",
    )

    #: The format for the y-axis values in tooltips (use DateFormat or NumberFormat enum or custom format strings)
    tooltip_number_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="tooltip-number-format",
        description="The format for the y-axis values in tooltips. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to stack the color legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether to stack the color legend",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        visualize_data: JsonObject = {
            # Layout
            "gridLayout": self.grid_layout,
            "gridColumnCount": self.grid_column,
            "gridColumnCountMobile": self.grid_column_mobile,
            "gridColumnMinWidth": self.grid_column_width,
            "gridRowHeightFixed": self.grid_row_height,
            "gridRowHeightMode": self.grid_row_height_mode,
            "gridRowHeightRatio": self.grid_row_height_ratio,
            "independentYScales": {
                "enabled": self.independent_y_scales,
                "rounded": self.independent_y_scales_rounded,
            },
            "colorPanelTitles": self.color_panel_titles,
            "panelSortIndexes": {**self.panel_sort_indexes},
            "sort": {
                "enabled": self.sort,
                "reverse": self.sort_reverse,
                "by": self.sort_by,
            },
            "panels": {panel.column: panel.serialize_model() for panel in self.panels},
            # Horizontal and vertical axis (from mixins)
            **self._serialize_grid_config(),
            **self._serialize_grid_format(),
            **self._serialize_custom_range(),
            **self._serialize_custom_ticks(),
            "xGridLabelAllColumns": self.x_grid_label_all,
            "yGridLabelAllColumns": self.y_grid_label_all,
            "y-grid-labels": self.y_grid_labels,
            "y-grid-label-align": self.y_grid_label_align,
            "scale-y": self.scale_y,
            # Lines
            "base-color": self.base_color,
            "color-category": ColorCategory.serialize(
                self.color_category,
                self.category_labels,
                self.category_order,
                # Only written when set, so existing charts save what they did before.
                self.exclude_from_color_key or None,
            ),
            "interpolation": self.interpolation,
            "lines": {name: {**line} for name, line in self.lines.items()},
            "symbols": self.symbols.serialize_model(),
            "areaFill": self.area_fill.serialize_model(),
            "custom-area-fills": ModelListSerializer.serialize(
                self.custom_area_fills, AreaFill
            ),
            # Tooltips and labels
            "show-tooltips": self.show_tooltips,
            "syncMultipleTooltips": self.sync_multiple_tooltips,
            "tooltip-x-format": self.tooltip_x_format,
            "tooltip-number-format": self.tooltip_number_format,
            "stack-color-legend": self.stack_color_legend,
            # Annotations
            **self._serialize_annotations(
                text_annotation_class=MultipleLineTextAnnotation,
                range_annotation_class=MultipleLineRangeAnnotation,
            ),
        }

        visualize.update(visualize_data)
        # Only written when set: most charts do not save it, and Datawrapper
        # decides for itself ("wide" in its own definition).
        if self.dataset_type is not None:
            visualize["datasetType"] = self.dataset_type
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including multiple lines chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the MultipleLineChart model
        """
        init_data = super().deserialize_model(api_response)

        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        shared = visualize.as_dict()

        # Settings the shared mixins and serializers read
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))

        # Settings this chart reads itself, one area at a time
        init_data.update(cls._read_layout(visualize))
        init_data.update(cls._read_axes(visualize))
        init_data.update(cls._read_lines(visualize))
        init_data.update(cls._read_tooltips_and_labels(visualize))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=MultipleLineTextAnnotation,
                range_annotation_class=MultipleLineRangeAnnotation,
            )
        )

        return init_data

    @classmethod
    def _read_layout(cls, visualize: SettingsReader) -> InitData:
        """Read the panel grid, panels and sorting.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the layout fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> MultipleLineChart._read_layout(
            ...     SettingsReader({"gridColumnCount": 3, "sort": {"enabled": True}})
            ... )["grid_column"]
            3
        """
        init_data: InitData = drop_none(
            {
                "grid_layout": visualize.get_str("gridLayout"),
                "grid_column": visualize.get_int("gridColumnCount"),
                "grid_column_mobile": visualize.get_int("gridColumnCountMobile"),
                "grid_column_width": visualize.get_int("gridColumnMinWidth"),
                "grid_row_height": visualize.get_int("gridRowHeightFixed"),
                "grid_row_height_mode": visualize.get_str("gridRowHeightMode"),
                "grid_row_height_ratio": visualize.get_number("gridRowHeightRatio"),
                "color_panel_titles": visualize.get_bool("colorPanelTitles"),
                "panel_sort_indexes": visualize.get_dict("panelSortIndexes"),
                "dataset_type": visualize.get_str("datasetType"),
            }
        )

        # Datawrapper's own definition saves an object here; older charts save a
        # plain true or false.
        independent = visualize.get("independentYScales")
        if isinstance(independent, dict):
            scales = SettingsReader(independent)
            init_data["independent_y_scales"] = scales.get_bool("enabled", False)
            init_data["independent_y_scales_rounded"] = scales.get_bool("rounded", True)
        elif isinstance(independent, bool):
            init_data["independent_y_scales"] = independent
            # Older charts keep the rounding choice in a separate key.
            rounded = visualize.get_bool("independentYScalesRounded")
            if rounded is not None:
                init_data["independent_y_scales_rounded"] = rounded

        # A missing or odd sort setting means "not sorted"
        sort = visualize.section("sort")
        init_data["sort"] = sort.get_bool("enabled", False)
        init_data["sort_reverse"] = sort.get_bool("reverse", False)
        init_data["sort_by"] = sort.get_str("by", "end")

        # The field validator accepts the API's keyed dict shape
        init_data["panels"] = visualize.get("panels") or {}
        return init_data

    @classmethod
    def _read_axes(cls, visualize: SettingsReader) -> InitData:
        """Read the axis settings.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the axis fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> MultipleLineChart._read_axes(SettingsReader({"scale-y": "log"}))[
            ...     "scale_y"
            ... ]
            'log'
        """
        axes: InitData = drop_none(
            {
                "x_grid_label_all": visualize.get_bool("xGridLabelAllColumns"),
                "y_grid_label_all": visualize.get_bool("yGridLabelAllColumns"),
                "y_grid_labels": visualize.get_str("y-grid-labels"),
                "y_grid_label_align": visualize.get_str("y-grid-label-align"),
                "scale_y": visualize.get_str("scale-y"),
            }
        )
        return axes

    @classmethod
    def _read_lines(cls, visualize: SettingsReader) -> InitData:
        """Read the line colors, interpolation, symbols and area fills.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the line fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> MultipleLineChart._read_lines(SettingsReader({"base-color": 2}))[
            ...     "base_color"
            ... ]
            2
        """
        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data: InitData = drop_none(
            {
                "base_color": base_color,
                "interpolation": visualize.get_str("interpolation"),
                "symbols": visualize.get_dict("symbols"),
                "area_fill": visualize.get_dict("areaFill"),
            }
        )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))

        init_data["lines"] = {
            name: config
            for name, config in visualize.section("lines").as_dict().items()
            if isinstance(config, dict)
        }

        init_data["custom_area_fills"] = [
            AreaFill.model_validate(fill)
            for fill in AreaFill.deserialize_model(visualize.get("custom-area-fills"))
        ]
        return init_data

    @classmethod
    def _read_tooltips_and_labels(cls, visualize: SettingsReader) -> InitData:
        """Read the tooltip and legend settings.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for these fields. Settings that are missing or
            the wrong kind are left out.

        Examples:
            >>> MultipleLineChart._read_tooltips_and_labels(
            ...     SettingsReader({"show-tooltips": False})
            ... )["show_tooltips"]
            False
        """
        init_data: InitData = drop_none(
            {
                "show_tooltips": visualize.get_bool("show-tooltips"),
                "sync_multiple_tooltips": visualize.get_bool("syncMultipleTooltips"),
                "tooltip_x_format": visualize.get_str("tooltip-x-format"),
                "tooltip_number_format": visualize.get_str("tooltip-number-format"),
                "stack_color_legend": visualize.get_bool("stack-color-legend"),
            }
        )
        return init_data
