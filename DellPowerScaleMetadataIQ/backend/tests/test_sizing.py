"""The index sizing planner (TI-138): identities, defaults and the routes."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.sizing as sizing
from app.engine import LEDGER, fleet_baseline_minutes
from app.leveling import registry
from app.main import app
from app.models import SizingInputs
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

GRID = [
    SizingInputs(
        documents=d, bytes_per_document=b, replicas=r,
        target_shard_gb=t, headroom_percent=h,
    )
    for d in (100_000_000, sizing.DEFAULT_DOCUMENTS, 5_000_000_000)
    for b in (200, 500, 1_500)
    for r in (0, 1)
    for t in (10, 50)
    for h in (0, 25, 50)
]


def test_sizing_is_pure():
    assert_engine_is_pure(sizing, also_ban=["random"])


def test_documents_are_read_from_the_cluster_list():
    assert sizing.DEFAULT_DOCUMENTS == sum(c.entries_k for c in LEDGER) * 1000
    assert sizing.plan().inputs.documents == 1_610_000_000


@pytest.mark.parametrize("i", GRID)
def test_identities(i):
    p = sizing.plan(i)
    assert p.primary_bytes == i.documents * i.bytes_per_document
    exact = p.primary_bytes * (1 + i.replicas) / (1 - i.headroom_percent / 100)
    assert p.total_disk_bytes == pytest.approx(exact, abs=1)
    target = i.target_shard_gb * sizing.GB
    assert (p.primary_shards - 1) * target < p.primary_bytes <= p.primary_shards * target
    assert p.data_nodes_min == 1 + i.replicas
    assert p.disk_per_node_bytes * p.data_nodes_min >= p.total_disk_bytes
    for layout in p.layouts:
        assert layout.documents_per_shard * layout.shards >= i.documents


def test_the_figures_at_the_defaults():
    p = sizing.plan()
    assert p.primary_bytes == 805 * sizing.GB
    assert round(p.total_disk_bytes / 1e12, 1) == 2.1
    assert p.primary_shards == 17
    assert p.shards_for_document_guide == 9
    example, computed = p.layouts
    assert example.shards == 8
    assert example.documents_per_shard == 201_250_000
    assert round(example.bytes_per_shard / sizing.GB) == 101
    assert example.over_document_guide and example.over_target_size
    assert not computed.over_document_guide and not computed.over_target_size
    assert p.shard_document_cap == 2_147_483_519
    assert p.single_shard_cap_percent == 75.0
    assert p.paper_disk_bytes_per_document == 12.4
    assert p.rebuild_minutes == fleet_baseline_minutes() == 310


def test_a_range_is_shown_not_only_the_midpoint():
    rows = sizing.plan().ranges
    assert [r.bytes_per_document for r in rows] == [200, 500, 1_500]
    assert rows[0].total_disk_bytes < rows[1].total_disk_bytes < rows[2].total_disk_bytes


def test_get_and_post_agree():
    got = client.get("/api/sizing").json()
    posted = client.post("/api/sizing", json=got["inputs"]).json()
    assert got == posted
    q = client.get("/api/sizing?replicas=0&bytes_per_document=200").json()
    assert q["dataNodesMin"] == 1 and q["primaryBytes"] == 322 * sizing.GB


def test_out_of_range_inputs_are_refused():
    assert client.get("/api/sizing?bytes_per_document=50").status_code == 422
    assert client.get("/api/sizing?replicas=2").status_code == 422
    assert client.post("/api/sizing", json={"documents": 0}).status_code == 422


def test_planning_does_not_grow_the_level_registry():
    before = len(registry())
    for i in GRID:
        sizing.plan(i)
    assert len(registry()) == before


def test_prose_is_levelled():
    novice = client.get("/api/sizing?level=1").json()
    expert = client.get("/api/sizing?level=5").json()
    for key in ("intro", "estimateNote", "capNote", "guideNote", "hostsNote", "rebuildNote"):
        assert len(novice[key]) > len(expert[key]), key
