"""The drawing declarations (app/viz.py) hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/chair").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.001)


def test_the_trace_served_is_the_engines_own():
    assert _response()["trace"] == [s.model_dump(by_alias=True, mode="json") for s in simulate()]


def test_the_response_carries_the_tables():
    body = _response()
    assert [p["id"] for p in body["panels"]] == ["u3224kb", "u3225qe", "u5226kw"]
    assert body["panels"][0]["vanishMm"] == 389.8 and body["panels"][0]["ppdDesk"] == 97.7
    assert len(body["links"]) == 6 and body["links"][0]["guideNeedsDsc"] is True
    assert body["scaling"]["logicalWidth"] == 3072 and body["scaling"]["workspaceRatio"] == 1.44
    assert body["distances"] == {"nearMm": 500, "deskMm": 635, "backMm": 760, "referencePpd": 60.0}
