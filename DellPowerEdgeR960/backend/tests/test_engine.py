"""Full-trace invariants for the R960 placement engine: assert over the
whole simulate() trace, no HTTP layer. The spec's worked numbers are pinned
here: 16 DIMMs and 4 TB per socket, 307.2 GB/s per socket at 4800 MT/s (and
281.6 at the 4400 MT/s the full build runs at), 1.525 and 1.07 times local."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CHANNEL_PEAK_MBS,
    CHANNELS_PER_SOCKET,
    CORES_PER_SOCKET,
    DATABASE_GB,
    DIMM_GB,
    DIMM_SLOTS,
    LINK_CAPACITY_MBS,
    MEMORY_PER_SOCKET_GB,
    MEMORY_TOTAL_GB,
    OFFLINE_SOCKET,
    REMOTE_RATIO_MILLI,
    SOCKETS,
    SPEED_1DPC_MTS,
    SPEED_2DPC_MTS,
    Plan,
    arithmetic,
    bandwidth_mbs,
    dimms_per_channel,
    dimms_per_socket,
    latency_milli,
    local_per_10k,
    memory_online_gb,
    peak_bandwidth_mbs,
    plans,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "standby", "post", "train", "boot", "load", "interleaved", "reload",
    "numa-aware", "service", "restored",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

REGION = {r.id: r for r in ANATOMY.regions}


def _at(trace, phase):
    (state,) = [s for s in trace if s.phase == phase]
    return state


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, only real regions
    lit, every step at least one cycle, and deterministic. The trace carries
    no clock field: no duration here is published, so none is stated, and
    the step index is what orders it."""
    trace = simulate()
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(simulate)
    assert not any("elapsed" in name for name in type(trace[0]).model_fields)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_there_is_one_plan_per_step():
    assert len(plans()) == len(simulate()) == len(PHASE_ORDER)
    for plan in plans():
        assert len(plan.online) == len(plan.node_gb) == SOCKETS


# --- The derived arithmetic ------------------------------------------------


def test_sixteen_dimms_and_four_terabytes_per_socket():
    assert dimms_per_socket() == dimms_per_socket(64, 4) == 16
    assert dimms_per_channel() == dimms_per_channel(64, 4, 8) == 2
    assert SOCKETS * CHANNELS_PER_SOCKET * dimms_per_channel() == DIMM_SLOTS == 64
    assert MEMORY_PER_SOCKET_GB == 4 * 1024
    assert DIMM_GB == 256 and DIMM_GB * DIMM_SLOTS == MEMORY_TOTAL_GB == 16 * 1024
    a = arithmetic()
    assert (a.dimms_per_socket, a.dimms_per_channel, a.memory_per_socket_gb) == (16, 2, 4096)


def test_peak_bandwidth_is_channels_times_speed_times_eight_bytes():
    """307.2 GB/s per socket at 4800 MT/s, which needs one DIMM per channel;
    the full 64-DIMM build runs at 4400 MT/s and gets 281.6."""
    assert peak_bandwidth_mbs(8, 4800) == 307_200
    assert peak_bandwidth_mbs(8, 4400) == 281_600 == CHANNEL_PEAK_MBS
    assert peak_bandwidth_mbs(1, 4800) == 38_400  # one channel, hand-computed
    assert (SPEED_1DPC_MTS, SPEED_2DPC_MTS) == (4800, 4400)
    a = arithmetic()
    assert a.peak_gbs_per_socket_one_per_channel == 307.2
    assert a.peak_gbs_per_socket == 281.6
    assert a.peak_gbs_system == pytest.approx(1126.4)
    assert 4 * 307.2 == pytest.approx(1228.8)


def test_the_trace_uses_the_two_per_channel_speed_because_every_slot_is_full():
    assert dimms_per_channel() == 2
    for s in simulate():
        assert s.bandwidth_per_socket_gbs <= CHANNEL_PEAK_MBS / 1000, s.step


# --- The latency and local-share identities -------------------------------


def test_interleaved_local_share_is_one_over_the_socket_count():
    assert local_per_10k("interleaved", 4) == 2500
    assert local_per_10k("interleaved", 2) == 5000
    assert local_per_10k("interleaved", 1) == 10_000
    assert local_per_10k("none", 4) == 0


def test_numa_aware_local_share_is_one_minus_the_shared_fraction():
    assert local_per_10k("numa-aware", 4) == 9000
    assert local_per_10k("numa-aware", 4, shared_per_10k=0) == 10_000
    assert local_per_10k("numa-aware", 4, shared_per_10k=2500) == 7500
    assert local_per_10k("numa-aware", 3) == 9000  # independent of n
    with pytest.raises(ValueError):
        local_per_10k("first-touch", 4)


def test_the_worked_latency_defaults():
    """0.25 + 0.75 x 1.7 = 1.525 and 0.9 + 0.1 x 1.7 = 1.07."""
    assert REMOTE_RATIO_MILLI == 1700
    assert latency_milli(2500) == 1525
    assert latency_milli(9000) == 1070
    a = arithmetic()
    assert a.interleaved_latency_multiple == 1.525
    assert a.aware_latency_multiple == 1.07
    assert (a.interleaved_local_percent, a.aware_local_percent) == (25.0, 90.0)


def test_latency_limits():
    """All local costs one local access; all remote costs the ratio; a ratio
    of one makes placement irrelevant; and more local is never slower."""
    assert latency_milli(10_000) == 1000
    assert latency_milli(0) == REMOTE_RATIO_MILLI
    for local in (0, 2500, 9000, 10_000):
        assert latency_milli(local, ratio_milli=1000) == 1000
    values = [latency_milli(local) for local in range(0, 10_001, 500)]
    assert values == sorted(values, reverse=True)


def test_latency_against_a_float_hand_calculation():
    for local in (1000, 2500, 3333, 5000, 9000):
        p = local / 10_000
        assert latency_milli(local) / 1000 == pytest.approx(p + (1 - p) * 1.7, abs=1e-3)


# --- Bandwidth -------------------------------------------------------------


def test_the_worked_bandwidth_defaults():
    """Interleaved: 40 x 3 / 0.75 = 160 GB/s, below the 281.6 the channels
    carry, so the links bind. NUMA-aware: 40 x 3 / 0.1 = 1,200, above it, so
    the channels bind."""
    assert bandwidth_mbs(2500, 4) == (160_000, "interconnect")
    assert bandwidth_mbs(9000, 4) == (281_600, "channels")
    assert LINK_CAPACITY_MBS * 3 / 0.75 == 160_000
    assert LINK_CAPACITY_MBS * 3 / 0.1 == pytest.approx(1_200_000)


def test_bandwidth_limits():
    """No remote traffic or one socket: the channels are the only bound.
    Infinite links: the channels. No links: nothing remote gets through."""
    assert bandwidth_mbs(10_000, 4) == (CHANNEL_PEAK_MBS, "channels")
    assert bandwidth_mbs(0, 1) == (CHANNEL_PEAK_MBS, "channels")
    assert bandwidth_mbs(2500, 4, link_capacity_mbs=10**9) == (CHANNEL_PEAK_MBS, "channels")
    assert bandwidth_mbs(2500, 4, link_capacity_mbs=0) == (0, "interconnect")
    # Never above the channel bus rate, and never falling as the local share rises.
    values = [bandwidth_mbs(local, 4)[0] for local in range(0, 10_001, 500)]
    assert max(values) == CHANNEL_PEAK_MBS
    assert values == sorted(values)


def test_the_crossover_is_where_the_two_bounds_meet():
    """C (n - 1) / (1 - p) = B at 1 - p = 40 x 3 / 281.6 = 0.4261..., so the
    links bind while more than 42.6% of accesses are remote."""
    assert bandwidth_mbs(10_000 - 4262, 4)[1] == "interconnect"
    assert bandwidth_mbs(10_000 - 4261, 4)[1] == "channels"


# --- The two query runs ----------------------------------------------------

PLACEMENT_FIELDS = {
    "step", "phase", "label", "description", "cycle_cost", "policy",
    "local_per_10k", "remote_per_10k", "latency_multiple",
    "bandwidth_per_socket_gbs", "bandwidth_limiter",
    "link_util_permille", "link_ceiling_gbs",
}


def test_the_two_query_runs_differ_only_in_placement():
    trace = simulate()
    a = _at(trace, "interleaved").model_dump()
    b = _at(trace, "numa-aware").model_dump()
    differing = {k for k in a if a[k] != b[k]}
    assert differing <= PLACEMENT_FIELDS, differing - PLACEMENT_FIELDS
    assert "policy" in differing
    for same in ("sockets_online", "cores_online", "memory_online_gb",
                 "memory_used_gb", "node_used_gb", "database_gb",
                 "accesses_per_10k", "active_regions"):
        assert a[same] == b[same], same


def test_the_query_steps_carry_the_worked_numbers():
    trace = simulate()
    inter, aware = _at(trace, "interleaved"), _at(trace, "numa-aware")
    assert (inter.local_per_10k, inter.remote_per_10k) == (2500, 7500)
    assert (aware.local_per_10k, aware.remote_per_10k) == (9000, 1000)
    assert inter.latency_multiple == 1.525 and aware.latency_multiple == 1.07
    assert inter.bandwidth_per_socket_gbs == 160.0 and inter.bandwidth_limiter == "interconnect"
    assert aware.bandwidth_per_socket_gbs == 281.6 and aware.bandwidth_limiter == "channels"
    assert inter.label == "Interleaved: one access in four is local"


def test_the_access_ledger_closes_and_is_zero_while_nothing_runs():
    for s, plan in zip(simulate(), plans()):
        assert s.local_per_10k + s.remote_per_10k == s.accesses_per_10k, s.step
        assert s.querying == plan.querying
        if s.querying:
            assert s.accesses_per_10k == 10_000
            assert s.local_per_10k == local_per_10k(plan.policy, sum(plan.online))
            assert s.latency_multiple == latency_milli(s.local_per_10k) / 1000
        else:
            assert s.accesses_per_10k == 0 and s.latency_multiple == 0
            assert s.bandwidth_per_socket_gbs == 0 and s.bandwidth_limiter == "none"


def test_placement_changes_only_at_a_load():
    """Pages do not move when a policy changes: every change of policy is on
    a step where no query runs."""
    trace = simulate()
    for before, after in zip(trace, trace[1:]):
        if before.policy != after.policy:
            assert not after.querying, after.step
            assert after.phase in {"load", "reload"}


# --- The memory ledger -----------------------------------------------------


def test_the_memory_ledger_closes_on_every_step():
    for s in simulate():
        assert s.memory_installed_gb == MEMORY_TOTAL_GB
        assert s.memory_used_gb + s.memory_free_gb == s.memory_online_gb, s.step
        assert s.memory_online_gb + s.memory_not_online_gb == s.memory_installed_gb, s.step
        assert sum(s.node_used_gb) == s.memory_used_gb, s.step


def test_memory_used_never_exceeds_sixteen_terabytes_or_what_is_online():
    for s, plan in zip(simulate(), plans()):
        assert s.memory_used_gb <= s.memory_online_gb <= MEMORY_TOTAL_GB, s.step
        assert s.memory_online_gb == memory_online_gb(plan)
        for gb, up in zip(s.node_used_gb, plan.online):
            assert gb <= MEMORY_PER_SOCKET_GB
            assert up or gb == 0, f"step {s.step}: data on an offline socket's memory"
    assert max(s.memory_used_gb for s in simulate()) == DATABASE_GB == 12 * 1024


def test_no_memory_is_online_before_it_is_trained():
    trace = simulate()
    for s in trace:
        assert (s.memory_online_gb > 0) == (s.dimms_trained > 0), s.step
        assert s.dimms_trained == s.sockets_online * 16 or s.dimms_trained == 0
    assert _at(trace, "post").sockets_online == 4
    assert _at(trace, "post").memory_online_gb == 0
    assert _at(trace, "train").dimms_trained == DIMM_SLOTS
    assert memory_online_gb(Plan((True,) * 4, False, "none", (0,) * 4, False)) == 0


def test_a_socket_offline_removes_exactly_a_quarter():
    trace = simulate()
    before, service, after = _at(trace, "numa-aware"), _at(trace, "service"), _at(trace, "restored")
    assert service.sockets_online == SOCKETS - 1
    assert before.memory_online_gb - service.memory_online_gb == MEMORY_TOTAL_GB // 4
    assert service.memory_not_online_gb == MEMORY_PER_SOCKET_GB == 4096
    assert service.memory_online_gb * 4 == MEMORY_TOTAL_GB * 3
    assert before.cores_online - service.cores_online == CORES_PER_SOCKET
    assert service.node_used_gb[OFFLINE_SOCKET - 1] == 0
    assert service.memory_used_gb == DATABASE_GB * 3 // 4
    assert after.memory_online_gb == MEMORY_TOTAL_GB and after.sockets_online == SOCKETS
    # The restored step is the NUMA-aware query step again.
    a, b = before.model_dump(), after.model_dump()
    assert {k for k in a if a[k] != b[k]} <= {"step", "phase", "label", "description", "cycle_cost"}


def test_cores_follow_sockets():
    for s in simulate():
        assert s.cores_online == s.sockets_online * CORES_PER_SOCKET, s.step
    assert max(s.cores_online for s in simulate()) == 240


# --- Dwell and lighting ----------------------------------------------------


def test_memory_training_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert [s.phase for s in longest] == ["train"]


def test_standby_lights_only_power_and_management():
    standby = simulate()[0]
    assert {REGION[r].kind for r in standby.active_regions} == {"power", "management"}
    assert standby.sockets_online == 0


def test_a_memory_bank_is_lit_only_while_its_own_socket_is_online_and_trained():
    for s, plan in zip(simulate(), plans()):
        lit = set(s.active_regions)
        for r in ANATOMY.regions:
            if r.kind == "cpu":
                assert (r.id in lit) == plan.online[r.socket - 1], (s.step, r.id)
            if r.kind == "memory":
                want = plan.online[r.socket - 1] and plan.trained
                assert (r.id in lit) == want, (s.step, r.id)


def test_the_offline_socket_and_its_memory_go_dark_together():
    service = _at(simulate(), "service")
    dark = {r.id for r in ANATOMY.regions} - set(service.active_regions)
    assert dark == {f"cpu-{OFFLINE_SOCKET}", f"dimm-{OFFLINE_SOCKET}a", f"dimm-{OFFLINE_SOCKET}b"}


def test_the_final_step_lights_the_whole_server():
    last = simulate()[-1]
    assert last.phase == "restored"
    assert set(last.active_regions) == {r.id for r in ANATOMY.regions}


def test_no_step_states_a_wattage_or_a_duration():
    """Dell publishes no build wattage and no training time on the pages
    read; the trace must not invent either."""
    import re

    for s in simulate():
        assert not re.search(r"\d\s?(W|kW|watts|seconds|minutes|hours)\b", s.description), s.step


@pytest.mark.parametrize(
    "step, limiter, util, ceiling",
    [
        (5, "interconnect", 1000, 160.0),
        (7, "channels", 235, 1200.0),
        (8, "channels", 352, 800.0),
        (9, "channels", 235, 1200.0),
    ],
)
def test_the_links_on_each_query_step(step, limiter, util, ceiling):
    """DCI-216: what NodeView fills each socket-pair link to."""
    state = simulate()[step]
    assert (state.bandwidth_limiter, state.link_util_permille, state.link_ceiling_gbs) == (
        limiter, util, ceiling,
    )


def test_the_links_are_empty_while_no_query_runs():
    for state in simulate():
        if not state.querying:
            assert (state.link_util_permille, state.link_ceiling_gbs) == (0, 0)
