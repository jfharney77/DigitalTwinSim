"""Mixture-of-experts all-to-all on the mesh (app/alltoall.py, DCI-270)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import alltoall
from app.alltoall import ALLTOALL, SKEWS, mesh_seconds, switch_seconds, table, traffic
from app.engine import GPU_FABRIC_GBPS, LINK_GBPS
from app.main import app

EXPECTED = {
    "permutation": [(1.63, 1.63, 1.0), (2.77, 1.65, 1.68), (4.48, 1.69, 2.66),
                    (7.32, 1.74, 4.2), (13.02, 1.86, 7.0)],
    "hot_expert": [(1.63, 1.63, 1.0), (2.77, 2.77, 1.0), (4.48, 4.48, 1.0),
                   (7.32, 7.32, 1.0), (13.02, 13.02, 1.0)],
}


def test_the_table():
    assert {p.id: [(c.mesh_ms, c.switch_ms, c.ratio) for c in p.cases] for p in table()} == EXPECTED


@pytest.mark.parametrize("kind", ["uniform", "permutation", "hot_expert"])
@pytest.mark.parametrize("s", SKEWS)
def test_every_gpu_accounts_for_all_its_bytes(kind, s):
    assert [sum(row) for row in traffic(kind, s, 5e8)] == pytest.approx([5e8] * 8)


def test_uniform_traffic_costs_the_same_on_both():
    t = traffic("uniform", 0.7)
    assert mesh_seconds(t) == pytest.approx(switch_seconds(t))


@pytest.mark.parametrize("s", [0.0, 0.03, 0.4, 0.77, 1.0])
def test_a_hot_expert_costs_the_mesh_nothing_extra(s):
    t = traffic("hot_expert", s)
    assert mesh_seconds(t) == pytest.approx(switch_seconds(t))


def test_hot_pairs_are_balanced_per_gpu_and_still_reach_seven_times():
    t = traffic("permutation", 1.0)
    assert len({round(sum(row)) for row in t} | {round(sum(c)) for c in zip(*t)}) == 1
    assert mesh_seconds(t) / switch_seconds(t) == pytest.approx(GPU_FABRIC_GBPS / LINK_GBPS) == 7


def test_ratios_do_not_depend_on_the_bytes():
    ratios = [[[c.ratio for c in p.cases] for p in table(b)] for b in (1e6, 1e9, 3e11)]
    assert ratios[0] == ratios[1] == ratios[2]


def test_bad_input_is_refused():
    for kind, s in (("ring", 0.5), ("permutation", 1.1), ("permutation", -0.1)):
        with pytest.raises(ValueError):
            traffic(kind, s)


def test_the_module_is_pure():
    assert_engine_is_pure(alltoall)


def test_the_endpoint_names_the_switch_as_hypothetical_at_every_level():
    client = TestClient(app)
    for level in range(1, 6):
        body = client.get(f"/api/alltoall?level={level}").json()
        assert "imaginary" in body["assumption"] or "hypothetical" in body["assumption"]
        assert len(body["patterns"]) == 2
    assert client.get("/api/alltoall").json() == ALLTOALL.model_dump(by_alias=True)
