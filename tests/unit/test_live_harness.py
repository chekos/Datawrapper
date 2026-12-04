"""Offline tests for scripts/live_harness.py (a fake transport, no network)."""

import pytest

from tests.unit.live_fakes import FakeTransport, live_harness

CSV = "Year,A\n2020,1\n2021,2\n"


def test_budget_default_and_hard_limit():
    assert live_harness.LiveSession(transport=FakeTransport()).budget == 3
    for bad in (0, 21):
        with pytest.raises(live_harness.LiveError, match="between 1 and 20"):
            live_harness.LiveSession(budget=bad, transport=FakeTransport())
    assert live_harness.LiveSession(budget=20, transport=FakeTransport()).budget == 20


def test_adopted_chart_counts_against_the_budget_and_is_deleted():
    fake = FakeTransport()
    fake.charts["abc12"] = {"visualize": {}, "axes": {}}
    with live_harness.LiveSession(budget=1, transport=fake, confirmed=True) as live:
        live.reserve_chart()
        live.adopt_chart("abc12")
        with pytest.raises(live_harness.BudgetExceededError):
            live.reserve_chart()
        with pytest.raises(live_harness.BudgetExceededError):
            live.create_chart("column-chart", "a\n1\n")
    assert fake.charts == {}
    assert fake.calls == [("DELETE", "/charts/abc12"), ("GET", "/charts/abc12")]


def test_budget_is_enforced_before_any_request():
    fake = FakeTransport()
    with live_harness.LiveSession(budget=2, transport=fake, confirmed=True) as live:
        live.create_chart("column-chart", CSV)
        live.create_chart("column-chart", CSV)
        posts = fake.count("POST")
        with pytest.raises(live_harness.BudgetExceededError):
            live.create_chart("column-chart", CSV)
        assert fake.count("POST") == posts


def test_titles_end_with_safe_to_delete():
    fake = FakeTransport()
    with live_harness.LiveSession(transport=fake, confirmed=True) as live:
        live.create_chart("column-chart", CSV, label="my test")
        live.create_chart("column-chart", CSV)
        assert all(t.endswith("(safe to delete)") for t in fake.titles.values())
        assert "my test (safe to delete)" in fake.titles.values()


def test_charts_deleted_and_confirmed_on_normal_exit():
    fake = FakeTransport()
    with live_harness.LiveSession(transport=fake, confirmed=True) as live:
        live.create_chart("column-chart", CSV)
    assert fake.charts == {}
    assert live.undeleted == []
    assert ("GET", "/charts/c0001") in fake.calls  # the 404 confirmation


@pytest.mark.parametrize("error", [RuntimeError("boom"), KeyboardInterrupt()])
def test_charts_deleted_on_error_and_interrupt(error):
    fake = FakeTransport()
    with pytest.raises(type(error)):
        with live_harness.LiveSession(transport=fake, confirmed=True) as live:
            live.create_chart("column-chart", CSV)
            raise error
    assert fake.charts == {}


def test_undeleted_charts_are_reported(capsys):
    fake = FakeTransport(delete_fails={"c0001"})
    with pytest.raises(live_harness.LiveError, match="c0001"):
        with live_harness.LiveSession(transport=fake, confirmed=True) as live:
            live.create_chart("column-chart", CSV)
            live.create_chart("column-chart", CSV)
    assert live.undeleted == ["c0001"]
    assert "c0001" in capsys.readouterr().err


def test_undeleted_report_does_not_hide_the_original_error(capsys):
    fake = FakeTransport(delete_fails={"c0001"})
    with pytest.raises(RuntimeError, match="first"):
        with live_harness.LiveSession(transport=fake, confirmed=True) as live:
            live.create_chart("column-chart", CSV)
            raise RuntimeError("first")
    assert "c0001" in capsys.readouterr().err


def test_402_stops_without_retry():
    fake = FakeTransport(credits_left=0)
    with live_harness.LiveSession(budget=5, transport=fake, confirmed=True) as live:
        with pytest.raises(
            live_harness.OutOfCreditsError, match="Insufficient API credits"
        ):
            live.create_chart("column-chart", CSV)
        assert fake.count("POST") == 1
        with pytest.raises(live_harness.OutOfCreditsError):
            live.create_chart("column-chart", CSV)
        assert fake.count("POST") == 1  # the second try never reached the network


def test_cleanup_still_runs_after_402():
    fake = FakeTransport(credits_left=1)
    with live_harness.LiveSession(budget=5, transport=fake, confirmed=True) as live:
        live.create_chart("column-chart", CSV)
        with pytest.raises(live_harness.OutOfCreditsError):
            live.create_chart("column-chart", CSV)
    assert fake.charts == {}


def test_render_hash_changes_with_settings_and_reset_restores():
    fake = FakeTransport()
    with live_harness.LiveSession(transport=fake, confirmed=True) as live:
        cid = live.create_chart("column-chart", CSV)
        base = live.render_hash(cid)
        live.set_visualize(cid, {"a": 2})
        changed = live.render_hash(cid)
        live.reset_visualize(cid, {"a": 1}, ["a"])
        again = live.render_hash(cid)
    assert changed != base
    assert len(base) == 12
    assert fake.charts == {}
    assert again != base  # key "a" was absent before; the fake shows a=1 now


def test_reset_needs_a_baseline_for_every_key():
    with live_harness.LiveSession(transport=FakeTransport(), confirmed=True) as live:
        cid = live.create_chart("column-chart", CSV)
        with pytest.raises(live_harness.LiveError, match="Missing: b"):
            live.reset_visualize(cid, {"a": 1}, ["a", "b"])


def test_missing_token_message(monkeypatch):
    monkeypatch.delenv("DATAWRAPPER_ACCESS_TOKEN", raising=False)
    with pytest.raises(live_harness.LiveError, match="DATAWRAPPER_ACCESS_TOKEN"):
        live_harness.LiveSession()


def test_token_never_shown(monkeypatch):
    secret = "tok-SECRET-123"

    class Boom:
        def request(self, *args, **kwargs):
            raise ConnectionError(f"could not connect with {secret}")

    transport = live_harness.RequestsTransport(secret, session=Boom())
    assert secret not in repr(transport) + str(transport)
    session = live_harness.LiveSession(transport=transport)
    assert secret not in repr(session) + str(session)
    with pytest.raises(live_harness.LiveError) as caught:
        transport.request("GET", "/charts")
    assert secret not in str(caught.value) and secret not in repr(caught.value)
    assert caught.value.__cause__ is None
    monkeypatch.setenv("DATAWRAPPER_ACCESS_TOKEN", secret)
    from_env = live_harness.LiveSession()
    assert secret not in repr(from_env) + str(from_env) + repr(from_env.transport)
