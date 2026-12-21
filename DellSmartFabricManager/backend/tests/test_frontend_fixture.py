"""The frontend's map tests (frontend/src/linkGlyphs.test.ts and
components/FabricView.test.tsx, DCI-351) run against the anatomy and the
default trace saved from this backend. This test keeps the saved file equal to
what the engine emits today, so the Vitest cases can never pass on a stale
trace.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 python3 -m pytest -q -p no:cacheprovider \\
        DellSmartFabricManager/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.drift import drift_response
from app.engine import simulate
from app.leveling import leveled

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "src" / "fixtures" / "map.json"
)


def build() -> dict:
    # GET /api/anatomy and the `trace` member of GET /api/intent, camelCase as
    # on the wire, at the standard reading level (no number or id depends on
    # the level), plus the link tables and port state of the hand-fix scenario's flag policy.
    return {
        "anatomy": leveled(ANATOMY, 3).model_dump(by_alias=True),
        "trace": [leveled(s, 3).model_dump(by_alias=True) for s in simulate()],
        "drift": [
            {
                "links": [link.model_dump(by_alias=True) for link in s.links],
                "portLink": s.port_link,
                "portState": s.port_state,
                "leavesOneFailureFromIsolation": s.leaves_one_failure_from_isolation,
            }
            for s in drift_response("flag").trace
        ],
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_trace_is_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/src/fixtures/map.json is stale; see this file's docstring"
    )


def test_the_fixture_holds_the_steps_the_drawing_is_tested_on():
    # The per-step facts DCI-351's drawing reads, from the engine itself.
    trace = build()["trace"]
    assert len(trace) == 11
    assert [s["validationStatus"] for s in trace] == (
        ["not-run"] * 5 + ["failed", "stale"] + ["passed"] * 4
    )
    assert [s["leavesOneFailureFromIsolation"] for s in trace] == [2] * 6 + [0] * 5
    assert [s["linksActuallyMiscabled"] for s in trace] == [2] * 6 + [0] * 5
    assert [s["linksMismatched"] for s in trace] == [None] * 5 + [2, 2, 0, 0, 0, 0]

    def stale(s):
        return sorted(
            (l["leaf"], l["leafPort"], l["observedSpine"], l["observedPort"],
             l["cabledSpine"], l["cabledPort"])
            for l in s["links"]
            if l["observedSpine"] is not None
            and (l["observedSpine"], l["observedPort"])
            != (l["cabledSpine"], l["cabledPort"])
        )

    assert [len(stale(s)) for s in trace] == [0] * 6 + [2] + [0] * 4
    assert stale(trace[6]) == [
        ("leaf-3", "Eth1/2", "spine-1", "Eth1/4", "spine-2", "Eth1/3"),
        ("leaf-4", "Eth1/1", "spine-2", "Eth1/3", "spine-1", "Eth1/4"),
    ]
    assert trace[6]["phase"] == "recable"
    # In the hand-fix scenario every reading agrees with the cable.
    drift = build()["drift"]
    for step in drift:
        assert all(
            (l["observedSpine"], l["observedPort"]) == (l["cabledSpine"], l["cabledPort"])
            for l in step["links"]
        )
    assert [s["leavesOneFailureFromIsolation"] for s in drift] == [0, 0, 1, 1, 1, 1, 1, 1]
    assert {s["portLink"] for s in drift} == {"l2-s1"}
