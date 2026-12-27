"""Full-trace invariants for the PowerEdge R770AP memory engine."""

from __future__ import annotations

import pathlib
import re

import app.engine
import app.memory
from app.anatomy import ANATOMY
from app.engine import CORE_STEPS, R770_GBPS_PER_CORE, simulate, slot_id, slots_for
from app.memory import (
    CHANNELS_PER_SOCKET,
    ETA,
    MAX_CAPACITY_GB,
    RDIMM_MTS,
    SLOTS_TOTAL,
    peak_gbps,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "populate", "train", "stream", "scale", "mrdimm-ghost"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
REPO = pathlib.Path(__file__).resolve().parents[3]


def _first(phase: str):
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(app.engine)
    assert_engine_is_pure(app.memory)


def test_full_population_is_24_channels_at_one_dimm_each_and_3_tb():
    for s in simulate():
        assert s.dimms_per_channel in (0, 1)
        assert s.slots_filled + s.slots_empty == s.slots_total == SLOTS_TOTAL
        assert s.channels_populated == s.dimms_installed == s.slots_filled
    full = [s for s in simulate() if s.dimms_installed == SLOTS_TOTAL]
    assert full
    for s in full:
        assert s.channels_populated == 24 and s.dimms_per_channel == 1
        assert s.capacity_gb == MAX_CAPACITY_GB == 3072


def test_the_trained_step_carries_the_specs_numbers():
    s = _first("train")
    assert s.peak_gbps_per_socket == 614.4
    assert s.peak_gbps_system == 1228.8
    assert s.gbps_per_core == 4.8
    assert s.r770_gbps_per_core == R770_GBPS_PER_CORE == 4.76
    assert s.gbps_per_core_vs_r770 == 1.008


def test_the_mrdimm_step_is_a_counterfactual_and_changes_no_build_counter():
    ghost = _first("mrdimm-ghost")
    before = simulate()[ghost.step - 1]
    assert ghost.counterfactual
    assert ghost.mrdimm_peak_gbps_per_socket == 844.8 and ghost.mrdimm_gbps_per_core == 6.6
    assert ghost.bus_mts == RDIMM_MTS
    for field in ("peak_gbps_per_socket", "gbps_per_core", "capacity_gb", "delivered_gbps"):
        assert getattr(ghost, field) == getattr(before, field), field
    assert "Intel" in ghost.description and "Dell" in ghost.description
    for s in simulate():
        if s.phase != "mrdimm-ghost":
            assert not s.counterfactual and s.mrdimm_peak_gbps_per_socket == 0


def test_delivered_never_exceeds_the_sustained_ceiling_and_is_flat_past_the_knee():
    run = [s for s in simulate() if s.phase in ("stream", "scale")]
    assert [s.cores_active for s in run] == [1, *CORE_STEPS]
    prev = 0.0
    for s in run:
        assert s.delivered_gbps <= ETA * s.peak_gbps_per_socket + 1e-9
        assert s.delivered_gbps >= prev
        if s.cores_active > s.knee_cores:
            assert s.delivered_gbps == s.sustained_ceiling_gbps
        prev = s.delivered_gbps
    last = run[-1]
    forty_eight = next(s for s in run if s.cores_active == 48)
    assert last.delivered_gbps == forty_eight.delivered_gbps


def test_the_ceiling_a_socket_grows_with_every_channel_filled():
    fill = [s for s in simulate() if s.phase == "populate"]
    assert [s.channels_populated_per_socket for s in fill] == [4, 8, 12]
    for s in fill:
        assert s.peak_gbps_per_socket == peak_gbps(s.channels_populated_per_socket, RDIMM_MTS)
    assert fill[1].peak_gbps_per_socket == 409.6  # the R770's eight channels


def test_lit_slots_are_the_slots_holding_a_dimm():
    for s in simulate():
        lit = {r for r in s.active_regions if r.startswith("slot-")}
        assert lit <= set(s.slots)


def test_the_trained_step_holds_the_longest_dwell():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "train"


def test_slot_ids_are_two_sockets_of_twelve():
    assert len(slots_for(CHANNELS_PER_SOCKET)) == 24
    assert slot_id(1, 1) == "slot-a1" and slot_id(2, 12) == "slot-b12"


def test_prose_quotes_the_steps_own_numbers():
    for s in simulate():
        for gbps in re.findall(r"(\d+\.\d+) GB/s", s.description):
            assert float(gbps) in {
                s.peak_gbps_per_socket, s.delivered_gbps, s.sustained_ceiling_gbps,
                s.gbps_per_core, s.r770_gbps_per_core, s.mrdimm_peak_gbps_per_socket,
                s.mrdimm_gbps_per_core, 409.6, peak_gbps(1, RDIMM_MTS),
                round(s.channels_populated_per_socket * RDIMM_MTS * 8 / 1000 / 128, 2),
            }, (s.step, gbps)


def test_the_r770_figures_match_the_r770_twin():
    text = (REPO / "DellPowerEdgeR770" / "backend" / "app" / "engine.py").read_text()
    assert "16 channels, 32 slots, up to" in " ".join(text.split())
    readme = (REPO / "DellPowerEdgeR770" / "README.md").read_text()
    assert "up to 86 P-cores" in " ".join(readme.split())
