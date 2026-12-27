"""DCI-378: the delay-restore and the hour for the leaf upgrade.

Every figure in ``spec_window.md`` is pinned here, checked by Monte Carlo and
recomputed by ``tools/vlt_window_tables.py``, which shares no code with
``app/plan.py`` (it integrates survival functions and searches the cost
instead of using the closed forms and the first-order condition).

Rewrite the frontend fixture with ``WRITE_FIXTURES=1 pytest DellPowerSwitchS5448F``.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import random
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.plan as pl
from app.engine import (
    DELAY_RESTORE_SECONDS,
    INTERCONNECT_PORTS,
    RELOAD_SECONDS,
    UPLINK_PORT_GBPS,
    UPLINK_PORTS,
    simulate,
)
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
REPO = Path(__file__).resolve().parents[3]
FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "plan.json"
M, SD, K = pl.READINESS_MEDIAN_S, pl.READINESS_LOG_SD, pl.KAPPA


def _tool():
    path = REPO / "tools" / "vlt_window_tables.py"
    spec = importlib.util.spec_from_file_location("vlt_window_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TOOL = _tool()
ROWS, BEST = pl.plan()


def _cost(hour: int, d: float, kappa: float = K) -> float:
    mean = pl.DEMAND_HOURS[hour]
    return pl.weighted(*pl.cost_parts(pl.upgrade_excess(mean), mean, d, M, SD), kappa)


# --- purity and inputs ----------------------------------------------------------


def test_the_module_is_pure_and_deterministic():
    assert_engine_is_pure(pl)
    assert pl.answer() == pl.answer()


def test_the_tool_shares_nothing_with_the_backend():
    source = (REPO / "tools" / "vlt_window_tables.py").read_text()
    assert "import app" not in source and "from app" not in source
    assert "sys.path" not in source


def test_the_inputs_are_the_engines_own():
    assert pl.ONE_LEAF_TBPS == (UPLINK_PORTS - INTERCONNECT_PORTS) * UPLINK_PORT_GBPS / 1000 == 2.4
    assert pl.BOTH_LEAVES_TBPS == 4.8
    assert pl.DEFAULT_DELAY_S == DELAY_RESTORE_SECONDS == 90


def test_the_fixed_half_capacity_time_is_read_from_the_trace():
    """The catalog spec took the 300 s reload alone. The trace is at half
    capacity for 425 s: 335 s besides the 90 s timer."""
    half = [s.elapsed_seconds for s in simulate() if s.capacity_percent == 50]
    whole_again = next(
        s.elapsed_seconds for s in simulate()
        if s.elapsed_seconds > half[0] and s.capacity_percent == 100
    )
    assert whole_again - half[0] == 425
    assert pl.FIXED_SINGLE_LEAF_S == 425 - DELAY_RESTORE_SECONDS == 335
    assert pl.FIXED_SINGLE_LEAF_S == RELOAD_SECONDS + 30 + 5


def test_the_tools_typed_constants_are_the_backends():
    assert TOOL.ONE_LEAF == pl.ONE_LEAF_TBPS and TOOL.BOTH == pl.BOTH_LEAVES_TBPS
    assert TOOL.FIXED_S == pl.FIXED_SINGLE_LEAF_S and TOOL.DEFAULT_D == pl.DEFAULT_DELAY_S
    assert (TOOL.CV, TOOL.MEDIAN, TOOL.LOG_SD, TOOL.KAPPA) == (pl.DEMAND_CV, M, SD, K)
    assert (TOOL.D_MIN, TOOL.D_MAX) == (pl.DELAY_MIN_S, pl.DELAY_MAX_S)
    assert (TOOL.SOAK, TOOL.NIGHT) == (pl.SOAK_HOURS, pl.SAME_NIGHT_HOURS)
    for h in pl.HOURS:
        assert TOOL.demand(h) == pytest.approx(pl.DEMAND_HOURS[h], abs=1e-12)


def test_the_demand_curve():
    assert pl.DEMAND_HOURS[15] == pytest.approx(3.2) and pl.DEMAND_HOURS[3] == pytest.approx(0.8)
    assert sum(pl.DEMAND_HOURS) / 24 == pytest.approx(2.0)


# --- Dell's default, priced -------------------------------------------------------


def test_dells_default_under_the_readiness_estimate():
    assert pl.not_ready_probability(90, M, SD) == pytest.approx(0.08826, abs=5e-6)
    assert pl.blackhole_seconds(90, M, SD) == pytest.approx(2.8872, abs=5e-5)
    assert pl.blackhole_seconds(0, M, SD) == pytest.approx(40 * math.exp(0.18))


# --- the catalog spec's own model reproduces ---------------------------------------


def test_the_specs_gross_figures_reproduce():
    """Gross excess (no both-leaves baseline) and 300 s fixed, as written."""
    e15 = pl.excess_rate(3.2, 2.4, 0.30)
    assert e15 * 1000 == pytest.approx(869.93, abs=0.01)
    assert pl.target_probability(e15, 3.2, K) == pytest.approx(0.02719, abs=5e-6)
    d15, clamp, _ = pl.optimal_delay(e15, 3.2, K, M, SD)
    assert (round(d15), clamp) == (127, "none")
    d10, _, _ = pl.optimal_delay(pl.excess_rate(pl.DEMAND_HOURS[10], 2.4, 0.30), pl.DEMAND_HOURS[10], K, M, SD)
    assert round(d10) == 161
    # 339 Tb deferred + 4.6 Tb dropped = 432 weighted at 90 s; 403 at d*.
    at90 = e15 * 390 + K * 0.5 * 3.2 * pl.blackhole_seconds(90, M, SD)
    best = e15 * (300 + d15) + K * 0.5 * 3.2 * pl.blackhole_seconds(d15, M, SD)
    assert (round(e15 * 390), round(at90), round(best)) == (339, 432, 403)
    assert 0.5 * 3.2 * pl.blackhole_seconds(90, M, SD) == pytest.approx(4.62, abs=0.005)


def test_the_tool_reproduces_the_specs_gross_table():
    t = TOOL.tables(gross=True, fixed=300.0)
    r = {row["hour"]: row for row in t["rows"]}
    assert r[15]["d"] == pytest.approx(126.9, abs=0.05) and r[10]["d"] == pytest.approx(161.3, abs=0.05)
    assert r[15]["cost"] == pytest.approx(403.15, abs=0.01)
    assert r[4]["clamp"] == "ceiling" and r[4]["cost"] == pytest.approx(0.0185, abs=1e-4)
    # "About 20,000-fold" is 15:00 against 04:00. Against the best hour it is twice that.
    assert r[15]["cost"] / r[4]["cost"] == pytest.approx(21_800, rel=0.01)
    assert t["best"] == 3 and r[15]["cost"] / r[3]["cost"] == pytest.approx(40_300, rel=0.01)


# --- the model as built -------------------------------------------------------------


def test_the_baseline_both_leaves_would_also_overflow_is_not_charged():
    e_one = pl.excess_rate(3.2, 2.4, 0.30)
    e_both = pl.excess_rate(3.2, 4.8, 0.30)
    assert e_both * 1000 == pytest.approx(43.63, abs=0.01)
    assert pl.upgrade_excess(3.2) == pytest.approx(e_one - e_both)
    assert pl.upgrade_excess(3.2) * 1000 == pytest.approx(826.30, abs=0.01)
    for mean in pl.DEMAND_HOURS:
        assert 0 <= pl.upgrade_excess(mean) <= pl.excess_rate(mean, 2.4, 0.30)


def test_the_pinned_rows():
    peak, ten, three = ROWS[15], ROWS[10], ROWS[3]
    assert peak.delay_restore_s == pytest.approx(128.578, abs=1e-3) and peak.clamp == "none"
    assert peak.p_blackhole == pytest.approx(0.0258217, rel=1e-5)
    assert peak.deferred_tb == pytest.approx(383.0525, abs=1e-3)
    assert peak.blackholed_tb == pytest.approx(1.51761, abs=1e-5)
    assert peak.weighted_cost == pytest.approx(413.4047, abs=1e-3)
    assert peak.default_cost == pytest.approx(443.5654, abs=1e-3)
    assert peak.saving_percent == pytest.approx(6.8, abs=0.01)
    assert ten.delay_restore_s == pytest.approx(161.6, abs=0.05)
    assert (ten.weighted_cost, ten.default_cost) == pytest.approx((123.7186, 164.639), abs=1e-3)
    assert three.clamp == "ceiling" and three.delay_restore_s == 600
    assert three.balance_s == pytest.approx(685.45, abs=0.01)
    assert (three.weighted_cost, three.default_cost) == pytest.approx((0.010301, 23.101152), abs=1e-6)


def test_the_quantile_identity_holds_wherever_the_timer_is_not_clamped():
    free = [r for r in ROWS if r.clamp == "none"]
    assert len(free) == 21
    for r in free:
        mean = pl.DEMAND_HOURS[r.hour]
        excess = pl.upgrade_excess(mean)
        d, _, _ = pl.optimal_delay(excess, mean, K, M, SD)
        assert pl.not_ready_probability(d, M, SD) == pytest.approx(
            pl.target_probability(excess, mean, K), abs=1e-12
        )
        assert abs(r.p_blackhole - r.target_p) < 1e-4


def test_the_cost_is_convex_and_the_timer_is_its_minimum():
    for r in ROWS:
        d = r.delay_restore_s
        if r.clamp == "none":
            assert _cost(r.hour, d - 10) > _cost(r.hour, d) < _cost(r.hour, d + 10)
        grid = [5 + 5 * i for i in range(120)]
        values = [_cost(r.hour, x) for x in grid]
        assert min(values) >= _cost(r.hour, d) - 1e-9
        for a, b, c in zip(values, values[1:], values[2:]):
            assert a - 2 * b + c >= -1e-9, (r.hour, a, b, c)


def test_the_derivative_of_the_blackhole_is_minus_the_tail():
    for d in (20, 60, 90, 128.578, 300):
        h = 1e-3
        slope = (pl.blackhole_seconds(d + h, M, SD) - pl.blackhole_seconds(d - h, M, SD)) / (2 * h)
        assert slope == pytest.approx(-pl.not_ready_probability(d, M, SD), abs=1e-7)


def test_a_quiet_hour_is_held_at_the_ceiling_and_says_so():
    assert [r.hour for r in ROWS if r.clamp == "ceiling"] == [2, 3, 4]
    for r in (ROWS[2], ROWS[3], ROWS[4]):
        assert r.delay_restore_s == pl.DELAY_MAX_S and r.balance_s > pl.DELAY_MAX_S
        assert r.p_blackhole > r.target_p  # the ceiling stops short of the balance
    # No congestion at all: no finite timer balances, and the ceiling is returned.
    assert pl.optimal_delay(0.0, 0.8, K, M, SD) == (pl.DELAY_MAX_S, "ceiling", None)
    assert pl.excess_rate(0.8, 2.4, 0.0) == 0.0


def test_a_cheap_drop_runs_the_timer_to_the_floor():
    e = pl.upgrade_excess(3.2)
    assert pl.optimal_delay(e, 3.2, 0.4, M, SD) == (pl.DELAY_MIN_S, "floor", 0.0)  # 2E/(kD) > 1
    d, clamp, free = pl.optimal_delay(e, 3.2, 0.5165, M, SD)
    assert (d, clamp) == (pl.DELAY_MIN_S, "floor") and 0 < free < pl.DELAY_MIN_S


def test_dells_default_is_never_the_balance_at_this_weight():
    """90 s balances only if a dropped bit is worth 5.85 waiting bits at
    the peak, or less at any other hour."""
    k90 = pl.default_optimal_kappa(pl.upgrade_excess(3.2), 3.2, M, SD)
    assert k90 == pytest.approx(5.851, abs=1e-3)
    d, clamp, _ = pl.optimal_delay(pl.upgrade_excess(3.2), 3.2, k90, M, SD)
    assert (d, clamp) == (pytest.approx(90.0), "none")
    assert all(r.delay_restore_s > 90 for r in ROWS)
    others = [pl.default_optimal_kappa(pl.upgrade_excess(m), m, M, SD) for m in pl.DEMAND_HOURS]
    assert max(others) == pytest.approx(k90)


def test_the_hour():
    assert BEST == 3 and min(ROWS, key=lambda r: r.weighted_cost).hour == 3
    answer = pl.answer()
    assert answer.peak_hour == 15
    # The hour alone, at Dell's timer, buys a factor of 19. The four orders of
    # magnitude need the long timer as well, and rest on the demand tail.
    assert answer.peak_over_best_at_default == pytest.approx(19.2, abs=0.01)
    assert answer.peak_over_best == pytest.approx(40_130, rel=1e-3)
    assert ROWS[3].default_cost / ROWS[3].weighted_cost > 2_000
    # An allowed-hours window is honoured, earliest on a tie.
    assert pl.plan(allowed_hours=(8, 22))[1] == 8
    assert pl.plan(allowed_hours=(9, 10, 11))[1] == 9


def test_the_second_leaf():
    same, twice = pl.plan_pair(ROWS)
    assert (same.hour_b, same.hour_a, same.hours_apart) == (2, 4, 2)
    assert same.weighted_cost == pytest.approx(ROWS[2].weighted_cost + ROWS[4].weighted_cost)
    assert (twice.hour_b, twice.hour_a, twice.hours_apart) == (3, 3, 24)
    assert twice.weighted_cost == pytest.approx(2 * ROWS[3].weighted_cost)
    assert twice.weighted_cost < same.weighted_cost
    # A longer soak pushes the pair apart and never makes it cheaper.
    wider, _ = pl.plan_pair(ROWS, soak_hours=3)
    assert wider.hours_apart >= 4 and wider.weighted_cost >= same.weighted_cost


def test_the_sensitivity_strips():
    answer = pl.answer()
    by_k = {r.kappa: r for r in answer.kappa_strip}
    assert [round(by_k[k].peak_delay_s, 1) for k in pl.KAPPA_STRIP] == [85.3, 106.3, 128.6, 160.4, 186.4]
    assert all(r.best_hour == 3 for r in answer.kappa_strip)
    by_m = {r.median_s: r for r in answer.median_strip}
    # d* scales with the median; the default's risk does not scale, it jumps.
    assert by_m[80.0].peak_delay_s == pytest.approx(2 * by_m[40.0].peak_delay_s, abs=2e-3)
    assert by_m[20.0].peak_delay_s == pytest.approx(by_m[40.0].peak_delay_s / 2, abs=2e-3)
    assert [round(100 * by_m[m].default_p_blackhole, 1) for m in pl.MEDIAN_STRIP] == [0.6, 8.8, 42.2]


# --- the second implementation ------------------------------------------------------


def test_the_tool_agrees_on_every_hour():
    t = TOOL.tables()
    assert t["default_p"] == pytest.approx(pl.not_ready_probability(90, M, SD), rel=1e-9)
    assert t["default_blackhole_s"] == pytest.approx(pl.blackhole_seconds(90, M, SD), rel=1e-6)
    for mine, theirs in zip(ROWS, t["rows"]):
        assert theirs["clamp"] == mine.clamp, mine.hour
        assert theirs["d"] == pytest.approx(mine.delay_restore_s, abs=0.02), mine.hour
        assert theirs["excess_gbps"] == pytest.approx(mine.excess_gbps, rel=1e-5, abs=1e-6)
        assert theirs["cost"] == pytest.approx(mine.weighted_cost, rel=1e-5, abs=2e-6)
        assert theirs["deferred"] == pytest.approx(mine.deferred_tb, rel=1e-4, abs=2e-6)
        assert theirs["dropped"] == pytest.approx(mine.blackholed_tb, rel=1e-4, abs=2e-6)
        assert theirs["default_cost"] == pytest.approx(mine.default_cost, rel=1e-5)
    assert t["best"] == BEST
    same, _ = pl.plan_pair(ROWS)
    assert (t["same_night"]["b"], t["same_night"]["a"]) == (same.hour_b, same.hour_a)
    assert t["same_night"]["cost"] == pytest.approx(same.weighted_cost, rel=1e-4)


@pytest.mark.parametrize("kappa", pl.KAPPA_STRIP)
def test_the_tool_agrees_across_the_weight(kappa):
    mean = pl.DEMAND_HOURS[15]
    d, clamp, _ = pl.optimal_delay(pl.upgrade_excess(mean), mean, kappa, M, SD)
    theirs = TOOL.hour_row(15, kappa=kappa)
    assert theirs["d"] == pytest.approx(d, abs=0.02) and theirs["clamp"] == clamp


# --- Monte Carlo (tests only) -------------------------------------------------------


def _draws(n: int, seed: int, stratified: bool) -> list[float]:
    """n standard normals; stratified puts one uniform in each of n equal slices."""
    from statistics import NormalDist

    rng = random.Random(seed)
    if not stratified:
        return [rng.gauss(0, 1) for _ in range(n)]
    inv = NormalDist().inv_cdf
    return [inv((i + rng.random()) / n) for i in range(n)]


def _mc(values: list[float]) -> tuple[float, float]:
    n = len(values)
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return mean, math.sqrt(var / n)


def test_the_closed_forms_match_a_stratified_monte_carlo_within_one_percent():
    z = _draws(100_000, seed=378, stratified=True)
    ts = [M * math.exp(SD * x) for x in z]
    for d in (90.0, 128.578, 161.6):
        est, _ = _mc([max(0.0, t - d) for t in ts])
        assert est == pytest.approx(pl.blackhole_seconds(d, M, SD), rel=0.01)
        tail = sum(t > d for t in ts) / len(ts)
        assert tail == pytest.approx(pl.not_ready_probability(d, M, SD), rel=0.01)
    s = math.sqrt(math.log(1 + pl.DEMAND_CV**2))
    for hour in (9, 10, 15):
        mean = pl.DEMAND_HOURS[hour]
        rates = [mean * math.exp(s * x - s * s / 2) for x in z]
        est, _ = _mc([max(0.0, r - 2.4) - max(0.0, r - 4.8) for r in rates])
        assert est == pytest.approx(pl.upgrade_excess(mean), rel=0.01)


def test_the_closed_forms_match_a_plain_monte_carlo_within_its_own_error():
    """100,000 independent draws give the 90 s blackhole to about 1.5%, so a
    flat 1% would pass or fail on the seed. Four standard errors is honest."""
    z = _draws(100_000, seed=378, stratified=False)
    ts = [M * math.exp(SD * x) for x in z]
    est, se = _mc([max(0.0, t - 90.0) for t in ts])
    assert 0.01 < se / est < 0.02
    assert abs(est - pl.blackhole_seconds(90, M, SD)) < 4 * se
    s = math.sqrt(math.log(1 + pl.DEMAND_CV**2))
    rates = [3.2 * math.exp(s * x - s * s / 2) for x in z]
    est, se = _mc([max(0.0, r - 2.4) for r in rates])
    assert abs(est - pl.excess_rate(3.2, 2.4, pl.DEMAND_CV)) < 4 * se
    # The whole cost at the peak, simulated: the timer beats 90 s there too.
    def simulated(d: float) -> float:
        waited = pl.upgrade_excess(3.2) * (pl.FIXED_SINGLE_LEAF_S + d)
        return waited + K * 0.5 * 3.2 * _mc([max(0.0, t - d) for t in ts])[0]
    assert simulated(128.578) < simulated(90.0) and simulated(128.578) < simulated(170.0)


# --- the endpoint -------------------------------------------------------------------


def test_the_endpoint_serves_the_plan_and_bounds_its_inputs():
    body = client.get("/api/plan").json()
    assert body == json.loads(pl.answer().model_dump_json(by_alias=True))
    assert len(body["rows"]) == 24 and body["bestHour"] == 3
    assert body["rows"][15]["delayRestoreS"] == pytest.approx(128.578)
    moved = client.get("/api/plan", params={"kappa": 50, "median": 80, "logsd": 0.4}).json()
    assert moved["kappa"] == 50 and moved["readiness"]["medianS"] == 80
    assert moved["rows"][15]["delayRestoreS"] != body["rows"][15]["delayRestoreS"]
    for bad in ({"kappa": 0}, {"median": 0}, {"logsd": 0}, {"logsd": 3}):
        assert client.get("/api/plan", params=bad).status_code == 422


def test_every_estimate_is_labelled_and_only_one_figure_is_dells():
    constants = {c.id: c for c in pl.answer().constants}
    assert [c.id for c in constants.values() if c.basis == "dell"] == ["default-delay"]
    for cid in ("demand", "cv", "readiness", "kappa", "bounds", "soak"):
        assert constants[cid].basis == "estimate"
    assert pl.answer().demand.source == pl.answer().readiness.source == "estimate"


def test_the_note_reads_at_five_levels_and_the_numbers_do_not_move():
    bodies = [client.get("/api/plan", params={"level": n}).json() for n in (1, 2, 3, 4, 5)]
    notes = [b["note"] for b in bodies]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])
    for b in bodies[1:]:
        assert b["rows"] == bodies[0]["rows"]


def test_the_trace_does_not_read_the_plan():
    before = client.get("/api/pair").json()
    client.get("/api/plan", params={"kappa": 5})
    assert client.get("/api/pair").json() == before
    assert all(s.elapsed_seconds == t.elapsed_seconds for s, t in zip(simulate(), simulate()))


def test_the_panel_fixture_is_the_plan():
    """frontend/test/planMarks.test.ts reads this file."""
    want = json.loads(pl.answer().model_dump_json(by_alias=True))
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want


def test_the_readings_in_spec_window_md():
    # The tail level is below 2/kappa, so the timer never falls below the
    # 90th percentile of readiness at kappa = 20.
    floor = M * math.exp(SD * 1.2815515655446004)
    assert floor == pytest.approx(86.3, abs=0.05)
    assert all(r.delay_restore_s > floor and r.target_p < 2 / K for r in ROWS)
    # 90 s balances at the peak for a median of 28 s (the timer scales with it).
    assert M * 90 / ROWS[15].balance_s == pytest.approx(28.0, abs=0.05)
    d, _, _ = pl.optimal_delay(pl.upgrade_excess(3.2), 3.2, K, M * 90 / ROWS[15].balance_s, SD)
    assert d == pytest.approx(90.0, abs=1e-3)
    # The quiet hour's cost hangs on a 3.9-sigma demand excursion.
    s = math.sqrt(math.log(1 + pl.DEMAND_CV**2))
    assert (math.log(2.4 / 0.8) + s * s / 2) / s == pytest.approx(3.89, abs=0.01)
    # Choosing leaf B's hour first and leaf A's second is not the cheapest night.
    greedy = ROWS[3].weighted_cost + ROWS[5].weighted_cost
    assert greedy == pytest.approx(0.1115, abs=1e-3) and greedy > pl.plan_pair(ROWS)[0].weighted_cost
    # The same two upgrades at Dell's 90 s.
    assert ROWS[2].default_cost + ROWS[4].default_cost == pytest.approx(48.6, abs=0.05)
    assert 2 * ROWS[3].default_cost == pytest.approx(46.2, abs=0.05)
