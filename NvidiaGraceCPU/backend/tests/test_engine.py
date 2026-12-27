"""Full-trace invariants for the Grace CPU Superchip rack-power engine (style
of the GPU, R760 and R9810 twins): assert over the whole simulate() trace, no
HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    BANDWIDTH_GBPS,
    BUDGET_WATTS,
    CF_DIMM_GB,
    CF_DIMM_SLOTS,
    CF_MAX_DIMM_GB,
    CF_NODE_WATTS,
    CF_NODES,
    CORES,
    DDR5_MW_PER_GBPS,
    DDR5_POWER_RATIO,
    DIMM_SLOTS,
    DIMM_SWAP_MINUTES,
    LPDDR_GBPS_PER_CPU,
    LPDDR_MW_PER_GBPS,
    LPDDR_WATTS_PER_CPU,
    MEMORY_GB,
    MODULE_SWAP_MINUTES,
    MODULE_WATTS,
    NODE_WATTS,
    NODES,
    dimm_slots_needed,
    full_node_watts,
    memory_watts,
    node_ledger,
    nodes_within_budget,
    rack_watts,
    service_unit,
    simulate,
    upgradable_gb,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "empty", "seat", "standby", "poweron", "load", "fill", "budget",
    "fault", "swap", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}
MODULE = {r.id for r in ANATOMY.regions if r.on_module}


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


# --- the hero counters -------------------------------------------------------


def test_the_engine_has_as_many_dimm_slots_as_the_drawing():
    """The slot count the memory model is fed is the number of slots drawn,
    and that number is none: every memory region is on the module."""
    memory = [r for r in ANATOMY.regions if r.kind == "memory"]
    slots_drawn = [r for r in memory if not r.on_module]
    assert DIMM_SLOTS == len(slots_drawn) == 0
    assert memory, "the memory is drawn; it is just not in slots"


def test_dimm_slots_and_upgradable_memory_are_zero_on_every_step():
    """Both exist to be zero, and both are computed: each step's values are
    what the memory model returns for this module."""
    for s in simulate():
        assert s.dimm_slots == DIMM_SLOTS == 0, s.step
        assert s.memory_upgradable_gb == upgradable_gb(DIMM_SLOTS, MEMORY_GB, CF_MAX_DIMM_GB) == 0, s.step


def test_the_zero_is_not_because_there_is_no_memory():
    """On the steps where it matters, 480 GB is fitted and delivering."""
    trace = simulate()
    for s in trace[1:]:
        assert s.memory_on_module_gb == MEMORY_GB == 480, s.step
    load = trace[_first(trace, "load")]
    assert load.memory_bandwidth_gbps == BANDWIDTH_GBPS == 1_000
    assert load.memory_watts > 0


def test_the_model_would_count_slots_and_headroom_if_the_memory_were_in_dimms():
    """Not constants: the same functions, given DIMMs, return the
    counterfactual's numbers."""
    assert dimm_slots_needed(BANDWIDTH_GBPS) == CF_DIMM_SLOTS == 20
    # 19 DDR5-6400 channels fall short of the bandwidth and 20 reach it.
    assert 19 * 512 < BANDWIDTH_GBPS * 10 <= 20 * 512
    assert CF_DIMM_SLOTS * CF_DIMM_GB == MEMORY_GB, "the same capacity is fitted"
    assert upgradable_gb(CF_DIMM_SLOTS, MEMORY_GB, CF_MAX_DIMM_GB) == 4_640
    assert upgradable_gb(0, MEMORY_GB, CF_MAX_DIMM_GB) == 0
    assert upgradable_gb(1, 24, 256) == 232
    for s in simulate():
        assert s.cf_dimm_slots == 20 and s.cf_memory_upgradable_gb == 4_640, s.step


# --- the power ledger ----------------------------------------------------------


def test_the_node_ledger_closes_on_every_step():
    """cores + memory + rest == node, exactly."""
    for s in simulate():
        assert s.cores_watts + s.memory_watts + s.rest_watts == s.node_watts, s.step


def test_the_rack_never_exceeds_its_budget():
    """nodes x watts <= budget, for this rack and the counterfactual."""
    for s in simulate():
        assert s.budget_watts == BUDGET_WATTS == 20_000
        assert s.rack_watts <= s.budget_watts, s.step
        assert s.cf_rack_watts <= s.budget_watts, s.step
        assert s.headroom_watts == s.budget_watts - s.rack_watts, s.step


def test_the_rack_ledger_is_the_sum_of_its_nodes():
    """The node in focus plus every other racked node at full load."""
    trace = simulate()
    fill = _first(trace, "fill")
    for i, s in enumerate(trace):
        others = NODES - 1 if i >= fill else 0
        cf_others = CF_NODES - 1 if i >= fill else 0
        assert s.rack_watts == rack_watts(s.node_watts, others, NODE_WATTS), s.step
        assert s.cf_rack_watts == rack_watts(s.cf_node_watts, cf_others, CF_NODE_WATTS), s.step
        focus = 1 if s.phase in {"load", "fill", "budget", "steady"} else 0
        assert s.nodes_online == others + focus, s.step
        assert s.cf_nodes_online == cf_others + focus, s.step


def test_the_module_at_full_load_is_nvidias_five_hundred_watts():
    """Cores and memory together are NVIDIA's module figure; the memory part
    is NVIDIA's 16 W per processor; the split is a subtraction."""
    cores, memory, rest = node_ledger("load", LPDDR_MW_PER_GBPS)
    assert cores + memory == MODULE_WATTS == 500
    assert memory == 2 * LPDDR_WATTS_PER_CPU == 32
    assert LPDDR_MW_PER_GBPS == LPDDR_WATTS_PER_CPU * 1000 // LPDDR_GBPS_PER_CPU == 32
    assert (cores, rest) == (468, 100)
    assert NODE_WATTS == 600
    load = simulate()[4]
    assert (load.cores_watts, load.memory_watts, load.rest_watts, load.node_watts) == (468, 32, 100, 600)


def test_the_counterfactual_differs_only_in_its_memory():
    """Same cores, same rest, same bandwidth; memory charged at NVIDIA's
    claimed ratio. The difference in node watts is the memory's and nothing
    else's, on every step."""
    assert DDR5_MW_PER_GBPS == DDR5_POWER_RATIO * LPDDR_MW_PER_GBPS == 160
    assert DDR5_POWER_RATIO == 5
    assert memory_watts(BANDWIDTH_GBPS, DDR5_MW_PER_GBPS) == 160
    assert CF_NODE_WATTS == full_node_watts(DDR5_MW_PER_GBPS) == 728
    for power in ("absent", "off", "standby", "idle", "load"):
        cores, _mem, rest = node_ledger(power, LPDDR_MW_PER_GBPS)
        cf_cores, _cf_mem, cf_rest = node_ledger(power, DDR5_MW_PER_GBPS)
        assert (cores, rest) == (cf_cores, cf_rest), power
    for s in simulate():
        assert s.cf_node_watts - s.node_watts == s.cf_memory_watts - s.memory_watts, s.step
        assert s.cf_memory_watts == DDR5_POWER_RATIO * s.memory_watts, s.step


def test_nodes_within_budget_is_computed_and_maximal_for_both():
    assert NODES == nodes_within_budget(BUDGET_WATTS, NODE_WATTS) == 33
    assert CF_NODES == nodes_within_budget(BUDGET_WATTS, CF_NODE_WATTS) == 27
    for count, watts in ((NODES, NODE_WATTS), (CF_NODES, CF_NODE_WATTS)):
        assert count * watts <= BUDGET_WATTS < (count + 1) * watts
    assert (NODES + 1) * NODE_WATTS == 20_400
    assert (CF_NODES + 1) * CF_NODE_WATTS == 20_384
    trace = simulate()
    load = _first(trace, "load")
    for i, s in enumerate(trace):
        measured = i >= load
        assert s.nodes_within_budget == (NODES if measured else 0), s.step
        assert s.cf_nodes_within_budget == (CF_NODES if measured else 0), s.step
        assert s.cores_within_budget == s.nodes_within_budget * CORES, s.step
        assert s.cf_cores_within_budget == s.cf_nodes_within_budget * CORES, s.step
    assert trace[-1].cores_within_budget == 4_752
    assert trace[-1].cf_cores_within_budget == 3_888


def test_the_rack_is_power_limited_not_space_limited():
    """Both racks stop because of the feed: 33 and 27 one-unit nodes leave
    mounting positions free in a 42-unit rack."""
    assert CF_NODES < NODES < 42


def test_the_fill_reaches_the_computed_count_and_one_more_is_refused():
    trace = simulate()
    fill, budget = trace[_first(trace, "fill")], trace[_first(trace, "budget")]
    assert fill.nodes_racked == fill.nodes_online == NODES
    assert fill.rack_watts == NODES * NODE_WATTS == 19_800
    assert fill.cf_rack_watts == CF_NODES * CF_NODE_WATTS == 19_656
    assert budget.nodes_racked == NODES, "the 34th node is not racked"
    assert budget.headroom_watts == 200 < NODE_WATTS
    assert "20,400" in budget.description
    # Rack-wide memory watts, the figures the copy quotes.
    assert NODES * 32 == 1_056 and CF_NODES * 160 == 4_320


def test_memory_draws_less_at_every_powered_step():
    for s in simulate():
        if s.memory_watts:
            assert s.memory_watts < s.cf_memory_watts, s.step
        else:
            assert s.cf_memory_watts == 0, s.step


# --- the price -----------------------------------------------------------------


def test_the_service_unit_is_the_module_when_there_are_no_slots():
    """One failed memory device: with slots, one DIMM and no cores; with
    none, all the memory and every core."""
    assert service_unit(DIMM_SLOTS, MEMORY_GB, CORES) == (480, 144)
    assert service_unit(CF_DIMM_SLOTS, MEMORY_GB, CORES) == (CF_DIMM_GB, 0) == (24, 0)
    assert service_unit(1, 64, 144) == (64, 0)


def test_the_swap_replaces_everything_on_the_module_and_the_counterfactual_one_dimm():
    trace = simulate()
    swap = _first(trace, "swap")
    for i, s in enumerate(trace):
        if i < swap:
            assert (s.memory_replaced_gb, s.cores_replaced_with_memory) == (0, 0), s.step
            assert (s.cf_memory_replaced_gb, s.cf_cores_replaced_with_memory) == (0, 0), s.step
            assert s.service_minutes == s.cf_service_minutes == 0, s.step
        else:
            assert (s.memory_replaced_gb, s.cores_replaced_with_memory) == (MEMORY_GB, CORES), s.step
            assert (s.cf_memory_replaced_gb, s.cf_cores_replaced_with_memory) == (CF_DIMM_GB, 0), s.step
            assert s.service_minutes == MODULE_SWAP_MINUTES > s.cf_service_minutes == DIMM_SWAP_MINUTES


def test_the_fault_drains_one_node_and_the_rest_keep_running():
    trace = simulate()
    fault, swap = trace[_first(trace, "fault")], trace[_first(trace, "swap")]
    assert fault.nodes_online == swap.nodes_online == NODES - 1
    assert fault.cf_nodes_online == swap.cf_nodes_online == CF_NODES - 1
    assert fault.nodes_racked == NODES
    assert fault.rack_watts == 19_210 and swap.rack_watts == 19_200
    assert fault.memory_bandwidth_gbps == swap.memory_bandwidth_gbps == 0
    assert swap.node_watts == 0, "the node is dark while its module is out"
    # The module is not lit while it is faulted or out of the node.
    for s in (fault, swap):
        assert not MODULE & set(s.active_regions), s.step
        assert "rack-nodes" in s.active_regions


def test_the_module_swap_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "swap"
    # Its clock span is the repair time.
    swap = _first(trace, "swap")
    assert trace[swap].elapsed_seconds - trace[swap - 1].elapsed_seconds == MODULE_SWAP_MINUTES * 60


def test_the_rack_returns_to_where_it_was():
    trace = simulate()
    budget, steady = trace[_first(trace, "budget")], trace[-1]
    assert steady.phase == "steady"
    assert (steady.nodes_online, steady.rack_watts) == (budget.nodes_online, budget.rack_watts)
    assert steady.memory_upgradable_gb == 0 and steady.cf_memory_upgradable_gb > 0


# --- ordering and lighting -------------------------------------------------------


def test_nothing_is_measured_before_load_or_filled_before_it_is_measured():
    trace = simulate()
    seat, load, fill = (_first(trace, p) for p in ("seat", "load", "fill"))
    assert seat < load < fill < _first(trace, "fault")
    assert trace[0].nodes_racked == 0 and trace[0].memory_on_module_gb == 0
    for s in trace[seat:fill]:
        assert s.nodes_racked == 1, s.step
    for s in trace[fill:]:
        assert s.nodes_racked == NODES, s.step


def test_standby_wakes_only_the_management_controller():
    trace = simulate()
    s = trace[_first(trace, "standby")]
    node_kinds = {KIND[r] for r in s.active_regions} - {"feed", "rack"}
    assert node_kinds == {"power", "management"}
    assert (s.cores_watts, s.memory_watts, s.rest_watts) == (0, 0, 10)


def test_no_module_part_is_lit_before_the_main_rails():
    trace = simulate()
    for s in trace[:_first(trace, "poweron")]:
        assert not MODULE & set(s.active_regions), s.step


def test_the_module_lights_as_one_piece():
    """Processors, link and memory are one part: all lit or none."""
    for s in simulate():
        lit = MODULE & set(s.active_regions)
        assert not lit or lit == MODULE, (s.step, sorted(lit))
        assert bool(lit) == (s.cores_watts > 0), s.step


def test_grouped_regions_light_together():
    groups = [
        [r.id for r in ANATOMY.regions if r.kind == kind]
        for kind in ("power", "cooling", "riser")
    ]
    for s in simulate():
        active = set(s.active_regions)
        for group in groups:
            lit = active & set(group)
            assert not lit or lit == set(group), (s.step, sorted(lit))


def test_full_load_steps_light_the_whole_map():
    """Every part of the node and the rack. The dashed outlines of the other
    design's DIMM slots are not parts of this node and never light."""
    everything = {r.id for r in ANATOMY.regions if r.kind != "ghost"}
    for s in simulate():
        if s.phase in {"load", "fill", "budget", "steady"}:
            assert set(s.active_regions) == everything, s.step


# --- honesty ---------------------------------------------------------------------


def test_illustrative_figures_and_vendor_claims_are_labelled_in_the_trace():
    """Every step says its figures are illustrative; every step that leans
    on the power ratio or the module figure names NVIDIA."""
    for s in simulate():
        assert "illustrative" in s.description, s.step
        if "one-fifth" in s.description or "500 W" in s.description:
            assert "NVIDIA" in s.description, s.step
    trace = simulate()
    load = trace[_first(trace, "load")].description
    assert "NVIDIA" in load and "one-fifth" in load and "subtraction" in load
    swap = trace[_first(trace, "swap")].description
    assert "twin's reading" in swap and "publishes no field-replacement procedure" in swap
    # NVIDIA's datasheet contradicts the premise of the fault; both steps say so.
    fault = trace[_first(trace, "fault")].description
    for text in (fault, swap):
        assert "datasheet" in text and "service or replace failed memory in the field" in text
    last = trace[-1].description
    assert "Vera" in last and "March 2026" in last and "SOCAMM" in last
    assert "field-replaceable" in last and "October 27, 2026" in last
    assert "press coverage" not in last
