"""Full-trace invariants for the CDU engine — the spec's scenarios as
pytest acceptance criteria, plus the conservation identity in the house
style (IR7000's heat balance, here across two liquid loops)."""

from __future__ import annotations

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


# --- The identity ---------------------------------------------------------
#
# Hand-written fluid and model properties, deliberately NOT read from
# ``app.constants``. The engine derives its return temperatures by dividing
# heat by ṁ·cp, so a test that multiplies back with the engine's own cp, ρ
# and unit conversion cancels them and can only ever compare the heat with
# itself. Each side below is rebuilt from the trace's reported fields and
# these literals, so a wrong property, a dropped /60 or a drifted exchanger
# term in the engine shows up as a mismatch. Changing one of these numbers
# in ``constants.py`` is therefore a two-place edit, on purpose.
PG25_CP = 3.8          # kJ/(kg·K)
PG25_RHO = 1.04        # kg/L
WATER_CP = 4.186       # kJ/(kg·K)
WATER_RHO = 0.998      # kg/L
BANK_KW = 40.0         # one tray bank at 100% utilization, uncapped
BANK_IDLE = 0.08       # idle heat as a fraction of full
HX_UA = 7.0            # kW/K at nominal flow
HX_FLOW_NOM = 340.0    # L/min
HX_FF_EXP = 0.6

# Rounding budget, worst case at 240 kW: two temperatures rounded to 0.01 K
# on a 22.4 kW/K stream (0.22 kW), flow rounded to 0.1 L/min (0.04 kW), cap
# rounded to 0.1% (0.12 kW). A 1% error anywhere is 2 kW or more at load.
BALANCE_TOL_KW = 0.5

WARM_STEP = [SimEvent(at_s=120, action="set-facility-supply", value=30)]
BALANCE_CASES = [
    (Scenario(config=HALF_RACK, workload=FULL_TILT), 100),
    (Scenario(config=STANDARD, workload=FULL_TILT), 100),
    (Scenario(config=FULL_RACK, workload=FULL_TILT), 100),
    (Scenario(config=STANDARD, workload=IDLE), 10),
    # Capping, tripping and a flow-short loop must balance too.
    (Scenario(config=FULL_RACK, workload=FULL_TILT, events=WARM_STEP), 100),
    (Scenario(config=PANIC, workload=FULL_TILT, events=WARM_STEP), 100),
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
    return (s.sec_flow_lpm / 60.0 * PG25_RHO * PG25_CP
            * (s.sec_return_c - s.sec_supply_c))


def primary_heat_kw(s) -> float:
    """Facility loop: reported flow × ρ × cp × the measured rise."""
    return (s.fac_flow_lpm / 60.0 * WATER_RHO * WATER_CP
            * (s.fac_return_c - s.fac_supply_c))


def exchanger_heat_kw(s) -> float:
    """Heat the plate exchanger passes at the reported approach."""
    ff = (s.sec_flow_lpm / HX_FLOW_NOM) ** HX_FF_EXP
    return HX_UA * ff * (s.sec_supply_c - s.fac_supply_c)


def assert_heat_balance(scenario: Scenario, util_pct: float) -> None:
    """IT heat == rack-loop heat == facility-loop heat on every tick, each
    computed its own way; plus the exchanger's leg and the energy total."""
    trace, _, summary = run(scenario)
    joules_kwh = 0.0
    cap_in_force = 100.0
    for s in trace:
        q_load = load_heat_kw(s, util_pct, cap_in_force)
        cap_in_force = s.cap_pct
        q_sec = secondary_heat_kw(s)
        q_fac = primary_heat_kw(s)
        assert abs(q_sec - q_load) <= BALANCE_TOL_KW, (
            f"t={s.t}: rack loop carries {q_sec:.2f} kW, load is {q_load:.2f}")
        assert abs(q_fac - q_load) <= BALANCE_TOL_KW, (
            f"t={s.t}: facility loop carries {q_fac:.2f} kW, load is "
            f"{q_load:.2f}")
        assert abs(q_sec - q_fac) <= BALANCE_TOL_KW, f"t={s.t}"
        # What the engine reports agrees with what the loops carry.
        assert abs(s.it_load_kw - q_load) <= BALANCE_TOL_KW, f"t={s.t}"
        assert abs(s.heat_removed_kw - q_sec) <= BALANCE_TOL_KW, f"t={s.t}"
        joules_kwh += q_sec / 3600.0
    # The run's energy, integrated from the rack loop's own flow and rise.
    # Tolerance: the per-tick temperature rounding (≤ 0.26 kW) could all
    # lean one way, so allow it on every tick — 0.07 kWh over 900 s, against
    # the 0.5 kWh a 1% error makes on a 200 kW run.
    assert abs(joules_kwh - summary.delivered_kwh) <= (
        0.26 * len(trace) / 3600.0), (joules_kwh, summary.delivered_kwh)
    # The exchanger's leg: once the supply has settled on what the plates
    # deliver (no mixing-valve floor, flow present), the approach it reports
    # passes the same heat. This is the term a balance of the two loops
    # alone cannot see: a wrong UA moves supply and return together.
    last = trace[-1]
    settled = (abs(last.sec_supply_c - last.sec_supply_steady_c) <= 0.02
               and not last.floor_active and last.sec_flow_lpm > 0
               and last.sec_supply_steady_c < 94.0)
    if settled:
        q_hx = exchanger_heat_kw(last)
        q_load = load_heat_kw(last, util_pct, trace[-2].cap_pct)
        assert abs(q_hx - q_load) <= BALANCE_TOL_KW, (
            f"exchanger passes {q_hx:.2f} kW at its approach, load is "
            f"{q_load:.2f}")


def test_heat_balance_both_loops_every_tick():
    """THE identity: the same heat crosses both loops on every tick —
    IT heat == ṁ·cp·ΔT (secondary) == ṁ·cp·ΔT (primary). A CDU is a
    device for making these three numbers equal. Each side is computed
    independently from the trace's own fields (see the literals above)."""
    for scenario, util_pct in BALANCE_CASES:
        assert_heat_balance(scenario, util_pct)
    # The exchanger leg must actually have been exercised.
    last = run(BALANCE_CASES[1][0])[0][-1]
    assert abs(last.sec_supply_c - last.sec_supply_steady_c) <= 0.02
    assert not last.floor_active


def test_one_operating_point_by_hand():
    """Five banks flat out on 340 L/min of PG25 and 17 °C water, worked on
    paper. 200 kW ÷ (340/60 × 1.04 kg/s × 3.8) = 8.93 K of rack-loop rise;
    200 kW ÷ (4.186 × 6 K) = 7.963 kg/s = 478.7 L/min of facility water;
    200 kW ÷ 7 kW/K = 28.57 K of approach."""
    last = run(Scenario(config=STANDARD, workload=FULL_TILT))[0][-1]
    assert last.it_load_kw == 200.0
    assert abs((last.sec_return_c - last.sec_supply_c) - 8.93) <= 0.02
    assert abs(last.fac_flow_lpm - 478.7) <= 0.1
    assert abs((last.fac_return_c - last.fac_supply_c) - 6.0) <= 0.01
    assert abs(last.approach_c - 28.57) <= 0.02


@pytest.mark.parametrize("name", [
    "cp_pg25",          # rack-loop term: return = supply + Q/(ṁ·cp)
    "rho_pg25",         # rack-loop mass flow (same effect as a dropped /60)
    "cp_water",         # facility-loop term
    "rho_water",        # facility-loop volume flow
    "hx_ua_kw_per_k",   # heat-exchanger term: approach = Q/(UA·ff)
    "flow_nominal_lpm",  # heat-exchanger flow factor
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


def test_the_balance_helper_passes_unperturbed_inside_the_negative_harness(
        monkeypatch):
    """Control for the test above: the same monkeypatch with a factor of
    1.0 passes, so the failures are the 1%, not the patching."""
    import app.engine as engine_module

    monkeypatch.setattr(engine_module, "C", lambda key: C(key) * 1.0)
    for scenario, util_pct in BALANCE_CASES:
        assert_heat_balance(scenario, util_pct)


def test_supply_never_below_facility_water():
    """No heat exchanger delivers coolant colder than its source."""
    trace, _, _ = run(Scenario(config=FULL_RACK, workload=FULL_TILT))
    for s in trace:
        assert s.sec_supply_c >= s.fac_supply_c - 0.01, f"t={s.t}"
        assert s.approach_c >= -0.01


def test_condensation_floor_holds_on_every_tick():
    """The mixing valve is a hard constraint: supply ≥ dew point +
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
    # The floor must actually bind at idle (this is the scenario's point).
    assert any(st.floor_active for st in trace)
    assert any("condensation guard" in e.message.lower() for e in log)
    # After the humid air arrives, the floor is dew+2, over the 24 °C ask.
    assert trace[-1].sec_supply_c >= 25 - 0.1


def test_silicon_runs_where_published_figures_put_it():
    """Plausibility, which the suite lacked: at full tilt the hottest
    silicon sits 20 K above its local coolant (inside the 9–31 K that
    published cold-plate resistances give a ~1 kW package) and lands in
    the 65–95 °C band real liquid-cooled GPUs run in — under an 87 °C
    trip, not the 65 °C one this model carried until November 2026."""
    assert abs(C("r_chip_k_per_kw") * C("group_kw") - 20.0) < 1e-9
    assert 9.0 <= C("r_chip_k_per_kw") * C("group_kw") <= 31.0
    assert 83.0 <= C("chip_trip_c") <= 95.0
    assert C("chip_target_c") < C("chip_trip_c")
    for cfg in (STANDARD, FULL_RACK):
        last = run(Scenario(config=cfg, workload=FULL_TILT))[0][-1]
        mean_coolant = (last.sec_supply_c + last.sec_return_c) / 2.0
        assert abs((last.chip_temp_c - mean_coolant) - 20.0) <= 0.05
        assert 65.0 <= last.chip_temp_c <= 95.0, last.chip_temp_c


def test_acceptance_size_the_cdu():
    """Capacity is not one number: it is what the facility water leaves.
    On 17 °C water every bank fits — six banks move 240 kW, past the
    220 kW class, with silicon 8 K under the IRC's target. Each bank costs
    about 6.6 K of that margin. On 30 °C water the same six banks bind,
    and the heat the caps settle at lands near the nameplate."""
    chips = []
    for groups in range(1, 7):
        cfg = CduConfig(tray_groups=groups, pumps=3)
        trace, _, summary = run(
            Scenario(config=cfg, workload=FULL_TILT, duration_s=900)
        )
        assert trace[-1].cap_pct == 100.0, f"{groups} banks must not cap"
        assert summary.capped_seconds == 0 and summary.trips == 0
        chips.append(trace[-1].chip_temp_c)
    # From three banks up (below that the 32 °C supply floor is binding).
    per_bank = [b - a for a, b in zip(chips[2:], chips[3:])]
    assert all(6.0 <= d <= 7.2 for d in per_bank), per_bank
    assert abs(chips[-1] - 76.6) <= 0.1, chips[-1]
    assert C("chip_target_c") - chips[-1] >= 8.0

    trace, _, summary = run(
        Scenario(config=FULL_RACK, workload=FULL_TILT, duration_s=1500,
                 environment=Environment(facility_supply_c=30))
    )
    last = trace[-1]
    assert last.cap_pct < 100.0, "six banks must bind on 30 °C water"
    rated = C("hx_rated_kw")
    assert 0.95 * rated <= last.heat_removed_kw <= 1.05 * rated, (
        last.heat_removed_kw
    )
    assert summary.trips == 0, "coordinated shedding never trips a bank"


# The warm-water day. Until November 2026 a +6 K step (17 → 23 °C) was
# enough to cap the coordinated rack and cascade the uncoordinated one,
# because silicon tripped at 65 °C. With an 87 °C trip the same step is
# absorbed; the policies part company at about 28 °C and above.
SIX_WARMER = [SimEvent(at_s=120, action="set-facility-supply", value=23)]
THIRTEEN_WARMER = [SimEvent(at_s=120, action="set-facility-supply", value=30)]


def test_six_degrees_of_warm_water_is_absorbed_by_either_policy():
    """The step the lesson used to pivot on. Silicon rises the same 6 K as
    the water, to 82.6 °C, and stops 2.4 K short of the IRC's target: no
    caps, no trips, and the two policies give the same trace."""
    runs = {}
    for cfg in (FULL_RACK, PANIC):
        trace, _, summary = run(Scenario(
            config=cfg, workload=FULL_TILT, duration_s=900, events=SIX_WARMER))
        assert summary.trips == 0 and summary.capped_seconds == 0
        assert all(s.groups_online == 6 for s in trace)
        assert abs(summary.peak_chip_c - 82.6) <= 0.1, summary.peak_chip_c
        runs[cfg.policy] = (summary.delivered_kwh,
                            [s.chip_temp_c for s in trace])
    assert runs["coordinated"] == runs["uncoordinated"]


def test_acceptance_warm_water_day_coordinated_sheds_gracefully():
    """Facility water to 30 °C on a full rack: caps engage, every bank
    stays online, and silicon never reaches the firmware trip line."""
    trace, log, summary = run(
        Scenario(
            config=FULL_RACK, workload=FULL_TILT, duration_s=900,
            events=THIRTEEN_WARMER,
        )
    )
    assert summary.trips == 0
    assert all(s.groups_online == 6 for s in trace), "every bank stays up"
    assert summary.peak_chip_c < C("chip_trip_c"), (
        "the IRC must keep silicon under the tray firmware's own trip"
    )
    after = trace[-1]
    assert after.capping and 88.0 <= after.cap_pct <= 94.0, after.cap_pct
    # What the water required: about 21 kW of 240, under a tenth.
    assert 15.0 <= 240.0 - after.heat_removed_kw <= 27.0
    assert any("shedding" in e.message.lower() for e in log)


def test_acceptance_warm_water_day_uncoordinated_cascades():
    """The same 30 °C water with no coordination: the loop's thermal lag
    keeps survivors hot after the first trip, so the cascade sheds more
    compute than the physics required."""
    trace, log, summary = run(
        Scenario(
            config=PANIC, workload=FULL_TILT, duration_s=900,
            events=THIRTEEN_WARMER,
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
    # Over-shed, measured: the trips take off at least three times what
    # the coordinated run gave up on the same water.
    coord = run(Scenario(config=FULL_RACK, workload=FULL_TILT,
                         duration_s=900, events=THIRTEEN_WARMER))[0][-1]
    required_kw = 240.0 - coord.heat_removed_kw
    tripped_kw = 240.0 - trace[-1].heat_removed_kw
    assert tripped_kw >= 3.0 * required_kw, (tripped_kw, required_kw)


def test_coordination_delivers_more_compute_than_panic():
    """The IRC's argument, in kilowatt-hours: shedding a tenth evenly
    beats losing whole banks to a trip cascade."""
    _, _, coord = run(Scenario(config=FULL_RACK, workload=FULL_TILT,
                               duration_s=900, events=THIRTEEN_WARMER))
    _, _, panic = run(Scenario(config=PANIC, workload=FULL_TILT,
                               duration_s=900, events=THIRTEEN_WARMER))
    assert coord.trips == 0 and panic.trips >= 2
    assert coord.delivered_kwh > panic.delivered_kwh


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
    assert summary.min_cap_pct == 100.0, "no capping with the spare pump"
    assert summary.trips == 0


def test_acceptance_one_pump_down_without_redundancy_derates():
    """N pumps: the same failure leaves one pump at ~62% of setpoint and
    the heat exchanger degrades with flow. On 17 °C water that costs
    about 12 K of silicon margin and no compute — the chips settle 2.6 K
    under the IRC's target. On 23 °C water the margin is already spent,
    so the same failure makes the IRC cap."""
    fail = [SimEvent(at_s=300, action="fail-pump", index=0)]
    trace, _, summary = run(
        Scenario(config=NO_SPARE, workload=FULL_TILT, duration_s=900,
                 events=fail)
    )
    before, after = trace[299], trace[-1]
    assert after.pumps_alive == 1
    assert after.sec_flow_lpm < 0.7 * NO_SPARE.flow_setpoint_lpm
    assert 11.0 <= after.chip_temp_c - before.chip_temp_c <= 12.5
    assert 2.0 <= C("chip_target_c") - after.chip_temp_c <= 3.2
    assert summary.capped_seconds == 0 and summary.trips == 0

    trace, _, summary = run(
        Scenario(config=NO_SPARE, workload=FULL_TILT, duration_s=900,
                 environment=Environment(facility_supply_c=23), events=fail)
    )
    after = trace[-1]
    assert after.capping and after.cap_pct < 100.0, (
        "one pump cannot carry 200 kW uncapped on 23 °C water"
    )
    assert summary.trips == 0, "coordinated mode still never trips"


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
                                  value=23)]),
    ):
        trace, _, _ = run(sc)
        for s in trace:
            if s.groups_online and s.heat_removed_kw > 0:
                assert s.chip_temp_c >= s.sec_supply_c - 0.01, (
                    f"t={s.t}: silicon {s.chip_temp_c} below coolant "
                    f"supply {s.sec_supply_c}")


def test_warm_water_chain_reacts_in_order_with_lag():
    """Facility step at t=120: supply follows with the loop's time
    constant, silicon follows the supply, caps follow the silicon."""
    trace, _, _ = run(
        Scenario(
            config=FULL_RACK, workload=FULL_TILT, duration_s=900,
            events=[SimEvent(at_s=120, action="set-facility-supply", value=23)],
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
    assert sup_at > 120, "the supply lags the facility step"
    assert chip_at >= sup_at, "silicon follows the supply, not the plant"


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
