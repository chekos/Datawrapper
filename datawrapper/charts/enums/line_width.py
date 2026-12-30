from enum import Enum


class LineWidth(str, Enum):
    """Line width options for line charts.

    These values control the stroke width of lines in charts.

    ⚠️ IMPORTANT: The style numbers DO NOT increase with thickness!

    Attributes:
        THINNEST: 1px stroke width - thinnest line
        THIN: 2px stroke width - what Datawrapper draws when a line has no width
        MEDIUM: 3px stroke width - the default of ``Line``
        THICK: 4px stroke width - thickest line
        INVISIBLE: Hidden line

    Examples:
        >>> from datawrapper.charts import Line
        >>> # Using enum (recommended - avoids confusion)
        >>> line = Line(column="sales", width=LineWidth.THICK)  # ✓ Clearly 4px
        >>> line = Line(column="sales", width=LineWidth.THINNEST)  # ✓ Clearly 1px

        >>> # Using raw API values (works but confusing)
        >>> line = Line(column="sales", width="style2")  # 4px (thick, not thin!)
        >>> line = Line(column="sales", width="style3")  # 1px (thinnest, not thickest!)
    """

    THINNEST = "style3"  # 1px - ⚠️ Highest number, thinnest line!
    THIN = "style0"  # 2px
    MEDIUM = "style1"  # 3px, the default of Line
    THICK = "style2"  # 4px - ⚠️ Not style3!
    INVISIBLE = "invisible"
