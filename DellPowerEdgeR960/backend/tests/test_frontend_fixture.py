"""The frontend's drawing tests (``frontend/test/accessGlyphs.test.ts``) read
a saved copy of the trace; this keeps that copy equal to the engine's.

Regenerate with ``WRITE_FIXTURE=1 pytest tests/test_frontend_fixture.py``."""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import arithmetic, simulate

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "placement.json"


def current() -> dict:
    return {
        "arithmetic": arithmetic().model_dump(by_alias=True),
        "trace": [
            {k: v for k, v in s.model_dump(by_alias=True).items() if k != "description"}
            for s in simulate()
        ],
    }


def test_the_fixture_is_the_engines_trace():
    if os.environ.get("WRITE_FIXTURE"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(current(), indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == current()
