"""The HTTP layer: GET and POST answer the same build identically, unknown
ids are a 404, and /api/options lists exactly what the rules name."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import BuildRequest
from app.rules import CONFIGS, DEFAULT_BUILD, TDPS

client = TestClient(app)


def test_the_request_model_defaults_are_the_default_build():
    r = BuildRequest()
    assert (r.config, r.tdp, r.altitude_m) == tuple(DEFAULT_BUILD)


@pytest.mark.parametrize("build", [{}, {"tdp": 165, "altitudeM": 1600}, {"config": "none", "tdp": 125},
                                   {"config": "4x35", "tdp": 225}])
@pytest.mark.parametrize("level", [1, 3, 5])
def test_get_and_post_answer_the_same_build_identically(build, level):
    query = "&".join(f"{k}={v}" for k, v in build.items())
    got = client.get(f"/api/climb?level={level}&{query}")
    posted = client.post(f"/api/climb?level={level}", json=build)
    assert got.status_code == posted.status_code == 200
    assert got.json() == posted.json()


@pytest.mark.parametrize("body", [{"config": "12x35"}, {"tdp": 140}, {"altitudeM": 3049}, {"altitudeM": -1}])
def test_unknown_ids_are_a_404_not_a_guess(body):
    assert client.post("/api/climb", json=body).status_code == 404


def test_options_list_what_the_rules_name():
    o = client.get("/api/options").json()
    fields = {f["id"]: [c["id"] for c in f["choices"]] for f in o["fields"]}
    assert fields["config"] == [c.id for c in CONFIGS] and fields["tdp"] == [str(t) for t in TDPS]
    for f in o["fields"]:
        assert o["defaults"][f["id"]] in fields[f["id"]], f["id"]
        for choice in fields[f["id"]]:
            assert client.post("/api/climb", json={**o["defaults"], f["id"]: choice}).status_code == 200
