"""Every gallery example matches its original, apart from differences with a reason."""

import copy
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


@pytest.mark.parametrize("labels", ["ranges", "custom"])
def test_words_in_the_color_key_only_count_when_shown(labels):
    key = {"labels": labels, "labelMin": "low", "title": "", "titleEnabled": True}
    gallery_differences._drop_unused_map_parts(
        {"visualize": {"legends": {"color": key}}}
    )

    assert ("labelMin" in key) == (labels == "custom")
    assert "titleEnabled" not in key
