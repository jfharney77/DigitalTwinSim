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


def test_the_response_carries_the_tables_and_names_the_estimate():
    body = _response()
    assert len(body["settings"]) == 4 and len(body["clocks"]) == 2
    assert body["usb2EstimateGbps"] == 0.3 and body["usb2SignallingGbps"] == 0.48
    assert body["ethernetPortGbps"] == 2.5


def test_there_is_no_scenario_route():
    """One fixed trace; nothing answers a scenario id."""
    client = TestClient(api)
    assert client.get("/api/scenarios").status_code == 404
