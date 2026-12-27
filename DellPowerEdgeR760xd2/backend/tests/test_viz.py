"""The drawing declarations hold against the traces they name."""

import pytest
from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api

QUERIES = ["", "?tdp=150", "?config=cfg3&gpu=a2&room_c=30", "?config=cfg2&rear=false&room_c=45&tdp=165"]


def _response(query: str = "") -> dict:
    return TestClient(api).get("/api/airflow" + query).json()


@pytest.mark.parametrize("query", QUERIES)
def test_viz_declarations_hold_on_every_step(query):
    assert_viz(_response(query), tolerance=0.11)


def test_a_refused_build_declares_nothing_to_draw():
    r = _response("?tdp=185&config=cfg2&room_c=45")
    assert r["build"]["refused"]
    assert r["viz"]["ledgers"] == [] and r["viz"]["charts"] == []


def test_adding_viz_left_the_trace_alone():
    want = [s.model_dump(by_alias=True, mode="json") for s in simulate()]
    assert _response()["trace"] == want
