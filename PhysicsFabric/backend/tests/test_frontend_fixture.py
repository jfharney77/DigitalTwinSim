"""The frontend's chart tests (frontend/src/bufferCurve.test.ts, DCI-139) run
against the buffer report saved from this engine. This test keeps the saved
file equal to what the engine answers today, so the Vitest tests can never
pass on a stale table.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsFabric/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.bufferreport import buffer_report
from app.models import BufferQuery

FIXTURE = (
    Path(__file__).resolve().parents[2] / "frontend" / "src" / "bufferReport.fixture.json"
)


def build() -> dict:
    return buffer_report(BufferQuery()).model_dump(by_alias=True)


def test_the_saved_buffer_report_is_the_engines():
    built = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(json.dumps(built, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == built, (
        "frontend/src/bufferReport.fixture.json is stale: regenerate it with "
        "REGEN_FIXTURES=1 (see this file's docstring)"
    )
    assert FIXTURE.stat().st_size < 10_000
