"""The frontend's layout tests (frontend/test/chassisGlyphs.test.ts, DCI-160)
run against trace steps and anatomy geometry saved from this backend. This
test keeps the saved file equal to what the engine and the anatomy emit today,
so the node tests can never pass on a stale trace. It reads the engine and
changes nothing in it.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q -p no:cacheprovider \\
        tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import SERVICE_FLOOR_PCT, simulate

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "join.json"
)

# Only what the layout helper reads, so the file stays a few kilobytes.
STATE_FIELDS = (
    "step", "phase", "activeRegions", "iopsThousands", "downtimeSeconds",
    "elapsedSeconds", "dataOnElitePct", "servedByElitePct",
)
REGION_FIELDS = ("id", "kind", "x", "y", "w", "h")


def build() -> dict:
    anatomy = ANATOMY.model_dump(by_alias=True)
    return {
        "anatomy": {
            "width": anatomy["width"],
            "height": anatomy["height"],
            "regions": [
                {k: r[k] for k in REGION_FIELDS} for r in anatomy["regions"]
            ],
        },
        "floorPct": SERVICE_FLOOR_PCT,
        "trace": [
            {k: s.model_dump(by_alias=True)[k] for k in STATE_FIELDS}
            for s in simulate()
        ],
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_join_fixture_is_what_the_backend_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/join.json is stale; see this file's docstring"
    )


def test_the_fixture_steps_the_node_tests_name_are_the_phases_they_expect():
    trace = build()["trace"]
    assert [trace[i]["phase"] for i in (5, 6, 7, 8, 9)] == [
        "mesh", "rebalance", "rebalance", "cutover", "repurpose",
    ]


# DCI-314: the pace panel's helper tests (frontend/test/pace.test.ts) read the
# table GET /api/pace serves.
PACE_FIXTURE = FIXTURE.with_name("pace.json")


def build_pace() -> dict:
    from app.pace import PACE

    body = PACE.model_dump(by_alias=True)
    return {
        k: body[k]
        for k in ("floorPct", "capPct", "baseIopsThousands", "windowHours", "rows")
    }


def test_the_saved_pace_fixture_is_what_the_backend_emits():
    data = build_pace()
    if os.environ.get("REGEN_FIXTURES"):
        PACE_FIXTURE.write_text(_text(data), encoding="utf-8")
    assert PACE_FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/pace.json is stale; see this file's docstring"
    )
