from enum import Enum


class NumberDivisor(str, Enum):
    """Number divisor options for formatting numbers in charts.

    These values control how numbers are scaled in chart displays:
    - Positive values divide the number (e.g., 3 = divide by 1000)
    - Negative values multiply the number (e.g., -2 = multiply by 100)
    - "0" or 0 means no change
    - "auto" lets Datawrapper auto-detect the best divisor

    Attributes:
        NO_CHANGE: Leaves the number as it is
        AUTO_DETECT: Datawrapper picks the divisor
        DIVIDE_BY_THOUSAND: 5000 becomes 5
        DIVIDE_BY_MILLION: 5000000 becomes 5
        DIVIDE_BY_BILLION: 5000000000 becomes 5
        MULTIPLY_BY_HUNDRED: 0.35 becomes 35
        MULTIPLY_BY_THOUSAND: 5 becomes 5000
        MULTIPLY_BY_MILLION: 5 becomes 5000000
        MULTIPLY_BY_BILLION: 5 becomes 5000000000
        MULTIPLY_BY_TRILLION: 5 becomes 5000000000000

    Examples:
        >>> from datawrapper.charts import ColumnFormat
        >>> # Using enum (recommended - more readable)
        >>> fmt = ColumnFormat(
        ...     column="sales", number_divisor=NumberDivisor.DIVIDE_BY_MILLION
        ... )

        >>> # Using raw API values (also supported)
        >>> fmt = ColumnFormat(column="sales", number_divisor=6)
        >>> fmt = ColumnFormat(column="sales", number_divisor="auto")
    """

    NO_CHANGE = "0"
    AUTO_DETECT = "auto"
    DIVIDE_BY_THOUSAND = "3"
    DIVIDE_BY_MILLION = "6"
    DIVIDE_BY_BILLION = "9"
    MULTIPLY_BY_HUNDRED = "-2"
    MULTIPLY_BY_THOUSAND = "-3"
    MULTIPLY_BY_MILLION = "-6"
    MULTIPLY_BY_BILLION = "-9"
    MULTIPLY_BY_TRILLION = "-12"
