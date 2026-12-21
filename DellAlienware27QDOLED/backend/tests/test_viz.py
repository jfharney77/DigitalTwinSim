"""The drawing declarations (app/viz.py) hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/pan").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.001)


def test_the_trace_served_is_the_engines_own():
    assert _response()["trace"] == [s.model_dump(by_alias=True, mode="json") for s in simulate()]


def test_the_response_carries_the_tables_and_the_four_ratios():
    body = _response()
    assert len(body["panels"]) == 2 and len(body["links"]) == 16
    assert (body["crossoverMmS"], body["fastBlurRatio"], body["pixelRatio"], body["stillRatio"]) == (
        55.008, 1.1667, 1.9286, 1.498)
    estimates = [r for r in body["links"] if r["clockIsEstimate"]]
    assert len(estimates) == 12 and all(r["panel"] == "aw2725q" or r["clockBasis"] == "rb2" for r in estimates)


def test_there_is_no_scenario_route():
    """One fixed trace; nothing answers a scenario id."""
    client = TestClient(api)
    assert client.get("/api/scenarios").status_code == 404
