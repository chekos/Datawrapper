"""Every gallery example matches its original, apart from differences with a reason."""

import copy
import json
import sys
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "scripts"))

import gallery  # noqa: E402
import gallery_differences  # noqa: E402
from gallery_markers import marker_differences  # noqa: E402

EXAMPLES = {example.key: example for example in gallery.find_examples()}
ACCEPTED = gallery_differences.load_accepted()


@cache
def differences(key):
    """Compare an example with its original once for all the tests that need it."""
    chart = gallery.run_example(EXAMPLES[key])
    return gallery_differences.ExampleDifferences(key, chart)


@cache
def found(key):
    """List an example's differences once for all the tests that need them."""
    return differences(key).find()


class TestExamples:
    @pytest.mark.parametrize("key", EXAMPLES)
    def test_every_difference_has_a_reason(self, key):
        unexplained, _ = differences(key).explain(ACCEPTED)

        assert unexplained == {}, (
            f"{key} differs from its original (original, example). Fix the example, "
            "or give the reason in docs/gallery/differences.toml. See the notes at "
            "the top of that file."
        )

    def test_reasons_are_only_given_for_examples(self):
        named = set(ACCEPTED) - {gallery_differences.EVERY_EXAMPLE}

        assert named <= set(EXAMPLES)

    @pytest.mark.parametrize("heading", ACCEPTED)
    def test_every_reason_is_still_needed(self, heading):
        keys = EXAMPLES if heading == gallery_differences.EVERY_EXAMPLE else [heading]
        settings = [setting for key in keys for setting in found(key)]
        unused = [
            pattern
            for pattern in ACCEPTED[heading]
            if not any(gallery_differences.matches(s, pattern) for s in settings)
        ]

        assert unused == [], f"Delete these lines under {heading}"

    def test_reasons_are_sentences(self):
        reasons = [why for lines in ACCEPTED.values() for why in lines.values()]

        assert [why for why in reasons if len(why) < 8 or not why.endswith(".")] == []


class TestFind:
    """Break a good example and check that each mistake is noticed."""

    KEY = "area/migration"

    def compare(self, change):
        chart = copy.deepcopy(gallery.run_example(EXAMPLES[self.KEY]))
        change(chart)
        return gallery_differences.ExampleDifferences(self.KEY, chart).find()

    def test_the_example_itself_has_none(self):
        assert self.compare(lambda chart: None) == {}

    def test_notices_a_wrong_setting(self):
        title = gallery.run_example(EXAMPLES[self.KEY]).title

        def change(chart):
            chart.title = "Something else"

        assert self.compare(change) == {"title": (title, "Something else")}

    def test_notices_a_missing_note(self):
        def change(chart):
            chart.text_annotations = chart.text_annotations[:-1]

        assert any("text-annotations[5].text" in key for key in self.compare(change))

    def test_does_not_mind_the_order_of_notes(self):
        def change(chart):
            chart.text_annotations = chart.text_annotations[::-1]

        assert self.compare(change) == {}

    def test_notices_changed_data(self):
        def change(chart):
            chart.data = chart.data.copy()
            chart.data.iloc[2, 1] = 123

        ((cell, (_, now)),) = self.compare(change).items()

        # The chart swaps rows and columns, so the third row is the third column.
        assert (cell, now) == ("cell[1][3]", "123")

    def test_notices_missing_rows(self):
        def change(chart):
            chart.data = chart.data.head(3)

        assert self.compare(change)["data"][1].endswith(" rows of 4")


class TestLocatorMaps:
    """Break a good locator map and check that each mistake is noticed."""

    KEY = "locator/leaving-africa"

    def compare(self, change):
        chart = copy.deepcopy(gallery.run_example(EXAMPLES[self.KEY]))
        change(chart)
        return gallery_differences.ExampleDifferences(self.KEY, chart).find()

    def test_the_example_itself_has_none(self):
        assert self.compare(lambda chart: None) == {}

    def test_does_not_mind_the_order_of_markers(self):
        def change(chart):
            chart.markers = chart.markers[::-1]

        assert self.compare(change) == {}

    def test_notices_a_missing_marker(self):
        def change(chart):
            chart.markers = chart.markers[1:]

        assert self.compare(change) == {"markers": ("10 markers", "9 markers")}

    @pytest.mark.parametrize(
        ("setting", "value", "name"),
        [("title", "Europe", "title"), ("longitude", 12.0, "coordinates")],
    )
    def test_notices_a_wrong_marker(self, setting, value, name):
        def change(chart):
            setattr(chart.markers[0], setting, value)

        ((found, _),) = self.compare(change).items()

        assert found.endswith(f".{name}")

    def test_tells_a_blank_icon_from_none_at_all(self):
        """A blank icon still pushes the label aside."""
        blank = {"type": "point", "scale": 1.2, "icon": {"id": "none"}}
        off = blank | {"icon": {"enabled": False}}
        files = [json.dumps({"markers": [marker]}) for marker in (blank, off)]

        assert marker_differences(*files).keys() == {
            "markers[0].icon.enabled",
            "markers[0].icon.id",
            "markers[0].scale",
        }

    def test_notices_a_wrong_map_setting(self):
        def change(chart):
            chart.projection = "mercator"

        assert self.compare(change) == {"visualize.projection": ("globe", None)}

    def test_notices_an_inset_with_no_shape(self, monkeypatch):
        """Datawrapper leaves out the inset, so the map looks different."""
        monkeypatch.setattr(self.__class__, "KEY", "locator/camp-fire")

        def change(chart):
            chart.inset.outline = None

        with pytest.warns(UserWarning, match="was not given its shape"):
            found = self.compare(change)

        assert found == {"visualize.miniMap.outline": ("a shape", None)}

    def test_a_changed_marker_changes_the_fingerprint(self):
        chart = copy.deepcopy(gallery.run_example(EXAMPLES[self.KEY]))
        before = gallery.fingerprint(chart)
        chart.markers[0].title = "Europe"

        assert gallery.fingerprint(chart) != before


def test_notices_a_wrong_label_where_the_original_repeats_the_name():
    key = "scatter/life-expectancy"
    setting = "visualize.color-category.categoryLabels.China"
    chart = copy.deepcopy(gallery.run_example(EXAMPLES[key]))
    chart.category_labels = {"China": "Wrong country"}
    found = gallery_differences.ExampleDifferences(key, chart).find()
    assert found[setting] == ("China", "Wrong country")

    for fine in ({}, {"China": "China"}):
        chart.category_labels = fine
        found = gallery_differences.ExampleDifferences(key, chart).find()
        assert setting not in found


class TestSame:
    @pytest.mark.parametrize(
        ("one", "other"),
        [
            (None, ""),
            (["", ""], None),
            (1329923.3141, 1330000.0),
            ("1994/08/01 20:41", "1994/08/01"),
            ("Over &gt;25&nbsp;years<br>", "Over >25 years"),
            ([1.0, 2.0], [1.0, 2.001]),
            ("0.0", "0"),
            ("  27.40", "27.4"),
            ("Total <br> <br />", "Total"),
            ("One <b>two</b> three", "One<b>two</b>three"),
        ],
    )
    def test_values_that_mean_the_same(self, one, other):
        assert gallery_differences._same(one, other)

    @pytest.mark.parametrize(
        ("one", "other"),
        [
            (None, False),
            (0.0, None),
            (1.0, 2.0),
            ("1994/08/01 20:41", "1994/08/02"),
            ("'0.000'", ""),
            ([1.0], [1.0, 2.0]),
        ],
    )
    def test_values_that_do_not(self, one, other):
        assert not gallery_differences._same(one, other)


def test_formats_of_zeros_are_not_the_number_zero():
    kept = gallery_differences._keep_formats_as_text({"value-label-format": "0.000"})

    assert kept == {"value-label-format": "'0.000'"}


@pytest.mark.parametrize(("value", "shown"), [("New", "New"), ("", 5)])
def test_an_emptied_edit_brings_back_the_uploaded_cell(value, shown):
    chart = gallery.run_example(EXAMPLES["pie/land-use-germany"])
    chart.data = chart.data.head(1).assign(**{chart.data.columns[1]: 5})
    settings = {"data": {"changes": [{"row": 1, "column": 1, "value": value}]}}

    assert gallery_differences._table(chart, settings)[1][1] == shown


@pytest.mark.parametrize("empty", [None, float("nan"), pd.NA, pd.NaT])
def test_every_kind_of_empty_cell_is_the_same(empty):
    assert gallery_differences._table_differences([["A"], [empty]], [["A"], [""]]) == {}


@pytest.mark.parametrize(
    ("setting", "was", "now", "expected"),
    [
        ("visualize.columns.Year.sortable", True, None, True),
        ("visualize.columns.Year.sortable", None, True, True),
        ("visualize.columns.Year.sortable", False, None, False),
        ("visualize.columns.Year.sortable", True, False, False),
        ("visualize.columns.Year.alignment", "right", None, False),
        ("visualize.header.style.bold", False, None, False),
        ("visualize.legends.color.reverse", True, None, False),
    ],
)
def test_leaving_out_what_datawrapper_starts_with_is_fine(setting, was, now, expected):
    assert gallery_differences._is_starting_value(setting, was, now) is expected


def test_a_star_also_matches_a_line_break():
    setting = "visualize.panels.Social security\n(pensioners).showOnMobile"

    assert gallery_differences.matches(setting, "visualize.panels.Social security*")


def table_columns(**columns):
    """Give what is left of a table's column settings, for data with a column A."""
    chart = SimpleNamespace(data=pd.DataFrame({"A": [1]}))
    settings = {"visualize": {"columns": columns}}
    gallery_differences._drop_unused_table_parts(settings, chart)
    return settings["visualize"]["columns"]


def test_column_settings_that_do_nothing_are_not_compared():
    loose = {"fixedWidth": False, "width": 0.2, "borderLeft": "none", "minWidth": 30}

    assert table_columns(A=loose, Gone={"sortable": False}) == {"A": {}}


def test_column_settings_that_do_something_are_compared():
    fixed = {"fixedWidth": True, "width": 0.2, "borderLeft": "1px"}
    fixed["borderLeftColor"] = "#333333"

    assert table_columns(A=dict(fixed)) == {"A": fixed}


@pytest.mark.parametrize(
    ("scale", "kept"),
    [
        ({"mode": "continuous", "stops": "custom", "interpolation": "natural-9"}, 2),
        ({"mode": "discrete", "stops": "custom", "interpolation": "natural-9"}, 2),
    ],
)
def test_only_the_color_steps_or_the_smooth_scale_are_compared(scale, kept):
    settings = {"visualize": {"colorscale": scale}}
    gallery_differences._drop_unused_map_parts(settings)

    assert len(scale) == kept
    assert ("stops" in scale) == (scale["mode"] == "discrete")


def left_of_map(axes=None, **visualize):
    """Give what is left of a map's settings once unused parts are taken out."""
    settings = {"axes": axes or {}, "visualize": {"basemap": "world", **visualize}}
    gallery_differences._drop_switched_off_map_parts(settings)
    del settings["visualize"]["basemap"]
    return settings["visualize"]


@pytest.mark.parametrize(
    "feature", ["clustering", "clusterTooltip", "miniMap", "search", "symbol-stroke"]
)
def test_details_of_a_map_feature_only_count_when_it_is_on(feature):
    on = {"enabled": True, "size": 120}

    assert left_of_map(**{feature: dict(on)}) == {feature: on}
    assert left_of_map(**{feature: on | {"enabled": False}}) == {
        feature: {"enabled": False}
    }


def test_settings_for_other_kinds_of_symbols_are_not_compared():
    symbols = {"symbol-shape": "arrow", "arrow-size": 5, "fixed-size": 10}

    assert left_of_map(**symbols) == symbols
    assert left_of_map({"area": "People"}, **symbols | {"symbol-shape": "circle"}) == {
        "symbol-shape": "circle"
    }


def test_charts_without_a_base_map_keep_their_settings():
    settings = {"visualize": {"arrow-key": True, "fixed-size": 10}, "axes": {}}
    gallery_differences._drop_switched_off_map_parts(settings)

    assert settings["visualize"] == {"arrow-key": True, "fixed-size": 10}


@pytest.mark.parametrize("labels", ["ranges", "custom"])
def test_words_in_the_color_key_only_count_when_shown(labels):
    key = {"labels": labels, "labelMin": "low", "title": "", "titleEnabled": True}
    gallery_differences._drop_unused_map_parts(
        {"visualize": {"legends": {"color": key}}}
    )

    assert ("labelMin" in key) == (labels == "custom")
    assert "titleEnabled" not in key


def test_stripes_only_count_when_a_map_has_them():
    stripes = {"enabled": True, "opacity": 50}
    legends = {"pattern": {"title": "Conditions"}}

    assert left_of_map(patterns=dict(stripes), legends=dict(legends)) == {
        "patterns": stripes,
        "legends": legends,
    }
    assert left_of_map(
        patterns=stripes | {"enabled": False}, legends=dict(legends)
    ) == {"legends": {}}


@pytest.mark.parametrize(
    ("labels", "scale"), [("custom", {"mode": "continuous"}), ("ranges", {})]
)
def test_saying_a_scale_is_smooth_only_matters_to_a_key_with_its_own_words(
    labels, scale
):
    settings = {
        "visualize": {
            "colorscale": {"mode": "continuous"},
            "legends": {"color": {"labels": labels}},
        }
    }
    gallery_differences._drop_unused_map_parts(settings)

    assert settings["visualize"]["colorscale"] == scale
