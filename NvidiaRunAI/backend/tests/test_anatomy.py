"""Geometry/data invariants for the NVIDIA Run:ai map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import GPUS_PER_NODE, NODES, POOL_GPUS, QUOTAS
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
DECLARED_KINDS = {"controlplane", "scheduler", "department", "project", "queue"}
SUPPLY_KINDS = {"pool", "node", "storage"}


def _of(*kinds: str):
    return [r for r in ANATOMY.regions if r.kind in kinds]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _inside_x(inner, outer) -> bool:
    return outer.x <= inner.x and inner.x + inner.w <= outer.x + outer.w + 1e-9


def _project(pid: str):
    return next(r for r in ANATOMY.regions if r.id == f"project-{pid}")


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS
    assert DECLARED_KINDS | SUPPLY_KINDS == EXPECTED_KINDS


def test_counts_per_kind():
    for kind in ("controlplane", "scheduler", "department", "pool", "storage"):
        _one(kind)
    assert len(_of("project")) == len(QUOTAS) == 3
    assert len(_of("queue")) == 3
    assert len(_of("node")) == NODES == 4
    assert {r.id for r in _of("project")} == {f"project-{p}" for p in QUOTAS}
    assert {r.id for r in _of("queue")} == {f"queue-{p}" for p in QUOTAS}


def test_there_is_one_pool_and_it_spans_every_project():
    """The geometry of the one idea: every project draws from the same
    band. A static partition would need one box per project here."""
    pool = _one("pool")
    for p in _of("project"):
        assert _inside_x(p, pool), p.id
    for n in _of("node"):
        assert _inside_x(n, pool), n.id
    # Besides the pool, only the department and the storage reach across
    # all three projects; no project, queue or node does.
    spanning = {
        r.id for r in ANATOMY.regions
        if all(_inside_x(p, r) for p in _of("project"))
    }
    assert spanning == {"node-pool", "dept-research", "checkpoint-store"}


def test_no_fence_is_drawn_where_the_quotas_are():
    """Four nodes for three projects, and no node boundary under a project
    boundary: nothing on the map suggests a node belongs to a project."""
    projects, nodes = _of("project"), _of("node")
    assert len(nodes) != len(projects)
    lo = min(p.x for p in projects)
    hi = max(p.x + p.w for p in projects)
    project_edges = {e for p in projects for e in (p.x, p.x + p.w)} - {lo, hi}
    node_edges = {e for n in nodes for e in (n.x, n.x + n.w)}
    assert project_edges and not (project_edges & node_edges)
    # And no node has the footprint of a project.
    assert not {(n.x, n.w) for n in nodes} & {(p.x, p.w) for p in projects}


def test_a_project_is_drawn_as_wide_as_its_quota():
    """The quota is a width at the top of the map, in proportion: 12:12:8."""
    total_w = sum(_project(p).w for p in QUOTAS)
    for pid, quota in QUOTAS.items():
        assert abs(_project(pid).w / total_w - quota / POOL_GPUS) < 1e-9, pid


def test_the_quotas_add_up_to_the_pool_that_is_drawn():
    assert sum(QUOTAS.values()) == POOL_GPUS == len(_of("node")) * GPUS_PER_NODE


def test_nodes_are_identical_and_in_one_row():
    nodes = sorted(_of("node"), key=lambda r: r.x)
    assert len({(n.w, n.h, n.y) for n in nodes}) == 1
    for a, b in zip(nodes, nodes[1:]):
        assert a.x + a.w < b.x


def test_each_queue_sits_directly_under_its_project():
    for pid in QUOTAS:
        project = _project(pid)
        queue = next(r for r in ANATOMY.regions if r.id == f"queue-{pid}")
        assert (queue.x, queue.w) == (project.x, project.w)
        assert project.y + project.h <= queue.y


def test_nothing_stands_between_the_queues_and_the_pool():
    """A workload leaves its queue and lands in the shared pool: there is no
    per-project layer in between."""
    pool = _one("pool")
    queue_bottom = max(q.y + q.h for q in _of("queue"))
    assert queue_bottom <= pool.y
    between = [
        r for r in ANATOMY.regions
        if r.y >= queue_bottom and r.y + r.h <= pool.y
    ]
    assert between == []
    node_top = min(n.y for n in _of("node"))
    assert pool.y + pool.h <= node_top
    assert not [r for r in ANATOMY.regions if pool.y + pool.h <= r.y and r.y + r.h <= node_top]


def test_the_map_reads_declaration_over_supply():
    """Control plane and scheduler on top, then the department, projects and
    queues; the pool, its nodes and the checkpoint storage below."""
    order = ["controlplane", "department", "project", "queue", "pool", "node", "storage"]
    for upper, lower in zip(order, order[1:]):
        assert max(r.y + r.h for r in _of(upper)) <= min(r.y for r in _of(lower)), (upper, lower)
    assert _one("scheduler").y == _one("controlplane").y
    assert _one("controlplane").x + _one("controlplane").w <= _one("scheduler").x


def test_the_department_spans_its_projects():
    dept = _one("department")
    for p in _of("project"):
        assert _inside_x(p, dept), p.id


def test_storage_underlies_every_node():
    store = _one("storage")
    for n in _of("node"):
        assert _inside_x(n, store), n.id


def test_photos_are_local_and_credited_and_sources_present():
    assert ANATOMY.photo is None
    # Region photographs come through the image pipeline (images.json,
    # photos.lock.json): local files, always credited.
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.credit.strip(), r.id
    assert len(ANATOMY.sources) >= 6
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)


def test_the_open_source_status_is_stated_with_its_dates():
    text = " ".join(s.value for s in ANATOMY.stats)
    assert "Apache 2.0" in text and "April 1, 2025" in text
    assert "October 13, 2026" in text
    assert "illustrative" in text
