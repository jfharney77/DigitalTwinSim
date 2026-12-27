"""The frontend's hot-spare tests (frontend/test/hotSpare.test.ts, DCI-065)
run against figures saved from this engine. This test keeps the saved file
equal to what the engine emits today, so the node tests cannot pass on stale
numbers.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        DellPowerEdgeR760Thermal/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.constants import PSU_EFFICIENCY_CURVE, value as C
from app.engine import hot_spare_break_even_w, pair_wall_power, simulate
from app.models import PSU_CAPACITIES, Scenario, SimEvent
from app.presets import BALANCED, DATABASE, GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "hot-spare.json"
)

# Asleep rising, the wake tick, awake falling inside the band, asleep again.
TICKS = (100, 299, 300, 659, 660)
FIELDS = (
    "t", "poweredOn", "dcPowerW", "acPowerW", "psuEfficiency", "psuLoadPct",
    "alivePsus", "spareAwake", "psuLoadsPct", "psuStatus",
)


def _frames(scenario: Scenario, ticks) -> dict:
    trace, _, _ = simulate(scenario)
    out = {}
    for t in ticks:
        d = trace[t].model_dump(by_alias=True)
        out[str(t)] = {k: d[k] for k in FIELDS if k in d}
    return out


def build() -> dict:
    guided = {g.id: g.scenario for g in GUIDED_SCENARIOS}
    spare = guided["hot-spare"]
    killed = Scenario(config=spare.config, workload=spare.workload, duration_s=120,
                      events=[SimEvent(at_s=60, action="kill-psu")])
    shared = Scenario(config=BALANCED, workload=DATABASE, duration_s=120,
                      events=[SimEvent(at_s=60, action="kill-psu")])
    return {
        "curve": [list(p) for p in PSU_EFFICIENCY_CURVE],
        "wakeFraction": C("psu_hot_spare_wake_fraction"),
        "sleepFraction": C("psu_hot_spare_sleep_fraction"),
        "config": spare.config.model_dump(by_alias=True),
        "sharedConfig": BALANCED.model_dump(by_alias=True),
        "frames": _frames(spare, TICKS),
        "killed": _frames(killed, (59, 60)),
        "shared": _frames(shared, (59, 60)),
        "table": [
            {"dcW": dc,
             "sharedW": round(pair_wall_power(dc, 1400, asleep=False), 3),
             "spareW": round(pair_wall_power(dc, 1400, asleep=True), 3)}
            for dc in (150, 250, 400, 560, 700, 900)
        ],
        "breakEven": [
            {"capW": cap, "sleepW": w, "dcW": hot_spare_break_even_w(cap, w)}
            for cap in PSU_CAPACITIES for w in (0, 1, 3, 5, 10, 20)
        ],
    }


def test_frontend_fixture_matches_the_engine():
    built = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(built, indent=1, sort_keys=True) + "\n")
    assert FIXTURE.exists(), "run with REGEN_FIXTURES=1 to write the fixture"
    assert json.loads(FIXTURE.read_text()) == json.loads(json.dumps(built))
    assert FIXTURE.stat().st_size < 100_000
