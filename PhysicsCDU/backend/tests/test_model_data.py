"""Integrity checks for the constants table, validation rules, loop map,
and presets — the twin's data contract."""

from __future__ import annotations

from typing import get_args

from app.anatomy import ANATOMY
from app.constants import CONSTANTS
from app.models import CduConfig, Environment, RegionKind, Scenario, SimEvent
from app.presets import (
    CONFIG_PRESETS,
    EXPLAINS,
    FULL_TILT,
    GUIDED_SCENARIOS,
    WORKLOAD_PRESETS,
)
from app.validation import validate

EXPECTED_KINDS = set(get_args(RegionKind))


# --- Constants ---------------------------------------------------------------

def test_every_constant_has_units_source_and_blurb():
    """The honesty rule: no invented Dell specs presented as fact —
    every constant carries a source, and estimates say so."""
    for name, c in CONSTANTS.items():
        assert c.unit.strip(), name
        assert c.source.strip(), name
        assert c.blurb.strip(), name
        if "estimate" in c.source.lower():
            assert c.estimated, f"{name}: estimate in source but not flagged"
        if c.estimated:
            assert "estimate" in c.source.lower(), (
                f"{name}: flagged estimated but source doesn't say so"
            )


def test_the_2026_products_keep_their_receipts():
    """The C7000/PowerRack/IRC are press-release-fresh: the one sourced
    capacity figure must cite the announcement, and the physics around
    it must be labeled estimate."""
    assert not CONSTANTS["hx_rated_kw"].estimated
    assert "2026" in CONSTANTS["hx_rated_kw"].source
    assert CONSTANTS["hx_ua0_kw_per_k"].estimated
    assert CONSTANTS["pump_single_flow_lpm"].estimated


# --- Validation rules -----------------------------------------------------------

def _findings(cfg: CduConfig, **env) -> dict[str, str]:
    s = Scenario(config=cfg, environment=Environment(**env))
    return {v.rule_id: v.level for v in validate(s)}


def test_setpoint_below_dew_point_is_an_error():
    cfg = CduConfig(min_supply_c=18)
    assert _findings(cfg, dew_point_c=20)["dew-point"] == "error"
    cfg = CduConfig(min_supply_c=24)
    assert _findings(cfg, dew_point_c=20)["dew-point"] == "warning"
    cfg = CduConfig(min_supply_c=32)
    assert _findings(cfg, dew_point_c=20)["dew-point"] == "ok"


def test_two_pumps_warns_three_is_ok():
    assert _findings(CduConfig(pumps=2))["pump-redundancy"] == "warning"
    assert _findings(CduConfig(pumps=3))["pump-redundancy"] == "ok"


def test_oversized_rack_warns_but_does_not_block():
    assert _findings(CduConfig(tray_groups=6))["hx-sizing"] == "warning"
    assert _findings(CduConfig(tray_groups=5))["hx-sizing"] == "ok"


def test_warm_facility_water_is_flagged():
    assert _findings(CduConfig(), facility_supply_c=40).get(
        "facility-class") == "warning"
    assert "facility-class" not in _findings(CduConfig(), facility_supply_c=17)


def test_unreachable_flow_setpoint_warns():
    assert _findings(CduConfig(pumps=2, flow_setpoint_lpm=400)).get(
        "flow-setpoint") == "warning"
    assert "flow-setpoint" not in _findings(
        CduConfig(pumps=3, flow_setpoint_lpm=340))


def test_uncoordinated_policy_carries_its_warning():
    assert _findings(CduConfig(policy="uncoordinated"))["policy"] == "warning"
    assert "policy" not in _findings(CduConfig(policy="coordinated"))


def test_every_rule_carries_a_source():
    for v in validate(Scenario()):
        assert v.source.strip(), v.rule_id


# --- Loop map -----------------------------------------------------------------

def test_region_ids_unique_and_in_bounds():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.w > 0 and r.h > 0, r.id
        assert r.description.strip(), r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x or b.x + b.w <= a.x
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_the_loop_reads_left_to_right():
    """The geometry carries the lesson: facility water, then the heat
    exchanger, then the manifolds, then the trays — heat flows the
    other way."""
    by_id = {r.id: r for r in ANATOMY.regions}
    plant = by_id["facility-plant"]
    hx = by_id["hx"]
    man_sup = by_id["manifold-supply"]
    man_ret = by_id["manifold-return"]
    trays = [r for r in ANATOMY.regions if r.kind == "tray"]
    assert plant.x + plant.w <= hx.x
    assert hx.x + hx.w <= man_sup.x
    assert man_sup.x + man_sup.w <= min(t.x for t in trays)
    assert max(t.x + t.w for t in trays) <= man_ret.x


def test_the_loop_hardware_counts():
    pumps = [r for r in ANATOMY.regions if r.kind == "pump"]
    trays = [r for r in ANATOMY.regions if r.kind == "tray"]
    assert len(pumps) == 3, "N+1 pumps drawn"
    assert len(trays) == 6, "six tray banks drawn"
    assert len({(p.w, p.h) for p in pumps}) == 1, "pumps identical"
    assert len({(t.w, t.h) for t in trays}) == 1, "tray banks identical"
    # Trays are one column, top to bottom.
    ys = [t.y for t in sorted(trays, key=lambda t: t.id)]
    assert ys == sorted(ys)
    assert len({t.x for t in trays}) == 1
    assert sum(1 for r in ANATOMY.regions if r.kind == "hx") == 1
    assert sum(1 for r in ANATOMY.regions if r.kind == "controller") == 1
    assert sum(1 for r in ANATOMY.regions if r.kind == "facility") == 1


def test_the_controller_sits_above_the_loop():
    """The IRC is a policy plane, not a wet part — drawn on top."""
    by_id = {r.id: r for r in ANATOMY.regions}
    irc = by_id["irc"]
    hx = by_id["hx"]
    assert irc.y + irc.h <= hx.y


# --- Presets & scenarios ----------------------------------------------------------

def test_preset_ids_unique_and_valid():
    ids = [p.id for p in CONFIG_PRESETS] + [w.id for w in WORKLOAD_PRESETS]
    assert len(ids) == len(set(ids))
    for p in CONFIG_PRESETS:
        assert p.blurb.strip(), p.id


def test_config_presets_pass_their_own_hard_rules():
    """No preset ships with an error-level validation — the presets are
    the taught examples, and a taught example must be a legal build."""
    for p in CONFIG_PRESETS:
        errors = [
            v for v in validate(Scenario(config=p.config)) if v.level == "error"
        ]
        assert not errors, f"{p.id}: {[e.rule_id for e in errors]}"


def test_guided_scenarios_are_complete_and_runnable():
    from app.engine import simulate

    ids = [g.id for g in GUIDED_SCENARIOS]
    assert len(ids) == len(set(ids))
    assert len(GUIDED_SCENARIOS) >= 5
    for g in GUIDED_SCENARIOS:
        assert g.narration and all(p.strip() for p in g.narration), g.id
        assert g.question.strip().endswith("?"), g.id
        trace, _, _ = simulate(g.scenario)
        assert trace, g.id


def test_explain_entries_cover_the_required_readouts():
    """Live-substituted equations for the chain's links: approach, loop
    rise, pump hydraulics, silicon, and the dew floor."""
    ids = {e.id for e in EXPLAINS}
    assert {"approach", "loop-dt", "pump-flow", "chip-temp", "dew-floor"} <= ids
    for e in EXPLAINS:
        assert e.equation.strip() and e.explanation.strip(), e.id
        assert len(e.inputs) >= 3, f"{e.id}: causal chain too short"


def test_guided_answers_are_read_off_their_own_traces():
    """Every scenario carries a worked answer, and every number the
    narration and answers quote is this engine's, read off the trace. When
    the exchanger became a counterflow ε-NTU model (December 2026) every one
    of these moved; they are pinned here so the copy cannot drift again."""
    from app.engine import simulate

    by_id = {g.id: g for g in GUIDED_SCENARIOS}
    for g in GUIDED_SCENARIOS:
        assert g.answer.strip(), g.id

    # Size the CDU: valve 17 → 21 → 25 → 29%, supply pinned at 32 °C,
    # silicon 57.3 °C at six banks, facility return 39.5 °C. (57.4 and 39.6
    # on the old 1.04 × 3.8 coolant; Dow's table carries the same heat on
    # a 0.5 % smaller rise.)
    size_sc = by_id["size-the-cdu"].scenario
    size, _, size_sum = simulate(size_sc)
    valves = [round(size[e.at_s - 1].fac_valve_pct) for e in size_sc.events]
    assert valves + [round(size[-1].fac_valve_pct)] == [17, 21, 25, 29]
    assert size_sum.capped_seconds == 0 and size[-1].heat_removed_kw == 240
    assert all(s.sec_supply_c == 32.0 for s in size[5:])
    assert abs(size[-1].chip_temp_c - 57.3) <= 0.05
    assert abs(size[-1].fac_return_c - 39.5) <= 0.05

    day_sc = by_id["warm-water-day"].scenario
    day, _, day_sum = simulate(day_sc)
    warm_t, starve_t = (e.at_s for e in day_sc.events)
    assert [e.value for e in day_sc.events] == [40, 17]
    # Settled and uncapped before the warm water ...
    cold = day[warm_t - 1]
    assert abs(cold.chip_temp_c - 57.3) <= 0.05 and cold.cap_pct == 100
    # ... 40 °C water is absorbed: valve wide open, a 3.3 K approach,
    # supply 43.3 °C, silicon 68.6 °C, nothing shed ...
    before = day[starve_t - 1]
    assert before.fac_valve_saturated and abs(before.approach_c - 3.3) <= 0.05
    assert abs(before.sec_supply_c - 43.3) <= 0.05
    assert abs(before.chip_temp_c - 68.6) <= 0.05
    assert before.cap_pct == 100 and before.it_load_kw == 240
    # ... and the branch starved to 17% costs "about 42 kW", caps near 83%
    # (18% and 34 kW, 86% until December 2026; see presets._WARM_DAY).
    after = day[-1]
    assert abs(after.heat_removed_kw - 198) <= 1
    assert 41 <= 240 - after.heat_removed_kw <= 43
    assert 82 <= after.cap_pct <= 84
    assert abs(after.approach_c - 24.3) <= 0.1
    assert abs(after.fac_dt_c - 32) <= 0.5
    assert abs(after.hx_effectiveness - 0.962) <= 0.001
    first_cap = next(s.t for s in day if s.capping)
    assert 927 <= first_cap <= 939            # "near t=933"
    assert day_sum.trips == 0 and abs(day_sum.delivered_kwh - 127) <= 1

    panic_sc = by_id["warm-water-panic"].scenario
    assert panic_sc.events == day_sc.events
    panic, log, panic_sum = simulate(panic_sc)
    # Identical to the coordinated run until the starved branch bites.
    assert ([s.chip_temp_c for s in panic[:starve_t]]
            == [s.chip_temp_c for s in day[:starve_t]])
    assert panic_sum.trips == 3 and abs(panic_sum.delivered_kwh - 103) <= 1
    # "nearly three times what the heat required"
    assert 2.5 <= 120 / (240 - after.heat_removed_kw) < 3.0
    assert panic[-1].it_load_kw == 120 and abs(panic[-1].heat_removed_kw - 120) <= 0.05
    trip_ts = [e.t for e in log if "powered off" in e.message]
    assert trip_ts == [970, 975, 980]
    # The stagger is said out loud, once, before the first trip line.
    assert sum("staggered" in e.message for e in log) == 1

    # One pump down on N+1: ~97% of the flow, silicon +0.35 K, 4.5 → 6.0 kW.
    one_sc = by_id["one-pump-down"].scenario
    one, _, one_sum = simulate(one_sc)
    f = one_sc.events[0].at_s
    assert round(100 * one[-1].sec_flow_lpm / 340) == 97
    assert abs((one[-1].chip_temp_c - one[f - 1].chip_temp_c) - 0.35) <= 0.02
    assert (round(one[f - 1].pump_power_kw, 1), one[-1].pump_power_kw) == (4.5, 6.0)
    assert one_sum.capped_seconds == 0

    # No spare: 210 L/min, 56.8 → 63.0 °C, rise 9.2 → 14.4 K, R_th 0.505 →
    # 0.594, valve 25 → 21%.
    spare_sc = by_id["no-spare"].scenario
    spare, _, spare_sum = simulate(spare_sc)
    f = spare_sc.events[0].at_s
    pre, end = spare[f - 1], spare[-1]
    assert end.sec_flow_lpm == 210 and spare_sum.capped_seconds == 0
    assert abs(pre.chip_temp_c - 56.8) <= 0.05 and abs(end.chip_temp_c - 63.0) <= 0.05
    assert abs((pre.sec_return_c - pre.sec_supply_c) - 9.2) <= 0.05
    assert abs((end.sec_return_c - end.sec_supply_c) - 14.4) <= 0.05
    assert (round(pre.r_chip_k_per_kw, 3), round(end.r_chip_k_per_kw, 3)) == (0.505, 0.594)
    assert (round(pre.fac_valve_pct), round(end.fac_valve_pct)) == (25, 21)

    # Fouling: the valve travels 29 → 40 → 71% with the supply pinned; at
    # +300% it is wide open and the supply drifts to about 35.3 °C.
    foul_sc = by_id["fouled-exchanger"].scenario
    foul, _, _ = simulate(foul_sc)
    steps = [e.at_s for e in foul_sc.events]
    assert [round(foul[t - 1].fac_valve_pct) for t in steps] == [29, 40, 71]
    assert all(foul[t - 1].sec_supply_c == 32.0 for t in steps)
    assert foul[-1].fac_valve_saturated and abs(foul[-1].sec_supply_c - 35.3) <= 0.05
    assert (round(foul[steps[0] - 1].hx_effectiveness, 2),
            round(foul[steps[2] - 1].hx_effectiveness, 2)) == (0.88, 0.42)

    # Humid morning: the valve about 1% open, then the room sets 25 °C.
    hum, _, _ = simulate(by_id["humid-morning"].scenario)
    assert round(hum[199].fac_valve_pct) == 1 and hum[199].sec_supply_c == 32.0
    assert hum[-1].sec_supply_c == 25.0 and hum[-1].dew_margin_c == 2.0


def test_wide_open_figures_the_copy_quotes():
    """Steady figures quoted in the narration that no guided trace shows."""
    from app.engine import simulate

    def last(cfg, fac, events=()):
        return simulate(Scenario(config=cfg, workload=FULL_TILT,
                                 environment=Environment(facility_supply_c=fac),
                                 duration_s=1500, events=list(events)))[0][-1]

    full = CduConfig(tray_groups=6, pumps=3)
    assert abs(last(full, 45).chip_temp_c - 73.6) <= 0.05        # "73.6 °C on W45"
    # The setpoint holds up to about 28.7 °C water at six banks.
    assert not last(full, 28.7).fac_valve_saturated
    assert last(full, 28.8).fac_valve_saturated
    no_spare = CduConfig(tray_groups=5, pumps=2)
    fail = [SimEvent(at_s=10, action="fail-pump", index=0)]
    assert abs(last(no_spare, 40, fail).chip_temp_c - 72.8) <= 0.05
    # One pump left lowers the wide-open approach: 2.7 → 1.9 K.
    assert round(last(no_spare, 40).approach_c, 1) == 2.7
    assert round(last(no_spare, 40, fail).approach_c, 1) == 1.9


def test_running_energy_and_steady_targets_ride_the_trace():
    """The instruments show energy delivered and where the lagged
    readings are heading; both must agree with the settled loop."""
    from app.engine import simulate

    trace, _, summary = simulate(Scenario())
    kwh = [s.delivered_kwh for s in trace]
    assert kwh == sorted(kwh) and kwh[-1] == summary.delivered_kwh
    last = trace[-1]
    assert abs(last.sec_supply_c - last.sec_supply_steady_c) < 0.3
    assert abs(last.chip_temp_c - last.chip_steady_c) < 0.3
    # During an upset the live value lags the target: a starved branch on
    # 40 °C water sends the supply toward about 63 °C over minutes.
    starved, _, _ = simulate(Scenario(
        config=CduConfig(tray_groups=6, pumps=3),
        environment=Environment(facility_supply_c=40, facility_flow_pct=18)))
    assert starved[5].sec_supply_steady_c - starved[5].sec_supply_c > 5
