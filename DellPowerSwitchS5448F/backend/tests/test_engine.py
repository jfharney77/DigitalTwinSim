"""Full-trace invariants for the S5448F-ON pair engine, plus the arithmetic
the one idea rests on, pinned directly (house style: assert over the whole
simulate() trace, no HTTP layer)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ARITHMETIC,
    BONDS,
    DELAY_RESTORE_SECONDS,
    DUAL_HOMED,
    LEAF_A,
    LEAF_B,
    LEAVES,
    PUBLISHED_FABRIC_GBPS,
    SERVERS,
    SERVERS_DRAWN,
    SINGLE_HOMED,
    bond_is_down,
    bond_members,
    bonds_down,
    capacity_percent,
    oversubscription,
    server_facing_gbps,
    simulate,
    spine_uplink_ports,
    switch_fabric_gbps,
    uplink_gbps,
)
from app.models import FabricState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "boot", "pair", "bond", "traffic",
    "stage", "reload", "rejoin", "restore", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
DEGRADED_PHASES = {"reload", "rejoin"}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_every_phase_is_visited():
    assert [p for p in PHASE_ORDER if any(s.phase == p for s in simulate())] == PHASE_ORDER


# --- the arithmetic ----------------------------------------------------------


def test_the_published_fabric_capacity_is_every_port_both_ways():
    """Dell's 16 Tb/s full-duplex figure is not taken on trust: it is 48
    ports of 100 GbE plus 8 of 400 GbE, counted in both directions."""
    assert switch_fabric_gbps() == 2 * (48 * 100 + 8 * 400) == 16_000
    assert switch_fabric_gbps() == PUBLISHED_FABRIC_GBPS
    assert ARITHMETIC.switch_fabric_gbps == 16_000


def test_a_bond_has_one_member_per_forwarding_leaf_it_is_cabled_to():
    assert bond_members(LEAVES, DUAL_HOMED) == 2
    assert bond_members((LEAF_A,), DUAL_HOMED) == 1
    assert bond_members((LEAF_B,), DUAL_HOMED) == 1
    assert bond_members((), DUAL_HOMED) == 0
    # A single-homed server only ever has the leaf it is cabled to.
    assert bond_members(LEAVES, SINGLE_HOMED) == 1
    assert bond_members((LEAF_A,), SINGLE_HOMED) == 0


def test_the_hero_counter_can_be_nonzero():
    """bondsDown is computed, so it must be able to say something other
    than 0. With no leaf forwarding every bond is down; with the wrong leaf
    forwarding a single-homed rack is down; and a bond that never formed is
    not 'down'."""
    assert bonds_down(True, (), DUAL_HOMED) == SERVERS == 48
    assert bonds_down(True, (LEAF_A,), SINGLE_HOMED) == 48
    assert bonds_down(True, (LEAF_A,), DUAL_HOMED) == 0
    assert bonds_down(True, (LEAF_B,), DUAL_HOMED) == 0
    assert bonds_down(False, (), DUAL_HOMED) == 0
    assert bond_is_down(True, 0) and not bond_is_down(True, 1)


def test_capacity_is_ports_times_speed_over_forwarding_leaves():
    assert spine_uplink_ports() == 6
    assert server_facing_gbps(LEAVES) == 9_600 and server_facing_gbps((LEAF_A,)) == 4_800
    assert uplink_gbps(LEAVES) == 4_800 and uplink_gbps((LEAF_A,)) == 2_400
    assert capacity_percent(LEAVES) == 100
    assert capacity_percent((LEAF_A,)) == 50
    assert capacity_percent(()) == 0
    assert oversubscription() == pytest.approx(2.0)
    # A leaf never has more ports assigned than it has.
    assert ARITHMETIC.interconnect_ports + ARITHMETIC.spine_uplink_ports == ARITHMETIC.uplink_ports
    assert ARITHMETIC.bond_gbps == 200


# --- the trace ---------------------------------------------------------------


def test_no_bond_is_ever_down():
    """The hero counter: on every step, zero bonds down."""
    for s in simulate():
        assert s.bonds_down == 0, f"step {s.step}"


def test_leaf_versions_are_the_versions_the_domain_counts():
    for s in simulate():
        running = {s.leaf_versions[leaf] for leaf in s.leaves_up}
        assert len(running) == s.versions_in_domain, f"step {s.step}"
    trace = simulate()
    assert [s.leaf_versions[LEAF_A] for s in trace] == [1] * 13
    assert [s.leaf_versions[LEAF_B] for s in trace] == [1] * 9 + [2] * 4


def test_the_map_fixture_is_the_engines_trace():
    """frontend/test/fabricGlyphs.test.ts draws from this file."""
    fixture = Path(__file__).parents[2] / "frontend" / "test" / "fixtures" / "trace.json"
    assert json.loads(fixture.read_text()) == _map_fixture()


def _map_fixture() -> dict:
    keys = ("leaves_up", "leaves_forwarding", "leaf_versions", "versions_in_domain",
            "bond_members_up", "server_facing_gbps", "elapsed_seconds")
    states = [s.model_dump(by_alias=True) for s in simulate()]
    camel = [FabricState.model_fields[k].alias or k for k in keys]
    return {
        "arithmetic": ARITHMETIC.model_dump(by_alias=True),
        "trace": [{k: s[k] for k in camel} for s in states],
    }


def test_the_claim_is_tested_under_a_real_outage():
    """Zero bonds down proves nothing unless a leaf is really away. There
    are steps where leaf B is not even up, the bonds exist, and they are
    still all up."""
    away = [s for s in simulate() if s.bonds_up and LEAF_B not in s.leaves_up]
    assert away, "the trace never takes a leaf away from formed bonds"
    for s in away:
        assert s.bonds_up == SERVERS and s.bonds_down == 0
        assert s.bond_members_up == 1


def test_a_single_switch_would_have_taken_the_rack_down():
    """The counterfactual: the same reload with one top-of-rack switch puts
    all 48 servers offline, exactly while that switch is not up."""
    trace = simulate()
    assert max(s.single_switch_servers_down for s in trace) == SERVERS
    for s in trace:
        expected = SERVERS if (s.bonds_up and LEAF_B not in s.leaves_up) else 0
        assert s.single_switch_servers_down == expected, f"step {s.step}"
        assert s.bonds_down <= s.single_switch_servers_down


def test_every_counter_is_recomputed_from_the_leaf_states():
    """No counter is typed in: each follows from which leaves forward."""
    for s in simulate():
        fwd = tuple(s.leaves_forwarding)
        formed = s.bonds_up > 0
        assert s.bond_members_up == (bond_members(fwd, DUAL_HOMED) if formed else 0)
        assert s.bonds_down == bonds_down(formed, fwd, DUAL_HOMED)
        assert s.bonds_up + s.bonds_down in (0, SERVERS)
        assert s.server_facing_gbps == server_facing_gbps(fwd)
        assert s.uplink_gbps == uplink_gbps(fwd)
        assert s.capacity_percent == capacity_percent(fwd)


def test_forwarding_implies_up_and_a_formed_pair():
    for s in simulate():
        assert set(s.leaves_forwarding) <= set(s.leaves_up) <= set(LEAVES), s.step
        if s.leaves_forwarding:
            assert s.pair_formed, f"step {s.step}: forwarding before the pair formed"


def test_the_honest_cost_capacity_halves_while_a_leaf_is_out():
    """From the reload until delay-restore expires the rack has exactly half
    its capacity on both sides, and one member per bond."""
    trace = simulate()
    degraded = [s for s in trace if s.phase in DEGRADED_PHASES]
    assert len(degraded) >= 3
    for s in degraded:
        assert s.capacity_percent == 50, f"step {s.step}"
        assert s.bond_members_up == 1
        assert s.server_facing_gbps == 4_800 and s.uplink_gbps == 2_400
        assert s.leaves_forwarding == [LEAF_A]
    for s in trace:
        if s.phase in {"traffic", "stage", "restore", "steady"}:
            assert s.capacity_percent == 100 and s.bond_members_up == 2, s.step


def test_up_is_not_forwarding_during_delay_restore():
    """A rejoined leaf is up and holds its server ports down: the rejoin
    phase has both leaves up and only one forwarding."""
    rejoin = [s for s in simulate() if s.phase == "rejoin"]
    assert rejoin
    for s in rejoin:
        assert set(s.leaves_up) == set(LEAVES)
        assert s.leaves_forwarding == [LEAF_A]


def test_delay_restore_lasts_its_published_default():
    """The 90 s the rejoin phase spends is Dell's OS10 default, not a guess."""
    rejoin = [s for s in simulate() if s.phase == "rejoin"]
    assert rejoin[-1].elapsed_seconds - rejoin[0].elapsed_seconds == DELAY_RESTORE_SECONDS == 90
    assert ARITHMETIC.delay_restore_seconds == 90 and ARITHMETIC.heartbeat_seconds == 30


def test_the_secondary_is_upgraded_and_the_primary_never_changes():
    """Dell's order: secondary first. Leaf A is primary from the election
    to the end, and it is leaf B that goes away."""
    trace = simulate()
    elected = next(i for i, s in enumerate(trace) if s.primary_leaf)
    for i, s in enumerate(trace):
        assert s.primary_leaf == ("" if i < elected else LEAF_A), s.step
        if s.bonds_up:
            assert LEAF_A in s.leaves_forwarding, f"step {s.step}: the primary stopped forwarding"


def test_the_pair_forms_before_any_bond():
    trace = simulate()
    paired = next(i for i, s in enumerate(trace) if s.pair_formed)
    bonded = next(i for i, s in enumerate(trace) if s.bonds_up)
    assert paired < bonded
    for s in trace[paired:]:
        assert s.pair_formed, "the shared identity is never withdrawn"


def test_versions_are_mixed_only_after_the_upgraded_leaf_returns():
    trace = simulate()
    versions = [s.versions_in_domain for s in trace]
    assert versions[0] == 0 and max(versions) == 2
    first_mixed = versions.index(2)
    assert trace[first_mixed].phase == "rejoin"
    assert all(v == 2 for v in versions[first_mixed:])
    assert all(v <= 1 for v in versions[:first_mixed])


def test_the_reload_is_the_longest_stage():
    """The honest cost is time on one leaf: the new image booting holds the
    unique maximum dwell, and it is longer than delay-restore."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "reload"
    assert longest[0].leaves_forwarding == [LEAF_A]
    delay = [s for s in trace if s.phase == "rejoin"][-1]
    assert delay.cycle_cost < max_cost


def test_lit_regions_agree_with_the_leaf_states():
    """What the map lights is what the counters say: a forwarding leaf is
    lit; the interconnect and heartbeat are lit only when both leaves are
    up; the logical switch is lit exactly while the pair exists; bonds and
    servers are lit exactly while bonds are up."""
    for s in simulate():
        lit = set(s.active_regions)
        assert set(s.leaves_forwarding) <= lit, s.step
        if {"vlti", "heartbeat"} & lit:
            assert set(s.leaves_up) == set(LEAVES), s.step
        assert ("logical-switch" in lit) == s.pair_formed, s.step
        for group in (BONDS, SERVERS_DRAWN):
            got = lit & set(group)
            assert got == (set(group) if s.bonds_up else set()), s.step
        if s.leaves_up == [LEAF_A]:
            assert not {"vlti", "heartbeat"} & lit, f"step {s.step}: a link to a dead peer is lit"


def test_the_logical_switch_survives_the_loss_of_a_leaf():
    """The band stays lit through the reload: one leaf is enough to answer
    for the shared identity."""
    reload_steps = [s for s in simulate() if s.phase == "reload"]
    assert reload_steps
    for s in reload_steps:
        assert "logical-switch" in s.active_regions
        assert LEAF_A in s.active_regions


def test_elapsed_time_is_monotonic():
    ts = [s.elapsed_seconds for s in simulate()]
    assert ts == sorted(ts) and ts[0] == 0
