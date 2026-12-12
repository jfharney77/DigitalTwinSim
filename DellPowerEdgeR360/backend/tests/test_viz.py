"""The drawing declarations (app/viz.py) hold against the traces they name."""

import pytest
from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api

ENDPOINT = "/api/closet"
BUILDS = ["", "?cpu=6357P&slot=riser", "?cpu=6357P&slot=riser&altitudeM=1609",
          "?cpu=6357P&slot=riser&altitudeM=3048&slopes=guide"]


def _response(query: str = "") -> dict:
    return TestClient(api).get(ENDPOINT + query).json()


@pytest.mark.parametrize("query", BUILDS)
def test_viz_declarations_hold_on_every_step(query):
    assert_viz(_response(query), tolerance=0)


def test_a_refused_build_declares_nothing_to_draw():
    for query in ("?psuType=700-titanium", "?gpu=yes&slot=none"):
        response = _response(query)
        assert response["build"]["refused"]
        assert response["viz"]["charts"] == [] and response["viz"]["timeline"] is not None


def test_adding_viz_left_the_trace_alone():
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert _response()["trace"] == want


def test_the_closet_line_moves():
    response = _response()
    assert len({step["closetC"] for step in response["trace"]}) > 1
