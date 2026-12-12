"""DCI-226: the clock the page draws the file strip from is the engine's own."""

from __future__ import annotations

import json
import pathlib

from fastapi.testclient import TestClient

from app import engine
from app.main import app, incident_response

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "src" / "fixtures" / "incident.json"


def test_timing_is_the_engines_constants():
    timing = TestClient(app).get("/api/incident").json()["timing"]
    assert timing == {
        "t": engine.T,
        "firstEncrypted": engine.T_FIRST_ENCRYPTED,
        "encryptFilesPerSecond": engine.ENCRYPT_FILES_PER_SECOND,
        "scheduledSnapshotAgeHours": engine.SCHEDULED_SNAPSHOT_AGE_HOURS,
    }


def test_the_frontend_fixture_is_what_the_backend_serves():
    served = incident_response().model_dump(by_alias=True, mode="json")
    stored = json.loads(FIXTURE.read_text())
    assert stored == {"trace": served["trace"], "timing": served["timing"]}, (
        "frontend/src/fixtures/incident.json is stale"
    )
