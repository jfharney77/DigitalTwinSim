"""The drawing declarations (app/viz.py) hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/order").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0)


def test_adding_viz_left_the_trace_alone():
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert _response()["trace"] == want


def test_at_least_one_drawn_series_moves():
    r = _response()
    assert any(len({step[f] for step in r["trace"]}) > 1 for c in r["viz"]["charts"] for f in c["fields"])
