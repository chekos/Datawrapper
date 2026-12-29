from collections.abc import Iterator
from typing import Literal

from pydantic import (
    ConfigDict,
    Field,
    field_validator,
    model_serializer,
    model_validator,
)

from datawrapper.charts.enums import DateFormat, NumberDivisor, NumberFormat
from datawrapper.charts.models.known_settings import KnownSettings

from .settings import JsonObject


class ColumnFormat(KnownSettings):
    """A data class for the Datawrapper API's 'column_format' attribute."""

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "column": "sales",
                    "type": "number",
                    "ignore": False,
                    "number-prepend": "$",
                    "number-append": "",
                }
            ]
        },
    )

    #: "The name of the data column for the line"
    column: str = Field(
        description="The name of the data column for the line",
        min_length=1,
    )

    #: The data type of the column
    type: Literal["auto", "text", "number", "date"] = Field(
        default="auto", description="The data type of the column"
    )

    #: Whether to ignore the column
    ignore: bool = Field(default=False, description="Whether to ignore the column")

    #: What to prepend before the number
    number_prepend: str = Field(
        default="",
        alias="number-prepend",
        description="What to prepend before the number",
    )

    #: What to append after the number
    number_append: str = Field(
        default="", alias="number-append", description="What to append after the number"
    )

    #: Number divisor for scaling values (use NumberDivisor enum or raw API values)
    number_divisor: NumberDivisor | int | str = Field(
        default=0,
        alias="number-divisor",
        description="Number divisor for scaling values. Use NumberDivisor enum for readability or raw API values (0, 'auto', 3, 6, 9, -2, -3, -6, -9, -12).",
    )

    #: Number/date format for the column (use DateFormat or NumberFormat enum or raw format strings)
    number_format: DateFormat | NumberFormat | str = Field(
        default="-",
        alias="number-format",
        description="Number or date format for the column. Use DateFormat for temporal data, NumberFormat for numeric data, or provide custom format strings.",
    )

    @field_validator("number_divisor")
    @classmethod
    def validate_number_divisor(
        cls, v: NumberDivisor | int | str
    ) -> NumberDivisor | int | str:
        """Validate number_divisor is a valid value.

        Accepts NumberDivisor enum values or raw API values (int or str).

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        # If it's already a NumberDivisor enum, it's valid
        if isinstance(v, NumberDivisor):
            return v

        # Define valid raw values (both int and string representations)
        valid_values = {
            0,
            "0",
            "auto",
            3,
            "3",
            6,
            "6",
            9,
            "9",
            -2,
            "-2",
            -3,
            "-3",
            -6,
            "-6",
            -9,
            "-9",
            -12,
            "-12",
        }

        if v not in valid_values:
            raise ValueError(
                f"Invalid number_divisor: {v}. Use NumberDivisor enum or valid API values: "
                f"0, 'auto', 3, 6, 9, -2, -3, -6, -9, -12"
            )
        return v


class ColumnFormatList(KnownSettings):
    """A wrapper for a list of ColumnFormat objects that handles API serialization.

    The Datawrapper API expects column-format as a dictionary where column names
    are keys and format configs are values. This model handles the conversion
    between the user-friendly list format and the API's dict format.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "examples": [
                {
                    "formats": [
                        {"column": "sales", "type": "number", "number-prepend": "$"},
                        {"column": "date", "type": "date"},
                    ]
                }
            ]
        },
    )

    #: The list of column format configurations
    formats: list[ColumnFormat] = Field(
        default_factory=list,
        description="The list of column format configurations",
    )

    @model_validator(mode="before")
    @classmethod
    def convert_from_dict_or_list(cls, data: object) -> object:
        """Convert dict format (from API) or list format to internal structure.

        Handles three input formats:
        1. Dict with 'formats' key (already in correct format)
        2. Dict without 'formats' key (API format - column names as keys)
        3. List of ColumnFormat objects or dicts (direct list format)

        Returns:
            The data converted to the internal structure.

        Raises:
            ValueError: If the value is not valid.
        """
        # If it's already a dict with 'formats', use it as-is
        if isinstance(data, dict) and "formats" in data:
            formats = data["formats"]
            # Ensure all items are ColumnFormat objects
            if isinstance(formats, list):
                data["formats"] = [
                    item
                    if isinstance(item, ColumnFormat)
                    else ColumnFormat.model_validate(item)
                    for item in formats
                ]
            return data

        # If it's a dict without 'formats', assume it's API format (column names as keys)
        if isinstance(data, dict):
            formats_list = []
            for col_name, col_config in data.items():
                # Datawrapper sometimes saves "no format" as an empty list
                if col_config == []:
                    col_config = {}
                if not isinstance(col_config, dict):
                    raise ValueError(
                        f"column_format values must be dictionaries, got {type(col_config).__name__} for column '{col_name}'"
                    )
                formats_list.append({"column": col_name, **col_config})
            return {"formats": formats_list}

        # If it's a list, wrap it in the formats key
        if isinstance(data, list):
            return {"formats": data}

        # For any other type, return as-is and let Pydantic validation handle it
        return data

    @model_serializer
    def serialize_to_dict(self) -> dict[str, JsonObject]:
        """Serialize to API format (dict with column names as keys).

        Converts the internal list format to the dictionary format expected
        by the Datawrapper API, filtering out default values.

        Returns:
            A dictionary in API format, keyed by column name.
        """
        if not self.formats:
            return {}

        result: dict[str, JsonObject] = {}
        for col_format in self.formats:
            # Extract column name as key
            col_name = col_format.column

            # Serialize the format config (excluding the column field)
            col_config = col_format.model_dump(by_alias=True, exclude={"column"})

            # Only include non-default values to match API expectations
            filtered_config: JsonObject = {}
            for key, value in col_config.items():
                # Include if not a default value
                if (
                    (key == "type" and value != "auto")
                    or (key == "ignore" and value is not False)
                    or (key in ("number-prepend", "number-append") and value != "")
                ):
                    filtered_config[key] = value
                elif key == "number-format" and value not in ("-", "auto"):
                    # "-" is the model default, "auto" the API's
                    filtered_config[key] = value
                elif key == "number-divisor" and value not in (0, "0"):
                    # Convert NumberDivisor enum to its value for API
                    if isinstance(value, NumberDivisor):
                        filtered_config[key] = value.value
                    else:
                        filtered_config[key] = value

            result[col_name] = filtered_config

        return result

    def __iter__(self) -> Iterator[ColumnFormat]:  # ty: ignore[incompatible-method-override]
        """Allow iteration over the formats list.

        Returns:
            An iterator over the items.
        """
        return iter(self.formats)

    def __len__(self) -> int:
        """Return the number of formats."""
        return len(self.formats)

    def __getitem__(self, index: int | slice) -> ColumnFormat | list[ColumnFormat]:
        """Allow indexing into the formats list.

        Returns:
            The item at the given position.
        """
        return self.formats[index]


class DataChange(KnownSettings):
    """A data-value correction from Datawrapper's Check & Describe step.

    Datawrapper stores individual cell edits in ``metadata.data.changes``. Row
    and column are zero-based indexes into the uploaded dataset, value is the
    replacement value, and time is the edit timestamp in Unix milliseconds when
    Datawrapper includes it. Overwritten cells can include previous, while
    added-column/header edits can omit it.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "row": 9,
                    "column": 3,
                    "value": "1.7",
                    "time": 1573134075869,
                    "previous": "0.7",
                }
            ]
        },
    )

    #: The zero-based row index for the change
    row: int = Field(
        ge=0,
        description="The zero-based row index for the data change",
    )

    #: The zero-based column index for the change
    column: int = Field(
        ge=0,
        description="The zero-based column index for the data change",
    )

    #: The replacement value stored by Datawrapper
    value: str = Field(description="The replacement value for the changed cell")

    #: Unix time in milliseconds when the change was made, when available
    time: int | None = Field(
        default=None,
        ge=0,
        description="Unix time in milliseconds when the change was made",
    )

    #: The original value overwritten by the correction, when Datawrapper includes it
    previous: str | None = Field(
        default=None,
        description="The original value overwritten by the correction",
    )

    #: The ID Datawrapper gives the change
    id: str | None = Field(
        default=None,
        description="The ID Datawrapper gives the change",
    )

    #: Whether Datawrapper marks the change as ignored
    ignored: bool | None = Field(
        default=None,
        description="Whether Datawrapper marks the change as ignored",
    )

    #: The change's place in Datawrapper's list of changes
    index: int | None = Field(
        default=None,
        alias="_index",
        ge=0,
        description="The change's place in Datawrapper's list of changes",
    )

    @model_serializer
    def serialize_change(self) -> JsonObject:
        """Serialize only fields that Datawrapper supplied or the user set.

        Returns:
            A dictionary holding only the fields that were supplied or set.
        """
        result: JsonObject = {
            "row": self.row,
            "column": self.column,
            "value": self.value,
        }
        if self.time is not None:
            result["time"] = self.time
        if "previous" in self.model_fields_set:
            result["previous"] = self.previous
        if self.id is not None:
            result["id"] = self.id
        if self.ignored is not None:
            result["ignored"] = self.ignored
        if self.index is not None:
            result["_index"] = self.index
        return result


class DataChangeList(KnownSettings):
    """Collection wrapper for Datawrapper's ``metadata.data.changes`` value.

    Datawrapper's public docs show ``changes`` as a list of change objects. Some
    API responses return an object keyed by internal change IDs instead. This
    wrapper accepts both forms and serializes back to the same form it received;
    direct user-created lists remain lists.
    """

    model_config = ConfigDict(populate_by_name=True)

    #: The list of data changes
    changes: list[DataChange] = Field(
        default_factory=list, description="The list of data changes"
    )

    #: Internal keys from API object-shaped changes, when that shape was supplied
    keys: list[str] | None = Field(
        default=None,
        exclude=True,
        description="Internal keys from API object-shaped changes, when that shape was supplied",
    )

    @model_validator(mode="before")
    @classmethod
    def convert_from_dict_or_list(cls, data: object) -> object:
        """Accept docs-style lists, API object maps, or wrapped values.

        Returns:
            The changes, converted to the internal structure.
        """
        if isinstance(data, cls):
            return {"changes": data.changes, "keys": data.keys}
        if isinstance(data, dict) and "changes" in data:
            return data
        if isinstance(data, dict):
            keys = list(data.keys())
            return {"changes": list(data.values()), "keys": keys}
        if isinstance(data, list):
            return {"changes": data}
        return data

    @model_serializer
    def serialize_changes(self) -> list[JsonObject] | dict[str, JsonObject]:
        """Serialize to the same changes container shape that was provided.

        Returns:
            The changes, in the same shape they were provided in.
        """
        serialized: list[JsonObject] = [
            change.model_dump(by_alias=True) for change in self.changes
        ]
        if self.keys is not None and len(self.keys) == len(serialized):
            return dict(zip(self.keys, serialized, strict=True))
        return serialized

    def __iter__(self) -> Iterator[DataChange]:  # ty: ignore[incompatible-method-override]
        """Allow iteration over the changes list.

        Returns:
            An iterator over the items.
        """
        return iter(self.changes)

    def __len__(self) -> int:
        """Return the number of changes."""
        return len(self.changes)

    def __getitem__(self, index: int | slice) -> DataChange | list[DataChange]:
        """Allow indexing into the changes list.

        Returns:
            The item at the given position.
        """
        return self.changes[index]

    def __bool__(self) -> bool:
        """Return whether any changes are present."""
        return bool(self.changes)


class Transform(KnownSettings):
    """A model for the Datawrapper API's 'data' metadata attribute."""

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "examples": [
                {
                    "transpose": False,
                    "vertical-header": True,
                    "horizontal-header": True,
                    "column-order": [0, 1, 2],
                    "column-format": [
                        {"column": "sales", "type": "number", "number-prepend": "$"}
                    ],
                    "changes": [
                        {
                            "row": 9,
                            "column": 3,
                            "value": "1.7",
                            "time": 1573134075869,
                            "previous": "0.7",
                        }
                    ],
                    "external-data": "",
                    "use-datawrapper-cdn": True,
                    "upload-method": "copy",
                }
            ]
        },
    )

    #: Whether to transpose the data
    transpose: bool = Field(default=False, description="Whether to transpose the data")

    #: Whether the first column of the data holds the name of each row
    vertical_header: bool = Field(
        default=True,
        alias="vertical-header",
        description="Whether the first column of the data holds the name of each row",
    )

    #: Whether the first row of the data holds the column names
    horizontal_header: bool = Field(
        default=True,
        alias="horizontal-header",
        description="Whether the first row of the data holds the column names",
    )

    # The order of the columns
    #: The order of the columns
    column_order: list[int] = Field(
        default_factory=list,
        alias="column-order",
        description="The order of the columns",
    )

    # Use ColumnFormatList wrapper for column-format
    #: The formatting options for the data columns
    column_format: ColumnFormatList = Field(
        default_factory=ColumnFormatList,
        alias="column-format",
        description="The formatting options for the data columns",
    )

    #: Individual value corrections made in the Check & Describe tab
    changes: DataChangeList = Field(
        default_factory=DataChangeList,
        exclude_if=lambda value: not value,
        description="Individual value corrections made in the Check & Describe tab",
    )

    #: An external data source URL
    external_data: str = Field(
        default="", alias="external-data", description="An external data source URL"
    )

    #: Whether or not the external data URL should use the datawrapper CDN
    use_datawrapper_cdn: bool = Field(
        default=True,
        alias="use-datawrapper-cdn",
        description="Whether or not the external data URL should use the datawrapper CDN",
    )

    #: The uploading method for the data
    upload_method: Literal["copy", "upload", "google-spreadsheet", "external-data"] = (
        Field(
            default="copy",
            alias="upload-method",
            description="The uploading method for the data",
        )
    )
