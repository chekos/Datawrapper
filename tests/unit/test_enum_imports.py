"""Test that all enums are properly exported at multiple levels."""


class TestEnumImportsTopLevel:
    """Test that enums can be imported from the top-level datawrapper package."""

    def test_import_from_top_level(self):
        """Test importing all enums from datawrapper."""
        from datawrapper import (
            ConnectorLineType,
            GridDisplay,
            LineInterpolation,
            ScatterShape,
            ValueLabelDisplay,
        )

        # Verify they are the real enums, not look-alikes
        assert GridDisplay.ON.value == "on"
        assert ValueLabelDisplay.ALWAYS.value == "always"
        assert ScatterShape.CIRCLE.value == "symbolCircle"
        assert LineInterpolation.LINEAR.value == "linear"
        assert ConnectorLineType.STRAIGHT.value == "straight"


class TestEnumImportsChartsLevel:
    """Test that enums can be imported from datawrapper.charts."""

    def test_import_from_charts_level(self):
        """Test importing all enums from datawrapper.charts."""
        from datawrapper.charts import (
            GridDisplay,
            RegressionMethod,
            ScatterSize,
            ValueLabelPlacement,
        )

        # Verify they are the real enums, not look-alikes
        assert GridDisplay.OFF.value == "off"
        assert ValueLabelPlacement.OUTSIDE.value == "outside"
        assert ScatterSize.FIXED.value == "fixed"
        assert RegressionMethod.LINEAR.value == "linear"


class TestEnumImportsEnumsLevel:
    """Test that enums can be imported from datawrapper.charts.enums."""

    def test_import_from_enums_level(self):
        """Test importing all enums from datawrapper.charts.enums."""
        from datawrapper.charts.enums import (
            ArrowHead,
            GridLabelAlign,
            GridLabelPosition,
            SymbolStyle,
        )

        # Verify they are the real enums, not look-alikes
        assert GridLabelPosition.AUTO.value == "auto"
        assert GridLabelAlign.LEFT.value == "left"
        assert SymbolStyle.FILL.value == "fill"
        assert ArrowHead.LINES.value == "lines"


class TestEnumValues:
    """Test that enum values are correct."""

    def test_enum_values(self):
        """Test that enum values serialize correctly."""
        from datawrapper.charts.enums import (
            GridDisplay,
            LineInterpolation,
            NumberFormat,
            ScatterShape,
            ScatterSize,
            ValueLabelAlignment,
        )

        # Test string enum values
        assert GridDisplay.ON.value == "on"
        assert GridDisplay.OFF.value == "off"
        assert LineInterpolation.LINEAR.value == "linear"
        assert LineInterpolation.MONOTONE.value == "monotone-x"
        assert ScatterShape.CIRCLE.value == "symbolCircle"
        assert ScatterShape.SQUARE.value == "symbolSquare"
        assert ScatterSize.FIXED.value == "fixed"
        assert ScatterSize.DYNAMIC.value == "dynamic"
        assert ValueLabelAlignment.LEFT.value == "left"
        assert ValueLabelAlignment.RIGHT.value == "right"
        assert NumberFormat.THOUSANDS_SEPARATOR.value == "0,0"
        assert NumberFormat.ONE_DECIMAL.value == "0.0"
