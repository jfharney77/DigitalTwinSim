"""Usable cores against memory per core (TI-126)."""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from app.capacity import (
    DIMM_BASE_GB,
    GRACE_NODES,
    capacity,
    crossover,
    dimm_nodes,
    rack_cores,
    usable_cores,
)
from app.engine import CF_NODES, CORES, NODES
from app.main import app


def _row(c, g):
    return next(r for r in c.rows if r.gb_per_core == g)


def test_node_counts_are_the_engines():
    assert GRACE_NODES == NODES == 33
    assert dimm_nodes(DIMM_BASE_GB, 0.0) == CF_NODES == 27


def test_at_3_gb_a_core_the_racks_are_the_traces():
    c = capacity()
    assert (_row(c, 3.0).grace[1], _row(c, 3.0).dimm) == (4752, 3888)


def test_crossover_for_480_gb_is_4_07_with_free_dimm_capacity():
    cross = crossover(480, 33, 960, 27)
    assert cross == Fraction(480, 118)
    assert round(float(cross), 2) == 4.07
    assert rack_cores(cross, 480, 33) == 33 * 118 >= 3888
    just_above = cross + Fraction(1, 10_000)
    assert rack_cores(just_above, 480, 33) == 3861 < rack_cores(just_above, 960, 27)


def test_960_gb_keeps_every_core_to_960_over_144():
    edge = Fraction(960, CORES)  # 6.666...
    assert rack_cores(edge, 960, 33) == 4752
    assert rack_cores(6.66, 960, 33) == 4752
    # Floored, so the rounded figure 6.67 is already one core short a node.
    assert rack_cores(6.67, 960, 33) == 33 * 143


def test_dimm_usable_cores_never_exceed_144_a_node():
    for gb in (480, 960, 1920, 5120):
        for t in range(1, 200):
            assert usable_cores(gb, Fraction(t, 10)) <= CORES


def test_the_same_capacity_and_fewer_nodes_never_wins():
    assert crossover(480, 33, 480, 27) is None
    assert crossover(960, 33, 960, 27) is None
    c = capacity(960, 0.0)
    assert [o.crossover_gb_per_core for o in c.options] == [2.034, 4.068, None]
    assert "never has fewer" in capacity(480, 0.0).verdict


def test_watts_per_added_gb_cost_dimm_nodes_and_move_the_crossover():
    counts = [dimm_nodes(960, w) for w in (0.0, 0.1, 0.2, 0.3)]
    assert counts == [27, 25, 24, 22]
    assert dimm_nodes(480, 0.3) == 27  # nothing added, nothing charged
    crosses = [crossover(480, 33, 960, n) for n in counts]
    assert crosses == sorted(crosses) and crosses[0] < crosses[-1]


@pytest.mark.parametrize("gb", [480, 960, 1920])
@pytest.mark.parametrize("w", [0.0, 0.3])
def test_the_crossover_is_the_first_point_grace_is_behind(gb, w):
    n = dimm_nodes(gb, w)
    for grace in (240, 480, 960):
        cross = crossover(grace, 33, gb, n)
        for t in range(1, 1500):
            g = Fraction(t, 100)
            behind = rack_cores(g, grace, 33) < rack_cores(g, gb, n)
            if cross is None or g <= cross:
                assert not behind, (grace, g)
        if cross is not None:
            g = cross + Fraction(1, 100_000)
            assert rack_cores(g, grace, 33) < rack_cores(g, gb, n)


def test_route_is_leveled_and_bounded():
    client = TestClient(app)
    plain = client.get("/api/capacity").json()
    assert plain["dimm"] == client.get("/api/capacity?dimmGb=960&wPerGb=0").json()["dimm"]
    assert client.get("/api/capacity?level=1").json()["verdict"] != plain["verdict"]
    assert client.get("/api/capacity?dimmGb=240").status_code == 422
    assert client.get("/api/capacity?wPerGb=2").status_code == 422
