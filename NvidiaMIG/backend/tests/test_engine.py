"""Full-trace invariants for the MIG engine: assert over the whole
simulate() trace, no HTTP layer. The hero counter is zero on every step
under MIG, is not zero in the time-slicing counterfactual computed from the
same demand, and each counting function is shown to count."""

from __future__ import annotations

from fractions import Fraction

from app.anatomy import ANATOMY, INSTANCES, LAYOUT, PROFILES
from app.engine import (
    ACTOR,
    GPU_UNITS,
    MAX_W,
    SIZES,
    _script,
    allocate_mig,
    allocate_timeslice,
    count_disturbed,
    gpu_watts_for,
    regions_for,
    simulate,
    slice_ledger,
    stranded_units,
    waterfill,
)
from app.models import PLANT_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "whole", "enable", "partition", "running",
    "saturate", "fault", "recover", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

NEIGHBOURS = [i for i in INSTANCES if i != ACTOR]
SHARED = {r.id for r in ANATOMY.regions if r.kind in ("host", "power", "cooling")}
CONTROL = {r.id for r in ANATOMY.regions if r.kind == "control"}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _lane(active, idx):
    return {r for r in active if r.endswith(f"-i{idx}")}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter, both halves --------------------------------------------


def test_no_neighbour_is_ever_disturbed_under_mig():
    for s in simulate():
        assert s.neighbours_disturbed == 0, f"step {s.step} ({s.phase})"


def test_the_counterfactual_does_disturb_neighbours():
    """The same demand under time-slicing: two neighbours cut during the
    sweep, three stopped at the fault, none on any other step."""
    trace = simulate()
    by_phase = {s.phase: s.cf_neighbours_disturbed for s in trace}
    assert by_phase["saturate"] == 2
    assert by_phase["fault"] == 3
    for s in trace:
        if s.phase not in ("saturate", "fault"):
            assert s.cf_neighbours_disturbed == 0, s.step


def test_both_counters_are_recomputed_from_the_script():
    """Nothing is a literal: rebuild every delivery and both counts from
    the authored process demands and compare with the trace."""
    for s, row in zip(simulate(), _script()):
        demand = [sum(p) for p in row["procs"]]
        assert s.demand_units == demand
        assert s.processes == [len(p) for p in row["procs"]]
        mig = allocate_mig(demand, SIZES, s.instance_phases)
        assert s.delivered_units == mig
        cf = allocate_timeslice(
            row["procs"], GPU_UNITS, "faulted" in s.instance_phases
        )
        assert s.cf_delivered_units == cf
        assert s.neighbours_disturbed == count_disturbed(demand, mig, SIZES)
        assert s.cf_neighbours_disturbed == count_disturbed(demand, cf, SIZES)
        assert s.delivered_total == sum(mig)
        assert s.cf_delivered_total == sum(cf)


def test_the_disturbed_counter_would_count_a_disturbance():
    """Not a vacuous zero: hand the counter a neighbour short of its demand
    and it counts; a tenant limited only by its own size is not counted;
    and the acting tenant is never its own neighbour."""
    sizes = [200, 200, 200, 100]
    demand = [122, 500, 140, 28]
    assert count_disturbed(demand, [122, 200, 140, 28], sizes) == 0
    assert count_disturbed(demand, [121, 200, 140, 28], sizes) == 1
    assert count_disturbed(demand, [96, 480, 96, 28], sizes) == 2
    assert count_disturbed(demand, [0, 0, 0, 0], sizes) == 3
    assert count_disturbed([300, 0, 0, 0], [200, 0, 0, 0], sizes) == 0
    assert count_disturbed(demand, [122, 0, 140, 28], sizes) == 0


def test_an_instance_delivery_depends_only_on_its_own_demand():
    """The mechanism behind the zero. Sweep the acting tenant's demand and
    state; under MIG the neighbours' deliveries do not move, and under
    time-slicing they do."""
    phases = ["running"] * 4
    base = allocate_mig([122, 150, 140, 28], SIZES, phases)
    for load in (0, 100, 200, 500, 5000):
        got = allocate_mig([122, load, 140, 28], SIZES, phases)
        for i in NEIGHBOURS:
            assert got[i - 1] == base[i - 1], (load, i)
    faulted = ["running", "faulted", "running", "running"]
    got = allocate_mig([122, 0, 140, 28], SIZES, faulted)
    assert [got[i - 1] for i in NEIGHBOURS] == [base[i - 1] for i in NEIGHBOURS]

    quiet = allocate_timeslice([[122], [150], [140], [28]], GPU_UNITS, False)
    busy = allocate_timeslice([[122], [100] * 5, [140], [28]], GPU_UNITS, False)
    assert quiet[0] == 122 and busy[0] < 122
    assert allocate_timeslice([[122], [], [140], [28]], GPU_UNITS, True) == [0] * 4


def test_the_neighbours_do_not_change_from_running_to_the_end():
    """The claim, checked directly on the trace: from the running step on,
    instances 1, 3 and 4 deliver the same units and light the same regions,
    whatever instance 2 does."""
    trace = simulate()
    start = _first(trace, "running")
    base = trace[start]
    for s in trace[start:]:
        for i in NEIGHBOURS:
            assert s.instance_phases[i - 1] == "running", (s.step, i)
            assert s.demand_units[i - 1] == base.demand_units[i - 1], (s.step, i)
            assert s.delivered_units[i - 1] == base.delivered_units[i - 1], (s.step, i)
            assert _lane(s.active_regions, i) == _lane(base.active_regions, i)
    for a, b in zip(trace[start:], trace[start + 1:]):
        changed = [
            i for i in INSTANCES
            if (a.instance_phases[i - 1], a.demand_units[i - 1])
            != (b.instance_phases[i - 1], b.demand_units[i - 1])
        ]
        assert changed == [ACTOR], (b.step, changed)


# --- the honest cost -------------------------------------------------------------


def test_stranded_capacity_is_computed_and_peaks_in_the_sweep():
    """While instance 2 queues 300 units, 78 + 60 + 72 = 210 units sit idle
    in its neighbours: 30 percent of the GPU. Zero everywhere else, and
    zero on every step of the counterfactual, which lends freely."""
    trace = simulate()
    s = trace[_first(trace, "saturate")]
    idle = sum(SIZES[i - 1] - s.delivered_units[i - 1] for i in NEIGHBOURS)
    unmet = s.demand_units[ACTOR - 1] - s.delivered_units[ACTOR - 1]
    assert (idle, unmet) == (210, 300)
    assert s.idle_capacity_stranded_percent == 30.0 == min(idle, unmet) * 100 / GPU_UNITS
    assert s.instance_phases[ACTOR - 1] == "saturated"
    for t in trace:
        assert t.cf_idle_capacity_stranded_percent == 0.0, t.step
        if t.phase != "saturate":
            assert t.idle_capacity_stranded_percent == 0.0, t.step


def test_stranded_units_counts_only_what_someone_wanted():
    assert stranded_units([10, 500], [10, 200], [200, 200]) == 190
    assert stranded_units([10, 250], [10, 200], [200, 200]) == 50
    assert stranded_units([10, 100], [10, 100], [200, 200]) == 0
    assert stranded_units([500], [500], [700]) == 0


def test_time_slicing_delivers_more_and_the_trace_says_so():
    """The counterfactual is not a straw man: during the sweep it delivers
    every unit the GPU has, and MIG delivers 490."""
    trace = simulate()
    s = trace[_first(trace, "saturate")]
    assert s.cf_delivered_total == GPU_UNITS == 700
    assert s.delivered_total == 490
    assert s.cf_delivered_units[ACTOR - 1] > s.delivered_units[ACTOR - 1]
    for t in trace:
        if t.phase != "fault":
            assert t.cf_delivered_total >= t.delivered_total, t.step
    fault = trace[_first(trace, "fault")]
    assert fault.cf_delivered_total == 0 and fault.delivered_total == 290


def test_the_saturated_sweep_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "saturate")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


# --- the time-slicing model ------------------------------------------------------


def test_waterfill_is_fair_work_conserving_and_never_over_grants():
    cases = [
        ([122, 150, 140, 28], 700),
        ([122, 100, 100, 100, 100, 100, 140, 28], 700),
        ([1000, 1000], 700),
        ([], 700),
        ([5], 700),
    ]
    for demands, cap in cases:
        grant = waterfill(demands, cap)
        assert all(0 <= g <= d for g, d in zip(grant, demands))
        assert sum(grant) == min(sum(demands), cap)
        short = [g for g, d in zip(grant, demands) if g < d]
        assert len(set(short)) <= 1, "unsatisfied claimants get equal shares"
        if short:
            assert all(g <= short[0] for g in grant)


def test_time_slicing_shares_by_process_not_by_tenant():
    """NVIDIA: an equal share of time to all GPU processes. Five processes
    take five shares; the same demand in one process takes one."""
    five = allocate_timeslice([[122], [100] * 5, [140], [28]], GPU_UNITS, False)
    one = allocate_timeslice([[122], [500], [140], [28]], GPU_UNITS, False)
    assert five == [96, 480, 96, 28]
    assert one[0] == 122 and one[2] == 140 and one[1] == 410
    assert all(isinstance(v, Fraction) for v in five)


# --- the ledger ---------------------------------------------------------------------


def test_the_slice_ledger_balances_on_every_step_exactly():
    for s in simulate():
        assert s.memory_slices_allocated + s.memory_slices_free == 8, s.step
        assert s.sm_slices_allocated + s.sm_slices_free == 7, s.step
        ledger = slice_ledger(ANATOMY.regions, s.instance_phases)
        assert s.memory_slices_allocated == ledger["memory_allocated"]
        assert s.sm_slices_allocated == ledger["sm_allocated"]
        assert s.memory_gb_allocated == sum(s.instance_memory_gb)
        assert s.memory_gb_allocated == 10 * s.memory_slices_allocated


def test_the_ledger_fills_in_the_partition_and_never_moves_again():
    trace = simulate()
    pairs = [(s.memory_slices_allocated, s.sm_slices_allocated) for s in trace]
    first = _first(trace, "partition")
    assert pairs[:first] == [(0, 0)] * first
    assert pairs[first:first + 2] == [(6, 6), (8, 7)]
    assert all(p == (8, 7) for p in pairs[first + 1:])
    done = trace[first + 1]
    assert done.instance_memory_gb == [20, 20, 20, 20]
    assert done.memory_gb_allocated == 80
    assert sum(SIZES) == GPU_UNITS


def test_a_fault_frees_no_slices():
    """The instance outlives its application: the ledger at the fault is
    the ledger before it, and nothing is reconfigured to recover."""
    trace = simulate()
    fault = trace[_first(trace, "fault")]
    assert fault.instance_phases[ACTOR - 1] == "faulted"
    assert (fault.memory_slices_free, fault.sm_slices_free) == (0, 0)
    assert fault.instance_memory_gb[ACTOR - 1] == 20


# --- ordering, regions, power ----------------------------------------------------------


def test_nothing_runs_before_the_partition_exists():
    trace = simulate()
    for s in trace[: _first(trace, "running")]:
        assert s.demand_units == [0] * 4 and s.delivered_total == 0, s.step
    assert not trace[0].mig_enabled and trace[0].active_regions == []
    assert all(s.mig_enabled for s in trace[1:])
    enable = trace[_first(trace, "enable")]
    assert enable.instance_phases == ["none"] * 4


def test_the_configuration_is_written_once_and_leaves_the_data_path():
    """The control block is lit in exactly the enable and partition phases;
    not while tenants run, not at the fault, not for the recovery."""
    for s in simulate():
        lit = bool(CONTROL & set(s.active_regions))
        assert lit == (s.phase in ("enable", "partition")), s.step


def test_the_shared_strips_are_lit_whenever_mig_is_on():
    for s in simulate():
        assert (SHARED <= set(s.active_regions)) == s.mig_enabled, s.step


def test_an_instance_lights_only_its_own_lane():
    for s, row in zip(simulate(), _script()):
        assert s.active_regions == regions_for(
            row["mig"], s.instance_phases, row["configuring"]
        )
    base = set(regions_for(True, ["running"] * 4, False))
    for idx in INSTANCES:
        phases = ["running"] * 4
        phases[idx - 1] = "faulted"
        gone = base - set(regions_for(True, phases, False))
        assert len(gone) == 4 and all(r.endswith(f"-i{idx}") for r in gone), idx


def test_the_faulted_lane_is_dark_and_the_rest_are_not():
    trace = simulate()
    s = trace[_first(trace, "fault")]
    assert _lane(s.active_regions, ACTOR) == set()
    for i in NEIGHBOURS:
        assert len(_lane(s.active_regions, i)) == 4


def test_one_power_figure_for_the_whole_gpu():
    """Power is shared: a function of the total work, not of who did it."""
    for s in simulate():
        assert s.gpu_watts == gpu_watts_for(s.delivered_total), s.step
        assert s.gpu_watts <= MAX_W
    assert gpu_watts_for(GPU_UNITS) == MAX_W


def test_sizes_come_from_the_profile_table():
    assert SIZES == [100 * PROFILES[LAYOUT[i]["profile"]]["sm"] for i in INSTANCES]
    assert SIZES == [200, 200, 200, 100]
    assert {r.kind for r in ANATOMY.regions if r.id in SHARED | CONTROL} == set(PLANT_KINDS)


def test_the_end_matches_the_running_step():
    trace = simulate()
    running, steady = trace[_first(trace, "running")], trace[-1]
    assert steady.phase == "steady"
    assert steady.delivered_units == running.delivered_units
    assert set(steady.active_regions) == set(running.active_regions)
    assert steady.gpu_watts == running.gpu_watts
