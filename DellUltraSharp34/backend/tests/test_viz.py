"""The drawing declarations (app/viz.py) hold against the trace they name."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.engine import simulate
from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/chain").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response(), tolerance=0.001)


def test_the_trace_served_is_the_engines_own():
    assert _response()["trace"] == [s.model_dump(by_alias=True, mode="json") for s in simulate()]


def test_the_response_carries_the_tables():
    body = _response()
    assert [r["id"] for r in body["guide"]] == ["tbt-tbt", "tbt-usbc", "usbc-tbt", "usbc-usbc"]
    assert body["model"]["chosen"] == "tunnel" and body["model"]["tunnelRowsAgree"] == 4
    assert body["streams"][0]["twoReservedGbps"] == 34.56 and body["streams"][1]["twoFit"] is False
    assert body["power"]["listedW"] == 166.5 and body["power"]["maxW"] == 250
    assert body["trace"][4]["cablesToLaptop"] == 1 and body["trace"][4]["usbCopyGbps"] == 2.94
