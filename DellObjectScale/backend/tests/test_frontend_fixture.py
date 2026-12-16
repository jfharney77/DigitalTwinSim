"""The frontend's chunk-drawing tests (frontend/test/chunkPips.test.ts,
DCI-121) run against the trace and the node columns saved from this backend.
This test keeps the saved file equal to what the engine and the anatomy emit
today, so the node tests can never pass on a stale trace.

Regenerate after a deliberate engine or anatomy change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import simulate
from app.readtail import readtail
from app.reclaim import reclaim_table
from app.rebalance import plan

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "trace.json"
)


def build() -> dict:
    regions = [
        {k: v for k, v in r.model_dump(by_alias=True).items()
         if k in ("id", "kind", "label", "x", "y", "w", "h")}
        for r in ANATOMY.regions
    ]
    trace = []
    for s in simulate():
        row = s.model_dump(by_alias=True)
        # The drawing reads numbers and node lists, never the prose.
        row["description"] = ""
        trace.append(row)
    return {"width": ANATOMY.width, "height": ANATOMY.height,
            "regions": regions, "trace": trace,
            # DCI-124: the rebalance chart's rows and curves.
            "rebalance": plan().model_dump(by_alias=True),
            # DCI-138: the read-tail panel's grid.
            "readtail": readtail().model_dump(by_alias=True),
            # TI-130: the reclaim card's rows.
            "reclaim": reclaim_table().model_dump(by_alias=True)}


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_trace_is_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/trace.json is stale; see this file's docstring"
    )


def test_the_fixture_carries_the_sixteen_node_columns_and_twelve_steps():
    data = build()
    nodes = [r for r in data["regions"] if r["kind"] == "datanode"]
    assert [r["id"] for r in nodes] == [f"dn-{i}" for i in range(1, 17)]
    assert len(data["trace"]) == 12
    assert all("sampleChunk" in s for s in data["trace"])
