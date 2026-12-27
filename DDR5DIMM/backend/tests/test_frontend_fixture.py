"""The fixture the frontend's unit tests read is what the engine serves.
After an intended change: ``UPDATE_FIXTURE=1 pytest tests/test_frontend_fixture.py``."""

from __future__ import annotations

import json
import os
import pathlib

from fastapi.testclient import TestClient

from app.main import app as api

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "verdict.json"
BODY = {"mts": 5600, "lines": 1024, "shareOnA": 75}


def test_the_frontend_fixture_is_what_the_engine_serves():
    want = TestClient(api).post("/api/module", json=BODY).json()
    if os.environ.get("UPDATE_FIXTURE"):
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
