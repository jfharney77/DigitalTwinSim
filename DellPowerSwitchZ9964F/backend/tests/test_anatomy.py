"""Geometry/data invariants for the Z9964F-ON fabric map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
SWITCH_KINDS = {"spine", "leaf"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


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
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_tiers_are_uniform_and_leaves_match_pods():
    """Four spines, eight leaves, eight pods — one pod per leaf — each tier
    drawn uniformly: switches in a tier are interchangeable."""
    for kind, count in (("spine", 4), ("leaf", 8), ("endpoint", 8)):
        tier = _of(kind)
        assert len(tier) == count, kind
        first = tier[0]
        for r in tier[1:]:
            assert (r.w, r.h, r.y) == (first.w, first.h, first.y), r.id
    for kind in ("ghost", "manager", "optics", "chassis", "asic", "ports", "nos"):
        _one(kind)


def test_tiers_are_vertically_ordered():
    """The geometry is the path a packet climbs: GPU pods at the bottom of
    the fabric, leaves above, the link band, spines above that, and the ghost
    tier on top. The opened switch sits below the whole fabric."""
    bottom = lambda rs: max(r.y + r.h for r in rs)  # noqa: E731
    top = lambda rs: min(r.y for r in rs)  # noqa: E731
    ghost, optics = [_one("ghost")], [_one("optics")]
    spines, leaves, pods = _of("spine"), _of("leaf"), _of("endpoint")
    switch = [r for r in ANATOMY.regions if r.kind in {"chassis", "asic", "ports", "nos"}]
    assert bottom(ghost) <= top(spines)
    assert bottom(spines) <= top(optics)
    assert bottom(optics) <= top(leaves)
    assert bottom(leaves) <= top(pods)
    assert bottom(pods) <= top(switch)


def test_the_ghost_tier_sits_over_every_spine():
    """The missing tier is drawn exactly where it would go: above the spine
    row and spanning all of it, so a reader sees one row of switches the
    fabric does not have."""
    ghost = _one("ghost")
    spines = _of("spine")
    assert ghost.x <= min(s.x for s in spines)
    assert ghost.x + ghost.w >= max(s.x + s.w for s in spines)
    assert ghost.y + ghost.h <= min(s.y for s in spines)


def test_the_link_band_spans_leaves_and_spines():
    """The optics band carries every leaf-to-spine link, so it spans both
    tiers horizontally."""
    band = _one("optics")
    for r in [*_of("spine"), *_of("leaf")]:
        assert band.x <= r.x and r.x + r.w <= band.x + band.w, r.id


def test_the_manager_is_small_and_beside_the_spines():
    """SmartFabric Manager builds the fabric and carries no packet: it is
    drawn smaller than any switch, level with the spine tier and strictly to
    its right, outside the mesh."""
    mgr = _one("manager")
    area = mgr.w * mgr.h
    for r in ANATOMY.regions:
        if r.kind in SWITCH_KINDS:
            assert area < r.w * r.h, f"manager out-draws {r.id}"
    spines = _of("spine")
    assert mgr.x >= max(s.x + s.w for s in spines)
    spine_top, spine_bottom = spines[0].y, spines[0].y + spines[0].h
    assert spine_top <= mgr.y and mgr.y + mgr.h <= spine_bottom


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "no hotlinking"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
