"""Check every branch of the value label serializer against exact output."""

import pytest

from datawrapper.charts.serializers import ValueLabels


class TestSerialize:
    """Writing value label settings in each chart family's format."""

    def test_bar_on_uses_flat_fields(self) -> None:
        """Bar charts write flat fields and default to left alignment."""
        assert ValueLabels.serialize(True, "0.0a", chart_type="bar") == {
            "show-value-labels": True,
            "value-label-format": "0.0a",
            "value-label-alignment": "left",
        }

    def test_bar_text_mode_off_is_false(self) -> None:
        """A text mode of 'off' turns bar labels off; any other text turns them on."""
        off = ValueLabels.serialize("off", chart_type="bar", alignment="right")
        assert off == {
            "show-value-labels": False,
            "value-label-alignment": "right",
        }
        on = ValueLabels.serialize("always", "0", chart_type="bar")
        assert on["show-value-labels"] is True

    @pytest.mark.parametrize("chart_type", ["column", "multiple-column"])
    def test_column_off(self, chart_type: str) -> None:
        """Off writes a disabled nested object and no top-level extras."""
        assert ValueLabels.serialize("off", chart_type=chart_type) == {
            "valueLabels": {
                "show": "",
                "format": "",
                "enabled": False,
                "placement": "outside",
            }
        }

    def test_column_always_adds_top_level_fields(self) -> None:
        """Always writes the format and the always flag at the top level too."""
        assert ValueLabels.serialize(
            "always", "0.0a", placement="inside", chart_type="column"
        ) == {
            "valueLabels": {
                "show": "always",
                "format": "0.0a",
                "enabled": True,
                "placement": "inside",
            },
            "value-label-format": "0.0a",
            "value-labels-always": True,
        }

    def test_column_explicit_always_false_wins_over_show(self) -> None:
        """An explicit always=False leaves the always flag out."""
        result = ValueLabels.serialize(
            "always", "", always=False, chart_type="multiple-column"
        )
        assert "value-labels-always" not in result
        assert result["valueLabels"]["show"] == "always"
        assert "value-label-format" not in result

    def test_column_explicit_always_true_with_hover(self) -> None:
        """An explicit always=True is written even when show is 'hover'."""
        result = ValueLabels.serialize("hover", always=True, chart_type="column")
        assert result["value-labels-always"] is True
        assert result["valueLabels"]["show"] == "hover"

    @pytest.mark.parametrize("chart_type", ["line", "arrow", "stacked-bar"])
    def test_other_charts_write_only_format(self, chart_type: str) -> None:
        """Line-like charts write just the format, and nothing when it is empty."""
        assert ValueLabels.serialize(True, "0.0a", chart_type=chart_type) == {
            "value-label-format": "0.0a"
        }
        assert ValueLabels.serialize(True, "", chart_type=chart_type) == {}


class TestDeserialize:
    """Reading value label settings from each chart family's format."""

    def test_bar_reads_flat_fields(self) -> None:
        """Bar charts read each flat field that is present."""
        api = {
            "show-value-labels": False,
            "value-label-format": "0.0",
            "value-label-alignment": "right",
        }
        assert ValueLabels.deserialize(api, chart_type="bar") == {
            "show_value_labels": False,
            "value_labels_format": "0.0",
            "value_labels_alignment": "right",
        }

    def test_bar_with_nothing_returns_nothing(self) -> None:
        """Missing bar fields stay missing instead of being invented."""
        assert ValueLabels.deserialize({}, chart_type="bar") == {}

    def test_column_disabled_means_off_even_if_show_says_always(self) -> None:
        """The enabled switch overrides the show text."""
        api = {"valueLabels": {"show": "always", "enabled": False, "format": "0"}}
        result = ValueLabels.deserialize(api, chart_type="column")
        assert result == {
            "show_value_labels": "off",
            "value_labels_format": "0",
            "value_labels_placement": "outside",
        }

    @pytest.mark.parametrize(
        ("api_show", "expected"),
        [("always", "always"), ("hover", "hover"), ("", "off"), ("nonsense", "off")],
    )
    def test_column_show_text(self, api_show: str, expected: str) -> None:
        """Enabled labels follow the show text; unknown text means off."""
        api = {"valueLabels": {"show": api_show, "enabled": True, "placement": "below"}}
        result = ValueLabels.deserialize(api, chart_type="multiple-column")
        assert result["show_value_labels"] == expected
        assert result["value_labels_placement"] == "below"

    @pytest.mark.parametrize(
        ("always", "expected"), [(True, "always"), (False, "hover")]
    )
    def test_column_without_show_uses_always_flag(
        self, always: bool, expected: str
    ) -> None:
        """With no show text, the top-level always flag decides."""
        api = {"valueLabels": {"format": "0.0"}, "value-labels-always": always}
        result = ValueLabels.deserialize(api, chart_type="column")
        assert result["show_value_labels"] == expected
        assert result["value_labels_format"] == "0.0"

    def test_column_missing_object_uses_defaults(self) -> None:
        """No nested object at all gives hover, empty format, outside placement."""
        assert ValueLabels.deserialize({}, chart_type="column") == {
            "show_value_labels": "hover",
            "value_labels_format": "",
            "value_labels_placement": "outside",
        }

    def test_column_non_dict_object_uses_defaults(self) -> None:
        """A nested value that is not a dict is treated as missing."""
        api = {"valueLabels": "oops", "value-labels-always": True}
        assert ValueLabels.deserialize(api, chart_type="column") == {
            "show_value_labels": "always",
            "value_labels_format": "",
            "value_labels_placement": "outside",
        }

    def test_line_reads_either_format_key(self) -> None:
        """Line-like charts read value-label-format, or the older plural key."""
        assert ValueLabels.deserialize({"value-label-format": "0.0"}, "line") == {
            "value_labels_format": "0.0"
        }
        assert ValueLabels.deserialize({"value-labels-format": "0.00"}, "arrow") == {
            "value_labels_format": "0.00"
        }
        assert ValueLabels.deserialize({}, "stacked-bar") == {}

    def test_singular_key_wins_over_plural(self) -> None:
        """When both keys are present the singular one is used."""
        api = {"value-label-format": "a", "value-labels-format": "b"}
        assert ValueLabels.deserialize(api, "line") == {"value_labels_format": "a"}


@pytest.mark.parametrize("show", ["hover", "always", "off"])
@pytest.mark.parametrize("chart_type", ["column", "multiple-column"])
def test_column_modes_survive_write_then_read(show: str, chart_type: str) -> None:
    """Each column mode comes back the same after being written and read."""
    written = ValueLabels.serialize(
        show, "0.0a", placement="below", chart_type=chart_type
    )
    read = ValueLabels.deserialize(written, chart_type=chart_type)
    assert read == {
        "show_value_labels": show,
        "value_labels_format": "0.0a",
        "value_labels_placement": "below",
    }
