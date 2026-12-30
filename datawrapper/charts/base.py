import csv
import io
import json
import os
import warnings
from collections.abc import Mapping
from copy import deepcopy
from functools import reduce
from typing import Any, ClassVar, Literal, Self, TypedDict, get_args

import pandas as pd
import requests
from IPython.display import IFrame
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    PrivateAttr,
    ValidationInfo,
    field_validator,
    model_validator,
)

from datawrapper.__main__ import Datawrapper
from datawrapper.chart_data import ChartDataReader
from datawrapper.charts.checks import ChartChecker, ChartProblem
from datawrapper.charts.models import Annotate, Describe, Publish, Transform, Visualize
from datawrapper.charts.models.chart_info import ChartInfo
from datawrapper.charts.models.computed_columns import ComputedColumn
from datawrapper.charts.models.known_settings import (
    FROM_DATAWRAPPER,
    KnownSettings,
    reading_from_datawrapper,
)
from datawrapper.charts.models.settings import (
    InitData,
    JsonObject,
    SettingsReader,
    drop_none,
    writable_section,
)
from datawrapper.charts.models.transforms import ColumnFormat
from datawrapper.charts.removals import SavedSettings
from datawrapper.exceptions import FailedRequestError, InvalidRequestError


def _deep_merge(base: JsonObject, overlay: JsonObject) -> JsonObject:
    """Return a copy of ``base`` with ``overlay`` merged in, recursing into dicts.

    Args:
        base: The settings to start from. It is not changed.
        overlay: The settings to lay on top. Where both sides hold a dictionary,
            the two are merged key by key; anywhere else the overlay wins.

    Returns:
        A new dictionary.

    Examples:
        >>> _deep_merge({"a": {"x": 1, "y": 2}, "b": 1}, {"a": {"y": 3}})
        {'a': {'x': 1, 'y': 3}, 'b': 1}
    """
    merged = deepcopy(base)
    for key, value in overlay.items():
        existing = merged.get(key)
        if isinstance(value, dict) and isinstance(existing, dict):
            merged[key] = _deep_merge(existing, value)
        else:
            merged[key] = deepcopy(value)
    return merged


class _LiveDataArguments(TypedDict, total=False):
    """The client argument a chart with live data adds to a save."""

    external_data_url: str


class _PlaceArguments(TypedDict, total=False):
    """The client arguments that choose where a new chart goes."""

    organization_id: str
    workspace: str


class _PublishArguments(TypedDict, total=False):
    """The client arguments that change how a chart is published."""

    wait_for_images: bool
    call_webhooks: bool


class BaseChart(KnownSettings):
    """A base class for Datawrapper charts published via its API."""

    #: Whether this chart type sizes its own height from its data (as bar charts
    #: do). Such charts should be exported with ``height="auto"``.
    sizes_own_height: ClassVar[bool] = False

    #: Reads the data of a chart loaded from Datawrapper. The text of the cells
    #: is kept, because ``update()`` uploads that data again.
    data_reader: ClassVar[ChartDataReader] = ChartDataReader(keep_text=True)

    #: Chart types whose data is not a table, such as a locator map's JSON list
    #: of markers. ``data`` holds it as text, exactly as Datawrapper has it.
    text_data_chart_types: ClassVar[frozenset[str]] = frozenset({"locator-map"})

    #: What Datawrapper last said about the chart. Read it through ``info``.
    _info: ChartInfo | None = PrivateAttr(default=None)

    #: The data this chart had when it was opened, for ``check()``
    _opened_data: object = PrivateAttr(default=None)

    #: The chart ID and text of the text data last read or saved, so update()
    #: does not upload data that has not changed.
    _saved_text_data: tuple[str, str] | None = PrivateAttr(default=None)

    #: What the fields held when this chart was last read or saved, so update()
    #: can tell what has been removed since.
    _saved_settings: SavedSettings | None = PrivateAttr(default=None)

    #: The live data address Datawrapper last had, as far as this object knows.
    #: Empty for a new chart and for one that is not live.
    _saved_live_url: str = PrivateAttr(default="")

    #: What ``computed_columns`` held when this chart was made. While it is the same,
    #: computed columns the user puts straight into ``raw_metadata`` are kept. ``None``
    #: once the user has given or saved other columns, which then always count.
    _computed_as_read: list[ComputedColumn] | None = PrivateAttr(default=None)

    #: The names of the computed columns in the ``raw_metadata`` this chart was made
    #: with. They are not checked, so a chart read from Datawrapper can be saved.
    _computed_names_as_read: list[str] = PrivateAttr(default_factory=list[str])

    #: Whether those computed columns were a dictionary, as on older charts.
    _computed_as_dictionary: bool = PrivateAttr(default=False)

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        validate_assignment=True,
        validate_default=True,
        use_enum_values=True,
        json_schema_extra={
            "examples": [
                # Example 1: A simple chart without much configuration
                {
                    "chart_type": "d3-lines",
                    "title": "Sample Chart Title",
                    "source_name": "Reuters",
                    "language": "en-US",
                },
                # Example 2: Transform as dict (using Python field names)
                {
                    "chart_type": "d3-lines",
                    "title": "Sample Chart Title",
                    "source_name": "Reuters",
                    "language": "en-US",
                    "transformations": {
                        "transpose": False,
                        "vertical_header": True,
                        "horizontal_header": True,
                        "column_order": [0, 1, 2],
                        "column_format": [{"column": "sales", "type": "number"}],
                    },
                },
                # Example 3: Transform as dict (using the API's names, called aliases)
                {
                    "chart_type": "d3-lines",
                    "title": "Sample Chart Title",
                    "source_name": "Reuters",
                    "language": "en-US",
                    "transformations": {
                        "transpose": False,
                        "vertical-header": True,
                        "horizontal-header": True,
                        "column-order": [0, 1, 2],
                        "column-format": [
                            {"column": "sales", "type": "number", "number-prepend": "$"}
                        ],
                        "external-data": "",
                        "use-datawrapper-cdn": True,
                        "upload-method": "copy",
                    },
                },
            ]
        },
    )

    #: The Datawrapper visualization type to create. Typed subclasses narrow this
    #: field to the chart types they fully model, while BaseChart intentionally
    #: accepts any non-empty type supported by the Datawrapper API so maps
    #: and newly added visualization types still have an object-oriented path.
    #: Each subclass narrows this to one fixed value, which ty reports as an unsafe
    #: override of a writable field (``incompatible-mutable-override``). The narrowing
    #: is kept so editors see the exact type, and pydantic rejects other values on
    #: assignment (``validate_assignment=True``), so each subclass line carries a
    #: ``ty: ignore`` for that one rule.
    chart_type: str = Field(
        alias="chart-type", description="The type of datawrapper chart to create"
    )

    #
    # Data
    #

    #: The data to use for the chart. A locator map has no table, so its data is
    #: the text of its marker file (JSON).
    # Rows can hold any cell value (numpy numbers, dates), so they stay Any.
    #: The data to use for the chart. For a locator map, the text of its marker file
    #: (JSON).
    data: pd.DataFrame | list[dict[str, Any]] | str = Field(
        default_factory=list[dict[str, Any]],
        description=(
            "The data to use for the chart. For a locator map, the text of its "
            "marker file (JSON)."
        ),
    )

    #: The web address of a data file Datawrapper keeps reading, so the chart stays up
    #: to date after it is published. Empty when the chart is not live. A locator map
    #: cannot use it. See :meth:`update` for how it affects ``data``.
    live_data_url: str = Field(
        default="",
        description=(
            "The web address of a data file Datawrapper keeps reading, so the chart "
            "stays up to date. Empty when the chart is not live. Whether readers get "
            "the file through Datawrapper's servers is set by "
            "transformations.use_datawrapper_cdn (on by default). update() does not "
            "upload data for a live chart. A locator map cannot use it."
        ),
    )

    #: The metadata options for the data columns in the "Check and Describe" tab.
    #: A dictionary is read as a ``Transform``. Keys it does not know are dropped,
    #: with an "unrecognized transformations key(s)" warning.
    transformations: Transform | JsonObject = Field(
        default_factory=Transform,
        description=(
            'The metadata options for the data columns in the "Check and Describe" '
            "tab. A dictionary is read as a Transform; keys it does not know are "
            "dropped with a warning."
        ),
    )

    #: Columns Datawrapper adds to the data by working out a formula. Other settings
    #: can use them by name. They do nothing on a locator map, which has no table.
    computed_columns: list[ComputedColumn] = Field(
        default_factory=list[ComputedColumn],
        alias="computed-columns",
        description=(
            "Columns Datawrapper adds to the data by working out a formula, such as "
            'ComputedColumn(name="Total", formula="a + b"). Other settings can use '
            "them by name. They do nothing on a locator map, which has no table."
        ),
    )

    #
    # Description
    #

    #: The headline that appears above the chart
    title: str = Field(
        default="", description="The headline that appears above the chart"
    )

    #: The intro text that appears above the chart
    intro: str = Field(
        default="", description="The intro text that appears above the chart"
    )

    #: The footnotes that appear below the chart
    notes: str = Field(
        default="", description="The footnotes that appear below the chart"
    )

    #: The source name that appears below the chart
    source_name: str = Field(
        default="",
        alias="source-name",
        description="The source name that appears below the chart",
    )

    #: The source URL that appears below the chart
    source_url: str = Field(
        default="",
        alias="source-url",
        description="The source URL that appears below the chart",
    )

    #: The byline that appears below the chart
    byline: str = Field(
        default="", description="The byline that appears below the chart"
    )

    #: The alternative text for screen readers
    aria_description: str = Field(
        default="",
        alias="aria-description",
        description="The alternative text for screen readers",
    )

    #: Whether or not to hide the title
    hide_title: bool = Field(
        default=False,
        alias="hide-title",
        description="Whether or not to hide the title",
    )

    #
    # Layout
    #

    #: The locale of the chart, which defines decimal and thousand separators as well as translations of month and weekday names.
    language: str = Field(
        default="en-US",
        description="The locale of the chart, which defines decimal and thousand separators as well as translations of month and weekday names.",
    )

    #: The theme of the chart
    theme: str = Field(default="datawrapper", description="The theme of the chart")

    #: Whether the chart should automatically flip to dark mode when the user's system is in dark mode
    auto_dark_mode: bool = Field(
        default=False,
        alias="autoDarkMode",
        description="Whether the chart should automatically flip to dark mode when the user's system is in dark mode",
    )

    #: Whether colors adjust automatically for readers in dark mode. Turn it off
    #: to keep the same colors
    dark_mode_invert: bool = Field(
        default=True,
        alias="dark-mode-invert",
        description="Whether colors adjust automatically for readers in dark mode. Turn it off to keep the same colors",
    )

    #: Whether to allow data downloads
    get_the_data: bool = Field(
        default=False,
        alias="get-the-data",
        description=(
            "Whether to allow data downloads. When not set, the default of the "
            "team and theme applies."
        ),
    )

    #: Whether to allow PNG download
    download_image: bool = Field(
        default=False,
        alias="download-image",
        description=(
            "Whether to allow PNG download. When not set, the default of the "
            "team and theme applies."
        ),
    )

    #: Whether to allow PDF download
    download_pdf: bool = Field(
        default=False,
        alias="download-pdf",
        description=(
            "Whether to allow PDF download. When not set, the default of the "
            "team and theme applies."
        ),
    )

    #: Whether to allow SVG download
    download_svg: bool = Field(
        default=False,
        alias="download-svg",
        description=(
            "Whether to allow SVG download. When not set, the default of the "
            "team and theme applies."
        ),
    )

    #: Whether to allow embedding
    embed: bool = Field(
        default=False,
        description=(
            "Whether to allow embedding. When not set, the default of the team "
            "and theme applies."
        ),
    )

    #: Whether to attribute the chart to datawrapper
    force_attribution: bool = Field(
        default=False,
        alias="force-attribution",
        description="Whether to attribute the chart to datawrapper",
    )

    #: Whether to show social media share buttons
    share_buttons: bool = Field(
        default=False, description="Whether to show social media share buttons"
    )

    #: The web address the share buttons send people to. When empty, Datawrapper
    #: uses the chart's own address
    share_url: str = Field(
        default="",
        description="The web address the share buttons send people to. When empty, Datawrapper uses the chart's own address",
    )

    #: Whether to show a logo
    logo: bool = Field(
        default=False,
        description=(
            "Whether to show a logo. When not set, the default of the team and "
            "theme applies."
        ),
    )

    #: The id of the logo to show
    logo_id: str = Field(
        default="",
        description=(
            "The id of the logo to show. When not set, the default of the team "
            "and theme applies."
        ),
    )

    #: A dictionary of custom tags to attach to the chart
    custom: JsonObject = Field(
        default_factory=dict,
        description="A dictionary of custom tags to attach to the chart",
    )

    #
    # Chart Settings
    #

    #: Whether to allow other users to fork this visualization. Datawrapper only accepts
    #: this when a chart is created; ``update()`` does not send it.
    forkable: bool = Field(
        default=True,
        description="Whether to allow other users to fork this visualization",
    )

    #: The chart ID after creation (populated by create() method)
    chart_id: str | None = Field(
        default=None,
        description="The chart ID after creation (populated by create() method)",
        exclude=True,  # Don't include in serialization
    )

    #: Raw Datawrapper metadata loaded from the API. This is primarily used by the
    #: BaseChart compatibility shim to preserve map, table and newly added
    #: visualization settings that do not yet have typed Python fields.
    raw_metadata: JsonObject = Field(
        default_factory=dict,
        alias="metadata",
        description="Raw Datawrapper metadata preserved for compatibility",
        exclude=True,
    )

    @field_validator("chart_type")
    @classmethod
    def validate_chart_type(cls, value: str) -> str:
        """Require a non-empty Datawrapper visualization type.

        The base class deliberately avoids a hardcoded allowlist so it can act as a
        compatibility shim for chart, map and table types that do not yet have a
        typed Python class. Subclasses keep their narrower Literal annotations.

        Returns:
            The validated value.

        Raises:
            ValueError: If the input is not valid.
        """
        if not isinstance(value, str) or not value.strip():
            raise ValueError("chart_type must be a non-empty string")
        return value

    @field_validator("data")
    @classmethod
    def validate_data_kind(cls, value: object, info: ValidationInfo) -> object:
        """Match the kind of data to the kind of chart: a table or text.

        Args:
            value: The data being set.
            info: Holds the fields checked so far, including ``chart_type``.

        Returns:
            The data, unchanged.

        Raises:
            ValueError: If text is given to a chart type that takes a table, or
                a table with rows to one that takes text.

        Examples:
            >>> BaseChart(chart_type="locator-map", data='{"markers": []}').data
            '{"markers": []}'
        """
        chart_type = info.data.get("chart_type")
        if isinstance(value, str) and chart_type not in cls.text_data_chart_types:
            raise ValueError("data must be a DataFrame or a list of dictionaries")
        is_table = isinstance(value, pd.DataFrame | list) and len(value) > 0
        if is_table and chart_type in cls.text_data_chart_types:
            raise ValueError(f"data for a {chart_type} chart must be JSON text")
        return value

    #
    # Serialization methods for preparing data for API upload
    #

    def _write_when_used(
        self, visualize: JsonObject, key: str, field_name: str, value: JsonValue
    ) -> None:
        """Save a setting only when this chart uses it.

        It is saved when the field was set, when its value is no longer the starting one
        (a list can be added to without being set), or when the chart already had the
        setting on Datawrapper. Otherwise it is left out, so other charts are saved exactly as
        they were before the field existed.

        Args:
            visualize: The ``visualize`` settings to add to, changed in place.
            key: The name Datawrapper saves the setting under, such as ``"sort-by"``.
            field_name: The name of the field, such as ``"sort_by"``.
            value: What to save.

        Returns:
            None. The ``visualize`` settings are changed in place.

        Examples:
            >>> chart = BaseChart(chart_type="d3-bars", title="A chart")
            >>> visualize = {}
            >>> chart._write_when_used(visualize, "thick", "thick_bars", False)
            >>> visualize
            {}
            >>> chart._write_when_used(visualize, "headline", "title", "A chart")
            >>> visualize
            {'headline': 'A chart'}
        """
        start = (
            type(self).model_fields[field_name].get_default(call_default_factory=True)
        )
        if (
            field_name in self.model_fields_set
            or key in visualize
            or getattr(self, field_name) != start
        ):
            visualize[key] = value

    @staticmethod
    def _merge_axes(
        model: JsonObject, axes: Mapping[str, JsonValue], modelled: tuple[str, ...]
    ) -> None:
        """Add column settings to the chart's ``axes`` without dropping others.

        A chart read from Datawrapper can hold ``axes`` entries this library does
        not model (for example ``labels`` and ``bars`` on a stacked bar chart).
        Assigning a new dict would throw those away, so the new entries are
        merged into the existing ones instead. The keys in ``modelled`` belong to
        this chart's own fields: they are taken from ``axes`` only, so clearing a
        field in code also clears it here.

        Args:
            model: The serialized chart; its ``metadata["axes"]`` is updated in place.
            axes: The axes entries this chart writes, such as ``{"x": "year"}``.
            modelled: Every axes key this chart has a field for.

        Returns:
            None. The ``model`` is changed in place.

        Example:
            If the saved chart already has ``{"labels": "Name", "bars": ["a"]}``,
            ``axes`` is ``{"groups": "g"}`` and ``modelled`` is ``("groups",)``,
            the result is ``{"labels": "Name", "bars": ["a"], "groups": "g"}``.
        """
        metadata = writable_section(model, "metadata")
        existing = SettingsReader(metadata).section("axes").as_dict()
        merged = {key: value for key, value in existing.items() if key not in modelled}
        merged.update(axes)
        if merged or "axes" in metadata:
            metadata["axes"] = merged

    def _write_computed_columns(self, describe: JsonObject) -> None:
        """Put the computed columns into the ``describe`` settings.

        If ``computed_columns`` has not been changed, what ``raw_metadata`` holds is
        left exactly as it is.

        Args:
            describe: The ``describe`` settings. They are changed in place.

        Returns:
            None.

        Raises:
            ValueError: If Datawrapper could not tell two of the columns apart.

        Examples:
            >>> chart = BaseChart(
            ...     chart_type="d3-lines",
            ...     computed_columns=[{"name": "a", "formula": "1"}],
            ... )
            >>> describe: JsonObject = {}
            >>> chart._write_computed_columns(describe)
            >>> describe
            {'computed-columns': [{'name': 'a', 'formula': '1'}]}
        """
        key = "computed-columns"
        # A dictionary appended to the list has not been checked yet.
        columns = [
            ComputedColumn.model_validate(item) for item in self.computed_columns
        ]
        if [column.name for column in columns] != self._computed_names_as_read:
            ComputedColumn.check_names(columns)
        if key in describe and (
            columns == self._computed_as_read
            or columns == ComputedColumn.read_list(describe[key])
        ):
            return
        if columns:
            describe[key] = ComputedColumn.write_list(
                columns, self._computed_as_dictionary
            )
        else:
            describe.pop(key, None)

    def _computed_names(self) -> list[str]:
        """Give the names of the columns Datawrapper computes.

        Returns:
            The names, without spaces around them, in the order they are saved.

        Examples:
            >>> BaseChart(chart_type="d3-lines")._computed_names()
            []
        """
        columns = [
            ComputedColumn.model_validate(item) for item in self.computed_columns
        ]
        describe = SettingsReader(self.raw_metadata).section("describe")
        if describe.has("computed-columns") and columns == self._computed_as_read:
            columns = ComputedColumn.read_list(describe.get("computed-columns"))
        return [column.name.strip() for column in columns]

    def _live_url(self) -> str:
        """Give the live data address the next save will use.

        ``live_data_url`` wins when it has been changed since the chart was last
        read or saved (on a new chart, when it is not empty). Otherwise
        ``transformations`` decides: the chart is live when its upload method is
        ``"external-data"`` and it has an address.

        Returns:
            The address, or empty text when the chart will not be live.

        Raises:
            ValueError: If ``live_data_url`` is set on a chart whose data is not a
                table, such as a locator map.

        Examples:
            >>> BaseChart(chart_type="d3-bars")._live_url()
            ''
            >>> BaseChart(
            ...     chart_type="d3-bars", live_data_url="https://example.com/a.csv"
            ... )._live_url()
            'https://example.com/a.csv'
        """
        if self.chart_type in self.text_data_chart_types:
            if self.live_data_url:
                raise ValueError(
                    f"A {self.chart_type} chart cannot use live_data_url, because its "
                    "data is not a table. Set it back to empty text."
                )
            return ""
        if self.live_data_url != self._saved_live_url:
            return self.live_data_url
        transforms = Transform.model_validate(self.transformations)
        if transforms.upload_method != "external-data":
            return ""
        return transforms.external_data

    def _live_field_changes(self) -> JsonObject:
        """Give the ``data`` settings that a change to ``live_data_url`` calls for.

        Returns:
            The ``upload_method`` and ``external_data`` to use in place of those in
            ``transformations``. Empty when ``live_data_url`` has not been changed.

        Examples:
            >>> BaseChart(chart_type="d3-bars")._live_field_changes()
            {}
        """
        url = self._live_url()
        if self.live_data_url == self._saved_live_url:
            return {}
        return {
            "upload_method": "external-data" if url else "copy",
            "external_data": url,
        }

    @staticmethod
    def _cdn_address(chart_id: str) -> str:
        """Give the address of the copy of the live data Datawrapper serves.

        Args:
            chart_id: The chart.

        Returns:
            The address.

        Examples:
            >>> BaseChart._cdn_address("abc12")
            'https://static.dwcdn.net/data/abc12.csv'
        """
        return f"https://static.dwcdn.net/data/{chart_id}.csv"

    def _uses_cdn(self) -> bool:
        """Say whether readers get live data through Datawrapper's servers.

        Returns:
            The value of ``transformations.use_datawrapper_cdn``.

        Examples:
            >>> BaseChart(chart_type="d3-bars")._uses_cdn()
            True
        """
        return Transform.model_validate(self.transformations).use_datawrapper_cdn

    def _note_saved_live_data(self) -> None:
        """Make the fields agree with the live data settings Datawrapper now has.

        Returns:
            None.

        Examples:
            >>> chart._note_saved_live_data()  # doctest: +SKIP
        """
        if self.chart_type in self.text_data_chart_types:
            return
        url = self._live_url()
        changes = self._live_field_changes()
        if changes:
            transforms = Transform.model_validate(self.transformations)
            self.transformations = transforms.model_copy(update=changes)
        if self.live_data_url != url:
            self.live_data_url = url
        self._saved_live_url = url

    def serialize_model(self) -> JsonObject:
        """Serialize the chart for the Datawrapper API.

        A live chart also gets ``externalData``: its source address, or, when
        Datawrapper's servers are used and the chart has an ID, the address of
        the copy they serve. A chart whose live data was just turned off gets an
        empty ``externalData``. Other charts get no such key.

        Returns:
            The settings, without the data.

        Raises:
            ValueError: If a field holds a value that cannot be saved.

        Examples:
            >>> model = BaseChart(chart_type="d3-bars").serialize_model()
            >>> model["type"], "externalData" in model
            ('d3-bars', False)
        """
        # Create a dict with the bare minimum provided by the base chart class
        # This will be supplemented by subclasses tailored to individual chart types
        # Start with root-level metadata required by Datawrapper API
        dw_obj: JsonObject = {
            "type": self.chart_type,  # Note: API expects "type", not "chart-type"
            "title": self.title,
            "language": self.language,
        }

        # Only include theme if it's not empty
        if self.theme:
            dw_obj["theme"] = self.theme

        # Set the transformations, with any change made through live_data_url
        live_url = self._live_url()
        data_section = (
            Transform.model_validate(self.transformations)
            .model_copy(update=self._live_field_changes())
            .model_dump(by_alias=True)
        )
        if live_url:
            if not self._uses_cdn():
                dw_obj["externalData"] = live_url
            elif self.chart_id not in (None, ""):
                dw_obj["externalData"] = self._cdn_address(self.chart_id)
        elif self._saved_live_url:
            dw_obj["externalData"] = ""

        # Validate the Describe data
        describe = Describe.model_validate(
            {
                "intro": self.intro,
                "byline": self.byline,
                "source-name": self.source_name,
                "source-url": self.source_url,
                "aria-description": self.aria_description,
                "hide-title": self.hide_title,
            }
        )

        # Validate the Annotate data
        annotate = Annotate.model_validate(
            {
                "notes": self.notes,
            }
        )

        # Validate the Visualize data
        visualize = Visualize.model_validate(
            {
                "dark-mode-invert": self.dark_mode_invert,
                "sharing": {
                    "enabled": self.share_buttons,
                    "url": self.share_url,
                },
            }
        )

        # Validate the Publish data. Only the footer blocks and logo settings
        # that were set go out, so a new chart gets its team's and theme's
        # defaults (such as the theme's logo) instead of having them turned off.
        blocks: JsonObject = {
            alias: getattr(self, name)
            for name, alias in (
                ("get_the_data", "get-the-data"),
                ("download_image", "download-image"),
                ("download_pdf", "download-pdf"),
                ("download_svg", "download-svg"),
                ("embed", "embed"),
            )
            if name in self.model_fields_set
        }
        logo: JsonObject = {
            key: getattr(self, name)
            for name, key in (("logo_id", "id"), ("logo", "enabled"))
            if name in self.model_fields_set
        }
        if logo:
            blocks["logo"] = logo
        publish = Publish.model_validate(
            {
                "autoDarkMode": self.auto_dark_mode,
                "force-attribution": self.force_attribution,
                "blocks": blocks,
            }
        )

        # Create the metadata section in the proper Datawrapper order. Start with
        # raw API metadata when present so BaseChart can round-trip unsupported
        # map/table/new-type settings while still overlaying the common typed fields.
        metadata: JsonObject = deepcopy(self.raw_metadata) if self.raw_metadata else {}
        existing_data = metadata.get("data")
        metadata["data"] = (
            {**existing_data, **data_section}
            if isinstance(existing_data, dict)
            else data_section
        )
        if self.chart_type in self.text_data_chart_types:
            # Tells Datawrapper the data is a JSON file, as add_json() does.
            metadata["data"]["json"] = True
        # Layer each section as model defaults, then the raw API metadata, then
        # the values set from this chart's fields. Merging deeply keeps settings
        # the models do not cover, such as describe's number formatting,
        # sharing.auto or extra publish blocks, instead of resetting them.
        for section_name, section in {
            "describe": describe,
            "visualize": visualize,
            "publish": publish,
            "annotate": annotate,
        }.items():
            metadata[section_name] = reduce(
                _deep_merge,
                [
                    # Publish has no default layer: blocks that were not set are
                    # left to the team's and theme's defaults (see above).
                    {} if section is publish else section.model_dump(by_alias=True),
                    SettingsReader(metadata).section(section_name).as_dict(),
                    section.model_dump(by_alias=True, exclude_unset=True),
                ],
            )
        self._write_computed_columns(writable_section(metadata, "describe"))
        metadata["custom"] = self.custom
        dw_obj["metadata"] = metadata

        # Return the obj
        return dw_obj

    def serialize_data(self) -> str | None:
        """Convert data to the text that is uploaded.

        Returns:
            The data as CSV with LF row endings, or unchanged text (a locator map's
            marker file). ``None`` if data is empty.
        """
        if isinstance(self.data, str):
            return self.data if self.data.strip() else None

        # Check if data is empty
        if isinstance(self.data, pd.DataFrame):
            if self.data.empty:
                return None
        elif not bool(self.data):
            return None

        # Gallery fingerprints include the exact CSV text on every platform.
        df = (
            self.data
            if isinstance(self.data, pd.DataFrame)
            else pd.DataFrame(self.data)
        )
        return df.to_csv(index=False, encoding="utf-8", lineterminator="\n")

    def check(self) -> list[ChartProblem]:
        """Look over the chart for likely mistakes, without a token or the network.

        Datawrapper accepts many charts that make no sense and says nothing. This
        finds common causes: names of columns that are not in the data, text that is
        not a color, numbers written as text, formats from other tools, notes far
        outside the data and base maps that do not exist. Nothing is changed or
        sent, and nothing is raised, because a few charts do these things on purpose.

        A chart without problems here can still look wrong. Look at a picture of it
        with ``export_png()`` before you publish.

        Returns:
            One ``ChartProblem`` for each likely mistake, with the ``setting`` it is
            in and a ``message`` that says what to do. An empty list means that none
            were found.

        Examples:
            >>> from datawrapper import LineChart
            >>> chart = LineChart(
            ...     title="Trips by bus and train",
            ...     data=[{"Year": "2024", "Bus": 5}, {"Year": "2025", "Bus": 6}],
            ...     color_category={"bus": "#c71e1d"},
            ... )
            >>> for problem in chart.check():
            ...     print(problem)
            color_category: "bus" is not in the data, so its color is not used. Did you mean "Bus"?
        """
        return ChartChecker(self).problems()

    def _column_formats(self) -> dict[str, ColumnFormat]:
        """Give the format set for each column of the data.

        Returns:
            The formats by column name.

        Examples:
            >>> from datawrapper import BarChart
            >>> formats = {"column_format": [{"column": "Id", "type": "text"}]}
            >>> BarChart(transformations=formats)._column_formats()["Id"].type
            'text'
        """
        transforms = Transform.model_validate(self.transformations)
        return {item.column.strip(): item for item in transforms.column_format.formats}

    def _first_row_names_columns(self) -> bool:
        """Say whether the data's column names are the ones Datawrapper will use.

        Returns:
            ``False`` when rows and columns are swapped, or the first row is not
            read as column names.

        Examples:
            >>> from datawrapper import BarChart
            >>> BarChart()._first_row_names_columns()
            True
            >>> BarChart(transformations={"transpose": True})._first_row_names_columns()
            False
        """
        transforms = Transform.model_validate(self.transformations)
        return not transforms.transpose and transforms.horizontal_header

    def _drawn_table(self) -> list[list[str]]:
        """Give the data's cells as Datawrapper draws them.

        Corrections made to cells in Datawrapper's editor are applied.

        Returns:
            The rows of the table, the column names first.

        Examples:
            >>> from datawrapper import BarChart
            >>> BarChart(data=[{"a": "x"}])._drawn_table()
            [['a'], ['x']]
        """
        table = list(csv.reader(io.StringIO(self.serialize_data() or ""))) or [[]]
        # A correction names a cell of this table. Row 0 holds the column names.
        for change in Transform.model_validate(self.transformations).changes:
            if change.ignored is True:
                continue
            if change.row < len(table) and change.column < len(table[change.row]):
                row = table[change.row]
                if change.previous in (None, "", "undefined", row[change.column]):
                    row[change.column] = change.value
        return table

    #
    # Deserialization methods for parsing API responses and input data
    #

    @model_validator(mode="before")
    @classmethod
    def convert_column_format_dicts(cls, data: object) -> object:
        """Convert dictionary items in transformation to Transform objects.

        Returns:
            The resulting dictionary.
        """
        if not isinstance(data, dict):
            return data

        if "transformations" in data and isinstance(data["transformations"], dict):
            data["transformations"] = Transform.model_validate(data["transformations"])

        return data

    @classmethod
    def deserialize_data(cls, csv_data: str | pd.DataFrame) -> pd.DataFrame:
        """Parse CSV string from Datawrapper API into DataFrame.

        The text of the cells is kept, because ``update()`` uploads this data
        again (see ``ChartDataReader``).

        Args:
            csv_data: The CSV data from the chart data endpoint

        Returns:
            DataFrame containing the parsed CSV data
        """
        if isinstance(csv_data, pd.DataFrame):
            return csv_data
        return cls.data_reader.read(csv_data)

    @classmethod
    def _fetch_data(
        cls, client: Datawrapper, chart_id: str, chart_type: str
    ) -> pd.DataFrame | str:
        """Fetch a chart's data, as a table or, for some chart types, as text.

        Text is not read as CSV. It is kept as Datawrapper sends it, whatever the
        content type, so ``update()`` can upload it again. The one exception is an
        answer that is a single JSON string: the text inside it is the data.

        Args:
            client: The API client to fetch with.
            chart_id: The chart to read.
            chart_type: The chart's type.

        Returns:
            A DataFrame, or the text for a type in ``text_data_chart_types``. The
            text is empty when the chart has no data.

        Raises:
            FailedRequestError: If Datawrapper answers the request with an error.
            UnicodeDecodeError: If text data is not UTF-8.

        Examples:
            >>> BaseChart._fetch_data(client, "abc12", "d3-lines")  # doctest: +SKIP
        """
        url = f"{client._CHARTS_URL}/{chart_id}/data"
        if chart_type not in cls.text_data_chart_types:
            return cls.deserialize_data(client.get(url))

        text = client._get_text(url)
        stripped = text.strip()
        if stripped in ("", "null"):
            return ""
        if stripped.startswith('"'):
            try:
                inner = json.loads(stripped)
            except json.JSONDecodeError:
                return text
            if isinstance(inner, str):
                return inner
        return text

    @classmethod
    def deserialize_model(cls, api_response: JsonObject) -> InitData:
        """Parse Datawrapper API response into model initialization data.

        This base implementation handles common fields. Subclasses should override
        to handle chart-specific visualize settings.

        A setting that is missing, ``null`` or not the kind of value its field
        takes is left out, so Pydantic applies the field's default.

        Args:
            api_response: The JSON response from the chart metadata endpoint

        Returns:
            Dictionary that can be used to initialize the model (without data)
        """
        response = SettingsReader(api_response)
        metadata = response.section("metadata")
        describe = metadata.section("describe")
        publish = metadata.section("publish")
        blocks = publish.section("blocks")
        logo = blocks.section("logo")
        visualize = metadata.section("visualize")
        sharing = visualize.section("sharing")

        # Datawrapper looks up column formats by name and calls a column with a
        # blank header "X.1", so a format saved under a blank name does nothing.
        data_section = dict(metadata.section("data").as_dict())
        column_format = data_section.get("column-format")
        if isinstance(column_format, dict):
            data_section["column-format"] = {
                name: config for name, config in column_format.items() if name
            }

        # A chart is live only if its upload method says so. Some charts keep an
        # address they no longer use.
        live_url = None
        if (
            response.get_str("type") not in cls.text_data_chart_types
            and data_section.get("upload-method") == "external-data"
        ):
            live_url = SettingsReader(data_section).get_str("external-data") or None

        # Only what the API sent is copied. Pydantic fills in every other field
        # from its own default, so no default is repeated here.
        return drop_none(
            {
                # Chart type and basic info
                "chart_type": response.get_str("type"),
                "title": response.get_str("title"),
                "theme": response.get_str("theme"),
                "language": response.get_str("language"),
                "forkable": response.get_bool("forkable"),
                "live_data_url": live_url,
                # Data transformations (but not the data itself)
                "transformations": Transform.model_validate(
                    data_section, context=FROM_DATAWRAPPER
                ),
                # Description
                "intro": describe.get_str("intro"),
                "notes": metadata.section("annotate").get_str("notes"),
                "source_name": describe.get_str("source-name"),
                "source_url": describe.get_str("source-url"),
                "byline": describe.get_str("byline"),
                "aria_description": describe.get_str("aria-description"),
                "hide_title": describe.get_bool("hide-title"),
                "computed_columns": ComputedColumn.read_list(
                    describe.get("computed-columns")
                ),
                # Layout/Publish
                "auto_dark_mode": publish.get_bool("autoDarkMode"),
                "dark_mode_invert": visualize.get_bool("dark-mode-invert"),
                "get_the_data": blocks.get_bool("get-the-data"),
                "download_image": blocks.get_bool("download-image"),
                "download_pdf": blocks.get_bool("download-pdf"),
                "download_svg": blocks.get_bool("download-svg"),
                "embed": blocks.get_bool("embed"),
                "force_attribution": publish.get_bool("force-attribution"),
                "share_buttons": sharing.get_bool("enabled"),
                "share_url": sharing.get_str("url"),
                "logo": logo.get_bool("enabled"),
                "logo_id": logo.get_str("id"),
                # Custom and raw metadata compatibility
                "custom": metadata.get_dict("custom"),
                "raw_metadata": metadata.as_dict(),
            }
        )

    #
    # CRUD methods for Datawrapper API
    #

    # pydantic accepts any field as a keyword, so the keywords stay Any.
    def __init__(self, **data: Any) -> None:
        """Initialize the BaseChart with private attributes."""
        super().__init__(**data)
        self._client = None
        describe = SettingsReader(self.raw_metadata).section("describe")
        saved = describe.get("computed-columns")
        columns = ComputedColumn.read_list(saved)
        if (
            columns == self.computed_columns
            or "computed_columns" not in self.model_fields_set
        ):
            self._computed_as_read = deepcopy(self.computed_columns)
        self._computed_names_as_read = [column.name for column in columns]
        self._computed_as_dictionary = isinstance(saved, dict)

    def __str__(self) -> str:
        """Return a compact, safe summary of the chart.

        Pydantic's default string representation includes every model field, which can
        be noisy for chart objects and may expose the chart's underlying data or custom
        metadata. Keep the public string form focused on stable identifying details.
        """
        return (
            f"{self.__class__.__name__}("
            f"title={self.title!r}, "
            f"chart_type={self.chart_type!r}, "
            f"chart_id={self.chart_id!r}"
            ")"
        )

    def _get_client(self, access_token: str | None = None) -> Datawrapper:
        """Get or create a Datawrapper client instance.

        The client is kept between calls. If a call passes a different
        ``access_token`` than the one the kept client uses, a new client is built
        for that token instead of silently reusing the old one.

        Args:
            access_token: Optional Datawrapper API access token.
                           If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            An instance of the Datawrapper client.

        Raises:
            ValueError: If the input is not valid.
        """
        if self._client is not None and (
            access_token is None or access_token == self._client._access_token
        ):
            return self._client

        # Try to get access token from parameter, environment, or raise error
        token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN")
        if token in (None, ""):
            raise ValueError(
                "No Datawrapper access token provided. "
                "Set DATAWRAPPER_ACCESS_TOKEN environment variable or pass access_token parameter."
            )

        self._client = Datawrapper(access_token=token)
        return self._client

    @classmethod
    def _validate_chart_type(cls, chart_type: str) -> None:
        """Validate that the chart type matches the class's allowed types.

        Args:
            chart_type: The chart type from the API response

        Raises:
            ValueError: If chart type doesn't match the class's constraints
        """
        if hasattr(cls, "model_fields") and "chart_type" in cls.model_fields:
            field_info = cls.model_fields["chart_type"]
            allowed_types = get_args(field_info.annotation)
            if allowed_types and chart_type not in allowed_types:
                raise ValueError(
                    f"Chart type mismatch: expected one of {allowed_types}, "
                    f"got '{chart_type}'. Use BaseChart.get() or the correct chart class."
                )

    @classmethod
    def _build(cls, settings: InitData, data: object) -> Self:
        """Make a loaded chart from its settings and its data.

        Args:
            settings: The field values read from the chart's settings.
            data: The table or text the chart's data address answered with.

        Returns:
            The chart.

        Examples:
            >>> BaseChart._build({"chart_type": "d3-bars"}, []).data
            []
        """
        return cls(**{**settings, "data": data})

    @classmethod
    def get(cls, chart_id: str, access_token: str | None = None) -> Self:
        """Fetch an existing chart from the Datawrapper API.

        Args:
            chart_id: The ID of the chart to fetch
            access_token: Optional Datawrapper API access token.
                        If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            An instance of the chart class with data populated from the API.

        Raises:
            ValueError: If no access token is available or chart type doesn't match.
            FailedRequestError: If Datawrapper answers the request with an error.
            InvalidRequestError: If the request cannot be made or the answer is
                not usable, for example when it has no chart type.
        """
        # Get token from parameter or environment
        token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN")
        if token in (None, ""):
            raise ValueError(
                "No Datawrapper access token provided. "
                "Set DATAWRAPPER_ACCESS_TOKEN environment variable or pass access_token parameter."
            )

        # Create a Datawrapper client instance. The chart's data is uploaded
        # again on update(), so the client keeps the text of the CSV it fetches.
        client = Datawrapper(access_token=token, data_reader=cls.data_reader)

        try:
            # Fetch chart metadata
            metadata_response = client.get(f"{client._CHARTS_URL}/{chart_id}")

            if not isinstance(metadata_response, dict):
                raise ValueError(
                    f"Unexpected response type from API: {type(metadata_response)}"
                )
        except (FailedRequestError, InvalidRequestError):
            # The package's own errors already say what went wrong.
            raise
        except Exception as e:
            raise InvalidRequestError(
                f"Failed to fetch chart from Datawrapper API. Error: {e!s}"
            ) from e

        # Verify chart type matches if this is a subclass
        chart_type = metadata_response.get("type")
        if chart_type is None:
            raise InvalidRequestError("API response missing 'type' field")
        cls._validate_chart_type(chart_type)

        try:
            # Fetch chart data
            data = cls._fetch_data(client, chart_id, chart_type)
        except (FailedRequestError, InvalidRequestError):
            raise
        except Exception as e:
            raise InvalidRequestError(
                f"Failed to fetch chart data from Datawrapper API. Error: {e!s}"
            ) from e

        # Create instance and set chart_id and client
        with reading_from_datawrapper():
            instance = cls._build(cls.deserialize_model(metadata_response), data)
        instance.chart_id = chart_id
        instance._note_info(metadata_response)
        instance._client = client
        instance._saved_live_url = instance.live_data_url
        # A copy, so check() can tell when the data is changed in place.
        instance._opened_data = deepcopy(instance.data)
        instance._note_written_settings()
        instance._note_saved_data()

        # Return the instance
        return instance

    @property
    def info(self) -> ChartInfo | None:
        """What Datawrapper says about this chart, apart from its settings.

        It holds the folder, team, workspace, dates, public address and whether
        the chart is published, as of the last request that sent them. It is
        read with :meth:`get` and set again by :meth:`create`, :meth:`update`,
        :meth:`move`, :meth:`publish` and :meth:`unpublish`. Changes made in
        Datawrapper's editor since then are not in it.

        Returns:
            The information, or ``None`` when this object has not read or
            created the chart (for example when only ``chart_id`` was typed in).

        Examples:
            >>> BaseChart(chart_type="d3-bars").info is None
            True
            >>> get_chart("abc12").info.folder_id  # doctest: +SKIP
        """
        if self._info is None or self._info.chart_id != self.chart_id:
            return None
        return self._info

    def _note_info(self, response: object) -> bool:
        """Keep what a response says about this chart, if it holds the chart.

        Args:
            response: The answer to a request. It counts only when it is a
                dictionary with this chart's ``id`` and a ``type``.

        Returns:
            ``True`` when ``info`` was set from it.

        Examples:
            >>> chart = BaseChart(chart_type="d3-bars", chart_id="abc12")
            >>> chart._note_info({"id": "abc12"})
            False
            >>> chart._note_info({"id": "abc12", "type": "d3-bars", "folderId": 7})
            True
            >>> chart.info.folder_id
            7
        """
        if (
            not isinstance(response, dict)
            or response.get("id") != self.chart_id
            or not isinstance(response.get("type"), str)
        ):
            return False
        self._info = ChartInfo.from_api(response)
        return True

    def create(
        self,
        access_token: str | None = None,
        folder_id: int | None = None,
        *,
        team_id: str | None = None,
        workspace: str | None = None,
    ) -> Self:
        """Create a new chart via the Datawrapper API.

        For a live chart (see ``live_data_url``), ``data`` is uploaded as a
        starting copy when given. When Datawrapper's servers serve the data, their
        address contains the chart's ID, so it is sent in a second request once
        the chart exists. If that request fails, ``chart_id`` is already set:
        call :meth:`update` to send it again instead of creating another chart.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.
            folder_id: Optional folder ID to create the chart in.
            team_id: Optional ID of the team that should own the chart.
            workspace: Optional short name of the workspace to create the chart in.

        Returns:
            Self, to enable method chaining. The chart ID is stored in self.chart_id.

        Raises:
            ValueError: If no access token is available or API returns invalid response.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> BarChart(title="t").create(folder_id=123)  # doctest: +SKIP
            >>> BarChart(title="t").create(workspace="my-desk")  # doctest: +SKIP
        """
        # Get the client
        client = self._get_client(access_token)

        # Get the serialized chart metadata
        payload = SettingsReader(self.serialize_model())
        live_url = self._live_url()
        live: _LiveDataArguments = {}
        if live_url and not self._uses_cdn():
            live["external_data_url"] = live_url
        place: _PlaceArguments = {}
        if team_id is not None:
            place["organization_id"] = team_id
        if workspace is not None:
            place["workspace"] = workspace

        # Use the compatibility client method without surfacing its legacy-method
        # deprecation warning to users already using the object-oriented API.
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message=r"create_chart\(\) is deprecated.*",
                category=DeprecationWarning,
            )
            response = client.create_chart(
                title=payload.get_str("title", ""),
                chart_type=payload.get_str("type", ""),
                theme=payload.get_str("theme") or None,
                data=self.serialize_data(),
                forkable=self.forkable,
                language=payload.get_str("language"),
                metadata=payload.section("metadata").as_dict(),
                folder_id=folder_id,
                **live,
                **place,
            )

        # Extract and validate the chart ID
        if not isinstance(response, dict):
            raise ValueError(f"Unexpected response type from API: {type(response)}")
        chart_id = response.get("id")
        if not chart_id or not isinstance(chart_id, str):
            raise ValueError(f"Invalid chart ID received from API: {chart_id}")

        # Store the chart ID and return self for chaining
        self.chart_id = chart_id
        self._info = None
        self._note_info(response)
        self._note_saved_live_data()
        self._note_written_settings()
        self._note_saved_data()
        self._send_cdn_address(client)
        return self

    def _send_cdn_address(self, client: Datawrapper) -> None:
        """Point a live chart at the copy of its data Datawrapper serves.

        Nothing is sent for a chart that is not live, or that reads its source
        address directly.

        Args:
            client: The API client to send with.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> chart._send_cdn_address(client)  # doctest: +SKIP
        """
        if self.chart_id not in (None, "") and self._live_url() and self._uses_cdn():
            response = client.patch(
                f"{client._CHARTS_URL}/{self.chart_id}",
                data={"externalData": self._cdn_address(self.chart_id)},
            )
            self._note_info(response)

    def update(self, access_token: str | None = None) -> Self:
        """Update an existing chart via the Datawrapper API.

        This sends the title, type, theme, data, language and metadata. It does
        not send ``forkable``: Datawrapper refuses it on an existing chart
        (HTTP 400, ``"forkable" is not allowed``), so it can only be set by
        :meth:`create`.

        Datawrapper keeps any setting a save leaves out. So when a setting this
        object read or saved has since been removed (an entry taken out of a
        dictionary, or a field set back to ``None``), ``null`` is sent for it.
        An object that never read or saved the chart removes nothing.

        Text data (a locator map's marker file) is uploaded only when it differs
        from what this object last read or saved, so a change to the title leaves
        the markers in Datawrapper alone. Empty text changes nothing. To remove all
        of a locator map's markers, set ``markers = []``. On a plain
        ``BaseChart``, set ``data`` to ``'{"markers": []}'``.

        A live chart (see ``live_data_url``) does not have its data uploaded,
        because the copy held here could be older than what Datawrapper has read
        since. Turning live data off (``live_data_url = ""``) uploads ``data``
        again, so call :meth:`refresh_data` first if you want the latest copy.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        data = None if self._live_url() else self.serialize_data()
        if data is not None and self._saved_text_data == (self.chart_id, data):
            data = None
        self._send_update(client, self.chart_id, data)
        self._note_saved_data()

        # Return self for chaining
        return self

    def _note_saved_data(self) -> None:
        """Note the text data Datawrapper now has. Tables are not noted.

        Returns:
            None.

        Examples:
            >>> chart._note_saved_data()  # doctest: +SKIP
        """
        self._saved_text_data = None
        if self.chart_id not in (None, "") and isinstance(self.data, str):
            self._saved_text_data = (self.chart_id, self.data)

    def _send_update(
        self, client: Datawrapper, chart_id: str, data: str | None
    ) -> None:
        """Send the chart's settings, then its data.

        Args:
            client: The API client to send with.
            chart_id: The chart to update.
            data: The CSV text to upload, or ``None`` to send only the settings.

        Returns:
            None.

        Raises:
            FailedRequestError: If Datawrapper answers a request with an error.

        Examples:
            >>> chart._send_update(client, "abc12", None)  # doctest: +SKIP
        """
        # Get the serialized chart metadata
        payload = SettingsReader(self.serialize_model())
        metadata = payload.section("metadata").as_dict()
        removed = self._removed_settings()
        SavedSettings.send_as_null(metadata, removed)
        live: _LiveDataArguments = {}
        external = payload.get_str("externalData")
        if external is not None:
            live["external_data_url"] = external

        # Use the compatibility client method without surfacing its legacy-method
        # deprecation warning to users already using the object-oriented API.
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message=r"update_chart\(\) is deprecated.*",
                category=DeprecationWarning,
            )
            response = client.update_chart(
                chart_id=chart_id,
                title=payload.get_str("title", ""),
                chart_type=payload.get_str("type", ""),
                theme=payload.get_str("theme") or None,
                data=data,
                language=payload.get_str("language"),
                metadata=metadata,
                **live,
            )

        self._note_info(response)
        self._note_saved_live_data()
        if removed:
            self.raw_metadata = SavedSettings.forget(self.raw_metadata, removed)
        self._note_written_settings()

    def _written_by_fields(self) -> JsonObject:
        """Give the ``metadata`` this chart's fields write on their own.

        Returns:
            A copy of the settings, without anything from ``raw_metadata``.

        Raises:
            ValueError: If a field holds a value that cannot be saved.

        Examples:
            >>> chart._written_by_fields()  # doctest: +SKIP
        """
        bare = self.model_copy(update={"raw_metadata": {}})
        with warnings.catch_warnings():
            # Any warning is given by the serialization that is actually sent.
            warnings.simplefilter("ignore")
            model = SettingsReader(bare.serialize_model())
        return deepcopy(model.section("metadata").as_dict())

    def _note_written_settings(self) -> None:
        """Note what the fields hold now, as what Datawrapper has saved.

        A chart read with a value that cannot be saved gets no note, so reading it
        still works and ``update()`` reports the problem.

        Returns:
            None.

        Examples:
            >>> chart._note_written_settings()  # doctest: +SKIP
        """
        self._saved_settings = None
        if self.computed_columns != self._computed_as_read:
            # The user's own columns were saved, so from now on they always count.
            self._computed_as_read = None
        if self.chart_id in (None, ""):
            return
        try:
            written = self._written_by_fields()
        except ValueError:
            return
        self._saved_settings = SavedSettings(self.chart_id, written)

    def _removed_settings(self) -> list[tuple[str, ...]]:
        """Name the saved settings the user has removed since the last read or save.

        Returns:
            Their paths inside ``metadata``. Empty when this object never read or
            saved the chart it is about to update.

        Examples:
            >>> chart._removed_settings()  # doctest: +SKIP
        """
        saved = self._saved_settings
        if saved is None or saved.chart_id != self.chart_id:
            return []
        return saved.removed_from(self._written_by_fields(), self.raw_metadata)

    def move(
        self,
        folder_id: int | None,
        *,
        team_id: str | None = None,
        workspace: str | None = None,
        access_token: str | None = None,
    ) -> Self:
        """Move the chart to another folder, team or workspace.

        Only where the chart lives changes. Settings and data are not sent.

        Args:
            folder_id: The folder to move to. ``None`` means the top level of
                your own archive or of the team's.
            team_id: Optional ID of the team that should own the chart.
            workspace: Optional short name of the workspace to move it to.
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> get_chart("abc12").move(123)  # doctest: +SKIP
            >>> get_chart("abc12").move(None, team_id="my-team")  # doctest: +SKIP
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )
        client = self._get_client(access_token)

        place: JsonObject = {"folderId": folder_id}
        if team_id is not None:
            place["teamId"] = team_id
        if workspace is not None:
            place["workspace"] = workspace
        # The request for many charts is the one that also takes a workspace.
        response: object = client.patch(
            client._CHARTS_URL, data={"ids": [self.chart_id], "patch": place}
        )

        charts = response if isinstance(response, list) else []
        if not any(self._note_info(chart) for chart in charts) and self.info:
            moved: dict[str, int | str | None] = {"folder_id": folder_id}
            if team_id is not None:
                moved["team_id"] = team_id
            if workspace is not None:
                moved["workspace"] = workspace
            self._info = self.info.model_copy(update=moved)
        return self

    def publish(
        self,
        access_token: str | None = None,
        *,
        wait_for_images: bool | None = None,
        call_webhooks: bool | None = None,
    ) -> Self:
        """Publish the chart via the Datawrapper API.

        ``info`` is updated from the answer. If the answer does not say when the
        chart was published, the chart is read once more. Should that fail, the
        chart is still published and ``info`` becomes ``None``.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.
            wait_for_images: Finish only when the chart's images are published.
                This overrides your team's setting, and needs a plan that
                publishes images. ``None`` leaves it to Datawrapper.
            call_webhooks: Whether to tell the webhooks and integrations set up
                for your account. ``None`` leaves it to Datawrapper, which does.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
            InvalidRequestError: If the request cannot be made or Datawrapper
                returns nothing, which means publishing failed.

        Examples:
            >>> get_chart("abc12").publish()  # doctest: +SKIP
            >>> get_chart("abc12").publish(call_webhooks=False)  # doctest: +SKIP
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)
        options: _PublishArguments = {}
        if wait_for_images is not None:
            options["wait_for_images"] = wait_for_images
        if call_webhooks is not None:
            options["call_webhooks"] = call_webhooks

        # Call the compatibility client method without surfacing its legacy-method
        # deprecation warning to users already using the object-oriented API.
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message=r"publish_chart\(\) is deprecated.*",
                category=DeprecationWarning,
            )
            try:
                result = client.publish_chart(chart_id=self.chart_id, **options)
            except (FailedRequestError, InvalidRequestError):
                # The package's own errors already say what went wrong.
                raise
            except Exception as e:
                raise InvalidRequestError(
                    f"Failed to publish chart {self.chart_id}. Error: {e!s}"
                ) from e

        # Raise an error if publishing failed
        if not result:
            raise InvalidRequestError(f"Failed to publish chart {self.chart_id}")

        self._note_published(client, result)

        # Return self for chaining
        return self

    def _note_published(self, client: Datawrapper, result: object) -> None:
        """Set ``info`` after the chart has been published.

        Datawrapper answers with the chart (``data``), its new version number
        (``version``) and its address (``url``). When ``data`` does not say when
        the chart was published, the chart is read again, so ``info`` never says
        a published chart is not.

        Args:
            client: The API client to read with.
            result: The answer to the publish request.

        Returns:
            None.

        Examples:
            >>> chart._note_published(client, {"data": {}})  # doctest: +SKIP
        """
        answer = result if isinstance(result, dict) else {}
        self._info = None
        data = answer.get("data")
        if not (
            isinstance(data, dict) and data.get("publishedAt") and self._note_info(data)
        ):
            try:
                self._note_info(client.get(f"{client._CHARTS_URL}/{self.chart_id}"))
            except (FailedRequestError, requests.RequestException, ValueError):
                # The chart is published. Raising here would say it was not.
                return
        if self.info is None:
            return
        newer: dict[str, int | str] = {}
        version = SettingsReader(answer).get_int("version")
        if version is not None:
            newer["public_version"] = version
        url = SettingsReader(answer).get_str("url")
        if url not in (None, ""):
            newer["public_url"] = url
        self._info = self.info.model_copy(update=newer)

    def get_publish_status(
        self, version: int | None = None, access_token: str | None = None
    ) -> list[str]:
        """Ask how far publishing has got.

        Args:
            version: The published version to ask about. By default the one in
                ``info.public_version``.
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            The steps Datawrapper reports as done, in the words it uses.

        Raises:
            ValueError: If no chart_id is set, no access token is available, no
                version was given and none is known, or the answer has no list
                of steps.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> get_chart("abc12").publish().get_publish_status()  # doctest: +SKIP
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )
        if version is None:
            version = self.info.public_version if self.info else None
            if version in (None, 0):
                raise ValueError(
                    "No published version is known for this chart. Publish it "
                    "first, or pass version."
                )
        client = self._get_client(access_token)
        response = client.get(
            f"{client._CHARTS_URL}/{self.chart_id}/publish/status/{version}"
        )
        progress = response.get("progress") if isinstance(response, dict) else None
        if not isinstance(progress, list):
            raise ValueError(f"Unexpected publish status from API: {response!r}")
        return [str(step) for step in progress]

    def unpublish(self, access_token: str | None = None) -> Self:
        """Take a published chart offline.

        The chart stays in your account and can be published again.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> get_chart("abc12").unpublish()  # doctest: +SKIP
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )
        client = self._get_client(access_token)
        client.post(f"{client._CHARTS_URL}/{self.chart_id}/unpublish")
        # The answer does not hold the chart, but these are now certain.
        if self.info:
            self._info = self.info.model_copy(
                update={"published_at": None, "public_url": None, "public_version": 0}
            )
        return self

    def refresh_data(self, access_token: str | None = None) -> Self:
        """Ask Datawrapper to read a live chart's data now, then fetch it.

        ``data`` is replaced by what Datawrapper holds after the request. Other
        settings on this object are left as they are.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If no chart_id is set, no access token is available or
                the chart's data is not a table (a locator map).
            FailedRequestError: If Datawrapper answers a request with an error.

        Examples:
            >>> get_chart("abc12").refresh_data().data  # doctest: +SKIP
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )
        if self.chart_type in self.text_data_chart_types:
            raise ValueError(f"A {self.chart_type} chart has no live data to refresh.")
        client = self._get_client(access_token)
        client.post(f"{client._CHARTS_URL}/{self.chart_id}/data/refresh")
        # A client that keeps the text of each cell, as the one get() makes does.
        reader = Datawrapper(
            access_token=client._access_token, data_reader=self.data_reader
        )
        data = self._fetch_data(reader, self.chart_id, self.chart_type)
        # Set past a subclass's checks on new data: this is what Datawrapper has,
        # even if a column with settings is gone from it.
        BaseModel.__setattr__(self, "data", data)
        self._note_saved_data()
        return self

    def _export(
        self,
        file_format: Literal["png", "pdf", "svg"],
        *,
        width: int | None,
        height: int | Literal["auto"] | None,
        plain: bool,
        unit: str,
        scale: int,
        zoom: int,
        transparent: bool,
        border_width: int,
        border_color: str | None,
        logo: str,
        logo_id: str | None,
        theme: str | None,
        dark: bool,
        ligatures: bool,
        full_vector: bool,
        download: bool,
        access_token: str | None,
        timeout: int,
        mode: str | None = None,
    ) -> bytes:
        """Check the export options, ask Datawrapper for the file and return it.

        This is the one place that ``export_png``, ``export_pdf`` and
        ``export_svg`` share. See those methods for what each option means.

        Args:
            file_format: The file type to export: "png", "pdf" or "svg".
            width: Width of the export, or None to use the chart width.
            height: Height of the export, "auto", or None to use the chart height.
            plain: If True, export only the visualization.
            unit: Unit for measurements: "px", "mm" or "inch".
            scale: Size multiplier.
            zoom: Resolution multiplier.
            transparent: If True, use a transparent background.
            border_width: Margin around the visualization.
            border_color: Border color, or None to use the chart background.
            logo: Logo display mode: "auto", "on" or "off".
            logo_id: Id of a custom logo, or None.
            theme: Theme slug to render with, or None to use the chart's theme.
            dark: If True, export in dark mode.
            ligatures: If True, enable typography ligatures.
            full_vector: If True, export full vector output.
            download: If True, include download headers.
            access_token: Optional Datawrapper API access token.
            timeout: Timeout for the API request in seconds.
            mode: Color mode, "rgb" or "cmyk". Use None for SVG, which has no
                color mode.

        Returns:
            The raw bytes of the exported file.

        Raises:
            ValueError: If no chart_id is set, ``unit``, ``mode`` or ``logo`` is
                not an allowed value, or the API returns something other than bytes.

        Example:
            >>> chart = BaseChart(chart_type="d3-bars")
            >>> chart._export(
            ...     "png",
            ...     width=None,
            ...     height=None,
            ...     plain=False,
            ...     unit="furlong",
            ...     scale=1,
            ...     zoom=2,
            ...     transparent=False,
            ...     border_width=0,
            ...     border_color=None,
            ...     logo="auto",
            ...     logo_id=None,
            ...     theme=None,
            ...     dark=False,
            ...     ligatures=True,
            ...     full_vector=False,
            ...     download=False,
            ...     access_token=None,
            ...     timeout=30,
            ...     mode="rgb",
            ... )
            Traceback (most recent call last):
            ...
            ValueError: No chart_id set. Use create() first or set chart_id manually.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Validate parameters
        if unit not in ("px", "mm", "inch"):
            raise ValueError(f"Invalid unit: {unit}. Must be 'px', 'mm', or 'inch'.")
        if mode is not None and mode not in ("rgb", "cmyk"):
            raise ValueError(f"Invalid mode: {mode}. Must be 'rgb' or 'cmyk'.")
        if logo not in ("auto", "on", "off"):
            raise ValueError(f"Invalid logo: {logo}. Must be 'auto', 'on', or 'off'.")

        client = self._get_client(access_token)

        # Build query parameters
        params = {
            "unit": unit,
            "plain": str(plain).lower(),
            "scale": str(scale),
            "zoom": str(zoom),
            "transparent": str(transparent).lower(),
            "borderWidth": str(border_width),
            "logo": logo,
            "dark": str(dark).lower(),
            "ligatures": str(ligatures).lower(),
            "fullVector": str(full_vector).lower(),
            "download": str(download).lower(),
        }
        if mode is not None:
            params["mode"] = mode
        if width is not None:
            params["width"] = str(width)
        if height is not None:
            params["height"] = str(height)
        if border_color is not None:
            params["borderColor"] = border_color
        if logo_id is not None:
            params["logoId"] = logo_id
        if theme is not None:
            params["theme"] = theme

        # Make the API request
        response = client.get(
            f"{client._CHARTS_URL}/{self.chart_id}/export/{file_format}",
            params=params,
            timeout=timeout,
        )

        # Return raw bytes
        if isinstance(response, bytes):
            return response
        raise ValueError(f"Unexpected response type from API: {type(response)}")

    def export_png(
        self,
        *,
        width: int | None = None,
        height: int | Literal["auto"] | None = None,
        plain: bool = False,
        unit: Literal["px", "mm", "inch"] = "px",
        mode: Literal["rgb", "cmyk"] = "rgb",
        scale: int = 1,
        zoom: int = 2,
        transparent: bool = False,
        border_width: int = 0,
        border_color: str | None = None,
        logo: Literal["auto", "on", "off"] = "auto",
        logo_id: str | None = None,
        theme: str | None = None,
        dark: bool = False,
        ligatures: bool = True,
        full_vector: bool = False,
        download: bool = False,
        access_token: str | None = None,
        timeout: int = 30,
    ) -> bytes:
        """Export chart as PNG and return the raw bytes.

        Args:
            width: Width of visualization in pixels. If not specified, uses chart width.
            height: Height of visualization in pixels, or "auto" to let Datawrapper size the height from the chart content. If not specified, uses chart height.
            plain: If True, exports only the visualization without header/footer.
            unit: Unit for measurements: "px", "mm", or "inch".
            mode: Color mode: "rgb" or "cmyk".
            scale: Size multiplier that changes actual dimensions (e.g., 2 = 2x size).
            zoom: Resolution multiplier for sharper output at same visual size (e.g., 2 = 2x DPI).
            transparent: If True, exports with transparent background.
            border_width: Margin around visualization in pixels.
            border_color: Color of the border (e.g., "#FFFFFF"). If not specified, uses chart background color.
            logo: Logo display mode: "auto", "on", or "off".
            logo_id: Custom logo ID (pattern: ^[a-zA-Z0-9-]+$).
            theme: Theme slug to render the export with, overriding the chart's own theme. The chart itself is not modified.
            dark: If True, exports in dark mode.
            ligatures: If True (default), enables typography ligatures.
            full_vector: If True, exports as full vector output.
            download: If True, includes download headers in response.
            access_token: Optional Datawrapper API access token.
            timeout: Timeout for the API request in seconds.

        Returns:
            Raw PNG image data as bytes.

        Raises:
            ValueError: If no chart_id is set, or ``unit``, ``mode`` or ``logo`` is
                not an allowed value.
            FailedRequestError: If Datawrapper answers the request with an error.

        Example:
            >>> chart = LineChart.get(chart_id="abc123")  # doctest: +SKIP
            >>> png_data = chart.export_png(zoom=3, transparent=True)  # doctest: +SKIP
            >>> Path("chart.png").write_bytes(png_data)  # doctest: +SKIP
            >>> # Render with a different theme without modifying the chart
            >>> themed = chart.export_png(theme="my-other-theme")  # doctest: +SKIP
        """
        return self._export(
            "png",
            mode=mode,
            width=width,
            height=height,
            plain=plain,
            unit=unit,
            scale=scale,
            zoom=zoom,
            transparent=transparent,
            border_width=border_width,
            border_color=border_color,
            logo=logo,
            logo_id=logo_id,
            theme=theme,
            dark=dark,
            ligatures=ligatures,
            full_vector=full_vector,
            download=download,
            access_token=access_token,
            timeout=timeout,
        )

    def export_pdf(
        self,
        *,
        width: int | None = None,
        height: int | Literal["auto"] | None = None,
        plain: bool = False,
        unit: Literal["px", "mm", "inch"] = "px",
        mode: Literal["rgb", "cmyk"] = "rgb",
        scale: int = 1,
        zoom: int = 2,
        transparent: bool = False,
        border_width: int = 0,
        border_color: str | None = None,
        logo: Literal["auto", "on", "off"] = "auto",
        logo_id: str | None = None,
        theme: str | None = None,
        dark: bool = False,
        ligatures: bool = True,
        full_vector: bool = False,
        download: bool = False,
        access_token: str | None = None,
        timeout: int = 30,
    ) -> bytes:
        """Export chart as PDF and return the raw bytes.

        Args:
            width: Width of visualization. If not specified, uses chart width.
            height: Height of visualization, or "auto" to let Datawrapper size the height from the chart content. If not specified, uses chart height.
            plain: If True, exports only the visualization without header/footer.
            unit: Unit for measurements: "px", "mm", or "inch".
            mode: Color mode: "rgb" or "cmyk".
            scale: Size multiplier that changes actual dimensions (e.g., 2 = 2x size).
            zoom: Resolution multiplier for sharper output at same visual size (e.g., 2 = 2x DPI).
            transparent: If True, exports with transparent background.
            border_width: Margin around visualization.
            border_color: Color of the border (e.g., "#FFFFFF"). If not specified, uses chart background color.
            logo: Logo display mode: "auto", "on", or "off".
            logo_id: Custom logo ID (pattern: ^[a-zA-Z0-9-]+$).
            theme: Theme slug to render the export with, overriding the chart's own theme. The chart itself is not modified.
            dark: If True, exports in dark mode.
            ligatures: If True (default), enables typography ligatures.
            full_vector: If True, exports as full vector output.
            download: If True, includes download headers in response.
            access_token: Optional Datawrapper API access token.
            timeout: Timeout for the API request in seconds.

        Returns:
            Raw PDF document data as bytes.

        Raises:
            ValueError: If no chart_id is set or invalid parameters provided.
            FailedRequestError: If Datawrapper answers the request with an error.

        Example:
            >>> chart = BarChart.get(chart_id="abc123")  # doctest: +SKIP
            >>> pdf_data = chart.export_pdf(unit="mm", mode="cmyk")  # doctest: +SKIP
            >>> Path("chart.pdf").write_bytes(pdf_data)  # doctest: +SKIP
        """
        return self._export(
            "pdf",
            mode=mode,
            width=width,
            height=height,
            plain=plain,
            unit=unit,
            scale=scale,
            zoom=zoom,
            transparent=transparent,
            border_width=border_width,
            border_color=border_color,
            logo=logo,
            logo_id=logo_id,
            theme=theme,
            dark=dark,
            ligatures=ligatures,
            full_vector=full_vector,
            download=download,
            access_token=access_token,
            timeout=timeout,
        )

    def export_svg(
        self,
        *,
        width: int | None = None,
        height: int | Literal["auto"] | None = None,
        plain: bool = False,
        unit: Literal["px", "mm", "inch"] = "px",
        scale: int = 1,
        zoom: int = 2,
        transparent: bool = False,
        border_width: int = 0,
        border_color: str | None = None,
        logo: Literal["auto", "on", "off"] = "auto",
        logo_id: str | None = None,
        theme: str | None = None,
        dark: bool = False,
        ligatures: bool = True,
        full_vector: bool = False,
        download: bool = False,
        access_token: str | None = None,
        timeout: int = 30,
    ) -> bytes:
        """Export chart as SVG and return the raw bytes.

        Args:
            width: Width of visualization. If not specified, uses chart width.
            height: Height of visualization, or "auto" to let Datawrapper size the height from the chart content. If not specified, uses chart height.
            plain: If True, exports only the visualization without header/footer.
            unit: Unit for measurements: "px", "mm", or "inch".
            scale: Size multiplier that changes actual dimensions (e.g., 2 = 2x size).
            zoom: Resolution multiplier for sharper output at same visual size (e.g., 2 = 2x DPI).
            transparent: If True, exports with transparent background.
            border_width: Margin around visualization in pixels.
            border_color: Color of the border (e.g., "#FFFFFF"). If not specified, uses chart background color.
            logo: Logo display mode: "auto", "on", or "off".
            logo_id: Custom logo ID (pattern: ^[a-zA-Z0-9-]+$).
            theme: Theme slug to render the export with, overriding the chart's own theme. The chart itself is not modified.
            dark: If True, exports in dark mode.
            ligatures: If True (default), enables typography ligatures.
            full_vector: If True, exports as full vector output.
            download: If True, includes download headers in response.
            access_token: Optional Datawrapper API access token.
            timeout: Timeout for the API request in seconds.

        Returns:
            Raw SVG document data as bytes.

        Raises:
            ValueError: If no chart_id is set, or ``unit``, ``mode`` or ``logo`` is
                not an allowed value.
            FailedRequestError: If Datawrapper answers the request with an error.

        Example:
            >>> chart = ColumnChart.get(chart_id="abc123")  # doctest: +SKIP
            >>> svg_data = chart.export_svg(plain=True)  # doctest: +SKIP
            >>> Path("chart.svg").write_bytes(svg_data)  # doctest: +SKIP
        """
        return self._export(
            "svg",
            width=width,
            height=height,
            plain=plain,
            unit=unit,
            scale=scale,
            zoom=zoom,
            transparent=transparent,
            border_width=border_width,
            border_color=border_color,
            logo=logo,
            logo_id=logo_id,
            theme=theme,
            dark=dark,
            ligatures=ligatures,
            full_vector=full_vector,
            download=download,
            access_token=access_token,
            timeout=timeout,
        )

    def export_variants(
        self,
        sizes: dict[str, tuple[int, int]],
        *,
        format: Literal["png", "svg"] = "png",
        # Passed straight on to the export call, which takes mixed option types.
        **export_options: Any,
    ) -> dict[str, bytes]:
        """Export the chart at several sizes and return the bytes for each.

        Uses the chart already loaded in memory, so no extra metadata is
        fetched. Charts that size their own height (see
        :attr:`sizes_own_height`) are exported with ``height="auto"`` and
        ignore the height in ``sizes``. All other charts use the given height.

        Args:
            sizes: Mapping of a name to a ``(width, height)`` pair in pixels.
            format: Output format, either "png" or "svg".
            **export_options: Extra options passed to every export call, such
                as ``theme``, ``zoom``, ``border_width``, ``plain``,
                ``transparent`` or ``access_token``. Must not include
                ``width`` or ``height``.

        Returns:
            Dictionary mapping each name in ``sizes`` to the exported bytes.

        Raises:
            ValueError: If no chart_id is set, ``format`` is not supported, or
                ``export_options`` includes ``width`` or ``height``.
            FailedRequestError: If Datawrapper answers the request with an error.

        Example:
            >>> chart = BarChart.get(chart_id="abc123")  # doctest: +SKIP
            >>> files = chart.export_variants(  # doctest: +SKIP
            ...     {"square": (1080, 1080), "tall": (1080, 1920)},
            ...     theme="my-other-theme",
            ... )
            >>> Path("square.png").write_bytes(files["square"])  # doctest: +SKIP
        """
        if format not in ("png", "svg"):
            raise ValueError(f"Invalid format: {format}. Must be 'png' or 'svg'.")
        if "width" in export_options or "height" in export_options:
            raise ValueError("Set width and height through sizes, not export options.")

        export = self.export_png if format == "png" else self.export_svg
        results: dict[str, bytes] = {}
        for name, (width, height) in sizes.items():
            results[name] = export(
                width=width,
                height="auto" if self.sizes_own_height else height,
                **export_options,
            )
        return results

    def delete(
        self, access_token: str | None = None, *, permanent: bool = False
    ) -> bool:
        """Delete the chart via the Datawrapper API.

        Datawrapper moves the chart to the trash, where it stays for 30 days and
        can be brought back with :func:`datawrapper.restore_chart`.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.
            permanent: Skip the trash and remove the chart at once. It cannot be
                restored afterwards.

        Returns:
            True if the chart was deleted successfully.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.

        Examples:
            >>> get_chart("abc12").delete()  # doctest: +SKIP
            >>> get_chart("def34").delete(permanent=True)  # doctest: +SKIP
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        if permanent:
            result = client.delete(
                f"{client._CHARTS_URL}/{self.chart_id}", params={"permanent": "true"}
            )
        else:
            result = client.delete_chart(chart_id=self.chart_id)

        # Clear the chart_id after successful deletion
        if result:
            self.chart_id = None
            self._info = None

        return result

    def duplicate(self, access_token: str | None = None) -> Self:
        """Duplicate the chart and create a new editable copy via the Datawrapper API.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            A new BaseChart instance representing the duplicated chart.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        # Call the copy_chart method from the client
        response = client.copy_chart(chart_id=self.chart_id)

        # Extract the new chart ID
        if not isinstance(response, dict):
            raise ValueError(f"Unexpected response type from API: {type(response)}")
        new_chart_id = response.get("id")
        if not new_chart_id or not isinstance(new_chart_id, str):
            raise ValueError(f"Invalid chart ID received from API: {new_chart_id}")

        # Fetch the full chart data using the class's get method
        return self.__class__.get(chart_id=new_chart_id, access_token=access_token)

    def fork(self, access_token: str | None = None) -> Self:
        """Fork the chart and create an editable copy via the Datawrapper API.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            A new BaseChart instance representing the forked chart.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        # Call the fork_chart method from the client
        response = client.fork_chart(chart_id=self.chart_id)

        # Extract the new chart ID
        if not isinstance(response, dict):
            raise ValueError(f"Unexpected response type from API: {type(response)}")
        new_chart_id = response.get("id")
        if not new_chart_id or not isinstance(new_chart_id, str):
            raise ValueError(f"Invalid chart ID received from API: {new_chart_id}")

        # Fetch the full chart data using the class's get method
        return self.__class__.get(chart_id=new_chart_id, access_token=access_token)

    # The legacy client returns list[dict[str, Any]], so this matches it.
    def get_display_urls(self, access_token: str | None = None) -> list[dict[str, Any]]:
        """Get the URLs for the published chart, table or map.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            A list of dictionaries containing the display URLs for the chart.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        # Call the get_chart_display_urls method from the client
        return client.get_chart_display_urls(chart_id=self.chart_id)

    def get_iframe_code(
        self, responsive: bool = False, access_token: str | None = None
    ) -> str:
        """Get the iframe embed code for the chart, table, or map.

        Args:
            responsive: Whether to return responsive iframe code, by default False
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            The iframe embed code as a string.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        # Call the get_iframe_code method from the client
        return client.get_iframe_code(chart_id=self.chart_id, responsive=responsive)

    def display(self, access_token: str | None = None) -> IFrame:
        """Display the chart as an IFrame in a Jupyter notebook.

        Args:
            access_token: Optional Datawrapper API access token.
                         If not provided, will use DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            An IPython.display.IFrame object displaying the chart.

        Raises:
            ValueError: If no chart_id is set or no access token is available.
            FailedRequestError: If Datawrapper answers the request with an error.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        # Get the client
        client = self._get_client(access_token)

        # Call the display_chart method from the client
        return client.display_chart(chart_id=self.chart_id)

    def get_editor_url(self) -> str:
        """Get the Datawrapper editor URL for this chart.

        Returns:
            The Datawrapper editor URL as a string.

        Raises:
            ValueError: If no chart_id is set.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        return f"https://app.datawrapper.de/edit/{self.chart_id}/visualize#refine"

    def get_png_url(self) -> str:
        """Get the fallback PNG image URL for noscript tags.

        Returns:
            The PNG image URL in the format https://datawrapper.dwcdn.net/{chart_id}/full.png

        Raises:
            ValueError: If no chart_id is set.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        return f"https://datawrapper.dwcdn.net/{self.chart_id}/full.png"

    def get_public_url(self) -> str:
        """Get the public URL for the published chart.

        Returns:
            The public URL in the format https://datawrapper.dwcdn.net/{chart_id}/

        Raises:
            ValueError: If no chart_id is set.

        Note:
            This method returns the URL regardless of whether the chart is actually
            published. If the chart is not published, the URL will not be accessible.
            Use publish() to publish the chart before accessing this URL.
        """
        if self.chart_id in (None, ""):
            raise ValueError(
                "No chart_id set. Use create() first or set chart_id manually."
            )

        return f"https://datawrapper.dwcdn.net/{self.chart_id}/"
