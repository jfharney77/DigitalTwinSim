"""The trace as it stood before the credit ledger (DCI-021) was drawn.

The ledger is additive: one new optional field, ``link_states``, and nothing
else. Each digest below was taken from the engine and from ``GET /api/fabric``
before that work began, over every field a step had then. If one moves, an
existing number or sentence changed, and the course and the tour quote them.
This twin serves one trace and no failure scenario, so there is nothing else
to pin.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app as api

# Added by DCI-021. Everything else is pinned.
ADDED_STATE_FIELDS = {"link_states"}
ADDED_WIRE_FIELDS = {"linkStates"}

PINNED_ENGINE = "d3a96649796d811a3c09b22654ec0fc558062517beecc00defe50099f6a1c3dd"
PINNED_WIRE = {
    1: "cfb771f12ce615cbc40a9cb879d4b9858a46add49e5477930983f4b0046c76c5",
    2: "8f304f66cca65b05dbf1758841ecd86c3af2733ff3efd2113226087cc2efdf1c",
    3: "6a3eff11610d832f12c106ccdb284729c7f9fc52368632fc8f51c35cb97db4cd",
    4: "efa1b979fd5464e21ebe7ef97bd816c0fcf0ead57a5cef6e3fc163a894c3e5c5",
    5: "220c236b5ed6c5ed67ea3509533a8715f41ce4c7765d4372e9a68e7710b38105",
}


def _sha(payload) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def engine_digest() -> str:
    return _sha([s.model_dump(exclude=ADDED_STATE_FIELDS) for s in simulate()])


def wire_digest(level: int) -> str:
    body = TestClient(api).get(f"/api/fabric?level={level}").json()
    for step in body["trace"]:
        for name in ADDED_WIRE_FIELDS:
            step.pop(name, None)
    return _sha(body)


def test_engine_fields_that_existed_before_the_ledger_are_byte_identical():
    assert engine_digest() == PINNED_ENGINE


@pytest.mark.parametrize("level", sorted(PINNED_WIRE))
def test_the_served_trace_is_byte_identical_at_every_reading_level(level):
    assert wire_digest(level) == PINNED_WIRE[level]
