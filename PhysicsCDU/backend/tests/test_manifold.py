"""DCI-068: the rack manifold as a hydraulic network.

Derivation: ``PhysicsCDU/spec_manifold.md``. Solver: ``app/manifold.py``.
An independent solver (bisection on Δ around a fixed-point sweep, not
Newton) is ``PhysicsCDU/scripts/cdu_manifold_tables.py``; both are held to
the figures the spec printed.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest

from app import engine
from app import manifold as mf
from app.constants import MANIFOLD_CONSTANTS, value as C
from app.engine import simulate
from app.models import Manifold, Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.testing import assert_engine_is_pure

GUIDED = {g.id: g for g in GUIDED_SCENARIOS}
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "cdu_manifold_tables.py"

# The spec's illustrative fluid (its tables are written in it).
RHO, CP, NU = 1030.0, 3900.0, 2.0e-6


def _independent():
    spec = importlib.util.spec_from_file_location("cdu_manifold_tables", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _spec_net(n, kw, pitch, dp_kpa, d, layout, foul=None):
    """A network as the spec's tables build it: Blasius once, at the
    mid-header flow."""
    q = kw * 1000.0 / (RHO * CP * 10.0)
    tot = n * q
    re = (tot / 2.0) / mf.area(d) * d / NU
    h = mf.Header(d, pitch, 0.3, RHO, NU, "fixed", 0.316 * re ** -0.25)
    kb = dp_kpa * 1000.0 / q ** 2
    ks = [kb] * n
    if foul:
        ks[foul[0]] *= foul[1]
    return mf.Network(layout, h, tuple(ks)), q, tot, kb


# --- The spec's worked tables, to 0.5 % ------------------------------------------

CDU_TABLE = [  # branch kPa, header mm, ε, U Q_min/q, far rise K, Z Q_min/q, U power W
    (20, 50, 0.263, 0.953, 10.49, 0.977, 169),
    (20, 65, 0.087, 0.984, 10.17, 0.992, 136),
    (20, 80, 0.036, 0.993, 10.07, 0.997, 126),
    (50, 50, 0.105, 0.980, 10.20, 0.991, 349),
    (50, 65, 0.035, 0.993, 10.07, 0.997, 315),
    (50, 80, 0.015, 0.997, 10.03, 0.999, 306),
]
TRAY_TABLE = [  # header mm, U Q_min/q, Z Q_min/q, U total Δp kPa
    (50, 0.990, 0.995, 53.4),
    (40, 0.976, 0.988, 58.3),
    (32, 0.942, 0.969, 70.6),
    (25, 0.859, 0.917, 104.5),
]


def _close(a, b, rel=0.005):
    return abs(a - b) <= rel * abs(b)


@pytest.mark.parametrize("row", CDU_TABLE, ids=lambda r: f"{r[0]}kPa-{r[1]}mm")
def test_the_cdu_scale_table(row):
    dp, d, eps, u, rise, z, power = row
    net, q, tot, kb = _spec_net(6, 40, 0.30, dp, d / 1000, "direct")
    su = mf.solve(net, "flow", target=tot)
    sz = mf.solve(net._replace(layout="reverse"), "flow", target=tot)
    assert abs(mf.epsilon(mf.header_k(net.header, 1.0), kb, 6) - eps) <= 0.0006
    assert _close(min(su.q) / q, u) and _close(min(sz.q) / q, z)
    assert _close(10.0 * q / su.q[-1], rise)
    assert _close(su.dp * tot, power, 0.01)   # printed to the watt
    # Direct return starves the top bank; reverse return a middle one.
    assert su.q.index(min(su.q)) == 5 and sz.q.index(min(sz.q)) in (2, 3)


@pytest.mark.parametrize("row", TRAY_TABLE, ids=lambda r: f"{r[0]}mm")
def test_the_tray_scale_table(row):
    d, u, z, dp = row
    net, q, tot, _ = _spec_net(18, 6, 2 * 0.04445, 50, d / 1000, "direct")
    su = mf.solve(net, "flow", target=tot)
    sz = mf.solve(net._replace(layout="reverse"), "flow", target=tot)
    assert _close(min(su.q) / q, u) and _close(min(sz.q) / q, z)
    assert _close(su.dp / 1000, dp)


def test_low_pressure_drop_plates_trade_pump_power_for_spread():
    net, q, tot, _ = _spec_net(18, 6, 2 * 0.04445, 10, 0.032, "direct")
    su = mf.solve(net, "flow", target=tot)
    sz = mf.solve(net._replace(layout="reverse"), "flow", target=tot)
    hi, *_ = _spec_net(18, 6, 2 * 0.04445, 50, 0.032, "direct")
    assert _close(min(su.q) / q, 0.778) and _close(min(sz.q) / q, 0.856)
    assert _close(su.dp * tot, 77, 0.01)
    assert _close(mf.solve(hi, "flow", target=tot).dp * tot, 190, 0.01)


def test_the_independent_solver_agrees_with_the_engine_solver():
    ind = _independent().table_rows()
    for row, mine in zip(ind["cdu"], CDU_TABLE):
        net, q, tot, _ = _spec_net(6, 40, 0.30, mine[0], mine[1] / 1000, "direct")
        su = mf.solve(net, "flow", target=tot)
        assert abs(row["u_qmin"] - min(su.q) / q) < 1e-6
        assert abs(row["u_power_w"] - su.dp * tot) < 1e-3
        sz = mf.solve(net._replace(layout="reverse"), "flow", target=tot)
        assert abs(row["z_qmin"] - min(sz.q) / q) < 1e-6
    for row, mine in zip(ind["tray"], TRAY_TABLE):
        assert _close(row["u_qmin"], mine[1]) and _close(row["z_qmin"], mine[2])
        assert _close(row["u_dp_kpa"], mine[3])
    f4, f9 = ind["fouled"]
    assert _close(f4["q2"], 0.544) and _close(f4["others_mean"], 1.091)
    assert _close(f4["rise_k"], 18.4) and _close(f4["dp_kpa"], 62, 0.01)
    assert _close(f9["q2"], 0.374) and _close(f9["rise_k"], 26.7)


# --- Closed forms -----------------------------------------------------------------

def test_discrete_coefficients_are_the_spec_figures():
    assert round(mf.discrete_coefficient("direct", 6), 4) == 0.1923
    assert round(mf.discrete_coefficient("reverse", 6), 4) == 0.0879
    assert round(mf.discrete_coefficient("direct", 18), 4) == 0.2297
    assert round(mf.discrete_coefficient("reverse", 18), 4) == 0.1138
    # ... approaching ¼ and ⅛ in the continuum limit.
    assert abs(mf.discrete_coefficient("direct", 2000) - 0.25) < 1e-3
    assert abs(mf.discrete_coefficient("reverse", 2000) - 0.125) < 1e-3
    assert mf.worst_tap("direct", 6) == 5 and mf.worst_tap("reverse", 6) == 2


@pytest.mark.parametrize("layout", ["direct", "reverse"])
@pytest.mark.parametrize("n", [6, 18])
def test_linear_theory_holds_for_small_epsilon(layout, n):
    """ε ≤ 0.06: the solver's deficit is the discrete coefficient × ε to
    10 %, and the deficit grows slower than linearly beyond."""
    net, q, tot, kb = _spec_net(n, 6, 0.09, 100, 0.040, layout)
    for d in (0.040, 0.050, 0.065):
        net, q, tot, kb = _spec_net(n, 6, 0.09, 100, d, layout)
        eps = mf.epsilon(mf.header_k(net.header, 1.0), kb, n)
        if eps > 0.06:
            continue
        s = mf.solve(net, "flow", target=tot)
        deficit = 1.0 - min(s.q) / q
        assert abs(deficit / eps - mf.discrete_coefficient(layout, n)) \
            <= 0.10 * mf.discrete_coefficient(layout, n), (d, eps)
    big, q, tot, kb = _spec_net(18, 6, 0.09, 100, 0.011, "direct")
    eps = mf.epsilon(mf.header_k(big.header, 1.0), kb, 18)
    deficit = 1.0 - min(mf.solve(big, "flow", target=tot).q) / q
    assert eps > 3 and deficit < 0.5 * mf.discrete_coefficient("direct", 18) * eps


def test_the_spec_linear_check_row():
    net, q, tot, kb = _spec_net(18, 6, 2 * 0.04445, 100, 0.040, "direct")
    eps = mf.epsilon(mf.header_k(net.header, 1.0), kb, 18)
    assert abs(eps - 0.055) < 0.001
    u = (1 - min(mf.solve(net, "flow", target=tot).q) / q) / eps
    z = (1 - min(mf.solve(net._replace(layout="reverse"), "flow",
                          target=tot).q) / q) / eps
    assert abs(u - 0.225) < 0.001 and abs(z - 0.113) < 0.001


def test_one_fouled_branch_in_the_frictionless_limit():
    others, fouled = mf.fouled_branch_split(6, 4.0)
    assert round(others, 3) == 1.091 and round(fouled, 3) == 0.545
    h = mf.Header(0.05, 0.3, 0.3, RHO, NU, scale=0.0)
    net = mf.Network("reverse", h, (1e9,) * 2 + (4e9,) + (1e9,) * 3)
    s = mf.solve(net, "flow", target=6e-3)
    q = 1e-3
    assert all(abs(s.q[i] / q - others) < 1e-9 for i in (0, 1, 3, 4, 5))
    assert abs(s.q[2] / q - fouled) < 1e-9


def test_orifices_equalise_the_split_exactly_and_cost_head():
    net, q, tot, kb = _spec_net(18, 6, 2 * 0.04445, 50, 0.032, "direct")
    ko, star = mf.orifices_for_equal_split(net, q)
    assert ko[17] == 0.0 or min(ko) == 0.0
    assert ko.index(max(ko)) == 0                    # the bottom tray
    assert abs(max(ko) / kb - 0.47) < 0.005
    bal = net._replace(k_branch=tuple(kb + k for k in ko))
    s = mf.solve(bal, "flow", target=tot)
    assert max(abs(x / q - 1.0) for x in s.q) < 1e-9
    assert abs(s.dp / 1000 - 77.6) < 0.05
    assert abs(mf.solve(net, "flow", target=tot).dp / 1000 - 70.6) < 0.05


def test_parallel_pumps_from_curves():
    r = mf.ratio_matching_power_law(0.65)
    assert abs(r - 3.80) < 0.005
    assert abs(mf.parallel_pump_ratio(2, r) - 2 ** 0.65) < 1e-12
    assert abs(mf.parallel_pump_ratio(3, 3.80) - 1.837) < 0.001
    # The fitted law over-promises a third pump by about 11 %.
    assert abs(3 ** 0.65 / mf.parallel_pump_ratio(3, r) - 1.11) < 0.005
    # And the curve closure reproduces the closed form on a quadratic system.
    h = mf.Header(0.05, 0.3, 0.3, RHO, NU, scale=0.0)
    net = mf.Network("direct", h, (6e9,) * 6)
    b = mf.solve(net, "flow", target=1e-3).dp / 1e-6
    h0, a = mf.pump_for(1e-3, b, r)
    q1 = mf.solve(net, "curve", pump=mf.PumpSet(h0, a, 1)).total
    q3 = mf.solve(net, "curve", pump=mf.PumpSet(h0, a, 3)).total
    assert abs(q1 - 1e-3) < 1e-12 and abs(q3 / q1 - mf.parallel_pump_ratio(3, r)) < 1e-9


def test_the_twins_pump_curve_reproduces_its_power_law_at_two_pumps():
    one = engine.twin_pump_curve(1)
    rig = engine.manifold_rig(Manifold())
    design = mf.network(rig, 6, 32.0, [1.0] * 6)
    q = [mf.solve(design, "curve", pump=one._replace(k=k)).total / mf.LPM
         for k in (1, 2, 3)]
    assert abs(q[0] - C("pump_single_flow_lpm")) < 0.01
    # Two pumps within 1 % of k^0.65 (the headers' Blasius friction is not
    # exactly quadratic), three short of it.
    assert abs(q[1] / q[0] - 2 ** 0.65) < 0.01 * 2 ** 0.65
    assert q[2] / q[0] < 0.92 * 3 ** 0.65


# --- Conservation and uniqueness ----------------------------------------------------

def _lcg(seed):
    x = seed
    while True:
        x = (6364136223846793005 * x + 1442695040888963407) % 2 ** 64
        yield (x >> 11) / 2 ** 53


@pytest.mark.parametrize("seed", range(40))
def test_random_networks_converge_to_one_answer(seed):
    """Random K, header and N under each closure: the damped Newton solve
    converges from the equal split and from a lopsided start to the same
    flows (the content function is strictly convex), and the flow closure
    holds to 10⁻⁹."""
    r = _lcg(seed + 1)
    n = 1 + int(next(r) * 24)
    d = 0.01 + 0.08 * next(r)
    h = mf.Header(d, 0.05 + 0.5 * next(r), 2.0 * next(r), RHO, NU,
                  "blasius" if next(r) < 0.5 else "fixed", 0.02)
    ks = tuple(10 ** (8 + 3 * next(r)) for _ in range(n))
    layout = "direct" if next(r) < 0.5 else "reverse"
    net = mf.Network(layout, h, ks)
    tot = (1 + 600 * next(r)) * mf.LPM
    a = mf.solve(net, "flow", target=tot)
    lop = [tot * (i + 1) / sum(range(1, n + 1)) for i in range(n)]
    b = mf.solve(net, "flow", target=tot, start=lop)
    assert abs(math.fsum(a.q) - tot) <= 1e-9 * tot
    assert max(abs(x - y) for x, y in zip(a.q, b.q)) <= 1e-6 * tot
    assert a.residual_pa < 1e-6 and a.iterations <= 50
    # The dp closure at the answer's Δ gives the same flows back.
    c = mf.solve(net, "dp", target=a.dp)
    assert max(abs(x - y) for x, y in zip(a.q, c.q)) <= 1e-5 * tot


def test_a_solve_that_cannot_converge_fails_loudly():
    net, q, tot, _ = _spec_net(18, 6, 0.09, 10, 0.011, "direct")
    with pytest.raises(mf.ManifoldError):
        mf.solve(net, "flow", target=tot, max_iter=1, tol_pa=1e-9)


def test_the_module_is_pure():
    assert_engine_is_pure(mf)


# --- In the engine -------------------------------------------------------------------

def _no_trip(g):
    return simulate(g.scenario)[2].trips == 0


def test_without_a_manifold_no_new_field_is_served():
    trace, _, _ = simulate(Scenario())
    dumped = trace[0].model_dump(by_alias=True)
    assert "bankFlowLpm" not in dumped and "manifoldDpKpa" not in dumped
    assert "manifold" not in Scenario().model_dump(by_alias=True)


@pytest.mark.parametrize("gid", [g.id for g in GUIDED_SCENARIOS
                                 if g.scenario.manifold is None])
def test_a_frictionless_header_reduces_to_the_one_stream_engine(gid):
    """Equal branches and ε = 0: every bank gets the same flow, and the
    trace is today's, field for field, until a bank trips. A tripped bank's
    branch still takes its share of the flow (its quick-disconnects stay
    mated), so after a trip the survivors' own rise is larger than the
    mixed loop rise the one-stream model uses; see spec_manifold.md."""
    g = GUIDED[gid]
    base = simulate(g.scenario)
    sc = g.scenario.model_copy(update={"manifold": Manifold(header_scale=0.0)})
    with_m = simulate(sc)
    first_trip = next((s.t for s in base[0] if s.trips), None)
    for a, b in zip(base[0], with_m[0]):
        if first_trip is not None and a.t >= first_trip:
            break
        da, db = a.model_dump(), b.model_dump()
        assert {k: v for k, v in db.items() if k in da} == da, (gid, a.t)
        if b.bank_flow_lpm is not None and a.groups_online:
            on = [f for f, st in zip(b.bank_flow_lpm, a.bank_status) if st != "absent"]
            assert max(on) - min(on) <= 0.011
    if first_trip is None:
        assert base[2] == with_m[2]


def test_after_a_trip_the_survivors_carry_the_tripped_banks_flow_share():
    g = GUIDED["warm-water-panic"]
    sc = g.scenario.model_copy(update={"manifold": Manifold(header_scale=0.0)})
    trace, _, _ = simulate(sc)
    s = next(s for s in trace if s.trips == 1 and s.groups_online == 5)
    # The tripped bank still has 1/6 of the flow; its outlet is the supply.
    i = s.bank_status.index("tripped")
    assert abs(s.bank_flow_lpm[i] - s.sec_flow_lpm / 6) < 0.02
    assert abs(s.bank_outlet_c[i] - s.sec_supply_c) < 0.011


def test_the_mixed_return_conserves_energy_every_tick():
    for gid in ("half-mated-qd", "why-reverse-return"):
        trace, _, _ = simulate(GUIDED[gid].scenario)
        for s in trace:
            flows = [f for f in s.bank_flow_lpm]
            if sum(flows) <= 0:
                continue
            assert abs(sum(flows) - s.sec_flow_lpm) <= 0.05
            mix = sum(f * t for f, t in zip(flows, s.bank_outlet_c)) / sum(flows)
            assert abs(mix - s.sec_return_c) <= 0.02, (gid, s.t)


def test_the_half_mated_coupling_numbers_the_copy_quotes():
    trace, _, summary = simulate(GUIDED["half-mated-qd"].scenario)
    before, end = trace[299], trace[-1]
    assert max(before.bank_flow_lpm) - min(before.bank_flow_lpm) < 2
    assert abs(end.bank_flow_lpm[2] - 21.1) <= 0.1
    assert all(63 <= end.bank_flow_lpm[i] <= 64.5 for i in (0, 1, 3, 4, 5))
    assert abs(end.bank_flow_lpm[2] / end.sec_flow_lpm * 6 - 0.37) <= 0.005
    assert abs(end.manifold_epsilon - 0.13) <= 0.005
    assert end.hottest_bank == 2 and end.worst_bank == 2
    assert 84.0 <= end.bank_chip_c[2] <= C("chip_target_c")
    assert all(abs(end.bank_chip_c[i] - 65.6) <= 0.15 for i in (0, 1, 3, 4, 5))
    assert end.cap_pct == 93.8 and abs(end.it_load_kw - 225) <= 0.5
    assert abs(240 - end.it_load_kw - 15) <= 0.5 and summary.trips == 0
    gain = [end.bank_flow_lpm[i] / before.bank_flow_lpm[i] - 1 for i in (0, 1, 3, 4, 5)]
    assert all(0.11 <= x <= 0.13 for x in gain)


def test_why_reverse_return_numbers_the_copy_quotes():
    sc = GUIDED["why-reverse-return"].scenario
    u = simulate(sc)[0][-1]
    z = simulate(sc.model_copy(update={"manifold": sc.manifold.model_copy(
        update={"layout": "reverse"})}))[0][-1]
    assert round(u.bank_flow_lpm[0]) == 98 and round(u.bank_flow_lpm[5]) == 36
    assert u.bank_chip_c[5] == 64.05 and u.bank_chip_c[0] == 52.25
    assert u.hottest_bank == 5 and abs(u.manifold_epsilon - 3.55) <= 0.005
    assert round(u.flow_spread_pct) == 110 and round(z.flow_spread_pct) == 53
    assert z.bank_chip_c[2] == z.bank_chip_c[3] == 61.05
    assert z.hottest_bank in (2, 3)
    assert round(z.manifold_dp_kpa - u.manifold_dp_kpa) == 6
    assert round(u.bank_flow_lpm[5] / (u.sec_flow_lpm / 6), 2) == 0.63
    assert round(z.bank_flow_lpm[2] / (z.sec_flow_lpm / 6), 2) == 0.76


def test_curve_closure_holds_the_setpoint_until_the_pumps_cannot():
    base = {"config": {"trayGroups": 6, "pumps": 3}, "durationS": 400,
            "manifold": {"closure": "curve"},
            "events": [{"atS": 200, "action": "fail-pump", "index": 0},
                       {"atS": 200, "action": "fail-pump", "index": 1}]}
    trace, _, _ = simulate(Scenario.model_validate(base))
    assert trace[100].sec_flow_lpm == 340.0 and trace[100].pump_speed_pct < 100
    one = trace[-1]
    # One pump alone on its curve: the calibration's 210 L/min, give or take
    # the coolant temperature's effect on the headers.
    assert abs(one.sec_flow_lpm - C("pump_single_flow_lpm")) < 2
    assert one.pump_speed_pct == 100.0


def test_balancing_orifices_even_out_a_direct_return_rack():
    sc = Scenario.model_validate({"config": {"trayGroups": 6}, "durationS": 60,
                                  "manifold": {"layout": "direct",
                                               "balance": True}})
    s = simulate(sc)[0][-1]
    plain = simulate(sc.model_copy(update={"manifold": sc.manifold.model_copy(
        update={"balance": False})}))[0][-1]
    assert s.flow_spread_pct < 0.1 < plain.flow_spread_pct
    assert s.manifold_dp_kpa > plain.manifold_dp_kpa


def test_every_manifold_constant_is_labelled_and_sourced():
    for k, c in MANIFOLD_CONSTANTS.items():
        assert c.estimated and c.unit and len(c.source) > 40, k
    src = " ".join(c.source for c in MANIFOLD_CONSTANTS.values())
    assert "opencompute.org" in src and "staubli.com" in src
