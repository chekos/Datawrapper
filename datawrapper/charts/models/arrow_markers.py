"""Arrow markers of a locator map."""

from typing import ClassVar, Literal, Self

from pydantic import Field, field_validator, model_validator

from .kept_settings import (
    KeptSetting,
    read_amount,
    read_flag,
    read_one_of,
    read_text,
)
from .marker_base import (
    DetailedMarker,
    MarkerPart,
    Position,
    check_position,
    setting,
)
from .settings import JsonObject, SettingsReader

#: A thin line that can end in a head, or a band that shows a flow
ArrowType = Literal["line", "flow"]
#: The shape of an arrow's head
ArrowHead = Literal["lines", "triangle"]
#: The thickness of a line arrow, from thinnest to thickest
LineWeight = Literal["style0", "style1", "style2", "style3"]
#: The end of a flow arrow that is narrow
TaperDirection = Literal["head", "tail"]


class ArrowTaper(MarkerPart):
    """How a flow arrow narrows.

    Examples:
        >>> ArrowTaper(direction="tail", head_strength=1.5).to_json()
        {'direction': 'tail', 'headStrength': 1.5}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "direction": setting(read_one_of(TaperDirection), "direction"),
        "head_strength": setting(read_amount, "headStrength"),
        "tail_strength": setting(read_amount, "tailStrength"),
    }

    #: The end that narrows
    direction: TaperDirection | None = Field(
        default=None, description="The end of the arrow that narrows: head or tail"
    )
    #: How much the head is narrowed or widened
    head_strength: float | None = Field(
        default=None, description="How much the head is narrowed or widened"
    )
    #: How much the tail is narrowed or widened
    tail_strength: float | None = Field(
        default=None, description="How much the tail is narrowed or widened"
    )


class ArrowCurve(MarkerPart):
    """How an arrow bends.

    Examples:
        >>> ArrowCurve(angle=30, offset=0.3).to_json()
        {'angle': 30, 'offset': 0.3}
    """

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        "angle": setting(read_amount, "angle"),
        "offset": setting(read_amount, "offset"),
    }

    #: The direction of the bend, in degrees
    angle: float | None = Field(
        default=None, description="The direction of the bend, in degrees"
    )
    #: How far the arrow bends, as a share of its length
    offset: float | None = Field(
        default=None, description="How far the arrow bends, as a share of its length"
    )


class ArrowMarker(DetailedMarker):
    """An arrow from one place to another.

    ``tail`` and ``tip`` are each longitude then latitude. Only what you set is
    saved, so Datawrapper draws the rest with its defaults.

    Examples:
        >>> arrow = ArrowMarker(tail=(-73.99, 40.79), tip=(-73.95, 40.765))
        >>> arrow.to_json()["coordinates"]["tip"]
        [-73.95, 40.765]
    """

    KIND: ClassVar[str] = "arrow"

    _SETTINGS: ClassVar[dict[str, KeptSetting]] = {
        **DetailedMarker._SETTINGS,
        "color": setting(read_text, "color"),
        "opacity": setting(read_amount, "opacity"),
        "arrow_type": setting(read_one_of(ArrowType), "arrowType"),
        "head": setting(read_one_of(ArrowHead), "head"),
        "gradient": setting(read_flag, "gradient"),
        "bidirectional": setting(read_flag, "bidirectional"),
        "line_weight": setting(read_one_of(LineWeight), "lineWeight"),
        "flow_weight": setting(read_amount, "flowWeight"),
    }

    _PARTS: ClassVar[dict[str, tuple[type[MarkerPart], str]]] = {
        **DetailedMarker._PARTS,
        "taper": (ArrowTaper, "taper"),
        "curve": (ArrowCurve, "curve"),
    }

    #: Where the arrow starts
    tail: Position | None = Field(default=None, description="Where the arrow starts")
    #: Where the arrow points
    tip: Position | None = Field(default=None, description="Where the arrow points")
    #: The color of the arrow
    color: str | None = Field(default=None, description="The color of the arrow")
    #: How solid the arrow is, from 0 to 1
    opacity: float | None = Field(
        default=None, ge=0, le=1, description="How solid the arrow is, from 0 to 1"
    )
    #: A line or a flow
    arrow_type: ArrowType | None = Field(
        default=None, description="The kind of arrow: line (thin) or flow (wide)"
    )
    #: The shape of the head
    head: ArrowHead | None = Field(
        default=None,
        description="The shape of the arrow head: lines (open) or triangle (filled)",
    )
    #: Whether the color fades toward the tail
    gradient: bool | None = Field(
        default=None, description="Whether the color fades toward the tail"
    )
    #: Whether there is a head at both ends
    bidirectional: bool | None = Field(
        default=None, description="Whether there is a head at both ends"
    )
    #: The thickness of a line arrow
    line_weight: LineWeight | None = Field(
        default=None,
        description="The thickness of a line arrow: style0, style1, style2 or style3",
    )
    #: The thickness of a flow arrow in pixels
    flow_weight: float | None = Field(
        default=None, ge=0, description="The thickness of a flow arrow in pixels"
    )
    #: How a flow arrow narrows
    taper: ArrowTaper | None = Field(
        default=None, description="How a flow arrow narrows"
    )
    #: How the arrow bends
    curve: ArrowCurve | None = Field(default=None, description="How the arrow bends")

    def __setattr__(self, name: str, value: object) -> None:
        """Change a field, refusing to take an end away.

        Args:
            name: The field.
            value: Its new value.

        Returns:
            None.

        Raises:
            ValueError: If the value is not one the field takes, or it would
                leave the arrow without a tail or a tip.

        Examples:
            >>> arrow = ArrowMarker(tail=(0, 0), tip=(1, 1))
            >>> arrow.tip = (2, 2)
            >>> arrow.tip
            (2.0, 2.0)
        """
        if name in ("tail", "tip") and value is None and getattr(self, name):
            raise ValueError("An arrow needs both `tail` and `tip`.")
        super().__setattr__(name, value)

    @field_validator("tail", "tip")
    @classmethod
    def _check_end(cls, place: Position | None) -> Position | None:
        """Check one end of the arrow.

        Args:
            place: Longitude and latitude.

        Returns:
            The place.

        Raises:
            ValueError: If it is out of range.

        Examples:
            >>> ArrowMarker._check_end((1, 2))
            (1, 2)
        """
        return None if place is None else check_position(place)

    @model_validator(mode="after")
    def _require_both_ends(self) -> Self:
        """Require a tail and a tip of a new arrow.

        Returns:
            The arrow.

        Raises:
            ValueError: If one is missing.

        Examples:
            >>> ArrowMarker(tail=(0, 0), tip=(1, 1)).tip
            (1.0, 1.0)
        """
        if self._saved is None and (self.tail is None or self.tip is None):
            raise ValueError("An arrow needs both `tail` and `tip`.")
        return self

    @classmethod
    def _read_values(cls, data: JsonObject) -> dict[str, object]:
        """Read the value of each field.

        Args:
            data: The saved marker.

        Returns:
            Field name to value.

        Examples:
            >>> ArrowMarker._read_values({"coordinates": {"tip": [1, 2]}})["tip"]
            (1, 2)
        """
        values = super()._read_values(data)
        ends = SettingsReader(data).section("coordinates")
        values["tail"] = _read_end(ends.get("tail"))
        values["tip"] = _read_end(ends.get("tip"))
        return values

    def _finish(self, out: JsonObject) -> None:
        """Write the ends, when they are new or have moved.

        Args:
            out: The marker about to be saved. It is changed in place.

        Returns:
            None.

        Examples:
            >>> out: JsonObject = {}
            >>> ArrowMarker(tail=(0, 0), tip=(1, 1))._finish(out)
            >>> sorted(out["coordinates"])
            ['tail', 'tip']
        """
        super()._finish(out)
        saved = out.get("coordinates")
        ends = dict(saved) if isinstance(saved, dict) else {}
        for name, place in (("tail", self.tail), ("tip", self.tip)):
            if place is not None and _read_end(ends.get(name)) != place:
                ends[name] = list(place)
        if ends:
            out["coordinates"] = ends

    def positions(self) -> list[Position]:
        """Give the two ends.

        Returns:
            Longitude and latitude pairs.

        Examples:
            >>> ArrowMarker(tail=(0, 0), tip=(1, 1)).positions()
            [(0.0, 0.0), (1.0, 1.0)]
        """
        return [place for place in (self.tail, self.tip) if place is not None]


def _read_end(value: object) -> Position | None:
    """Read one saved end of an arrow.

    Args:
        value: What the marker holds.

    Returns:
        Longitude and latitude, or ``None``.

    Examples:
        >>> _read_end([1, 2])
        (1, 2)
    """
    if not isinstance(value, list) or len(value) < 2:
        return None
    reader = SettingsReader({"x": value[0], "y": value[1]})
    longitude, latitude = read_amount(reader, "x"), read_amount(reader, "y")
    if longitude is None or latitude is None:
        return None
    return (longitude, latitude)


__all__ = [
    "ArrowCurve",
    "ArrowHead",
    "ArrowMarker",
    "ArrowTaper",
    "ArrowType",
    "LineWeight",
    "TaperDirection",
]
