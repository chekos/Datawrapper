from collections.abc import Sequence
from typing import Any, ClassVar, Literal, cast

from pydantic import (
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from datawrapper.charts.models.known_settings import KnownSettings

from .bar import BarOverlay
from .base import BaseChart
from .enums import (
    DateFormat,
    GridDisplay,
    GridLabelAlign,
    GridLabelPosition,
    NumberFormat,
    ValueLabelDisplay,
    ValueLabelPlacement,
)
from .models import (
    AnnotationsMixin,
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
    RangeAnnotation,
    TextAnnotation,
)
from .models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import DictKeyId
from .models.validators import choice_validator, pair_validator, range_validator
from .overlays import deserialize_overlays, serialize_overlays
from .serializers import (
    ColorCategory,
    NegativeColor,
    ValueLabels,
)


class MultipleColumnPanel(KnownSettings):
    """Panel configuration for a :class:`MultipleColumnChart` column.

    Datawrapper stores multiple-column panel settings as a mapping in
    ``metadata.visualize.panels`` where each key is a data column name and each
    value is that panel's configuration. This model keeps the column name as a
    first-class Python attribute while serializing back to the keyed API shape.

    Settings Datawrapper sends that are not listed here are kept when it is saved.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        extra="allow",
    )

    #: The data column this panel configures. Serialized as the API mapping key.
    column: str = Field(
        description="The data column this panel configures",
        min_length=1,
    )

    #: The heading of the panel. When not set, the name of its column is used
    title: str | None = Field(
        default=None,
        description="The heading of the panel. When not set, the name of its column is used",
    )

    #: Whether to show this panel on mobile layouts.
    show_on_mobile: bool | None = Field(
        default=None,
        alias="showOnMobile",
        description="Whether to show this panel on mobile layouts",
    )

    #: Whether to show this panel on desktop layouts.
    show_on_desktop: bool | None = Field(
        default=None,
        alias="showOnDesktop",
        description="Whether to show this panel on desktop layouts",
    )

    #: Whether this panel uses its own number format instead of the chart's
    override_format: bool | None = Field(
        default=None,
        alias="overrideFormat",
        description="Whether this panel uses its own number format instead of the chart's. Needed for append to take effect.",
    )

    #: Text put after every number in this panel, such as a unit like " mm"
    append: str | None = Field(
        default=None,
        description="Text put after every number in this panel, such as a unit like ' mm'. Only used when override_format is on.",
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the panel to the value stored under its column key.

        Returns:
            The serialized data as a dictionary.
        """
        return cast(
            "JsonObject",
            self.model_dump(
                by_alias=True,
                exclude={"column"},
                exclude_none=True,
            ),
        )


class MultipleColumnTextAnnotation(TextAnnotation):
    """Text annotation with additional fields specific to MultipleColumnChart.

    This subclass extends TextAnnotation to support multi-panel charts where
    annotations can be associated with specific plots/panels.

    It adds two fields: ``plot``, the plot/panel the annotation applies to (for
    example "Paris" or "London"), and ``show_in_all_plots``, which says whether to
    show the annotation in every plot (it defaults to False).
    """

    position_keys: ClassVar[tuple[str, ...]] = ("plot",)

    #: Which plot/panel this annotation applies to
    plot: str | None = Field(
        default=None,
        description="Which plot/panel this annotation applies to",
    )

    #: Whether to show this annotation in all plots
    show_in_all_plots: bool = Field(
        default=False,
        alias="showInAllPlots",
        description="Whether to show this annotation in all plots",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block, with ``plot`` when it is set.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> MultipleColumnTextAnnotation(
            ...     text="Hi", x=1, y=2, plot="Oslo"
            ... )._position()
            {'x': 1, 'y': 2, 'plot': 'Oslo'}
        """
        position = super()._position()
        if self.plot is not None:
            position["plot"] = self.plot
        return position

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to API format.

        Extends the base TextAnnotation serialization to include
        ``showInAllPlots`` at the top level, which is always written. ``plot``
        is written inside the position object when it is set.

        Returns:
            Dictionary in Datawrapper API format
        """
        result = super().serialize_model()
        result["showInAllPlots"] = self.show_in_all_plots
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Parse API response to extract MultipleColumnTextAnnotation data.

        Reads like ``TextAnnotation`` (``plot`` is lifted out of ``position``)
        and adds ``show_in_all_plots``, which is False when the entry does not say.

        Args:
            api_data: API response data (dict with UUID keys or list format)

        Returns:
            List of dictionaries that can initialize MultipleColumnTextAnnotation instances

        Examples:
            >>> MultipleColumnTextAnnotation.deserialize_model(
            ...     [{"text": "Hi", "position": {"x": 1, "y": 2, "plot": "Oslo"}}]
            ... )[0]["show_in_all_plots"]
            False
        """
        result = super().deserialize_model(api_data)
        for anno_dict in result:
            anno_dict["show_in_all_plots"] = SettingsReader(anno_dict).get_bool(
                "showInAllPlots", False
            )
        return result


class MultipleColumnRangeAnnotation(RangeAnnotation):
    """Range annotation with additional fields specific to MultipleColumnChart.

    This subclass extends RangeAnnotation to support multi-panel charts where
    annotations can be associated with specific plots/panels.

    It adds two fields: ``plot``, the plot/panel the annotation applies to (for
    example "Paris" or "London"), and ``show_in_all_plots``, which says whether to
    show the annotation in every plot (it defaults to True).
    """

    position_keys: ClassVar[tuple[str, ...]] = ("plot",)

    #: Which plot/panel this annotation applies to
    plot: str | None = Field(
        default=None,
        description="Which plot/panel this annotation applies to",
    )

    #: Whether to show this annotation in all plots
    show_in_all_plots: bool = Field(
        default=True,
        alias="showInAllPlots",
        description="Whether to show this annotation in all plots",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block, with ``plot`` when it is set.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> MultipleColumnRangeAnnotation(x0=1, x1=2, plot="Oslo")._position()
            {'x0': 1, 'x1': 2, 'plot': 'Oslo'}
        """
        position = super()._position()
        if self.plot is not None:
            position["plot"] = self.plot
        return position

    def serialize_model(self) -> JsonObject:
        """Serialize the annotation to API format.

        Extends the base RangeAnnotation serialization to include
        ``showInAllPlots`` at the top level, which is always written. ``plot``
        is written inside the position object when it is set.

        Returns:
            Dictionary in Datawrapper API format
        """
        result = super().serialize_model()
        result["showInAllPlots"] = self.show_in_all_plots
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Parse API response to extract MultipleColumnRangeAnnotation data.

        Reads like ``RangeAnnotation`` (``plot`` is lifted out of ``position``),
        and gives a list entry that carries no ``id`` a temporary one,
        ``temp-<position in the list>``. A list entry that has an ``id`` keeps it.
        A temporary id is never written back.

        Args:
            api_data: API response data (dict with UUID keys or list format)

        Returns:
            List of dictionaries that can initialize MultipleColumnRangeAnnotation instances

        Examples:
            >>> read = MultipleColumnRangeAnnotation.deserialize_model(
            ...     [
            ...         {"position": {"x0": 1, "x1": 2}},
            ...         {"id": "r2", "position": {"x0": 3}},
            ...     ]
            ... )
            >>> [a["id"] for a in read]
            ['temp-0', 'r2']
        """
        result = super().deserialize_model(api_data)
        for index, anno_dict in enumerate(result):
            if anno_dict.get("id") is None:
                anno_dict["id"] = DictKeyId(f"temp-{index}")
            anno_dict["show_in_all_plots"] = SettingsReader(anno_dict).get_bool(
                "showInAllPlots", True
            )
        return result


class MultipleColumnXRangeAnnotation(MultipleColumnRangeAnnotation):
    """A horizontal range annotation for MultipleColumnChart.

    This is a convenience class that automatically sets type="x" and display="range",
    and validates that both x0 and x1 are provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        data.setdefault("type", "x")
        data.setdefault("display", "range")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_x_positions_required(self) -> "MultipleColumnXRangeAnnotation":
        if self.x0 is None or self.x1 is None:
            raise ValueError(
                "MultipleColumnXRangeAnnotation requires both x0 and x1 to be set"
            )
        return self


class MultipleColumnYRangeAnnotation(MultipleColumnRangeAnnotation):
    """A vertical range annotation for MultipleColumnChart.

    This is a convenience class that automatically sets type="y" and display="range",
    and validates that both y0 and y1 are provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        data.setdefault("type", "y")
        data.setdefault("display", "range")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_y_positions_required(self) -> "MultipleColumnYRangeAnnotation":
        if self.y0 is None or self.y1 is None:
            raise ValueError(
                "MultipleColumnYRangeAnnotation requires both y0 and y1 to be set"
            )
        return self


class MultipleColumnXLineAnnotation(MultipleColumnRangeAnnotation):
    """A vertical line annotation for MultipleColumnChart.

    This is a convenience class that automatically sets type="x" and display="line",
    and validates that x0 is provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        data.setdefault("type", "x")
        data.setdefault("display", "line")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_x_position_required(self) -> "MultipleColumnXLineAnnotation":
        if self.x0 is None:
            raise ValueError("MultipleColumnXLineAnnotation requires x0 to be set")
        return self


class MultipleColumnYLineAnnotation(MultipleColumnRangeAnnotation):
    """A horizontal line annotation for MultipleColumnChart.

    This is a convenience class that automatically sets type="y" and display="line",
    and validates that y0 is provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        data.setdefault("type", "y")
        data.setdefault("display", "line")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_y_position_required(self) -> "MultipleColumnYLineAnnotation":
        if self.y0 is None:
            raise ValueError("MultipleColumnYLineAnnotation requires y0 to be set")
        return self


class MultipleColumnChart(
    CategoryLabelsOrderMixin,
    ColorByColumnMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    AnnotationsMixin,
    BaseChart,
):
    """A multiple column chart: one small column chart for each series, side by side.

    Use it to compare the shape of several series that would be crowded in one
    chart. For many dates, use ``MultipleLineChart``. To compare the series with
    each other at each date, use ``GroupedColumnChart``.

    Data: The first column is the x axis, and every other column is a small chart of
    its own, called a panel.

    Note: This chart uses MultipleColumnTextAnnotation and MultipleColumnRangeAnnotation
    for annotations, which extend the base annotation classes with plot-specific fields.
    The parent AnnotationsMixin fields accept these subclasses automatically.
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
                    "chart-type": "multiple-columns",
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
    chart_type: Literal["multiple-columns"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="multiple-columns",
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
        """Convert API and legacy panel inputs to MultipleColumnPanel objects.

        Accepts both the Datawrapper API's keyed dictionary shape and the
        wrapper's historical list-of-dicts shape for backwards compatibility.

        Returns:
            The result.

        Raises:
            TypeError: If the input is not valid.
        """
        if not bool(value):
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

    #: How panels are arranged:
    #: fixedCount (a set number of columns) or minimumWidth (as many columns as fit)
    grid_layout: Literal["fixedCount", "minimumWidth"] = Field(
        default="fixedCount",
        alias="grid-layout",
        description="How panels are arranged: fixedCount (a set number of columns) or minimumWidth (as many columns as fit)",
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

    #: The height of each row of panels, in pixels. Used when grid_row_height_mode
    #: is fixed
    grid_row_height: int = Field(
        default=140,
        alias="grid-row-height",
        description="The height of each row of panels, in pixels. Used when grid_row_height_mode is fixed",
    )

    #: How the height of the rows is set:
    #: a fixed height or a ratio of the panel width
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

    #: Whether to color the panel titles like the columns
    color_panel_titles: bool = Field(
        default=False,
        alias="colorPanelTitles",
        description="Whether to color the panel titles like the columns",
    )

    #: The position of each panel, keyed by column name
    panel_sort_indexes: dict[str, int] = Field(
        default_factory=dict,
        alias="panelSortIndexes",
        description="The position of each panel, keyed by column name. Lower numbers come first.",
    )

    #: Columns to pick out with a label or color, each like {"element":
    #: {"key": "2020", "column": "A"}, "settings": {"showValue": True}}
    highlights: list[JsonObject] = Field(
        default_factory=list,
        description='Columns to pick out with a label or color, each like {"element": {"key": "2020", "column": "A"}, "settings": {"showValue": True}}',
    )

    #: Whether to sort the panels instead of keeping the order of the data.
    #: sort_by picks what they are sorted by
    sort: bool = Field(
        default=False,
        description="Whether to sort the panels instead of keeping the order of the data. sort_by picks what they are sorted by",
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

    #
    # Horizontal axis
    #

    #: Whether to show the labels of the horizontal axis:
    #: on or off
    x_grid_labels: Literal["on", "off"] = Field(
        default="on",
        alias="x-grid-labels",
        description="Whether to show the labels of the horizontal axis: on or off",
    )

    #: Whether every panel gets its own horizontal axis grid:
    #: off, on, ticks or lines
    x_grid_all: GridDisplay | str = Field(
        default="off",
        alias="x-grid-all",
        description="Whether every panel gets its own horizontal axis grid: off, on, ticks or lines",
    )

    #
    # Vertical axis
    #

    #: Where the numbers of the vertical axis go:
    #: outside the plot, inside it (above the grid lines), off (hidden) or auto
    #: (outside when there is room, inside on narrow screens)
    y_grid_labels: GridLabelPosition | str = Field(
        default="inside",
        alias="y-grid-labels",
        description="Where the numbers of the vertical axis go: outside the plot, inside it (above the grid lines), off (hidden) or auto (outside when there is room, inside on narrow screens)",
    )

    #: Which side the numbers of the vertical axis are on:
    #: left or right. The right suits charts where the latest values matter most
    y_grid_label_align: GridLabelAlign | str = Field(
        default="left",
        alias="y-grid-label-align",
        description="Which side the numbers of the vertical axis are on: left or right. The right suits charts where the latest values matter most",
    )

    #: Show the y axis labels in every panel column, not just the leftmost
    y_grid_label_all_columns: bool = Field(
        default=False,
        alias="yGridLabelAllColumns",
        description="Show y-axis labels in every panel column, not just the leftmost. Only shows when y_grid_labels is on.",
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

    #: The negative color to use, if you want one
    negative_color: str | int | None = Field(
        default=None,
        alias="negative-color",
        description="The negative color to use, if you want one (palette index or hex string)",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: A list of columns to exclude from the color key
    exclude_from_color_key: list[str] = Field(
        default_factory=list,
        alias="exclude-from-color-key",
        description="A list of columns to exclude from the color key",
    )

    #: The space between columns, from 0 (as close as possible) to 100 (as far
    #: apart as possible)
    bar_padding: int = Field(
        default=60,
        alias="bar-padding",
        description="The space between columns, from 0 (as close as possible) to 100 (as far apart as possible)",
    )

    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay, allow_bool=True)
    check_x_grid_all = choice_validator("x_grid_all", enum=GridDisplay)
    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_show_value_labels = choice_validator(
        "show_value_labels", enum=ValueLabelDisplay
    )
    check_value_labels_placement = choice_validator(
        "value_labels_placement", enum=ValueLabelPlacement
    )
    check_bar_padding = range_validator("bar_padding", minimum=0)
    check_grid_columns = range_validator("grid_column", "grid_column_mobile", minimum=1)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    @field_validator("text_annotations", mode="before")
    @classmethod
    def convert_text_annotations(
        cls, v: Sequence[MultipleColumnTextAnnotation | JsonObject]
    ) -> list[MultipleColumnTextAnnotation]:
        """Convert dict annotations to MultipleColumnTextAnnotation instances.

        This ensures that when annotations are passed as dicts, they are converted
        to the proper annotation class so that serialize_model() includes the plot field.

        Returns:
            The result.
        """
        if not v:
            return []

        result = []
        for item in v:
            if isinstance(item, dict):
                # Convert dict to MultipleColumnTextAnnotation instance
                result.append(MultipleColumnTextAnnotation.model_validate(item))
            else:
                # Already an instance, keep as is
                result.append(item)
        return result

    @field_validator("range_annotations", mode="before")
    @classmethod
    def convert_range_annotations(
        cls, v: Sequence[MultipleColumnRangeAnnotation | JsonObject]
    ) -> list[MultipleColumnRangeAnnotation]:
        """Convert dict annotations to MultipleColumnRangeAnnotation instances.

        This ensures that when annotations are passed as dicts, they are converted
        to the proper annotation class so that serialize_model() includes the plot field.

        Returns:
            The result.
        """
        if not v:
            return []

        result = []
        for item in v:
            if isinstance(item, dict):
                # Convert dict to MultipleColumnRangeAnnotation instance
                result.append(MultipleColumnRangeAnnotation.model_validate(item))
            else:
                # Already an instance, keep as is
                result.append(item)
        return result

    #
    # Tooltips
    #

    #: Whether to show a box with the values when a reader points at the chart
    show_tooltips: bool = Field(
        default=True,
        alias="show-tooltips",
        description="Whether to show a box with the values when a reader points at the chart",
    )

    #: Whether to show tooltips synchronously across all panels
    sync_multiple_tooltips: bool = Field(
        default=True,
        alias="syncMultipleTooltips",
        description="Whether to show tooltips synchronously across all panels",
    )

    #: The format of the horizontal axis value in tooltips. Use DateFormat for
    #: dates, NumberFormat for numbers or a custom format string. When not set,
    #: the format of the horizontal axis is used
    tooltip_x_format: DateFormat | NumberFormat | str | None = Field(
        default=None,
        alias="tooltip-x-format",
        description="The format of the horizontal axis value in tooltips. Use DateFormat for dates, NumberFormat for numbers or a custom format string. When not set, the format of the horizontal axis is used",
    )

    #: The format for the y-axis values in tooltips (use DateFormat or NumberFormat enum or custom format strings)
    tooltip_number_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="tooltip-number-format",
        description="The format for the y-axis values in tooltips. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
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

    #: Whether or not to stack the color legend vertically instead of side by side
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether or not to stack the color legend vertically instead of side by side",
    )

    #: Whether to flip the order of the columns in every panel, so the last one
    #: comes first
    reverse_order: bool = Field(
        default=False,
        alias="reverse-order",
        description="Whether to flip the order of the columns in every panel, so the last one comes first",
    )

    #: Colored bars or ranges drawn behind or over the columns
    overlays: list[BarOverlay | JsonObject] = Field(
        default_factory=list,
        description="Colored bars or ranges drawn behind or over the columns",
    )

    #: Where the labels under the columns go when some values are negative:
    #: baseline (along the zero line) or bottom (under the whole chart)
    x_grid_alignment: Literal["baseline", "bottom"] = Field(
        default="baseline",
        alias="xGridAlignment",
        description="Where the labels under the columns go when some values are negative: baseline (along the zero line) or bottom (under the whole chart)",
    )

    #: Whether the labels under the columns are turned sideways:
    #: auto (only when they do not fit), on (always) or off (never)
    rotate_labels: Literal["auto", "on", "off"] = Field(
        default="auto",
        alias="rotate-labels",
        description="Whether the labels under the columns are turned sideways: auto (only when they do not fit), on (always) or off (never)",
    )

    #: Whether or not to show value labels
    show_value_labels: ValueLabelDisplay | str = Field(
        default="off",
        alias="show-value-labels",
        description="Whether or not to show value labels",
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

    #: Whether to hide value labels that would run into each other
    value_labels_prevent_overlap: bool = Field(
        default=True,
        alias="valueLabels.preventOverlap",
        description="Whether to hide value labels that would run into each other",
    )

    #: Show label for all panels
    x_grid_label_all: bool = Field(
        default=False,
        alias="x-grid-label-all",
        description="Show label for all panels",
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
            "highlights": [*self.highlights],
            "sort": {
                "enabled": self.sort,
                "reverse": self.sort_reverse,
                "by": self.sort_by,
            },
            # Horizontal and vertical axis (from mixins)
            **self._serialize_grid_config(),
            **self._serialize_grid_format(),
            **self._serialize_custom_range(),
            **self._serialize_custom_ticks(),
            # Horizontal axis (chart-specific)
            "x-grid-labels": self.x_grid_labels,
            "x-grid": self.x_grid_all,
            "grid-lines-x": {
                "type": "" if self.x_grid == "off" else self.x_grid,
                "enabled": self.x_grid != "off",
            },
            # Vertical axis (chart-specific). The y grid itself is the "y-grid"
            # setting written by the grid mixin above; Datawrapper ignores the
            # old "grid-lines" key and the old "yAxisLabels" object for this
            # chart type.
            "y-grid-labels": self.y_grid_labels,
            "y-grid-label-align": self.y_grid_label_align,
            # Appearance
            "base-color": self.base_color,
            "negativeColor": NegativeColor.serialize(self.negative_color),
            "bar-padding": self.bar_padding,
            "color-category": ColorCategory.serialize(
                self.color_category,
                self.category_labels,
                self.category_order,
                # Only written when set, so existing charts save what they did before.
                self.exclude_from_color_key or None,
            ),
            "color-by-column": self._serialize_color_by_column(
                bool(self.color_category)
            ),
            "panels": {panel.column: panel.serialize_model() for panel in self.panels},
            # Tooltips
            "show-tooltips": self.show_tooltips,
            "syncMultipleTooltips": self.sync_multiple_tooltips,
            "tooltip-number-format": self.tooltip_number_format,
            # Labels
            "show-color-key": self.show_color_key,
            **ValueLabels.serialize(
                self.show_value_labels,
                self.value_labels_format,
                placement=self.value_labels_placement,
                chart_type="multiple-column",
                clear_format="value_labels_format" in self.model_fields_set,
            ),
            "xGridLabelAllColumns": self.x_grid_label_all,
            "yGridLabelAllColumns": self.y_grid_label_all_columns,
            "reverse-order": self.reverse_order,
            "overlays": [*serialize_overlays(self.overlays)],
            "rotate-labels": self.rotate_labels,
            # Annotations
            **self._serialize_annotations(
                text_annotation_class=MultipleColumnTextAnnotation,
                range_annotation_class=MultipleColumnRangeAnnotation,
            ),
        }

        visualize.update(visualize_data)

        # Written when changed, already saved, or set on purpose (so a reset is sent)
        if (
            self.x_grid_alignment != "baseline"
            or "xGridAlignment" in visualize
            or "x_grid_alignment" in self.model_fields_set
        ):
            visualize["xGridAlignment"] = self.x_grid_alignment

        # Written when changed, already saved, or set on purpose (so a reset is sent)
        if (
            self.stack_color_legend
            or "stack-color-legend" in visualize
            or "stack_color_legend" in self.model_fields_set
        ):
            visualize["stack-color-legend"] = self.stack_color_legend

        if self.tooltip_x_format is not None:
            visualize["tooltip-x-format"] = self.tooltip_x_format

        # The overlap setting lives inside the value labels block written above
        writable_section(visualize, "valueLabels")["preventOverlap"] = (
            self.value_labels_prevent_overlap
        )

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including multiple column chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the MultipleColumnChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read the visualize section once, then each area with its own helper
        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )
        shared = visualize.as_dict()

        # Settings the shared mixins and serializers read. The grid mixin comes
        # first because ``_read_axes`` overrides ``x_grid`` from ``grid-lines-x``.
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(cls._deserialize_color_by_column(shared))
        init_data.update(ValueLabels.deserialize(shared, chart_type="multiple-column"))

        # Settings this chart reads itself, one area at a time
        init_data.update(cls._read_layout(visualize))
        init_data.update(cls._read_axes(visualize))
        init_data.update(cls._read_colors(visualize))
        init_data.update(cls._read_tooltips_and_labels(visualize))
        init_data.update(
            cls._deserialize_annotations(
                shared,
                text_annotation_class=MultipleColumnTextAnnotation,
                range_annotation_class=MultipleColumnRangeAnnotation,
            )
        )

        return init_data

    @classmethod
    def _read_layout(cls, visualize: SettingsReader) -> InitData:
        """Read the panel grid, panels, sorting and highlights.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the layout fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> MultipleColumnChart._read_layout(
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
                "highlights": visualize.get_list("highlights"),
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

        # Parse sort object (a missing or odd one means "not sorted")
        sort = visualize.section("sort")
        init_data["sort"] = sort.get_bool("enabled", False)
        init_data["sort_reverse"] = sort.get_bool("reverse", False)
        init_data["sort_by"] = sort.get_str("by", "end")

        # Parse panels. The field validator accepts the API's keyed dict shape
        # and converts values to MultipleColumnPanel objects.
        init_data["panels"] = visualize.get("panels") or {}
        return init_data

    @classmethod
    def _read_axes(cls, visualize: SettingsReader) -> InitData:
        """Read the horizontal and vertical axis settings.

        The y-axis labels are in two places. The ``y-grid-labels`` keys are what
        Datawrapper reads, and the old ``yAxisLabels`` object is only used when
        those keys are missing.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the axis fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> MultipleColumnChart._read_axes(
            ...     SettingsReader({"yAxisLabels": {"enabled": False}})
            ... )["y_grid_labels"]
            'off'
        """
        init_data: InitData = drop_none(
            {
                "x_grid_labels": visualize.get_str("x-grid-labels"),
                "x_grid_all": visualize.get_str("x-grid"),
                "y_grid_labels": visualize.get_str("y-grid-labels"),
                "y_grid_label_align": visualize.get_str("y-grid-label-align"),
                "bar_padding": visualize.get_int("bar-padding"),
            }
        )

        # Parse grid-lines-x. y_grid is read from "y-grid" by the grid mixin.
        # The old "grid-lines" key is ignored by Datawrapper for this chart type,
        # so it is not read here.
        grid_lines_x = visualize.section("grid-lines-x")
        if grid_lines_x.get_bool("enabled", False):
            init_data["x_grid"] = grid_lines_x.get_str("type", "ticks")
        else:
            init_data["x_grid"] = "off"

        # Older responses may only have the "yAxisLabels" object.
        y_axis_labels = visualize.section("yAxisLabels")
        if "y_grid_labels" not in init_data and y_axis_labels.as_dict():
            if y_axis_labels.get_bool("enabled", True):
                init_data["y_grid_labels"] = y_axis_labels.get_str(
                    "placement", "inside"
                )
            else:
                init_data["y_grid_labels"] = "off"
        if "y_grid_label_align" not in init_data:
            alignment = y_axis_labels.get_str("alignment")
            if alignment is not None:
                init_data["y_grid_label_align"] = alignment
        return init_data

    @classmethod
    def _read_colors(cls, visualize: SettingsReader) -> InitData:
        """Read the base color, the negative color and the color key.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for the color fields. Settings that are missing
            or the wrong kind are left out.

        Examples:
            >>> MultipleColumnChart._read_colors(SettingsReader({"base-color": 2}))[
            ...     "base_color"
            ... ]
            2
        """
        # A palette index (a number) or a color (text)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data: InitData = drop_none({"base_color": base_color})
        if visualize.has("negativeColor"):
            init_data["negative_color"] = NegativeColor.deserialize(
                visualize.get("negativeColor")
            )
        init_data.update(ColorCategory.deserialize(visualize.get("color-category")))
        return init_data

    @classmethod
    def _read_tooltips_and_labels(cls, visualize: SettingsReader) -> InitData:
        """Read the tooltip, label and overlay settings.

        Args:
            visualize: The ``metadata.visualize`` settings.

        Returns:
            The starting values for these fields. Settings that are missing or
            the wrong kind are left out.

        Examples:
            >>> MultipleColumnChart._read_tooltips_and_labels(
            ...     SettingsReader({"show-tooltips": False})
            ... )["show_tooltips"]
            False
        """
        init_data: InitData = drop_none(
            {
                # Tooltips
                "show_tooltips": visualize.get_bool("show-tooltips"),
                "sync_multiple_tooltips": visualize.get_bool("syncMultipleTooltips"),
                "tooltip_number_format": visualize.get_str("tooltip-number-format"),
                "tooltip_x_format": visualize.get_str("tooltip-x-format"),
                # Labels
                "show_color_key": visualize.get_bool("show-color-key"),
                "stack_color_legend": visualize.get_bool("stack-color-legend"),
                "x_grid_label_all": visualize.get_bool("xGridLabelAllColumns"),
                "y_grid_label_all_columns": visualize.get_bool("yGridLabelAllColumns"),
                "reverse_order": visualize.get_bool("reverse-order"),
                "rotate_labels": visualize.get_str("rotate-labels"),
                "x_grid_alignment": visualize.get_str("xGridAlignment"),
                # The overlap setting lives inside the value labels block
                "value_labels_prevent_overlap": visualize.section(
                    "valueLabels"
                ).get_bool("preventOverlap"),
            }
        )
        if visualize.has("overlays"):
            init_data["overlays"] = deserialize_overlays(
                visualize.get_entries("overlays")
            )
        return init_data
