from typing import Annotated, Literal

from pydantic import (
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from datawrapper.charts.models.known_settings import FROM_DATAWRAPPER, KnownSettings

from .base import BaseChart, JsonObject
from .enums import (
    DateFormat,
    GridDisplay,
    GridLabelAlign,
    GridLabelPosition,
    LineDash,
    LineInterpolation,
    LineWidth,
    NumberFormat,
    PlotHeightMode,
    SymbolDisplay,
    SymbolShape,
    SymbolStyle,
)
from .models import (
    AnnotationsMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    GridDisplayMixin,
    GridFormatMixin,
)
from .models.colors import ColorValue, read_color
from .models.settings import (
    InitData,
    JsonValue,
    SettingsReader,
    drop_none,
    writable_section,
)
from .models.validators import choice_validator, pair_validator, range_validator
from .serializers import (
    ColorCategory,
    ModelListSerializer,
    PlotHeight,
)


class AreaFill(KnownSettings):
    """A base class for the Datawrapper API's 'custom-area-fills' attribute."""

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "from_column": "baseline",
                    "to_column": "new",
                    "color": "#15607a",
                    "opacity": 0.3,
                }
            ]
        },
    )

    #: The unique ID for this area fill, kept as read and written only when set
    id: str | None = Field(
        default=None,
        description="The unique ID for this area fill. Written into the saved fill only when set",
    )

    #: The line to fill upwards from
    from_column: str = Field(alias="from", description="The line to fill upwards from")

    #: The line to fill upwards to
    to_column: str = Field(alias="to", description="The line to fill upwards to")

    #: The color of the fill (hex string or palette index)
    color: str | int = Field(
        default=0, description="The color of the fill (hex string or palette index)"
    )

    #: How solid the fill is, from 0 (invisible) to 1 (solid)
    opacity: float = Field(
        default=0.3,
        description="How solid the fill is, from 0 (invisible) to 1 (solid)",
    )

    @field_validator("opacity")
    @classmethod
    def validate_opacity(cls, v: float) -> float:
        """Validate that opacity is between 0.0 and 1.0.

        Returns:
            The validated value.

        Raises:
            ValueError: If the input is not valid.
        """
        if not 0.0 <= v <= 1.0:
            raise ValueError(
                f"Invalid opacity: {v}. Must be between 0.0 and 1.0 (inclusive)"
            )
        return v

    #: Whether to use different colors when there are negative values
    use_mixed_colors: bool = Field(
        default=False,
        alias="useMixedColors",
        description="Whether to use different colors when there are negative values",
    )

    #: The color of the fill when it is negative (hex string or palette index, None = disabled)
    color_negative: str | int | None = Field(
        default=None,
        alias="colorNegative",
        description="The color of the fill when it is negative (hex string or palette index, None = disabled)",
    )

    #: How the edges of the fill are drawn between points. When not set, the fill
    #: follows the chart's own ``interpolation``.
    interpolation: LineInterpolation | str | None = Field(
        default=None,
        description=(
            "How the edges of the fill are drawn between points. When not set, the "
            "fill follows the chart's own interpolation."
        ),
    )

    check_interpolation = choice_validator("interpolation", enum=LineInterpolation)

    @model_validator(mode="after")
    def auto_enable_mixed_colors(self) -> "AreaFill":
        """Auto-enable use_mixed_colors when color_negative is provided.

        If a user provides a color_negative value (not None) and did not say
        whether to use mixed colors, enable it to make the feature work as
        expected. An explicit value, such as ``False`` read from a saved chart,
        is kept as it is.

        Returns:
            The result.
        """
        if (
            self.color_negative is not None
            and "use_mixed_colors" not in self.model_fields_set
        ):
            self.use_mixed_colors = True
        return self

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary for the Datawrapper API.

        Only includes id, interpolation and colorNegative when they are set.

        Returns:
            The serialized data as a dictionary.
        """
        result: JsonObject = {
            "from": self.from_column,
            "to": self.to_column,
            "color": self.color,
            "opacity": self.opacity,
            "useMixedColors": self.use_mixed_colors,
        }

        if self.interpolation is not None:
            result["interpolation"] = self.interpolation
        if self.id is not None:
            result["id"] = self.id
        if self.color_negative is not None:
            result["colorNegative"] = self.color_negative

        return result

    @classmethod
    def deserialize_model(cls, api_data: JsonValue) -> list[JsonObject]:
        """Deserialize area fills from API response format.

        Datawrapper has returned ``custom-area-fills`` in two valid shapes:
        a keyed dictionary of fill IDs to fill data and a list of fill data
        dictionaries. Support both shapes while failing explicitly for malformed
        payloads.

        Args:
            api_data: The ``custom-area-fills`` setting as saved: a dictionary
                mapping UUID keys to area fill data, a list of area fill data
                dictionaries, or None. Anything else raises ``TypeError``.

        Returns:
            List of area fill dicts with any available ``id`` field preserved.

        Raises:
            TypeError: If api_data or one of its entries has an unexpected type.
        """
        if api_data is None:
            return []

        if isinstance(api_data, dict):
            fills: list[JsonObject] = []
            for fill_id, fill_data in api_data.items():
                if not isinstance(fill_data, dict):
                    raise TypeError(
                        "custom-area-fills dict values must be dictionaries"
                    )
                fills.append({**fill_data, "id": fill_id})
            return fills

        if isinstance(api_data, list):
            fills = []
            for fill_data in api_data:
                if not isinstance(fill_data, dict):
                    raise TypeError("custom-area-fills list items must be dictionaries")
                fills.append(fill_data.copy())
            return fills

        raise TypeError("custom-area-fills must be a dict, list, or None")


class LineSymbol(KnownSettings):
    """Configure the symbols for an individual line on a Datawrapper line chart.

    Note: The presence of this object implies symbols are enabled. The enabled field
    is automatically set to True and should not be set to False.
    """

    model_config = ConfigDict(populate_by_name=True, strict=True)

    #: Whether or not to show symbols (automatically set to True when object exists)
    enabled: bool = Field(
        default=True,
        description="Whether or not to show symbols (automatically set to True when object exists)",
    )

    @field_validator("enabled")
    @classmethod
    def validate_enabled(cls, v: bool) -> bool:
        """Validate that enabled is not explicitly set to False.

        Returns:
            The validated value.

        Raises:
            ValueError: If the input is not valid.
        """
        if v is False:
            raise ValueError(
                "LineSymbol.enabled cannot be False. To disable symbols, omit the symbols field entirely."
            )
        return v

    #: The shape of the symbol
    shape: SymbolShape | str = Field(
        default="circle",
        description="The shape of the symbol",
    )

    #: The style of the symbol
    style: SymbolStyle | str = Field(
        default="fill",
        description="The style of the symbol",
    )

    #: Where to show the symbols
    on: SymbolDisplay | str = Field(
        default="last",
        description="Where to show the symbols",
    )

    #: The size of the symbols
    size: int | float = Field(
        default=6,
        description="The size of the symbols",
    )

    #: How solid the symbols are, from 0 (invisible) to 1 (solid)
    opacity: int | float = Field(
        default=1.0,
        description="How solid the symbols are, from 0 (invisible) to 1 (solid)",
    )

    check_opacity = range_validator("opacity", minimum=0, maximum=1)


class LineValueLabel(KnownSettings):
    """Configure the value labels for an individual line on a Datawrapper line chart.

    Note: The presence of this object implies value labels are enabled. The enabled field
    is automatically set to True and should not be set to False.
    """

    model_config = ConfigDict(populate_by_name=True, strict=True)

    #: Whether to show the value labels (automatically set to True when object exists)
    enabled: bool = Field(
        default=True,
        description="Whether to show the value labels (automatically set to True when object exists)",
    )

    @field_validator("enabled")
    @classmethod
    def validate_enabled(cls, v: bool) -> bool:
        """Validate that enabled is not explicitly set to False.

        Returns:
            The validated value.

        Raises:
            ValueError: If the input is not valid.
        """
        if v is False:
            raise ValueError(
                "LineValueLabel.enabled cannot be False. To disable value labels, omit the value_labels field entirely."
            )
        return v

    #: Whether to show the last value label
    last: bool = Field(
        default=False,
        description="Whether to show the last value label",
    )

    #: Whether to show the first value label
    first: bool = Field(
        default=False,
        description="Whether to show the first value label",
    )

    #: Whether to show circles at automatically drawn inner value labels
    show_circles: bool = Field(
        default=False,
        alias="showCircles",
        description="Whether to show circles at automatically drawn inner value labels",
    )

    #: The maximum number of inner value labels to show
    max_inner_labels: int = Field(
        default=0,
        alias="maxInnerLabels",
        description="The maximum number of inner value labels to show",
    )


class Line(KnownSettings):
    """Configure a line on a Datawrapper line chart."""

    model_config = ConfigDict(populate_by_name=True, strict=True)

    #: The name of the data column for the line
    column: str = Field(
        description="The name of the data column for the line",
    )

    #: The title to display in tooltips and legends
    title: str = Field(
        default="",
        description="The title to display in tooltips and legends",
    )

    #: How this line is drawn between points. When not set, the line follows the
    #: chart's own ``interpolation``.
    interpolation: LineInterpolation | str | None = Field(
        default=None,
        description=(
            "How this line is drawn between points. When not set, the line follows "
            "the chart's own interpolation."
        ),
    )

    check_interpolation = choice_validator("interpolation", enum=LineInterpolation)

    #: The width of the line (use LineWidth enum or raw API values). ``None`` leaves
    #: it out, as some saved charts do, and Datawrapper draws a thin line (2px).
    width: LineWidth | str | None = Field(
        default="style1",
        description=(
            "The width of the line. Use LineWidth enum for readability or raw API values "
            "(style0, style1, style2, style3, invisible).\n\n"
            "Examples:\n"
            "  Line(column='sales', width=LineWidth.THICK)  # style2 = 4px\n"
            "  Line(column='sales', width='style2')  # Also 4px\n"
            "  Line(column='sales', width=LineWidth.THINNEST)  # style3 = 1px\n\n"
            "⚠️ Note: style numbers don't increase with thickness! "
            "style0=2px (thin), style1=3px (medium), style2=4px (thick), style3=1px (thinnest)\n\n"
            "None leaves the width out, as some saved charts do. Datawrapper then draws "
            "a thin line, 2px."
        ),
    )

    #: The dashing of the line (use LineDash enum or raw API values)
    dash: LineDash | str | None = Field(
        default=None,
        description="The dashing of the line. Use LineDash enum for readability or raw API values (style0, style1, style2, style3).",
    )

    @field_validator("width")
    @classmethod
    def validate_width(cls, v: LineWidth | str | None) -> LineWidth | str | None:
        """Validate width is a valid value.

        Accepts LineWidth enum values, raw API string values, or None.

        Returns:
            The validated value.

        Raises:
            ValueError: If the input is not valid.
        """
        # If it's already a LineWidth enum, or left out, it's valid
        if v is None or isinstance(v, LineWidth):
            return v

        # Define valid raw string values
        valid_values = {"style0", "style1", "style2", "style3", "invisible"}

        if v not in valid_values:
            raise ValueError(
                f"Invalid width: {v}. Use LineWidth enum or valid API values: "
                f"style0, style1, style2, style3, invisible"
            )
        return v

    @field_validator("dash")
    @classmethod
    def validate_dash(cls, v: LineDash | str | None) -> LineDash | str | None:
        """Validate dash is a valid value.

        Accepts LineDash enum values, raw API string values, or None.

        Returns:
            The validated value.

        Raises:
            ValueError: If the input is not valid.
        """
        # None is valid (no dashing)
        if v is None:
            return v

        # If it's already a LineDash enum, it's valid
        if isinstance(v, LineDash):
            return v

        # Define valid raw string values
        valid_values = {"style0", "style1", "style2", "style3"}

        if v not in valid_values:
            raise ValueError(
                f"Invalid dash: {v}. Use LineDash enum or valid API values: "
                f"style0, style1, style2, style3"
            )
        return v

    #: The line color. This is a convenience interface for LineChart.color_category.
    #: During LineChart serialization, each Line.color value is merged into the
    #: chart-level color_category mapping using the line's column name.
    color: ColorValue | None = Field(
        default=None,
        description=(
            "The line color (hex string or Datawrapper-supported color value). "
            "This is a convenience interface for LineChart.color_category."
        ),
    )

    #: Whether or not to show in the color key
    color_key: bool = Field(
        default=False,
        alias="colorKey",
        description="Whether or not to show in the color key",
    )

    #: Whether or not to show a direct label for the line in the right hand margin
    direct_label: bool = Field(
        default=False,
        alias="directLabel",
        description="Whether or not to show a direct label for the line in the right hand margin",
    )

    #: Whether to draw a thin outline around the line, which keeps it readable
    #: where lines cross
    outline: bool = Field(
        default=False,
        alias="bgStroke",
        description="Whether to draw a thin outline around the line, which keeps it readable where lines cross",
    )

    #: Symbols to display on the line (None = disabled, object = enabled)
    symbols: LineSymbol | None = Field(
        default=None,
        description="Symbols to display on the line (None = disabled, object = enabled)",
    )

    #: The value labels for the line (None = disabled, object = enabled)
    value_labels: LineValueLabel | None = Field(
        default=None,
        alias="valueLabels",
        description="The value labels for the line (None = disabled, object = enabled)",
    )

    #: Whether or not to connect missing points
    connect_missing_points: bool = Field(
        default=False,
        alias="connectMissingPoints",
        description="Whether or not to connect missing points",
    )

    @staticmethod
    def serialize_model(line: "Line") -> JsonObject:
        """Serialize a Line instance to API format.

        Args:
            line: The Line instance to serialize

        Returns:
            Dictionary in the API's expected format
        """
        # Convert enum values to their string representations
        width_value = (
            line.width.value if isinstance(line.width, LineWidth) else line.width
        )
        dash_value = None
        if line.dash is not None:
            dash_value = (
                line.dash.value if isinstance(line.dash, LineDash) else line.dash
            )

        line_dict: JsonObject = {
            "title": line.title,
            "colorKey": line.color_key,
            "directLabel": line.direct_label,
            "bgStroke": line.outline,
            "connectMissingPoints": line.connect_missing_points,
        }
        # Left out when not set, so the line follows Datawrapper's own choice.
        if line.interpolation is not None:
            line_dict["interpolation"] = line.interpolation
        if width_value is not None:
            line_dict["width"] = width_value

        # Add symbols if configured (None = disabled)
        if line.symbols is not None:
            line_dict["symbols"] = {
                "enabled": line.symbols.enabled,
                "shape": line.symbols.shape,
                "style": line.symbols.style,
                "on": line.symbols.on,
                "size": line.symbols.size,
                "opacity": line.symbols.opacity,
            }
        else:
            line_dict["symbols"] = {"enabled": False}

        # Add value labels if configured (None = disabled)
        if line.value_labels is not None:
            line_dict["valueLabels"] = {
                "enabled": line.value_labels.enabled,
                "last": line.value_labels.last,
                "first": line.value_labels.first,
                "showCircles": line.value_labels.show_circles,
                "maxInnerLabels": line.value_labels.max_inner_labels,
            }
        else:
            line_dict["valueLabels"] = {"enabled": False}

        # Add dash if set
        if dash_value is not None:
            line_dict["dash"] = dash_value

        return line_dict

    @classmethod
    def deserialize_model(cls, line_name: str, line_config: JsonObject) -> InitData:
        """Deserialize API line config to Line initialization dict.

        Args:
            line_name: The column name for this line
            line_config: The line configuration from the API

        Returns:
            Dictionary that can be used to initialize a Line instance
        """
        config = SettingsReader(line_config)

        # Parse symbols - only create object if enabled in API
        symbols_obj = config.section("symbols")
        symbols = None
        if symbols_obj.get_bool("enabled", False):
            symbols = LineSymbol.model_validate(
                symbols_obj.as_dict(), context=FROM_DATAWRAPPER
            )

        # Parse value labels - only create object if enabled in API
        value_labels_obj = config.section("valueLabels")
        value_labels = None
        if value_labels_obj.get_bool("enabled", False):
            value_labels = LineValueLabel.model_validate(
                value_labels_obj.as_dict(), context=FROM_DATAWRAPPER
            )

        # Build the initialization dict, only including values present in API response
        init_dict: InitData = {
            "column": line_name,
            "symbols": symbols,
            "value_labels": value_labels,
        }
        init_dict.update(
            drop_none(
                {
                    "title": config.get_str("title"),
                    "interpolation": config.get_str("interpolation"),
                    "color": read_color(config, "color"),
                    "color_key": config.get_bool("colorKey"),
                    "direct_label": config.get_bool("directLabel"),
                    "outline": config.get_bool("bgStroke"),
                    "connect_missing_points": config.get_bool("connectMissingPoints"),
                }
            )
        )

        # Always include these (None if not present in API response), so a line saved
        # without a width does not get this library's default.
        init_dict["dash"] = config.get_str("dash")
        init_dict["width"] = config.get_str("width")

        return init_dict


class LineChart(
    AnnotationsMixin,
    GridDisplayMixin,
    GridFormatMixin,
    CustomRangeMixin,
    CustomTicksMixin,
    BaseChart,
):
    """A line chart: how one or more numbers change over time.

    Use it for trends over many dates. When the lines cross and tangle, give each
    its own panel with ``MultipleLineChart``. For a handful of dates, a
    ``ColumnChart`` can be easier to read.

    Data: The first column is the x axis, usually dates, and every other column is a
    line. ``x_column`` names another x axis.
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
                    "chart-type": "d3-lines",
                    "title": "Temperature Over Time",
                    "source_name": "Weather Station",
                    "data": [
                        {"date": "2020/01", "Temperature": 15.0},
                        {"date": "2020/02", "Temperature": 18.0},
                        {"date": "2020/03", "Temperature": 22.0},
                    ],
                    "y_grid": "on",
                    "interpolation": "monotone-x",
                }
            ]
        },
    )

    #: The type of datawrapper chart to create
    chart_type: Literal["d3-lines"] = Field(  # ty: ignore[incompatible-mutable-override]
        default="d3-lines",
        alias="chart-type",
        description="The type of datawrapper chart to create",
    )

    #: The column to use for the x-axis
    x_column: str | None = Field(
        default=None,
        alias="x-column",
        description="The column to use for the x-axis",
    )

    #
    # Horizontal axis (X-axis)
    #
    # Note: x_grid, x_grid_format, custom_range_x, custom_ticks_x inherited from mixins

    #
    # Vertical axis (Y-axis)
    #
    # Note: y_grid, y_grid_format, custom_range_y, custom_ticks_y inherited from mixins

    #: Where the numbers of the vertical axis go:
    #: outside the plot, inside it (above the grid lines), off (hidden) or auto
    #: (outside when there is room, inside on narrow screens)
    y_grid_labels: GridLabelPosition | str = Field(
        default="auto",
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

    #: How the vertical axis grows:
    #: linear (equal steps) or log (each step multiplies the one before)
    scale_y: Literal["linear", "log"] = Field(
        default="linear",
        alias="scale-y",
        description="How the vertical axis grows: linear (equal steps) or log (each step multiplies the one before)",
    )

    #: Whether to add smaller grid lines between the main ones. Only matters when
    #: scale_y is log
    y_grid_subdivide: bool = Field(
        default=True,
        alias="y-grid-subdivide",
        description="Whether to add smaller grid lines between the main ones. Only matters when scale_y is log",
    )

    #
    # Customize lines
    #

    #: The color of everything without a color of its own:
    #: a palette number or a color such as #c71e1d
    base_color: str | int = Field(
        default=0,
        alias="base-color",
        description="The color of everything without a color of its own: a palette number or a color such as #c71e1d",
    )

    #: The interpolation method to use when drawing lines
    interpolation: LineInterpolation | str = Field(
        default="linear",
        description="The interpolation method to use when drawing lines",
    )

    #: Whether to draw a dashed line from the end of a line to its label when the
    #: two are apart. Only matters when lines are labeled directly
    connector_lines: bool = Field(
        default=True,
        alias="connector-lines",
        description="Whether to draw a dashed line from the end of a line to its label when the two are apart. Only matters when lines are labeled directly",
    )

    #: A mapping of layer names to colors
    color_category: dict[str, str | int] = Field(
        default_factory=dict,
        alias="color-category",
        description="A mapping of layer names to colors",
    )

    #: Custom configuration for individual lines
    lines: list[Annotated[Line | JsonObject, Field(union_mode="left_to_right")]] = (
        Field(
            default_factory=list,
            description="Custom configuration for individual lines",
        )
    )

    #: Fills between two lines, or between a line and the baseline, as a list of
    #: AreaFill objects
    area_fills: list[
        Annotated[AreaFill | JsonObject, Field(union_mode="left_to_right")]
    ] = Field(
        default_factory=list,
        alias="area-fills",
        description="Fills between two lines, or between a line and the baseline, as a list of AreaFill objects",
    )

    #
    # Labels
    #

    #: Whether or not to stack the color legend
    stack_color_legend: bool = Field(
        default=False,
        alias="stack-color-legend",
        description="Whether or not to stack the color legend",
    )

    #: Whether or not to color line category labels the same as the line
    label_colors: bool = Field(
        default=False,
        alias="label-colors",
        description="Whether or not to color line category labels the same as the line",
    )

    #: The amount of margin to leave for the right hand side for labels
    label_margin: int = Field(
        default=0,
        alias="label-margin",
        description="The amount of margin to leave for the right hand side for labels. Zero is automatically calculated.",
    )

    #: The number format for value labels (use DateFormat or NumberFormat enum or custom format strings)
    value_labels_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="value-labels-format",
        description="The number format for value labels. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #: Whether to color number values labels the same as the line
    value_label_colors: bool = Field(
        default=True,
        alias="value-label-colors",
        description="Whether to color number values labels the same as the line",
    )

    #
    # Tooltips
    #

    #: Whether to show a box with the values when a reader points at the chart
    show_tooltips: bool = Field(
        default=True,
        alias="show-tooltips",
        description="Whether to show a box with the values when a reader points at the chart",
    )

    #: The format of the horizontal axis value in tooltips. Use DateFormat for
    #: dates, NumberFormat for numbers or a custom format string. When not set,
    #: the format of the horizontal axis is used
    tooltip_x_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="tooltip-x-format",
        description="The format of the horizontal axis value in tooltips. Use DateFormat for dates, NumberFormat for numbers or a custom format string. When not set, the format of the horizontal axis is used",
    )

    #: The format of the number tooltip (use DateFormat or NumberFormat enum or custom format strings)
    tooltip_number_format: DateFormat | NumberFormat | str = Field(
        default="",
        alias="tooltip-number-format",
        description="The format of the number tooltip. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    #
    # Appearance
    #

    #: How to set the plot height (managed by PlotHeight serializer, not directly serialized)
    plot_height_mode: PlotHeightMode | str = Field(
        default="fixed",
        alias="plot-height-mode",
        description="How to set the plot height (managed by PlotHeight serializer)",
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

    check_interpolation = choice_validator("interpolation", enum=LineInterpolation)
    check_plot_height_mode = choice_validator("plot_height_mode", enum=PlotHeightMode)
    check_grid = choice_validator("x_grid", "y_grid", enum=GridDisplay, allow_bool=True)
    check_y_labels = choice_validator("y_grid_labels", enum=GridLabelPosition)
    check_y_label_align = choice_validator("y_grid_label_align", enum=GridLabelAlign)
    check_custom_ranges = pair_validator("custom_range_x", "custom_range_y")

    def _validated_lines(self) -> list[Line]:
        """Return line configs as Line models, validating dict inputs once."""
        return [
            Line.model_validate(line_obj) if isinstance(line_obj, dict) else line_obj
            for line_obj in self.lines
        ]

    def _color_category_from_lines(self, lines: list[Line]) -> dict[str, str | int]:
        """Return color-category entries declared on individual Line objects.

        Line.color is a convenience interface for the chart-level
        color_category mapping. It intentionally does not replace or serialize
        inside Datawrapper's per-line config object.
        """
        line_colors: dict[str, str | int] = {}
        for line_config in lines:
            if line_config.color is not None:
                line_colors[line_config.column] = line_config.color

        return line_colors

    def _merged_color_category(self, lines: list[Line]) -> dict[str, str | int]:
        """Merge legacy color_category with Line.color convenience values.

        Explicit color_category values remain fully supported. When a line-level
        convenience color names a column that is also present in color_category,
        the values must match. Raising here avoids silently choosing one source
        over the other for ambiguous input.

        Returns:
            The resulting dictionary.

        Raises:
            ValueError: If the input is not valid.
        """
        color_category = dict(self.color_category)
        for column, color in self._color_category_from_lines(lines).items():
            if column in color_category and color_category[column] != color:
                raise ValueError(
                    "Conflicting colors for line "
                    f"{column!r}: color_category has {color_category[column]!r} "
                    f"but Line.color has {color!r}. Use one source of truth or "
                    "make the values match."
                )
            color_category[column] = color

        return color_category

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary.

        Returns:
            The serialized data as a dictionary.
        """
        # Call the parent class's serialize_model method
        model: JsonObject = super().serialize_model()
        line_configs = self._validated_lines()
        color_category = self._merged_color_category(line_configs)

        # Set the x column in the axes, keeping Datawrapper's own entries
        self._merge_axes(
            model,
            {"x": self.x_column} if self.x_column not in (None, "") else {},
            modelled=("x",),
        )

        # Add chart specific properties
        visualize = writable_section(model, "metadata", "visualize")
        lines_data: JsonObject = {}
        visualize_data: JsonObject = {
            # Horizontal axis (from mixins)
            **self._serialize_grid_config(),
            **self._serialize_grid_format(),
            **self._serialize_custom_range(),
            **self._serialize_custom_ticks(),
            # Vertical axis (chart-specific)
            "y-grid-labels": self.y_grid_labels,
            "y-grid-label-align": self.y_grid_label_align,
            "scale-y": self.scale_y,
            "y-grid-subdivide": self.y_grid_subdivide,
            # Customize lines
            "base-color": self.base_color,
            "interpolation": self.interpolation,
            "connector-lines": self.connector_lines,
            "color-category": ColorCategory.serialize(color_category),
            # Labels
            "stack-color-legend": self.stack_color_legend,
            "label-colors": self.label_colors,
            "value-labels-format": self.value_labels_format,
            "value-label-colors": self.value_label_colors,
            # Tooltips
            "show-tooltips": self.show_tooltips,
            "tooltip-x-format": self.tooltip_x_format,
            "tooltip-number-format": self.tooltip_number_format,
            # Appearance
            **PlotHeight.serialize(
                self.plot_height_mode,
                self.plot_height_fixed,
                self.plot_height_ratio,
            ),
            # Initialize empty structures
            "lines": lines_data,
            "custom-area-fills": ModelListSerializer.serialize(
                self.area_fills, AreaFill
            ),
        }

        visualize.update(visualize_data)

        # The label margin is Datawrapper's labelMargin object. The older
        # "label-margin" number is deprecated, so it is never written by the
        # library. Written when changed, already saved, or set on purpose (so a
        # reset is sent). Once the object is written it replaces any older number
        # saved on the chart (a stored 0 means automatic and is left alone).
        if (
            self.label_margin
            or "labelMargin" in visualize
            or "label_margin" in self.model_fields_set
        ):
            if bool(visualize.get("label-margin")):
                visualize.pop("label-margin")
            margin = writable_section(visualize, "labelMargin")
            if self.label_margin:
                margin["custom"] = True
                margin["size"] = self.label_margin
            else:
                margin["custom"] = False
        visualize.update(self._serialize_annotations())

        # Add line configurations
        for line_config in line_configs:
            lines_data[line_config.column] = Line.serialize_model(line_config)

        # Return the serialized data
        return model

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response including line chart specific fields.

        A setting that is missing, ``null`` or the wrong kind of value (a number
        where text goes) is left out, so the field keeps its default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the LineChart model
        """
        # Call parent to get base fields
        init_data = super().deserialize_model(api_response)

        # Read each section once, then each setting with the getter for its kind
        metadata = SettingsReader(api_response).section("metadata")
        visualize = metadata.section("visualize")

        # Datawrapper saves the margin as an object, e.g.
        # {"custom": true, "size": 150, "autoMobile": false}. When custom is on,
        # its size is the margin. A chart saved long ago has only the older
        # "label-margin" number, which is read when the object is absent.
        label_margin = None
        if visualize.has("labelMargin"):
            margin = visualize.section("labelMargin")
            if margin.get("custom") is True:
                label_margin = margin.get_int("size")
        else:
            label_margin = visualize.get_int("label-margin") or None

        # A color (text) or a palette index (a number)
        base_color = visualize.get_str("base-color")
        if base_color is None:
            base_color = visualize.get_int("base-color")

        init_data.update(
            drop_none(
                {
                    "x_column": metadata.section("axes").get_str("x"),
                    # Vertical axis (chart-specific)
                    "y_grid_labels": visualize.get_str("y-grid-labels"),
                    "y_grid_label_align": visualize.get_str("y-grid-label-align"),
                    "scale_y": visualize.get_str("scale-y"),
                    "y_grid_subdivide": visualize.get_bool("y-grid-subdivide"),
                    # Customize lines
                    "base_color": base_color,
                    "interpolation": visualize.get_str("interpolation"),
                    "connector_lines": visualize.get_bool("connector-lines"),
                    # Labels
                    "stack_color_legend": visualize.get_bool("stack-color-legend"),
                    "label_colors": visualize.get_bool("label-colors"),
                    "label_margin": label_margin,
                    "value_labels_format": visualize.get_str("value-labels-format"),
                    "value_label_colors": visualize.get_bool("value-label-colors"),
                    # Tooltips
                    "show_tooltips": visualize.get_bool("show-tooltips"),
                    "tooltip_x_format": visualize.get_str("tooltip-x-format"),
                    "tooltip_number_format": visualize.get_str("tooltip-number-format"),
                }
            )
        )

        # Parse color-category using utility. Preserve the legacy chart-level
        # color_category mapping as the source of truth during deserialization;
        # line-level colors are a write-time convenience only.
        color_data = ColorCategory.deserialize(visualize.get("color-category"))
        init_data["color_category"] = color_data["color_category"]

        # Parse lines configuration
        init_data["lines"] = [
            Line.deserialize_model(line_name, line_config)
            for line_name, line_config in visualize.section("lines").as_dict().items()
            if isinstance(line_config, dict)
        ]

        # Parse area fills using AreaFill.deserialize_model
        area_fills_data = AreaFill.deserialize_model(visualize.get("custom-area-fills"))

        # Convert dicts to AreaFill objects
        init_data["area_fills"] = [
            AreaFill.model_validate(fill_dict, context=FROM_DATAWRAPPER)
            for fill_dict in area_fills_data
        ]

        # Settings the shared mixins and serializers read
        shared = visualize.as_dict()
        init_data.update(cls._deserialize_grid_config(shared))
        init_data.update(cls._deserialize_grid_format(shared))
        init_data.update(cls._deserialize_custom_range(shared))
        init_data.update(cls._deserialize_custom_ticks(shared))
        init_data.update(PlotHeight.deserialize(shared))
        init_data.update(cls._deserialize_annotations(shared))

        return init_data
