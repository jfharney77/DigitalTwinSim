"""TI-069: what the joins move between workers."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.exchange as ex
from app.engine import LEDGER, simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def options(join):
    return {o.plan: o for o in join.options}


def test_the_module_is_pure():
    assert_engine_is_pure(ex)


def test_the_inputs_come_from_the_trace():
    one, two = ex.join_inputs()
    moved = {row.id: row for row in LEDGER}
    assert one["probe_gb"] == moved["orders"].moved_gb == 48
    assert one["build_gb"] == moved["customers"].moved_gb == 0.32
    assert two["build_rows_m"] == moved["returns"].rows_kept_by_engine_m == 60
    assert two["build_gb"] == 9
    assert two["probe_rows_m"] == 400


def test_the_first_join():
    first = ex.answer().joins[0]
    o = options(first)
    assert o["partitioned"].sent_gb == pytest.approx(0.75 * 48.32)
    assert o["broadcast"].sent_gb == pytest.approx(3 * 0.32)
    assert o["broadcast"].sent_gb <= 1.3
    assert o["broadcast"].memory_per_worker_gb == 0.32
    assert o["partitioned"].memory_per_worker_gb == 0.08


@pytest.mark.parametrize("workers", [1, 2, 4, 16, 200])
def test_broadcast_memory_is_the_build_side_whatever_the_cluster(workers):
    for j in ex.answer(workers=workers).joins:
        assert options(j)["broadcast"].memory_per_worker_gb == j.build_gb


def test_one_worker_sends_nothing():
    for j in ex.answer(workers=1).joins:
        assert [o.sent_gb for o in j.options] == [0, 0]


@pytest.mark.parametrize("workers", range(2, 40))
def test_broadcast_wins_exactly_when_w_builds_are_smaller_than_both_sides(workers):
    for probe, build in ((48, 0.32), (12.8, 9), (10, 1), (3, 3), (100, 7)):
        if workers * build == pytest.approx(probe + build):
            continue
        wins = ex.broadcast_sent(build, workers) < ex.partitioned_sent(probe, build, workers)
        assert wins == (workers * build < probe + build)


def test_the_default_is_what_the_broadcast_cap_leaves():
    a = ex.answer()
    assert [j.used for j in a.joins] == ["partitioned", "partitioned"]
    assert all(j.over_broadcast_cap for j in a.joins)
    assert a.moved_between_workers_gb == pytest.approx(36.24 + 16.35)


def test_broadcasting_the_small_side_pays_and_the_big_one_does_not():
    one = ex.answer({"customers": "broadcast"}).moved_between_workers_gb
    both = ex.answer({"customers": "broadcast", "returns": "broadcast"})
    assert one == pytest.approx(0.96 + 16.35)
    assert both.moved_between_workers_gb == pytest.approx(0.96 + 27)
    assert both.moved_between_workers_gb > one


def test_a_broadcast_over_the_limit_is_refused():
    a = ex.answer({"returns": "broadcast"}, limit_gb=8)
    second = a.joins[1]
    assert second.refused and second.used == "partitioned" and a.fits
    assert a.moved_between_workers_gb == ex.answer().moved_between_workers_gb
    assert not ex.answer(limit_gb=1).fits  # 9 GB over 4 workers is 2.25 GB


def test_the_source_ledger_never_moves():
    before = simulate()
    for asked in ({}, {"customers": "broadcast", "returns": "broadcast"}):
        assert ex.answer(asked).moved_from_sources_gb == 138.32
    assert simulate() == before
    assert before[-1].moved_to_engine_gb == 138.32
    assert all(s.copied_to_warehouse_gb == 0 for s in before)


def test_the_route():
    body = client.get("/api/exchange").json()
    assert body["movedBetweenWorkersGb"] == 52.59
    assert body["memoryLimitGb"] == 19.2
    body = client.get("/api/exchange?customers=broadcast&limit_gb=8&level=1").json()
    assert body["movedBetweenWorkersGb"] == 17.31
    assert body["note"] != client.get("/api/exchange").json()["note"]
    assert client.get("/api/exchange?customers=shuffle").status_code == 422
