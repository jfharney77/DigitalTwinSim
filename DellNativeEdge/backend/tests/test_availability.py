"""DCI-210: two nodes and a witness across 400 sites."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import availability as av
from app.main import app


def _rows(result):
    return {c.id: c for c in result.cases + result.causes}


def test_module_is_pure():
    assert_engine_is_pure(av)


def test_the_worked_table():
    r = _rows(av.build())
    assert round(r["one-node"].down_fraction, 6) == 7.19e-4
    assert round(r["one-node"].hours_per_site, 1) == 6.3
    assert round(r["one-node"].site_hours) == 2521
    assert round(r["two-witness"].down_fraction, 8) == 1.96e-6
    assert round(r["two-witness"].hours_per_site, 3) == 0.017
    assert round(r["two-witness"].site_hours, 1) == 6.9
    assert round(r["both-down"].site_hours, 1) == 1.8
    assert round(r["witness-unreachable"].site_hours, 1) == 5.0


def test_one_node_and_two_with_a_witness_differ_by_more_than_300x():
    r = _rows(av.build())
    assert r["one-node"].site_hours / r["two-witness"].site_hours > 300


def test_two_nodes_without_a_witness_are_worse_than_one():
    r = _rows(av.build())
    assert r["two-no-witness"].site_hours > 1.9 * r["one-node"].site_hours


def test_chain_against_first_order_and_causes_sum():
    r = av.build()
    down = _rows(r)["two-witness"].down_fraction
    assert abs(r.first_order_down - down) / down < 0.01
    assert abs(sum(c.down_fraction for c in r.causes) - down) < 1e-15
    pi = av.site_chain(100_000, 72, 0.999, 4)
    assert abs(sum(pi.values()) - 1) < 1e-12 and min(pi.values()) > 0


def test_outage_length_does_not_move_the_steady_state():
    a = _rows(av.build(witness_mttr_h=1))["two-witness"].down_fraction
    b = _rows(av.build(witness_mttr_h=48))["two-witness"].down_fraction
    assert abs(a - b) / a < 1e-6


def test_the_levers():
    hours = {x.id: x.site_hours for x in av.build().levers}
    assert round(hours["base"], 1) == 6.9
    assert round(hours["link"], 1) == 2.3
    assert round(hours["repair-third"], 1) == 1.9  # 72 h -> 24 h
    assert round(hours["mtbf-half"], 1) == 17.3
    # The order the README states: a ten-times-better link beats halving the
    # repair time, and loses to cutting it to a third.
    assert hours["repair-third"] < hours["link"] < hours["repair-half"] < hours["base"]


def test_most_of_what_is_left_is_the_witness():
    r = _rows(av.build())
    assert 0.70 < r["witness-unreachable"].down_fraction / r["two-witness"].down_fraction < 0.76


def test_fleet_side():
    r = av.build()
    assert round(r.repair_visits_per_year) == 70
    assert 4_900 < r.exposed_site_hours < 5_100


def test_endpoints():
    client = TestClient(app)
    got = client.get("/api/availability").json()
    assert client.post("/api/availability", json={}).json() == got
    assert len(got["sources"]) == 3
    assert "2 of 3" in got["quorumRule"]
    assert client.get("/api/availability", params={"witnessAvailability": 1}).status_code == 422
    assert client.get("/api/availability?level=1").json()["useCaseNote"] != got["useCaseNote"]
