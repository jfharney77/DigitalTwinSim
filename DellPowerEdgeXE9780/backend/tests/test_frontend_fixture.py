"""The frontend's glyph tests (frontend/test/nodeGlyphs.test.ts, DCI-156) run
against a trace and a map saved from this backend. This test keeps the saved
file equal to what the engine and the anatomy say today, so the node tests can
never pass on a stale trace. The file holds only what the drawing reads:
region boxes, links, and each step's numbers and active regions (no prose).

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import PSU_COUNT, PSU_WATTS, simulate

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "trace.json"
)

_STEP_FIELDS = (
    "step", "phase", "activeRegions", "powerWatts", "fanWatts", "fanPercent",
    "gpuFabricPortsUp", "pcieSlotsUsedForGpuNetworking",
)


def build() -> dict:
    trace = [s.model_dump(by_alias=True) for s in simulate()]
    return {
        # One bank of six supplies, in watts: the bar's full scale.
        "bankWatts": PSU_WATTS * PSU_COUNT // 2,
        "regions": [
            {"id": r.id, "kind": r.kind, "x": r.x, "y": r.y, "w": r.w, "h": r.h}
            for r in ANATOMY.regions
        ],
        "links": [{"kind": l.kind, "a": l.a, "b": l.b} for l in ANATOMY.links],
        "trace": [{k: s[k] for k in _STEP_FIELDS} for s in trace],
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_fixture_is_what_the_backend_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/trace.json is stale; see this file's docstring"
    )


def test_the_bank_the_bar_is_scaled_to_is_the_one_the_narration_names():
    """The bar draws the last step's sentence: the peak stays under 19.2 kW,
    one bank of six 3,200 W supplies."""
    data = build()
    assert data["bankWatts"] == 19_200
    last = simulate()[-1]
    assert "19.2 kW" in last.description
    assert "six 3,200 W supplies" in last.description
    assert max(s["powerWatts"] for s in data["trace"]) == 13_000 < data["bankWatts"]
