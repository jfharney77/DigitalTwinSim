"""Keeps the ledger, counters and join plans the frontend's ``bytesMarks`` tests
read equal to the engine (DCI-396, DCI-398).

Rewrite it with ``WRITE_FIXTURES=1 pytest DellDataLakehouse``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import LEDGER, simulate
from app.joins import answer

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "bytes.json"


def test_the_marks_fixture_is_the_engines_ledger_trace_and_plans():
    counters = {"step", "phase", "rows_left_at_source_m", "rows_moved_to_engine_m",
                "moved_to_engine_gb", "copied_to_warehouse_gb"}
    plan = {"id", "shuffled_gb", "peak_gb_per_worker", "ran"}
    want = {
        "ledger": [row.model_dump(by_alias=True, include={
            "id", "name", "region_id", "rows_m", "at_rest_gb", "moved_gb"}) for row in LEDGER],
        "trace": [s.model_dump(by_alias=True, include=counters) for s in simulate()],
        "plans": [p.model_dump(by_alias=True, include=plan) for p in answer().plans],
        "workers": answer().workers,
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
