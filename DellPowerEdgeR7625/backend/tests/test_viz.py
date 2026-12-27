"""The drawing declarations (app/viz.py) hold against the traces they name."""

import pytest
from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api

ENDPOINT = "/api/build"
BUILDS = ["", "?sockets=2&riser=2", "?sockets=2&riser=4&chassis=24x25&gpu=dw&gpuCount=2", "?ashrae=A3"]


def _response(query: str = "") -> dict:
    return TestClient(api).get(ENDPOINT + query).json()


@pytest.mark.parametrize("query", BUILDS)
def test_viz_declarations_hold_on_every_step(query):
    assert_viz(_response(query), tolerance=0)


def test_adding_viz_left_the_trace_alone():
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert _response()["trace"] == want


def test_the_drawn_lines_move():
    trace = _response()["trace"]
    for field in ("slotsCpu2", "dimmSlotsUsable", "dwGpusAllowed", "blockingRules"):
        assert len({step[field] for step in trace}) > 1, field
