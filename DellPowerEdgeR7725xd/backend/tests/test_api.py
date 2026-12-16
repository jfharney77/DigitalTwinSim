"""The routes: scenarios, the unknown id, and leveling over the wire."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_scenarios():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == ["local-rebuild", "network-rebuild", "ingest"]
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


def test_ingest_and_its_two_controls():
    default = client.get("/api/bandwidth?scenario=ingest").json()
    assert default["kind"] == "ingest"
    assert (default["copies"], default["network"], default["writeCeilingGbps"]) == (2, "shared", 50)
    assert default == client.get("/api/bandwidth?scenario=ingest&copies=2&network=shared").json()
    assert client.get("/api/bandwidth?scenario=ingest&copies=3").json()["writeCeilingGbps"] == 33.3
    assert client.get("/api/bandwidth?scenario=ingest&network=separate").json()["writeCeilingGbps"] == 100
    for bad in ("copies=4", "network=both"):
        assert client.get(f"/api/bandwidth?scenario=ingest&{bad}").status_code == 422
    for level in range(1, 6):
        assert client.get(f"/api/bandwidth?scenario=ingest&level={level}").status_code == 200
    # The controls belong to the write path alone.
    assert client.get("/api/bandwidth?copies=3&network=separate").json() == client.get("/api/bandwidth").json()
