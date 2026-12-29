"""Text alignment enums for annotations."""

from enum import Enum


class TextAlign(str, Enum):
    """Text alignment positions for annotations.

    The name says which corner or edge of the text sits on the note's point.

    Attributes:
        TOP_LEFT: The text sits below the point, to its right
        TOP_CENTER: The text sits below the point, centered
        TOP_RIGHT: The text sits below the point, to its left
        MIDDLE_LEFT: The text starts at the point and runs right
        MIDDLE_CENTER: The text is centered on the point
        MIDDLE_RIGHT: The text ends at the point
        BOTTOM_LEFT: The text sits above the point, to its right
        BOTTOM_CENTER: The text sits above the point, centered
        BOTTOM_RIGHT: The text sits above the point, to its left

    Examples:
        >>> from datawrapper.charts import TextAnnotation, TextAlign
        >>> anno = TextAnnotation(
        ...     text="Top left corner", x=10, y=20, align=TextAlign.TOP_LEFT
        ... )
        >>> anno.align
        <TextAlign.TOP_LEFT: 'tl'>

        >>> # Using raw string (backwards compatible)
        >>> anno = TextAnnotation(text="Center", x=50, y=50, align="mc")
        >>> anno.align
        'mc'
    """

    TOP_LEFT = "tl"
    TOP_CENTER = "tc"
    TOP_RIGHT = "tr"
    MIDDLE_LEFT = "ml"
    MIDDLE_CENTER = "mc"
    MIDDLE_RIGHT = "mr"
    BOTTOM_LEFT = "bl"
    BOTTOM_CENTER = "bc"
    BOTTOM_RIGHT = "br"
