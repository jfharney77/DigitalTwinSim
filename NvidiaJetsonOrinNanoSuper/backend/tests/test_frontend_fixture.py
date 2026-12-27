"""The frontend's map-glyph tests (frontend/test/*.test.ts, DCI-141) run
against a small file saved from this backend: the mode table, the two traces
trimmed to the fields the clock bars and the watt bucket read, and the map's
geometry. This test keeps the saved file equal to what the engine emits today,
so the node tests can never pass on a stale trace.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.decode import decode_report
from app.engine import mode_table
from app.scenarios import TRACES

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "kit.json"
)

# What kitGlyphs.ts reads from a step, plus the three fields the tests use to
# find a step (step, phase) and to light a row (activeRegions).
STATE_FIELDS = (
    "step", "phase", "activeRegions", "powered", "powerMode",
    "modeBudgetWatts", "cpuMaxMhz", "gpuMaxMhz", "memoryMaxMhz",
    "cpuWatts", "gpuWatts", "memoryWatts", "socWatts",
    "moduleWatts", "headroomWatts", "wattsOverModeBudget",
)
# The map's geometry. Descriptions and photos are left out: the map draws
# neither, and they are most of the anatomy's bytes.
REGION_FIELDS = ("id", "kind", "label", "x", "y", "w", "h", "zone")


def _trace(scenario: str) -> list[dict]:
    return [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k in STATE_FIELDS}
        for s in TRACES[scenario]()
    ]


def build() -> dict:
    return {
        "modes": [m.model_dump(by_alias=True) for m in mode_table()],
        "healthy": _trace("healthy"),
        "modelDoesNotFit": _trace("model-does-not-fit"),
        "fanStops": _trace("fan-stops"),
        # What decodeSplit.ts reads (DCI-343): the report without its prose.
        "decode": {
            k: v for k, v in decode_report().model_dump(by_alias=True, mode="json").items()
            if k not in ("title", "caption", "tension", "sources", "fits")
        },
        "anatomy": {
            "id": ANATOMY.id,
            "name": ANATOMY.name,
            "width": ANATOMY.width,
            "height": ANATOMY.height,
            "regions": [
                {k: v for k, v in r.model_dump(by_alias=True).items() if k in REGION_FIELDS}
                for r in ANATOMY.regions
            ],
        },
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_fixture_is_what_the_backend_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/kit.json is stale; see this file's docstring"
    )


def test_the_fixture_stays_small():
    assert FIXTURE.stat().st_size < 26_000


def test_every_step_carries_every_field_the_glyphs_read():
    data = build()
    for name in ("healthy", "modelDoesNotFit", "fanStops"):
        for step in data[name]:
            assert set(step) == set(STATE_FIELDS), (name, step.get("step"))
