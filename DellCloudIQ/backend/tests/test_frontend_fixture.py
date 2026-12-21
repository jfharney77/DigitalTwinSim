"""Keeps the traces and map the backlog glyph tests read equal to the engine
(DCI-350), and pins what the map's pile is drawn from.

Rewrite the fixture with ``WRITE_FIXTURES=1 pytest DellCloudIQ``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app
from app.scenarios import (
    CONNECTED_NO_DATA,
    INTERVAL_SECONDS,
    POINTS_PER_INTERVAL,
    simulate_scenario,
)

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "backlog.json"
FIELDS = {
    "step", "phase", "data_points", "backlog_points", "minutes_without_data",
    "score_state", "elapsed_seconds", "failed_regions",
}

client = TestClient(app)


def test_the_response_serves_the_batch_size_and_leaves_the_trace_alone():
    for query, trace in (("", simulate()), (f"?scenario={CONNECTED_NO_DATA}", simulate_scenario(CONNECTED_NO_DATA))):
        body = client.get(f"/api/pipeline{query}").json()
        assert body["pointsPerInterval"] == POINTS_PER_INTERVAL == 5200
        assert body["trace"] == [json.loads(s.model_dump_json(by_alias=True)) for s in trace]


def test_the_backlog_is_whole_batches_on_every_step():
    """What the pile divides: 1, 1, 3, 24, 30 batches waiting, then 31 delivered."""
    trace = simulate_scenario(CONNECTED_NO_DATA)
    by_phase = {s.phase: s for s in trace}
    assert all(s.backlog_points % POINTS_PER_INTERVAL == 0 for s in trace)
    waiting = {p: by_phase[p].backlog_points // POINTS_PER_INTERVAL
               for p in ("collect", "blocked", "starved", "stale", "repair", "backfill")}
    assert waiting == {"collect": 1, "blocked": 1, "starved": 3, "stale": 24, "repair": 30, "backfill": 0}
    arrived = by_phase["backfill"].data_points - by_phase["repair"].data_points
    assert arrived == 161_200 == 31 * POINTS_PER_INTERVAL
    assert by_phase["backfill"].elapsed_seconds // INTERVAL_SECONDS == 31
    ages = {p: by_phase[p].minutes_without_data
            for p in ("handshake", "collect", "blocked", "starved", "stale", "repair")}
    assert ages == {"handshake": 1, "collect": 5, "blocked": 5, "starved": 15, "stale": 120, "repair": 150}
    assert all(s.backlog_points == 0 and s.minutes_without_data == 0 for s in simulate())


def test_the_glyph_fixture_is_the_engines_traces_and_map():
    def dump(trace):
        return [s.model_dump(by_alias=True, include=FIELDS) for s in trace]

    want = {
        "pointsPerInterval": POINTS_PER_INTERVAL,
        "healthy": dump(simulate()),
        "scenario": dump(simulate_scenario(CONNECTED_NO_DATA)),
        "regions": [r.model_dump(by_alias=True, include={"id", "kind", "label", "x", "y", "w", "h"})
                    for r in ANATOMY.regions],
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
