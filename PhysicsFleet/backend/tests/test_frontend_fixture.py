"""The frontend's node-tile tests (frontend/test/nodeTiles.test.ts, DCI-066)
run against traces saved from this engine: every guided scenario and every
configuration preset, each tick cut down to the seven fields the Nodes band
reads. This test keeps the saved file equal to what the engine emits today, so
the node tests can never pass on a stale trace.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 .venv/bin/python -m pytest -q -p no:cacheprovider \\
        tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

from app.engine import simulate
from app.models import Scenario
from app.presets import CONFIG_PRESETS, GUIDED_SCENARIOS, STEADY_WL

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "traces.json"
)

FIELDS = [
    "nodesTotal", "nodesHealthy", "versionCurrentPct", "driftCount",
    "updating", "exposure", "exposureDaysCum", "sitesDeployed", "exposedSites",
]


def _rows(scenario: Scenario) -> list[list]:
    trace, _, _ = simulate(scenario)
    out = []
    for s in trace:
        d = s.model_dump(by_alias=True)
        out.append([d.get(f) for f in FIELDS])   # exposedSites: multi-site only
    return out


def build() -> dict:
    traces: dict[str, list[list]] = {}
    for g in GUIDED_SCENARIOS:
        traces[f"scenario:{g.id}"] = _rows(g.scenario)
    for p in CONFIG_PRESETS:
        traces[f"preset:{p.id}"] = _rows(Scenario(config=p.config, workload=STEADY_WL))
    return {"fields": FIELDS, "traces": traces}


def _tiles(nodes_total: int, max_tiles: int = 48) -> int:
    """How many tiles nodeTiles.ts lays out for a fleet of this size."""
    per_tile = max(1, math.ceil(nodes_total / max_tiles))
    return math.ceil(nodes_total / per_tile)


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_traces_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/traces.json is stale; see this file's docstring"
    )


def test_the_fixture_covers_what_the_band_has_to_draw():
    """The saved traces must contain each thing the tiles encode, or the
    frontend's every-tick test would pass without exercising it."""
    traces = build()["traces"]
    i = {f: n for n, f in enumerate(FIELDS)}
    rows = [r for t in traces.values() for r in t]
    assert any(r[i["exposure"]] for r in rows)
    assert any(not r[i["exposure"]] for r in rows)
    assert any(r[i["nodesHealthy"]] < r[i["nodesTotal"]] for r in rows)
    assert any(0 < r[i["versionCurrentPct"]] < 100 for r in rows)
    assert any(r[i["updating"]] for r in rows)
    # The "+k" case: more drift items than the band has tiles.
    assert any(r[i["driftCount"]] > _tiles(r[i["nodesTotal"]]) > 0 for r in rows)
    assert any(r[i["nodesTotal"]] > 48 for r in rows)      # the bucketed case
    assert any(r[i["nodesTotal"]] == 3 for r in rows)      # the 3-node trap
    # The trap's exposure opens on the fault day the smoke route pauses on.
    trap = traces["scenario:three-node-trap"]
    assert [d for d, r in enumerate(trap) if r[i["exposure"]]] == [20, 21, 22]
