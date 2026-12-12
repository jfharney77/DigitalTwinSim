"""The HTTP layer: GET and POST answer the same build identically, unknown
ids are a 404, and /api/options lists exactly what the rules name."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import BuildRequest
from app.rules import CONFIG_IDS, ROOMS_C, TDPS, Build

client = TestClient(app)


def test_the_request_defaults_are_the_engine_default():
    assert BuildRequest().model_dump() == Build()._asdict()


@pytest.mark.parametrize("query", ["", "tdp=185&config=cfg2&room_c=45", "config=cfg3&gpu=a2&room_c=30", "rear=false&room_c=40"])
@pytest.mark.parametrize("level", [1, 3, 5])
def test_get_and_post_agree(query, level):
    params = dict(p.split("=") for p in query.split("&") if p)
    body = {("dimmGb" if k == "dimm_gb" else "roomC" if k == "room_c" else k):
            (v == "true" if v in ("true", "false") else int(v) if v.isdigit() else v)
            for k, v in params.items()}
    got = client.get(f"/api/airflow?level={level}&{query}")
    posted = client.post(f"/api/airflow?level={level}", json=body)
    assert got.status_code == posted.status_code == 200
    assert got.json() == posted.json()


@pytest.mark.parametrize("body", [{"tdp": 205}, {"config": "cfg4"}, {"gpu": "h100"}, {"roomC": 50}, {"psus": 3}])
def test_unknown_ids_are_a_404(body):
    assert client.post("/api/airflow", json=body).status_code == 404


def test_options_list_what_the_rules_name():
    o = client.get("/api/options").json()
    assert o["tdps"] == list(TDPS)
    assert [c["id"] for c in o["configs"]] == list(CONFIG_IDS)
    assert o["roomsC"] == list(ROOMS_C)


def test_every_use_case_opens_a_build_the_page_can_play():
    from app.usecases import BUILDS

    for case in client.get("/api/usecases").json():
        assert case["build"] == BuildRequest(**BUILDS[case["id"]]._asdict()).model_dump(by_alias=True)
        assert client.post("/api/airflow", json=case["build"]).status_code == 200
