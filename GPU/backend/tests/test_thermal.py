"""DCI-001: die thermal network with leakage and throttling.

The checks are against independent arithmetic: the two-node network's
closed-form step response, its steady state, a separately iterated leakage
fixed point, the backward-Euler limit of an infinite step, and the energy
books."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.engine import analyze, simulate
from app.main import app
from app.models import Power, Thermal, Workload
from app.profiles import PROFILES, THERMAL_SOURCES
from app.thermal import (
    SUBSTEP_SECONDS,
    analyze_thermal,
    books_for,
    heat_watts,
    kernel_cycles,
    leak_watts,
    run,
    steady_die_temp,
    step,
)

HEAVY = dict(N=64, tileSize=32, doubleBuffer=True)  # compute-bound on every die
LIGHT = dict(N=64, tileSize=8)  # closer to memory-bound


def info(name: str, **kw):
    p = PROFILES[name]
    w = Workload(kind="matmul", thermal=True, **kw)
    return analyze_thermal(p, w, analyze(p, w))


# --- limiting cases of the network ----------------------------------------------

def plain_thermal(**kw) -> Thermal:
    base = dict(cooling="air", r_ds=0.2, r_sa=0.5, c_die=15.0, c_sink=120.0,
                t_ambient=25.0, t_throttle=500.0, leak_fraction=0.0)
    base.update(kw)
    return Thermal(**base)


def analytic_two_node(th: Thermal, p: float, t: float) -> tuple[float, float]:
    """Closed-form step response of the linear network from ambient."""
    g1, g2 = 1 / th.r_ds, 1 / th.r_sa
    a = [[-g1 / th.c_die, g1 / th.c_die], [g1 / th.c_sink, -(g1 + g2) / th.c_sink]]
    xs = [p * (th.r_ds + th.r_sa), p * th.r_sa]  # steady state above ambient
    tr, det = a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]
    disc = math.sqrt(tr * tr / 4 - det)
    lams = (tr / 2 + disc, tr / 2 - disc)
    vecs = [(a[0][1], lam - a[0][0]) for lam in lams]
    # x(t) = xs + c1 v1 e^(l1 t) + c2 v2 e^(l2 t), with x(0) = 0
    d0, d1 = -xs[0], -xs[1]
    m = vecs[0][0] * vecs[1][1] - vecs[1][0] * vecs[0][1]
    c1 = (d0 * vecs[1][1] - vecs[1][0] * d1) / m
    c2 = (vecs[0][0] * d1 - d0 * vecs[0][1]) / m
    x = [xs[i] + c1 * vecs[0][i] * math.exp(lams[0] * t) + c2 * vecs[1][i] * math.exp(lams[1] * t)
         for i in range(2)]
    return th.t_ambient + x[0], th.t_ambient + x[1]


def constant(p: float):
    return lambda t: (p, 0.0)


@pytest.mark.parametrize("seconds", [1.0, 5.0, 30.0, 120.0, 400.0])
def test_integrator_matches_the_closed_form_step_response(seconds):
    th = plain_thermal()
    p = 80.0
    t_d = t_s = th.t_ambient
    for _ in range(round(seconds / SUBSTEP_SECONDS)):
        t_d, t_s, _ = step(th, t_d, t_s, SUBSTEP_SECONDS, constant(p))
    want_d, want_s = analytic_two_node(th, p, seconds)
    # backward Euler is first order: error about dt / tau of the swing
    assert t_d == pytest.approx(want_d, abs=0.3)
    assert t_s == pytest.approx(want_s, abs=0.3)


def test_an_infinite_step_lands_on_the_steady_state():
    # A-stability: backward Euler with dt -> infinity is the DC solution
    th = plain_thermal()
    t_d, t_s, _ = step(th, th.t_ambient, th.t_ambient, 1e9, constant(80.0))
    assert t_d == pytest.approx(25.0 + 80.0 * 0.7, abs=1e-4)
    assert t_s == pytest.approx(25.0 + 80.0 * 0.5, abs=1e-4)


def test_zero_power_stays_at_ambient():
    th = plain_thermal()
    assert step(th, 25.0, 25.0, 1.0, constant(0.0))[:2] == pytest.approx((25.0, 25.0))


def test_leakage_doubles_every_doubling_interval_and_sums_to_idle_at_t_ref():
    th = plain_thermal(leak_fraction=0.4, leak_doubling_k=25.0, t_ref=40.0)
    assert leak_watts(th, 10.0, 40.0) == pytest.approx(4.0)
    assert leak_watts(th, 10.0, 65.0) == pytest.approx(8.0)
    assert leak_watts(th, 10.0, 15.0) == pytest.approx(2.0)


def test_idle_power_at_t_ref_is_idle_w():
    th = plain_thermal(leak_fraction=0.4)
    power = Power(idle_w=10.0, lane_w=0.5, byte_w=2.0)
    # a kernel that is all memory and no lanes: heat = idle + memory watts
    p, _ = heat_watts(power, th, 128, 8, (100, 0, 1, False), 1.0, th.t_ref)
    assert p == pytest.approx(10.0 + 2.0 * 8)


def test_the_leakage_fixed_point_matches_an_independent_iteration():
    for name in ("Generic-128", "H100-SXM", "RTX-5090"):
        p = PROFILES[name]
        w = Workload(kind="matmul", **LIGHT)
        books = books_for(p, w, analyze(p, w))
        th = p.thermal
        lanes, bpc = p.total_cores(), p.bandwidth.bytes_per_cycle
        t = th.t_ambient
        for _ in range(500):  # plain fixed-point iteration (contracting here)
            t = th.t_ambient + (th.r_ds + th.r_sa) * heat_watts(p.power, th, lanes, bpc, books, 1.0, t)[0]
        assert steady_die_temp(p.power, th, lanes, bpc, books) == pytest.approx(t, abs=1e-6)
        # and the run settles there when nothing throttles
        samples, _ = run(p.power, th, lanes, bpc, books, 900)
        if all(s["clock"] == 1.0 for s in samples):
            assert samples[-1]["t_die"] == pytest.approx(t, abs=0.05)


def test_runaway_has_no_fixed_point_but_the_governor_holds():
    p = PROFILES["Generic-128"]
    w = Workload(kind="matmul", thermal=True, ambientC=40.0, **HEAVY)
    t = analyze_thermal(p, w, analyze(p, w))
    assert t.steady_t_die is None  # leakage outruns the cooler at full clock
    assert t.peak_t_die <= t.t_throttle + t.hysteresis
    assert t.throttled_fraction > 0.5


# --- energy books and the governor ----------------------------------------------

CASES = [(name, kw) for name in PROFILES for kw in (HEAVY, LIGHT)]


@pytest.mark.parametrize("name,kw", CASES)
def test_energy_balance_closes(name, kw):
    t = info(name, **kw)
    assert abs(t.balance_error) < 1e-3
    assert t.energy_in_joules == pytest.approx(t.energy_out_joules + t.stored_joules, rel=1e-3)
    assert 0 < t.leak_energy_joules < t.energy_in_joules


@pytest.mark.parametrize("name,kw", CASES)
@pytest.mark.parametrize("extra", [0.0, 10.0])
def test_t_die_never_stays_above_the_band_for_more_than_one_state(name, kw, extra):
    p = PROFILES[name]
    w = Workload(kind="matmul", **kw)
    books = books_for(p, w, analyze(p, w))
    th = p.thermal.model_copy(update={"t_ambient": p.thermal.t_ambient + extra})
    _, b = run(p.power, th, p.total_cores(), p.bandwidth.bytes_per_cycle, books, 600)
    assert b["worst_streak"] <= 1


@pytest.mark.parametrize("name,kw", CASES)
def test_ten_degrees_hotter_never_increases_sustained_throughput(name, kw):
    p = PROFILES[name]
    base = info(name, **kw).sustained_vs_burst
    hot = info(name, ambientC=p.thermal.t_ambient + 10.0, **kw).sustained_vs_burst
    assert hot <= base + 1e-9


def test_a_laptop_throttles_where_a_liquid_cooled_sxm_does_not():
    laptop, sxm = info("RTX-4060-Laptop", **HEAVY), info("H100-SXM", **HEAVY)
    # the same normalised load: lanes busy over 90% of the time on both
    assert laptop.duty_compute > 0.9 and sxm.duty_compute > 0.9
    assert laptop.throttled_fraction > 0.2 and laptop.sustained_vs_burst < 0.97
    assert sxm.throttled_fraction == 0.0 and sxm.sustained_vs_burst == 1.0
    assert sxm.peak_t_die < sxm.t_throttle


def test_a_memory_bound_kernel_barely_notices_the_clock():
    # L >> C: halving the clock moves the kernel's time by C, not by half
    assert kernel_cycles(1000, 50, 10, True, 0.5) == 1000
    assert kernel_cycles(1000, 50, 10, False, 0.5) == 1100
    assert kernel_cycles(100, 1000, 10, True, 0.5) == 2010


def test_cooler_kernels_run_cooler():
    for name in PROFILES:
        assert info(name, **LIGHT).peak_t_die <= info(name, **HEAVY).peak_t_die


# --- the trace and the API ------------------------------------------------------

def test_thermal_mode_never_changes_the_trace_or_the_math():
    p = PROFILES["RTX-4060-Laptop"]
    w = Workload(kind="matmul", **HEAVY)
    assert simulate(p, w) == simulate(p, w.model_copy(update={"thermal": True}))
    body = TestClient(app).post("/api/simulate", json={
        "profile": p.model_dump(by_alias=True, mode="json"),
        "workload": {"kind": "matmul", "thermal": True, **HEAVY},
    }).json()
    assert body["trace"][-1]["macDone"] == 64**3 == body["macTotal"]
    plain = TestClient(app).post("/api/simulate", json={
        "profile": p.model_dump(by_alias=True, mode="json"),
        "workload": {"kind": "matmul", **HEAVY},
    }).json()
    assert "thermal" not in plain["summary"]
    assert body["trace"] == plain["trace"]
    t = body["summary"]["thermal"]
    assert len(t["samples"]) == 300 and t["samples"][-1]["t"] == 300


def test_validation():
    with pytest.raises(ValidationError):
        Workload(kind="mlp_step", N=4, thermal=True)
    with pytest.raises(ValidationError):
        Workload(kind="matmul", N=4, thermal=True, gpus=2)
    p = PROFILES["Generic-128"].model_copy(update={"thermal": None})
    res = TestClient(app).post("/api/simulate", json={
        "profile": p.model_dump(by_alias=True, mode="json"),
        "workload": {"kind": "matmul", "N": 4, "thermal": True},
    })
    assert res.status_code == 422


def test_every_thermal_value_is_labelled_an_estimate():
    for name, p in PROFILES.items():
        assert p.thermal is not None
        assert THERMAL_SOURCES[name].startswith("estimate:")


def test_thermal_module_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "thermal.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name == "math" for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level > 0 or node.module == "__future__"
