"""Keeps the trace the replication glyph tests read equal to the engine (DCI-280).

The frontend's `npm test` (frontend/test/replicationGlyphs.test.ts) reads
frontend/test/fixtures/replication.json. Rewrite it with
``WRITE_FIXTURES=1 pytest DellPowerScaleAzure``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.engine import ARITHMETIC, simulate
from app.failback import SCENARIO_IDS, simulate_failover

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "replication.json"

_FIELDS = {
    "step", "phase", "elapsed_minutes", "namespaces", "replicated_percent",
    "transferred_tb", "link_gbps", "transfer_minutes", "target_writable",
}
_SUMS = {
    "dataset_tb", "daily_change_percent", "link_gbps", "effective_gbps",
    "full_sync_hours", "incremental_minutes",
}


def test_the_glyph_fixture_is_the_engines_trace():
    want = {
        "arithmetic": ARITHMETIC.model_dump(by_alias=True, include=_SUMS),
        "trace": [s.model_dump(by_alias=True, include=_FIELDS) for s in simulate()],
        "failover": {
            sid: [s.model_dump(by_alias=True, include=_FIELDS) for s in simulate_failover(sid)]
            for sid in SCENARIO_IDS
        },
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
