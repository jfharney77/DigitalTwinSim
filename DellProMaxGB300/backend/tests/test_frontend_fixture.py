"""Keeps the answer the load panel's tests read equal to the backend (DCI-279).

The frontend's `npm test` (frontend/test/loadPick.test.ts) reads
frontend/test/fixtures/load.json. Rewrite it with
``WRITE_FIXTURES=1 pytest DellProMaxGB300``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import simulate
from app.load import load_response

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "load.json"


def test_the_load_fixture_is_what_the_backend_serves():
    want = load_response(simulate()).model_dump(by_alias=True)
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1, ensure_ascii=False) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
