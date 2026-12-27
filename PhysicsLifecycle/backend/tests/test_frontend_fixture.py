"""The frontend's ledger tests (frontend/test/ledgerBlocks.test.ts and
regionPaint.test.ts, DCI-091) run against traces saved from this engine. This
test keeps the saved file equal to what the engine emits today, so the node
tests can never pass on a stale trace, and it pins the table the drawing was
specified against.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsLifecycle/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import MAPS
from app.engine import simulate
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS, SEALED, SERVICEABLE

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "ledger.json"
)

DAYS = 2920

# The fields the ledger and the crisis strip read, saved as columns so eight
# years of daily states stay a small file.
COLUMNS = (
    "tD", "embodiedKgCum", "useKgCum", "totalCarbonKg", "devicesConsumed",
    "usefulYears", "carbonPerUsefulYear", "deviceAlive", "onSecondLife",
    "ewasteKg",
)


def _run(config) -> dict:
    trace, log, _ = simulate(Scenario(config=config, duration_d=DAYS))
    dumped = [s.model_dump(by_alias=True) for s in trace]
    return {
        "columns": {c: [d[c] for d in dumped] for c in COLUMNS},
        "log": [e.model_dump(by_alias=True) for e in log],
        "lastRegionLoad": dumped[-1]["regionLoad"],
    }


def build() -> dict:
    guided = {g.id: g for g in GUIDED_SCENARIOS}
    telecom, _, _ = simulate(guided["heatwave"].scenario)
    return {
        "serviceable": _run(SERVICEABLE),
        "sealed": _run(SEALED),
        "regions": [
            r.model_dump(by_alias=True) for r in MAPS["telecomblocks"].regions
        ],
        # Every state of a telecom run: the map must paint these as it always has.
        "telecom": [
            {"tD": s.t_d, "ewasteKg": s.ewaste_kg, "regionLoad": s.region_load}
            for s in telecom
        ],
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_traces_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/ledger.json is stale; see this file's docstring"
    )


def _row(run: dict, day: int) -> tuple:
    c = run["columns"]
    i = c["tD"].index(day)
    return (c["embodiedKgCum"][i], c["useKgCum"][i], c["devicesConsumed"][i])


def test_the_two_runs_read_as_the_spec_table():
    """DCI-091's table, so the drawing's acceptance numbers are the engine's."""
    data = build()
    serviceable, sealed = data["serviceable"], data["sealed"]
    assert [_row(serviceable, d) for d in (0, 912, 1278, 1642, 2920)] == [
        (246.4, 0.1, 1), (252.4, 52.5, 1), (264.4, 73.6, 1),
        (272.4, 94.5, 1), (272.4, 168.1, 1),
    ]
    assert [_row(sealed, d) for d in (0, 912, 1278, 1460, 2920)] == [
        (280.0, 0.1, 1), (560.0, 52.5, 2), (840.0, 73.6, 3),
        (840.0, 84.1, 3), (840.0, 84.1, 3),
    ]
    for run, total, years, per_year in (
        (serviceable, 440.5, 8.0, 55.1), (sealed, 924.1, 4.0, 231.0),
    ):
        c = run["columns"]
        assert (c["totalCarbonKg"][-1], c["usefulYears"][-1],
                c["carbonPerUsefulYear"][-1]) == (total, years, per_year)
    # The clamp DCI-091 removes from the drawing is still what the engine
    # sends: a kg-per-year figure capped at 100 and called a load.
    assert sealed["lastRegionLoad"]["ledger"] == 100.0
    assert serviceable["lastRegionLoad"]["ledger"] == 55.1
