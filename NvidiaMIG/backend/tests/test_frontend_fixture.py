"""The frontend's slice-cell tests (frontend/test/sliceCells.test.ts, DCI-131)
run against states saved from this engine. This test keeps the saved file
equal to what the engine emits today, so the node tests can never pass on a
stale trace. The file is trimmed to what those tests read: the work figures
of every step of both fixed traces, and the four SM blocks from the map.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        NvidiaMIG/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import GPU_UNITS, SIZES, UNITS_PER_SLICE, simulate
from app.scenarios import simulate_shared_power_cap, simulate_uncontained_error

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "states.json"
)

FIELDS = (
    "phase",
    "instance_phases",
    "demand_units",
    "delivered_units",
    "cf_delivered_units",
    "idle_capacity_stranded_percent",
)


#: Only the shared-power-cap steps have these.
POWER_FIELDS = ("clock_factor", "lost_units")


def _trim(trace, fields=FIELDS) -> list[dict]:
    return [
        {k: v for k, v in s.model_dump(by_alias=True, include=set(fields)).items()}
        for s in trace
    ]


def build() -> dict:
    lanes = {}
    for r in ANATOMY.regions:
        if r.id[-3:-1] == "-i":
            lanes[r.id[-1]] = max(lanes.get(r.id[-1], 0.0), r.x + r.w)
    return {
        "unitsPerSlice": UNITS_PER_SLICE,
        "gpuUnits": GPU_UNITS,
        "sizes": SIZES,
        "smBlocks": [
            {"id": r.id, "x": r.x, "y": r.y, "w": r.w, "h": r.h, "smSlices": r.sm_slices}
            for r in ANATOMY.regions
            if r.id.startswith("sm-i")
        ],
        "bandRight": [lanes[k] for k in sorted(lanes)],
        "default": _trim(simulate()),
        "uncontained": _trim(simulate_uncontained_error()),
        "power": _trim(simulate_shared_power_cap(), FIELDS + POWER_FIELDS),
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_states_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/states.json is stale; see this file's docstring"
    )


def test_the_fixture_is_small():
    assert FIXTURE.stat().st_size < 100_000


def test_the_saturate_step_carries_the_numbers_the_map_draws():
    """300 queued behind instance 2, 210 idle next door, 30% of 700."""
    s = next(x for x in build()["default"] if x["phase"] == "saturate")
    queued = [d - g for d, g in zip(s["demandUnits"], s["deliveredUnits"])]
    idle = [size - g for size, g in zip(SIZES, s["deliveredUnits"])]
    assert queued == [0, 300, 0, 0]
    assert idle == [78, 0, 60, 72] and sum(idle) == 210
    assert s["idleCapacityStrandedPercent"] == 100 * 210 / GPU_UNITS == 30.0
    assert s["cfDeliveredUnits"] == [96, 480, 96, 28]
