"""Offline tests for scripts/check_schema_drift.py (a tiny made-up schema, no network)."""

import json
import sys
from pathlib import Path
from typing import ClassVar

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

import check_schema_drift as drift

from datawrapper.charts.bar import BarChart
from datawrapper.charts.choropleth import ChoroplethMap
from datawrapper.charts.column import ColumnChart
from datawrapper.charts.table import TableChart


def schema_with(**settings: dict) -> dict:
    """A one-type schema whose ``visualize`` section holds the given settings."""
    return {"properties": {"visualize": {"properties": settings}}}


class TestProbeValue:
    def test_enum_picks_a_value_other_than_the_default(self):
        spec = {"enum": ["auto", "on", "off"], "default": "auto"}
        assert drift.probe_value(spec) == (True, "on")

    def test_boolean_flips_the_default(self):
        assert drift.probe_value({"type": "boolean", "default": True}) == (True, False)

    def test_fraction_stays_between_zero_and_one(self):
        assert drift.probe_value({"type": "number", "default": 0.5}) == (True, 0.25)

    def test_opacity_like_default_of_one_is_probed_with_zero(self):
        # The classes refuse an opacity above 1, though the schema sets no maximum.
        assert drift.probe_value({"type": "number", "default": 1}) == (True, 0)

    def test_opacity_like_probe_respects_a_minimum(self):
        spec = {"type": "number", "default": 1, "minimum": 1}
        assert drift.probe_value(spec) == (True, 2)

    def test_integer_stays_an_integer_and_respects_the_maximum(self):
        spec = {"type": "integer", "default": 10, "maximum": 10}
        assert drift.probe_value(spec) == (True, 9)

    def test_uri_string_gets_a_web_address(self):
        spec = {"type": "string", "format": "uri"}
        assert drift.probe_value(spec) == (True, "https://example.com/probe")

    def test_a_list_gets_one_item_built_from_its_item_schema(self):
        spec = {"type": "array", "items": {"type": "boolean", "default": False}}
        assert drift.probe_value(spec) == (True, [True])

    def test_a_pair_gets_one_value_for_each_position(self):
        spec = {
            "type": "array",
            "items": [{"type": "number"}, {"type": "string"}],
            "minItems": 2,
        }
        assert drift.probe_value(spec) == (True, [1, "probe-value"])

    def test_an_object_gets_every_field_it_lists(self):
        spec = {
            "type": "object",
            "properties": {
                "on": {"type": "boolean", "default": True},
                "mode": {"enum": ["a", "b"], "default": "a"},
            },
        }
        assert drift.probe_value(spec) == (True, {"on": False, "mode": "b"})

    def test_a_map_gets_one_entry_built_from_its_value_schema(self):
        spec = {"type": "object", "additionalProperties": {"type": "number"}}
        assert drift.probe_value(spec) == (True, {"probe-key": 1})

    def test_a_free_form_object_gets_one_made_up_entry(self):
        assert drift.probe_value({"type": "object"}) == (
            True,
            {"probe-key": "probe-value"},
        )

    def test_any_of_skips_null_and_uses_the_first_real_option(self):
        spec = {"anyOf": [{"type": "null"}, {"type": "string"}]}
        assert drift.probe_value(spec) == (True, "probe-value")

    def test_an_object_with_no_buildable_field_cannot_be_probed(self):
        spec = {
            "type": "object",
            "properties": {"mode": {"enum": ["a"], "default": "a"}},
        }
        assert drift.probe_value(spec) == (False, None)

    def test_an_enum_with_only_the_default_cannot_be_probed(self):
        assert drift.probe_value({"enum": ["a"], "default": "a"}) == (False, None)


class TestLeafDifferences:
    def test_every_field_is_compared_inside_lists_and_objects(self):
        sent = {"a": 1, "b": [{"c": "x", "d": "y"}]}
        got = {"a": 1, "b": [{"c": "x", "d": "z"}]}
        assert drift.leaf_differences(sent, got) == [
            ("a", "kept", 1, 1),
            ("b[0].c", "kept", "x", "x"),
            ("b[0].d", "changed", "y", "z"),
        ]

    def test_a_dropped_field_and_a_dropped_list_item_are_missing(self):
        found = drift.leaf_differences({"a": 1, "b": [1, 2]}, {"b": [1]})
        assert [(path, outcome) for path, outcome, *_ in found] == [
            ("a", "missing"),
            ("b[0]", "kept"),
            ("b[1]", "missing"),
        ]

    def test_a_field_that_comes_back_as_the_baseline_was_ignored(self):
        found = drift.leaf_differences({"a": 1}, {"a": 0}, baseline={"a": 0})
        assert found == [("a", "missing", 1, 0)]

    def test_a_changed_field_that_is_not_the_baseline_stays_changed(self):
        found = drift.leaf_differences({"a": 1}, {"a": 2}, baseline={"a": 0})
        assert found == [("a", "changed", 1, 2)]

    def test_true_does_not_count_as_one(self):
        assert drift.leaf_differences(1, True)[0][1] == "changed"


class TestSameMeaning:
    def test_show_and_true_are_the_same_for_grid_lines(self):
        # A grouped column chart writes "show" for an on grid, which is the baseline.
        from datawrapper.charts.grouped_column import GroupedColumnChart

        checker = drift.DriftChecker(GroupedColumnChart, "grouped-column-chart")
        spec = {"anyOf": [{"type": "boolean"}, {"enum": ["show"]}], "default": "show"}
        result, _ = checker._probe("grid-lines", spec, checker.written({}))
        assert result.group == drift.KEPT


class TestNotExpected:
    def checker(self, type_id="d3-lines"):
        return drift.DriftChecker(BarChart, type_id)

    def test_a_field_for_other_chart_types_is_not_expected(self):
        checker = self.checker("d3-lines")
        assert checker._not_expected("text-annotations", "[0].position.plot")
        assert checker._not_expected("range-annotations", "[0].showInAllPlots")
        assert checker._not_expected("text-annotations", "[0].useAxisColor")

    def test_the_same_field_is_expected_on_the_types_it_belongs_to(self):
        assert not self.checker("multiple-lines")._not_expected(
            "text-annotations", "[0].position.plot"
        )
        assert not self.checker("d3-bars")._not_expected(
            "text-annotations", "[0].position.group"
        )
        assert not self.checker("dual-axis")._not_expected(
            "text-annotations", "[0].useAxisColor"
        )

    def test_arrow_family_charts_place_annotations_by_row_and_group(self):
        for type_id in ("d3-arrow-plot", "d3-dot-plot", "d3-range-plot"):
            checker = self.checker(type_id)
            for path in ("[0].position.group", "[0].position.rowIndex"):
                assert not checker._not_expected("text-annotations", path)
            assert not checker._not_expected("range-annotations", "[0].showInAllPlots")

    def test_the_rule_only_covers_annotations(self):
        assert not self.checker("d3-lines")._not_expected("overlays", "[0].column")

    def test_sharing_auto_is_left_to_the_loaded_chart(self):
        assert self.checker()._not_expected("sharing", "auto")


class TestUnknownPaths:
    spec: ClassVar[dict] = {
        "type": "object",
        "properties": {
            "known": {"type": "boolean"},
            "items": {"type": "array", "items": {"properties": {"id": {}}}},
            "free": {"type": "object"},
        },
    }

    def test_fields_the_schema_lacks_are_found_at_any_depth(self):
        value = {
            "known": True,
            "extra": 1,
            "items": [{"id": "a", "stray": 2}],
            "free": {"anything": 3},
        }
        assert drift.unknown_paths(value, self.spec) == ["extra", "items[].stray"]


class TestDriftChecker:
    def results(self, chart_class, type_id, **settings):
        report = drift.DriftChecker(chart_class, type_id).check(schema_with(**settings))
        return report, {result.key: result for result in report.results}

    def test_a_setting_the_class_knows_comes_back_unchanged(self):
        _, by_key = self.results(
            BarChart, "d3-bars", **{"sort-bars": {"type": "boolean", "default": False}}
        )
        assert by_key["sort-bars"].group == drift.KEPT
        assert by_key["sort-bars"].sent is True
        assert by_key["sort-bars"].got is True

    def test_a_setting_the_class_does_not_know_is_missing(self):
        _, by_key = self.results(
            BarChart, "d3-bars", **{"brand-new": {"type": "boolean", "default": False}}
        )
        assert by_key["brand-new"].group == drift.MISSING

    def test_a_value_the_class_refuses_is_rejected(self):
        # ColumnChart only allows "auto", "on" and "off"; "sideways" is refused.
        spec = {"enum": ["auto", "sideways"], "type": "string", "default": "auto"}
        _, by_key = self.results(ColumnChart, "column-chart", **{"rotate-labels": spec})
        assert by_key["rotate-labels"].group == drift.REJECTED
        assert by_key["rotate-labels"].sent == "sideways"

    def test_a_setting_with_no_usable_probe_says_whether_the_class_writes_it(self):
        _, by_key = self.results(
            BarChart, "d3-bars", overlays={"enum": ["a"], "default": "a"}
        )
        assert by_key["overlays"].group == drift.NOT_PROBED
        assert by_key["overlays"].note == "written on its own"

    def test_a_setting_the_class_ignores_but_still_writes_is_missing(self):
        # Declared as an integer, the class reads it as a boolean and ignores it.
        _, by_key = self.results(
            BarChart, "d3-bars", **{"sort-bars": {"type": "integer", "default": 0}}
        )
        assert by_key["sort-bars"].group == drift.MISSING

    def test_a_list_the_class_keeps_only_part_of_is_partial(self, monkeypatch):
        # The real list already records this field as decided; take it out here.
        monkeypatch.delitem(drift.DECIDED, ("ColumnChart", "overlays[0].id"))
        # ColumnChart overlays keep type, from and to, but not "id".
        spec = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"enum": ["value", "range"], "default": "value"},
                    "from": {"type": "string"},
                    "to": {"type": "string"},
                    "id": {"type": "string", "minLength": 10, "maxLength": 10},
                },
            },
        }
        _, by_key = self.results(ColumnChart, "column-chart", overlays=spec)
        result = by_key["overlays"]
        assert result.group == drift.PARTIAL
        assert result.lost == ["[0].id"]

    def test_a_field_inside_a_setting_is_reported_as_unknown(self):
        spec = {"type": "object", "properties": {"enabled": {"type": "boolean"}}}
        report, _ = self.results(BarChart, "d3-bars", sharing=spec)
        assert "sharing.url" in report.unknown

    def test_settings_the_schema_does_not_list_are_reported_as_unknown(self):
        report, _ = self.results(
            BarChart, "d3-bars", **{"sort-bars": {"type": "boolean", "default": False}}
        )
        assert "background" in report.unknown
        assert "sort-bars" not in report.unknown

    def test_decided_unknown_settings_move_to_kept_on_purpose(self, monkeypatch):
        monkeypatch.setitem(drift.DECIDED, ("BarChart", "overlays"), "just because")
        report, _ = self.results(
            BarChart, "d3-bars", **{"sort-bars": {"type": "boolean", "default": False}}
        )
        assert "overlays" not in report.unknown
        assert report.decided["overlays"] == "just because"

    def test_a_decided_lost_field_does_not_make_the_setting_partial(self, monkeypatch):
        monkeypatch.setitem(drift.DECIDED, ("ColumnChart", "overlays[0].id"), "no need")
        spec = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "type": {"enum": ["value", "range"], "default": "value"},
                    "from": {"type": "string"},
                    "to": {"type": "string"},
                    "id": {"type": "string", "minLength": 10, "maxLength": 10},
                },
            },
        }
        report, by_key = self.results(ColumnChart, "column-chart", overlays=spec)
        assert by_key["overlays"].group == drift.KEPT
        assert report.decided["overlays[0].id"] == "no need"

    def test_a_decided_field_inside_an_object_setting_is_found_with_a_dot(
        self, monkeypatch
    ):
        monkeypatch.setitem(
            drift.DECIDED, ("ColumnChart", "yAxisLabels.brandNew"), "left out"
        )
        spec = {
            "type": "object",
            "properties": {
                "enabled": {"type": "boolean", "default": True},
                "brandNew": {"type": "boolean", "default": False},
            },
        }
        report, by_key = self.results(ColumnChart, "column-chart", yAxisLabels=spec)
        assert by_key["yAxisLabels"].group == drift.KEPT
        assert report.decided["yAxisLabels.brandNew"] == "left out"

    def test_every_decision_has_a_reason(self):
        assert all(reason for reason in drift.DECIDED.values())

    def test_unknown_settings_in_raw_metadata_do_not_count_as_kept(self):
        # The class keeps raw metadata for round trips; the check must not be fooled.
        checker = drift.DriftChecker(BarChart, "d3-bars")
        assert "not-a-setting" not in checker.written({"not-a-setting": 1})


class TestTableProbes:
    def test_row_settings_are_probed_under_a_row_name(self):
        rows = {"type": "object", "additionalProperties": {"properties": {}}}
        rows["additionalProperties"]["properties"] = {"sticky": {"type": "boolean"}}
        report = drift.DriftChecker(TableChart, "tables").check(schema_with(rows=rows))
        assert report.keys_in(drift.KEPT) == ["rows"]

    def test_ranges_are_probed_with_numbers(self):
        entry = {
            "properties": {
                "showAsBar": {"type": "boolean"},
                "barRangeMax": {"type": "string"},
            }
        }
        columns = {"type": "object", "additionalProperties": entry}
        checker = drift.DriftChecker(TableChart, "tables")
        report = checker.check(schema_with(columns=columns))
        assert report.keys_in(drift.KEPT) == ["columns"]

    def test_map_patterns_are_probed_with_a_pattern_column(self):
        patterns = {
            "type": "object",
            "properties": {
                "enabled": {"type": "boolean", "default": False},
                "map": {
                    "type": "object",
                    "additionalProperties": {
                        "properties": {"gap": {"type": "number", "default": 3}}
                    },
                },
            },
        }
        checker = drift.DriftChecker(ChoroplethMap, "d3-maps-choropleth")
        report = checker.check(schema_with(patterns=patterns))
        assert report.keys_in(drift.KEPT) == ["patterns"]

    def test_the_value_built_from_the_schema_is_not_changed(self):
        sent = {"probe-key": {"sticky": True}}
        drift.adjust_probe("TableChart", "rows", sent)
        assert sent == {"probe-key": {"sticky": True}}


class TestMain:
    def write_schema(self, tmp_path):
        path = tmp_path / "schema.json"
        path.write_text(
            json.dumps({"d3-bars": schema_with(**{"brand-new": {"type": "boolean"}})})
        )
        return str(path)

    def test_report_names_the_missing_setting(self, tmp_path, capsys):
        assert drift.main(["--schema", self.write_schema(tmp_path)]) == 0
        out = capsys.readouterr().out
        assert "BarChart (d3-bars): 0 kept, 0 changed, 1 missing" in out
        assert "missing: brand-new" in out

    def test_decided_items_get_their_own_section(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setitem(drift.DECIDED, ("BarChart", "overlays"), "just because")
        drift.main(["--schema", self.write_schema(tmp_path)])
        out = capsys.readouterr().out
        unknown_line = next(
            line for line in out.splitlines() if "unknown to Datawrapper" in line
        )
        assert "overlays" not in unknown_line
        assert "Kept on purpose" in out
        assert "BarChart overlays: just because" in out

    def test_fail_on_missing_exits_with_one(self, tmp_path):
        args = ["--schema", self.write_schema(tmp_path), "--fail-on-missing"]
        assert drift.main(args) == 1

    @pytest.mark.parametrize("flag", [[], ["--verbose"]])
    def test_chart_types_without_a_class_are_listed(self, tmp_path, capsys, flag):
        path = tmp_path / "schema.json"
        path.write_text(json.dumps({"made-up-map": schema_with()}))
        assert drift.main(["--schema", str(path), *flag]) == 0
        assert "no class: made-up-map" in capsys.readouterr().out


class TestDeprecatedSettings:
    def test_a_setting_the_schema_calls_deprecated_is_not_reported(self):
        checker = drift.DriftChecker(BarChart, "d3-bars")
        schema = {
            "properties": {
                "visualize": {
                    "properties": {
                        "old-thing": {
                            "type": "boolean",
                            "description": "Deprecated. Use new-thing.",
                        }
                    }
                }
            }
        }
        report = checker.check(schema)
        assert [r.key for r in report.results] == []


class TestEveryValue:
    def problems(self, chart_class, type_id, **settings):
        checker = drift.DriftChecker(chart_class, type_id)
        return checker.check(schema_with(**settings)).bad_values

    def test_each_word_type_and_switch_is_tried(self):
        spec = {
            "properties": {
                "by": {"enum": ["a", "b"]},
                "on": {"type": "boolean"},
                "color": {
                    "anyOf": [{"type": "string"}, {"type": "number"}, {"type": "null"}]
                },
            }
        }
        assert list(drift.every_value(spec)) == [
            (("by",), "a"),
            (("by",), "b"),
            (("on",), True),
            (("on",), False),
            (("color",), drift.PROBE_TEXT),
            (("color",), 1),
        ]

    def test_a_refused_value_is_reported_even_when_the_first_one_works(self):
        spec = {"enum": ["auto", "off", "sideways"], "default": "auto"}
        assert self.problems(
            ColumnChart, "column-chart", **{"rotate-labels": spec}
        ) == ['rotate-labels "sideways": refused (ValidationError)']

    def test_a_dropped_value_is_reported(self):
        spec = {"enum": ["a"]}
        assert self.problems(BarChart, "d3-bars", **{"brand-new": spec}) == [
            'brand-new "a": dropped'
        ]

    def test_a_setting_left_out_when_it_is_off_is_fine(self):
        spec = {"type": "boolean"}
        assert self.problems(BarChart, "d3-bars", **{"brand-new": spec}) == [
            "brand-new true: dropped"
        ]

    def test_a_decision_that_is_not_needed_is_out_of_date(self, monkeypatch):
        monkeypatch.setattr(
            drift, "DECIDED", {("BarChart", "gone"): "x", ("BarChart", "new"): "y"}
        )
        checker = drift.DriftChecker(BarChart, "d3-bars")
        report = checker.check(schema_with(new={"type": "boolean"}))
        assert report.out_of_date == ["gone"]

    def test_fail_on_missing_covers_values(self, tmp_path, capsys):
        path = tmp_path / "schema.json"
        spec = {"enum": ["auto", "off", "sideways"], "default": "auto"}
        path.write_text(
            json.dumps({"column-chart": schema_with(**{"rotate-labels": spec})})
        )
        assert drift.main(["--schema", str(path), "--fail-on-missing"]) == 1
        assert 'value rotate-labels "sideways": refused' in capsys.readouterr().out
