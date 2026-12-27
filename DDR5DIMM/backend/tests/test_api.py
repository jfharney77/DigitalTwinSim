"""The HTTP surface."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app as api

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/burst", "/api/scenarios", "/api/options",
                                  "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_scenarios():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["first-cache-line", "ddr4", "one-sided"]
    assert client.get("/api/burst").json() == client.get("/api/burst?scenario=first-cache-line").json()
    for i in ids:
        assert client.get(f"/api/burst?scenario={i}").json()["scenario"]["id"] == i
    assert client.get("/api/burst?scenario=nope").status_code == 404


def test_the_default_module_is_ddr5_5600_split_evenly():
    v = client.post("/api/module", json={}).json()
    assert (v["burstNs"], v["subchannelGbs"], v["peakGbs"], v["deliveredGbs"]) == (2.857, 22.4, 44.8, 44.8)
    assert [c["lines"] for c in v["channels"]] == [512, 512]


@pytest.mark.parametrize("body", [{"mts": 5200}, {"shareOnA": 101}, {"shareOnA": -1}, {"lines": 0}])
def test_values_not_offered_are_404(body):
    assert client.post("/api/module", json=body).status_code == 404
