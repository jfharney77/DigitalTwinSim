"""The floor plan's tests (frontend/test/roomPlan.test.ts, DCI-120) run
against answers saved from this engine. This test keeps the saved file equal
to what the engine says today, so the node tests cannot pass on a stale answer.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        DellPowerEdgeT560/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import listen
from app.models import Listener

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "frontend" / "test" / "fixtures" / "listener.json"
STATIC = ROOT / "frontend" / "static.json"
ROOM_PLAN = ROOT / "frontend" / "src" / "roomPlan.ts"

# The requests the node tests read: the default, a far chair in the treated
# room with two towers, and no room at all.
CASES = {
    "hard-1-1": Listener(distance_m=1.0, room="hard", towers=1),
    "treated-3-2": Listener(distance_m=3.0, room="treated", towers=2),
    "free-2-1": Listener(distance_m=2.0, room="free", towers=1),
}
# Only what the drawing helpers read.
KEEP = ("listener", "room", "rooms", "steps", "secondTowerDb")


def build() -> dict:
    out = {}
    for name, listener in CASES.items():
        dumped = listen(listener).model_dump(by_alias=True)
        out[name] = {k: dumped[k] for k in KEEP}
    return out


def test_frontend_fixture_matches_the_engine():
    fresh = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(fresh, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    assert FIXTURE.exists(), "run once with REGEN_FIXTURES=1"
    assert json.loads(FIXTURE.read_text(encoding="utf-8")) == fresh
    assert FIXTURE.stat().st_size < 100_000


def test_the_page_only_asks_for_what_static_hosting_snapshots():
    """The controls' value lists in roomPlan.ts and the params in static.json
    are the same lists, and every one of them is a request the engine accepts.
    On the hosted build a GET outside them has no snapshot."""
    params = json.loads(STATIC.read_text(encoding="utf-8"))["params"]
    source = ROOM_PLAN.read_text(encoding="utf-8")

    def ts_list(name: str) -> list[str]:
        body = source.split(f"export const {name} = [", 1)[1].split("]", 1)[0]
        return [v.strip().strip('"') for v in body.split(",") if v.strip()]

    assert ts_list("DISTANCES") == params["distance_m"]
    assert ts_list("ROOMS") == params["room"]
    assert ts_list("TOWER_COUNTS") == params["towers"]
    for d in params["distance_m"]:
        for room in params["room"]:
            for towers in params["towers"]:
                listen(Listener(distance_m=float(d), room=room, towers=int(towers)))
