"""The frontend's gate-layout tests (frontend/test/rackGlyphs.test.ts, DCI-146)
run against trace steps and anatomy geometry saved from this backend. This
test keeps the saved file equal to what the engine and the anatomy emit today,
so the node tests can never pass on a stale trace. It reads the engine and
changes nothing in it.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q -p no:cacheprovider \\
        tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import simulate

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "gate.json"
)

# Only what the layout helper reads, so the file stays a few kilobytes.
STATE_FIELDS = (
    "step", "phase", "branchesVerified", "gpusPowered", "gpusInDomain",
    "failedRegions",
)
REGION_FIELDS = ("id", "kind", "x", "y", "w", "h")


def _steps(scenario: str) -> list[dict]:
    return [
        {k: s.model_dump(by_alias=True)[k] for k in STATE_FIELDS}
        for s in simulate(scenario)
    ]


def build() -> dict:
    anatomy = ANATOMY.model_dump(by_alias=True)
    return {
        "anatomy": {
            "width": anatomy["width"],
            "height": anatomy["height"],
            "regions": [
                {k: r[k] for k in REGION_FIELDS} for r in anatomy["regions"]
            ],
        },
        "nominal": _steps("nominal"),
        "coolantFault": _steps("coolant-fault"),
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_gate_fixture_is_what_the_backend_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/gate.json is stale; see this file's docstring"
    )


def test_the_fixture_steps_the_node_tests_name_are_the_phases_they_expect():
    data = build()
    assert data["nominal"][3]["phase"] == "trayboot"
    assert data["nominal"][6]["phase"] == "fused"
    assert data["coolantFault"][3]["phase"] == "flowfault"
    assert data["coolantFault"][12]["phase"] == "leak"
    assert data["coolantFault"][12]["gpusPowered"] == 68
    assert data["coolantFault"][12]["gpusInDomain"] == 0
