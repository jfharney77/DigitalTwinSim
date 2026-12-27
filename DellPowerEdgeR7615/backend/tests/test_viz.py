"""The drawing declarations hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/assemble").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.11)


def test_adding_viz_left_the_trace_alone():
    want = [s.model_dump(by_alias=True, mode="json") for s in simulate()]
    assert _response()["trace"] == want
