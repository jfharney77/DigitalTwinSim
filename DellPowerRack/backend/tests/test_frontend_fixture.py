"""The frontend's thread-layout tests (frontend/test/threadLayout.test.ts,
DCI-151) run against a slim copy of the anatomy and the delivery trace saved
from this backend. This test keeps the saved file equal to what the backend
emits today, so the node tests can never pass on a stale trace.

Only the fields RackView's thread layer reads are kept: a region's id, kind,
rack and box, every connection, and per step the location, the made ids and
the four counters the ledger chips must agree with.

Regenerate after a deliberate change to the anatomy or the schedule:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        DellPowerRack/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import simulate

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "delivery.json"
)

REGION_FIELDS = ("id", "kind", "rack", "x", "y", "w", "h")
STEP_FIELDS = (
    "step",
    "phase",
    "location",
    "madeConnections",
    "connectionsMadeAtFactory",
    "connectionsMadeOnSite",
    "inRackConnectionsMadeOnSite",
    "racksValidated",
)


def build() -> dict:
    anatomy = ANATOMY.model_dump(by_alias=True)
    trace = [s.model_dump(by_alias=True) for s in simulate()]
    return {
        "width": anatomy["width"],
        "height": anatomy["height"],
        "regions": [{k: r[k] for k in REGION_FIELDS} for r in anatomy["regions"]],
        "connections": anatomy["connections"],
        "trace": [{k: s[k] for k in STEP_FIELDS} for s in trace],
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_fixture_is_what_the_backend_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/delivery.json is stale; see this file's docstring"
    )


def test_the_fixture_stays_small():
    assert FIXTURE.stat().st_size < 100_000
