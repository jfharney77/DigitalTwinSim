"""The fixture the frontend's unit tests read is what the engine serves.

``frontend/test/fixtures/builds.json`` holds ``GET /api/builds`` and each
scenario's build and clock. ``npm test`` checks the page's lookup and its
formatting against it; this test keeps it current. To rewrite it after an
intended change: ``UPDATE_FIXTURE=1 pytest tests/test_frontend_fixture.py``.
"""

from __future__ import annotations

import json
import os
import pathlib

from fastapi.testclient import TestClient

from app.engine import BUILDS
from app.main import app as api

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "builds.json"


def _build() -> dict:
    client = TestClient(api)
    scenarios = {}
    for scenario in BUILDS:
        body = client.get(f"/api/backup?scenario={scenario}").json()
        scenarios[scenario] = {
            "build": body["build"],
            "clock": body["clock"],
            "steps": [{"phase": s["phase"], "elapsedHours": s["elapsedHours"], "label": s["label"]} for s in body["trace"]],
        }
    return {"builds": client.get("/api/builds").json(), "scenarios": scenarios}


def test_the_frontend_fixture_is_what_the_engine_serves():
    want = _build()
    if os.environ.get("UPDATE_FIXTURE"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert FIXTURE.exists(), "run with UPDATE_FIXTURE=1 to write the fixture"
    assert json.loads(FIXTURE.read_text()) == want
