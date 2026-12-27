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
    assert (r.cpu, r.slot, r.gpu == "yes", r.card, r.psus, r.psu_type, r.outlet_v, r.altitude_m, r.slopes) == tuple(DEFAULT_BUILD)


@pytest.mark.parametrize("build", [{}, {"cpu": "6357P", "slot": "riser"}, {"psuType": "700-titanium"},
                                   {"gpu": "yes", "slot": "none"}, {"altitudeM": 3048, "slopes": "guide"}])
@pytest.mark.parametrize("level", [1, 3, 5])
def test_get_and_post_answer_the_same_build_identically(build, level):
    query = "&".join(f"{k}={v}" for k, v in build.items())
    got = client.get(f"/api/closet?level={level}&{query}")
    posted = client.post(f"/api/closet?level={level}", json=build)
    assert got.status_code == posted.status_code == 200
    assert got.json() == posted.json()


@pytest.mark.parametrize("body", [{"cpu": "6999P"}, {"slot": "both"}, {"gpu": "maybe"}, {"card": "x"},
                                  {"psus": 3}, {"psuType": "1100"}, {"outletV": 100}, {"altitudeM": 3049},
                                  {"altitudeM": -1}, {"slopes": "mine"}])
def test_unknown_ids_are_a_404_not_a_guess(body):
    assert client.post("/api/closet", json=body).status_code == 404


def test_options_list_what_the_rules_name():
    o = client.get("/api/options").json()
    cpu = next(f for f in o["fields"] if f["id"] == "cpu")
    assert [c["id"] for c in cpu["choices"]] == [c.model for c in CPUS]
    assert o["defaults"]["cpu"] == "6377P"
    for f in o["fields"]:
        assert o["defaults"][f["id"]] in [c["id"] for c in f["choices"]], f["id"]
    for f in o["fields"]:
        for choice in f["choices"]:
            body = {**o["defaults"], f["id"]: choice["id"]}
            assert client.post("/api/closet", json=body).status_code == 200, (f["id"], choice["id"])
