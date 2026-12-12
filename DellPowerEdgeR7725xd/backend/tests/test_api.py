"""The routes: scenarios, the unknown id, and leveling over the wire."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_scenarios():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == ["local-rebuild", "network-rebuild"]
    default = client.get("/api/bandwidth").json()
    assert default == client.get("/api/bandwidth?scenario=local-rebuild").json()
    other = client.get("/api/bandwidth?scenario=network-rebuild").json()
    assert other["trace"][:3] == default["trace"][:3]
    assert other["trace"][4]["rebuildGbpsOnWire"] > 0 == default["trace"][4]["rebuildGbpsOnWire"]
    assert client.get("/api/bandwidth?scenario=nope").status_code == 404


@pytest.mark.parametrize("path", ["/api/anatomy", "/api/bandwidth", "/api/catalog", "/api/usecases", "/api/tour"])
def test_every_route_answers_at_every_level(path):
    for level in range(1, 6):
        assert client.get(f"{path}?level={level}").status_code == 200
