"""The /api/cart answer: the calculator's inputs are the engine's."""

from fastapi.testclient import TestClient

from app.cart import cart
from app.main import app as api
from app.power import SCHOOL_DAY


def test_the_cart_endpoint_serves_the_tables_and_the_inputs():
    body = TestClient(api).get("/api/cart").json()
    assert body["batteryWh"] == 45 and body["adapterW"] == 65
    assert (body["chargeEfficiency"], body["adapterEfficiency"]) == (0.95, 0.9)
    assert (body["volts"], body["breakerA"], body["continuousFraction"]) == (120, 15, 0.8)
    assert body["limitW"] == 1440 and body["breakerW"] == 1800 and body["units"] == 30
    assert [(d["hours"], d["watts"]) for d in body["day"]] == [(h, w) for _, _, h, w in SCHOOL_DAY]
    assert all(d["estimated"] for d in body["day"])
    assert body["dayWh"] == 27.9
    assert [m["mode"] for m in body["modes"]] == ["standard", "express", "boost"]
    assert [h["healthPct"] for h in body["health"]] == [100, 90, 80]
    assert body["notPublished"] and body["conflicts"] and body["estimateNote"]
    assert len({f["id"] for f in body["findings"]}) == len(body["findings"]) == 5


def test_nothing_estimated_is_called_dells():
    for row in cart().modes:
        assert ("Dell" in row.basis) == (row.dell_point is not None)
        if row.dell_point:
            assert "not re-read" in row.basis


def test_levels_change_the_findings():
    client = TestClient(api)
    one, five = (client.get(f"/api/cart?level={n}").json()["findings"] for n in (1, 5))
    assert [f["id"] for f in one] == [f["id"] for f in five]
    assert all(len(a["text"]) > len(b["text"]) for a, b in zip(one, five))
