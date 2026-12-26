"""The HTTP surface."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app as api

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/room", "/api/options",
                                  "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_verdict_for_the_default_build():
    v = client.post("/api/verdict", json={}).json()
    assert v["ceilingC"] == 35 and v["ceilingSetBy"] == "ASHRAE A2" and v["status"] == "in-support"


def test_verdict_for_the_eighty_gigabyte_build_in_a_warm_room():
    v = client.post("/api/verdict", json={"gpu": "80", "inletC": 30}).json()
    assert v["ceilingC"] == 28 and v["status"] == "out-of-support" and v["warningC"] == 28
    assert v["ceilingNote"] == "Not supported (Max ambient support limit = 28 °C)"


@pytest.mark.parametrize("body", [{"gpu": "x"}, {"cpu": "x"}])
def test_unknown_ids_are_404(body):
    assert client.post("/api/verdict", json=body).status_code == 404


@pytest.mark.parametrize("body", [{"inletC": 9}, {"inletC": 46}, {"altitudeM": -1}, {"altitudeM": 3049}])
def test_out_of_range_rooms_are_422(body):
    assert client.post("/api/verdict", json=body).status_code == 422
