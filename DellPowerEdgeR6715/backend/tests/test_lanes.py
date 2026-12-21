"""DCI-366: the twelve memory channels as lanes, and the sweep time.

A lane is one channel's share of the bandwidth ceiling (MT/s x 8 bytes), and
the sweep is capacity over the ceiling. Both are arithmetic on figures the
trace already carries. These tests pin them, check the channel map the
anatomy now serves, and keep the fixture the frontend's helper tests read
equal to the engine.

Rewrite the fixture with ``WRITE_FIXTURES=1 pytest DellPowerEdgeR6715``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    BYTES_PER_TRANSFER,
    CHANNEL_SLOTS,
    CHANNELS,
    ONE_DPC_MTS,
    lane_gbps,
    simulate,
    slot_id,
    sweep_seconds,
)

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "lanes.json"
TRACE = simulate()
BY_STEP = {s.step: s for s in TRACE}


def _lanes(s):
    return [lane_gbps(n, s.bus_mts) for n in s.channel_dimms]


def test_the_anatomy_serves_dells_channel_map():
    assert [c.channel for c in ANATOMY.channels] == list(CHANNELS)
    for c in ANATOMY.channels:
        assert c.slot_ids == [slot_id(s) for s in CHANNEL_SLOTS[c.channel]]
    ids = {r.id for r in ANATOMY.regions}
    assert {i for c in ANATOMY.channels for i in c.slot_ids} == {i for i in ids if i.startswith("slot-")}
    assert ANATOMY.processor_region_id in ids


def test_a_lane_is_the_bus_speed_times_eight_bytes_and_nothing_when_empty():
    for s in TRACE:
        for n, lane in zip(s.channel_dimms, _lanes(s)):
            assert lane == (s.bus_mts * BYTES_PER_TRANSFER / 1000 if n else 0.0), s.step


def test_the_lanes_add_up_to_the_ceiling_on_every_step():
    for s in TRACE:
        assert sum(_lanes(s)) == pytest.approx(s.bandwidth_gbps, abs=1e-9), s.step


def test_the_thirteenth_dimm_narrows_all_twelve_lanes_and_sits_on_one():
    before, after = BY_STEP[7], BY_STEP[8]
    assert _lanes(before) == [41.6] * 12
    assert _lanes(after) == [32.0] * 12
    assert [n for n in after.channel_dimms if n == 2] == [2]
    # One module: 64 GB more, 115.2 GB/s less.
    assert after.capacity_gb - before.capacity_gb == 64
    assert before.bandwidth_gbps - after.bandwidth_gbps == pytest.approx(115.2)
    assert round(100 * 64 / before.capacity_gb, 1) == 8.3
    assert round(100 * 115.2 / before.bandwidth_gbps, 1) == 23.1


def test_sixteen_dimms_leave_four_lanes_empty():
    lanes = _lanes(BY_STEP[9])
    assert lanes.count(32.0) == 8 and lanes.count(0.0) == 4


def test_sweep_times():
    sweeps = {s.step: sweep_seconds(s.capacity_gb, s.bandwidth_gbps) for s in TRACE}
    assert sweeps[0] is None
    rounded = {k: round(v, 2) for k, v in sweeps.items() if v is not None}
    assert rounded == {
        1: 1.54, 2: 1.54, 3: 1.54, 4: 1.54, 5: 1.54, 6: 1.54, 7: 1.54,
        8: 2.17, 9: 4.0, 10: 4.0, 11: 4.0, 12: 3.08,
    }


def test_the_sweep_is_the_module_over_one_lane_when_the_build_is_balanced():
    """Why every two-per-channel build takes the same 4.0 s, whatever its
    size: capacity and ceiling both count channels, so the count cancels."""
    for s in TRACE:
        if not s.dimms_installed or not s.balanced:
            continue
        per_channel = max(s.channel_dimms)
        want = per_channel * s.dimm_gb / (s.bus_mts * BYTES_PER_TRANSFER / 1000)
        assert sweep_seconds(s.capacity_gb, s.bandwidth_gbps) == pytest.approx(want), s.step
    assert 64 / (ONE_DPC_MTS * 8 / 1000) == pytest.approx(1.538, abs=1e-3)
    assert 2 * 64 / (4000 * 8 / 1000) == 4.0
    assert 128 / (ONE_DPC_MTS * 8 / 1000) == pytest.approx(3.077, abs=1e-3)


def test_the_lane_fixture_is_the_engines_trace_and_map():
    fields = {"step", "phase", "dimms_installed", "dimm_gb", "channel_dimms", "bus_mts",
              "capacity_gb", "bandwidth_gbps"}
    slot_or_cpu = {i for c in ANATOMY.channels for i in c.slot_ids} | {ANATOMY.processor_region_id}
    want = {
        "trace": [
            {**s.model_dump(by_alias=True, include=fields),
             "laneGbps": _lanes(s),
             "sweepSeconds": sweep_seconds(s.capacity_gb, s.bandwidth_gbps)}
            for s in TRACE
        ],
        "channels": [c.model_dump(by_alias=True) for c in ANATOMY.channels],
        "processorRegionId": ANATOMY.processor_region_id,
        "regions": [r.model_dump(by_alias=True, include={"id", "x", "y", "w", "h"})
                    for r in ANATOMY.regions if r.id in slot_or_cpu],
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
