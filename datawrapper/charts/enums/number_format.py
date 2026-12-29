from enum import Enum


class NumberFormat(str, Enum):
    """Number format options for displaying values in charts.

    These values control how numbers are formatted in chart displays, following
    the Datawrapper number format patterns. Custom formats not in this enum can
    be provided as raw strings.

    Format Pattern Guide:
    - 0 = Required digit (shows 0 if no digit)
    - [0] = Optional digit (hidden if 0)
    - , = Thousands separator
    - . = Decimal point
    - % = Percentage sign
    - a = Abbreviated, such as K or M
    - o = Ordinal suffix (st, nd, rd, th)
    - + = Show plus sign for positive values
    - () = Show negative values in parentheses
    - | = Absolute value (remove minus sign)
    - $ = Currency symbol (locale-dependent)
    - e+0 = Scientific notation

    Attributes:
        AUTO: Datawrapper picks the format, such as 500K or 1M. For the axes and labels
            of lines, columns and scatter plots. On a bar chart it prints stray letters,
            so leave the format empty there
        THOUSANDS_WITH_OPTIONAL_DECIMALS: 1234567.891 becomes 1,234,567.89, 7 becomes 7
        INTEGER: 1234567.891 becomes 1234568
        ONE_DECIMAL: 1234567.891 becomes 1234567.9, 7 becomes 7.0
        TWO_DECIMALS: 1234567.891 becomes 1234567.89, 7 becomes 7.00
        THREE_DECIMALS: 1234567.891 becomes 1234567.891, 7 becomes 7.000
        UP_TO_ONE_DECIMAL: 1234567.891 becomes 1234567.9, 7 becomes 7
        UP_TO_TWO_DECIMALS: 1234567.891 becomes 1234567.89, 7 becomes 7
        PERCENT_INTEGER: 66 becomes 66%. Percent formats do not multiply, so 0.356
            becomes 0%
        PERCENT_ONE_DECIMAL: 66 becomes 66.0%, 0.356 becomes 0.4%
        PERCENT_TWO_DECIMALS: 66 becomes 66.00%, 0.356 becomes 0.36%
        PERCENT_UP_TO_ONE_DECIMAL: 66 becomes 66%, 0.356 becomes 0.4%
        PERCENT_UP_TO_TWO_DECIMALS: 66 becomes 66%, 0.356 becomes 0.36%
        THOUSANDS_SEPARATOR: 1234567.891 becomes 1,234,568
        ORDINAL: 7 becomes 7th, 21 becomes 21st
        ABBREVIATED: 1234567.891 becomes 1M
        ABBREVIATED_ONE_DECIMAL: 1234567.891 becomes 1.2M, 7 becomes 7
        ABBREVIATED_TWO_DECIMALS: 1234567.891 becomes 1.23M, 7 becomes 7
        ABBREVIATED_THREE_DECIMALS: 1234567.891 becomes 1.235 M, 7 becomes 7
        PLUS_SIGN: 7 becomes +7, -5.25 becomes -5
        PLUS_SIGN_PERCENT: 7 becomes +7%, -5.25 becomes -5%
        CURRENCY_ABBREVIATED_WITH_PLUS: 1234567.891 becomes +$1.23M, -5.25 becomes
            -$5.25
        CURRENCY_ABBREVIATED: 1234567.891 becomes $1.23M, 7 becomes $7
        CURRENCY_OPTIONAL_DECIMALS: 1234567.891 becomes $1234567.89, 7 becomes $7
        ZERO_PADDED: 7 becomes 0007, 21 becomes 0021
        PARENTHESES_FOR_NEGATIVES: -1234.5 becomes (1,234.50), 7 becomes 7.00
        LEADING_DECIMAL: 0.356 becomes .356. For numbers below 1 only, because whole
            digits are dropped
        SCIENTIFIC_NOTATION: 1234567.891 becomes +1e6
        SCIENTIFIC_NOTATION_DECIMALS: 1234567.891 becomes +1.23e6
        ABSOLUTE_VALUE: -5.25 becomes 5.3, 7 becomes 7.0

    Examples:
        >>> from datawrapper.charts import LineChart
        >>> chart = LineChart(title="Example")

        >>> # Using enum (recommended - more readable)
        >>> chart.y_grid_format = NumberFormat.THOUSANDS_SEPARATOR
        >>> chart.value_labels_format = NumberFormat.PERCENT_TWO_DECIMALS

        >>> # Advanced formats for percent changes
        >>> chart.value_labels_format = (
        ...     NumberFormat.PLUS_SIGN_PERCENT
        ... )  # Shows "+7%" or "-7%"

        >>> # Currency with abbreviation
        >>> chart.y_grid_format = NumberFormat.CURRENCY_ABBREVIATED  # Shows "$1.3M"

        >>> # Using raw format strings (also supported for custom formats)
        >>> chart.y_grid_format = "0,0.00"
        >>> chart.value_labels_format = "$0.[00]a"

    Note:
        The $ currency symbol is locale-dependent. For example, it becomes £ for
        en-UK locale or € for de-DE locale. Use custom prepend/append in
        ColumnFormat for specific currency symbols.

    See: https://academy.datawrapper.de/article/207-custom-number-formats-that-you-can-display-in-datawrapper
    """

    # Basic formats
    AUTO = "auto"
    THOUSANDS_WITH_OPTIONAL_DECIMALS = "0,0.[00]"
    INTEGER = "0"
    ONE_DECIMAL = "0.0"
    TWO_DECIMALS = "0.00"
    THREE_DECIMALS = "0.000"
    UP_TO_ONE_DECIMAL = "0.[0]"
    UP_TO_TWO_DECIMALS = "0.[00]"

    # Percentage formats
    PERCENT_INTEGER = "0%"
    PERCENT_ONE_DECIMAL = "0.0%"
    PERCENT_TWO_DECIMALS = "0.00%"
    PERCENT_UP_TO_ONE_DECIMAL = "0.[0]%"
    PERCENT_UP_TO_TWO_DECIMALS = "0.[00]%"

    # Thousands separator and special formats
    THOUSANDS_SEPARATOR = "0,0"
    ORDINAL = "0o"

    # Abbreviated formats
    ABBREVIATED = "0a"
    ABBREVIATED_ONE_DECIMAL = "0.[0]a"
    ABBREVIATED_TWO_DECIMALS = "0.[00]a"
    ABBREVIATED_THREE_DECIMALS = "0.[000] a"

    # Sign display formats
    PLUS_SIGN = "+0"
    PLUS_SIGN_PERCENT = "+0%"

    # Currency formats (locale-dependent $ symbol)
    CURRENCY_ABBREVIATED_WITH_PLUS = "+$0.[00]a"
    CURRENCY_ABBREVIATED = "$0.[00]a"
    CURRENCY_OPTIONAL_DECIMALS = "$0.[00]"

    # Special formatting
    ZERO_PADDED = "0000"
    PARENTHESES_FOR_NEGATIVES = "(0,0.00)"
    LEADING_DECIMAL = ".000"

    # Scientific notation
    SCIENTIFIC_NOTATION = "0,0e+0"
    SCIENTIFIC_NOTATION_DECIMALS = "0.[00]e+0"

    # Absolute value
    ABSOLUTE_VALUE = "|0.0|"
