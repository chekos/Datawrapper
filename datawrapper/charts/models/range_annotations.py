"""Range and line annotation models for Datawrapper charts."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from datawrapper.charts.enums import StrokeType, StrokeWidth
from datawrapper.charts.models.settings import JsonObject


class RangeAnnotation(BaseModel):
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

    #: The unique ID for this annotation (preserved during deserialization, auto-generated during serialization)
    id: str | None = Field(
        default=None,
        description="The unique ID for this annotation (used as dict key, not included in serialized output)",
    )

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

    def serialize_model(self) -> JsonObject:
        """Serialize the model to a dictionary for the Datawrapper API.

        Note: The 'id' field is not included in the output as it's used as the dict key.
        Only includes position values that are not None.

        Returns:
            A dictionary in the format the Datawrapper API expects.
        """
        # Build position dict with only non-None values
        position: JsonObject = {}
        if self.x0 is not None:
            position["x0"] = self.x0
        if self.x1 is not None:
            position["x1"] = self.x1
        if self.y0 is not None:
            position["y0"] = self.y0
        if self.y1 is not None:
            position["y1"] = self.y1

        return {
            "type": self.type,
            "color": self.color,
            "display": self.display,
            "opacity": self.opacity,
            "position": position,
            "strokeType": self.stroke_type,
            "strokeWidth": self.stroke_width,
        }

    @classmethod
    def deserialize_model(
        cls, api_data: dict[str, JsonObject] | list[JsonObject] | None
    ) -> list[JsonObject]:
        """Deserialize annotations from API response format.

        Handles both dict format (UUID keys from API) and list format (from serialization).

        Args:
            api_data: Dictionary mapping UUID keys to annotation data, list of annotation dicts, or None

        Returns:
            List of annotation dicts with 'id' field preserved and position flattened to x0/x1/y0/y1
        """
        if not api_data:
            return []

        result: list[JsonObject] = []

        # Handle dict format (UUID keys from API)
        if isinstance(api_data, dict):
            for anno_id, anno_data in api_data.items():
                # Create a copy to avoid modifying the original
                anno_dict = {**anno_data, "id": anno_id}

                # Flatten position object to x0/x1/y0/y1 fields if present
                if "position" in anno_dict:
                    position = anno_dict.pop("position")
                    if isinstance(position, dict):
                        if "x0" in position:
                            anno_dict["x0"] = position["x0"]
                        if "x1" in position:
                            anno_dict["x1"] = position["x1"]
                        if "y0" in position:
                            anno_dict["y0"] = position["y0"]
                        if "y1" in position:
                            anno_dict["y1"] = position["y1"]

                result.append(anno_dict)

        # Handle list format (from serialization or other sources)
        elif isinstance(api_data, list):
            for anno_data in api_data:
                # Create a copy to avoid modifying the original
                anno_dict = {**anno_data}

                # Flatten position object to x0/x1/y0/y1 fields if present
                if "position" in anno_dict:
                    position = anno_dict.pop("position")
                    if isinstance(position, dict):
                        if "x0" in position:
                            anno_dict["x0"] = position["x0"]
                        if "x1" in position:
                            anno_dict["x1"] = position["x1"]
                        if "y0" in position:
                            anno_dict["y0"] = position["y0"]
                        if "y1" in position:
                            anno_dict["y1"] = position["y1"]

                result.append(anno_dict)

        return result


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
