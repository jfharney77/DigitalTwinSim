"""DCI-261: the who-acted strip's frontend tests run against these clocks.

The lanes are derived from ``phase`` in the frontend, so the fixture its unit
tests read has to stay equal to what the engine serves.
"""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

FIXTURE = Path(__file__).parents[2] / "frontend/test/traces.json"


def test_the_strip_fixture_matches_every_served_trace():
    client = TestClient(app)
    served = {
        s["id"]: [
            {"phase": t["phase"], "elapsedSeconds": t["elapsedSeconds"]}
            for t in client.get(
                "/api/onboard", params={"scenario": s["id"]}
            ).json()["trace"]
        ]
        for s in client.get("/api/scenarios").json()
    }
    assert json.loads(FIXTURE.read_text()) == served
