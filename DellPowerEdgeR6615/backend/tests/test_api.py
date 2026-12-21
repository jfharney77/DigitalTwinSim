"""The HTTP surface."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app as api

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/populate", "/api/scenarios", "/api/options",
                                  "/api/contrast", "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_scenarios():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["one-size", "outgrow", "room-to-grow"]
    assert client.get("/api/populate").json() == client.get("/api/populate?scenario=one-size").json()
    for i in ids:
        assert client.get(f"/api/populate?scenario={i}").json()["scenario"]["id"] == i
    assert client.get("/api/populate?scenario=nope").status_code == 404


def test_the_default_board_is_the_shop_pages():
    v = client.post("/api/board", json={}).json()
    assert (v["capacityGb"], v["ceilingGbs"], v["perCoreGbs"]) == (768, 460.8, 19.2)
    assert v["growth"]["modulesRemoved"] == 12 and v["growth"]["dimmGb"] == 128


@pytest.mark.parametrize("body", [{"dimms": 0}, {"dimms": 13}, {"dimmGb": 48}, {"cpu": "9124"}])
def test_unknown_ids_are_404(body):
    assert client.post("/api/board", json=body).status_code == 404
