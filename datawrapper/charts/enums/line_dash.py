from enum import Enum


class LineDash(str, Enum):
    """Line dash pattern options for line charts.

    These values control the dash pattern of lines in charts.

    Attributes:
        SOLID: No dashes (default)
        SHORT_DASH: Short dashes (2.3,2 pattern)
        MEDIUM_DASH: Medium dashes (5,3 pattern)
        LONG_DASH: Long dashes (7.5,3 pattern)

    Examples:
        >>> from datawrapper.charts import Line
        >>> # Using enum (recommended - more readable)
        >>> line = Line(column="sales", dash=LineDash.MEDIUM_DASH)

        >>> # Using raw API values (also supported for backwards compatibility)
        >>> line = Line(column="sales", dash="style3")
    """

    SOLID = "style0"
    SHORT_DASH = "style1"
    MEDIUM_DASH = "style2"
    LONG_DASH = "style3"
