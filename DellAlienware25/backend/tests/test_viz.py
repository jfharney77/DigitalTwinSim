"""The drawing declarations (app/viz.py) hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/link").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.001)


def test_the_trace_served_is_the_engines_own():
    assert _response()["trace"] == [s.model_dump(by_alias=True, mode="json") for s in simulate()]


def test_the_response_carries_the_tables():
    body = _response()
    assert len(body["modes"]) == 5
    assert body["limits"]["hdmiMaxHzReducedBlanking"] == 246
    assert body["limits"]["dpMaxHz8bit"] == 406 and body["limits"]["dpMaxHz10bit"] == 337
    assert body["limits"]["hdmi255MaxBlankLines"] == 96
