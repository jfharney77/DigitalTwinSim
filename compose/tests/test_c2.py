"""C2 — the CDU's limits come back as compute throttling (closed loop with C1)."""

from __future__ import annotations

import copy

from compose import Chain, Link, assert_seams, presets, run
from compose import constants as K

LINKS = (Link("c1", "PhysicsCompute", "PhysicsCDU", {"racks": 2}),
         Link("c2", "PhysicsCDU", "PhysicsCompute"))


def _loop(cdu: dict) -> Chain:
    return Chain(id="t-c2", scenarios={"PhysicsCompute": presets.XE9712_RAMP, "PhysicsCDU": cdu},
                 links=LINKS, closed=True)


def test_closed_loop_converges_and_is_deterministic():
    first = run(presets.chain("closed-loop"))
    second = run(presets.chain("closed-loop"))
    assert first.model_dump_json() == second.model_dump_json()
    # Re-pinned November 2026. This loop used to settle in at most 12 passes
    # with a monotone residual, because PhysicsCDU capped at a 63 °C silicon
    # target and the damped cap was the only thing coming back. With that
    # target at 85 °C the CDU never caps; the rack's own 65 °C coolant-return
    # throttle acts instead. It is bang-bang, so the settled run is a
    # sawtooth and the residual rings on the way down. Re-pinned December
    # 2026 (PhysicsCDU's counterflow exchanger, DCI-018): 40 °C water alone
    # is absorbed, so the preset day also starves the facility branch to 18%
    # at 300 s, and the loop takes 16 passes. Re-pinned 2026-12-10
    # (DCI-125): PhysicsCDU now reads Dow's 30% propylene-glycol table every
    # tick, and the same preset day takes 17 passes. Re-pinned 2027-01-01
    # (IMP-982): PhysicsCompute's water has the density of its temperature,
    # so the rack returns a little warmer and the loop takes 19 passes.
    assert first.converged and 1 < first.iterations <= K.value("fixed_point_max_iter")
    assert first.iterations == 19
    assert first.residual_history[-1] < 0.005
    # It rings, but inside a shrinking envelope: each third of the history
    # peaks lower than the one before.
    h = first.residual_history
    third = len(h) // 3
    peaks = [max(h[:third]), max(h[third:2 * third]), max(h[2 * third:])]
    assert peaks[0] > peaks[1] > peaks[2], peaks
    assert_seams(first)
    # What comes back from the CDU is its supply temperature, not a cap.
    assert min(first.iteration_log[0].series["cap_pct"]) == 100.0
    assert min(first.iteration_log[-1].series["cap_pct"]) == 100.0
    cdu = next(s for s in first.stages if s.id == "PhysicsCDU")
    compute = next(s for s in first.stages if s.id == "PhysicsCompute")
    assert all(s["trips"] == 0 for s in cdu.trace)
    assert max(s["chipTempC"] for s in cdu.trace) < 85.0
    assert max(s["secSupplyC"] for s in cdu.trace) > 50.0
    assert sum(1 for s in compute.trace if s["gpusThrottled"]) > 100, (
        "the rack's own protection is what costs the tokens")


def test_a_design_day_needs_one_pass():
    trace = run(_loop({}))
    assert trace.converged and trace.iterations == 1
    assert_seams(trace)


def test_warm_water_day_costs_tokens_in_the_coupled_run():
    trace = run(presets.chain("closed-loop"))
    tokens = next(s for s in trace.seams if "tokens" in s.identity)
    assert tokens.holds and tokens.lhs < tokens.rhs, "coupled strictly below open loop"
    design = run(_loop({}))
    same = next(s for s in design.seams if "tokens" in s.identity)
    assert same.lhs == same.rhs, "with nothing wrong the loop costs nothing"


def test_uncoordinated_policy_trips_restrict_the_right_trays():
    """C2 turns a tripped CDU bank into restricted trays. Since November 2026
    the closed loop cannot reach a trip on its own (see the next test), so the
    mapping is exercised on a CDU run that does trip: six banks flat out,
    uncoordinated, on 40 °C facility water with the facility branch starved
    to 18% of its design flow (40 °C water alone is absorbed since PhysicsCDU's
    December 2026 exchanger)."""
    from compose.couplings import c2_cdu_caps_to_compute as c2
    from compose.runner import run_engine

    cdu = run_engine("PhysicsCDU", {
        "config": {"trayGroups": 6, "policy": "uncoordinated"},
        "events": [{"atS": 200, "action": "set-facility-supply", "value": 40},
                   {"atS": 300, "action": "set-facility-flow-cap", "value": 18}],
    })
    tripped = [i for i, status in enumerate(cdu.trace[-1].bank_status) if status == "tripped"]
    assert len(tripped) >= 2, "the panic run trips banks"
    n = len(cdu.trace)
    _, injected, _ = c2.adapt(cdu.trace, presets.XE9712_RAMP, [1.0] * n, 340.0, 18)
    restricted = sorted(e["index"] for e in injected if e["action"] == "restrict-tray")
    assert restricted == sorted(t for bank in tripped for t in range(3 * bank, 3 * bank + 3))


def test_the_coupled_rack_protects_itself_before_any_bank_trips():
    """The uncoordinated warm-water day, coupled. Before November 2026 this
    run tripped CDU banks at 65 °C silicon. With an 87 °C trip the rack's own
    coolant-return throttle acts first, the CDU's lumped silicon never gets
    there, and the IRC's policy makes no difference to the coupled run."""
    panic = copy.deepcopy(presets.WARM_WATER)
    panic["config"] = {"policy": "uncoordinated"}
    trace = run(_loop(panic))
    assert trace.converged and trace.iterations <= K.value("fixed_point_max_iter")
    cdu = next(s for s in trace.stages if s.id == "PhysicsCDU")
    compute = next(s for s in trace.stages if s.id == "PhysicsCompute")
    assert set(cdu.trace[-1]["bankStatus"]) == {"online"}
    assert not [e for e in compute.injected_events if e["action"] == "restrict-tray"]
    assert sum(1 for s in compute.trace if s["gpusThrottled"]) > 100
    coordinated = run(_loop(presets.WARM_WATER))
    tokens = lambda t: next(s for s in t.seams if "tokens" in s.identity).lhs
    assert tokens(trace) == tokens(coordinated)
