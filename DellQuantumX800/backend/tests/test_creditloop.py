"""Credits in flight from cable length (DCI-250)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import creditloop as cl
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from twinkit.testing import assert_engine_is_pure


def test_module_is_pure():
    assert_engine_is_pure(cl)


# Length, round trip ns, KiB in flight, held share, ceiling %: worked by hand
# from 100 bytes/ns, 4.9 ns/m each way, 200 ns and a 96 KiB buffer.
@pytest.mark.parametrize("length, rtt, kib, held, cap", [
    (2, 219.6, 21.4, 0.223, 100),
    (5, 249.0, 24.3, 0.253, 100),
    (30, 494.0, 48.2, 0.503, 100),
    (50, 690.0, 67.4, 0.702, 100),
    (100, 1180.0, 115.2, 1.2, 83.3),
    (500, 5100.0, 498.0, 5.188, 19.3),
    (2000, 19800.0, 1933.6, 20.142, 5.0),
])
def test_the_table(length, rtt, kib, held, cap):
    r = cl.row(length)
    assert r.round_trip_ns == pytest.approx(rtt, abs=0.05)
    assert r.in_flight_kib == pytest.approx(kib, abs=0.06)
    assert r.held_share == pytest.approx(held, abs=0.001)
    assert r.ceiling_percent == pytest.approx(cap, abs=0.06)


def test_the_ceiling_is_the_line_rate_exactly_while_the_buffer_covers_the_loop():
    for r in cl.credit_loop().rows:
        assert (r.ceiling_percent == 100) == (r.held_share <= 1), r.length_m
        if r.held_share > 1:
            assert r.ceiling_percent / 100 * r.held_share == pytest.approx(1, rel=0.02)


def test_held_share_rises_with_length_and_processing_dominates_short_cables():
    rows = cl.credit_loop().rows
    held = [r.held_share for r in rows]
    assert held == sorted(set(held))
    assert next(r for r in rows if r.length_m == 5).processing_percent > 75
    assert rows[-1].processing_percent < 2


def test_the_tour_bounds_the_length_where_credit_runs_out():
    assert cl.row(70).ceiling_percent == 100
    assert cl.row(80).ceiling_percent < 100


def test_a_spine_link_holds_more_than_a_rack_link_at_equal_load():
    length = {c.b: c.length_m for c in ANATOMY.link_classes}
    assert all(c.basis == "estimate" for c in ANATOMY.link_classes)
    for load in range(10, 101, 10):
        assert cl.free_share(load, length["leaf"]) < cl.free_share(load, length["endpoint"])
    assert cl.free_share(100, length["leaf"]) == 0.5


def test_the_ledger_is_computed_from_length_and_load():
    kind = {r.id: r.kind for r in ANATOMY.regions}
    length = {c.b: c.length_m for c in ANATOMY.link_classes}
    for s in simulate():
        for l in s.link_states:
            if l.credit_fill > 0:
                assert l.credit_fill == cl.free_share(l.load_percent, length[kind[l.b]])


def test_estimates_are_labelled_and_the_note_is_leveled():
    client = TestClient(api)
    body = client.get("/api/creditloop").json()
    basis = {c["label"]: c["basis"] for c in body["constants"]}
    assert basis["Receive buffer"] == basis["Processing, both ends"] == "estimate"
    notes = {client.get(f"/api/creditloop?level={n}").json()["note"] for n in (1, 3, 5)}
    assert len(notes) == 3
