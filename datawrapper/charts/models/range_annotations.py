"""Range and line annotation models for Datawrapper charts."""

from typing import Any, ClassVar, Literal

from pydantic import ConfigDict, Field, field_validator, model_validator

from datawrapper.charts.enums import StrokeType, StrokeWidth
from datawrapper.charts.models.known_settings import KnownSettings
from datawrapper.charts.models.settings import JsonObject
from datawrapper.charts.models.text_annotations import (
    flag_key_id,
    read_annotation_entries,
)


class RangePattern(KnownSettings):
    """The stripes that fill a range annotation, for the Datawrapper API's 'pattern' attribute.

    Datawrapper uses the stripes only when the annotation's ``display`` is
    ``"range"``. A ``"solid"`` pattern looks the same as no pattern.

    Examples:
        >>> RangePattern(type="diagonal-up", width=2, gap=4).gap
        4
        >>> RangePattern().type
        'solid'
    """

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={"examples": [{"type": "diagonal-up", "width": 3, "gap": 3}]},
    )

    #: The direction of the stripes, or ``"solid"`` for none
    type: Literal["solid", "diagonal-up", "diagonal-down"] = Field(
        default="solid",
        description="The direction of the stripes, or 'solid' for none",
    )

    #: The width of each stripe, from 1 to 20
    width: int = Field(
        default=3, ge=1, le=20, description="The width of each stripe, from 1 to 20"
    )

    #: The gap between stripes, from 1 to 20
    gap: int = Field(
        default=3, ge=1, le=20, description="The gap between stripes, from 1 to 20"
    )

    def serialize_model(self) -> JsonObject:
        """Serialize the pattern to the format Datawrapper stores.

        Returns:
            A dictionary with ``type``, ``width`` and ``gap``.

        Examples:
            >>> RangePattern(type="diagonal-down").serialize_model()
            {'type': 'diagonal-down', 'width': 3, 'gap': 3}
        """
        return {"type": self.type, "width": self.width, "gap": self.gap}


class RangeAnnotation(KnownSettings):
    """A base class for the Datawrapper API's 'range-annotations' attribute."""

    model_config = ConfigDict(
        populate_by_name=True,
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "type": "x",
                    "x0": 0,
                    "x1": 0,
                    "y0": 0,
                    "y1": 0,
                }
            ]
        },
    )

    #: Extra keys, beyond the four positions and ``yAxis``, that a subclass reads
    #: out of ``position`` (it writes them in its own ``_position``)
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

    #: The axis of the annotation
    type: Literal["x", "y"] = Field(
        default="x", description="The axis of the annotation"
    )

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        """Validate that type is either 'x' or 'y'.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if v not in ["x", "y"]:
            raise ValueError(f"Invalid type: {v}. Must be either 'x' or 'y'")
        return v

    #: The color of the annotation
    color: str = Field(default="#989898", description="The color of the annotation")

    #: The display style of the annotation
    display: Literal["line", "range"] = Field(
        default="range", description="The display style of the annotation"
    )

    @field_validator("display")
    @classmethod
    def validate_display(cls, v: str) -> str:
        """Validate that display is either 'line' or 'range'.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if v not in ["line", "range"]:
            raise ValueError(f"Invalid display: {v}. Must be either 'line' or 'range'")
        return v

    #: The opacity of the annotation
    opacity: int = Field(default=50, description="The opacity of the annotation")

    @field_validator("opacity", mode="before")
    @classmethod
    def parse_opacity(cls, v: object) -> object:
        """Accept opacities the Datawrapper editor stores as numeric strings.

        Args:
            v: The raw opacity. Numbers pass through unchanged; a numeric string
                such as ``"10"`` or ``"12.5"`` is converted to a whole number.

        Returns:
            The opacity as a whole number when ``v`` is a numeric string,
            otherwise ``v`` unchanged (the next validator checks the 0-100 range).

        Raises:
            ValueError: If ``v`` is text that is not a finite number.

        Examples:
            >>> RangeAnnotation(x0="a", x1="b", opacity="10").opacity
            10
        """
        if isinstance(v, str):
            try:
                return round(float(v))
            except OverflowError as error:
                raise ValueError(
                    f"opacity must be a finite number, got {v!r}"
                ) from error
        return v

    @field_validator("opacity")
    @classmethod
    def validate_opacity(cls, v: int) -> int:
        """Validate that opacity is between 0 and 100.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if not 0 <= v <= 100:
            raise ValueError(f"Invalid opacity: {v}. Must be between 0 and 100")
        return v

    #: The first x position (required for type="x" annotations)
    x0: int | float | str | None = Field(
        default=None,
        description="The first x position (required for type='x' annotations)",
    )

    #: The second x position (required for type="x" range annotations)
    x1: int | float | str | None = Field(
        default=None,
        description="The second x position (required for type='x' range annotations)",
    )

    #: The first y position (required for type="y" annotations)
    y0: int | float | str | None = Field(
        default=None,
        description="The first y position (required for type='y' annotations)",
    )

    #: The second y position (required for type="y" range annotations)
    y1: int | float | str | None = Field(
        default=None,
        description="The second y position (required for type='y' range annotations)",
    )

    #: The stroke type of the annotation, if the display style is a line
    stroke_type: StrokeType | str = Field(
        default="solid",
        alias="strokeType",
        description=" The stroke type of the annotation, if the display style is a line",
    )

    @field_validator("stroke_type")
    @classmethod
    def validate_stroke_type(cls, v: StrokeType | str) -> StrokeType | str:
        """Validate that stroke_type is a valid StrokeType value.

        Returns:
            The validated value, unchanged.

        Raises:
            ValueError: If the value is not valid.
        """
        if isinstance(v, str):
            valid_values = [e.value for e in StrokeType]
            if v not in valid_values:
                raise ValueError(
                    f"Invalid stroke type: {v}. Must be one of {valid_values}"
                )
        return v

    #: The stroke width of the annotation, if the display style is a line
    stroke_width: StrokeWidth | int = Field(
        default=2,
        alias="strokeWidth",
        description="The stroke width of the annotation, if the display style is a line",
    )

    @field_validator("stroke_width")
    @classmethod
    def validate_stroke_width(cls, v: StrokeWidth | int) -> StrokeWidth | int:
        """Validate that stroke_width is a valid StrokeWidth value.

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

    #: The stripes that fill the range (written only when set)
    pattern: RangePattern | None = Field(
        default=None,
        description=(
            "The stripes that fill the range, used when the display style is "
            "'range'. Not saved unless set"
        ),
    )

    @field_validator("pattern", mode="before")
    @classmethod
    def pattern_from_dict(cls, value: object) -> object:
        """Accept the dictionary Datawrapper saves as a ``RangePattern``.

        Args:
            value: The pattern as given.

        Returns:
            A ``RangePattern`` when a dictionary was given, otherwise the value
            unchanged.

        Examples:
            >>> RangeAnnotation(x0=1, x1=2, pattern={"type": "diagonal-up"}).pattern.gap
            3
        """
        if isinstance(value, dict):
            return RangePattern.model_validate(value)
        return value

    #: Which y axis the position is measured on (written only when set)
    y_axis: str | None = Field(
        default=None,
        alias="yAxis",
        description="Which y axis the annotation is measured on, such as 'y'. Not saved unless set",
    )

    #: Whether to show the annotation on desktop (written only when set)
    show_desktop: bool | None = Field(
        default=None,
        alias="showDesktop",
        description="Whether to show the annotation on desktop. Not saved unless set",
    )

    #: Whether to show the annotation on mobile (written only when set)
    show_mobile: bool | None = Field(
        default=None,
        alias="showMobile",
        description="Whether to show the annotation on mobile. Not saved unless set",
    )

    #: Whether Datawrapper's editor found the annotation valid (written only when set)
    is_valid: bool | None = Field(
        default=None,
        alias="isValid",
        description="Whether Datawrapper's editor found the annotation valid. Not saved unless set",
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block, before ``yAxis`` is added.

        Subclasses with extra position keys (such as a group) extend this.

        Returns:
            The positions that are not None.

        Examples:
            >>> RangeAnnotation(x0=1, x1=2)._position()
            {'x0': 1, 'x1': 2}
        """
        position: JsonObject = {}
        if self.x0 is not None:
            position["x0"] = self.x0
        if self.x1 is not None:
            position["x1"] = self.x1
        if self.y0 is not None:
            position["y0"] = self.y0
        if self.y1 is not None:
            position["y1"] = self.y1
        return position

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary for the Datawrapper API.

        Only includes position values that are not None. The ``id`` is written
        when it is set, unless it was read from the key of a dictionary.
        ``yAxis`` (inside ``position``), ``pattern``, ``showDesktop``, ``showMobile``
        and ``isValid`` are written only when they are set.

        Returns:
            A dictionary in the format the Datawrapper API expects.

        Examples:
            >>> note = RangeAnnotation(x0=1, x1=2, id="r1", show_mobile=False)
            >>> result = note.serialize_model()
            >>> result["id"], result["showMobile"]
            ('r1', False)
            >>> "showMobile" in RangeAnnotation(x0=1, x1=2).serialize_model()
            False
        """
        position = self._position()
        if self.y_axis is not None:
            position["yAxis"] = self.y_axis

        result: JsonObject = {
            "type": self.type,
            "color": self.color,
            "display": self.display,
            "opacity": self.opacity,
            "position": position,
            "strokeType": self.stroke_type,
            "strokeWidth": self.stroke_width,
        }
        if self.id is not None and self.write_id:
            result["id"] = self.id
        if self.pattern is not None:
            result["pattern"] = self.pattern.serialize_model()
        if self.show_desktop is not None:
            result["showDesktop"] = self.show_desktop
        if self.show_mobile is not None:
            result["showMobile"] = self.show_mobile
        if self.is_valid is not None:
            result["isValid"] = self.is_valid
        return result

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Deserialize annotations from API response format.

        Handles both dict format (UUID keys from API) and list format (an ``id``
        inside each entry). A list entry keeps the ``id`` it carries. Besides
        ``x0``, ``x1``, ``y0`` and ``y1``, the ``yAxis`` and every key named in
        ``position_keys`` are lifted out of ``position``.

        Args:
            api_data: Dictionary mapping UUID keys to annotation data, list of annotation dicts, or None

        Returns:
            List of annotation dicts with 'id' field preserved and position flattened to x0/x1/y0/y1

        Examples:
            >>> RangeAnnotation.deserialize_model(
            ...     [{"id": "r1", "position": {"x0": 1, "x1": 2, "yAxis": "y"}}]
            ... )[0]["yAxis"]
            'y'
        """
        result: list[JsonObject] = []
        for anno_dict in read_annotation_entries(api_data):
            # Flatten position object to x0/x1/y0/y1 fields if present
            if "position" in anno_dict:
                position = anno_dict.pop("position")
                if isinstance(position, dict):
                    for key in ("x0", "x1", "y0", "y1", "yAxis", *cls.position_keys):
                        if key in position:
                            anno_dict[key] = position[key]
            result.append(anno_dict)
        return result


class RowRangeAnnotation(RangeAnnotation):
    """A range or line annotation on a bar-like chart that groups its rows.

    Bar charts draw one axis, so the range is between ``x0`` and ``x1``. On a
    chart with several groups, ``group`` says which group of rows it is drawn in.

    Examples:
        >>> note = RowRangeAnnotation(x0=10, x1=20, group="South")
        >>> note.serialize_model()["position"]
        {'x0': 10, 'x1': 20, 'group': 'South'}
    """

    position_keys: ClassVar[tuple[str, ...]] = ("group",)

    #: The group of rows the annotation is drawn in
    group: str | None = Field(
        default=None, description="The group of rows the annotation is drawn in"
    )

    def _position(self) -> JsonObject:
        """Give the ``position`` block: the range plus ``group`` when set.

        Returns:
            The position, without ``yAxis``.

        Examples:
            >>> RowRangeAnnotation(x0=1, x1=2, group="A")._position()
            {'x0': 1, 'x1': 2, 'group': 'A'}
        """
        position = super()._position()
        if self.group is not None:
            position["group"] = self.group
        return position


class XRangeAnnotation(RangeAnnotation):
    """A horizontal range annotation (shaded area between two x positions).

    Automatically sets type="x" and display="range".
    Requires both x0 and x1 to be provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        """Initialize with type="x" and display="range" automatically set."""
        data.setdefault("type", "x")
        data.setdefault("display", "range")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_x_positions_required(self) -> "XRangeAnnotation":
        """Validate that both x0 and x1 are provided.

        Returns:
            The validated model.

        Raises:
            ValueError: If the value is not valid.
        """
        if self.x0 is None or self.x1 is None:
            raise ValueError("XRangeAnnotation requires both x0 and x1 to be set")
        return self


class YRangeAnnotation(RangeAnnotation):
    """A vertical range annotation (shaded area between two y positions).

    Automatically sets type="y" and display="range".
    Requires both y0 and y1 to be provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        """Initialize with type="y" and display="range" automatically set."""
        data.setdefault("type", "y")
        data.setdefault("display", "range")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_y_positions_required(self) -> "YRangeAnnotation":
        """Validate that both y0 and y1 are provided.

        Returns:
            The validated model.

        Raises:
            ValueError: If the value is not valid.
        """
        if self.y0 is None or self.y1 is None:
            raise ValueError("YRangeAnnotation requires both y0 and y1 to be set")
        return self


class XLineAnnotation(RangeAnnotation):
    """A vertical line annotation at a specific x position.

    Automatically sets type="x" and display="line".
    Requires x0 to be provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        """Initialize with type="x" and display="line" automatically set."""
        data.setdefault("type", "x")
        data.setdefault("display", "line")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_x0_required(self) -> "XLineAnnotation":
        """Validate that x0 is provided.

        Returns:
            The validated model.

        Raises:
            ValueError: If the value is not valid.
        """
        if self.x0 is None:
            raise ValueError("XLineAnnotation requires x0 to be set")
        return self


class YLineAnnotation(RangeAnnotation):
    """A horizontal line annotation at a specific y position.

    Automatically sets type="y" and display="line".
    Requires y0 to be provided.
    """

    # **data stays Any: ty rejects **object when it is passed on to the parent's
    # typed fields, and a TypedDict would repeat every field of the parent.
    def __init__(self, **data: Any) -> None:
        """Initialize with type="y" and display="line" automatically set."""
        data.setdefault("type", "y")
        data.setdefault("display", "line")
        super().__init__(**data)

    @model_validator(mode="after")
    def validate_y0_required(self) -> "YLineAnnotation":
        """Validate that y0 is provided.

        Returns:
            The validated model.

        Raises:
            ValueError: If the value is not valid.
        """
        if self.y0 is None:
            raise ValueError("YLineAnnotation requires y0 to be set")
        return self
