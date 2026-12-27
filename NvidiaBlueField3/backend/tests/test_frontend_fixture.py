"""The frontend's drawing tests (DCI-201, frontend/src/*.test.ts) run against
data saved from this backend. This test keeps the saved files equal to what the
backend emits today, so the Vitest cases can never pass on stale figures.

Regenerate after a deliberate change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        NvidiaBlueField3/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.datapath import response as datapath_response
from app.engine import DPU_ARM_CORES, simulate
from app.scenarios import simulate_left_in_dpu_mode

FIXTURES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures"


def build() -> dict:
    # camelCase as on the wire, at the standard reading level.
    return {
        "anatomy.json": ANATOMY.model_dump(by_alias=True),
        "trace.json": [s.model_dump(by_alias=True) for s in simulate()],
        "leftInDpuMode.json": [s.model_dump(by_alias=True) for s in simulate_left_in_dpu_mode()],
        "arm.json": {"dpuArmCores": DPU_ARM_CORES},
        "dataPath.json": datapath_response().model_dump(by_alias=True),
    }


def _text(data: object) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def test_the_saved_fixtures_are_what_the_backend_emits():
    for name, data in build().items():
        path = FIXTURES / name
        if os.environ.get("REGEN_FIXTURES"):
            FIXTURES.mkdir(parents=True, exist_ok=True)
            path.write_text(_text(data), encoding="utf-8")
        assert path.read_text(encoding="utf-8") == _text(data), (
            f"frontend/src/fixtures/{name} is stale; see this file's docstring"
        )
