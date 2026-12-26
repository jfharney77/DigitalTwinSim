"""The HTTP surface."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app as api

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/matmul", "/api/options",
                                  "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_run_the_default():
    r = client.post("/api/run", json={}).json()
    assert r["speedup"] == 8 and r["productsExact"] is True and r["tf32Error"] > r["fp32Error"]
    assert r["example"]["tf32"].startswith("1.") and len(r["example"]["dropped"]) == 13


@pytest.mark.parametrize("body", [{"k": 100}, {"n": 1000}, {"signs": "negative"}])
def test_values_off_the_options_are_refused(body):
    assert client.post("/api/run", json=body).status_code in (404, 422)
