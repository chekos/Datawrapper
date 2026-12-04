"""Offline tests for scripts/live_smoke.py (a fake Datawrapper, no network).

The library's own chart classes run for real. Only the web layer is replaced by a
pretend Datawrapper that, like the real one, refuses ``forkable`` on an existing
chart.
"""

import pytest

import datawrapper.__main__ as client_module
from tests.unit.live_fakes import FakeRequests, FakeTransport, live_smoke

STEPS = [
    "create",
    "update",
    "read back",
    "get then update",
    "read back again",
    "publish",
    "public page",
    "delete",
]


def answers_200(url):
    return 200


@pytest.fixture
def fake(monkeypatch):
    """A pretend Datawrapper wired to the library's client."""
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-token")
    transport = FakeTransport()
    monkeypatch.setattr(client_module, "r", FakeRequests(transport))
    return transport


def rows(output):
    """Step name to (result, detail) from the printed table (fixed columns: 16, 8, rest)."""
    table = {}
    for line in output.splitlines()[1:]:
        name = line[:16].strip()
        if name in STEPS:
            table[name] = (line[17:25].strip(), line[26:].strip())
    return table


class TestSteps:
    def test_every_step_passes(self, fake, capsys):
        assert live_smoke.main(["--yes"], transport=fake, fetch=answers_200) == 0
        out = capsys.readouterr().out
        table = rows(out)
        assert list(table) == STEPS
        assert {result for result, _ in table.values()} == {"ok"}
        assert out.rstrip().endswith("ok")

    def test_uses_one_chart_and_cleans_up(self, fake):
        live_smoke.main(["--yes"], transport=fake, fetch=answers_200)
        assert fake.count("POST") == 2  # one create, one publish
        assert fake.charts == {}

    def test_changes_really_reach_the_service(self, fake, capsys):
        seen = []

        def spy(url):
            seen.append(url)
            return 200

        live_smoke.main(["--yes"], transport=fake, fetch=spy)
        assert seen == ["https://datawrapper.dwcdn.net/c0001/1/"]
        assert ("PATCH", "/charts/c0001") in fake.calls

    def test_another_chart_class(self, fake, capsys):
        assert (
            live_smoke.main(
                ["--chart-class", "ColumnChart", "--yes"],
                transport=fake,
                fetch=answers_200,
            )
            == 0
        )
        assert fake.types == {"c0001": "column-chart"}

    def test_title_is_marked_safe_to_delete(self, fake):
        live_smoke.main(["--yes"], transport=fake, fetch=answers_200)
        assert fake.titles["c0001"].endswith("(safe to delete)")


class TestFailures:
    def test_refused_update_is_reported_and_cleaned_up(self, fake, capsys):
        """A service that refuses update() fails the run, as the real one did."""
        original = fake.request

        def refuse(method, path, **kwargs):
            if method == "PATCH":
                return live_smoke.live_harness.Reply(
                    400, b'{"message": "\\"forkable\\" is not allowed"}'
                )
            return original(method, path, **kwargs)

        fake.request = refuse
        assert live_smoke.main(["--yes"], transport=fake, fetch=answers_200) == 1
        out = capsys.readouterr().out
        table = rows(out)
        assert table["create"][0] == "ok"
        assert table["update"][0] == "failed"
        assert "400" in table["update"][1]
        assert [table[s][0] for s in STEPS[2:7]] == ["skipped"] * 5
        assert table["delete"][0] == "ok"
        assert "FAILED: update" in out
        assert fake.charts == {}

    def test_public_page_that_does_not_answer(self, fake, capsys):
        assert live_smoke.main(["--yes"], transport=fake, fetch=lambda url: 404) == 1
        table = rows(capsys.readouterr().out)
        assert table["publish"][0] == "ok"
        assert table["public page"][0] == "failed"
        assert "404" in table["public page"][1]
        assert table["delete"][0] == "ok"
        assert fake.charts == {}

    def test_a_change_that_did_not_stick(self, fake, capsys):
        original = fake.request

        def forget(method, path, **kwargs):
            if method == "PATCH":
                return live_smoke.live_harness.Reply(200, b"{}")
            return original(method, path, **kwargs)

        fake.request = forget
        assert live_smoke.main(["--yes"], transport=fake, fetch=answers_200) == 1
        table = rows(capsys.readouterr().out)
        assert table["update"][0] == "failed" or table["read back"][0] == "failed"
        assert fake.charts == {}

    def test_out_of_credits_stops_with_code_2(self, monkeypatch, capsys):
        monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-token")
        transport = FakeTransport(credits_left=0)
        monkeypatch.setattr(client_module, "r", FakeRequests(transport))
        assert live_smoke.main(["--yes"], transport=transport, fetch=answers_200) == 2
        assert "Insufficient API credits (402)" in capsys.readouterr().out
        assert transport.count("POST") == 1  # nothing retried

    def test_chart_that_cannot_be_deleted_fails_the_run(self, monkeypatch, capsys):
        monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", "test-token")
        transport = FakeTransport(delete_fails={"c0001"})
        monkeypatch.setattr(client_module, "r", FakeRequests(transport))
        assert live_smoke.main(["--yes"], transport=transport, fetch=answers_200) == 1
        table = rows(capsys.readouterr().out)
        assert table["delete"][0] == "failed"
        assert "c0001" in table["delete"][1]

    def test_unknown_chart_class_makes_no_chart(self, fake, capsys):
        assert live_smoke.main(["--chart-class", "Nope", "--yes"], transport=fake) == 1
        assert "No chart class named Nope" in capsys.readouterr().out
        assert fake.calls == []


class TestArguments:
    def test_help_prints_and_touches_nothing(self, fake, capsys):
        with pytest.raises(SystemExit) as stop:
            live_smoke.main(["--help"], transport=fake)
        assert stop.value.code == 0
        assert "--chart-class" in capsys.readouterr().out
        assert fake.calls == []

    def test_unknown_option_is_refused_before_any_request(self, fake):
        with pytest.raises(SystemExit) as stop:
            live_smoke.main(["--surprise"], transport=fake)
        assert stop.value.code == 2
        assert fake.calls == []

    def test_help_works_without_a_token(self, monkeypatch):
        monkeypatch.delenv("DATAWRAPPER_ACCESS_TOKEN", raising=False)
        with pytest.raises(SystemExit) as stop:
            live_smoke.main(["--help"])
        assert stop.value.code == 0
