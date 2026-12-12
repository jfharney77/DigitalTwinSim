"""The frontend's ghost-layout tests (frontend/test/ghostLayout.test.ts,
DCI-111) run against the anatomy and the two traces saved from this engine.
This test keeps the saved file equal to what the engine emits today, so the
node tests can never pass on a stale trace.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import simulate
from app.scenarios import simulate_module_not_seated

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "ghosts.json"
)

#: What the drawing reads from a step, and nothing else (no prose).
STEP_KEYS = [
    "step", "phase", "matedConnections", "cfInternalCables", "cfInternalHoses",
    "cfGhosts", "cfGhostsDisturbed", "unverifiedMates", "matesDisturbed",
    "cfCablesDisturbed", "cfHosesDisturbed",
]


def _steps(trace) -> list[dict]:
    rows = [s.model_dump(by_alias=True) for s in trace]
    return [{k: row[k] for k in STEP_KEYS} for row in rows]


def build() -> dict:
    anatomy = ANATOMY.model_dump(by_alias=True)
    return {
        "anatomy": {
            "width": anatomy["width"],
            "height": anatomy["height"],
            "regions": [
                {k: r[k] for k in ("id", "label", "x", "y", "w", "h", "inTray")}
                for r in anatomy["regions"]
            ],
            "connections": [
                {k: c[k] for k in ("id", "source", "target", "scope", "carrier")}
                for c in anatomy["connections"]
            ],
        },
        "assemble": _steps(simulate()),
        "moduleNotSeated": _steps(simulate_module_not_seated()),
    }


def _text(data: dict) -> str:
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def test_the_frontend_fixture_is_what_the_engine_emits():
    want = _text(build())
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(want)
    assert FIXTURE.exists(), "run with REGEN_FIXTURES=1 to write the fixture"
    assert FIXTURE.read_text() == want, (
        "frontend/test/fixtures/ghosts.json is stale; regenerate it with "
        "REGEN_FIXTURES=1 and rerun `npm test` in frontend/"
    )


def test_the_wire_keys_are_the_ones_the_frontend_types_name():
    """The camelCase keys, checked by hand once and pinned here."""
    step = simulate()[-1].model_dump(by_alias=True)
    for key in ("cfGhosts", "cfGhostsDisturbed", "unverifiedMates"):
        assert key in step
    assert step["cfGhosts"][0].keys() == {"connection", "kind", "count"}
