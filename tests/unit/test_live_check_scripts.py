"""Offline tests for the live-check command line scripts (a fake Datawrapper)."""

import json

import pytest

from tests.unit.live_fakes import (
    FakeTransport,
    live_check_credits,
    live_check_defaults,
    live_check_settings,
    live_find_strays,
    live_harness,
)

CSV = "Year,A\n2020,1\n2021,2\n"


def write_cases(tmp_path, **overrides):
    spec = {
        "chart_type": "column-chart",
        "csv": CSV,
        "baseline": {"k": 1, "n": {"on": False}},
        "cases": {
            "same value": {"k": 1},
            "other value": {"k": 2},
            "nested on": {"n": {"on": True}},
        },
    }
    spec.update(overrides)
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(spec))
    return path


class TestSettings:
    def test_prints_same_and_changes_and_summary(self, tmp_path, capsys):
        fake = FakeTransport()
        assert (
            live_check_settings.main(
                [str(write_cases(tmp_path)), "--yes"], transport=fake
            )
            == 0
        )
        out = capsys.readouterr().out
        lines = {line.split("  ")[0]: line for line in out.splitlines()}
        assert lines["same value"].endswith("SAME")
        assert lines["other value"].endswith("CHANGES")
        assert lines["nested on"].endswith("CHANGES")
        assert "3 cases: 2 change the picture, 1 look the same." in out

    def test_reuses_one_chart_and_cleans_up(self, tmp_path):
        fake = FakeTransport()
        live_check_settings.main([str(write_cases(tmp_path)), "--yes"], transport=fake)
        assert fake.count("POST") == 1
        assert fake.charts == {}

    def test_baseline_is_restored_between_cases(self, tmp_path, capsys):
        # "other value" saves k=2. The case after it must start from k=1 again,
        # so asking for k=1 must read SAME, not CHANGES.
        path = write_cases(
            tmp_path,
            cases={"other value": {"k": 2}, "back to start": {"k": 1}},
            baseline={"k": 1},
        )
        live_check_settings.main([str(path), "--yes"], transport=FakeTransport())
        lines = {
            line.split("  ")[0]: line for line in capsys.readouterr().out.splitlines()
        }
        assert lines["other value"].endswith("CHANGES")
        assert lines["back to start"].endswith("SAME")

    def test_missing_baseline_key_stops_before_spending(self, tmp_path, capsys):
        fake = FakeTransport()
        path = write_cases(tmp_path, baseline={"k": 1})
        assert live_check_settings.main([str(path), "--yes"], transport=fake) == 1
        assert "Missing: n" in capsys.readouterr().out
        assert fake.calls == []

    def test_csv_path_is_read_next_to_the_case_file(self, tmp_path):
        (tmp_path / "d.csv").write_text(CSV)
        path = write_cases(tmp_path, csv_path="d.csv")
        raw = json.loads(path.read_text())
        del raw["csv"]
        path.write_text(json.dumps(raw))
        assert live_check_settings.load_case_file(path).csv == CSV

    def test_example_file_is_valid(self):
        from pathlib import Path

        example = (
            Path(live_harness.__file__).parent / "examples" / "live_cases_example.json"
        )
        spec = live_check_settings.load_case_file(example)
        assert spec.cases and spec.keys <= set(spec.baseline)

    def test_out_of_credits_exit_code(self, tmp_path, capsys):
        fake = FakeTransport(credits_left=0)
        assert (
            live_check_settings.main(
                [str(write_cases(tmp_path)), "--yes"], transport=fake
            )
            == 2
        )
        assert "Insufficient API credits" in capsys.readouterr().out
        assert fake.count("POST") == 1


class TestCredits:
    def test_ok(self, capsys):
        fake = FakeTransport()
        assert live_check_credits.main(fake, argv=["--yes"]) == 0
        assert capsys.readouterr().out.strip() == "ok"
        assert fake.charts == {}

    def test_402_message_and_no_retry(self, capsys):
        fake = FakeTransport(credits_left=0)
        assert live_check_credits.main(fake, argv=["--yes"]) == 2
        assert "Insufficient API credits" in capsys.readouterr().out
        assert fake.count("POST") == 1

    def test_help_does_not_touch_datawrapper(self, capsys):
        fake = FakeTransport()
        with pytest.raises(SystemExit) as stop:
            live_check_credits.main(fake, argv=["--help"])
        assert stop.value.code == 0
        assert "usage" in capsys.readouterr().out.lower()
        assert fake.calls == []

    def test_unknown_argument_is_refused_before_anything_is_created(self, capsys):
        fake = FakeTransport()
        with pytest.raises(SystemExit) as stop:
            live_check_credits.main(fake, argv=["--surprise"])
        assert stop.value.code == 2
        assert fake.calls == []


class TestStrays:
    def make(self):
        fake = FakeTransport()
        fake.charts = {"a1": {}, "b2": {}, "c3": {}}
        fake.titles = {
            "a1": "old one (safe to delete)",
            "b2": "Quarterly report",
            "c3": "safe to delete but not at the end",
        }
        return fake

    def test_lists_only_matching_titles(self, capsys):
        fake = self.make()
        assert live_find_strays.main([], transport=fake) == 0
        out = capsys.readouterr().out
        assert "a1" in out and "b2" not in out and "c3" not in out
        assert fake.count("DELETE") == 0

    def test_delete_removes_only_matching_titles(self, capsys):
        fake = self.make()
        assert live_find_strays.main(["--delete", "--yes"], transport=fake) == 0
        assert set(fake.charts) == {"b2", "c3"}
        assert [c for m, c in fake.calls if m == "DELETE"] == ["/charts/a1"]

    def test_delete_refuses_a_mislabelled_row(self):
        fake = self.make()
        remaining = live_find_strays.delete_strays(
            fake, [{"id": "b2", "title": "Quarterly report"}]
        )
        assert remaining == ["b2"]
        assert fake.count("DELETE") == 0

    def test_reports_charts_that_stay(self, capsys):
        fake = self.make()
        fake.delete_fails = {"a1"}
        assert live_find_strays.main(["--delete", "--yes"], transport=fake) == 1
        assert "could not delete: a1" in capsys.readouterr().out


class TestDefaults:
    def patch_defaults(self, monkeypatch, visualize, axes=None):
        monkeypatch.setattr(
            live_check_defaults,
            "library_defaults",
            lambda entry, csv: (visualize, axes or {}),
        )

    def test_walk_lists_only_the_keys_that_change_the_picture(self):
        seen = []
        changed = live_check_defaults.find_changing_settings(
            [("visualize", k) for k in "abcd"],
            seen.append,
            lambda: "x" * (1 + sum(1 for s in seen if s[1] in "bd")),
            "x",
        )
        assert changed == [("visualize", "b"), ("visualize", "d")]

    def test_same_uses_one_chart(self, monkeypatch, capsys):
        self.patch_defaults(monkeypatch, {"a": 1, "b": 2})
        fake = FakeTransport(picture=lambda vis, axes: b"same")
        assert live_check_defaults.main(["ColumnChart", "--yes"], transport=fake) == 0
        assert "SAME" in capsys.readouterr().out
        assert fake.count("POST") == 1
        assert fake.charts == {}

    def test_different_bisects_on_a_second_chart(self, monkeypatch, capsys):
        self.patch_defaults(monkeypatch, {"a": 1, "b": 2, "c": 3})
        fake = FakeTransport(picture=lambda vis, axes: b"y" if "b" in vis else b"x")
        assert live_check_defaults.main(["columnchart", "--yes"], transport=fake) == 0
        out = capsys.readouterr().out
        assert "DIFFERENT" in out
        assert (
            "visualize.b" in out
            and "visualize.a" not in out
            and "visualize.c" not in out
        )
        assert fake.count("POST") == 2
        assert fake.charts == {}

    def test_axes_counts_as_one_setting(self, monkeypatch, capsys):
        self.patch_defaults(monkeypatch, {"a": 1}, {"x": "col"})
        fake = FakeTransport(picture=lambda vis, axes: b"y" if axes else b"x")
        live_check_defaults.main(["BarChart", "--yes"], transport=fake)
        assert "axes (whole section)" in capsys.readouterr().out

    def test_budget_of_one_stops_a_different_result(self, monkeypatch, capsys):
        self.patch_defaults(monkeypatch, {"a": 1})
        fake = FakeTransport(picture=lambda vis, axes: b"y" if vis else b"x")
        assert (
            live_check_defaults.main(
                ["ColumnChart", "--budget", "1", "--yes"], transport=fake
            )
            == 1
        )
        assert "budget" in capsys.readouterr().out
        assert fake.charts == {}

    def test_unknown_class(self, capsys):
        assert (
            live_check_defaults.main(["NopeChart", "--yes"], transport=FakeTransport())
            == 1
        )
        assert "Known classes" in capsys.readouterr().out

    def test_every_class_has_sample_data_and_library_defaults(self):
        for entry in live_check_defaults.ENTRIES:
            csv = live_check_defaults.default_csv(entry).read_text()
            visualize, _ = live_check_defaults.library_defaults(entry, csv)
            assert visualize, entry.name
