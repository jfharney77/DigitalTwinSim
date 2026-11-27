"""Geometry/data invariants for the SmartFabric Manager map."""

from typing import get_args

from app.anatomy import ANATOMY, LEAVES, RACKS, SPINES
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PIPELINE = ("blueprint", "intent", "derive", "validate", "deploy", "monitor")
MANAGER_KINDS = {*PIPELINE, "integration"}
FABRIC_KINDS = {"spine", "leaf", "endpoint"}
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(*kinds: str):
    return [r for r in ANATOMY.regions if r.kind in kinds]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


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


def test_counts_per_kind():
    for kind in ("intent", "derive", "validate", "deploy", "monitor", "integration", "mgmtnet"):
        _one(kind)
    assert len(_of("blueprint")) == 2
    assert [r.id for r in _of("spine")] == list(SPINES)
    assert [r.id for r in _of("leaf")] == list(LEAVES)
    assert [r.id for r in _of("endpoint")] == list(RACKS)


def test_the_manager_is_left_of_the_management_network_and_the_fabric_right():
    """The one boundary the map is drawn around. Everything the manager is
    lies strictly on one side of the out-of-band network and everything that
    forwards a packet strictly on the other."""
    oob = _one("mgmtnet")
    for r in _of(*MANAGER_KINDS):
        assert r.x + r.w < oob.x, r.id
    for r in _of(*FABRIC_KINDS):
        assert r.x > oob.x + oob.w, r.id


def test_nothing_of_the_manager_sits_in_a_packets_path():
    """The data path is rack to leaf to spine and back. No region that is
    not a switch or a rack intersects the box that holds them, so there is
    nothing for a packet to pass through but the fabric."""
    fabric = _of(*FABRIC_KINDS)
    x0 = min(r.x for r in fabric)
    y0 = min(r.y for r in fabric)
    x1 = max(r.x + r.w for r in fabric)
    y1 = max(r.y + r.h for r in fabric)
    for r in ANATOMY.regions:
        if r.kind in FABRIC_KINDS:
            continue
        outside = r.x + r.w <= x0 or r.x >= x1 or r.y + r.h <= y0 or r.y >= y1
        assert outside, f"{r.id} is drawn inside the fabric"


def test_the_management_network_spans_every_switch_and_stops_above_the_racks():
    """The manager's road reaches both switch tiers. It does not reach the
    servers: those are taken from the blueprint, and their own management
    belongs to another console."""
    oob = _one("mgmtnet")
    for r in _of("spine", "leaf"):
        assert oob.y <= r.y and r.y + r.h <= oob.y + oob.h, r.id
    for r in _of("endpoint"):
        assert oob.y + oob.h <= r.y, r.id
    # It is a strip, not a tier: taller than it is wide, and narrower than
    # any switch.
    assert oob.h > 4 * oob.w
    assert oob.w < min(r.w for r in _of("spine", "leaf"))


def test_the_pipeline_reads_top_to_bottom_and_validation_is_above_deployment():
    """The manager's column is the order a fabric is made in. The check is
    drawn before the push."""
    rows = [max(r.y + r.h for r in _of(kind)) for kind in PIPELINE]
    tops = [min(r.y for r in _of(kind)) for kind in PIPELINE]
    for (kind, bottom), top in zip(zip(PIPELINE, rows), tops[1:]):
        assert bottom <= top, f"{kind} is not above the next stage"
    validate, deploy = _one("validate"), _one("deploy")
    assert validate.y + validate.h <= deploy.y
    # Validation is the largest stage of the pipeline: it is where the time goes.
    stages = _of("intent", "derive", "validate", "deploy")
    assert max(stages, key=lambda r: r.w * r.h).id == validate.id
    assert sum(1 for r in stages if r.w * r.h == validate.w * validate.h) == 1


def test_tiers_are_vertically_ordered_and_uniform():
    spines, leaves, racks = _of("spine"), _of("leaf"), _of("endpoint")
    assert max(s.y + s.h for s in spines) < min(l.y for l in leaves)
    assert max(l.y + l.h for l in leaves) < min(r.y for r in racks)
    for tier in (spines, leaves, racks):
        assert len({(r.w, r.h, r.y) for r in tier}) == 1
    # Every rack sits directly under its own leaf.
    for leaf, rack in zip(leaves, racks):
        assert (leaf.x, leaf.w) == (rack.x, rack.w)


def test_the_blueprint_wires_every_leaf_to_every_spine_exactly_once():
    pairs = [(l.leaf, l.spine) for l in ANATOMY.links]
    assert sorted(pairs) == sorted((leaf, spine) for leaf in LEAVES for spine in SPINES)
    assert len({l.id for l in ANATOMY.links}) == len(ANATOMY.links) == 8
    # Links only run leaf to spine: no leaf-to-leaf, no spine-to-spine, and
    # no endpoint of a link is anything but a switch.
    for l in ANATOMY.links:
        assert BY_ID[l.leaf].kind == "leaf" and BY_ID[l.spine].kind == "spine"


def test_no_port_is_used_twice_in_the_wiring_plan():
    leaf_ports = [(l.leaf, l.leaf_port) for l in ANATOMY.links]
    spine_ports = [(l.spine, l.spine_port) for l in ANATOMY.links]
    assert len(set(leaf_ports)) == len(leaf_ports)
    assert len(set(spine_ports)) == len(spine_ports)


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 4
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label
    assert ANATOMY.stats
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_announced_features_are_dated_and_labelled():
    """The SC25 additions are stated as announced with Dell's date, and the
    integration block says its mechanism is unpublished."""
    stat = next(s for s in ANATOMY.stats if "SC25" in s.label)
    assert "1H 2026" in stat.value and "Dell said" in stat.value
    assert "not published" in BY_ID["integrations"].description
    assert "twin's reading" in BY_ID["validate"].description
