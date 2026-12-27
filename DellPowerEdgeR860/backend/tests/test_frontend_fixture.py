"""The frontend's drawing tests (``frontend/test/feedBars.test.ts``) read a
saved copy of the served answer; this keeps that copy equal to the engine's.

Regenerate with ``WRITE_FIXTURE=1 pytest tests/test_frontend_fixture.py``."""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "feed.json"


def current() -> dict:
    body = TestClient(app).get("/api/feed").json()
    body.pop("viz")
    for s in body["trace"]:
        s.pop("description")
    return body


def test_the_fixture_is_the_served_answer():
    if os.environ.get("WRITE_FIXTURE"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(current(), indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == current()
