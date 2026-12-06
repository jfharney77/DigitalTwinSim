"""The namespace trace as it stood before the per-node fill gauges (DCI-007).

The gauges are additive: ``node_used_tb`` and ``node_capacity_tb`` are new
optional fields and nothing else moves. Each digest below was taken from the
engine and from ``GET /api/namespace`` before that work began, over every
field a state had then. If one moves, an existing number or sentence
changed, and the course, the tour and the smoke routes quote those.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app as api

# Fields added by DCI-007, in both spellings. Everything else is pinned.
ADDED_FIELDS = {"node_used_tb", "node_capacity_tb"}
ADDED_KEYS = {"nodeUsedTb", "nodeCapacityTb"}

ENGINE_PIN = "1c2ee26f0c9da75eb5182500db2c358f980805ba2f0462f960f373e994644f58"
RESPONSE_PINS = {
    1: "ccffc80eb3f7919c4660bc2cb522b5fbffdf40a1e7ceb1e4bd91d450ce6f8c11",
    2: "2ec36e1cebd17b5066af5543bb13ce40063ffa8d17e911e77e9c02e2a166c7aa",
    3: "0b22daafdaef7b10b9e22d47965844686fc199740293b29e4b4cf650cd42a943",
    4: "5bbca18a28e9ad5885234f580a36e9c69702d16dc33f25cfdb70ec1aa76563c0",
    5: "f16fd762fa7004097817c88552545584f1b618825d3ed3bb3f6cf3ad428509a4",
}


def _sha(payload) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def engine_digest() -> str:
    return _sha([s.model_dump(exclude=ADDED_FIELDS) for s in simulate()])


def response_digest(level: int) -> str:
    body = TestClient(api).get(f"/api/namespace?level={level}").json()
    body["trace"] = [
        {k: v for k, v in step.items() if k not in ADDED_KEYS}
        for step in body["trace"]
    ]
    return _sha(body)


def test_engine_fields_that_existed_before_the_gauges_are_byte_identical():
    assert engine_digest() == ENGINE_PIN


@pytest.mark.parametrize("level", sorted(RESPONSE_PINS))
def test_response_fields_that_existed_before_the_gauges_are_byte_identical(level):
    assert response_digest(level) == RESPONSE_PINS[level]
