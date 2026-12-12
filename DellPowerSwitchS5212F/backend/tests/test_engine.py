"""Full-trace invariants for the S5212F-ON pair engine, plus the three
formulas the one idea rests on, pinned directly."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ARITHMETIC,
    BUFFER_MB,
    MAX_WATTS,
    PUBLISHED_CAPACITY_GBPS,
    SERVER_IDS,
    SERVERS,
    SWITCH_A,
    SWITCH_B,
    SWITCHES,
    arithmetic,
    burst_absorb_ms,
    down_gbps,
    live_links,
    oversubscription,
    port_capacity_gbps,
    servers_down,
    simulate,
    switch_watts,
    uplink_after_vlt,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "power", "nos", "ports", "vlt", "serve",
    "burst", "fail", "serve-degraded", "replace", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _phase(trace, name):
    return next(s for s in trace if s.phase == name)


def test_trace_invariants():
    for k in (1, 2):
        assert_trace_invariants(simulate(k), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_every_phase_is_visited_once():
    assert [s.phase for s in simulate()] == PHASE_ORDER


# --- the three formulas --------------------------------------------------------


def test_oversubscription_is_down_over_up():
    assert oversubscription(300, 300) == 1.0
    assert oversubscription(300, 200) == 1.5
    assert oversubscription(300, 100) == 3.0


def test_uplink_after_vlt():
    assert [uplink_after_vlt(n) for n in range(4)] == [300, 200, 100, 0]
    with pytest.raises(AssertionError):
        uplink_after_vlt(4)


def test_burst_absorb_ms_is_the_spec_example():
    """11 senders at 25 Gb/s into one: 32 MB x 8 / 250 Gb/s = 1.024 ms."""
    assert burst_absorb_ms(11, 25, 32) == pytest.approx(1.024)
    assert burst_absorb_ms(2, 25, 32) == pytest.approx(10.24)
    assert ARITHMETIC.burst_absorb_ms == 1.024


def test_the_faceplate_is_one_to_one():
    assert down_gbps() == 12 * 25 == 300
    assert uplink_after_vlt(0) == 3 * 100 == 300
    assert ARITHMETIC.oversubscription_alone == 1.0
    assert ARITHMETIC.oversubscription_paired == 1.5
    assert arithmetic(2).oversubscription_paired == 3.0


def test_the_port_sum_is_shown_beside_dells_figure_not_instead_of_it():
    """2 x (300 + 300) = 1,200 Gb/s; Dell publishes 1.08 Tbps. Both stay."""
    assert port_capacity_gbps() == 1_200
    assert PUBLISHED_CAPACITY_GBPS == 1_080
    assert ARITHMETIC.port_capacity_gbps != ARITHMETIC.published_capacity_gbps


def test_the_hero_counter_can_be_nonzero():
    assert servers_down(True, 0) == SERVERS == 12
    assert servers_down(True, 1) == 0
    assert servers_down(False, 0) == 0
    assert live_links(()) == 0 and live_links((SWITCH_A,)) == 1 and live_links(SWITCHES) == 2


def test_watts_stay_inside_dells_maximum():
    assert switch_watts(False, 15, 1.0) == 0
    assert switch_watts(True, 15, 0.5) == 140
    assert switch_watts(True, 15, 1.0) <= MAX_WATTS == 304


# --- the trace -----------------------------------------------------------------


def test_one_switch_is_one_to_one_and_the_default_pair_is_one_and_a_half():
    """The acceptance numbers, computed from port counts, never typed."""
    trace = simulate()
    alone, paired = _phase(trace, "ports"), _phase(trace, "vlt")
    assert alone.oversubscription == 1.0 and alone.vlt_link_ports == 0
    assert alone.oversubscription == oversubscription(alone.down_gbps, alone.up_gbps)
    assert paired.oversubscription == 1.5 and paired.vlt_link_ports == 1
    assert paired.oversubscription == oversubscription(paired.down_gbps, paired.up_gbps)


def test_a_two_port_pair_link_is_three_to_one():
    trace = simulate(2)
    for s in trace[4:]:
        assert s.oversubscription == 3.0 and s.up_gbps == 100


@pytest.mark.parametrize("k", [1, 2])
def test_up_gbps_is_uplink_after_vlt_on_every_forwarding_step(k):
    for s in simulate(k):
        if s.switches_forwarding:
            assert s.up_gbps == uplink_after_vlt(s.vlt_link_ports), s.step
            assert s.down_gbps == 300
        else:
            assert s.up_gbps == s.down_gbps == 0 and s.oversubscription == 0


@pytest.mark.parametrize("k", [1, 2])
def test_no_server_is_ever_down(k):
    for s in simulate(k):
        assert s.servers_down == 0, s.step


def test_the_claim_is_tested_with_a_switch_really_gone():
    trace = simulate()
    gone = [s for s in trace if s.pair_formed and SWITCH_B not in s.switches_up]
    assert [s.phase for s in gone] == ["fail", "serve-degraded"]
    for s in gone:
        assert s.servers_down == 0 and s.single_switch_servers_down == SERVERS
        assert s.servers_single_homed == SERVERS and s.server_gbps_each == 25
        assert s.oversubscription == 1.5 and s.up_gbps == 200


def test_the_counterfactual_is_down_exactly_while_switch_b_is():
    for s in simulate():
        expected = SERVERS if (s.pair_formed and SWITCH_B not in s.switches_forwarding) else 0
        assert s.single_switch_servers_down == expected, s.step


def test_two_cables_are_not_redundancy_until_the_pair_forms():
    s = _phase(simulate(), "ports")
    assert set(s.switches_forwarding) == set(SWITCHES) and not s.pair_formed
    assert s.servers_single_homed == SERVERS and s.servers_dual_homed == 0
    assert s.server_gbps_each == 25


def test_dual_homed_servers_get_fifty():
    for s in simulate():
        if s.servers_dual_homed:
            assert s.server_gbps_each == 50 and s.pair_formed
            assert s.servers_dual_homed + s.servers_single_homed == SERVERS


def test_port_counts_follow_the_switches():
    for s in simulate():
        n = len(s.switches_forwarding)
        assert s.ports_up_25 == 12 * n
        if n == 2 or not s.pair_formed:
            assert s.ports_up_100 == 3 * n
        else:
            assert s.ports_up_100 == 3 - s.vlt_link_ports


def test_watts_within_zero_and_304_on_every_step():
    for k in (1, 2):
        for s in simulate(k):
            assert 0 <= s.switch_watts <= MAX_WATTS, s.step
    assert _phase(simulate(), "serve").switch_watts == 140


def test_the_burst_fits_the_buffer():
    trace = simulate()
    burst = _phase(trace, "burst")
    assert burst.buffer_used_mb == pytest.approx(18.75)
    assert max(s.buffer_used_mb for s in trace) == burst.buffer_used_mb < BUFFER_MB
    assert burst.burst_absorb_ms == pytest.approx(1.024)


def test_the_wait_for_the_replacement_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == top] == ["serve-degraded"]


def test_lit_regions_agree_with_the_switch_states():
    for s in simulate():
        lit = set(s.active_regions)
        assert set(s.switches_forwarding) <= lit, s.step
        if {"vlt-link", "heartbeat"} & lit:
            assert s.pair_formed and set(s.switches_forwarding) == set(SWITCHES), s.step
        servers = lit & set(SERVER_IDS)
        assert servers == (set(SERVER_IDS) if s.switches_forwarding else set()), s.step
        if SWITCH_B not in s.switches_up:
            assert SWITCH_B not in lit, s.step


def test_elapsed_time_is_monotonic():
    ts = [s.elapsed_seconds for s in simulate()]
    assert ts == sorted(ts) and ts[0] == 0
