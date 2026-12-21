"""The frontend's glyph tests (frontend/test/controllerGlyphs.test.ts, DCI-116)
run against the trace and the energy budget saved from this engine. This test
keeps the saved file equal to what the engine emits today, so the node tests
can never pass on a stale trace.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        DellPERC13/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import energy_budget, simulate

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "write.json"
)


def build() -> dict:
    # The `trace` and `energy` members of GET /api/write, camelCase as on the
    # wire, at the standard reading level (no number depends on the level).
    return {
        "trace": [s.model_dump(by_alias=True) for s in simulate()],
        "energy": energy_budget().model_dump(by_alias=True),
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_trace_is_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/write.json is stale; see this file's docstring"
    )


def test_the_fixture_holds_the_frames_the_drawing_is_tested_on():
    # The README's step table, which the node tests quote by step number.
    trace = build()["trace"]
    energy = build()["energy"]
    assert (trace[2]["phase"], trace[2]["packArmed"]) == ("charge", False)
    assert energy["saveJoules"] < trace[2]["packJoules"] < energy["armThresholdJoules"]
    assert [trace[i]["phase"] for i in (7, 8, 9, 10)] == ["cut", "save", "save", "dark"]
    assert [trace[i]["savePercent"] for i in (8, 9)] == [50.0, 100.0]
    for s in trace:
        assert s["writesAcknowledged"] == (
            s["writesOnDrives"] + s["writesInCache"] + s["writesInFlash"]
            + s["acknowledgedWritesLost"]
        )


# --- GET /api/pack-life, for frontend/test/packLife.test.ts (DCI-363) -----

PACK_FIXTURE = FIXTURE.parent / "pack-life.json"


def test_the_saved_pack_life_is_what_the_backend_serves():
    from app.pack import PACK_LIFE

    data = PACK_LIFE.model_dump(by_alias=True)
    if os.environ.get("REGEN_FIXTURES"):
        PACK_FIXTURE.write_text(_text(data), encoding="utf-8")
    assert PACK_FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/pack-life.json is stale; see this file's docstring"
    )
