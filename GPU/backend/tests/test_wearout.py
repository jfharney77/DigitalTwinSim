"""DCI-133: the silicon wear-out ledger and the clock planner (app/wearout.py).

Checked against closed forms (AF = 1 at the reference, Lemma 1's
composition against a direct threshold-shift simulation, the knee), against
the tables DCI-133 computed (re-computed by GPU/scripts/gpu_wear_tables.py
with different numerics), and against the thermal run's own books."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.engine import analyze, simulate
from app.main import app
from app.models import WearPolicy, WearState, Workload
from app.profiles import PROFILES
from app.thermal import analyze_thermal, steady_die_temp
from app.wearout import (
    KERNELS,
    WEAR,
    acceleration,
    damage_rate,
    damage_shares,
    knee,
    life_at,
    nbti_shift,
    nonconvex_points,
    plan,
    reference_t,
    steady_t,
    throughput,
)

client = TestClient(app)
H100 = PROFILES["H100-SXM"]
T_R = reference_t(H100)


# --- the reference state -----------------------------------------------------------

def test_reference_state_is_five_years_with_shares_equal_to_the_weights():
    assert T_R == pytest.approx(77.08, abs=0.01)
    for m in WEAR.values():
        assert acceleration(m, 1.0, T_R, T_R) == pytest.approx(1.0, rel=1e-12)
    assert 1 / damage_rate(1.0, T_R, T_R) == pytest.approx(5.0, rel=1e-12)
    shares = damage_shares(1.0, T_R, T_R)
    assert shares == pytest.approx({m.key: m.weight for m in WEAR.values()}, rel=1e-12)
    assert sum(m.weight for m in WEAR.values()) == pytest.approx(1.0)


def test_newton_steady_state_agrees_with_the_thermal_bisection():
    for name, p in PROFILES.items():
        for kernel, books in KERNELS.items():
            for f in (0.5, 0.9, 1.0, 1.08):
                a = steady_t(p, books, f, p.thermal.t_ambient)
                b = steady_die_temp(p.power, p.thermal, p.total_cores(),
                                    p.bandwidth.bytes_per_cycle, books, f)
                if b is None:
                    assert a is None
                else:
                    assert a == pytest.approx(b, abs=1e-9), (name, kernel, f)


# --- Lemma 1 ---------------------------------------------------------------------------

@pytest.mark.parametrize("ks, dts", [
    ([1.0, 3.0, 0.5], [2.0, 1.0, 5.0]),
    ([0.2, 0.2, 7.0], [10.0, 0.1, 0.3]),
    ([5.0, 1.0, 2.0], [0.01, 100.0, 3.0]),
])
def test_lemma_1_nbti_composition_is_a_miner_sum(ks, dts):
    """dVth(end) = (sum K_i^(1/m) dt_i)^m, so failure at dV_crit is
    sum dt_i / TTF_i = 1 with TTF_i = (dV_crit / K_i)^(1/m)."""
    m = 1 / 6
    direct = nbti_shift(ks, dts, m)
    miner = sum(k ** (1 / m) * dt for k, dt in zip(ks, dts)) ** m
    assert direct == pytest.approx(miner, rel=1e-9)
    crit = direct  # the shift reached is the critical one: damage exactly 1
    assert sum(dt / (crit / k) ** (1 / m) for k, dt in zip(ks, dts)) == pytest.approx(1.0, rel=1e-9)


def test_nbti_effective_exponents_are_divided_by_m():
    nbti = WEAR["NBTI"]
    # voltage exponent beta / m = 21, activation energy Ea / m = 0.72 eV
    assert acceleration(nbti, 1.1, T_R, T_R) == pytest.approx(1.1 ** 21, rel=1e-12)
    assert nbti.volt_exp / nbti.time_exp == pytest.approx(21.0)
    assert nbti.ea_ev / nbti.time_exp == pytest.approx(0.72)


# --- the tables ------------------------------------------------------------------------

@pytest.mark.parametrize("kernel, f, t_die, life", [
    ("compute", 0.8, 58.5, 163.3), ("compute", 0.9, 66.7, 41.7), ("compute", 1.0, 77.1, 5.0),
    ("compute", 1.05, 83.35, 1.02), ("compute", 1.1, 90.5, 0.156), ("memory", 1.0, 58.8, 18.9),
])
def test_life_table_reproduces(kernel, f, t_die, life):
    row = life_at(H100, KERNELS[kernel], f, 35.0, T_R)
    assert row.t_die == pytest.approx(t_die, abs=0.05)
    assert row.life_years == pytest.approx(life, rel=0.005)


def test_boost_is_ruinous_and_tddb_drives_it():
    t = life_at(H100, KERNELS["compute"], 1.1, 35.0, T_R).t_die
    af = {k: acceleration(m, 1.1, t, T_R) for k, m in WEAR.items()}
    assert af["EM"] == pytest.approx(4.1, abs=0.05)
    assert af["TDDB"] == pytest.approx(94, abs=0.5)
    assert af["NBTI"] == pytest.approx(17.8, abs=0.1)
    boosted = life_at(H100, KERNELS["compute"], 1.1, 35.0, T_R).life_years
    assert 1 - boosted / 5.0 == pytest.approx(0.97, abs=0.005)


def test_coolant_matters_as_much_as_clock():
    lives = [life_at(H100, KERNELS["compute"], 1.0, c, T_R).life_years for c in (25, 35, 45)]
    assert lives == pytest.approx([11.25, 5.0, 2.22], abs=0.01)


def test_memory_kernel_knee():
    books = KERNELS["memory"]
    assert knee(books) == pytest.approx(0.4)
    assert throughput(books, 0.4) == pytest.approx(1.0)
    assert throughput(books, 1.0) == pytest.approx(1.0)
    assert throughput(books, 0.39) < 1.0
    assert life_at(H100, books, 0.4, 35.0, T_R).life_years == pytest.approx(7989, rel=0.001)


# --- the planner -----------------------------------------------------------------------

@pytest.fixture(scope="module")
def plan5():
    return plan(H100, WearPolicy().states, 5.0)


def test_planner_reproduces_the_pinned_policy(plan5):
    r = plan5
    assert r["flat_clock"] == pytest.approx(1.0114, abs=1e-3)
    assert r["flat_throughput"] == pytest.approx(1.0069, abs=1e-4)
    assert r["throughput"] == pytest.approx(1.0127, abs=1e-4)
    clocks = [s["clock"] for s in r["states"]]
    assert clocks[:3] == pytest.approx([1.0373, 1.0177, 0.9954], abs=1e-3)
    assert r["life_same_throughput"] == pytest.approx(6.70, abs=0.01)


def test_every_memory_state_sits_at_its_knee(plan5):
    for s in plan5["states"]:
        if s["kernel"] == "memory":
            assert s["clock"] == pytest.approx(0.4, abs=1e-3)
            assert s["clock_same_throughput"] == pytest.approx(0.4, abs=1e-3)


def test_planner_at_seven_years():
    r = plan(H100, WearPolicy().states, 7.0)
    assert r["flat_clock"] == pytest.approx(0.9994, abs=1e-3)
    assert r["flat_throughput"] == pytest.approx(0.9997, abs=1e-4)
    assert r["gain"] == pytest.approx(0.0063, abs=0.0002)


def test_equal_marginal_wear_holds_between_interior_states(plan5):
    """At the optimum, interior states share one ratio g'(f) / D'(f) = lam."""
    from app.wearout import _state_fns

    ratios = []
    for st, s in zip(WearPolicy().states, plan5["states"]):
        if s["kernel"] != "compute":
            continue
        g, d = _state_fns(H100, st, T_R, 5.0)
        f, h = s["clock"], 1e-4
        ratios.append(((g(f + h) - g(f - h)) / (d(f + h) - d(f - h))))
    assert max(ratios) / min(ratios) == pytest.approx(1.0, abs=0.02)
    assert ratios[0] == pytest.approx(plan5["lam"], rel=0.05)


def test_convexity_checked_on_every_profile():
    """D_s(f) is convex for compute-bound kernels on every profile; for the
    memory-bound kernel it breaks only at the knee (the lanes go from waiting
    to busy and the heat's slope drops), which the planner's global grid
    search does not mind."""
    for name, p in PROFILES.items():
        t_ref = reference_t(p)
        if t_ref is None:
            continue
        for kernel, books in KERNELS.items():
            st = WearState(p=1.0, coolant_c=p.thermal.t_ambient, kernel=kernel)
            from app.wearout import _state_fns

            _, d = _state_fns(p, st, t_ref, 5.0)
            bad = nonconvex_points(d, p.thermal.clock_floor, 1.1)
            if kernel == "compute":
                assert bad == [], name
            else:
                assert all(abs(f - knee(books)) <= 0.011 for f in bad), (name, bad)


# --- the ledger over a thermal run ------------------------------------------------------

def _thermal(**kw):
    w = Workload(kind="matmul", N=64, tileSize=32, doubleBuffer=True, thermal=True, **kw)
    return analyze_thermal(H100, w, analyze(H100, w))


def test_ledger_over_the_run():
    t = _thermal(wear=True)
    w = t.wear
    assert w is not None
    assert len(w.sample_rates) == len(t.samples)
    assert sum(w.damage_by_mechanism.values()) == pytest.approx(1.0)
    # the run warms from cold, so it wears less than the steady state
    steady = next(x for x in w.life_if_clock if x.clock == 1.0)
    assert w.life_years_at_run_rate > steady.life_years
    assert [x.clock for x in w.life_if_clock] == [0.8, 0.9, 1.0]
    assert [x.inlet_c for x in w.life_if_coolant] == [25.0, 35.0, 45.0]
    lives = [x.life_years for x in w.life_if_clock]
    assert lives == sorted(lives, reverse=True)
    assert all(m.estimated and m.source for m in w.mechanisms)


def test_wear_off_changes_nothing():
    plain = _thermal()
    assert plain.wear is None
    assert "wear" not in plain.model_dump(by_alias=True)
    worn = _thermal(wear=True)
    assert worn.model_copy(update={"wear": None}) == plain


def test_wear_needs_thermal_and_stays_off_the_echo():
    with pytest.raises(ValidationError):
        Workload(N=4, wear=True)
    dump = Workload(N=4).model_dump(by_alias=True)
    assert not {"wear", "designLifeYears", "pdn", "pdnRampNs", "pdnStretch"} & set(dump)


def test_plan_route():
    r = client.post("/api/wear/plan", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["profile"] == "H100-SXM"
    assert len(body["states"]) == 6
    assert body["nonconvexAt"] and all(abs(f - 0.4) < 0.011 for f in body["nonconvexAt"])
    assert client.post("/api/wear/plan", json={"profile": "nope"}).status_code == 404


def test_trace_is_untouched_by_wear():
    w = Workload(kind="matmul", N=8, tileSize=4, thermal=True)
    assert simulate(H100, w) == simulate(H100, w.model_copy(update={"wear": True}))


def test_wearout_module_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "wearout.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name in ("math", "functools") for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level > 0 or node.module == "__future__"
    assert math.isfinite(T_R)
