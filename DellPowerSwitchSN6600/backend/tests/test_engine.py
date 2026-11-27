"""Full-trace invariants for the SN6600-LD rack engine, plus the heat ledger
and the bring-up order the one idea rests on (house style: assert over the
whole simulate() trace, no HTTP layer)."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY, HEAT_KINDS, SWITCHES_PER_RACK, on_cold_plate
from app.engine import (
    AIR_SIBLING_FAN_UNITS,
    AIR_SIBLING_RACK_UNITS,
    AIR_SIBLING_TYPICAL_WATTS,
    ARITHMETIC,
    COOLANT_CP_J_PER_KG_K,
    COOLANT_DENSITY_KG_PER_L,
    FAN_UNITS_PER_SWITCH,
    LOOP,
    MANIFOLDS,
    PORTS_PER_SWITCH,
    RACK_UNITS_PER_SWITCH,
    SWITCHES,
    SWITCH_FLOW_LPM,
    SWITCH_TBPS,
    SWITCH_TYPICAL_WATTS,
    coolant_rise_c,
    fans_in_rack,
    heat_ledger,
    rack_flow_lpm,
    rack_tbps,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "seat", "fill", "verify", "power", "nos", "linktrain", "traffic", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
PLUMBING_PHASES = {"off", "seat", "fill", "verify"}


def _first(phase: str) -> int:
    return next(i for i, s in enumerate(simulate()) if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=["random"])


# --- the arithmetic ----------------------------------------------------------


def test_eight_switches_are_more_than_800_tbps():
    """Dell's 'more than 800 Tb/s' per networking rack is 8 x 102.4."""
    assert SWITCHES_PER_RACK == 8
    assert rack_tbps() == pytest.approx(8 * SWITCH_TBPS) == pytest.approx(819.2)
    assert rack_tbps() > 800
    assert ARITHMETIC.rack_tbps == rack_tbps()


def test_rack_flow_is_the_per_switch_figure_multiplied():
    """NVIDIA: multiply the flow rate by the switches per rack."""
    assert rack_flow_lpm() == pytest.approx(SWITCHES_PER_RACK * SWITCH_FLOW_LPM)
    assert rack_flow_lpm() == 45.6
    assert rack_flow_lpm(16) == 91.2


def test_the_fan_count_is_computed_from_the_listed_figure():
    """Eight times NVIDIA's fan-unit count for the SN6600-LD (none); the
    same sum for the air-cooled SN6600 is 40."""
    assert FAN_UNITS_PER_SWITCH == 0
    assert fans_in_rack() == SWITCHES_PER_RACK * FAN_UNITS_PER_SWITCH == 0
    assert SWITCHES_PER_RACK * AIR_SIBLING_FAN_UNITS == 40


def test_the_air_cooled_sibling_costs_more_space_and_more_power():
    assert AIR_SIBLING_RACK_UNITS * SWITCHES_PER_RACK == 24
    assert RACK_UNITS_PER_SWITCH * SWITCHES_PER_RACK == 16
    assert AIR_SIBLING_TYPICAL_WATTS * SWITCHES_PER_RACK == 31_520
    assert AIR_SIBLING_TYPICAL_WATTS > SWITCH_TYPICAL_WATTS


def test_the_ledger_routes_heat_by_geometry_not_by_assertion():
    """A component on the plate goes to liquid; one off it goes to air. The
    busbar is a real region with no plate under it, so a load placed there
    lands in the air column — the zero is not a copy of the IT figure."""
    assert heat_ledger({"asic": 100}) == (800, 800, 0)
    assert not on_cold_plate("busbar")
    assert heat_ledger({"asic": 100, "busbar": 10}) == (880, 800, 80)
    assert heat_ledger({}) == (0, 0, 0)


def test_every_heat_source_is_on_the_plate():
    for r in ANATOMY.regions:
        if r.kind in HEAT_KINDS:
            assert on_cold_plate(r.id), r.id


def test_coolant_rise_is_q_over_mdot_cp():
    m_dot = 45.6 / 60 * COOLANT_DENSITY_KG_PER_L
    expected = 26_400 / (m_dot * COOLANT_CP_J_PER_KG_K)
    assert coolant_rise_c(26_400, 45.6) == pytest.approx(expected, abs=0.05) == 8.7
    assert coolant_rise_c(26_400, 0) == 0.0
    # Twice the flow, half the rise.
    assert coolant_rise_c(26_400, 91.2) == pytest.approx(expected / 2, abs=0.06)


# --- the trace ---------------------------------------------------------------


def test_no_watt_ever_leaves_in_air_and_there_are_no_fans():
    """The hero counters: both zero on every step."""
    for s in simulate():
        assert s.air_watts == 0, f"step {s.step}"
        assert s.fans_in_rack == 0, f"step {s.step}"


def test_liquid_heat_equals_electrical_load_exactly():
    """The ledger closes with no tolerance on every step."""
    for s in simulate():
        assert s.liquid_watts + s.air_watts == s.it_watts, f"step {s.step}"
        assert s.liquid_watts == s.it_watts


def test_full_load_is_the_published_typical_power():
    final = simulate()[-1]
    assert final.it_watts == SWITCHES_PER_RACK * SWITCH_TYPICAL_WATTS == 26_400
    assert final.coolant_rise_c == 8.7
    assert final.switching_tbps == 819.2


def test_flow_comes_strictly_before_the_first_watt():
    trace = simulate()
    first_flow = next(i for i, s in enumerate(trace) if s.flow_lpm > 0)
    first_watt = next(i for i, s in enumerate(trace) if s.it_watts > 0)
    assert first_flow < _first("verify") < first_watt == _first("power")
    flows = [s.flow_lpm for s in trace]
    assert flows == sorted(flows)


def test_every_powered_step_has_design_flow_and_a_flooded_loop():
    for s in simulate():
        if s.it_watts > 0:
            assert s.flow_lpm == rack_flow_lpm(), f"step {s.step}"
            assert s.switches_flooded == SWITCHES_PER_RACK
            assert set(LOOP) | {"facility"} <= set(s.active_regions), f"step {s.step}"


def test_the_plumbing_phases_draw_nothing_and_link_nothing():
    for s in simulate():
        if s.phase in PLUMBING_PHASES:
            assert s.it_watts == 0 and s.links_up == 0 and s.switching_tbps == 0
            assert "busbar" not in s.active_regions, f"step {s.step}"
        else:
            assert "busbar" in s.active_regions, f"step {s.step}"


def test_flooding_is_all_or_nothing_and_happens_at_the_fill():
    trace = simulate()
    fill = _first("fill")
    for i, s in enumerate(trace):
        assert s.switches_flooded == (0 if i < fill else SWITCHES_PER_RACK), s.step


def test_links_come_last_after_flow_power_and_software():
    """Flow before links, with everything else in between."""
    trace = simulate()
    first_link = next(i for i, s in enumerate(trace) if s.links_up > 0)
    assert _first("verify") < _first("power") < _first("nos") < first_link
    assert first_link == _first("linktrain")
    for i, s in enumerate(trace):
        expected = PORTS_PER_SWITCH * SWITCHES_PER_RACK if i >= first_link else 0
        assert s.links_up == expected == (1024 if i >= first_link else 0)
        assert s.switching_tbps == (rack_tbps() if s.links_up else 0)


def test_optics_light_only_once_links_are_up_and_asic_only_after_the_nos():
    for s in simulate():
        assert ("cages" in s.active_regions) == (s.links_up > 0), s.step
        assert ("asic" in s.active_regions) == (
            s.phase in {"nos", "linktrain", "traffic", "steady"}
        ), s.step


def test_power_is_monotonic_to_full_load():
    watts = [s.it_watts for s in simulate()]
    assert watts == sorted(watts)


def test_fill_and_purge_is_the_longest_stage():
    """The honest cost of having no fans: the loop must be fully flooded
    first. It holds the unique maximum dwell."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "fill"


def test_switches_and_manifolds_light_in_lockstep():
    """Eight parallel branches: no switch is special, and the manifolds are
    a pair."""
    for s in simulate():
        active = set(s.active_regions)
        for group in (SWITCHES, MANIFOLDS):
            lit = active & set(group)
            assert not lit or lit == set(group), f"step {s.step}: {sorted(lit)}"


def test_the_rise_is_recomputed_from_the_ledger_on_every_step():
    for s in simulate():
        assert s.coolant_rise_c == coolant_rise_c(s.liquid_watts, s.flow_lpm), s.step
