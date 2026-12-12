"""DCI-211: the spans the clock strip draws are the engine's own."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.engine import STAGES, ledger, mode_rows, overlap_with_previous, simulate
from app.main import app as api

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "src" / "clockStrip.fixture.json"


def test_every_row_carries_its_ledgers_spans():
    rows = {r.id: r for r in mode_rows()}
    row = rows["gpu-reflex"]
    on = ledger("reflex")
    assert [(s.stage, s.start_ms, s.end_ms) for s in row.spans_ms] == [
        (stage, *on["_spans"][stage]) for stage in STAGES
    ]
    assert [s.overlap_ms for s in row.spans_ms] == [
        overlap_with_previous(on, stage) for stage in STAGES
    ]
    for r in rows.values():
        assert sum(s.overlap_ms for s in r.spans_ms) == r.overlap_ms
        assert max(s.end_ms for s in r.spans_ms) == r.end_to_end_ms


def test_the_default_rows_are_the_traces_two_timelines():
    rows = {r.id: r for r in mode_rows()}
    trace = [s for s in simulate() if s.phase not in ("idle", "warp")]
    for s, on, off in zip(trace, rows["gpu-reflex"].spans_ms, rows["gpu-off"].spans_ms):
        assert (s.stage_start_ms, s.stage_end_ms) == (on.start_ms, on.end_ms)
        assert (s.cf_stage_start_ms, s.cf_stage_end_ms) == (off.start_ms, off.end_ms)


def test_the_frontend_fixture_is_the_served_mode_table():
    served = TestClient(api).get("/api/click").json()["modes"]
    assert json.loads(FIXTURE.read_text()) == served
