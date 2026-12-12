"""DCI-228: the slow attack. The arithmetic against itself, the pinned
thresholds against a rerun of the seeded simulation, and the trace against the
fast incident's rules."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app import slow, slow_sim
from app.engine import PHASES, simulate
from app.leveling import LEVELS
from app.main import app
from app.slow_trace import report, simulate_slow
from twinkit.testing import assert_deterministic, assert_engine_is_pure

P = slow.DEFAULT_PROFILE
CLIENT = TestClient(app)


def test_the_modules_are_pure():
    import app.slow_trace as trace_module

    assert_engine_is_pure(slow)
    assert_engine_is_pure(trace_module)
    assert_deterministic(lambda: simulate_slow("daily-total"))


@pytest.mark.parametrize("window", slow.WINDOWS)
def test_the_window_pmf_sums_to_one(window):
    assert abs(sum(slow.window_pmf(P, window)) - 1.0) < 1e-9


def test_the_short_recursion_is_the_panjer_recursion():
    mu, mean, top = 1.0, 20.0, 200
    p = 1.0 / mean
    general = [math.exp(-mu)]
    for n in range(1, top + 1):
        general.append(mu / n * sum(k * p * (1 - p) ** (k - 1) * general[n - k] for k in range(1, n + 1)))
    assert slow.burst_pmf(mu, mean, top) == pytest.approx(general, rel=1e-9)


def test_the_one_window_thresholds():
    assert [slow.threshold(P, w) for w in slow.WINDOWS] == [1519, 1530, 1640, 2152]
    assert slow.threshold(P, 3600, period="night") == 8
    assert slow.daily_total(P) == (5253, 1227)
    assert P.mean_per_day == 2560


def test_the_pinned_one_hour_figures_are_what_the_simulation_gives():
    """The window the trace and the page use; ``tools/psc_slow_tables.py
    --check`` reruns every window."""
    assert slow_sim.calibrated_figures(P, slow.HOUR) == slow.PINNED[slow.HOUR]
    assert slow_sim.calibrated_night(P) == slow.PINNED_NIGHT


@pytest.mark.parametrize("window", slow.WINDOWS)
def test_pinned_thresholds_meet_the_budget_on_days_they_were_not_set_on(window):
    """4,000 fresh days at p = 1/250: the count stays under the upper 95 %
    binomial bound (16 expected)."""
    days, p = 4000, 0.004
    upper = days * p + 1.96 * math.sqrt(days * p * (1 - p))
    fresh = slow_sim.day_maxima(P, window, days, seed=1)
    assert slow_sim.false_lockout_days(fresh, slow.PINNED[window].threshold) <= upper


def test_the_night_pin_meets_the_budget_on_fresh_days():
    fresh = slow_sim.day_maxima(P, slow.HOUR, 4000, 1, "night")
    assert slow_sim.false_lockout_days(fresh, slow.PINNED_NIGHT.threshold) <= 23
    # The one-window figure does not: a sliding window over a small count
    # fires on about 2 % of nights, five times the budget.
    assert slow_sim.false_lockout_days(fresh, 8) > 50


def test_a_sliding_window_needs_a_higher_threshold():
    for w in slow.WINDOWS:
        assert slow.PINNED[w].threshold > slow.threshold(P, w)


def test_the_traces_own_signal_would_lock_the_owner_out():
    implied = slow.trace_implied(P, 8, 40)
    assert implied["threshold"] == 320
    assert implied["false_day_share"] == pytest.approx(0.80, abs=0.01)
    maxima = slow_sim.day_maxima(P, 40, 4000)
    assert slow_sim.false_lockout_days(maxima, 320) / 4000 == pytest.approx(0.80, abs=0.03)


def test_what_each_detector_leaves():
    got = {d.id: (d.night_files, d.day_files, d.days_to_reach) for d in report().detectors}
    assert got == {
        "rate": (39_008, 6_312, 9),
        "by-period": (32, 6_312, 64),
        "daily-total": (32, 1_227, 318),
    }


@pytest.mark.parametrize("detector", slow.DETECTORS)
def test_the_slow_trace_never_fires_and_interrupts_nobody(detector):
    trace = simulate_slow(detector)
    assert [s.step for s in trace] == list(range(len(trace)))
    order = [PHASES.index(s.phase) for s in trace]
    assert order == sorted(order)
    for before, after in zip(trace, trace[1:]):
        assert after.elapsed_seconds > before.elapsed_seconds
        assert after.files_encrypted >= before.files_encrypted
    for s in trace:
        assert s.unaffected_users_interrupted == 0 and s.denied_users == []
        assert not s.event_open and s.severity == "none" and s.protective_snapshots == 0
        assert s.files_awaiting_restore == s.files_encrypted <= slow.REACH_FILES
    assert trace[-1].files_encrypted == slow.REACH_FILES
    assert trace[-1].vault_link_open


def test_the_fast_incident_is_untouched():
    default = CLIENT.get("/api/incident").json()
    fast = CLIENT.get("/api/incident?attacker=fast&detector=rate").json()
    assert default == fast
    assert default["slow"] is None
    assert [s["filesEncrypted"] for s in default["trace"]] == [s.files_encrypted for s in simulate()]
    assert all(s["unaffectedUsersInterrupted"] == 0 for s in default["trace"])


def test_the_slow_endpoint():
    body = CLIENT.get("/api/incident?attacker=slow&detector=by-period").json()
    assert body["timing"] is None and body["viz"] is None
    assert body["slow"]["calibrated"] is True
    assert body["trace"][2]["filesEncrypted"] == 32
    assert CLIENT.get("/api/incident?attacker=sideways").status_code == 404
    assert CLIENT.get("/api/incident?attacker=slow&detector=psychic").status_code == 404


def test_an_edited_owner_gets_one_window_figures():
    body = CLIENT.post("/api/slow", json={"profile": {"burstMean": 100}}).json()
    assert body["calibrated"] is False
    assert body["windows"][3]["threshold"] == body["windows"][3]["oneWindowThreshold"] < 2152
    assert CLIENT.post("/api/slow", json={"profile": {"burstMean": 0}}).status_code == 422
    widest = {"singlesPerHDay": 600, "burstsPerHDay": 4, "burstMean": 500,
              "singlesPerHNight": 30, "dayHours": 12}
    assert CLIENT.post("/api/slow", json={"profile": widest}).status_code == 200


def test_the_prose_is_leveled():
    for level in LEVELS:
        body = CLIENT.get(f"/api/incident?attacker=slow&level={level}").json()
        assert all(s["description"].strip() for s in body["trace"])
    low = CLIENT.get("/api/incident?attacker=slow&level=1").json()
    high = CLIENT.get("/api/incident?attacker=slow&level=5").json()
    assert low["trace"][2]["description"] != high["trace"][2]["description"]
    assert low["slow"]["notes"] != high["slow"]["notes"]
