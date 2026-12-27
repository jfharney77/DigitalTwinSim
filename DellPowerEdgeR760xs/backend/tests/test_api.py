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
    assert v["limitC"] == 45 and v["ashraeClass"] == "A4"


def test_verdict_for_a_refused_build():
    v = client.post("/api/verdict", json={"config": "12x35", "gpus": 1}).json()
    assert v["limitC"] is None and v["refusedBy"] == "NVIDIA A2 GPU"


@pytest.mark.parametrize("body", [{"cpu": "x"}, {"config": "x"}, {"gpus": 3}, {"psus": 3}, {"dimm": "x"}])
def test_unknown_ids_are_404(body):
    assert client.post("/api/verdict", json=body).status_code == 404
