"""The drawing declarations (app/viz.py) hold against the traces they name."""

import pytest
from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api

ENDPOINT = "/api/climb"
BUILDS = ["", "?tdp=165", "?config=none&tdp=125&altitudeM=1600", "?config=10x25-nvme-rear&tdp=205"]


def _response(query: str = "") -> dict:
    return TestClient(api).get(ENDPOINT + query).json()


@pytest.mark.parametrize("query", BUILDS)
def test_viz_declarations_hold_on_every_step(query):
    assert_viz(_response(query), tolerance=0)


def test_a_refused_build_declares_nothing_to_draw():
    response = _response("?config=4x35&tdp=225")
    assert response["build"]["refused"]
    assert response["viz"]["charts"] == [] and response["viz"]["timeline"] is not None


def test_adding_viz_left_the_trace_alone():
    want = [state.model_dump(by_alias=True, mode="json") for state in simulate()]
    assert _response()["trace"] == want


def test_the_class_lines_close():
    trace = _response()["trace"]
    assert trace[0]["classSpreadC"] == 10.0 and trace[-1]["classSpreadC"] < 0.2
    assert trace[0]["extendedRatingWorthC"] == 5.0 and trace[-1]["extendedRatingWorthC"] == 0.0
