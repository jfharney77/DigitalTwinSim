"""DCI-155: the blind window, and the offline-laptop scenario.

The closed forms, the exact integral and a seeded Monte Carlo are checked
against each other and against the spec's worked table; the scenario is
checked for the shared invariants, for keeping the default trace as its
prefix, and for the claim it makes (one missed check adds one interval).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
import app.window as window_module
from app.anatomy import ANATOMY
from app.engine import CHECK_INTERVAL_MINUTES, CODE_NETWORK_ERROR, simulate
from app.main import app as api
from app.scenarios import BASELINE, OFFLINE_LAPTOP, SCENARIO_IDS, simulate_scenario
from app.window import (
    BOOT_CHECK_DELAY_H,
    DOCUMENTED,
    WORKED_CASES,
    checks_per_day,
    interval_for,
    mean_periodic,
    mean_with_boots,
    mean_with_retry,
    simulate_window,
    summary,
    survival,
    window_mean,
    window_percentile,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

client = TestClient(api)

#: The spec's worked table (mean h, p95 h), seeded n = 200,000, delay 0.25 h.
SPEC_TABLE = [
    (12.0, 22.8),
    (8.95, 21.1),
    (11.5, 22.6),
    (22.2, 63.1),
    (14.1, 40.1),
    (11.1, 31.5),
    (7.4, 21.0),
    (3.7, 10.5),
]


def test_the_acceptance_closed_forms():
    assert mean_periodic(24, 0) == 12
    assert mean_periodic(24, 0.3) == pytest.approx(22.29, abs=0.005)
    assert mean_with_boots(24, 1 / 24, 0) == pytest.approx(8.83, abs=0.005)
    assert mean_with_boots(24, 1 / 168, 0) == pytest.approx(11.45, abs=0.01)


def test_the_integral_agrees_with_every_closed_form():
    for T in (4, 8, 12, 24):
        for q in (0.0, 0.1, 0.3, 0.6):
            assert window_mean(T, 0, q, BOOT_CHECK_DELAY_H) == pytest.approx(mean_periodic(T, q), rel=1e-9)
        for rho in (1 / 168, 1 / 24, 3 / 24):
            for d in (0.0, BOOT_CHECK_DELAY_H):
                assert window_mean(T, rho, 0, d) == pytest.approx(mean_with_boots(T, rho, d), rel=1e-9)


def test_the_worked_table_reproduces_within_one_percent():
    for (T, boots, q), (mean, p95) in zip(WORKED_CASES, SPEC_TABLE):
        s = summary(T, boots, q)
        assert s["mean_h"] == pytest.approx(mean, rel=0.01), (T, boots, q)
        assert s["p95_h"] == pytest.approx(p95, rel=0.01), (T, boots, q)


@pytest.mark.parametrize("case", WORKED_CASES)
def test_the_seeded_simulation_agrees_with_the_integral(case):
    T, boots, q = case
    mc = simulate_window(T, boots / 24, q, BOOT_CHECK_DELAY_H, n=50_000, seed=3)
    assert mc["mean"] == pytest.approx(window_mean(T, boots / 24, q), rel=0.01)
    assert mc["p95"] == pytest.approx(window_percentile(0.95, T, boots / 24, q), rel=0.02)
    if q == 0:
        assert mc["max"] <= T


def test_the_simulation_is_seeded():
    a = simulate_window(24, 1 / 24, 0.3, n=2_000, seed=3)
    assert a == simulate_window(24, 1 / 24, 0.3, n=2_000, seed=3)
    assert a != simulate_window(24, 1 / 24, 0.3, n=2_000, seed=4)


def test_shorter_intervals_and_more_boots_never_lengthen_the_mean():
    for q in (0.0, 0.3, 0.6):
        means = [window_mean(T, 1 / 24, q) for T in range(1, 25)]
        assert means == sorted(means), q
        by_boots = [window_mean(24, b / 24, q) for b in (0, 1 / 7, 1, 3)]
        assert by_boots == sorted(by_boots, reverse=True), q
        offline = [window_mean(24, 1 / 24, x) for x in (0.0, 0.1, 0.3, 0.6)]
        assert offline == sorted(offline)


def test_survival_is_a_survival_function():
    for args in [(24, 0, 0.3, 0.25), (24, 1 / 24, 0.0, 0.25), (8, 1 / 24, 0.5, 0.25)]:
        values = [survival(t / 4, *args) for t in range(0, 4 * 200)]
        assert values[0] == 1.0
        assert all(b <= a + 1e-15 for a, b in zip(values, values[1:]))


def test_the_planner():
    plan = interval_for(8, rho=0, q=0.3)
    assert plan["interval_h"] == 8
    assert plan["mean_h"] == pytest.approx(7.43, abs=0.01)
    assert plan["p95_h"] == pytest.approx(21.0, rel=0.01)
    assert plan["checks_per_device_per_day"] == 3
    assert interval_for(4, rho=0, q=0.3)["interval_h"] == 4
    assert interval_for(0.1, rho=0, q=0.3) is None
    assert checks_per_day(1000, 4) == 6000
    assert checks_per_day(1000, 24, 1 / 24) == 2000


def test_the_retry_option_is_named_and_not_claimed():
    assert mean_with_retry(24, 0.3, 2) == pytest.approx(12.6)
    assert DOCUMENTED["retry"].startswith("not documented")
    assert "inference" in DOCUMENTED["boot_check"] or "reading" in DOCUMENTED["boot_check"]


def test_window_modules_are_pure():
    assert_engine_is_pure(window_module)
    assert_engine_is_pure(scenarios_module)


def test_window_endpoints():
    table = client.get("/api/window").json()
    assert len(table["rows"]) == len(WORKED_CASES)
    assert table["traceWorstCaseH"] == 24
    body = client.post("/api/window", json={"intervalH": 24, "bootsPerDay": 1, "offlineShare": 0.3}).json()
    assert body["summary"]["meanH"] == pytest.approx(14.1, rel=0.01)
    assert len(body["meanByIntervalH"]) == 24
    assert client.post("/api/window", json={"offlineShare": 1.0}).status_code == 422


# --- the offline-laptop scenario ------------------------------------------------

PROFILE = TraceProfile(
    phases=[
        "idle", "measure", "send", "compare", "verdict", "tamper",
        "selfreport", "offline", "remeasure", "mismatch", "capture", "notify",
    ],
    anatomy=ANATOMY,
)


def test_offline_trace_invariants():
    assert_trace_invariants(simulate_scenario(OFFLINE_LAPTOP), PROFILE)
    assert_deterministic(lambda: simulate_scenario(OFFLINE_LAPTOP))


def test_the_default_trace_is_the_scenarios_prefix():
    base = simulate()
    trace = simulate_scenario(OFFLINE_LAPTOP)
    n = next(i for i, s in enumerate(base) if s.phase == "remeasure")
    assert [s.model_dump() for s in trace[:n]] == [s.model_dump() for s in base[:n]]


def test_the_offline_check_gives_code_13_and_no_new_verdict():
    trace = simulate_scenario(OFFLINE_LAPTOP)
    off = next(s for s in trace if s.phase == "offline")
    before = trace[off.step - 1]
    assert off.result_code == CODE_NETWORK_ERROR
    assert off.verdicts_issued == before.verdicts_issued
    assert off.measurements_sent == before.measurements_sent
    assert off.off_host_verdict == "pass"  # the stale one; offline is never a pass of its own


def test_one_missed_check_adds_one_interval():
    base = {s.phase: s for s in simulate()}
    off = {s.phase: s for s in simulate_scenario(OFFLINE_LAPTOP)}
    gained = off["notify"].undetected_tamper_minutes - base["notify"].undetected_tamper_minutes
    assert gained == CHECK_INTERVAL_MINUTES
    assert off["notify"].verdicts_decided_on_host == 0
    assert off["notify"].console_alerts == 1


def test_scenario_endpoints():
    assert [s["id"] for s in client.get("/api/scenarios").json()] == SCENARIO_IDS == [BASELINE, OFFLINE_LAPTOP]
    a = client.get("/api/verify").json()
    assert "scenario" not in a
    assert a == client.get("/api/verify?scenario=baseline").json()
    b = client.get(f"/api/verify?scenario={OFFLINE_LAPTOP}").json()
    assert b["scenario"] == OFFLINE_LAPTOP
    assert client.get("/api/verify?scenario=nope").status_code == 404
