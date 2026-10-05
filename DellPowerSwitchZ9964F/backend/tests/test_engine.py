"""Full-trace invariants for the Z9964F-ON fabric engine, plus the arithmetic
the one idea rests on, pinned directly (house style: assert over the whole
simulate() trace, no HTTP layer)."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ARITHMETIC,
    BUILD_OUT,
    CF_RADIX,
    CF_SWITCH_MAX_WATTS,
    CF_SWITCH_TBPS,
    LEAVES,
    LINK_GBPS,
    RADIX,
    SPINES,
    SWITCH_MAX_WATTS,
    SWITCH_TBPS,
    links_needed,
    max_endpoints,
    max_hops,
    max_kw,
    optics_needed,
    radix_for,
    simulate,
    switches_needed,
    tiers_needed,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "power", "nos", "breakout", "linktrain", "fabric", "scale", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
FABRIC_PHASES = {"fabric", "scale", "steady"}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the arithmetic ----------------------------------------------------------


def test_the_radix_is_capacity_over_link_speed():
    """102.4 Tb/s at 200 Gb/s is 512 ports; 51.2 Tb/s is 256."""
    assert radix_for(SWITCH_TBPS, LINK_GBPS) == RADIX == 512
    assert radix_for(CF_SWITCH_TBPS, LINK_GBPS) == CF_RADIX == 256
    # The other published port modes, as radix.
    assert radix_for(SWITCH_TBPS, 1600) == 64
    assert radix_for(SWITCH_TBPS, 800) == 128
    assert radix_for(SWITCH_TBPS, 400) == 256


def test_two_tier_ceiling_is_radix_squared_over_two():
    """The one formula: a non-blocking two-tier Clos of radix-k switches
    reaches k**2 / 2 endpoints. 131,072 at 512; 32,768 at 256 — the
    counterfactual's ceiling is a quarter of ours, not a half."""
    assert max_endpoints(512, 2) == 512 * 512 // 2 == 131_072
    assert max_endpoints(256, 2) == 256 * 256 // 2 == 32_768
    assert max_endpoints(256, 3) == 256 ** 3 // 4
    assert max_endpoints(512, 1) == 512
    assert ARITHMETIC.two_tier_ceiling == 131_072
    assert ARITHMETIC.cf_two_tier_ceiling == 32_768


def test_the_tier_boundary_is_exactly_the_ceiling():
    """One endpoint past each ceiling forces the next tier — for both
    chips. This is where 'radix removes a tier' is decided."""
    assert tiers_needed(512, 131_072) == 2
    assert tiers_needed(512, 131_073) == 3
    assert tiers_needed(256, 32_768) == 2
    assert tiers_needed(256, 32_769) == 3
    assert tiers_needed(256, 131_072) == 3
    assert tiers_needed(512, 512) == 1 and tiers_needed(512, 513) == 2


@pytest.mark.parametrize("radix", [256, 512])
@pytest.mark.parametrize("tiers", [2, 3])
def test_switch_counts_follow_the_folded_clos(radix, tiers):
    """(2t - 1) * N / k switches at each tier's full ceiling, and the ports
    balance exactly: every switch port is used once."""
    n = max_endpoints(radix, tiers)
    sw = switches_needed(radix, tiers, n)
    assert sw == (2 * tiers - 1) * n // radix
    # Port accounting: endpoints + 2 ends per inter-switch link = all ports.
    inter_switch_links = (tiers - 1) * n
    assert n + 2 * inter_switch_links == sw * radix
    assert links_needed(tiers, n) == tiers * n
    assert optics_needed(tiers, n) == 2 * tiers * n
    assert max_hops(tiers) == 2 * tiers - 1


def test_the_counterfactual_at_our_ceiling():
    """At 131,072 endpoints: 768 switches in two tiers vs 2,560 in three —
    70% fewer switches, a third fewer link ends, 3 hops vs 5."""
    n = 131_072
    ours = switches_needed(512, 2, n)
    theirs = switches_needed(256, 3, n)
    assert (ours, theirs) == (768, 2_560)
    assert 1 - ours / theirs == pytest.approx(0.70)
    assert optics_needed(2, n) == 524_288 and optics_needed(3, n) == 786_432
    assert 1 - optics_needed(2, n) / optics_needed(3, n) == pytest.approx(1 / 3)
    assert max_kw(ours, SWITCH_MAX_WATTS) == 3_830
    assert max_kw(theirs, CF_SWITCH_MAX_WATTS) == 7_291


# --- the trace ---------------------------------------------------------------


def test_tiers_is_two_at_the_target_scale():
    """The hero counter: the final build joins 131,072 endpoints — the
    radix-512 ceiling exactly — in two tiers, three hops."""
    final = simulate()[-1]
    assert final.endpoints_reachable == max_endpoints(RADIX, 2) == BUILD_OUT[-1]
    assert final.tiers == 2
    assert final.max_hops == 3
    assert final.switches_used == 768
    assert final.cf_tiers == 3 and final.cf_switches == 2_560 and final.cf_max_hops == 5


def test_the_real_fabric_never_needs_a_third_tier():
    for s in simulate():
        if s.phase in FABRIC_PHASES:
            assert s.tiers == 2, f"step {s.step}: tiers={s.tiers}"
            assert s.endpoints_reachable <= max_endpoints(s.breakout_ports, 2)
        else:
            assert s.tiers == 0 and s.endpoints_reachable == 0 and s.switches_used == 0


def test_the_counterfactual_grows_a_tier_exactly_past_its_ceiling():
    """The two fabrics agree on tiers up to 32,768 endpoints and part ways
    only past it — the divergence is the ceiling, not a tuning choice."""
    seen_split = False
    for s in simulate():
        if s.phase not in FABRIC_PHASES:
            continue
        expected = 2 if s.endpoints_reachable <= 32_768 else 3
        assert s.cf_tiers == expected, f"step {s.step}"
        seen_split |= s.cf_tiers > s.tiers
    assert seen_split, "the trace never reaches the scale where the tiers differ"


def test_every_fabric_counter_is_the_arithmetic():
    """No counter is typed in: each is recomputed here from the endpoint count."""
    for s in simulate():
        if s.phase not in FABRIC_PHASES:
            continue
        n = s.endpoints_reachable
        assert s.switches_used == switches_needed(RADIX, s.tiers, n)
        assert s.optics_used == optics_needed(s.tiers, n)
        assert s.max_hops == max_hops(s.tiers)
        assert s.fabric_max_kw == max_kw(s.switches_used, SWITCH_MAX_WATTS)
        assert s.cf_switches == switches_needed(CF_RADIX, s.cf_tiers, n)
        assert s.cf_optics == optics_needed(s.cf_tiers, n)
        assert s.cf_max_hops == max_hops(s.cf_tiers)
        assert s.cf_fabric_max_kw == max_kw(s.cf_switches, CF_SWITCH_MAX_WATTS)
        # Ours never uses more of anything than the counterfactual.
        assert s.switches_used <= s.cf_switches
        assert s.optics_used <= s.cf_optics
        assert s.max_hops <= s.cf_max_hops


def test_endpoints_grow_monotonically_to_the_ceiling():
    ns = [s.endpoints_reachable for s in simulate()]
    assert ns == sorted(ns)
    assert ns[-1] == 131_072


def test_the_radix_is_set_by_breakout_before_any_fabric():
    trace = simulate()
    breakout = next(i for i, s in enumerate(trace) if s.phase == "breakout")
    fabric = next(i for i, s in enumerate(trace) if s.phase == "fabric")
    assert breakout < fabric
    for i, s in enumerate(trace):
        assert s.breakout_ports == (0 if i < breakout else RADIX), f"step {s.step}"


def test_link_training_is_the_longest_stage():
    """The honest cost of radix: 512 link ends per switch to train. It holds
    the unique maximum dwell."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "linktrain"


def test_the_ghost_tier_lights_only_when_the_counterfactual_needs_it():
    for s in simulate():
        lit = "ghost-tier" in s.active_regions
        assert lit == (s.cf_tiers == 3), f"step {s.step}: ghost={lit} cfTiers={s.cf_tiers}"


def test_the_manager_builds_the_fabric_and_leaves_the_data_path():
    """SmartFabric Manager is active exactly while it builds and grows the
    fabric, and never before the fabric exists or once it is steady."""
    for s in simulate():
        assert ("manager" in s.active_regions) == (s.phase in {"fabric", "scale"}), s.step


def test_tiers_light_in_lockstep():
    """Leaves light as a set and spines light as a set: in a Clos no switch
    in a tier is special."""
    for s in simulate():
        active = set(s.active_regions)
        for tier in (LEAVES, SPINES):
            lit = active & set(tier)
            assert not lit or lit == set(tier), f"step {s.step}: partial tier {sorted(lit)}"


def test_the_switch_comes_up_before_the_fabric_is_built():
    """Power, NOS and breakout are single-switch phases: none lights a
    fabric tier, and the fabric phases never light the opened switch's
    power or NOS."""
    fabric_ids = set(LEAVES) | set(SPINES)
    for s in simulate():
        if s.phase in {"off", "power", "nos", "breakout"}:
            assert not fabric_ids & set(s.active_regions), s.step
        if s.phase in FABRIC_PHASES:
            assert not {"chassis", "nos"} & set(s.active_regions), s.step
