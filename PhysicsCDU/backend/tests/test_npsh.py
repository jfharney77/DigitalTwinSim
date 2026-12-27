"""DCI-318: suction pressure, NPSH and sub-atmospheric high points.

``app/npsh.py`` is held three ways: to the DCI-318 spec's own tables (pinned
beside the real figures where they differ), to an independent implementation
that shares no code with it (``tools/cdu_npsh_tables.py``: Antoine instead of
NIST's rows, linear instead of Lagrange density, scans and Euler steps
instead of closed forms), and to the engine's trace. ``spec_npsh.md`` holds
the derivations; its tables are that tool's output and a test here fails if
they drift."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as hs

import app.npsh as N
from app.constants import CONSTANTS, NPSH_CONSTANTS
from app.engine import simulate
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from twinkit.testing import assert_engine_is_pure

REPO = Path(__file__).resolve().parents[3]


def _tool():
    path = REPO / "tools" / "cdu_npsh_tables.py"
    spec = importlib.util.spec_from_file_location("cdu_npsh_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TOOL = _tool()
NUM = TOOL.numbers()
TABLES = N.tables(124.22145328719722, 200.0)


def run(lp=None, events=(), duration=120, **kw):
    body = {"events": list(events), "durationS": duration, **kw}
    if lp is not None:
        body["loopPressure"] = lp
    return simulate(Scenario.model_validate(body))


def test_the_module_is_pure():
    assert_engine_is_pure(N)


def test_every_constant_is_labelled():
    sourced = {"hi_margin_ratio", "hi_margin_min_m", "head_drop_at_npsh3"}
    for name, c in NPSH_CONSTANTS.items():
        assert c.source.strip() and c.blurb.strip() and c.unit, name
        assert c.estimated == (name not in sourced), name
        if c.estimated:
            assert ("estimate" in c.source or "derived" in c.source
                    or "fitted" in c.source or "Raoult" in c.source
                    or "warning line" in c.source), name
    # /api/constants is the table from before this item existed.
    assert not set(NPSH_CONSTANTS) & set(CONSTANTS)


# --- The fluid -------------------------------------------------------------------

def test_water_vapour_pressure_is_nists_rows_and_agrees_with_antoine():
    assert N.p_water_kpa(55.0) == pytest.approx(15.762)
    assert N.p_water_kpa(42.0) == pytest.approx(8.205, abs=0.01)
    for t in range(10, 101, 3):
        assert N.p_water_kpa(t) == pytest.approx(TOOL.p_water(t), rel=0.006), t


def test_raoult_and_its_bound_from_dows_boiling_point():
    assert N.x_water() == pytest.approx(0.9055, abs=0.0005)
    assert N.x_water() == pytest.approx(NUM["xWater"], abs=0.0005)
    # The spec's figures: 7.4, 14.2 and 18.0 kPa.
    for t, spec in ((42.0, 7.4), (55.0, 14.2), (60.0, 18.0)):
        assert N.p_vapour_kpa(t) == pytest.approx(spec, abs=0.1)
        assert N.p_vapour_kpa(t) < N.p_vapour_upper_kpa(t)
    # Dow's printed boiling point puts water's activity coefficient at 1.02,
    # between 1.00 and 1.03: Raoult is low by about 2 %, 0.03 m of NPSH.
    lo, mid, hi = NUM["activity"]
    assert 1.0 < lo < mid < hi < 1.03
    assert mid == pytest.approx(1.018, abs=0.003)
    assert (mid - 1.0) * N.p_vapour_kpa(55.0) / N.kpa_per_m(55.0) < 0.03


def test_the_standard_atmosphere_at_the_specs_altitudes():
    for h, spec in ((0, 101.3), (1600, 83.5), (3000, 70.1)):
        assert N.p_atm_kpa(h) == pytest.approx(spec, abs=0.05)
        assert N.p_atm_kpa(h) == pytest.approx(TOOL.p_atm(h), rel=1e-9)


# --- The spec's first table ----------------------------------------------------------

#: id: (the spec's NPSHa, this module's, the spec's ratio, the flow-squared
#: ratio recomputed, the twin's ratio on the measured shape).
SPEC_TABLE = {
    "design": (22.9, 22.92, 11.5, 11.46, 11.46),
    "warm-altitude": (20.5, 20.61, 10.2, 10.30, 10.30),
    "charge-lost-clean": (5.4, 5.47, 2.7, 2.74, 2.74),
    "charge-lost-loaded": (2.4, 2.45, 1.22, 1.22, 1.22),
    "charge-lost-loaded-pump": (2.4, 2.45, 0.54, 0.54, 0.66),
    "charge-lost-sea-pump": (4.2, 4.24, 0.94, 0.94, 1.14),
    "charge-kept-pump": (17.5, 17.58, 3.9, 3.91, 4.74),
}


def test_the_specs_table_and_where_the_real_figures_differ():
    rows = {c["id"]: c for c in TABLES["cases"]}
    assert set(rows) == set(SPEC_TABLE)
    for cid, (spec_a, a, spec_r, r_sq, r) in SPEC_TABLE.items():
        row = rows[cid]
        assert row["npshaM"] == pytest.approx(a, abs=0.006), cid
        # The spec used ρg = 9.98 kPa/m throughout; Dow's density at 55 °C
        # gives 9.91, which is the 0.11 m on the warm row.
        assert row["npshaM"] == pytest.approx(spec_a, abs=0.12), cid
        assert row["ratioSpec"] == pytest.approx(r_sq, abs=0.011), cid
        assert row["ratioSpec"] == pytest.approx(spec_r, abs=0.11), cid
        assert row["ratio"] == pytest.approx(r, abs=0.011), cid
    # What the measured shape changes: the survivors still cavitate at
    # 1,600 m, and at sea level they do not (the spec's law said 0.94).
    assert rows["charge-lost-loaded-pump"]["ratio"] < 1 < rows["charge-lost-sea-pump"]["ratio"]
    assert rows["charge-lost-sea-pump"]["ratio"] < NPSH_CONSTANTS["npsh_margin_ratio"].value


def test_the_independent_tool_agrees_on_every_table():
    for mine, theirs in zip(TABLES["cases"], NUM["cases"]):
        assert mine["id"] == theirs["id"]
        assert mine["npshaM"] == pytest.approx(theirs["npshaM"], abs=0.02)
        assert mine["npshrM"] == pytest.approx(theirs["npshrM"], abs=0.006)
        assert mine["npshrSpecM"] == pytest.approx(theirs["npshrSpecM"], abs=0.006)
        assert mine["ratio"] == pytest.approx(theirs["ratio"], rel=0.01)
        # Acceptance: the tool reproduces the spec's NPSHa. Within 0.05 m
        # on the spec's own ρg; within 0.12 m on Dow's density.
        assert theirs["npshaSpecRhoM"] == pytest.approx(theirs["specNpshaM"], abs=0.06)
    for mine, theirs in zip(TABLES["onsets"], NUM["onsets"]):
        if theirs["onsetC"] is None:
            assert mine["onsetC"] is None
        else:
            assert mine["onsetC"] == pytest.approx(theirs["onsetC"], abs=0.2)
            assert theirs["onsetC"] == pytest.approx(theirs["spec"], abs=0.75)
    for mine, theirs in zip(TABLES["tank"], NUM["tank"]):
        for a, b in zip(mine["gaugeKpa"], theirs["gaugeKpa"]):
            assert a == pytest.approx(b, rel=0.012)  # small tank: Lagrange here, linear there
    place = {p["label"]: p["suctionKpaAbs"] for p in TABLES["placement"]}
    assert list(place.values()) == pytest.approx(
        [NUM["placement"][k] for k in ("suction150", "discharge150Twin",
                                       "discharge150Spec", "discharge300Spec",
                                       "discharge50Twin")], abs=0.06)
    for mine, theirs in zip(TABLES["survivors"], NUM["survivors"]):
        assert mine["npshrM"] == pytest.approx(theirs["npshrM"], abs=0.006)
        assert mine["npshrQuadraticM"] == pytest.approx(theirs["npshrQuadraticM"], abs=0.006)
        assert mine["speedPct"] == pytest.approx(100 * theirs["speed"], abs=0.06)
    for mine, theirs in zip(TABLES["fittings"], NUM["fittings"]):
        assert mine["heightM"] == pytest.approx(theirs["heightM"], abs=0.02)
    for mine, theirs in zip(TABLES["highPoint"], NUM["highPoint"]):
        assert mine["aboveRoomKpa"] == pytest.approx(theirs["aboveRoomKpa"], abs=0.1)
    for mine, theirs in zip(TABLES["ingress"], NUM["ingress"]):
        # Closed form against 20 ms Euler steps.
        assert mine["airL"] == pytest.approx(theirs["airL"], abs=0.02)
        assert mine["drainS"] == pytest.approx(theirs["drainS"], abs=1.0)
        # Compressible flow is slower early on and drains the same volume.
        assert 0.85 * theirs["airL"] <= theirs["compressibleAirL"] <= theirs["airL"] + 1e-6
    for mine, theirs in zip(TABLES["forecast"], NUM["forecast"]):
        for a, b in zip(mine["years"], theirs["years"]):
            assert (a is None) == (b is None)
            if a is not None:
                assert a == pytest.approx(b, abs=0.2)
    assert TABLES["npshrBepM"] == pytest.approx(NUM["npshrBepM"], abs=0.001)


def test_the_documents_tables_are_the_tools():
    problems = TOOL.check((REPO / "PhysicsCDU" / "spec_npsh.md").read_text(encoding="utf-8"),
                          TOOL.tables(NUM))
    assert not problems, problems


# --- Properties --------------------------------------------------------------------

@settings(max_examples=200, deadline=None)
@given(hs.floats(0, 3000), hs.floats(0, 300), hs.floats(0, 150),
       hs.floats(15, 90), hs.floats(1, 100), hs.floats(1, 60))
def test_available_is_linear_in_charge_and_room_pressure(h, tank, loss, t, dp, dq):
    p = N.p_atm_kpa(h)
    base = N.npsha_m(p, tank, loss, t)
    per_kpa = 1.0 / N.kpa_per_m(t)
    assert N.npsha_m(p, tank + dp, loss, t) - base == pytest.approx(dp * per_kpa, abs=1e-9)
    assert N.npsha_m(p + dq, tank, loss, t) - base == pytest.approx(dq * per_kpa, abs=1e-9)
    assert N.npsha_m(p, tank, loss + dp, t) - base == pytest.approx(-dp * per_kpa, abs=1e-9)


@settings(max_examples=200, deadline=None)
@given(hs.floats(0, 3000), hs.floats(0, 300), hs.floats(0, 150),
       hs.floats(10, 95), hs.floats(0.5, 5))
def test_available_falls_with_temperature_and_altitude(h, tank, loss, t, dt):
    p = N.p_atm_kpa(h)
    # As a pressure the margin always falls with temperature.
    assert N.p_vapour_kpa(t + dt) > N.p_vapour_kpa(t)
    # As a head it falls too once the coolant is warm (30 °C and up, the
    # whole range a rack returns at), for any positive margin.
    if t >= 30.0 and p + tank - loss - N.p_vapour_kpa(t + dt) > 0:
        assert N.npsha_m(p, tank, loss, t + dt) < N.npsha_m(p, tank, loss, t)
    assert N.npsha_m(N.p_atm_kpa(h + 100), tank, loss, t) < N.npsha_m(p, tank, loss, t)


def test_the_specs_monotone_claim_fails_in_a_cold_pressurised_loop():
    """The spec asked for NPSHa falling with temperature everywhere. In
    metres of coolant it does not: the coolant gets lighter as it warms, so
    the same pressure is more head, and near 10 °C in a loop 200 kPa above
    its vapour pressure that outruns the vapour pressure's rise.
    d(NPSHa)/dT < 0 needs p_v'(T) > β (p − p_v)."""
    assert N.npsha_m(101.325, 100.0, 0.0, 11.0) > N.npsha_m(101.325, 100.0, 0.0, 10.0)
    assert N.npsha_m(101.325, 100.0, 0.0, 31.0) < N.npsha_m(101.325, 100.0, 0.0, 30.0)


def test_available_falls_with_the_strainers_load():
    clean = 10.0
    last = math.inf
    for load in (1, 2, 4, 8, 20):
        now = N.npsha_m(101.325, 0.0, N.suction_loss_kpa(load * clean, 340.0), 55.0)
        assert now < last
        last = now


def test_need_rises_with_every_failed_pump():
    """Fewer running pumps: more flow each and no less speed, so the need of
    each survivor never falls (``spec_npsh.md`` section 4 has the proof)."""
    from app.strainer import flow_factor

    for setpoint in range(200, 401, 10):
        for load in (1.0, 2.0, 4.0, 8.0, 20.0):
            for banks in (1, 3, 5, 6):
                needs, speeds, flows = [], [], []
                for alive in (3, 2, 1):
                    q, n = N.survivor_point(alive, float(setpoint),
                                            flow_factor(load, alive, banks))
                    needs.append(N.npshr_m(q, n))
                    speeds.append(n)
                    flows.append(q)
                assert flows == sorted(flows) and speeds == sorted(speeds)
                assert needs[0] < needs[1] < needs[2], (setpoint, load, banks)
    assert NUM["monotoneWorstStepM"] > 0


def test_the_measured_curve_refuses_the_pure_quadratic():
    curve = NUM["curve"]
    # Floor plus quadratic fits Fristam's eleven readings to 0.05 ft; a pure
    # quadratic misses by over 2 ft.
    assert curve["worstResidualFt"] < 0.06 < 2.0 < curve["pureQuadWorstResidualFt"]
    assert curve["growth60to90"] == pytest.approx(1.44, abs=0.01)
    assert curve["floorShare"] == pytest.approx(
        NPSH_CONSTANTS["npshr_floor_share"].value, abs=0.002)
    # The design point is the spec's on both laws, and the quadratic is the
    # larger one above it.
    q3 = 340.0 / 3
    assert N.npshr_m(q3, N.design_speed()) == pytest.approx(2.0)
    assert N.npshr_quadratic_m(q3) == pytest.approx(2.0)
    assert N.npshr_quadratic_m(170.0) == pytest.approx(4.5)      # the spec's
    q2, n2 = N.survivor_point(2, 340.0)
    assert (q2, n2) == (pytest.approx(164.77, abs=0.01), 1.0)    # the engine's
    assert N.npshr_quadratic_m(q2) == pytest.approx(4.23, abs=0.005)
    assert N.npshr_m(q2, n2) == pytest.approx(3.71, abs=0.005)


def test_speed_scaling_obeys_the_affinity_laws():
    """NPSH3(Q, n) = n² g(Q/n): scaling flow and speed together scales the
    need by the square."""
    for q in (60.0, 113.0, 170.0, 210.0):
        for n in (0.5, 0.8, 1.0):
            assert N.npshr_m(q * n, n) == pytest.approx(n * n * N.npshr_m(q, 1.0))


# --- The tank ---------------------------------------------------------------------------

def test_boyle_on_the_specs_tank():
    # The spec, with β = 5e-4 /K on 150 L: 159, 168, 180 and 170, 190, 220.
    got = [N.tank_gauge_kpa(150, 25, 150, t) for t in (32, 42, 55)]
    assert got == pytest.approx([158.7, 167.5, 181.5], abs=0.06)
    assert got == pytest.approx([159, 168, 180], abs=1.6)
    got = [N.tank_gauge_kpa(150, 12, 150, t) for t in (32, 42, 55)]
    assert got == pytest.approx([170, 190, 220], abs=6)
    # The twin's own 200 L loop gains more.
    assert N.tank_gauge_kpa(150, 25, 200, 42) == pytest.approx(173.9, abs=0.06)
    # At fill temperature it reads the fill; with no gas, room pressure.
    assert N.tank_gauge_kpa(150, 25, 200, 20) == pytest.approx(150)
    assert N.tank_gauge_kpa(150, 25, 200, 60, gas_fraction=0.0) == 0.0
    # An undersized tank runs into the relief valve.
    assert N.tank_gauge_kpa(150, 2, 200, 60) == NPSH_CONSTANTS["tank_relief_kpa_g"].value


# --- The engine ----------------------------------------------------------------------------

GUIDED = next(g for g in GUIDED_SCENARIOS if g.id == "lost-charge-at-altitude")


def test_the_guided_scenario_walks_the_three_faults():
    trace, log, summary = simulate(GUIDED.scenario)
    line = NPSH_CONSTANTS["npsh_margin_ratio"].value
    assert all(s.npsh_ratio > line for s in trace[:120])
    assert all(1.0 < s.npsh_ratio < line for s in trace[120:300])
    assert all(s.npsh_ratio < 1.0 and s.cavitating for s in trace[300:])
    assert not any(s.cavitating for s in trace[:300])
    # Every number the answer quotes.
    a, b, c, d = trace[59], trace[119], trace[299], trace[-1]
    assert (a.tank_kpa_g, a.npsha_m, a.npshr_m, a.npsh_ratio) == (182.15, 23.91, 2.0, 11.955)
    assert (b.tank_kpa_g, b.npsha_m, b.npsh_ratio) == (0.0, 5.55, 2.773)
    assert round(a.npsha_m - b.npsha_m, 1) == 18.4
    assert round(b.room_kpa_abs - b.high_point_kpa_abs, 1) == 24.9
    assert (c.suction_kpa_abs, c.npsha_m, c.npshr_m, c.npsh_ratio) == (38.52, 2.52, 2.17, 1.163)
    assert round(b.suction_kpa_abs - c.suction_kpa_abs) == 30
    assert (d.npshr_m, d.npshr_quadratic_m, d.npsh_ratio, d.sec_flow_lpm,
            d.npsh_limited_lpm) == (3.47, 3.76, 0.92, 303.1, 303.1)
    assert summary.trips == 0 and summary.capped_seconds == 0
    # The same run without the pressure model: 311 L/min and 0.3 K cooler.
    plain = GUIDED.scenario.model_copy(update={"loop_pressure": None})
    t2, _, _ = simulate(plain)
    assert t2[-1].sec_flow_lpm == 310.8
    assert round(d.chip_temp_c - t2[-1].chip_temp_c, 1) == 0.3
    # The log names the cause of each step.
    text = {e.t: e.message for e in log if "margin" in e.message or "cavitating" in e.message}
    assert "after the strainer loading" in text[120]
    assert "after pump 1 failing" in text[300] and "cavitating" in text[300]
    assert any(e.t == 60 and "below room pressure" in e.message for e in log)


def test_a_cavitating_pump_holds_the_flow_where_need_meets_supply():
    trace, _, _ = simulate(GUIDED.scenario)
    s = trace[-1]
    loss = N.suction_loss_kpa(40.0 * (s.sec_flow_lpm / 340) ** 2, s.sec_flow_lpm)
    have = N.npsha_m(s.room_kpa_abs, 0.0, loss, trace[-2].sec_return_c)
    need = N.npshr_m(s.sec_flow_lpm / 2, 1.0)
    assert have == pytest.approx(need, abs=0.01)
    # The independent bisection on the flow lands on the same place.
    assert s.sec_flow_lpm == pytest.approx(NUM["scenario"]["breakoffLpm"], abs=0.5)
    assert NUM["scenario"]["demandLpm"] == pytest.approx(310.8, abs=0.05)
    # The heat ledger does not care why the flow fell.
    for st in trace:
        assert st.it_load_kw == pytest.approx(st.heat_removed_kw + st.storage_kw, abs=0.02)


def test_swapping_the_tee_changes_nothing_else():
    """The tank-placement result, on the twin's own pump head (124 kPa on
    five banks), and on the spec's 250 kPa."""
    a, _, _ = run({"tankFillKpaG": 150})
    b, _, _ = run({"tankFillKpaG": 150, "tankLocation": "discharge"})
    for x, y in zip(a, b):
        dx, dy = x.model_dump(), y.model_dump()
        differ = {k for k in dx if dx[k] != dy[k]}
        assert differ <= {"suction_kpa_abs", "npsha_m", "npsh_ratio",
                          "high_point_kpa_abs"}, differ
    # One pump head lower, less the strainer and suction pipe.
    assert a[-1].suction_kpa_abs - b[-1].suction_kpa_abs == pytest.approx(124.22 - 15.0, abs=0.02)
    # With the twin's head the spec's 150 kPa tank does not cavitate.
    assert not any(s.cavitating for s in b) and b[-1].npsh_ratio == pytest.approx(6.85, abs=0.01)
    # The spec's own arithmetic, with its 250 kPa head: below zero absolute.
    assert N.suction_kpa_abs(101.325, 150.0, "discharge", 15.0, 250.0) - 15.0 == pytest.approx(-13.7, abs=0.05)
    assert N.suction_kpa_abs(101.325, 300.0, "discharge", 15.0, 250.0) - 15.0 == pytest.approx(136.3, abs=0.05)
    # At a closed system's typical fill (30 to 70 kPa, ANSI/HI 9.6.1) and
    # 1,600 m, the swap alone is the difference between cavitating on every
    # running step and a ratio of 5.
    lp = {"siteAltitudeM": 1600, "tankFillKpaG": 50}
    good, _, _ = run(lp)
    bad, _, _ = run({**lp, "tankLocation": "discharge"})
    assert all(s.cavitating for s in bad) and not any(s.cavitating for s in good)
    assert all(s.high_point_below_room for s in bad)
    assert not any(s.high_point_below_room for s in good)
    assert good[-1].npsh_ratio == pytest.approx(6.03, abs=0.01)


def test_the_top_of_the_rack_with_the_pumps_stopped():
    stop = [{"atS": 20, "action": "utility-loss", "value": 120}]
    env = {"ups": ["facility_pumps"]}
    lost, _, _ = run({"chargeLost": True}, stop, 40, environment=env)
    kept, _, _ = run({}, stop, 40, environment=env)
    s, k = lost[-1], kept[-1]
    assert s.pumps_alive == 0 and s.npsh_ratio is None and s.cavitating is False
    assert s.high_point_below_room is True
    assert s.room_kpa_abs - s.high_point_kpa_abs == pytest.approx(24.9, abs=0.3)
    assert k.high_point_below_room is False
    assert k.high_point_kpa_abs - k.room_kpa_abs > 120
    # With the charge lost the top is below the room while running too: the
    # spec expected friction to cover it, and nothing in this loop does.
    assert lost[5].pumps_alive == 3 and lost[5].high_point_below_room is True
    # A top level with the tee never is.
    flat, _, _ = run({"chargeLost": True, "highPointM": 0}, (), 10)
    assert not any(x.high_point_below_room for x in flat)


def test_nothing_changes_without_the_opt_in():
    base, log0, sum0 = run(None, [{"atS": 30, "action": "fail-pump", "index": 0}])
    # The tank events are ignored by a run that does not model the tank.
    same, log1, sum1 = run(None, [{"atS": 30, "action": "fail-pump", "index": 0},
                                  {"atS": 40, "action": "lose-tank-charge"},
                                  {"atS": 50, "action": "restore-tank-charge"}])
    assert [s.model_dump() for s in base] == [s.model_dump() for s in same]
    assert [e.message for e in log0] == [e.message for e in log1] and sum0 == sum1
    dumped = base[0].model_dump(by_alias=True)
    assert not {"npshaM", "suctionKpaAbs", "tankKpaG", "cavitating", "roomKpaAbs"} & set(dumped)
    assert "loopPressure" not in Scenario().model_dump(by_alias=True)
    # A healthy modelled loop reports and does not interfere.
    on, _, _ = run({}, [{"atS": 30, "action": "fail-pump", "index": 0}])
    keep = set(base[0].model_dump())
    for x, y in zip(base, on):
        dy = y.model_dump()
        assert x.model_dump() == {k: dy[k] for k in keep if k in dy} | {
            k: v for k, v in x.model_dump().items() if k not in dy}
    digest = hashlib.sha256(json.dumps(
        [s.model_dump(by_alias=True) for s in simulate(Scenario())[0]],
        sort_keys=True).encode()).hexdigest()
    assert len(digest) == 64


def test_the_strainer_events_are_set_strainer_by_another_name():
    a, _, _ = run({}, [{"atS": 10, "action": "load-strainer"},
                       {"atS": 60, "action": "clean-strainer"}])
    b, _, _ = run({}, [{"atS": 10, "action": "set-strainer", "value": 4},
                       {"atS": 60, "action": "set-strainer", "value": 1}])
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]
    assert a[30].strainer_dp_kpa == 40.0 and a[-1].strainer_dp_kpa == 10.0


def test_recharging_the_tank_ends_the_cavitation():
    events = GUIDED.scenario.model_dump(by_alias=True)["events"] + [
        {"atS": 400, "action": "restore-tank-charge"}]
    trace, log, _ = simulate(GUIDED.scenario.model_copy(update={
        "events": Scenario.model_validate({"events": events}).events}))
    assert trace[399].cavitating and not trace[401].cavitating
    assert trace[-1].npsh_limited_lpm is None and trace[-1].sec_flow_lpm == 310.8
    assert any("no longer cavitating" in e.message for e in log)


# --- The deep parts ---------------------------------------------------------------------------

def test_a_fitting_goes_first_only_high_up_or_at_low_flow():
    rows = {r["label"]: r["heightM"] for r in TABLES["fittings"]}
    top = 2.5
    assert rows["Clean strainer, design flow"] == pytest.approx(3.12, abs=0.01)
    assert rows["Clean strainer, design flow"] > top
    assert rows["Strainer at 4×, design flow"] > top
    assert rows["Clean strainer, 60 % flow"] == pytest.approx(1.12, abs=0.01)
    assert rows["Clean strainer, 60 % flow"] < top
    # σ at a bank's quick-disconnect at the design flow is far above 2.
    assert N.fitting_sigma(101.3, 55.0, 60.0) > 40
    assert N.velocity_head_kpa(60.0, 25.4, 55.0) == pytest.approx(1.97, abs=0.01)


def test_air_drawn_in_follows_the_closed_form():
    got = N.air_ingress(300, 1600, 0.0, 2.5, 45)
    assert got.drain_s == pytest.approx(161.3, abs=0.2)
    assert got.air_l == pytest.approx(got.column_l) == pytest.approx(8.68, abs=0.01)
    # √u falls linearly: half the drain time leaves a quarter of the head.
    half = N.air_ingress(got.drain_s / 2, 1600, 0.0, 2.5, 45)
    assert half.head_left_m == pytest.approx(2.5 / 4, rel=1e-6)
    assert half.air_l == pytest.approx(0.75 * got.column_l, rel=1e-6)
    # A tank holding more than the column's head lets nothing in.
    assert N.air_ingress(300, 0, 30.0, 2.5, 45) == N.Ingress(0.0, None, 0.0, 0.0)
    # A wider vent is proportionally quicker.
    assert N.air_ingress(1, 0, 0, 2.5, 45, 1.6).drain_s == pytest.approx(
        N.air_ingress(1, 0, 0, 2.5, 45, 0.8).drain_s / 2)
    assert N.head_factor_with_gas(0.0) == 1.0 and N.head_factor_with_gas(0.08) == 0.0
    assert N.head_factor_with_gas(0.04) == pytest.approx(0.5)


def test_the_precharge_forecast():
    rows = {r["label"]: r["years"] for r in TABLES["forecast"]}
    # At the design point room pressure alone keeps the margin: no date.
    assert rows["Design, sea level, three pumps"] == [None, None, None]
    hard = rows["1,600 m, strainer at 4×, 55 °C, three pumps"]
    assert hard == pytest.approx([57.1, 22.8, 11.4], abs=0.15)
    # Inversely proportional to the loss rate.
    assert hard[0] * 0.02 == pytest.approx(hard[2] * 0.10, rel=0.01)
    failed = rows["Same, one pump failed"]
    assert all(f < h for f, h in zip(failed, hard))
    assert N.gas_fraction_after(10, 0.05) == pytest.approx(math.exp(-0.5))


def test_the_route_serves_the_tables():
    from fastapi.testclient import TestClient

    from app.main import app

    body = TestClient(app).get("/api/npsh").json()
    assert set(body["constants"]) == set(NPSH_CONSTANTS)
    assert [c["id"] for c in body["cases"]] == list(SPEC_TABLE)
    assert body["cases"] == TABLES["cases"]
    assert body["placement"][1]["headKpa"] == 124.2
