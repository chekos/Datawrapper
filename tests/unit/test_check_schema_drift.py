"""Offline tests for scripts/check_schema_drift.py (a tiny made-up schema, no network)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

import check_schema_drift as drift

from datawrapper.charts.bar import BarChart
from datawrapper.charts.column import ColumnChart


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

    def test_integer_stays_an_integer_and_respects_the_maximum(self):
        spec = {"type": "integer", "default": 10, "maximum": 10}
        assert drift.probe_value(spec) == (True, 9)

    def test_uri_string_gets_a_web_address(self):
        spec = {"type": "string", "format": "uri"}
        assert drift.probe_value(spec) == (True, "https://example.com/probe")

    def test_lists_and_objects_are_not_probed(self):
        assert drift.probe_value({"type": "array"}) == (False, None)
        assert drift.probe_value({"type": "object"}) == (False, None)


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

    def test_lists_are_not_probed_and_say_whether_the_class_writes_them(self):
        _, by_key = self.results(
            BarChart, "d3-bars", overlays={"type": "array", "default": []}
        )
        assert by_key["overlays"].group == drift.NOT_PROBED
        assert by_key["overlays"].note == "written on its own"

    def test_settings_the_schema_does_not_list_are_reported_as_unknown(self):
        report, _ = self.results(
            BarChart, "d3-bars", **{"sort-bars": {"type": "boolean", "default": False}}
        )
        assert "overlays" in report.unknown
        assert "sort-bars" not in report.unknown

    def test_unknown_settings_in_raw_metadata_do_not_count_as_kept(self):
        # The class keeps raw metadata for round trips; the check must not be fooled.
        checker = drift.DriftChecker(BarChart, "d3-bars")
        assert "not-a-setting" not in checker.written({"not-a-setting": 1})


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

    def test_fail_on_missing_exits_with_one(self, tmp_path):
        args = ["--schema", self.write_schema(tmp_path), "--fail-on-missing"]
        assert drift.main(args) == 1

    @pytest.mark.parametrize("flag", [[], ["--verbose"]])
    def test_chart_types_without_a_class_are_listed(self, tmp_path, capsys, flag):
        path = tmp_path / "schema.json"
        path.write_text(json.dumps({"tables": schema_with()}))
        assert drift.main(["--schema", str(path), *flag]) == 0
        assert "no class: tables" in capsys.readouterr().out
