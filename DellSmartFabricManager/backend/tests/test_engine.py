"""Full-trace invariants for the SmartFabric Manager intent engine.

House style: assert over the whole ``simulate()`` trace, no HTTP layer. Every
counter is recomputed here from the switch and link tables the trace
carries, so a counter typed in by hand would fail, and the two claims that
exist to be zero are each checked against a counterfactual that makes them
non-zero."""

from __future__ import annotations

from typing import get_args

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY, LEAVES, RACKS, SPINES
from app.engine import (
    CROSSED_PAIR,
    INTENT_INFO,
    INTENT_VALUES,
    PHASES,
    SWITCHES,
    DeployRefused,
    bring_up,
    deploy_allowed,
    deploy_cost,
    derive_all,
    derive_config,
    discover,
    is_miscabled,
    leaves_isolated_by_one_spine_loss,
    link_status,
    miscabled_links_carrying,
    move_crossed_cables,
    new_fabric,
    push,
    push_without_validation,
    read_cabling,
    simulate,
    validation_cost,
)
from app.models import IntentPhase, IntentState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = list(PHASES)
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
MANAGER_KINDS = {"blueprint", "intent", "derive", "validate", "deploy", "monitor", "integration"}
BLUEPRINT = {l.id: (l.spine, l.spine_port) for l in ANATOMY.links}


def _one(phase: str) -> IntentState:
    found = [s for s in simulate() if s.phase == phase]
    assert len(found) == 1, phase
    return found[0]


def _kinds(state: IntentState) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def _ready_fabric(*, miscabled: bool) -> dict:
    """A fabric taken as far as discovery, the way the trace does it."""
    fabric = new_fabric(miscabled=miscabled)
    derive_all(fabric)
    discover(fabric)
    return fabric


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_phases_match_the_model_one_step_each():
    assert PHASE_ORDER == list(get_args(IntentPhase))
    assert [s.phase for s in simulate()] == PHASE_ORDER


def test_the_fabric_is_two_spines_four_leaves_and_eight_links():
    for s in simulate():
        assert [sw.id for sw in s.switches] == list(SWITCHES) == [*SPINES, *LEAVES]
        assert [sw.role for sw in s.switches] == ["spine"] * 2 + ["leaf"] * 4
        assert [l.id for l in s.links] == [l.id for l in ANATOMY.links]
        for l in s.links:
            assert (l.blueprint_spine, l.blueprint_port) == BLUEPRINT[l.id]
            assert KIND[l.leaf] == "leaf" and KIND[l.cabled_spine] == "spine"


# --- the derivation is real ---------------------------------------------------


def test_the_configuration_is_a_function_of_the_intent_and_the_wiring_plan():
    """Every switch gets a different configuration, each line set is the
    same on every call, and each port stanza names the neighbour the
    blueprint gives that port."""
    configs = {sw: derive_config(sw) for sw in SWITCHES}
    assert configs == INTENT_INFO.configs
    assert len({tuple(c) for c in configs.values()}) == len(SWITCHES)
    for sw, lines in configs.items():
        assert len(lines) == len(set(lines)), sw
        assert lines[0] == f"hostname {INTENT_INFO.name}-{sw}"
    for link in ANATOMY.links:
        leaf_line = f"port {link.leaf_port}: to {INTENT_INFO.name}-{link.spine} {link.spine_port}"
        spine_line = f"port {link.spine_port}: to {INTENT_INFO.name}-{link.leaf} {link.leaf_port}"
        assert leaf_line in configs[link.leaf]
        assert spine_line in configs[link.spine]
    # Loopbacks and leaf AS numbers are unique: nothing was copied and left unedited.
    loopbacks = [c[1] for c in configs.values()]
    assert len(set(loopbacks)) == len(SWITCHES)
    leaf_as = [configs[leaf][2] for leaf in LEAVES]
    assert len(set(leaf_as)) == len(LEAVES)
    assert {configs[s][2] for s in SPINES} == {"bgp as 65000"}


def test_dells_gpu_fabric_defaults_are_on_every_switch():
    for sw in SWITCHES:
        text = "\n".join(derive_config(sw))
        assert "RoCEv2" in text and "PFC watchdog" in text and "DLB" in text


def test_nine_inputs_become_ninety_lines():
    assert len(INTENT_VALUES) == len(INTENT_INFO.values) == 9
    total = sum(len(derive_config(sw)) for sw in SWITCHES)
    assert total == 2 * 17 + 4 * 14 == 90
    for s in simulate():
        declared = PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("intent")
        assert s.operator_inputs == (9 if declared else 0), s.step
        derived = PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("derive")
        assert s.config_lines_derived == (total if derived else 0), s.step


# --- every counter is computed from the tables --------------------------------


def test_every_counter_is_recomputed_from_the_served_tables():
    for s in simulate():
        assert s.config_lines_derived == sum(sw.lines_derived for sw in s.switches)
        assert s.config_lines_pushed == sum(sw.lines_pushed for sw in s.switches)
        assert s.switches_discovered == sum(sw.discovered for sw in s.switches)
        assert s.switches_configured == sum(sw.configured for sw in s.switches)
        assert s.switches_configured_by_hand == sum(1 for sw in s.switches if sw.lines_typed)
        miscabled = [l for l in s.links
                     if (l.cabled_spine, l.cabled_port) != (l.blueprint_spine, l.blueprint_port)]
        assert s.links_actually_miscabled == len(miscabled), s.step
        assert s.links_carrying_traffic == sum(l.carrying for l in s.links)
        assert s.miscabled_links_carrying_traffic == sum(l.carrying for l in miscabled)
        read = all(l.observed_spine is not None for l in s.links)
        if not read:
            assert s.links_matching is None and s.links_mismatched is None, s.step
            assert all(l.status == "unread" for l in s.links)
            assert s.validation_status == "not-run"
            continue
        for l in s.links:
            seen = (l.observed_spine, l.observed_port)
            want = "match" if seen == (l.blueprint_spine, l.blueprint_port) else "mismatch"
            assert l.status == want, (s.step, l.id)
        assert s.links_matching == sum(l.status == "match" for l in s.links)
        assert s.links_mismatched == sum(l.status == "mismatch" for l in s.links)
        assert s.links_matching + s.links_mismatched == len(s.links)
        reach = {}
        for l in s.links:
            reach.setdefault(l.leaf, set()).add(l.cabled_spine)
        assert s.leaves_one_failure_from_isolation == sum(
            1 for spines in reach.values() if len(spines) < len(SPINES)
        )


# --- hero counter 1: no switch is configured by hand --------------------------


def test_no_switch_is_ever_configured_by_hand():
    for s in simulate():
        assert s.switches_configured_by_hand == 0, s.step
        assert all(sw.lines_typed == 0 for sw in s.switches), s.step


def test_the_ledger_closes_lines_pushed_equal_lines_derived():
    """Nothing is on a switch that the manager did not derive, and nothing
    it derived is missing: switch by switch, from the deploy on."""
    for s in simulate():
        deployed = PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("deploy")
        for sw in s.switches:
            assert sw.lines_pushed == (sw.lines_derived if deployed else 0), (s.step, sw.id)
            assert sw.configured == deployed
    assert _one("deploy").config_lines_pushed == 90


def test_a_hand_typed_line_would_be_counted_and_the_model_refuses_it():
    """The counter is not a constant: put one typed line on one switch and
    the engine counts it, and the state model will not carry the result."""
    fabric = _ready_fabric(miscabled=False)
    read_cabling(fabric)
    push(fabric)
    fabric["switches"]["leaf-2"]["typed"].append("port Eth1/3: something a person added")
    derived = set(fabric["switches"]["leaf-2"]["derived"])
    on_switch = [*fabric["switches"]["leaf-2"]["pushed"], *fabric["switches"]["leaf-2"]["typed"]]
    assert sum(1 for line in on_switch if line not in derived) == 1
    final = simulate()[-1].model_dump()
    with pytest.raises(ValidationError):
        IntentState(**{**final, "switches_configured_by_hand": 1})


def test_the_operator_types_nothing_after_the_intent():
    counts = [s.operator_inputs for s in simulate()]
    assert counts == sorted(counts)
    assert set(counts) == {0, 9}


# --- hero counter 2: no miscabled link carries traffic ------------------------


def test_no_miscabled_link_ever_carries_traffic():
    for s in simulate():
        assert s.miscabled_links_carrying_traffic == 0, s.step
        for l in s.links:
            if l.carrying:
                assert (l.cabled_spine, l.cabled_port) == (l.blueprint_spine, l.blueprint_port)
                assert l.status == "match" and l.configured


def test_the_cabling_really_is_wrong_at_the_start():
    """The claim is tested, not asserted in a vacuum: two cables are
    genuinely miscabled, and they are a swap, so no port is empty."""
    first = simulate()[0]
    wrong = [l for l in first.links
             if (l.cabled_spine, l.cabled_port) != (l.blueprint_spine, l.blueprint_port)]
    assert sorted(l.id for l in wrong) == sorted(CROSSED_PAIR)
    a, b = wrong
    assert (a.cabled_spine, a.cabled_port) == (b.blueprint_spine, b.blueprint_port)
    assert (b.cabled_spine, b.cabled_port) == (a.blueprint_spine, a.blueprint_port)
    # Every spine port still holds exactly one cable.
    ends = [(l.cabled_spine, l.cabled_port) for l in first.links]
    assert sorted(ends) == sorted(BLUEPRINT.values())
    # And the damage is the dangerous kind: two leaves hang from one spine each.
    assert first.leaves_one_failure_from_isolation == 2


def test_without_the_gate_two_miscabled_links_would_carry_traffic():
    """The counterfactual. A controller that pushes without checking brings
    every session up on the crossed cabling: nothing looks wrong, two
    miscabled links are in service, and two racks each depend on one spine."""
    fabric = _ready_fabric(miscabled=True)
    push_without_validation(fabric)
    bring_up(fabric)
    assert all(l["carrying"] for l in fabric["links"])
    assert miscabled_links_carrying(fabric) == 2
    assert leaves_isolated_by_one_spine_loss(fabric) == {"leaf-3", "leaf-4"}


def test_the_push_refuses_until_the_cabling_is_read_and_matches():
    fabric = _ready_fabric(miscabled=True)
    # Not read at all.
    assert not deploy_allowed(fabric)
    with pytest.raises(DeployRefused):
        push(fabric)
    # Read, and wrong.
    read_cabling(fabric)
    assert [l["id"] for l in fabric["links"] if link_status(l) == "mismatch"] == list(CROSSED_PAIR)
    with pytest.raises(DeployRefused):
        push(fabric)
    # Fixed, but not read again: a repair nobody has seen does not count.
    assert move_crossed_cables(fabric) == 2
    assert not any(is_miscabled(l) for l in fabric["links"])
    assert not deploy_allowed(fabric)
    with pytest.raises(DeployRefused):
        push(fabric)
    assert all(not row["pushed"] for row in fabric["switches"].values())
    # Read again: now it goes.
    read_cabling(fabric)
    assert deploy_allowed(fabric)
    push(fabric)
    assert all(row["pushed"] == row["derived"] for row in fabric["switches"].values())


def test_a_correctly_cabled_fabric_needs_no_hands_at_all():
    fabric = _ready_fabric(miscabled=False)
    read_cabling(fabric)
    assert deploy_allowed(fabric)
    assert move_crossed_cables(fabric) == 0
    assert deploy_allowed(fabric)  # nothing moved, so the reading is still current
    assert leaves_isolated_by_one_spine_loss(fabric) == set()


def test_nothing_is_pushed_before_validation_passes():
    trace = simulate()
    passed = next(i for i, s in enumerate(trace) if s.validation_status == "passed")
    assert trace[passed].phase == "revalidate"
    for s in trace[: passed + 1]:
        assert s.config_lines_pushed == 0 and s.switches_configured == 0, s.step
        assert not any(l.configured or l.carrying for l in s.links), s.step
    for s in trace:
        if s.config_lines_pushed:
            assert s.validation_status == "passed" and s.deploy_allowed, s.step


def test_the_gate_is_exactly_read_matching_and_current():
    for s in simulate():
        want = (
            s.validation_status == "passed"
            and s.links_mismatched == 0
            and s.switches_discovered == len(s.switches)
        )
        assert s.deploy_allowed == want, s.step
    assert [s.phase for s in simulate() if s.deploy_allowed][0] == "revalidate"


# --- the sequence -------------------------------------------------------------


def test_validation_catches_the_crossed_pair():
    v = _one("validate")
    assert (v.links_matching, v.links_mismatched) == (6, 2)
    assert sorted(l.id for l in v.links if l.status == "mismatch") == sorted(CROSSED_PAIR)
    assert v.validation_status == "failed" and not v.deploy_allowed
    assert v.switches_discovered == 6


def test_discovery_precedes_validation_and_reads_no_cabling():
    d = _one("discover")
    assert d.switches_discovered == 6
    assert d.links_matching is None and d.validation_status == "not-run"
    assert _one("derive").switches_discovered == 0


def test_only_a_person_moves_a_cable_and_the_manager_does_not_know_until_it_reads():
    r = _one("recable")
    assert r.cables_moved_by_hand == 2
    assert _kinds(r) == {"leaf"} and set(r.active_regions) == {"leaf-3", "leaf-4"}
    # The twin's view is fixed; the manager's is one step behind.
    assert r.links_actually_miscabled == 0 and r.links_mismatched == 2
    assert r.validation_status == "stale" and not r.deploy_allowed
    after = _one("revalidate")
    assert after.links_mismatched == 0 and after.validation_status == "passed"
    # Cables move on that step and no other.
    moved = [s.cables_moved_by_hand for s in simulate()]
    assert moved == [0] * 6 + [2] * 5
    cabling = [[(l.cabled_spine, l.cabled_port) for l in s.links] for s in simulate()]
    for i, (a, b) in enumerate(zip(cabling, cabling[1:]), start=1):
        assert (a != b) == (simulate()[i].phase == "recable")


def test_the_manager_reads_the_fabric_only_when_validating():
    observed = [[(l.observed_spine, l.observed_port) for l in s.links] for s in simulate()]
    trace = simulate()
    for i, (a, b) in enumerate(zip(observed, observed[1:]), start=1):
        assert (a != b) == (trace[i].phase in ("validate", "revalidate")), trace[i].phase


def test_revalidation_reads_every_link_not_only_the_two_that_moved():
    after = _one("revalidate")
    assert after.links_matching == len(after.links) == 8
    for l in after.links:
        assert (l.observed_spine, l.observed_port) == (l.cabled_spine, l.cabled_port)


def test_the_finished_fabric_survives_the_loss_of_either_spine():
    for s in simulate():
        fixed = PHASE_ORDER.index(s.phase) >= PHASE_ORDER.index("recable")
        assert s.leaves_one_failure_from_isolation == (0 if fixed else 2), s.step
    last = simulate()[-1]
    assert last.links_carrying_traffic == 8 and last.switches_configured == 6
    reach = {}
    for l in last.links:
        assert l.carrying
        reach.setdefault(l.leaf, set()).add(l.cabled_spine)
    assert all(spines == set(SPINES) for spines in reach.values())


# --- where the manager is, and is not ----------------------------------------


def test_the_manager_is_never_in_the_data_path():
    """On the step where traffic starts, nothing of the manager is lit and
    neither is the management network."""
    f = _one("fabric")
    assert f.links_carrying_traffic == 8
    assert _kinds(f) == {"spine", "leaf", "endpoint"}
    assert set(RACKS) <= set(f.active_regions)


def test_racks_are_lit_only_once_traffic_flows():
    for s in simulate():
        assert bool(set(RACKS) & set(s.active_regions)) == (s.links_carrying_traffic > 0), s.step


def test_the_manager_reaches_a_switch_only_over_the_management_network():
    for s in simulate():
        manager = _kinds(s) & MANAGER_KINDS
        switches = _kinds(s) & {"spine", "leaf"}
        if manager and switches:
            assert "oob" in s.active_regions, s.step
        if "oob" in s.active_regions:
            assert manager and switches, s.step


def test_the_unpublished_integration_is_never_lit():
    for s in simulate():
        assert "integrations" not in s.active_regions, s.step


def test_validate_lights_the_blueprint_it_checks_against():
    for phase in ("validate", "revalidate"):
        s = _one(phase)
        assert {"blueprint-user", "validate", "oob", *SWITCHES} == set(s.active_regions)


# --- the honest longest stage -------------------------------------------------


def test_the_first_cabling_validation_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(costs)
    assert costs.count(longest) == 1
    assert trace[costs.index(longest)].phase == "validate"
    fabric = new_fabric()
    assert longest == validation_cost(fabric, cold=True) == 8 + 6
    assert _one("revalidate").cycle_cost == validation_cost(fabric, cold=False) == 8
    assert _one("deploy").cycle_cost == deploy_cost(fabric) == 6
    # Checking twice costs more than pushing once, and the twin says so.
    assert _one("validate").cycle_cost + _one("revalidate").cycle_cost > _one("deploy").cycle_cost


def test_copy_labels_what_is_the_twins_reading():
    v = _one("validate")
    assert "this twin's reading" in v.description
    assert "illustrative" in simulate()[-1].description
