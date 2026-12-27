"""Full-trace invariants for the CDU engine — the spec's scenarios as
pytest acceptance criteria, plus the conservation identity in the house
style (IR7000's heat balance, here across two liquid loops)."""

from __future__ import annotations

import math

import pytest

from app.anatomy import ANATOMY
from app.constants import value as C
from app.engine import DT, pump_flow_lpm, simulate
from app.models import (
    CduConfig,
    Environment,
    Scenario,
    SimEvent,
    Workload,
)
from app.presets import (
    FULL_RACK,
    FULL_TILT,
    HALF_RACK,
    IDLE,
    NO_SPARE,
    PANIC,
    STANDARD,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

# Component values are rounded independently, so identity checks allow
# worst-case rounding.
ROUND_TOL = 0.5


def run(scenario: Scenario):
    return simulate(scenario)


# Scenario-driven: no step index or phase order to check, but the tick has to
# advance and the same scenario has to give the same trace. The conservation
# identities below are this app's own.
PROFILE = TraceProfile(no_phases="per-tick physics trace: one state per timestep, no narrative phases", anatomy=ANATOMY, painted=("region_temps",), clock="t")


def test_trace_invariants():
    s = Scenario(config=STANDARD, workload=FULL_TILT)
    assert_trace_invariants(run(s)[0], PROFILE)
    assert_deterministic(lambda: run(s))


# --- The identities -------------------------------------------------------
#
# Hand-written fluid and model properties, deliberately NOT read from
# ``app.constants``. The engine derives its return temperatures by dividing
# heat by ṁ·cp, so a test that multiplies back with the engine's own cp, ρ
# and unit conversion cancels them and can only ever compare the heat with
# itself. Each side below is rebuilt from the trace's reported fields and
# these literals, so a wrong property, a dropped /60 or a drifted exchanger
# term in the engine shows up as a mismatch. Changing one of these numbers
# in ``constants.py`` is therefore a two-place edit, on purpose.
# The rack coolant: Dow's typical properties for 30 % propylene glycol by
# volume (Form No. 180-01314-1019, page 3), written out here row by row
# rather than read from twinkit.fluids, and interpolated by the one
# polynomial through the five rows. The engine reads the same table every
# tick at the supply temperature it reports (DCI-125).
DOW_30V_ROWS = (       # °C, kg/m³, kJ/(kg·K)
    (10.0, 1033.71, 3.821),
    (40.0, 1019.56, 3.903),
    (65.0, 1004.26, 3.972),
    (90.0, 985.77, 4.041),
    (120.0, 959.35, 4.123),
)


def _through_rows(col: int, t: float) -> float:
    total = 0.0
    for i, row in enumerate(DOW_30V_ROWS):
        term = row[col]
        for j, other in enumerate(DOW_30V_ROWS):
            if j != i:
                term *= (t - other[0]) / (row[0] - other[0])
        total += term
    return total


def coolant_kj_per_l_k(t: float) -> float:
    """ρ·cp of the rack coolant at t °C, kJ/(L·K). Held at the end rows
    outside the table's 10 to 120 °C, as the engine holds it."""
    t = min(max(t, 10.0), 120.0)
    return _through_rows(1, t) / 1000.0 * _through_rows(2, t)


WATER_CP = 4.186       # kJ/(kg·K)
WATER_RHO = 0.998      # kg/L
BANK_KW = 40.0         # one tray bank at 100% utilization, uncapped
BANK_IDLE = 0.08       # idle heat as a fraction of full
HX_UA0 = 47.4          # kW/K, clean, at design flows
HX_SPLIT = (0.55, 0.40, 0.05)  # secondary film, primary film, wall
HX_EXP = 0.65
SEC_FLOW_NOM = 340.0   # L/min
FAC_RATE_DESIGN = 220.0 / 6.0  # kW/K: rated heat at the design rise


def loop_kj_per_k(t: float) -> float:
    """Coolant inventory plus plate pack: 814.7 kJ/K at 32 °C."""
    return 200 * coolant_kj_per_l_k(t) + 40 * 0.5


R_CHIP = 0.5           # K per kW of bank heat at nominal flow
R_CHIP_COND = 0.6
R_CHIP_EXP = 0.8
DEW_MARGIN = 2.0

# Rounding budget, worst case at 240 kW: two temperatures rounded to 0.01 K
# on a 22.4 kW/K stream (0.22 kW), flow rounded to 0.1 L/min (0.04 kW), cap
# rounded to 0.1% (0.12 kW). A 1% error anywhere is 2 kW or more at load.
BALANCE_TOL_KW = 0.5

FOULED = Environment(facility_supply_c=40, hx_fouling_pct=340)
STARVE = [SimEvent(at_s=60, action="set-facility-supply", value=40),
          SimEvent(at_s=120, action="set-facility-flow-cap", value=18)]
BALANCE_CASES = [
    (Scenario(config=HALF_RACK, workload=FULL_TILT), 100),
    (Scenario(config=STANDARD, workload=FULL_TILT), 100),
    (Scenario(config=FULL_RACK, workload=FULL_TILT), 100),
    (Scenario(config=STANDARD, workload=IDLE), 10),
    # Capping, tripping, a starved branch, a fouled exchanger and a
    # flow-short loop must balance too.
    (Scenario(config=FULL_RACK, workload=FULL_TILT, events=STARVE,
              duration_s=1200), 100),
    (Scenario(config=PANIC, workload=FULL_TILT, events=STARVE,
              duration_s=1200), 100),
    (Scenario(config=FULL_RACK, workload=FULL_TILT, environment=FOULED), 100),
    (Scenario(config=NO_SPARE, workload=FULL_TILT,
              events=[SimEvent(at_s=300, action="fail-pump", index=0)]), 100),
]


def load_heat_kw(s, util_pct: float, cap_pct: float) -> float:
    """IT heat from the load: banks online × bank heat × the IRC's cap.

    ``cap_pct`` is the cap in force while this tick's heat was produced.
    The engine decides the cap at the end of a tick, so a state reports the
    cap the *next* tick runs under; callers pass the previous state's."""
    per_bank = BANK_KW * (BANK_IDLE + (1.0 - BANK_IDLE) * util_pct / 100.0)
    return s.groups_online * per_bank * cap_pct / 100.0


def secondary_heat_kw(s) -> float:
    """Rack loop: reported flow × ρ × cp × the measured supply/return rise."""
    return (s.sec_flow_lpm / 60.0 * coolant_kj_per_l_k(s.sec_supply_c)
            * (s.sec_return_c - s.sec_supply_c))


def primary_heat_kw(s) -> float:
    """Facility loop: reported flow × ρ × cp × the measured rise."""
    return (s.fac_flow_lpm / 60.0 * WATER_RHO * WATER_CP
            * (s.fac_return_c - s.fac_supply_c))


def exchanger_heat_kw(s) -> float:
    """Heat the plates pass between the two reported inlet temperatures,
    by the counterflow effectiveness-NTU relations written out here."""
    c_s = s.sec_flow_lpm / 60.0 * coolant_kj_per_l_k(s.sec_supply_c)
    c_p = s.fac_flow_lpm / 60.0 * WATER_RHO * WATER_CP
    if c_s <= 0 or c_p <= 0:
        return 0.0
    sec, pri, wall = HX_SPLIT
    resistance = (sec * (s.sec_flow_lpm / SEC_FLOW_NOM) ** -HX_EXP
                  + pri * (c_p / FAC_RATE_DESIGN) ** -HX_EXP
                  + wall + s.fouling_pct / 100.0) / HX_UA0
    c_min, c_max = min(c_s, c_p), max(c_s, c_p)
    ntu, cr = 1.0 / resistance / c_min, c_min / c_max
    if abs(1.0 - cr) < 1e-6:
        eps = ntu / (1.0 + ntu)
    else:
        x = math.exp(-ntu * (1.0 - cr))
        eps = (1.0 - x) / (1.0 - cr * x)
    return eps * c_min * (s.sec_return_c - s.fac_supply_c)


def chip_steady_c(s) -> float:
    """Where the silicon is heading: supply + half the loop rise + the cold
    plate's flow-dependent resistance times one bank's heat."""
    r = R_CHIP * (R_CHIP_COND + (1.0 - R_CHIP_COND)
                  * (SEC_FLOW_NOM / s.sec_flow_lpm) ** R_CHIP_EXP)
    return (s.sec_supply_c + (s.sec_return_c - s.sec_supply_c) / 2.0
            + s.it_load_kw / s.groups_online * r)


def assert_heat_balance(scenario: Scenario, util_pct: float) -> None:
    """The ledger, each term computed its own way, on every tick:

    * IT heat == rack-loop ṁ·cp·ΔT;
    * facility-loop ṁ·cp·ΔT == the heat crossing the exchanger, which is
      also what the ε-NTU relations give for the reported flows and inlets;
    * IT heat == exchanger heat + storage, and the storage summed over the
      run is the loop's heat capacity times how far the supply moved.
    """
    trace, _, summary = run(scenario)
    joules_kwh = 0.0
    stored_kj = 0.0
    guard_lifted = False
    cap_in_force = 100.0
    for i, s in enumerate(trace):
        q_load = load_heat_kw(s, util_pct, cap_in_force)
        cap_in_force = s.cap_pct
        q_sec = secondary_heat_kw(s)
        q_fac = primary_heat_kw(s)
        assert abs(q_sec - q_load) <= BALANCE_TOL_KW, (
            f"t={s.t}: rack loop carries {q_sec:.2f} kW, load is {q_load:.2f}")
        assert abs(s.it_load_kw - q_load) <= BALANCE_TOL_KW, f"t={s.t}"
        # Facility side. Its flow is rounded to 0.1 L/min, which matters
        # when the valve is nearly shut, so the tolerance scales with it.
        fac_tol = BALANCE_TOL_KW + (
            s.heat_removed_kw * 0.06 / s.fac_flow_lpm if s.fac_flow_lpm else 0)
        assert abs(q_fac - s.heat_removed_kw) <= fac_tol, (
            f"t={s.t}: facility loop carries {q_fac:.2f} kW, exchanger "
            f"passes {s.heat_removed_kw:.2f}")
        # The exchanger's own rate equation, between the reported inlets.
        if s.fac_flow_lpm >= 20:
            drive = s.sec_return_c - s.fac_supply_c
            hx_tol = fac_tol + s.heat_removed_kw * 0.02 / drive
            q_hx = exchanger_heat_kw(s)
            assert abs(q_hx - s.heat_removed_kw) <= hx_tol, (
                f"t={s.t}: ε-NTU gives {q_hx:.2f} kW, trace says "
                f"{s.heat_removed_kw:.2f}")
        # The ledger closes: nothing is created or lost between the loops.
        assert abs(s.it_load_kw - s.heat_removed_kw - s.storage_kw) <= 0.02, (
            f"t={s.t}")
        # Silicon's steady target, rebuilt from the chain.
        if s.groups_online and s.sec_flow_lpm > 0:
            assert abs(chip_steady_c(s) - s.chip_steady_c) <= 0.04, (
                f"t={s.t}: chain gives {chip_steady_c(s):.2f}, trace says "
                f"{s.chip_steady_c:.2f}")
        if i + 1 < len(trace):
            stored_kj += s.storage_kw * DT
            nxt = trace[i + 1]
            # The condensation guard lifts the supply without being charged
            # to the ledger (MODEL.md); such a run is not checked for it.
            if nxt.sec_supply_c <= nxt.sec_supply_c - nxt.dew_margin_c + (
                    DEW_MARGIN + 0.011):
                guard_lifted = True
        joules_kwh += q_sec / 3600.0
    # The run's energy, integrated from the rack loop's own flow and rise.
    # Tolerance: the per-tick temperature rounding (≤ 0.26 kW) could all
    # lean one way, so allow it on every tick — 0.07 kWh over 900 s, against
    # the 0.5 kWh a 1% error makes on a 200 kW run.
    assert abs(joules_kwh - summary.delivered_kwh) <= (
        0.26 * len(trace) / 3600.0), (joules_kwh, summary.delivered_kwh)
    # Stored heat is real heat: what the ledger says went into the coolant
    # is the loop's heat capacity integrated over the supply's change (the
    # capacity follows the coolant's temperature, so the integral, not a
    # product). Tolerance: the two end temperatures (0.01 K each on
    # 815 kJ/K) and 0.005 kW a tick.
    if not guard_lifted and all(s.sec_flow_lpm > 0 for s in trace):
        t0, t1 = trace[0].sec_supply_c, trace[-1].sec_supply_c
        n = 200
        held = sum(loop_kj_per_k(t0 + (t1 - t0) * (k + 0.5) / n)
                   for k in range(n)) * (t1 - t0) / n
        m_end = max(loop_kj_per_k(t0), loop_kj_per_k(t1))
        assert abs(stored_kj - held) <= (
            m_end * 0.02 + 0.005 * len(trace)), (stored_kj, held)


def test_heat_balance_both_loops_every_tick():
    """THE identity. On every tick IT heat == ṁ·cp·ΔT on the rack loop, and
    ṁ·cp·ΔT on the facility loop == the heat crossing the exchanger == IT
    heat less what the coolant inventory is storing. Once the loop has
    settled the storage is zero and the three numbers a CDU exists to make
    equal are equal. Each side is computed independently from the trace's
    own fields (see the literals above)."""
    for scenario, util_pct in BALANCE_CASES:
        assert_heat_balance(scenario, util_pct)
    # Settled: the three are equal, to rounding.
    for scenario, util_pct in BALANCE_CASES[:3]:
        last = run(scenario)[0][-1]
        assert abs(last.storage_kw) <= 0.01
        assert abs(primary_heat_kw(last) - last.it_load_kw) <= BALANCE_TOL_KW
        assert abs(secondary_heat_kw(last) - last.it_load_kw) <= BALANCE_TOL_KW
    # The storage term must actually have been exercised, both ways.
    starved = run(BALANCE_CASES[5][0])[0]
    assert max(s.storage_kw for s in starved) > 50
    assert min(s.storage_kw for s in starved) < -20


def test_heat_balance_holds_with_the_facility_valve_saturated():
    """Wide open against a starved branch, the facility water leaves with
    far more than its design rise, and still carries exactly what crosses
    the plates."""
    trace, _, _ = run(Scenario(
        config=FULL_RACK, workload=FULL_TILT, duration_s=1500,
        environment=Environment(facility_supply_c=40, facility_flow_pct=18)))
    last = trace[-1]
    assert last.fac_valve_saturated and last.fac_valve_pct == 18.0
    assert last.fac_dt_c > 3 * 6.0
    assert abs(primary_heat_kw(last) - last.heat_removed_kw) <= BALANCE_TOL_KW
    assert abs(last.heat_removed_kw - last.it_load_kw) <= 0.1


def test_one_operating_point_by_hand():
    """The rated point, worked on paper. The scenario is six banks at 91%
    utilization (240 × (0.08 + 0.92 × 0.91) = 220.1 kW), 340 L/min of
    coolant, 17 °C water and a 15 °C setpoint, so the valve is wide open
    and the supply settles at 20.0 °C.

    Dow's 30 % table at 20 °C: ρ = 1.02950 kg/L, cp = 3.8482 kJ/(kg·K),
    3.9617 kJ/(L·K). C_s = 340/60 × 3.9617 = 22.45 kW/K (was 22.39 on the
    old 1.04 × 3.8); C_p = 220/6 = 36.67 kW/K; C_r = 0.612; NTU =
    47.4/22.45 = 2.111; ε = (1 − e^(−0.819)) / (1 − 0.612 e^(−0.819)) =
    0.7657. Rack-loop rise 220.1/22.45 = 9.81 K; return − facility supply =
    220.1/(0.7657 × 22.45) = 12.81 K; approach 12.81 − 9.81 = 3.0 K.
    Facility rise 220.1/36.67 = 6.0 K, and 36.67 kW/K of water is
    36.67/4.186/0.998 × 60 = 526.6 L/min."""
    cfg = CduConfig(tray_groups=6, pumps=3, min_supply_c=15)
    last = run(Scenario(config=cfg, workload=Workload(util_pct=91)))[0][-1]
    assert abs(last.it_load_kw - 220.1) <= 0.05
    assert last.fac_valve_saturated
    assert abs(last.sec_supply_c - 20.0) <= 0.01
    assert abs(coolant_kj_per_l_k(20.0) - 3.9617) <= 0.0001
    assert abs((last.sec_return_c - last.sec_supply_c) - 9.81) <= 0.02
    assert abs(last.approach_c - 3.0) <= 0.1
    assert abs(last.hx_effectiveness - 0.7657) <= 0.001
    assert abs(last.hx_ntu - 2.111) <= 0.005
    assert abs(last.fac_flow_lpm - 526.6) <= 0.2
    assert abs(last.fac_dt_c - 6.0) <= 0.02
    assert abs(last.hot_end_gap_c - (12.81 - 6.0)) <= 0.05
    # The LMTD cross-check: UA = Q ÷ LMTD of the four reported temperatures.
    lmtd = ((last.hot_end_gap_c - last.approach_c)
            / math.log(last.hot_end_gap_c / last.approach_c))
    assert abs(last.heat_removed_kw / lmtd / 47.4 - 1.0) <= 0.01


def test_the_default_run_by_hand():
    """Five banks flat out on 17 °C water with the 32 °C setpoint: the valve
    throttles. Dow's table at 32 °C gives 3.9733 kJ/(L·K), so C_s =
    340/60 × 3.9733 = 22.52 kW/K and 200 kW ÷ 22.52 = 8.88 K of rack-loop
    rise: the coolant returns at 40.88 °C (40.93 on the old 1.04 × 3.8).
    Silicon = 32 + 8.88/2 + 40 × 0.5 = 56.44 °C."""
    last = run(Scenario(config=STANDARD, workload=FULL_TILT))[0][-1]
    assert last.it_load_kw == 200.0 and last.heat_removed_kw == 200.0
    assert last.sec_supply_c == 32.0 and not last.fac_valve_saturated
    assert abs(coolant_kj_per_l_k(32.0) - 3.9733) <= 0.0001
    assert abs(last.sec_return_c - 40.88) <= 0.01
    assert abs(last.chip_temp_c - 56.44) <= 0.02
    assert 20 <= last.fac_valve_pct <= 30
    # Throttled: the facility water leaves hot, close under the coolant
    # return, and never above it.
    assert last.fac_return_c < last.sec_return_c
    assert last.fac_dt_c > 15


@pytest.mark.parametrize("name", [
    "cp_pg25",          # rack-loop term: return = supply + Q/(ṁ·cp)
    "rho_pg25",         # rack-loop mass flow (same effect as a dropped /60)
    "cp_water",         # facility-loop term
    "rho_water",        # facility-loop volume flow
    "hx_ua0_kw_per_k",  # heat-exchanger term: ε from NTU = UA/C_min
    "flow_nominal_lpm",  # the cold plate's and the exchanger's flow ratio
    "r_chip_k_per_kw",  # the cold plate
    "loop_volume_l",    # the storage term
    "group_kw",         # the load itself
])
def test_heat_balance_fails_on_a_one_percent_error(monkeypatch, name):
    """The balance test has teeth: nudge any one term the engine uses by 1%
    and it must fail. Before November 2026 it could not, because it divided
    the engine's own algebra back out with the engine's own constants."""
    import app.engine as engine_module

    def skewed(key: str) -> float:
        return C(key) * (1.01 if key == name else 1.0)

    monkeypatch.setattr(engine_module, "C", skewed)
    with pytest.raises(AssertionError):
        for scenario, util_pct in BALANCE_CASES:
            assert_heat_balance(scenario, util_pct)


@pytest.mark.parametrize("name", [
    "hx_split_primary", "hx_split_secondary", "hx_film_exponent"])
def test_the_exchanger_check_catches_a_wrong_flow_law(monkeypatch, name):
    """The flow law's shares and exponent move UA only through the film
    terms, and where the facility stream is C_min at high NTU the
    effectiveness barely responds to UA, so a 1% nudge can hide inside the
    rounding budget. A 10% error in any of them must not."""
    import app.engine as engine_module

    def skewed(key: str) -> float:
        return C(key) * (1.10 if key == name else 1.0)

    monkeypatch.setattr(engine_module, "C", skewed)
    with pytest.raises(AssertionError):
        for scenario, util_pct in BALANCE_CASES:
            assert_heat_balance(scenario, util_pct)


def test_the_balance_helper_passes_unperturbed_inside_the_negative_harness(
        monkeypatch):
    """Control for the test above: the same monkeypatch with a factor of
    1.0 passes, so the failures are the 1%, not the patching."""
    import app.engine as engine_module

    monkeypatch.setattr(engine_module, "C", lambda key: C(key) * 1.0)
    for scenario, util_pct in BALANCE_CASES:
        assert_heat_balance(scenario, util_pct)


# --- The exchanger in the loop ----------------------------------------------

def settled(**kw):
    """Last state of a long steady run. Keyword arguments: banks, util,
    flow, pumps, fac, flow_pct, fouling, setpoint."""
    cfg = CduConfig(tray_groups=kw.get("banks", 6), pumps=kw.get("pumps", 3),
                    flow_setpoint_lpm=kw.get("flow", 340),
                    min_supply_c=kw.get("setpoint", 15))
    env = Environment(facility_supply_c=kw.get("fac", 17),
                      facility_flow_pct=kw.get("flow_pct", 100),
                      hx_fouling_pct=kw.get("fouling", 0))
    return run(Scenario(config=cfg, workload=Workload(util_pct=kw.get("util", 100)),
                        environment=env, duration_s=2400))[0][-1]


def test_rated_point_approach_is_inside_the_published_range():
    """220 kW, 340 L/min, branch wide open: 3.0 ± 0.1 K, inside the 2–5 K
    real liquid-to-liquid CDUs are specified at."""
    last = settled(util=91)
    assert abs(last.approach_c - 3.0) <= 0.1
    assert 2.0 <= last.approach_c <= 5.0


def test_approach_rises_with_heat_at_fixed_flows():
    a = [settled(util=u).approach_c for u in (20, 40, 60, 80, 100)]
    assert all(y > x for x, y in zip(a, a[1:])), a


def test_approach_falls_as_facility_flow_rises():
    a = [settled(flow_pct=p).approach_c for p in (20, 30, 50, 75, 100)]
    assert all(y < x for x, y in zip(a, a[1:])), a


def test_fouling_never_lowers_the_approach():
    a = [settled(fouling=f).approach_c for f in (0, 25, 50, 100, 200, 400)]
    assert all(y > x for x, y in zip(a, a[1:])), a


def test_chip_rise_falls_as_coolant_flow_rises():
    """More coolant flow cools the silicon, through the loop rise and the
    cold plate, even though the exchanger's approach gets slightly worse."""
    states = [settled(flow=f) for f in (200, 250, 300, 340, 400)]
    rise = [s.chip_temp_c - s.fac_supply_c for s in states]
    assert all(y < x for x, y in zip(rise, rise[1:])), rise
    approach = [s.approach_c for s in states]
    assert all(y > x for x, y in zip(approach, approach[1:])), approach


def test_losing_a_pump_lowers_the_approach_and_still_heats_the_silicon():
    """The reversal the old lump could not show: with one pump the coolant
    is the much smaller stream, effectiveness rises and the approach falls.
    The harm is on the rack side: loop rise and cold plate."""
    two = settled(banks=5, pumps=2, flow=340)     # 329.5 L/min
    one_flow = pump_flow_lpm(1, 340)[0]
    one = settled(banks=5, pumps=2, flow=int(one_flow))  # what one pump gives
    assert one.sec_flow_lpm == 210.0
    assert one.approach_c < two.approach_c
    assert one.hx_effectiveness > two.hx_effectiveness
    assert one.chip_temp_c > two.chip_temp_c + 4.0
    assert one.r_chip_k_per_kw > two.r_chip_k_per_kw
    assert (one.sec_return_c - one.sec_supply_c) > (
        two.sec_return_c - two.sec_supply_c) + 4.0


def test_the_valve_holds_the_setpoint_until_it_runs_out_of_travel():
    """Supply-temperature control: on cool water the supply sits on the
    setpoint and the valve position carries the information. Past the
    point where facility + wide-open approach exceeds the setpoint the
    valve is saturated and the supply floats."""
    for fac in (8, 17, 25, 28):
        s = settled(fac=fac, setpoint=32)
        assert abs(s.sec_supply_c - 32.0) <= 0.01 and not s.fac_valve_saturated
    pcts = [settled(fac=f, setpoint=32).fac_valve_pct for f in (8, 17, 25, 28)]
    assert all(y > x for x, y in zip(pcts, pcts[1:])), pcts
    hot = settled(fac=40, setpoint=32)
    assert hot.fac_valve_saturated and hot.fac_valve_pct == 100.0
    assert abs(hot.sec_supply_c - (40 + hot.approach_c)) <= 0.02
    assert 3.0 <= hot.approach_c <= 3.6


def test_no_temperature_cross_on_any_tick():
    """A counterflow exchanger cannot have the facility water leave hotter
    than the coolant arrives, or the coolant leave colder than the water
    arrives. Checked through steps, starvation, trips and recovery."""
    events = STARVE + [
        SimEvent(at_s=700, action="set-facility-flow-cap", value=100),
        SimEvent(at_s=900, action="set-facility-supply", value=12),
        SimEvent(at_s=1000, action="set-fouling", value=300),
    ]
    for cfg in (FULL_RACK, PANIC, NO_SPARE):
        trace, _, _ = run(Scenario(config=cfg, workload=FULL_TILT,
                                   duration_s=1300, events=events))
        for s in trace:
            if s.fac_flow_lpm > 0:
                assert s.fac_return_c <= s.sec_return_c + 0.011, f"t={s.t}"
                assert s.hx_out_c >= s.fac_supply_c - 0.011, f"t={s.t}"
                assert s.approach_c >= -0.011 and s.hot_end_gap_c >= -0.011


def test_the_loop_lag_is_the_stored_heat_and_matches_the_constant():
    """A step with the valve wide open relaxes with τ = M ÷ (ε·C_min).
    At the design point (a 20 °C supply) that is 812.3 kJ/K ÷ 17.19 kW/K
    ≈ 47 s, the figure
    ``tau_loop_s`` records; a starved branch is slower."""
    cfg = CduConfig(tray_groups=6, pumps=3, min_supply_c=15)

    def time_constant(flow_pct: float) -> float:
        env = Environment(facility_supply_c=17, facility_flow_pct=flow_pct)
        trace, _, _ = run(Scenario(
            config=cfg, workload=Workload(util_pct=91), environment=env,
            duration_s=3000,
            events=[SimEvent(at_s=1500, action="set-facility-supply", value=27)]))
        start, end = trace[1500].sec_supply_c, trace[-1].sec_supply_c
        level = start + (end - start) * (1.0 - math.exp(-1.0))
        return next(s.t for s in trace if s.t > 1500
                    and s.sec_supply_c >= level) - 1500

    tau = time_constant(100)
    assert abs(tau - C("tau_loop_s")) <= 3, tau
    assert abs(tau - loop_kj_per_k(20.0) / (0.7657 * 22.45)) <= 3
    assert time_constant(20) > 2 * tau


def test_condensation_floor_holds_on_every_tick():
    """The condensation guard is a hard constraint: supply ≥ dew point +
    margin, always — including while events move the dew point."""
    s = Scenario(
        config=CduConfig(tray_groups=1, pumps=3), workload=IDLE,
        environment=Environment(facility_supply_c=17, dew_point_c=20),
        duration_s=600,
        events=[
            SimEvent(at_s=200, action="set-min-supply", value=24),
            SimEvent(at_s=400, action="set-dew-point", value=23),
        ],
    )
    trace, log, _ = run(s)
    margin = C("dew_margin_c")
    dew = 20.0
    for st in trace:
        if st.t >= 400:
            dew = 23.0
        assert st.sec_supply_c >= dew + margin - 0.01, f"t={st.t}"
    # The valve must actually be holding the floor at idle (the scenario's
    # point), first for the setpoint and then for the dew point.
    assert any(st.floor_active for st in trace)
    assert any("supply setpoint" in e.message.lower() for e in log)
    # After the humid air arrives, the floor is dew+2, over the 24 °C ask.
    assert abs(trace[-1].sec_supply_c - 25) <= 0.01
    # A real exchanger would deliver this idle bank coolant within a kelvin
    # of the 17 °C water; the floor is what stops it.
    assert trace[-1].sec_supply_steady_c == 25.0
    assert trace[-1].fac_valve_pct < 5


def test_the_dew_floor_binds_in_ordinary_operation():
    """With a 3 K exchanger, 17 °C water would supply a full rack at about
    20 °C. On a humid day (dew point 20 °C) the guard, not the operator's
    15 °C setpoint and not the exchanger, sets the supply at 22 °C."""
    cfg = CduConfig(tray_groups=6, pumps=3, min_supply_c=15)
    dry = run(Scenario(config=cfg, workload=FULL_TILT))[0][-1]
    assert dry.fac_valve_saturated and 20.0 <= dry.sec_supply_c <= 20.5
    humid = run(Scenario(config=cfg, workload=FULL_TILT,
                         environment=Environment(dew_point_c=20)))
    last = humid[0][-1]
    assert last.sec_supply_c == 22.0 and last.floor_active
    assert any("condensation guard" in e.message for e in humid[1])


def test_silicon_runs_where_published_figures_put_it():
    """Plausibility: at full tilt and nominal flow the hottest silicon sits
    20 K above its local coolant (inside the 9–31 K that published
    cold-plate resistances give a ~1 kW package), the trip and target sit
    inside the published 83–95 °C, and on the warmest water Dell states the
    C7000 accepts (40 °C) a full rack runs in the 60s, where liquid-cooled
    GPUs on warm water are reported to run."""
    assert abs(C("r_chip_k_per_kw") * C("group_kw") - 20.0) < 1e-9
    assert 9.0 <= C("r_chip_k_per_kw") * C("group_kw") <= 31.0
    assert 83.0 <= C("chip_trip_c") <= 95.0
    assert C("chip_target_c") < C("chip_trip_c")
    for cfg in (STANDARD, FULL_RACK):
        last = run(Scenario(config=cfg, workload=FULL_TILT))[0][-1]
        mean_coolant = (last.sec_supply_c + last.sec_return_c) / 2.0
        assert abs((last.chip_temp_c - mean_coolant) - 20.0) <= 0.05
    warm = settled(fac=40, setpoint=32)
    assert 60.0 <= warm.chip_temp_c <= 75.0, warm.chip_temp_c
    # NVIDIA's 45 °C warm-water figure is a coolant supply temperature;
    # 40 °C facility water plus this exchanger stays under it.
    assert warm.sec_supply_c < 45.0


def test_acceptance_size_the_cdu():
    """Capacity shows in the valve, not the thermometer. On 17 °C water
    every bank fits: six banks move 240 kW, past the 220 kW class, with the
    supply held at 32 °C, silicon 27 K under the IRC's target, and the
    facility valve under a third open. Each bank costs under a kelvin of
    silicon (half the extra loop rise) and about four points of valve. A
    healthy branch carries the full rack uncapped on any water the model
    accepts."""
    chips, valves = [], []
    for groups in range(1, 7):
        cfg = CduConfig(tray_groups=groups, pumps=3)
        trace, _, summary = run(
            Scenario(config=cfg, workload=FULL_TILT, duration_s=900)
        )
        assert trace[-1].cap_pct == 100.0, f"{groups} banks must not cap"
        assert summary.capped_seconds == 0 and summary.trips == 0
        assert trace[-1].sec_supply_c == 32.0
        chips.append(trace[-1].chip_temp_c)
        valves.append(trace[-1].fac_valve_pct)
    per_bank = [b - a for a, b in zip(chips, chips[1:])]
    assert all(0.8 <= d <= 1.0 for d in per_bank), per_bank
    assert abs(chips[-1] - 57.4) <= 0.1, chips[-1]
    assert C("chip_target_c") - chips[-1] >= 27.0
    assert all(b > a for a, b in zip(valves, valves[1:])), valves
    assert abs(valves[-1] - 29.0) <= 0.5 and abs(valves[2] - 16.7) <= 0.5

    for fac in (30, 40, 45):
        trace, _, summary = run(
            Scenario(config=FULL_RACK, workload=FULL_TILT, duration_s=1500,
                     environment=Environment(facility_supply_c=fac))
        )
        last = trace[-1]
        assert summary.capped_seconds == 0 and summary.trips == 0
        assert last.fac_valve_saturated
        # Past the 220 kW class the wide-open branch runs over its 6 K rise.
        assert 6.3 <= last.fac_dt_c <= 6.7
    assert abs(last.chip_temp_c - 73.6) <= 0.1  # 45 °C water


# The warm day. Until December 2026 this model's exchanger was a lump with
# a 31 K approach, and warm water alone (30 °C) capped the coordinated rack
# and cascaded the uncoordinated one. With a counterflow exchanger that
# runs a 3 K approach, the warmest water Dell states the C7000 accepts is
# absorbed with 16 K to spare; the policies part company when the facility
# branch is starved on top of it.
WARM_ONLY = [SimEvent(at_s=120, action="set-facility-supply", value=40)]
WARM_AND_STARVED = [
    SimEvent(at_s=120, action="set-facility-supply", value=40),
    SimEvent(at_s=480, action="set-facility-flow-cap", value=17),
]


def test_warm_water_alone_is_absorbed_by_either_policy():
    """17 → 40 °C water on a full rack. The valve goes wide open, the
    supply floats to 43.3 °C and silicon stops at 68.6 °C: no caps, no
    trips, and the two policies give the same trace."""
    runs = {}
    for cfg in (FULL_RACK, PANIC):
        trace, _, summary = run(Scenario(
            config=cfg, workload=FULL_TILT, duration_s=900, events=WARM_ONLY))
        assert summary.trips == 0 and summary.capped_seconds == 0
        assert all(s.groups_online == 6 for s in trace)
        assert abs(summary.peak_chip_c - 68.6) <= 0.1, summary.peak_chip_c
        assert abs(trace[-1].sec_supply_c - 43.3) <= 0.1
        runs[cfg.policy] = (summary.delivered_kwh,
                            [s.chip_temp_c for s in trace])
    assert runs["coordinated"] == runs["uncoordinated"]


def test_acceptance_warm_water_day_coordinated_sheds_gracefully():
    """40 °C water and then a facility branch starved to 17% of its design
    flow, on a full rack: caps engage, every bank stays online, and silicon
    never reaches the firmware trip line."""
    trace, log, summary = run(
        Scenario(
            config=FULL_RACK, workload=FULL_TILT, duration_s=1800,
            events=WARM_AND_STARVED,
        )
    )
    assert summary.trips == 0
    assert all(s.groups_online == 6 for s in trace), "every bank stays up"
    assert summary.peak_chip_c < C("chip_trip_c"), (
        "the IRC must keep silicon under the tray firmware's own trip"
    )
    assert not trace[479].capping, "the warm water alone sheds nothing"
    after = trace[-1]
    assert after.capping and 80.0 <= after.cap_pct <= 86.0, after.cap_pct
    # What the starved branch required: about 42 kW of 240, a sixth.
    assert 36.0 <= 240.0 - after.heat_removed_kw <= 48.0
    assert abs(after.storage_kw) <= 0.1, "settled"
    assert any("shedding" in e.message.lower() for e in log)
    # The mechanism: the starved water is the small stream and leaves hot.
    assert after.fac_valve_saturated and after.fac_valve_pct == 17.0
    assert after.fac_dt_c > 25 and after.approach_c > 20


def test_acceptance_warm_water_day_uncoordinated_cascades():
    """The same day with no coordination: the coolant inventory keeps the
    survivors hot after the first trip, so the cascade sheds more compute
    than the physics required."""
    trace, log, summary = run(
        Scenario(
            config=PANIC, workload=FULL_TILT, duration_s=1800,
            events=WARM_AND_STARVED,
        )
    )
    assert summary.trips >= 2, "panic must over-shed (a cascade, not one trip)"
    assert trace[-1].groups_online < 6
    assert any("powered off" in e.message.lower() for e in log)
    # Tripped banks never come back within the run (latched).
    online = [s.groups_online for s in trace]
    assert all(b <= a for a, b in zip(online, online[1:])), (
        "recovery is a service visit, not a sim event"
    )
    # Over-shed, measured: the trips take off well over twice what the
    # coordinated run gave up on the same day (120 kW against about 42).
    # The branch is starved to 17%: at the 18% this used until December
    # 2026 the third trip hung on the silicon being 0.06 K over the line,
    # and moving the coolant to Dow's table took it away.
    coord = run(Scenario(config=FULL_RACK, workload=FULL_TILT,
                         duration_s=1800, events=WARM_AND_STARVED))[0][-1]
    required_kw = 240.0 - coord.heat_removed_kw
    tripped_kw = 240.0 - trace[-1].it_load_kw
    assert tripped_kw >= 2.5 * required_kw, (tripped_kw, required_kw)
    # And more banks than whole-bank shedding needed at steady state: with
    # one bank fewer than the cascade left, the silicon would still settle
    # under the trip line.
    spared = run(Scenario(
        config=CduConfig(tray_groups=trace[-1].groups_online + 1, pumps=3,
                         policy="uncoordinated"),
        workload=FULL_TILT, duration_s=1800,
        environment=Environment(facility_supply_c=40, facility_flow_pct=17)))
    assert spared[2].trips == 0
    assert spared[0][-1].chip_temp_c < C("chip_trip_c")


def test_the_cascade_ordering_survives_the_estimates(monkeypatch):
    """The exchanger's design approach, its film exponent and the cold
    plate's conduction share are estimates. Across their plausible ranges
    the lesson's ordering must hold: warm water alone is absorbed, and on
    the starved branch the uncoordinated rack loses more than the
    coordinated one. Exact values are not asserted."""
    import app.engine as engine_module

    for ua0, exponent, conduction in [
        (61.5, 0.65, 0.6),   # a 2 K design approach
        (32.7, 0.65, 0.6),   # a 5 K design approach
        (47.3, 0.5, 0.6), (47.3, 0.8, 0.6),
        (47.3, 0.65, 0.3), (47.3, 0.65, 0.8),
    ]:
        swap = {"hx_ua0_kw_per_k": ua0, "hx_film_exponent": exponent,
                "r_chip_conduction_fraction": conduction}
        monkeypatch.setattr(engine_module, "C",
                            lambda key, swap=swap: swap.get(key, C(key)))
        warm = run(Scenario(config=FULL_RACK, workload=FULL_TILT,
                            duration_s=900, events=WARM_ONLY))[2]
        assert warm.capped_seconds == 0 and warm.trips == 0, swap
        coord = run(Scenario(config=FULL_RACK, workload=FULL_TILT,
                             duration_s=1800, events=WARM_AND_STARVED))[2]
        panic = run(Scenario(config=PANIC, workload=FULL_TILT,
                             duration_s=1800, events=WARM_AND_STARVED))[2]
        assert coord.trips == 0 and coord.capped_seconds > 0, swap
        assert panic.trips >= 1, swap
        assert coord.delivered_kwh > panic.delivered_kwh, swap


def test_coordination_delivers_more_compute_than_panic():
    """The IRC's argument, in kilowatt-hours: shedding a seventh evenly
    beats losing whole banks to a trip cascade."""
    _, _, coord = run(Scenario(config=FULL_RACK, workload=FULL_TILT,
                               duration_s=1800, events=WARM_AND_STARVED))
    _, _, panic = run(Scenario(config=PANIC, workload=FULL_TILT,
                               duration_s=1800, events=WARM_AND_STARVED))
    assert coord.trips == 0 and panic.trips >= 2
    assert coord.delivered_kwh > panic.delivered_kwh


def test_fouling_spends_the_valve_before_the_supply():
    """A fouling exchanger is invisible on the supply thermometer until the
    valve runs out of travel."""
    trace, _, _ = run(Scenario(
        config=FULL_RACK, workload=FULL_TILT, duration_s=1500,
        events=[SimEvent(at_s=300, action="set-fouling", value=100),
                SimEvent(at_s=600, action="set-fouling", value=200),
                SimEvent(at_s=900, action="set-fouling", value=300)]))
    clean, one, two, three = trace[299], trace[599], trace[899], trace[-1]
    for s in (clean, one, two):
        assert s.sec_supply_c == 32.0 and not s.fac_valve_saturated
    assert clean.fac_valve_pct < one.fac_valve_pct < two.fac_valve_pct < 100
    assert clean.hx_effectiveness > one.hx_effectiveness > two.hx_effectiveness
    assert clean.fac_return_c > one.fac_return_c > two.fac_return_c
    assert three.fac_valve_saturated and three.sec_supply_c > 34.0


def test_acceptance_one_pump_down_with_n_plus_1_is_boring():
    """N+1 pumps: the failure costs a few percent of flow and the caps
    never engage — redundancy makes the event a non-event."""
    trace, _, summary = run(
        Scenario(
            config=STANDARD, workload=FULL_TILT, duration_s=700,
            events=[SimEvent(at_s=300, action="fail-pump", index=0)],
        )
    )
    before = trace[290]
    after = trace[-1]
    assert after.pumps_alive == 2
    assert after.sec_flow_lpm >= 0.95 * STANDARD.flow_setpoint_lpm
    assert after.pump_speed_pct > before.pump_speed_pct, "survivors ramp"
    assert after.chip_temp_c - before.chip_temp_c <= 0.5
    assert summary.min_cap_pct == 100.0, "no capping with the spare pump"
    assert summary.trips == 0


def test_acceptance_one_pump_down_without_redundancy_derates():
    """N pumps: the same failure leaves one pump at ~62% of setpoint. That
    costs about 6 K of silicon margin and no compute, and the kelvin come
    from the loop rise and the cold plate: the exchanger's facility valve
    closes a little for the same heat. On 40 °C water the margin left is
    about 12 K, so a lone pump never caps on its own; it spends what a
    second fault would have needed."""
    fail = [SimEvent(at_s=300, action="fail-pump", index=0)]
    trace, _, summary = run(
        Scenario(config=NO_SPARE, workload=FULL_TILT, duration_s=900,
                 events=fail)
    )
    before, after = trace[299], trace[-1]
    assert after.pumps_alive == 1
    assert after.sec_flow_lpm < 0.7 * NO_SPARE.flow_setpoint_lpm
    assert 5.5 <= after.chip_temp_c - before.chip_temp_c <= 7.0
    assert summary.capped_seconds == 0 and summary.trips == 0
    rise = lambda s: s.sec_return_c - s.sec_supply_c  # noqa: E731
    plate = lambda s: s.r_chip_k_per_kw * 40.0        # noqa: E731
    from_rise = (rise(after) - rise(before)) / 2.0
    from_plate = plate(after) - plate(before)
    assert abs(from_rise + from_plate
               - (after.chip_temp_c - before.chip_temp_c)) <= 0.05
    assert after.sec_supply_c == before.sec_supply_c == 32.0
    assert after.fac_valve_pct < before.fac_valve_pct

    trace, _, summary = run(
        Scenario(config=NO_SPARE, workload=FULL_TILT, duration_s=900,
                 environment=Environment(facility_supply_c=40), events=fail)
    )
    assert summary.capped_seconds == 0 and summary.trips == 0
    assert 11.0 <= C("chip_target_c") - trace[-1].chip_temp_c <= 13.0


def test_pump_hydraulics_are_sublinear_and_power_is_cubic():
    q1, _ = pump_flow_lpm(1, 10_000)
    q2, _ = pump_flow_lpm(2, 10_000)
    q3, _ = pump_flow_lpm(3, 10_000)
    assert q1 < q2 < q3
    assert q2 < 2 * q1, "parallel pumps must not add linearly"
    assert q3 < 3 * q1
    # Cubic power: at the same flow, fewer pumps run faster and spend more.
    trace, _, _ = run(
        Scenario(
            config=STANDARD, workload=FULL_TILT, duration_s=400,
            events=[SimEvent(at_s=200, action="fail-pump", index=0)],
        )
    )
    before = trace[190]
    after = trace[-1]
    assert after.pump_speed_pct > before.pump_speed_pct
    # Speed rose ~27%; cubic law says per-pump power rose ~2×, which
    # outweighs having one fewer pump.
    assert after.pump_power_kw > before.pump_power_kw


def test_silicon_is_never_colder_than_its_coolant():
    """A loaded cold plate sits above the liquid feeding it — including
    at t=0, where the chip used to start at room air (24 °C) beneath a
    32 °C supply while 200 kW was already flowing."""
    for sc in (
        Scenario(config=STANDARD, workload=FULL_TILT),
        Scenario(config=HALF_RACK, workload=IDLE),
        Scenario(config=FULL_RACK, workload=FULL_TILT, duration_s=600,
                 events=[SimEvent(at_s=120, action="set-facility-supply",
                                  value=40)]),
    ):
        trace, _, _ = run(sc)
        for s in trace:
            if s.groups_online and s.heat_removed_kw > 0:
                assert s.chip_temp_c >= s.sec_supply_c - 0.01, (
                    f"t={s.t}: silicon {s.chip_temp_c} below coolant "
                    f"supply {s.sec_supply_c}")


def test_warm_water_chain_reacts_in_order_with_lag():
    """Facility step at t=120 to water the valve cannot hide: supply
    follows as the inventory warms, silicon follows the supply."""
    trace, _, _ = run(
        Scenario(
            config=FULL_RACK, workload=FULL_TILT, duration_s=900,
            events=[SimEvent(at_s=120, action="set-facility-supply", value=40)],
        )
    )
    before = trace[119]
    sup_at = next(
        (s.t for s in trace if s.t > 120
         and s.sec_supply_c > before.sec_supply_c + 2), None)
    chip_at = next(
        (s.t for s in trace if s.t > 120
         and s.chip_temp_c > before.chip_temp_c + 2), None)
    assert sup_at is not None and chip_at is not None
    assert sup_at > 125, "the supply lags the facility step"
    assert chip_at >= sup_at, "silicon follows the supply, not the plant"
    # While it warms, the facility loop carries less than the IT heat and
    # the difference is going into the coolant.
    mid = trace[sup_at]
    assert mid.storage_kw > 50 and mid.heat_removed_kw < mid.it_load_kw - 50


def test_no_flow_is_a_crisis_not_a_glitch():
    """Both pumps dead: supply runs away and the IRC caps to the floor."""
    trace, _, _ = run(
        Scenario(
            config=NO_SPARE, workload=FULL_TILT, duration_s=600,
            events=[
                SimEvent(at_s=100, action="fail-pump", index=0),
                SimEvent(at_s=100, action="fail-pump", index=1),
            ],
        )
    )
    after = trace[-1]
    assert after.pumps_alive == 0
    assert after.sec_flow_lpm == 0
    assert after.cap_pct == 100.0 * C("cap_floor")


def test_region_temps_match_anatomy():
    """Engine ↔ anatomy contract: every region id the engine paints
    exists in the loop map, and every map region gets painted."""
    region_ids = {r.id for r in ANATOMY.regions}
    trace, _, _ = run(Scenario(config=STANDARD, workload=FULL_TILT,
                               duration_s=30))
    for s in trace:
        assert set(s.region_temps.keys()) == region_ids


def test_add_and_remove_tray_groups():
    trace, _, _ = run(
        Scenario(
            config=HALF_RACK, workload=FULL_TILT, duration_s=400,
            events=[
                SimEvent(at_s=100, action="add-tray-group"),
                SimEvent(at_s=200, action="remove-tray-group"),
                SimEvent(at_s=200, action="remove-tray-group"),
            ],
        )
    )
    assert trace[50].groups_present == 3
    assert trace[150].groups_present == 4
    assert trace[-1].groups_present == 2
    # Heat follows the population.
    assert trace[150].it_load_kw > trace[50].it_load_kw > trace[-1].it_load_kw


def test_adding_a_bank_to_a_full_rack_is_logged_not_silent():
    trace, log, _ = run(
        Scenario(config=FULL_RACK, workload=FULL_TILT, duration_s=60,
                 events=[SimEvent(at_s=10, action="add-tray-group")])
    )
    assert trace[-1].groups_present == 6
    assert any(e.t == 10 and "No free slot" in e.message for e in log)


def test_timestep_and_trace_length():
    s = Scenario(config=HALF_RACK, workload=IDLE, duration_s=120)
    trace, _, _ = run(s)
    assert len(trace) == int(120 / DT) + 1
    assert [x.t for x in trace] == sorted(x.t for x in trace)


def test_delivered_energy_accumulates():
    _, _, summary = run(
        Scenario(config=STANDARD, workload=FULL_TILT, duration_s=3600)
    )
    # ~200 kW for an hour ≈ 200 kWh (idle fraction keeps it near-exact).
    assert 150 <= summary.delivered_kwh <= 220


def test_engine_is_pure():
    """The engine must not import FastAPI/IO/random — same rule as every
    twin."""
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)
