"""Offline tests that nothing live spends or changes without an explicit ``--yes``.

A token can reach any ``uv run`` here (``UV_ENV_FILE``), so having a token must
never be enough. Every test uses the fake Datawrapper and checks that it
received no request at all.
"""

import re
from pathlib import Path

import pytest

from tests.unit.live_fakes import (
    FakeTransport,
    live_check_credits,
    live_check_defaults,
    live_check_settings,
    live_find_strays,
    live_harness,
    live_smoke,
    make_example_chart,
    publish_gallery,
)

ROOT = Path(__file__).parent.parent.parent
SCRIPTS = ROOT / "scripts"

# Every script that can create, change, publish or delete on Datawrapper. A new
# script that reaches the API must be added here, and must refuse without --yes.
MUST_REQUIRE_YES = {
    "live_check_credits.py",
    "live_check_defaults.py",
    "live_check_settings.py",
    "live_find_strays.py",
    "live_smoke.py",
    "make_example_chart.py",
    "publish_gallery.py",
}
# Scripts that go to the network but only read, so they need no --yes.
# local_render.py only downloads public chart pages and never takes a token.
READ_ONLY = {"refresh_default_settings.py", "check_schema_drift.py", "local_render.py"}
# Not scripts that call the API themselves (the harness is the toolkit).
TOOLKIT = {"live_harness.py"}

CASES = ROOT / "scripts" / "examples" / "live_cases_example.json"


def runners(tmp_path):
    """Each spending script, called without ``--yes`` (name -> function of fake)."""
    return {
        "live_check_credits": lambda f: live_check_credits.main(f, argv=[]),
        "live_check_settings": lambda f: live_check_settings.main(
            [str(CASES)], transport=f
        ),
        "live_check_defaults": lambda f: live_check_defaults.main(
            ["ColumnChart"], transport=f
        ),
        "live_smoke": lambda f: live_smoke.main([], transport=f),
        "make_example_chart": lambda f: make_example_chart.main(
            ["range-plots"], transport=f
        ),
        "make_example_chart --reuse-id": lambda f: make_example_chart.main(
            ["range-plots", "--reuse-id", "abc12"], transport=f
        ),
        "make_example_chart --detailed": lambda f: make_example_chart.main(
            ["range-plots", "--detailed"], transport=f
        ),
        "publish_gallery": lambda f: publish_gallery.main(
            ["area/migration"], transport=f
        ),
        "live_find_strays --delete": lambda f: live_find_strays.main(
            ["--delete"], transport=f
        ),
    }


@pytest.mark.parametrize(
    "name",
    [
        "live_check_credits",
        "live_check_settings",
        "live_check_defaults",
        "live_smoke",
        "make_example_chart",
        "make_example_chart --reuse-id",
        "make_example_chart --detailed",
        "publish_gallery",
        "live_find_strays --delete",
    ],
)
def test_script_without_yes_exits_2_and_sends_nothing(name, tmp_path, capsys):
    fake = FakeTransport()
    assert runners(tmp_path)[name](fake) == 2
    assert fake.calls == []
    assert "add --yes to run it" in capsys.readouterr().out


def test_listing_strays_needs_no_yes():
    fake = FakeTransport()
    assert live_find_strays.main([], transport=fake) == 0
    assert fake.count("DELETE") == 0


def test_example_page_code_never_runs_without_yes(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("the page's code must not run")

    monkeypatch.setattr(make_example_chart, "run_code", boom)
    assert make_example_chart.main(["range-plots"], transport=FakeTransport()) == 2


@pytest.mark.parametrize(
    "module",
    [
        live_check_credits,
        live_check_settings,
        live_check_defaults,
        live_find_strays,
        live_smoke,
        make_example_chart,
        publish_gallery,
    ],
)
def test_help_makes_no_request(module, capsys):
    fake = FakeTransport()
    with pytest.raises(SystemExit) as stop:
        if module is live_check_credits:
            module.main(fake, argv=["--help"])
        else:
            module.main(["--help"], transport=fake)
    assert stop.value.code == 0
    assert "--yes" in capsys.readouterr().out
    assert fake.calls == []


class TestUnconfirmedSession:
    def session(self):
        fake = FakeTransport()
        return fake, live_harness.LiveSession(transport=fake)

    def test_create_chart_refuses(self):
        fake, live = self.session()
        with pytest.raises(live_harness.NotConfirmedError, match="--yes"):
            live.create_chart("column-chart", "a\n1\n")
        assert fake.calls == []

    def test_reserve_and_adopt_refuse(self):
        fake, live = self.session()
        with pytest.raises(live_harness.NotConfirmedError):
            live.reserve_chart()
        with pytest.raises(live_harness.NotConfirmedError):
            live.adopt_chart("abc12")
        assert fake.calls == [] and live.created == []

    def test_changes_refuse(self):
        fake, live = self.session()
        with pytest.raises(live_harness.NotConfirmedError):
            live.set_visualize("abc12", {"k": 1})
        with pytest.raises(live_harness.NotConfirmedError):
            live.patch_metadata("abc12", "axes", {})
        with pytest.raises(live_harness.NotConfirmedError):
            live.reset_visualize("abc12", {"k": 1}, ["k"])
        assert fake.calls == []

    def test_delete_all_refuses_when_there_is_something_to_delete(self):
        fake, live = self.session()
        live.created = ["abc12"]
        with pytest.raises(live_harness.NotConfirmedError):
            live.delete_all()
        assert fake.calls == []

    def test_leaving_the_session_with_nothing_made_is_quiet(self):
        fake = FakeTransport()
        with live_harness.LiveSession(transport=fake):
            pass
        assert fake.calls == []

    def test_reading_still_works_unconfirmed(self):
        fake = FakeTransport()
        fake.charts = {"a1": {}}
        fake.titles = {"a1": "old (safe to delete)"}
        assert [c["id"] for c in live_find_strays.find_strays(fake)] == ["a1"]
        assert fake.calls == [("GET", "/charts")]


def make_targets():
    """The Makefile's targets as ``{name: recipe text}``."""
    targets: dict[str, str] = {}
    current = None
    for line in (ROOT / "Makefile").read_text().splitlines():
        match = re.match(r"^([\w-]+):", line)
        if match:
            current = match.group(1)
            targets[current] = ""
        elif current and line.startswith("\t"):
            targets[current] += line + "\n"
    return targets


def test_makefile_live_targets_that_spend_pass_yes():
    targets = make_targets()
    for name in ("live-credits", "live-smoke", "live-example"):
        assert "--yes" in targets[name], name
    # live-strays only lists unless the caller adds --delete, which needs --yes.
    assert "--delete" not in targets["live-strays"]


def test_every_live_make_target_is_checked_here():
    assert {n for n in make_targets() if n.startswith("live-")} == {
        "live-credits",
        "live-smoke",
        "live-example",
        "live-strays",
    }


def test_new_scripts_that_reach_the_api_must_be_listed():
    reaching = set()
    for path in SCRIPTS.glob("*.py"):
        text = path.read_text()
        if re.search(
            r"^\s*(import|from)\s+(live_harness|requests|urllib)\b|api\.datawrapper\.de",
            text,
            re.MULTILINE,
        ) and path.name not in {"check_doc_examples.py"}:
            reaching.add(path.name)
    unlisted = reaching - MUST_REQUIRE_YES - READ_ONLY - TOOLKIT
    assert not unlisted, (
        f"{sorted(unlisted)} reach Datawrapper. Add each to MUST_REQUIRE_YES "
        "(and make it refuse without --yes) or to READ_ONLY if it only reads."
    )
    assert reaching >= MUST_REQUIRE_YES, "a listed script no longer reaches the API"


def test_every_listed_script_mentions_yes():
    for name in MUST_REQUIRE_YES:
        assert "--yes" in (SCRIPTS / name).read_text(), name
