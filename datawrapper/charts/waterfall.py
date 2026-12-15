from typing import ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator

from .base import BaseChart, JsonObject
from .enums import GridDisplay
from .models import (
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.mixins import StoredConnectorAnnotationsMixin
from .models.settings import InitData, SettingsReader, drop_none, writable_section
from .models.text_annotations import StoredConnectorTextAnnotation
from .models.validators import check_number_range, choice_validator, pair_validator

#: One setting Datawrapper stores in ``visualize``: the section it sits in (or
#: ``None`` for a top-level key), the key, and the name of the field that holds it.
_Setting = tuple[str | None, str, str]


class WaterfallChart(
    StoredConnectorAnnotationsMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A waterfall chart: how a starting value grows and shrinks, step by step.

    Each row of the data is a step. Datawrapper draws the steps as floating
    columns between a start and an end column. Which rows count as totals, and
    how the table is laid out, is set in the data (see the docs page).

    Every setting that is specific to this chart type defaults to ``None`` and is
    written only when it is set, so a new chart leaves the choice to Datawrapper.
    The settings come from six published example charts; Datawrapper's own
    defaults for this type were not available when the class was written.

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

    #: Whether Datawrapper must be asked for this type's height. Not confirmed:
    #: this chart has a fixed plot height in the samples, so it is False.
    sizes_own_height: ClassVar[bool] = False

    #: The type of datawrapper chart to create
    chart_type: Literal["waterfall"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="waterfall",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #
    # Grids. The shared mixin writes x_grid ("off") and y_grid ("on") always; every
    # sample saves both. Datawrapper's own defaults for this type are unverified.
    #

    #: Whether the y grid is subdivided (not written unless set)
    y_grid_subdivide: bool | None = Field(
        default=None,
        alias="y-grid-subdivide",
        description="Whether the y grid is subdivided. Not saved unless set.",
    )

    #: How the y grid labels are shown: "auto" or "off" in the samples
    y_grid_labels: str | None = Field(
        default=None,
        alias="y-grid-labels",
        description="How the y grid labels are shown. The samples use auto and off.",
    )

    #: Which side the y-axis labels are on
    y_grid_label_align: str | None = Field(
        default=None,
        alias="y-grid-label-align",
        description="Which side the y-axis labels are on. The samples use left.",
    )

    #: Whether the labels under the columns are turned to fit ("auto") or kept flat ("off")
    rotate_labels: Literal["auto", "off"] | None = Field(
        default=None,
        alias="rotate-labels",
        description="Whether the labels under the columns are turned to fit (auto) or kept flat (off)",
    )

    #
    # What the columns show
    #

    #: Whether the table holds changes ("differences") or running totals ("runningTotals")
    data_format: Literal["differences", "runningTotals"] | None = Field(
        default=None,
        alias="dataFormat",
        description="Whether the table holds changes (differences) or running totals (runningTotals)",
    )

    #: Whether subtotal columns are drawn
    subtotals: bool | None = Field(
        default=None,
        description="Whether subtotal columns are drawn. Not saved unless set.",
    )

    #: Whether the steps are sorted
    sort_enabled: bool | None = Field(
        default=None,
        description="Whether the steps are sorted. Not saved unless set.",
    )

    #: The sort direction: "ascending" or "descending" in the samples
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
    color_total: str | None = Field(
        default=None,
        alias="colorTotal",
        description="The color of the total columns. Not saved unless set.",
    )

    #: The color of the columns that go up
    color_positive: str | None = Field(
        default=None,
        alias="colorPositive",
        description="The color of the columns that go up. Not saved unless set.",
    )

    #: The color of the columns that go down
    color_negative: str | None = Field(
        default=None,
        alias="colorNegative",
        description="The color of the columns that go down. Not saved unless set.",
    )

    #: The padding between columns
    bar_padding: int | None = Field(
        default=None,
        alias="bar-padding",
        description="The padding between columns. Not saved unless set.",
    )

    #: How the plot height is set: "fixed" in all the samples
    plot_height_mode: Literal["fixed", "ratio"] | None = Field(
        default=None,
        alias="plotHeightMode",
        description="How the plot height is set (fixed or ratio)",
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
    )

    #: Settings that are text, as (section, key, field)
    _TEXTS: ClassVar[tuple[_Setting, ...]] = (
        (None, "dataFormat", "data_format"),
        (None, "colorTotal", "color_total"),
        (None, "colorPositive", "color_positive"),
        (None, "colorNegative", "color_negative"),
        (None, "rotate-labels", "rotate_labels"),
        (None, "y-grid-labels", "y_grid_labels"),
        (None, "y-grid-label-align", "y_grid_label_align"),
        (None, "plotHeightMode", "plot_height_mode"),
        ("sort", "by", "sort_by"),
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
        for table in (self._FLAGS, self._TEXTS, self._NUMBERS):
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
        for section, key, field in cls._NUMBERS:
            source = visualize if section is None else visualize.section(section)
            found[field] = source.get_number(key)
        return drop_none(found)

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
        visualize["highlighted-series"] = list(self.highlighted_series)
        visualize.update(
            self._serialize_annotations(
                text_annotation_class=StoredConnectorTextAnnotation
            )
        )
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
