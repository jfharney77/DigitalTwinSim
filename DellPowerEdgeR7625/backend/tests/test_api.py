"""The HTTP layer: GET and POST answer the same build identically, unknown
ids are a 404, and /api/options lists exactly what the rules name."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import BuildRequest
from app.rules import CPUS, DEFAULT_BUILD

client = TestClient(app)


def test_the_request_model_defaults_are_the_default_build():
    r = BuildRequest()
    assert (r.sockets, r.cpu, r.chassis, r.riser, r.rear == "yes", r.gpu, r.gpu_count, r.dimm_gb, r.psus,
            r.ashrae) == tuple(DEFAULT_BUILD)


@pytest.mark.parametrize("build", [{}, {"sockets": 2, "riser": 2}, {"gpu": "dw", "gpuCount": 2},
                                   {"sockets": 2, "riser": 4, "chassis": "24x25", "ashrae": "A3"}])
@pytest.mark.parametrize("level", [1, 3, 5])
def test_get_and_post_answer_the_same_build_identically(build, level):
    query = "&".join(f"{k}={v}" for k, v in build.items())
    got = client.get(f"/api/build?level={level}&{query}")
    posted = client.post(f"/api/build?level={level}", json=build)
    assert got.status_code == posted.status_code == 200
    assert got.json() == posted.json()


@pytest.mark.parametrize("body", [{"cpu": "9999"}, {"sockets": 3}, {"riser": 16}, {"chassis": "4x35"},
                                  {"rear": "maybe"}, {"gpu": "h100"}, {"gpu": "a2", "gpuCount": 0},
                                  {"gpuCount": 1}, {"dimmGb": 128}, {"psus": 3}, {"ashrae": "A1"}])
def test_unknown_ids_are_a_404_not_a_guess(body):
    assert client.post("/api/build", json=body).status_code == 404


def test_options_list_what_the_rules_name():
    o = client.get("/api/options").json()
    cpu = next(f for f in o["fields"] if f["id"] == "cpu")
    assert [c["id"] for c in cpu["choices"]] == [c.model for c in CPUS]
    assert o["defaults"]["cpu"] == "9124" and o["defaults"]["riser"] == "9"
    for f in o["fields"]:
        assert o["defaults"][f["id"]] in [c["id"] for c in f["choices"]], f["id"]
