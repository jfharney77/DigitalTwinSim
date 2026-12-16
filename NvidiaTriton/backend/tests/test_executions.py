"""DCI-281: both lanes' executions are served, and the frontend's fixture
(``frontend/test/executions.json``) is exactly what the engine computes."""

import json
from pathlib import Path

from app.main import batch_response, overflow_response

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "executions.json"


def _wire():
    d = batch_response().model_dump(by_alias=True)
    return {"batches": d["batches"], "singleBatches": d["singleBatches"]}


def test_single_lane_runs_every_request_alone():
    r = batch_response()
    assert [b.size for b in r.single_batches] == [1] * 68
    assert sum(b.exec_us for b in r.single_batches) == 170_000
    assert sum(b.size for b in r.batches) == 68
    assert (len(r.batches), sum(b.exec_us for b in r.batches)) == (19, 72_000)


def test_overflow_lanes_come_from_the_bounded_queue():
    r = overflow_response()
    final = r.trace[-1]
    assert r.single_batches and sum(b.exec_us for b in r.single_batches) == final.single_gpu_busy_us


def test_the_frontend_fixture_is_the_engine():
    assert json.loads(FIXTURE.read_text()) == _wire()
