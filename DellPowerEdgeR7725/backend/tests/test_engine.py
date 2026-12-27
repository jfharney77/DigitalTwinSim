"""Full-trace invariants for the PowerEdge R7725 memory-tiering engine:
assert over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    COLD_GB,
    CXL_GB,
    CXL_MODULES,
    CXL_NS,
    DIMM_GB,
    DIMM_MODULE_GB,
    DIMM_NS,
    DIMM_SLOTS,
    DIMM_USABLE_GB,
    HOT_GB,
    PSU_WATTS,
    TOTAL_GB,
    WORKLOAD_GB,
    cxl_access_share,
    cxl_bandwidth_gbps,
    dimm_bandwidth_gbps,
    hot_share_of_overflow,
    mean_access_ns,
    place,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "power", "post", "enumerate", "boot", "fill", "spill", "tier", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}


def _first(phase: str) -> int:
    return next(i for i, s in enumerate(simulate()) if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_no_application_change_on_any_step():
    """The hero counter. The model field is also constrained to zero."""
    for s in simulate():
        assert s.application_changes == 0, f"step {s.step} ({s.phase})"


def test_memory_online_passes_the_dimm_total_exactly_when_cxl_enumerates():
    """Memory online is 0 until POST trains the DIMMs, equals the 24 slots'
    worth after it, and exceeds that from the enumeration step on — the same
    step on which the CXL modules first light. No slot was added."""
    trace = simulate()
    post, enum = _first("post"), _first("enumerate")
    assert DIMM_GB == DIMM_SLOTS * DIMM_MODULE_GB, "every slot is already full"
    for i, s in enumerate(trace):
        expected = 0 if i < post else DIMM_GB if i < enum else TOTAL_GB
        assert s.memory_online_gb == expected, s.step
    assert TOTAL_GB - DIMM_GB == CXL_GB > 0
    first_lit = next(i for i, s in enumerate(trace) if "cxlmemory" in _kinds(s))
    assert first_lit == enum
    assert "dimm" in _kinds(trace[post]) and "cxlmemory" not in _kinds(trace[post])


def test_the_os_sees_one_extra_node_with_no_processors():
    """NUMA nodes appear at boot: one per drawn band, and the number without
    processors equals the number of bands that cover no processor on the map."""
    trace = simulate()
    boot = _first("boot")
    nodes = [r for r in ANATOMY.regions if r.kind == "numanode"]
    cpus = [r for r in ANATOMY.regions if r.kind == "cpu"]
    cpuless = [
        n for n in nodes
        if not any(n.x < c.x + c.w and c.x < n.x + n.w for c in cpus)
    ]
    for i, s in enumerate(trace):
        if i < boot:
            assert (s.numa_nodes, s.cpuless_nodes) == (0, 0), s.step
            assert "numanode" not in _kinds(s), s.step
        else:
            assert s.numa_nodes == len(nodes) == 3, s.step
            assert s.cpuless_nodes == len(cpuless) == 1, s.step
    assert {n.id for n in nodes} <= set(trace[boot].active_regions)


def test_the_dimms_fill_first():
    """Default allocation is local: nothing lands in CXL memory while a DIMM
    page is free. The fill step ends with the DIMMs full and CXL empty."""
    trace = simulate()
    for s in trace:
        if s.resident_cxl_gb > 0:
            assert s.resident_dimm_gb == DIMM_USABLE_GB, s.step
    fill = trace[_first("fill")]
    assert (fill.resident_dimm_gb, fill.resident_cxl_gb) == (DIMM_USABLE_GB, 0)
    assert "cxlmemory" not in _kinds(fill) and "cxllink" not in _kinds(fill)


def test_the_workload_is_larger_than_the_dimms_and_resident_anyway():
    """From the spill on, the whole workload is in memory, split across both
    tiers, each share within its tier's capacity — and the trace's split is
    what first-touch placement computes."""
    trace = simulate()
    assert WORKLOAD_GB > DIMM_GB, "the workload must not fit in 24 slots"
    assert WORKLOAD_GB == HOT_GB + COLD_GB
    dimm, cxl, swapped = place(WORKLOAD_GB, DIMM_USABLE_GB, CXL_GB)
    assert swapped == 0 and cxl > 0
    for s in trace[_first("spill"):]:
        assert (s.resident_dimm_gb, s.resident_cxl_gb) == (dimm, cxl), s.step
        assert s.resident_dimm_gb + s.resident_cxl_gb == WORKLOAD_GB
        assert s.resident_dimm_gb <= DIMM_GB and s.resident_cxl_gb <= CXL_GB


def test_nothing_is_swapped_and_without_cxl_something_would_be():
    """swappedToDiskGb is computed, not declared: on every step it is what
    is left of the loaded workload after both tiers. Take the CXL modules
    away and the same arithmetic puts the overflow on a swap device."""
    trace = simulate()
    for s in trace:
        loaded = s.resident_dimm_gb + s.resident_cxl_gb + s.swapped_to_disk_gb
        assert s.swapped_to_disk_gb == place(loaded, DIMM_USABLE_GB, CXL_GB)[2] == 0, s.step
    without = place(WORKLOAD_GB, DIMM_USABLE_GB, 0)
    assert without == (DIMM_USABLE_GB, 0, WORKLOAD_GB - DIMM_USABLE_GB)
    assert without[2] > 0
    for s in trace[_first("tier"):]:
        assert "storage" not in _kinds(s), "sorted pages go to memory, not to disk"


def test_tiering_changes_which_pages_not_how_many():
    """The split in gigabytes is identical before and after tiering. What
    changes is the hot set's share of CXL memory, which starts at the share
    load order gives it and ends at zero; every gigabyte promoted is paid
    for with a gigabyte demoted, and migration happens in the tier phase
    only."""
    trace = simulate()
    spill, tier, steady = (trace[_first(p)] for p in ("spill", "tier", "steady"))
    assert (
        (spill.resident_dimm_gb, spill.resident_cxl_gb)
        == (tier.resident_dimm_gb, tier.resident_cxl_gb)
        == (steady.resident_dimm_gb, steady.resident_cxl_gb)
    )
    expected_hot = round(spill.resident_cxl_gb * hot_share_of_overflow())
    assert spill.hot_in_cxl_gb == expected_hot > 0
    assert tier.hot_in_cxl_gb == steady.hot_in_cxl_gb == 0
    assert tier.migrated_gb == 2 * spill.hot_in_cxl_gb
    for i, s in enumerate(trace):
        assert s.migrated_gb == (0 if i < _first("tier") else tier.migrated_gb), s.step
    for s in trace:
        assert s.hot_in_cxl_gb <= s.resident_cxl_gb


def test_placement_decides_speed_not_fit():
    """The honest cost. CXL memory is slower, so the trace's latency is the
    arithmetic for where the hot pages sit: worse after the spill than after
    tiering, never as good as DIMMs alone, and an all-CXL placement still
    runs, at CXL latency."""
    trace = simulate()
    assert CXL_NS > DIMM_NS
    for s in trace:
        cold_in_cxl = s.resident_cxl_gb - s.hot_in_cxl_gb
        share = cxl_access_share(s.hot_in_cxl_gb, cold_in_cxl)
        assert s.cxl_access_percent == round(100 * share, 1), s.step
        expected = mean_access_ns(share) if s.resident_dimm_gb else 0
        assert s.mean_access_ns == expected, s.step
    spill, steady = trace[_first("spill")], trace[_first("steady")]
    assert spill.mean_access_ns > steady.mean_access_ns > DIMM_NS
    assert spill.cxl_access_percent > 4 * steady.cxl_access_percent
    # Same bytes in CXL before and after; a very different share of accesses.
    assert spill.resident_cxl_gb == steady.resident_cxl_gb
    assert mean_access_ns(1.0) == CXL_NS, "all-CXL still runs, at CXL latency"
    assert mean_access_ns(0.0) == DIMM_NS


def test_the_cxl_tier_has_less_bandwidth_by_link_arithmetic():
    """Bandwidth ceilings from the interface standards, not from a benchmark:
    one DDR5 channel outruns one CXL module's link, and the 24 channels
    together outrun the modules together."""
    assert dimm_bandwidth_gbps(1) > cxl_bandwidth_gbps(1)
    assert dimm_bandwidth_gbps(DIMM_SLOTS) > cxl_bandwidth_gbps(CXL_MODULES)


def test_tiering_is_the_longest_stage():
    """The unique maximum cycle cost is the kernel sorting pages: it has to
    observe which pages are hot and then copy them, and until it finishes
    the workload runs at the slower mix. It works in memory only."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "tier"
    assert {"dimm", "cxlmemory", "cxllink", "cpu"} <= _kinds(longest[0])


def test_cxl_pages_are_always_reached_across_the_link():
    """Whenever the workload has pages in CXL memory, the link and the
    modules are both lit; the modules never light without the link."""
    for s in simulate():
        kinds = _kinds(s)
        if s.resident_cxl_gb > 0:
            assert {"cxllink", "cxlmemory"} <= kinds, s.step
        assert ("cxlmemory" in kinds) == ("cxllink" in kinds), s.step


def test_cxl_is_dark_until_firmware_enumerates_it():
    trace = simulate()
    for s in trace[:_first("enumerate")]:
        assert not _kinds(s) & {"cxlmemory", "cxllink"}, s.step


def test_fans_turn_whenever_a_processor_is_awake_and_power_fits_one_supply():
    trace = simulate()
    for s in trace:
        if "cpu" in _kinds(s):
            assert {"cooling", "power"} <= _kinds(s), s.step
    watts = [s.power_watts for s in trace]
    assert watts[0] == 0
    assert max(watts) <= PSU_WATTS, "one supply of the redundant pair carries the load"
    assert trace[watts.index(max(watts))].phase in {"fill", "spill", "tier"}


def test_camel_case_wire_keys():
    data = simulate()[6].model_dump(by_alias=True)
    for key in (
        "memoryOnlineGb", "numaNodes", "cpulessNodes", "residentDimmGb",
        "residentCxlGb", "hotInCxlGb", "migratedGb", "swappedToDiskGb",
        "applicationChanges", "cxlAccessPercent", "meanAccessNs",
    ):
        assert key in data, key
