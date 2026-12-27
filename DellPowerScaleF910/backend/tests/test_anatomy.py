"""Geometry and data invariants for the PowerScale F910 map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import BAYS, F600_NODES, F910_DRIVES, F910_NODES
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _by_kind():
    out: dict[str, list] = {}
    for r in ANATOMY.regions:
        out.setdefault(r.kind, []).append(r)
    return out


def _covers(outer, inner) -> bool:
    return outer.x <= inner.x and inner.x + inner.w <= outer.x + outer.w


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_region_labels_unique():
    """Labels are what a screen reader and the legend announce."""
    labels = [r.label for r in ANATOMY.regions]
    assert len(labels) == len(set(labels))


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


def test_the_namespace_spans_both_pools_and_no_pool_does():
    """One file system over two pools, drawn: the namespace bar covers every
    node, and neither pool bar reaches the other pool's nodes."""
    ns = BY_ID["namespace"]
    nodes = [BY_ID[n] for n in (*F600_NODES, *F910_NODES)]
    assert all(_covers(ns, n) for n in nodes)
    pools = _by_kind()["pool"]
    assert len(pools) == 2
    for pool in pools:
        assert not all(_covers(pool, n) for n in nodes), f"{pool.id} spans both pools"


def test_each_pool_bar_sits_over_its_own_nodes_and_no_others():
    """Nodes of different classes never share a pool, in the drawing too."""
    membership = {"pool-f600": F600_NODES, "pool-f910": F910_NODES}
    for pool_id, members in membership.items():
        pool = BY_ID[pool_id]
        for node in _by_kind()["node"]:
            under = _covers(pool, node)
            assert under == (node.id in members), (pool_id, node.id)
            if under:
                assert node.y >= pool.y + pool.h, f"{node.id} not beneath {pool_id}"
    assert len(F910_NODES) >= 3 and len(F600_NODES) >= 3, "a drawn pool below the minimum"


def test_the_policy_sits_between_the_pools():
    policy = BY_ID["smartpools"]
    assert BY_ID["pool-f600"].x + BY_ID["pool-f600"].w <= policy.x
    assert policy.x + policy.w <= BY_ID["pool-f910"].x


def test_nodes_of_one_model_are_drawn_alike_and_the_2u_node_is_taller():
    f600 = [BY_ID[n] for n in F600_NODES]
    f910 = [BY_ID[n] for n in F910_NODES]
    for group in (f600, f910):
        assert len({(n.w, n.h, n.y) for n in group}) == 1
    assert f910[0].h > f600[0].h


def test_the_opened_node_has_twenty_four_identical_bays_in_one_row():
    bays = _by_kind()["bay"]
    assert [b.id for b in bays] == BAYS and len(bays) == F910_DRIVES == 24
    assert len({(b.w, b.h, b.y) for b in bays}) == 1
    xs = [b.x for b in bays]
    assert xs == sorted(xs)
    chassis = BY_ID["chassis"]
    for part in (*bays, BY_ID["cpu"], BY_ID["memory"], BY_ID["journal"],
                 BY_ID["psu"], BY_ID["nic-front"], BY_ID["nic-back"]):
        assert part.y >= chassis.y + chassis.h, f"{part.id} not inside the opened node"
        assert _covers(chassis, part), f"{part.id} outside the chassis width"


def test_the_cluster_is_drawn_above_the_opened_node():
    top = [BY_ID[i] for i in ("namespace", "pool-f600", "pool-f910", "backend", *F910_NODES)]
    assert max(r.y + r.h for r in top) <= BY_ID["chassis"].y


def test_the_r760_lineage_is_named_and_linked():
    assert "PowerEdge R760" in BY_ID["chassis"].description
    assert any("R760" in s.value for s in ANATOMY.stats)
    linked = {t.directory for t in ANATOMY.related}
    assert linked == {"DellPowerEdgeR760", "DellPowerScale"}


def test_related_twins_are_registered_on_those_ports():
    import json
    import pathlib

    index = pathlib.Path(__file__).resolve().parents[3] / "components.json"
    by_name = {c["name"]: c for c in json.loads(index.read_text())["components"]}
    for link in ANATOMY.related:
        assert by_name[link.directory]["frontendPort"] == link.port, link.directory


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_no_photographs_ship():
    """None are licensed for this product; the fields stay empty."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_every_cited_source_is_recorded_in_sources_json():
    import json
    import pathlib

    recorded = json.loads(
        (pathlib.Path(__file__).resolve().parents[2] / "sources.json").read_text()
    )
    by_url = {e["url"]: e for e in recorded}
    for s in ANATOMY.sources:
        assert s.url in by_url, s.url
        entry = by_url[s.url]
        assert entry["howRead"] in ("opened", "summarised") and entry["supports"], s.url
        assert s.url.startswith("https://www.dell.com/"), "primary sources only"


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
