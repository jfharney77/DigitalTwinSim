"""The frontend's seat-glyph tests (frontend/test/seatGlyphs.test.ts, DCI-096)
run against frames saved from this engine. This test keeps the saved file
equal to what the engine emits today, so the node tests can never pass on a
stale trace.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsCompute/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import MAPS
from app.engine import simulate
from app.models import Scenario, SimEvent, SystemConfig
from app.presets import GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "positional.json"
)

# First throttle, second throttle, transition, settled (DCI-096 step 3).
SECONDS = (18, 26, 60, 300)


def build() -> dict:
    guided = {g.id: g.scenario for g in GUIDED_SCENARIOS}
    positional = guided["positional"]
    trace, _, _ = simulate(positional)
    idle, _, _ = simulate(positional.model_copy(update={"duration_s": 30, "workload": Scenario().workload}))
    dark, _, _ = simulate(positional.model_copy(update={
        "duration_s": 30,
        "events": [SimEvent(at_s=5, action="kill-psu", index=i) for i in range(4)],
    }))
    four, _, _ = simulate(positional.model_copy(update={
        "duration_s": 120,
        "config": positional.config.model_copy(update={"pcie_gpus": 4}),
    }))
    hgx, _, _ = simulate(Scenario(config=SystemConfig(product="xe9680"), duration_s=60))
    rack, _, _ = simulate(guided["populate"].model_copy(update={"duration_s": 60}))
    dump = lambda s: s.model_dump(by_alias=True)  # noqa: E731
    return {
        "maps": {k: m.model_dump(by_alias=True) for k, m in MAPS.items()},
        "frames": {str(t): dump(trace[t]) for t in SECONDS},
        "idleFrame": dump(idle[30]),
        "darkFrame": dump(dark[30]),
        "fourGpuFrame": dump(four[120]),
        "xe9680Frame": dump(hgx[60]),
        "xe9712Frame": dump(rack[60]),
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_frames_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/positional.json is stale; see this file's docstring"
    )


def test_the_extra_frames_are_the_cases_they_are_named_for():
    data = build()
    assert data["darkFrame"]["poweredOn"] is False
    assert data["idleFrame"]["poweredOn"] is True
    assert len(data["fourGpuFrame"]["seatInletC"]) == 4
    assert len(data["xe9680Frame"]["seatInletC"]) == 1
    assert len(data["xe9712Frame"]["seatInletC"]) == 18
