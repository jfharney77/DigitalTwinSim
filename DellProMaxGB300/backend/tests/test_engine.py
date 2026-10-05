"""Full-trace invariants for the Pro Max with GB300 inference engine: assert
over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    C2C_BW_GBPS,
    COHERENT_GB,
    HBM_GB,
    HBM_GB_PER_TOKEN,
    LPDDR_BW_GBPS,
    LPDDR_GB,
    LPDDR_GB_PER_TOKEN,
    MODEL_GB,
    decode_rate,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "power", "post", "boot", "map", "prefill", "decode", "sustained"]
GENERATION = {"prefill", "decode", "sustained"}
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


def test_explicit_copies_are_zero_on_every_step():
    """The hero counter. No step of the trace — boot, map, prefill, decode,
    an hour of sustained generation — moves a byte by explicit
    host-to-device copy."""
    for s in simulate():
        assert s.explicit_copies_gb == 0, f"step {s.step} ({s.phase})"


def test_the_gpu_addresses_both_pools_from_post_before_any_model():
    """Reach is set by the platform, not by what was copied: coherent memory
    is 0 until firmware trains both pools and the link, then exactly
    496 + 252 = 748 on every later step — and the model is mapped only after."""
    trace = simulate()
    post = _first("post")
    for i, s in enumerate(trace):
        assert s.coherent_memory_gb == (0 if i < post else COHERENT_GB), s.step
    assert COHERENT_GB == LPDDR_GB + HBM_GB == 748
    assert post < _first("map")


def test_the_model_is_larger_than_hbm_and_resident_anyway():
    """From the map on, the whole model is resident across both pools; it is
    bigger than the HBM could hold, and each share fits its pool."""
    trace = simulate()
    mapped = _first("map")
    for i, s in enumerate(trace):
        total = s.weights_hbm_gb + s.weights_lpddr_gb
        if i < mapped:
            assert total == 0, s.step
        else:
            assert total == MODEL_GB > HBM_GB, s.step
            assert s.weights_hbm_gb <= HBM_GB and s.weights_lpddr_gb <= LPDDR_GB
            assert s.weights_lpddr_gb > 0, "some of the model must live in LPDDR5X"


def test_placement_never_changes_after_the_map():
    """No paging, no eviction, no migration: the split made at the map is
    the split for the rest of the run."""
    trace = simulate()
    mapped = trace[_first("map")]
    for s in trace[_first("map"):]:
        assert (s.weights_hbm_gb, s.weights_lpddr_gb) == (
            mapped.weights_hbm_gb, mapped.weights_lpddr_gb,
        ), s.step


def test_the_model_is_read_from_disk_exactly_once():
    """storage_read_gb is 0 before the map, equals the model size at the
    map, and never grows again."""
    trace = simulate()
    mapped = _first("map")
    for i, s in enumerate(trace):
        assert s.storage_read_gb == (0 if i < mapped else MODEL_GB), s.step


def test_reading_the_model_off_disk_is_the_longest_stage():
    """The honest cost: coherence removes the copy after the read, never the
    read. The map holds the unique maximum cycle cost."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "map"
    assert "storage" in _kinds(longest[0])


def test_pcie_is_quiet_while_tokens_flow():
    """No PCIe crossing between CPU memory and GPU memory: during
    generation no PCIe-row region (lanes, drives, display card, NIC) is lit,
    while the GPU, both memories and the link are."""
    for s in simulate():
        if s.phase in GENERATION:
            kinds = _kinds(s)
            assert not kinds & {"pcie", "storage", "display", "network"}, s.step
            assert {"gpu", "gpumemory", "cpumemory", "c2c", "addressspace"} <= kinds


def test_the_cpus_memory_works_for_the_gpu_while_the_cpu_rests():
    """During generation LPDDR5X is lit and the Grace cores are not: the GPU
    reads the CPU's memory through its controllers without the cores."""
    for s in simulate():
        if s.phase in GENERATION:
            kinds = _kinds(s)
            assert "cpumemory" in kinds and "cpu" not in kinds, s.step


def test_the_gpu_reaches_lpddr_with_loads_only_when_it_computes():
    """C2C traffic (GPU loads of LPDDR5X-resident weights) is nonzero exactly
    in the generation phases, and never exceeds what LPDDR5X — or the link —
    can supply. Data moves; it is read, not copied."""
    for s in simulate():
        if s.phase in GENERATION:
            assert 0 < s.c2c_gbps <= min(LPDDR_BW_GBPS, C2C_BW_GBPS), s.step
        else:
            assert s.c2c_gbps == 0, s.step


def test_tokens_flow_only_from_decode_and_do_not_fade():
    trace = simulate()
    decode = _first("decode")
    for i, s in enumerate(trace):
        assert (s.tokens_per_second > 0) == (i >= decode), s.step
    assert trace[-1].tokens_per_second == trace[decode].tokens_per_second, (
        "nothing paged or copied, so the sustained rate equals the first"
    )


def test_placement_matters_for_speed_not_for_fit():
    """The honest counterweight. The trace's token rate is the bandwidth
    arithmetic for its placement; the LPDDR5X share is a minority of each
    token's bytes but the majority of its time; and moving everything to
    LPDDR5X still runs — just several times slower."""
    trace = simulate()
    rate = trace[_first("decode")].tokens_per_second
    assert rate == decode_rate(HBM_GB_PER_TOKEN, LPDDR_GB_PER_TOKEN)
    total = HBM_GB_PER_TOKEN + LPDDR_GB_PER_TOKEN
    byte_share = LPDDR_GB_PER_TOKEN / total
    t_hbm = HBM_GB_PER_TOKEN / 7100
    t_lp = LPDDR_GB_PER_TOKEN / LPDDR_BW_GBPS
    assert byte_share < 0.5 < t_lp / (t_hbm + t_lp)
    all_lpddr = decode_rate(0, total)
    assert 0 < all_lpddr < rate / 3, "slower, but it still runs"


def test_power_stays_under_the_supply_and_peaks_at_prefill():
    trace = simulate()
    watts = [s.power_watts for s in trace]
    assert watts[0] == 0
    assert max(watts) <= 1600, "the 1,600 W supply is the ceiling"
    assert trace[watts.index(max(watts))].phase == "prefill"


def test_coolant_moves_before_silicon_draws_power():
    """The pump runs from the first powered step, and on every step after."""
    for s in simulate()[_first("power"):]:
        assert "cooling" in _kinds(s), s.step
    assert "cpu" not in _kinds(simulate()[_first("power")])


def test_camel_case_wire_keys():
    """c2c_gbps would camelize to c2CGbps; the alias pins c2cGbps, which is
    what frontend/src/types.ts declares."""
    data = simulate()[6].model_dump(by_alias=True)
    assert "c2cGbps" in data and "explicitCopiesGb" in data
    assert "weightsHbmGb" in data and "weightsLpddrGb" in data
