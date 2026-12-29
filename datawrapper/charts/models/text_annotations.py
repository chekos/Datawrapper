"""Text annotation models for Datawrapper charts."""

from typing import Any, ClassVar

from pydantic import (
    ConfigDict,
    Field,
    JsonValue,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from datawrapper.charts.enums import (
    ArrowHead,
    ConnectorLineType,
    StrokeType,
    StrokeWidth,
    TextAlign,
)
from datawrapper.charts.models.known_settings import KnownSettings
from datawrapper.charts.models.settings import JsonObject


class DictKeyId(str):
    """An annotation ID that was read from the key of a dictionary.

    Datawrapper keeps some annotations in a dictionary keyed by ID, and the ID is
    not saved inside the entry. It behaves like any other text, but a model built
    from it knows not to write the ID back (see ``flag_key_id``).

    Examples:
        >>> DictKeyId("abc") == "abc"
        True
    """

    __slots__ = ()


def flag_key_id(data: object) -> object:
    """Turn off ``write_id`` when the ID came from a dictionary key.

    Args:
        data: The values an annotation is being built from.

    Returns:
        The same values, with ``write_id`` set to False when ``id`` is a
        ``DictKeyId`` and ``write_id`` was not given. Anything else is returned
        unchanged.

    Examples:
        >>> flag_key_id({"id": DictKeyId("abc")})["write_id"]
        False
        >>> flag_key_id({"id": "abc"})
        {'id': 'abc'}
    """
    if (
        isinstance(data, dict)
        and isinstance(data.get("id"), DictKeyId)
        and "write_id" not in data
    ):
        return {**data, "write_id": False}
    return data


def read_annotation_entries(
    api_data: dict[str, JsonObject] | list[JsonObject] | None,
) -> list[JsonObject]:
    """Copy the entries of a ``text-annotations`` or ``range-annotations`` setting.

    Datawrapper stores annotations either as a dictionary keyed by annotation ID
    or as a list whose entries hold their own ``id``. A dictionary key becomes
    the entry's ``id`` as a ``DictKeyId``, so the model knows the key is not saved
    inside the entry. A list entry keeps whatever ``id`` it carries.

    Args:
        api_data: The setting as Datawrapper stored it, or None.

    Returns:
        A new list of copies, so the original is never changed.

    Examples:
        >>> read_annotation_entries({"abc": {"text": "Hi"}})
        [{'text': 'Hi', 'id': 'abc'}]
        >>> read_annotation_entries([{"id": "x1", "text": "Hi"}])
        [{'id': 'x1', 'text': 'Hi'}]
    """
    if not api_data:
        return []
    if isinstance(api_data, dict):
        return [{**entry, "id": DictKeyId(key)} for key, entry in api_data.items()]
    return [{**entry} for entry in api_data]


class ConnectorLine(KnownSettings):
    """A base class for the Datawrapper API's 'connector-line' attribute.

    Note: The presence of this object implies the connector line is enabled. The enabled field
    is automatically set to True and should not be set to False.
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={"examples": [{"type": "straight", "enabled": True}]},
    )

    #: Whether or not to show the connector line (automatically set to True when object exists)
    enabled: bool = Field(
        default=True,
        description="Whether or not to show the connector line (automatically set to True when object exists)",
    )

    @field_validator("enabled")
    @classmethod
    def validate_enabled(cls, v: bool) -> bool:
        """Validate that enabled is not explicitly set to False.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if v is False:
            raise ValueError(
                "ConnectorLine.enabled cannot be False. To disable connector lines, omit the connector_line field entirely."
            )
        return v

    #: The type of connector line
    type: ConnectorLineType | str = Field(
        default="straight", description="The type of connector line"
    )

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: ConnectorLineType | str) -> ConnectorLineType | str:
        """Validate that type is a valid ConnectorLineType value.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if isinstance(v, str):
            valid_values = [e.value for e in ConnectorLineType]
            if v not in valid_values:
                raise ValueError(
                    f"Invalid connector line type: {v}. Must be one of {valid_values}"
                )
        return v

    #: Whether or not to show a circle at the end of the connector line
    circle: bool = Field(
        default=False,
        description="Whether or not to show a circle at the end of the connector line",
    )

    #: The stroke width of the connector line
    stroke: StrokeWidth | int = Field(
        default=1, description="The stroke width of the connector line"
    )

    @field_validator("stroke")
    @classmethod
    def validate_stroke(cls, v: StrokeWidth | int) -> StrokeWidth | int:
        """Validate that stroke is a valid StrokeWidth value.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if isinstance(v, int):
            valid_values = [e.value for e in StrokeWidth]
            if v not in valid_values:
                raise ValueError(
                    f"Invalid stroke width: {v}. Must be one of {valid_values}"
                )
        return v

    #: The arrow head of the connector line
    arrow_head: ArrowHead | str | bool = Field(
        default="lines",
        alias="arrowHead",
        description="The arrow head of the connector line",
    )

    #: The style of the circle at the end of the connector line
    circle_style: StrokeType | str = Field(
        default="solid",
        alias="circleStyle",
        description="The style of the circle at the end of the connector line",
    )

    @field_validator("circle_style")
    @classmethod
    def validate_circle_style(cls, v: StrokeType | str) -> StrokeType | str:
        """Validate that circle_style is either solid or dashed (not dotted).

        Handles both string and enum inputs. DOTTED is not allowed.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        # Handle enum inputs
        if isinstance(v, StrokeType):
            if v not in [StrokeType.SOLID, StrokeType.DASHED]:
                raise ValueError(
                    f"Invalid circle style: {v.value}. Must be either 'solid' or 'dashed'"
                )
        # Handle string inputs
        elif isinstance(v, str) and v not in ["solid", "dashed"]:
            raise ValueError(
                f"Invalid circle style: {v}. Must be either 'solid' or 'dashed'"
            )
        return v

    #: The radius of the circle at the end of the connector line
    circle_radius: int = Field(
        default=15,
        alias="circleRadius",
        description="The radius of the circle at the end of the connector line",
    )

    #: Whether or not to inherit the color of the annotation
    inherit_color: bool = Field(
        default=False,
        alias="inheritColor",
        description="Whether or not to inherit the color of the annotation",
    )

    #: The padding between the target and the connector line
    target_padding: int = Field(
        default=4,
        alias="targetPadding",
        description="The padding between the target and the connector line",
    )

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

        Real range plots store it on their connector lines. A line that never
        had it saves exactly what it always did.

        Args:
            handler: Pydantic's own serializer for the model.

        Returns:
            The connector line as a dictionary.

        Examples:
            >>> "useAxisColor" in ConnectorLine().model_dump(by_alias=True)
            False
            >>> ConnectorLine(use_axis_color=False).model_dump(by_alias=True)[
            ...     "useAxisColor"
            ... ]
            False
        """
        data: dict[str, JsonValue] = dict(handler(self))
        if data.get("useAxisColor", ...) is None:
            data.pop("useAxisColor", None)
        return data


class TextAnnotation(KnownSettings):
    """A base class for the Datawrapper API's 'text-annotations' attribute."""

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "text": "Hello World",
                    "x": 0,
                    "y": 0,
                }
            ]
        },
    )

    #: Whether a stored, switched-off connector line is kept when reading (it is
    #: dropped by default, because a new annotation turns the line off by leaving it out)
    keep_disabled_connector_line: ClassVar[bool] = False

    #: Extra keys, beyond ``x``, ``y`` and ``yAxis``, that a subclass reads out of
    #: ``position`` (it writes them in its own ``_position``)
    position_keys: ClassVar[tuple[str, ...]] = ()

    #: The unique ID for this annotation, kept exactly as it was read
    id: str | None = Field(
        default=None,
        description=(
            "The unique ID for this annotation. Written into the saved entry when "
            "it is set, unless it was read from the key of a dictionary"
        ),
    )

    #: Whether the id is written into the saved entry
    write_id: bool = Field(
        default=True,
        exclude=True,
        description=(
            "Whether the id is saved inside the entry. Reading a dictionary keyed "
            "by annotation ID turns this off, because Datawrapper keeps that ID in "
            "the key, not in the entry"
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def mark_key_id(cls, data: object) -> object:
        """Do not write back an ID that was read from a dictionary key.

        Args:
            data: The values the annotation is built from.

        Returns:
            The values, with ``write_id`` turned off for a ``DictKeyId``.
        """
        return flag_key_id(data)

    #: Whether or not to show a text outline
    outline: bool = Field(
        default=True, alias="bg", description="Whether or not to show a text outline"
    )

    #: The x offset of the annotation relative to its position
    dx: int | float = Field(
        default=0, description="The x offset of the annotation relative to its position"
    )

    #: The y offset of the annotation relative to its position
    dy: int | float = Field(
        default=0, description="The y offset of the annotation relative to its position"
    )

    @field_validator("dx", "dy", mode="before")
    @classmethod
    def parse_offset(cls, v: object) -> object:
        """Accept offsets the Datawrapper editor stores as numeric strings.

        Args:
            v: The raw ``dx`` or ``dy`` value. Numbers pass through unchanged; a
                numeric string such as ``"3"`` or ``"-29.5"`` is converted.

        Returns:
            An ``int`` when ``v`` is a string holding a whole number, a ``float``
            when it holds a decimal, otherwise ``v`` unchanged.

        Raises:
            ValueError: If ``v`` is text that is not a number.

        Examples:
            >>> TextAnnotation(x="a", y="b", text="Note", dx="3", dy="-29.5").dy
            -29.5
        """
        if isinstance(v, str):
            number = float(v)
            return int(number) if number.is_integer() else number
        return v

    #: Whether or not to bold the text
    bold: bool = Field(default=False, description="Whether or not to bold the text")

    #: The size of the text
    size: int = Field(default=14, description="The size of the text")

    #: The words to show
    text: str = Field(min_length=1, description="The words to show")

    #: The alignment of the text
    align: TextAlign | str = Field(
        default="tl", description="The alignment of the text"
    )

    @field_validator("align")
    @classmethod
    def validate_align(cls, v: TextAlign | str) -> TextAlign | str:
        """Validate that align is a valid TextAlign value.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if isinstance(v, str):
            valid_values = [e.value for e in TextAlign]
            if v not in valid_values:
                raise ValueError(
                    f"Invalid text alignment: {v}. Must be one of {valid_values}"
                )
        return v

    #: The color of the text
    color: str | bool = Field(
        default=False,  # If you don't set a color, it will default to the Datawrapper standard
        description="The color of the text",
    )

    #: The width of the text as a percentage of the chart width. ``None`` sets no
    #: width, as on some saved charts.
    width: float | None = Field(
        default=33.3,
        description=(
            "The width of the text as a percentage of the chart width. None sets no "
            "width, as on some saved charts."
        ),
    )

    @field_validator("width")
    @classmethod
    def validate_width(cls, v: float | None) -> float | None:
        """Validate that width is between 0.0 and 100.0, or not set.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if v is not None and not 0.0 <= v <= 100.0:
            raise ValueError(
                f"Invalid width: {v}. Must be between 0.0 and 100.0 (inclusive)"
            )
        return v

    #: Whether or not to italicize the text
    italic: bool = Field(
        default=False, description="Whether or not to italicize the text"
    )

    #: The x position of the annotation
    x: int | float | str = Field(
        description="The x position of the annotation: a number, or text such as a date"
    )

    #: The y position of the annotation
    y: int | float | str = Field(
        description="The y position of the annotation: a number, or text such as a date"
    )

    #: Whether or not to underline the text
    underline: bool = Field(
        default=False, description="Whether or not to underline the text"
    )

    #: Whether or not to show the annotation on mobile
    show_mobile: bool = Field(
        default=True,
        alias="showMobile",
        description="Whether or not to show the annotation on mobile",
    )

    #: Whether or not to show the annotation on desktop
    show_desktop: bool = Field(
        default=True,
        alias="showDesktop",
        description="Whether or not to show the annotation on desktop",
    )

    #: The connector line for the annotation (None = disabled, object = enabled)
    # dict[Any, Any], not JsonObject: see the note on text_annotations in mixins.py.
    #: The connector line for the annotation (None = disabled, object = enabled)
    connector_line: ConnectorLine | dict[Any, Any] | None = Field(
        default=None,
        alias="connectorLine",
        description="The connector line for the annotation (None = disabled, object = enabled)",
    )

    #: Whether or not to show a mobile fallback
    mobile_fallback: bool = Field(
        default=False,
        alias="mobileFallback",
        description="Whether or not to show a mobile fallback",
    )

    #: Which y axis the position is measured on (written only when set)
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'. Not saved unless set",
    )

    #: Whether Datawrapper's editor found the annotation valid (written only when set)
    is_valid: bool | None = Field(
        default=None,
        alias="isValid",
        description="Whether Datawrapper's editor found the annotation valid. Not saved unless set",
    )

    @field_validator("connector_line", mode="before")
    @classmethod
    def parse_connector_line(cls, v: object) -> object:
        """Keep a stored, switched-off connector line when the class asks for it.

        Args:
            v: A connector line object, a dict as the API stores it, or None.

        Returns:
            A ``StoredConnectorLine`` for a non-empty dict when
            ``keep_disabled_connector_line`` is true, otherwise ``v`` unchanged.

        Examples:
            >>> note = StoredConnectorTextAnnotation(
            ...     text="Hi", x=1, y=2, connector_line={"enabled": False}
            ... )
            >>> type(note.connector_line).__name__
            'StoredConnectorLine'
        """
        if cls.keep_disabled_connector_line and isinstance(v, dict) and v:
            return StoredConnectorLine.model_validate(v)
        return v

    def _position(self) -> JsonObject:
        """Give the ``position`` block, before ``yAxis`` is added.

        Subclasses with a different position shape override this.

        Returns:
            The ``x`` and ``y`` of the annotation.

        Examples:
            >>> TextAnnotation(text="Hi", x=1, y=2)._position()
            {'x': 1, 'y': 2}
        """
        return {"x": self.x, "y": self.y}

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary for the Datawrapper API.

        The ``id`` is written when it is set, unless it was read from the key of
        a dictionary. ``width``, ``yAxis`` (inside ``position``) and ``isValid`` are
        written only when they are set.

        Returns:
            A dictionary in the format the Datawrapper API expects.

        Examples:
            >>> note = TextAnnotation(text="Hi", x=1, y=2, id="a1", y_axis="y")
            >>> result = note.serialize_model()
            >>> result["id"], result["position"]
            ('a1', {'x': 1, 'y': 2, 'yAxis': 'y'})
            >>> "id" in TextAnnotation(text="Hi", x=1, y=2).serialize_model()
            False
        """
        position = self._position()
        if self.y_axis is not None:
            position["yAxis"] = self.y_axis
        model: JsonObject = {
            "bg": self.outline,
            "dx": self.dx,
            "dy": self.dy,
            "bold": self.bold,
            "size": self.size,
            "text": self.text,
            "align": self.align,
            "color": self.color,
            "italic": self.italic,
            "position": position,
            "underline": self.underline,
            "showMobile": self.show_mobile,
            "showDesktop": self.show_desktop,
            "mobileFallback": self.mobile_fallback,
        }
        if self.width is not None:
            model["width"] = self.width
        if self.id is not None and self.write_id:
            model["id"] = self.id
        if self.is_valid is not None:
            model["isValid"] = self.is_valid

        # Add connector line if configured (None = disabled, omit field entirely)
        if self.connector_line is not None:
            if isinstance(self.connector_line, dict):
                model["connectorLine"] = ConnectorLine.model_validate(
                    self.connector_line
                ).model_dump(by_alias=True)
            else:
                model["connectorLine"] = self.connector_line.model_dump(by_alias=True)
        # If connector_line is None, omit the field entirely (enabled by presence pattern)

        return model

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Deserialize annotations from API response format.

        Handles both dict format (UUID keys from API) and list format (an ``id``
        inside each entry). A list entry keeps the ``id`` it carries. Besides
        ``x`` and ``y``, the ``yAxis`` and every key named in ``position_keys``
        are lifted out of ``position``. A switched-off connector line is dropped,
        unless the class sets ``keep_disabled_connector_line``. A note saved without a
        ``width`` is read as having none, not this library's default.

        Args:
            api_data: Dictionary mapping UUID keys to annotation data, list of annotation dicts, or None

        Returns:
            List of annotation dicts with 'id' field preserved and position flattened

        Examples:
            >>> TextAnnotation.deserialize_model(
            ...     [
            ...         {
            ...             "id": "a1",
            ...             "text": "Hi",
            ...             "position": {"x": 1, "y": 2, "yAxis": "y"},
            ...         }
            ...     ]
            ... )[0]["id"]
            'a1'
        """
        result: list[JsonObject] = []
        for anno_dict in read_annotation_entries(api_data):
            anno_dict.setdefault("width", None)
            # Flatten position object to x/y fields if present
            if "position" in anno_dict:
                position = anno_dict.pop("position")
                if isinstance(position, dict):
                    anno_dict["x"] = position.get("x")
                    anno_dict["y"] = position.get("y")
                    for key in ("yAxis", *cls.position_keys):
                        if key in position:
                            anno_dict[key] = position[key]

            # Handle connector line deserialization (enabled by presence pattern)
            if "connectorLine" in anno_dict:
                connector = anno_dict["connectorLine"]
                # If enabled is False or missing, set to None (disabled)
                # Otherwise keep the connector line object (enabled)
                if (
                    isinstance(connector, dict)
                    and not connector.get("enabled", False)
                    and not (cls.keep_disabled_connector_line and connector)
                ):
                    anno_dict["connectorLine"] = None

            result.append(anno_dict)

        return result


class RowTextAnnotation(TextAnnotation):
    """A text annotation on a chart drawn as a stack of rows.

    Bar-like charts (bars, stacked bars, bullet bars, grouped bars, split bars, arrow
    charts) are
    stacks of rows, not plots with a y axis. So instead of a ``y`` position,
    Datawrapper places the text with a ``row_index`` (the row the offset counts
    from) and a ``row_offset`` (how many pixels to move from there, negative is
    up). ``x`` is a position on the value axis. ``group`` names the group of rows
    the text sits in, on a chart that groups its rows. ``y`` is only written when
    it is set.

    Examples:
        >>> note = RowTextAnnotation(
        ...     text="Big jump", x="63.8", row_index=4, row_offset=-26
        ... )
        >>> note.serialize_model()["position"]
        {'x': '63.8', 'rowIndex': 4, 'rowOffset': -26}
    """

    position_keys: ClassVar[tuple[str, ...]] = ("rowIndex", "rowOffset", "group")

    #: The group of rows the annotation sits in, on a chart with several groups
    group: str | None = Field(
        default=None, description="The group of rows the annotation sits in"
    )

    #: The y position, not used by the usual stack of rows
    y: int | float | str | None = Field(  # ty: ignore[incompatible-attribute-override]
        default=None,
        description=(
            "The y position. Rows place text by row index and row offset "
            "instead, so this is usually not set"
        ),
    )

    #: The row the note belongs to, counting from 0 in the order of the data
    row_index: int | None = Field(
        default=None,
        alias="rowIndex",
        description=(
            "The row the note belongs to, counting from 0 in the order of the data, "
            "even when the chart is sorted"
        ),
    )

    #: How many pixels to move from the row index (negative is up)
    row_offset: int | float | None = Field(
        default=None,
        alias="rowOffset",
        description="How many pixels to move from the row index (negative is up)",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block: ``x`` plus whatever of the rest is set.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> RowTextAnnotation(text="Hi", x=1, row_offset=-2)._position()
            {'x': 1, 'rowOffset': -2}
        """
        position: JsonObject = {"x": self.x}
        if self.y is not None:
            position["y"] = self.y
        if self.row_index is not None:
            position["rowIndex"] = self.row_index
        if self.row_offset is not None:
            position["rowOffset"] = self.row_offset
        if self.group is not None:
            position["group"] = self.group
        return position


class StoredConnectorLine(ConnectorLine):
    """A connector line that may be stored as switched off.

    Datawrapper keeps a switched-off connector line as a full block with
    ``enabled`` set to false. ``ConnectorLine`` refuses that, because a new
    annotation turns the line off by leaving it out. This version accepts it,
    so a block read from a chart can be written back exactly as stored.

    Examples:
        >>> line = StoredConnectorLine(enabled=False)
        >>> line.model_dump(by_alias=True)["enabled"]
        False
    """

    @field_validator("enabled")
    @classmethod
    def validate_enabled(cls, v: bool) -> bool:
        """Accept both true and false.

        Args:
            v: The stored value of ``enabled``.

        Returns:
            The value, unchanged.
        """
        return v


class StoredConnectorTextAnnotation(TextAnnotation):
    """A text annotation that keeps a switched-off connector line as stored.

    ``AreaChart`` and ``ScatterPlot`` use this class. Their real charts store a
    switched-off connector line on every annotation. ``TextAnnotation`` turns
    that into ``connector_line=None`` and leaves it out when writing. This class
    keeps the stored block as a ``StoredConnectorLine`` with ``enabled=False``
    and writes it back as it was. An empty ``connectorLine`` block still reads
    as ``None``. The work is done by the base class; this class only turns on
    ``keep_disabled_connector_line``.

    Examples:
        >>> data = {
        ...     "text": "Note",
        ...     "position": {"x": 1, "y": 2},
        ...     "connectorLine": {"enabled": False, "type": "straight"},
        ... }
        >>> [a] = StoredConnectorTextAnnotation.deserialize_model([data])
        >>> note = StoredConnectorTextAnnotation(**a)
        >>> note.serialize_model()["connectorLine"]["enabled"]
        False
    """

    keep_disabled_connector_line: ClassVar[bool] = True
