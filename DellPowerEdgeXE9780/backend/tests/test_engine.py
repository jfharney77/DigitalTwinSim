"""Full-trace invariants for the XE9780 power-on engine (style of the GPU,
XE9680 and XE9785L twins): assert over the whole simulate() trace, no HTTP
layer."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    GPUS,
    GPU_WATTS,
    PSU_COUNT,
    PSU_WATTS,
    SLOTS_B200,
    SLOTS_B300,
    fabric_path,
    simulate,
    slots_on_gpu_fabric_paths,
)
from app.models import BoardLink, NodeRegion
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "standby", "post", "airflow", "gpuinit", "nvlink", "ports", "ready"]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

BY_ID = {r.id: r for r in ANATOMY.regions}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _slots_carrying_a_gpu_port() -> int:
    """Independent of the engine's helper: follow the drawn ``fabric`` links
    outward from every GPU (plain graph reachability) and count the PCIe
    slot regions reached."""
    adj: dict[str, set[str]] = {}
    for link in ANATOMY.links:
        if link.kind == "fabric":
            adj.setdefault(link.a, set()).add(link.b)
            adj.setdefault(link.b, set()).add(link.a)
    seen: set[str] = set()
    stack = [r.id for r in _kind("gpu")]
    while stack:
        here = stack.pop()
        if here in seen:
            continue
        seen.add(here)
        stack.extend(adj.get(here, ()))
    return sum(1 for rid in seen if BY_ID[rid].kind == "slot")


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_no_pcie_slot_carries_gpu_networking_on_any_step():
    """The hero counter exists to be zero, and it is not asserted in a
    vacuum: walking the anatomy's wiring from every GPU to its port passes
    through no PCIe slot, and the trace reports exactly that count."""
    computed = _slots_carrying_a_gpu_port()
    assert computed == 0
    assert slots_on_gpu_fabric_paths(ANATOMY) == computed
    for s in simulate():
        assert s.pcie_slots_used_for_gpu_networking == computed, s.step


def test_the_counter_would_not_be_zero_on_a_slot_card_design():
    """The claim can fail. Rewire one GPU's NIC into a PCIe slot, the way
    the previous generation is built, and the same computation counts it."""
    regions = [
        *ANATOMY.regions,
    ]
    links = [l for l in ANATOMY.links if l.id not in {"nic-g1", "osfp-g1"}]
    links += [
        BoardLink(id="nic-g1", kind="fabric", a="gpu-g1", b="slot-1"),
        BoardLink(id="osfp-g1", kind="fabric", a="slot-1", b="port-g1"),
    ]
    rewired = ANATOMY.model_copy(update={"regions": regions, "links": links})
    assert slots_on_gpu_fabric_paths(rewired) == 1
    assert fabric_path(rewired, "gpu-g1") == ["gpu-g1", "slot-1", "port-g1"]


def test_every_gpu_reaches_its_own_port_through_its_own_supernic():
    """One road out per GPU, three regions long, all of them baseboard
    parts: GPU, SuperNIC, OSFP cage, paired by id suffix."""
    for g in GPUS:
        path = fabric_path(ANATOMY, f"gpu-{g}")
        assert path == [f"gpu-{g}", f"supernic-{g}", f"port-{g}"]
        assert [BY_ID[r].kind for r in path] == ["gpu", "supernic", "fabricport"]


def test_a_broken_path_is_an_error_not_a_zero():
    orphan = ANATOMY.model_copy(
        update={"links": [l for l in ANATOMY.links if l.id != "osfp-g3"]}
    )
    with pytest.raises(ValueError):
        slots_on_gpu_fabric_paths(orphan)


def test_the_slots_that_went_away_equal_the_ports_that_moved_on_board():
    """Dell's card-slot counts for the two builds differ by eight, the
    number of on-board ports; and the map draws exactly the B300 count."""
    ports = _kind("fabricport")
    assert len(_kind("slot")) == SLOTS_B300
    assert SLOTS_B200 - SLOTS_B300 == len(ports) == len(GPUS)
    # There are not even enough slots left to carry one NIC per GPU.
    assert len(_kind("slot")) < len(_kind("gpu"))


def test_ports_come_up_as_eight_on_the_ports_step_and_not_before():
    trace = simulate()
    at = _first(trace, "ports")
    n_ports = len(_kind("fabricport"))
    for i, s in enumerate(trace):
        assert s.gpu_fabric_ports_up == (0 if i < at else n_ports), s.step
    lit = set(trace[at].active_regions)
    assert {r.id for r in _kind("fabricport")} <= lit
    assert {r.id for r in _kind("supernic")} <= lit
    assert not {r.id for r in _kind("slot")} & lit


def test_no_step_ever_lights_a_pcie_slot_for_the_gpu_fabric():
    """The four card slots are never part of bringing the GPU fabric up."""
    slots = {r.id for r in _kind("slot")}
    for s in simulate():
        assert not slots & set(s.active_regions), s.step


def test_supernics_power_up_with_the_gpus_as_one_board():
    """The cost of integration, as a trace fact: the SuperNICs are lit in
    the same step the GPUs first are, never earlier and never as a separate
    step."""
    trace = simulate()
    gpus = {r.id for r in _kind("gpu")}
    nics = {r.id for r in _kind("supernic")}
    first_gpu = next(i for i, s in enumerate(trace) if gpus & set(s.active_regions))
    first_nic = next(i for i, s in enumerate(trace) if nics & set(s.active_regions))
    assert first_gpu == first_nic == _first(trace, "gpuinit")
    assert gpus | nics <= set(trace[first_gpu].active_regions)


def test_tray_bring_up_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "gpuinit")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_fans_draw_power_before_any_gpu_does():
    """Air before power: the GPU fans are lit, and fan watts are nonzero,
    strictly before the first step on which a GPU region is lit; from that
    step on every fan region is lit on every step."""
    trace = simulate()
    gpus = {r.id for r in _kind("gpu")}
    gpu_fans = {r.id for r in _kind("airflow") if r.id.startswith("gpu-fans")}
    all_fans = {r.id for r in _kind("airflow")}
    assert len(gpu_fans) == 3
    first_gpu = next(i for i, s in enumerate(trace) if gpus & set(s.active_regions))
    first_fans = next(i for i, s in enumerate(trace) if gpu_fans <= set(s.active_regions))
    assert first_fans < first_gpu
    assert trace[first_fans].phase == "airflow"
    assert trace[first_fans].fan_watts > 0 and trace[first_fans].hbm_gb_online == 0
    for s in trace[first_gpu:]:
        assert all_fans <= set(s.active_regions), s.step
        assert s.fan_watts > 0 and s.fan_percent > 0, s.step


def test_fan_power_is_part_of_the_total_and_a_stated_share_at_full_load():
    """Fans are inside the server's draw, never above it, never falling
    during bring-up, and at full load they are at least a tenth of it (the
    twin's illustrative share; the test pins that the lesson is on screen)."""
    trace = simulate()
    fans = [s.fan_watts for s in trace]
    assert fans == sorted(fans)
    for s in trace:
        assert 0 <= s.fan_watts <= s.power_watts, s.step
        assert (s.fan_watts == 0) == (s.fan_percent == 0), s.step
    last = trace[-1]
    assert 0.10 <= last.fan_watts / last.power_watts <= 0.20
    # What is left after the fans still covers the eight GPUs' rated draw.
    assert last.power_watts - last.fan_watts >= len(GPUS) * GPU_WATTS


def test_power_is_monotonic_with_the_jump_at_gpuinit_and_one_bank_covers_it():
    trace = simulate()
    watts = [s.power_watts for s in trace]
    assert watts[0] == 0
    assert watts == sorted(watts), "power draw regressed during bring-up"
    jumps = {b.phase: b.power_watts - a.power_watts for a, b in zip(trace, trace[1:])}
    assert max(jumps, key=lambda p: jumps[p]) == "gpuinit"
    # Half the supplies carry the peak: the redundancy the PSU regions claim.
    assert len(_kind("power")) == 2
    assert max(watts) <= (PSU_COUNT // 2) * PSU_WATTS


def test_hbm_comes_online_at_gpuinit_as_eight_times_270():
    trace = simulate()
    gi = _first(trace, "gpuinit")
    for i, s in enumerate(trace):
        assert s.hbm_gb_online == (0 if i < gi else len(_kind("gpu")) * 270), s.step
    assert trace[-1].hbm_gb_online == 2160


def test_the_nvlink_domain_is_atomic_and_stops_at_eight():
    trace = simulate()
    at = _first(trace, "nvlink")
    for i, s in enumerate(trace):
        assert s.gpus_in_domain == (0 if i < at else 8), s.step
    assert "nvswitch" in trace[at].active_regions
    assert at < _first(trace, "ports")


def test_the_host_boots_before_the_tray():
    trace = simulate()
    assert _first(trace, "post") < _first(trace, "airflow") < _first(trace, "gpuinit")
    gpus = {r.id for r in _kind("gpu")}
    assert not gpus & set(trace[_first(trace, "post")].active_regions)


def test_per_gpu_regions_light_in_lockstep():
    for state in simulate():
        active = set(state.active_regions)
        for rid in active:
            base, _, suffix = rid.rpartition("-")
            if suffix in GPUS:
                for g in GPUS:
                    assert f"{base}-{g}" in active, (
                        f"step {state.step}: {rid} lit without {base}-{g}"
                    )


def test_wire_keys_are_the_ones_the_frontend_reads():
    """camelCase by hand: these keys carry embedded acronyms."""
    data = simulate()[-1].model_dump(by_alias=True)
    for key in (
        "pcieSlotsUsedForGpuNetworking",
        "gpuFabricPortsUp",
        "gpusInDomain",
        "hbmGbOnline",
        "fanWatts",
        "fanPercent",
        "powerWatts",
        "elapsedSeconds",
        "cycleCost",
        "activeRegions",
    ):
        assert key in data, key
