"""Enum for line interpolation methods in charts."""

from enum import Enum


class LineInterpolation(str, Enum):
    """Interpolation methods for drawing lines in charts.

    Controls how lines are drawn between data points.

    Attributes:
        LINEAR: Straight lines between points
        STEP: Steps that change halfway between two points
        STEP_AFTER: Steps that hold each value until the next point, then change
        STEP_BEFORE: Steps that change to the next value right away
        CARDINAL: A smooth curve that can swing past the highest and lowest points
        MONOTONE: A smooth curve that never swings past the points
        MONOTONE_X: The same as MONOTONE
        CURVED: The same as MONOTONE
        NATURAL: A smooth curve that can swing past the highest and lowest points

    Examples:
        >>> from datawrapper.charts import LineChart, LineInterpolation
        >>> chart = LineChart(
        ...     title="Temperature", interpolation=LineInterpolation.MONOTONE
        ... )
    """

    LINEAR = "linear"
    STEP = "step"
    STEP_AFTER = "step-after"
    STEP_BEFORE = "step-before"
    CARDINAL = "cardinal"
    MONOTONE = "monotone-x"
    MONOTONE_X = "monotone-x"
    CURVED = "monotone-x"  # Alias for MONOTONE_X
    NATURAL = "natural"
