"""The HTTP layer: the GET and POST forms of /api/cooling answer the same
order identically, unknown ids are a 404, and /api/options lists exactly what
the tables name."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.matrix import ASHRAE_IDS, CHASSIS_IDS, CPUS, DEFAULT_ASHRAE, DEFAULT_CHASSIS, DEFAULT_CPU
from app.models import OrderRequest

client = TestClient(app)


def test_the_request_model_defaults_are_the_default_order():
    o = OrderRequest()
    assert (o.cpu, o.chassis, o.ashrae) == (DEFAULT_CPU, DEFAULT_CHASSIS, DEFAULT_ASHRAE)


@pytest.mark.parametrize(
    "order",
    [("9755", "10x25", "A2"), ("9015", "10x25", "A2"), ("9355", "10x25", "A3"), ("9455", "no-bp", "A2")],
)
@pytest.mark.parametrize("level", [1, 3, 5])
def test_get_and_post_answer_the_same_order_identically(order, level):
    cpu, chassis, ashrae = order
    got = client.get(f"/api/cooling?level={level}&cpu={cpu}&chassis={chassis}&ashrae={ashrae}")
    posted = client.post(f"/api/cooling?level={level}", json={"cpu": cpu, "chassis": chassis, "ashrae": ashrae})
    assert got.status_code == posted.status_code == 200
    assert got.json() == posted.json()


def test_the_default_get_is_the_default_order():
    assert client.get("/api/cooling").json() == client.post("/api/cooling", json={}).json()


@pytest.mark.parametrize("body", [{"cpu": "9999"}, {"chassis": "24x25"}, {"ashrae": "A1"}])
def test_unknown_ids_are_a_404_not_a_guess(body):
    assert client.post("/api/cooling", json=body).status_code == 404
    query = "&".join(f"{k}={v}" for k, v in body.items())
    assert client.get(f"/api/cooling?{query}").status_code == 404


def test_options_list_what_the_tables_name():
    o = client.get("/api/options").json()
    assert [c["model"] for c in o["cpus"]] == [c.model for c in CPUS]
    assert [c["id"] for c in o["chassis"]] == list(CHASSIS_IDS)
    assert [c["id"] for c in o["classes"]] == list(ASHRAE_IDS)
    assert sum(not c["inMatrix"] for c in o["cpus"]) == 2
    assert o["storeHeatsinkLineWatts"] == 240


def test_every_use_case_names_an_order_the_trace_page_can_open():
    from app.usecases import ORDERS

    for case in client.get("/api/usecases").json():
        o = case["order"]
        assert (o["cpu"], o["chassis"], o["ashrae"]) == ORDERS[case["id"]]
        assert client.post("/api/cooling", json=o).status_code == 200
