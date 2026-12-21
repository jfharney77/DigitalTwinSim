"""The fixture the frontend's unit tests read is what the engine serves.

``frontend/test/fixtures/licence.json`` holds, for each scenario, the lines,
the crossovers and each step's licence, winner and cost. ``npm test`` checks
the chart's arithmetic against it; this test keeps it current. To rewrite it
after an intended change: ``UPDATE_FIXTURE=1 pytest tests/test_frontend_fixture.py``.
"""

from __future__ import annotations

import json
import os
import pathlib

from fastapi.testclient import TestClient

from app.engine import TRACES
from app.main import app as api

FIXTURE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "licence.json"


def _build() -> dict:
    client = TestClient(api)
    out = {}
    for scenario in TRACES:
        body = client.get(f"/api/licence?scenario={scenario}").json()
        out[scenario] = {
            "workUnit": body["basis"]["workUnit"],
            "lines": body["lines"],
            "crossovers": body["crossovers"],
            "steps": [
                {"licence": s["licencePerCoreYear"], "best": s["best"], "bestCostPerWork": s["bestCostPerWork"]}
                for s in body["trace"]
            ],
        }
    return out


def test_the_frontend_fixture_is_what_the_engine_serves():
    want = _build()
    if os.environ.get("UPDATE_FIXTURE"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert FIXTURE.exists(), "run with UPDATE_FIXTURE=1 to write the fixture"
    assert json.loads(FIXTURE.read_text()) == want
