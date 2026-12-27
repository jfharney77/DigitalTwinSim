"""The frontend's glyph tests (frontend/test/nodeGlyphs.test.ts, DCI-316) run
against trace steps and anatomy geometry saved from this backend. This test
keeps the saved file equal to what the engine, the failure scenario and the
anatomy emit today, so the node tests can never pass on a stale trace. It
reads the engine and changes nothing in it.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q -p no:cacheprovider \\
        tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import CORES, MEMS, simulate
from app.scenarios import simulate_memory_fault

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "watts.json"
)

# Only what the glyph helper and the snapshot read.
STATE_FIELDS = (
    "step", "phase", "activeRegions",
    "coresWatts", "memoryWatts", "restWatts", "nodeWatts",
    "memoryBandwidthGbps", "nodesWithinBudget", "coresWithinBudget",
    "cfMemoryWatts", "cfNodeWatts", "cfNodesWithinBudget",
    "cfCoresWithinBudget", "nodesRacked", "nodesOnline", "rackWatts",
    "budgetWatts",
)
REGION_FIELDS = ("id", "kind", "label", "x", "y", "w", "h", "onModule")


def _steps(trace) -> list[dict]:
    return [
        {k: s.model_dump(by_alias=True)[k] for k in STATE_FIELDS} for s in trace
    ]


def build() -> dict:
    anatomy = ANATOMY.model_dump(by_alias=True)
    return {
        "anatomy": {
            "name": anatomy["name"],
            "width": anatomy["width"],
            "height": anatomy["height"],
            "regions": [
                {k: r[k] for k in REGION_FIELDS} for r in anatomy["regions"]
            ],
        },
        "banks": list(MEMS),
        "coresPerNode": CORES,
        "trace": _steps(simulate()),
        "memoryFault": _steps(simulate_memory_fault()),
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_watts_fixture_is_what_the_backend_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/watts.json is stale; see this file's docstring"
    )


def test_the_fixture_steps_the_node_tests_name_are_the_phases_they_expect():
    trace = build()["trace"]
    assert [trace[i]["phase"] for i in (2, 3, 4, 7, 8)] == [
        "standby", "poweron", "load", "fault", "swap",
    ]


def test_the_banks_the_fixture_names_are_the_on_module_memory_regions():
    data = build()
    on_module = [
        r["id"] for r in data["anatomy"]["regions"]
        if r["kind"] == "memory" and r["onModule"]
    ]
    assert sorted(on_module) == sorted(data["banks"])
