"""Full-trace invariants for the R9810 placement engine (style of the GPU,
R760 and R770 twins): assert over the whole simulate() trace, no HTTP
layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, CHANNELS_PER_BANK
from app.engine import (
    ACCESSES_PER_THREAD_M,
    CF_SOCKETS,
    CORES,
    LINKS_PER_SOCKET_PAIR,
    MEMORY_CHANNELS,
    MEMORY_GB,
    MEMORY_MTS,
    PREVIOUS_GENERATION_CORES_PER_SOCKET,
    R770_CHANNELS_PER_SOCKET,
    R770_MEMORY_MTS,
    R770_P_CORES_PER_SOCKET,
    R770_SOCKETS,
    SOCKETS,
    THREADS,
    WORKLOAD_GB,
    cross_socket_accesses_m,
    initial_placement,
    inter_socket_links,
    migrate,
    numa_nodes,
    simulate,
    workload_ledger,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "standby", "poweron", "train", "enumerate", "topology", "boot",
    "place", "run", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter ------------------------------------------------------


def test_the_engine_has_as_many_sockets_as_the_drawing():
    """The socket count the placement model is fed is the number of
    processors drawn, and that number is one."""
    assert SOCKETS == len([r for r in ANATOMY.regions if r.kind == "cpu"]) == 1


def test_cross_socket_accesses_are_zero_on_every_step():
    """The hero counter exists to be zero, and it is computed: each step's
    value is what the placement model returns for this machine."""
    for s in simulate():
        running = s.phase in {"run", "steady"}
        _accesses, cross = workload_ledger(
            SOCKETS, running=running, migrated=s.phase == "steady"
        )
        assert s.cross_socket_accesses_m == cross == 0, s.step


def test_the_zero_is_not_because_nothing_is_running():
    """On the steps where the counter matters, the workload is moving
    billions of accesses a second."""
    trace = simulate()
    busy = [s for s in trace if s.phase in {"run", "steady"}]
    assert len(busy) == 2
    for s in busy:
        assert s.memory_accesses_m == THREADS * ACCESSES_PER_THREAD_M == 6_400
        assert s.threads_placed == THREADS
    for s in trace:
        if s.phase not in {"run", "steady"}:
            assert s.memory_accesses_m == 0, s.step


def test_the_model_would_count_crossings_if_there_were_a_second_socket():
    """Not a constant: the same function, given two sockets, returns the
    counterfactual's numbers, and given one returns zero for any placement."""
    home2 = initial_placement(THREADS, 2)
    assert home2.count(0) == home2.count(1) == THREADS // 2
    assert cross_socket_accesses_m(home2, home2, 2) == 2_240
    moved2 = migrate(home2, 2)
    assert moved2 != home2
    assert cross_socket_accesses_m(moved2, home2, 2) == 2_624
    home1 = initial_placement(THREADS, 1)
    assert set(home1) == {0}
    assert migrate(home1, 1) == home1, "with one socket a migration changes nothing"
    assert cross_socket_accesses_m(home1, home1, 1) == 0
    # More sockets, more crossings: the function is monotone in what it counts.
    home4 = initial_placement(THREADS, 4)
    assert cross_socket_accesses_m(home4, home4, 4) > 2_240


def test_the_counterfactual_is_the_same_workload_on_two_sockets():
    trace = simulate()
    for s in trace:
        assert s.cf_sockets == CF_SOCKETS == 2
        assert s.cf_inter_socket_links == inter_socket_links(2) == LINKS_PER_SOCKET_PAIR
    run, steady = trace[_first(trace, "run")], trace[_first(trace, "steady")]
    assert (run.cf_cross_socket_accesses_m, run.cf_cross_socket_percent) == (2_240, 35)
    assert (steady.cf_cross_socket_accesses_m, steady.cf_cross_socket_percent) == (2_624, 41)
    # Migration makes the counterfactual worse and leaves this machine alone.
    assert steady.cf_cross_socket_accesses_m > run.cf_cross_socket_accesses_m
    assert steady.cross_socket_accesses_m == run.cross_socket_accesses_m == 0
    for s in trace:
        if s.phase not in {"run", "steady"}:
            assert s.cf_cross_socket_accesses_m == 0 and s.cf_cross_socket_percent == 0


# --- one socket, structurally ----------------------------------------------


def test_one_socket_comes_online_and_never_a_second():
    trace = simulate()
    on = _first(trace, "poweron")
    for i, s in enumerate(trace):
        assert s.sockets_online == (0 if i < on else 1), s.step


def test_there_is_no_inter_socket_link_and_the_count_is_computed():
    for s in simulate():
        assert s.inter_socket_links == inter_socket_links(s.sockets_online) == 0
    assert inter_socket_links(1) == 0
    assert inter_socket_links(2) == LINKS_PER_SOCKET_PAIR > 0
    assert inter_socket_links(4) == 6 * LINKS_PER_SOCKET_PAIR


def test_the_firmware_describes_one_node_before_the_os_boots():
    trace = simulate()
    topo = _first(trace, "topology")
    assert topo < _first(trace, "boot") < _first(trace, "place")
    for i, s in enumerate(trace):
        assert s.numa_nodes == (0 if i < topo else numa_nodes(SOCKETS)), s.step
        assert s.cf_numa_nodes == (0 if i < topo else 2), s.step
    assert numa_nodes(SOCKETS) == 1


def test_all_sixteen_channels_train_at_once_on_the_one_socket():
    trace = simulate()
    train = _first(trace, "train")
    for i, s in enumerate(trace):
        assert s.channels_trained == (0 if i < train else MEMORY_CHANNELS), s.step
        assert s.memory_gb_online == (0 if i < train else MEMORY_GB), s.step
    banks = [r for r in ANATOMY.regions if r.kind == "memory"]
    assert len(banks) * CHANNELS_PER_BANK == MEMORY_CHANNELS == 16
    assert {b.id for b in banks} <= set(trace[train].active_regions)
    assert "cpu" in trace[train].active_regions


def test_one_socket_carries_what_two_did():
    """The comparison the copy makes, pinned: Dell's 192 cores exceed two
    R770 sockets of P-cores and are 1.5x the previous per-socket maximum;
    the channel count equals two R770 sockets'; the transfer rate doubles."""
    assert CORES == 192
    assert CORES * 2 == PREVIOUS_GENERATION_CORES_PER_SOCKET * 3
    assert CORES > R770_SOCKETS * R770_P_CORES_PER_SOCKET == 172
    assert MEMORY_CHANNELS == R770_SOCKETS * R770_CHANNELS_PER_SOCKET
    assert MEMORY_MTS == 2 * R770_MEMORY_MTS == 12_800


# --- ordering and the long stage -------------------------------------------


def test_memory_training_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "train"
    # It is also the longest in illustrative seconds.
    spans = {b.step: b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])}
    assert max(spans, key=lambda k: spans[k]) == longest[0].step


def test_nothing_runs_before_it_is_placed_and_nothing_is_placed_before_boot():
    trace = simulate()
    boot, place, run = (_first(trace, p) for p in ("boot", "place", "run"))
    assert boot < place < run
    for i, s in enumerate(trace):
        assert s.cores_online == (0 if i < boot else CORES), s.step
        assert s.threads_placed == (0 if i < place else THREADS), s.step
        assert s.memory_allocated_gb == (0 if i < place else WORKLOAD_GB), s.step
        if s.memory_accesses_m:
            assert s.threads_placed and s.cores_online and s.numa_nodes


def test_the_workload_fits_the_machine():
    assert THREADS <= CORES
    assert WORKLOAD_GB <= MEMORY_GB
    for s in simulate():
        assert s.memory_allocated_gb <= s.memory_gb_online or s.memory_allocated_gb == 0
        assert s.threads_placed <= max(s.cores_online, 0) or s.threads_placed == 0


def test_standby_wakes_only_the_management_controller():
    trace = simulate()
    s = trace[_first(trace, "standby")]
    assert {KIND[r] for r in s.active_regions} == {"power", "management"}
    assert s.sockets_online == 0 and s.fan_percent == 0
    for t in trace[1:]:
        assert "idrac" in t.active_regions, t.step


def test_no_processor_or_memory_is_lit_before_the_main_rails():
    trace = simulate()
    for s in trace[:_first(trace, "poweron")]:
        for rid in s.active_regions:
            assert KIND[rid] not in {"cpu", "memory"}, (s.step, rid)


def test_fans_spin_whenever_the_processor_is_out_of_reset():
    fans = {r.id for r in ANATOMY.regions if r.kind == "cooling"}
    for s in simulate():
        if s.sockets_online:
            assert s.fan_percent > 0 and fans <= set(s.active_regions), s.step
        else:
            assert s.fan_percent == 0, s.step


def test_enumeration_lights_every_pcie_device_and_the_one_root():
    trace = simulate()
    s = trace[_first(trace, "enumerate")]
    devices = {r.id for r in ANATOMY.regions if r.kind in {"riser", "network", "boot", "storage"}}
    assert devices <= set(s.active_regions)
    assert "cpu" in s.active_regions


def test_grouped_regions_light_together():
    groups = [
        [r.id for r in ANATOMY.regions if r.kind == kind]
        for kind in ("power", "cooling", "memory", "riser")
    ]
    for s in simulate():
        active = set(s.active_regions)
        for group in groups:
            lit = active & set(group)
            assert not lit or lit == set(group), (s.step, sorted(lit))


def test_the_workload_steps_light_the_processor_and_all_its_memory():
    board = {r.id for r in ANATOMY.regions if r.kind in {"cpu", "memory"}}
    for s in simulate():
        if s.phase in {"topology", "boot", "place", "run", "steady"}:
            assert board <= set(s.active_regions), s.step


def test_the_final_step_lights_the_whole_machine():
    last = simulate()[-1]
    assert last.phase == "steady"
    assert set(last.active_regions) == {r.id for r in ANATOMY.regions}


def test_power_peaks_under_load_and_stays_illustratively_modest():
    trace = simulate()
    peak = max(trace, key=lambda s: s.power_watts)
    assert peak.phase == "run"
    assert peak.power_watts <= 1500


def test_unpublished_and_illustrative_figures_are_labelled_in_the_trace():
    """Every step that quotes a wattage, a duration or the workload's size
    says the figure is illustrative, at the standard level."""
    for s in simulate():
        d = s.description
        if any(tok in d for tok in (" W ", "minutes", "million")):
            assert "illustrative" in d, s.step
    last = simulate()[-1].description
    assert "2027" in last
