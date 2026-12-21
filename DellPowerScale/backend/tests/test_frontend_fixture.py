"""Keeps the answer the frontend's ``overhead`` tests read equal to the
backend's (DCI-394).

Rewrite it with ``WRITE_FIXTURES=1 pytest DellPowerScale``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "overhead.json"


def test_the_overhead_fixture_is_what_the_backend_serves():
    want = TestClient(app).get("/api/overhead").json()
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
