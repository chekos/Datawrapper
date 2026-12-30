from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import GridDisplay, NumberFormat
from .models import (
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.colors import ColorValue, read_color
from .models.mixins import StoredConnectorAnnotationsMixin
from .models.settings import (
    InitData,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.text_annotations import StoredConnectorTextAnnotation
from .models.validators import check_number_range, choice_validator, pair_validator

#: One setting Datawrapper stores in ``visualize``: the section it sits in (or
#: ``None`` for a top-level key), the key, and the name of the field that holds it.
_Setting = tuple[str | None, str, str]


# The settings come from six published example charts; Datawrapper's own defaults
# for this type were not available when the class was written.
class WaterfallChart(
    StoredConnectorAnnotationsMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A waterfall chart: how a starting value grows and shrinks, step by step.

    Use it to explain how one total became another, such as gains and losses in a
    budget. For plain values over time, use ``ColumnChart``.

    Data: One row per step. The first column holds the labels and the second the
    numbers. ``data_format`` says if they are changes (``"differences"``) or totals
    so far (``"runningTotals"``).

    Each row of the data is a step. Datawrapper draws the steps as floating
    columns between a start and an end column. Which rows count as totals, and
    how the table is laid out, is set in the data (see the docs page).

    Every setting that is specific to this chart type defaults to ``None`` and is
    written only when it is set, so a new chart leaves the choice to Datawrapper.

    Examples:
        >>> chart = WaterfallChart(title="Where the quarter's money went")
        >>> chart.chart_type
        'waterfall'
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
                    "chart-type": "waterfall",
                    "title": "Where the quarter's money went",
                    "subtotals": False,
                    "data": [
                        {"what": "Opening balance", "value": 100},
                        {"what": "Sales", "value": 40},
                        {"what": "Costs", "value": -25},
                    ],
                }
            ]
        },
    )

    #: Whether Datawrapper must be asked for this type's height. It is False:
    #: the type's definition has ``supportsFitHeight``, so its height is fixed.
    sizes_own_height: ClassVar[bool] = False

    #: The type of datawrapper chart to create
    chart_type: Literal["waterfall"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="waterfall",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Grids. The shared mixin writes x_grid ("off") and y_grid ("on") always; every
    # sample saves both. A live defaults check (live_check_defaults.py WaterfallChart)
    # drew the same picture with and without them.
    #

    #: Whether the y grid is subdivided (not written unless set)
    y_grid_subdivide: bool | None = Field(
        default=None,
        alias="y-grid-subdivide",
        description="Whether the y grid is subdivided. Not saved unless set.",
    )

    #: Where the numbers of the vertical axis go:
    #: outside the plot, inside it (above the grid lines), off (hidden) or auto
    #: (outside when there is room, inside on narrow screens). Not saved unless set
    y_grid_labels: str | None = Field(
        default=None,
        alias="y-grid-labels",
        description="Where the numbers of the vertical axis go: outside the plot, inside it (above the grid lines), off (hidden) or auto (outside when there is room, inside on narrow screens). Not saved unless set",
    )

    #: Which side the numbers of the vertical axis are on:
    #: left or right. The right suits charts where the latest values matter most
    y_grid_label_align: str | None = Field(
        default=None,
        alias="y-grid-label-align",
        description="Which side the numbers of the vertical axis are on: left or right. The right suits charts where the latest values matter most",
    )

    #: Whether the labels under the columns are turned sideways:
    #: auto (only when they do not fit), on (always) or off (never)
    rotate_labels: Literal["auto", "on", "off"] | None = Field(
        default=None,
        alias="rotate-labels",
        description="Whether the labels under the columns are turned sideways: auto (only when they do not fit), on (always) or off (never)",
    )

    #
    # What the columns show
    #

    #: What the numbers are:
    #: differences (the change at each step) or runningTotals (the total after each
    #: step)
    data_format: Literal["differences", "runningTotals"] | None = Field(
        default=None,
        alias="dataFormat",
        description="What the numbers are: differences (the change at each step) or runningTotals (the total after each step)",
    )

    #: Whether to add a column with the subtotal of each group. Set the column
    #: that names the groups with groups_column. Not saved unless set
    subtotals: bool | None = Field(
        default=None,
        description="Whether to add a column with the subtotal of each group. Set the column that names the groups with groups_column. Not saved unless set",
    )

    #: Whether the steps are sorted
    sort_enabled: bool | None = Field(
        default=None,
        description="Whether the steps are sorted. Not saved unless set.",
    )

    #: The sort direction:
    #: "ascending" or "descending" in the samples
    sort_by: str | None = Field(
        default=None,
        description="The sort direction. The samples use ascending and descending.",
    )

    #
    # Appearance
    #

    #: The base color (a palette number or a color), as in the samples
    base_color: str | int | None = Field(
        default=None,
        alias="base-color",
        description="The base color (a palette number or a color). Not saved unless set.",
    )

    #: The color of the total columns
    color_total: ColorValue | None = Field(
        default=None,
        alias="colorTotal",
        description="The color of the total columns. Not saved unless set.",
    )

    #: The color of the columns that go up
    color_positive: ColorValue | None = Field(
        default=None,
        alias="colorPositive",
        description="The color of the columns that go up. Not saved unless set.",
    )

    #: The color of the columns that go down
    color_negative: ColorValue | None = Field(
        default=None,
        alias="colorNegative",
        description="The color of the columns that go down. Not saved unless set.",
    )

    #: The space between columns, from 0 (as close as possible) to 100 (as far
    #: apart as possible). Not saved unless set
    bar_padding: int | None = Field(
        default=None,
        alias="bar-padding",
        description="The space between columns, from 0 (as close as possible) to 100 (as far apart as possible). Not saved unless set",
    )

    #: How the height of the plot is set:
    #: fixed (a number of pixels) or ratio (a share of the chart's width)
    plot_height_mode: Literal["fixed", "ratio"] | None = Field(
        default=None,
        alias="plotHeightMode",
        description="How the height of the plot is set: fixed (a number of pixels) or ratio (a share of the chart's width)",
    )

    #: The fixed height of the plot
    plot_height_fixed: int | float | None = Field(
        default=None,
        alias="plotHeightFixed",
        description="The fixed height of the plot",
    )

    #: The ratio of the plot height
    plot_height_ratio: float | None = Field(
        default=None,
        alias="plotHeightRatio",
        description="The ratio of the plot height",
    )

    #: Whether to show the color key
    show_color_key: bool | None = Field(
        default=None,
        alias="show-color-key",
        description="Whether to show the color key. Not saved unless set.",
    )

    #: Whether to stack the color legend
    stack_color_legend: bool | None = Field(
        default=None,
        alias="stack-color-legend",
        description="Whether to stack the color legend. Not saved unless set.",
    )

    #
    # Value labels and tooltips
    #

    #: Whether the value labels use the column colors. Not saved unless set.
    value_label_colors: bool | None = Field(
        default=None,
        alias="value-label-colors",
        description="Whether the value labels use the column colors. Not saved unless set.",
    )

    #: Whether tooltips are shown. Datawrapper shows none unless this is ``True``. It
    #: then leaves room above the columns, which makes the chart a little taller. Set
    #: ``tooltips_totals_show_on_columns="totals"`` to avoid that.
    show_tooltips: bool | None = Field(
        default=None,
        alias="show-tooltips",
        description=(
            "Whether tooltips are shown. Datawrapper shows none unless this is True. It "
            "then leaves room above the columns, which makes the chart a little taller. "
            "Set tooltips_totals_show_on_columns to 'totals' to avoid that."
        ),
    )

    #: Whether the value labels on the totals are shown. Not saved unless set.
    value_labels_enabled: bool | None = Field(
        default=None,
        description="Whether the value labels on the totals are shown. Not saved unless set.",
    )

    #: Which columns get a value label. The samples use totals.
    value_labels_show_on_columns: str | None = Field(
        default=None,
        description="Which columns get a value label. The samples use totals.",
    )

    #: The number format of the value labels. Not saved unless set.
    value_labels_format: NumberFormat | str | None = Field(
        default=None,
        description="The number format of the value labels, such as 0.00. Not saved unless set.",
    )

    #: Whether value labels are kept from overlapping. Not saved unless set.
    value_labels_prevent_overlap: bool | None = Field(
        default=None,
        description="Whether value labels are kept from overlapping. Not saved unless set.",
    )

    #: Whether the labels on the changes are shown. Not saved unless set.
    difference_labels_enabled: bool | None = Field(
        default=None,
        description="Whether the labels on the changes are shown. Not saved unless set.",
    )

    #: What the change labels show. The samples use absolute.
    difference_labels_type: str | None = Field(
        default=None,
        description="What the change labels show. The samples use absolute.",
    )

    #: Where the change labels go. The samples use outside and inside.
    difference_labels_placement: str | None = Field(
        default=None,
        description="Where the change labels go. The samples use outside and inside.",
    )

    #: Whether the change labels use the column color. Not saved unless set.
    difference_labels_use_column_color: bool | None = Field(
        default=None,
        description="Whether the change labels use the column color. Not saved unless set.",
    )

    #: The number format of the change labels. Not saved unless set.
    difference_labels_format: NumberFormat | str | None = Field(
        default=None,
        description="The number format of the change labels, such as 0.00. Not saved unless set.",
    )

    #: The number format for percentages in the change labels, such as 0.[0]%.
    difference_labels_format_percentage: str | None = Field(
        default=None,
        description="The number format for percentages in the change labels, such as 0.[0]%.",
    )

    #: Whether tooltips on the totals are shown. Not saved unless set.
    tooltips_totals_enabled: bool | None = Field(
        default=None,
        description="Whether tooltips on the totals are shown. Not saved unless set.",
    )

    #: Which columns get a totals tooltip. The samples use totals and all.
    tooltips_totals_show_on_columns: str | None = Field(
        default=None,
        description="Which columns get a totals tooltip. The samples use totals and all.",
    )

    #: Whether tooltips on the changes are shown. Not saved unless set.
    tooltips_differences_enabled: bool | None = Field(
        default=None,
        description="Whether tooltips on the changes are shown. Not saved unless set.",
    )

    #
    # Start and end columns, connecting lines, zoom
    #

    #: Whether the start column is drawn. Not saved unless set.
    start_column_enabled: bool | None = Field(
        default=None,
        description="Whether the start column is drawn. Not saved unless set.",
    )

    #: What the start column is. The samples use total.
    start_column_type: str | None = Field(
        default=None,
        description="What the start column is. The samples use total.",
    )

    #: The label under the start column.
    start_column_label: str | None = Field(
        default=None,
        description="The label under the start column.",
    )

    #: Whether the end column is drawn. Not saved unless set.
    end_column_enabled: bool | None = Field(
        default=None,
        description="Whether the end column is drawn. Not saved unless set.",
    )

    #: The label under the end column.
    end_column_label: str | None = Field(
        default=None,
        description="The label under the end column.",
    )

    #: How the lines between columns look. The samples use regular, thick and invisible.
    connecting_lines: str | None = Field(
        default=None,
        alias="connectingLines",
        description="How the lines between columns look. The samples use regular, thick and invisible.",
    )

    #: Whether the axis is zoomed in on the changes. Not saved unless set.
    zoom_to_differences_enabled: bool | None = Field(
        default=None,
        description="Whether the axis is zoomed in on the changes. Not saved unless set.",
    )

    #: How the totals look when zoomed. The samples use column and point.
    zoom_to_differences_total_style: str | None = Field(
        default=None,
        description="How the totals look when zoomed. The samples use column and point.",
    )

    #
    # Color categories
    #

    #: The order of the categories in the color key. The samples use total, decrease, increase.
    category_order: list[str] | None = Field(
        default=None,
        description="The order of the categories in the color key. The samples use total, decrease, increase.",
    )

    #: Names to show in the color key instead of the category names.
    category_labels: dict[str, str] | None = Field(
        default=None,
        description="Names to show in the color key instead of the category names.",
    )

    #: Categories to leave out of the color key.
    exclude_from_color_key: list[str] | None = Field(
        default=None,
        description="Categories to leave out of the color key.",
    )

    #: The column that groups the rows into categories (saved in ``axes``)
    groups_column: str | None = Field(
        default=None,
        alias="groups-column",
        description="The column that groups the rows into categories. Not saved unless set.",
    )

    #
    # Annotations
    #

    #: A list of the highlighted series
    highlighted_series: list[str] = Field(
        default_factory=list,
        alias="highlighted-series",
        description="A list of the highlighted series",
    )

    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay, allow_bool=True)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    @field_validator("bar_padding")
    @classmethod
    def check_bar_padding(cls, value: int | None) -> int | None:
        """Reject a negative column padding; an unset padding passes.

        Args:
            value: The padding, or None when it is not set.

        Returns:
            The same value.

        Examples:
            >>> WaterfallChart.check_bar_padding(None) is None
            True
        """
        if value is None:
            return None
        check_number_range("bar_padding", value, 0, None)
        return value

    #: Settings that are on or off, as (section, key, field)
    _FLAGS: ClassVar[tuple[_Setting, ...]] = (
        (None, "subtotals", "subtotals"),
        (None, "show-color-key", "show_color_key"),
        (None, "stack-color-legend", "stack_color_legend"),
        (None, "y-grid-subdivide", "y_grid_subdivide"),
        ("sort", "enabled", "sort_enabled"),
        (None, "value-label-colors", "value_label_colors"),
        (None, "show-tooltips", "show_tooltips"),
        ("valueLabels", "enabled", "value_labels_enabled"),
        ("valueLabels", "preventOverlap", "value_labels_prevent_overlap"),
        ("valueLabelsDifferences", "enabled", "difference_labels_enabled"),
        (
            "valueLabelsDifferences",
            "useColumnColor",
            "difference_labels_use_column_color",
        ),
        ("tooltipsTotals", "enabled", "tooltips_totals_enabled"),
        ("tooltipsDifferences", "enabled", "tooltips_differences_enabled"),
        ("startValueColumn", "enabled", "start_column_enabled"),
        ("endValueColumn", "enabled", "end_column_enabled"),
        ("zoomToDifferences", "enabled", "zoom_to_differences_enabled"),
    )

    #: Settings that are text, as (section, key, field)
    _TEXTS: ClassVar[tuple[_Setting, ...]] = (
        (None, "dataFormat", "data_format"),
        (None, "rotate-labels", "rotate_labels"),
        (None, "y-grid-labels", "y_grid_labels"),
        (None, "y-grid-label-align", "y_grid_label_align"),
        (None, "plotHeightMode", "plot_height_mode"),
        ("sort", "by", "sort_by"),
        (None, "connectingLines", "connecting_lines"),
        ("valueLabels", "showOnColumns", "value_labels_show_on_columns"),
        ("valueLabels", "format", "value_labels_format"),
        ("valueLabelsDifferences", "type", "difference_labels_type"),
        ("valueLabelsDifferences", "placement", "difference_labels_placement"),
        ("valueLabelsDifferences", "format", "difference_labels_format"),
        (
            "valueLabelsDifferences",
            "formatPercentage",
            "difference_labels_format_percentage",
        ),
        ("tooltipsTotals", "showOnColumns", "tooltips_totals_show_on_columns"),
        ("startValueColumn", "type", "start_column_type"),
        ("startValueColumn", "label", "start_column_label"),
        ("endValueColumn", "label", "end_column_label"),
        ("zoomToDifferences", "totalStyle", "zoom_to_differences_total_style"),
    )

    #: Settings that are colors, as (section, key, field)
    _COLORS: ClassVar[tuple[_Setting, ...]] = (
        (None, "colorTotal", "color_total"),
        (None, "colorPositive", "color_positive"),
        (None, "colorNegative", "color_negative"),
    )

    #: Settings that are numbers, as (section, key, field)
    _NUMBERS: ClassVar[tuple[_Setting, ...]] = (
        (None, "bar-padding", "bar_padding"),
        (None, "plotHeightFixed", "plot_height_fixed"),
        (None, "plotHeightRatio", "plot_height_ratio"),
    )

    def _write_settings(self, visualize: JsonObject) -> None:
        """Write the settings that are set into the ``visualize`` section.

        A setting inside a section is added to what the section already holds, so
        keys the class does not model (kept in ``raw_metadata``) survive.

        Args:
            visualize: The live ``visualize`` dictionary to write into.

        Examples:
            >>> chart = WaterfallChart(title="T", subtotals=True, sort_by="ascending")
            >>> visualize: JsonObject = {}
            >>> chart._write_settings(visualize)
            >>> visualize
            {'subtotals': True, 'sort': {'by': 'ascending'}}
        """
        for table in (self._FLAGS, self._TEXTS, self._COLORS, self._NUMBERS):
            for section, key, field in table:
                value = getattr(self, field)
                if value is None:
                    continue
                target = (
                    visualize
                    if section is None
                    else writable_section(visualize, section)
                )
                target[key] = value

    @classmethod
    def _read_settings(cls, visualize: SettingsReader) -> InitData:
        """Read the settings in the tables above from the ``visualize`` section.

        Args:
            visualize: A reader over the ``visualize`` section.

        Returns:
            The field values that were found, ready to start the chart.

        Examples:
            >>> reader = SettingsReader(
            ...     {"subtotals": True, "sort": {"by": "ascending"}}
            ... )
            >>> WaterfallChart._read_settings(reader)
            {'subtotals': True, 'sort_by': 'ascending'}
        """
        found: InitData = {}
        for section, key, field in cls._FLAGS:
            source = visualize if section is None else visualize.section(section)
            found[field] = source.get_bool(key)
        for section, key, field in cls._TEXTS:
            source = visualize if section is None else visualize.section(section)
            found[field] = source.get_str(key)
        for section, key, field in cls._COLORS:
            source = visualize if section is None else visualize.section(section)
            found[field] = read_color(source, key)
        for section, key, field in cls._NUMBERS:
            source = visualize if section is None else visualize.section(section)
            found[field] = source.get_number(key)
        return drop_none(found)

    def _write_color_categories(self, visualize: JsonObject) -> None:
        """Write the color category settings that are set.

        Datawrapper keeps them in ``waterfall-color-category``. A key the class does
        not model, in the same section, is kept.

        Args:
            visualize: The live ``visualize`` dictionary to write into.

        Examples:
            >>> chart = WaterfallChart(title="T", category_order=["total", "increase"])
            >>> visualize: JsonObject = {}
            >>> chart._write_color_categories(visualize)
            >>> visualize
            {'waterfall-color-category': {'categoryOrder': ['total', 'increase']}}
        """
        values: JsonObject = {}
        if self.category_order is not None:
            values["categoryOrder"] = list[JsonValue](self.category_order)
        if self.category_labels is not None:
            values["categoryLabels"] = JsonObject(self.category_labels)
        if self.exclude_from_color_key is not None:
            values["excludeFromKey"] = list[JsonValue](self.exclude_from_color_key)
        if values:
            writable_section(visualize, "waterfall-color-category").update(values)

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.

        Examples:
            >>> chart = WaterfallChart(title="T", subtotals=True)
            >>> chart.serialize_model()["metadata"]["visualize"]["subtotals"]
            True
        """
        model: JsonObject = super().serialize_model()
        visualize = writable_section(model, "metadata", "visualize")

        visualize.update(
            {
                **self._serialize_grid_config(),
                **self._serialize_grid_format(),
                **self._serialize_custom_range(),
                **self._serialize_custom_ticks(),
            }
        )
        if self.base_color is not None:
            visualize["base-color"] = self.base_color
        self._write_settings(visualize)
        self._write_color_categories(visualize)
        visualize["highlighted-series"] = list(self.highlighted_series)
        visualize.update(
            self._serialize_annotations(
                text_annotation_class=StoredConnectorTextAnnotation
            )
        )

        # Only the grouping column is modelled in ``axes``; any others are kept as read
        axes: JsonObject = {}
        if self.groups_column not in (None, ""):
            axes["groups"] = self.groups_column
        self._merge_axes(model, axes, modelled=("groups",))
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse a Datawrapper API response, including the waterfall settings.

        A setting that is missing, ``null`` or the wrong kind of value is left
        out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint.

        Returns:
            Dictionary that can be used to initialize the WaterfallChart model.

        Examples:
            >>> data = WaterfallChart.deserialize_model(
            ...     {"metadata": {"visualize": {"subtotals": True}}}
            ... )
            >>> data["subtotals"]
            True
        """
        init_data = super().deserialize_model(api_response)

        visualize = (
            SettingsReader(api_response).section("metadata").section("visualize")
        )

        # A palette number or a color
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    "base_color": base_color,
                    "highlighted_series": visualize.get_list("highlighted-series"),
                }
            )
        )
        init_data.update(cls._read_settings(visualize))
        groups = SettingsReader(api_response).section("metadata").section("axes")
        init_data.update(drop_none({"groups_column": groups.get_str("groups")}))
        colors = visualize.section("waterfall-color-category")
        init_data.update(
            drop_none(
                {
                    "category_order": colors.get_list("categoryOrder"),
                    "category_labels": colors.get_dict("categoryLabels"),
                    "exclude_from_color_key": colors.get_list("excludeFromKey"),
                }
            )
        )

        # Settings the shared mixins read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(
            cls._deserialize_annotations(
                shared, text_annotation_class=StoredConnectorTextAnnotation
            )
        )
        return init_data
