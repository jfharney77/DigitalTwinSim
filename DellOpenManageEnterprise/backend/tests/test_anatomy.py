"""Geometry/data invariants for the OpenManage Enterprise map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
SERVICE_KINDS = ("inventory", "baseline", "report", "jobs", "config")
MANAGEMENT_KINDS = {"catalog", "console", *SERVICE_KINDS}


def _of(*kinds: str):
    return [r for r in ANATOMY.regions if r.kind in kinds]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _inside_x(inner, outer) -> bool:
    return outer.x <= inner.x and inner.x + inner.w <= outer.x + outer.w


def _members(group):
    return [s for s in _of("server") if _inside_x(s, group)]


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


def test_counts_per_kind():
    for kind in ("console", *SERVICE_KINDS):
        _one(kind)
    assert len(_of("catalog")) == 2
    assert len(_of("group")) == 3
    assert len(_of("workload")) == 3
    assert len(_of("server")) == 6
    assert len(_of("idrac")) == 6


def test_one_console_spans_every_group_and_nothing_else_does():
    """One to many, drawn: exactly one shape reaches across all three groups,
    and it is the console."""
    groups = _of("group")
    left = min(g.x for g in groups)
    right = max(g.x + g.w for g in groups)
    spanning = [r.id for r in ANATOMY.regions if r.x <= left and r.x + r.w >= right]
    assert spanning == [_one("console").id]


def test_the_groups_are_separate_and_equal():
    groups = sorted(_of("group"), key=lambda g: g.x)
    assert len({(g.w, g.h, g.y) for g in groups}) == 1
    for a, b in zip(groups, groups[1:]):
        assert b.x - (a.x + a.w) >= 3, "groups must be visibly apart"
    for g in groups:
        assert len(_members(g)) == 2, g.id
    assert sum(len(_members(g)) for g in groups) == len(_of("server"))


def test_servers_are_uniform():
    """A fleet is one building block repeated; no server is drawn as special."""
    assert len({(s.w, s.h, s.y) for s in _of("server")}) == 1
    assert len({(i.w, i.h, i.y) for i in _of("idrac")}) == 1


def test_every_server_has_its_own_idrac_directly_above_it():
    """The console never reaches a host directly. Each host has exactly one
    iDRAC, in the same column, sitting between it and the console."""
    console = _one("console")
    idracs = _of("idrac")
    for s in _of("server"):
        mine = [i for i in idracs if (i.x, i.w) == (s.x, s.w)]
        assert len(mine) == 1, s.id
        i = mine[0]
        assert console.y + console.h <= i.y, i.id
        assert i.y + i.h <= s.y, f"{i.id} must sit above {s.id}"
        assert i.id == s.id.replace("host-", "idrac-")


def test_no_management_block_sits_between_an_idrac_and_its_host():
    for s in _of("server"):
        i = next(x for x in _of("idrac") if x.x == s.x)
        for r in ANATOMY.regions:
            if r.id in (s.id, i.id):
                continue
            between_y = r.y < s.y and r.y + r.h > i.y + i.h
            same_col = r.x < s.x + s.w and r.x + r.w > s.x
            assert not (between_y and same_col), r.id


def test_the_data_path_is_on_the_far_side_from_the_console():
    """The console is not in the servers' data path, drawn: every workload
    lies below every host, every management block lies above every iDRAC,
    and nothing from the management side is drawn at or below the hosts."""
    host_top = min(s.y for s in _of("server"))
    host_bottom = max(s.y + s.h for s in _of("server"))
    idrac_top = min(i.y for i in _of("idrac"))
    for w in _of("workload"):
        assert w.y >= host_bottom, w.id
    for r in ANATOMY.regions:
        if r.kind in MANAGEMENT_KINDS:
            assert r.y + r.h <= idrac_top, r.id
            assert r.y + r.h <= host_top, r.id


def test_each_group_carries_one_workload_beneath_it():
    for g in _of("group"):
        mine = [w for w in _of("workload") if _inside_x(w, g) or _inside_x(g, w)]
        assert len(mine) == 1, g.id
        assert mine[0].y >= g.y + g.h


def test_services_read_left_to_right_in_the_order_the_work_happens():
    """Know, declare, compare, act: the report sits strictly left of the job
    engine, the same order the engine tests pin in time."""
    order = [_one(k) for k in ("inventory", "baseline", "report", "jobs")]
    assert len({(r.w, r.h, r.y) for r in _of(*SERVICE_KINDS)}) == 1
    for a, b in zip(order, order[1:]):
        assert a.x + a.w <= b.x, f"{a.id} must be left of {b.id}"
    console = _one("console")
    for r in _of(*SERVICE_KINDS):
        assert r.y >= console.y + console.h
        assert _inside_x(r, console)


def test_the_catalogs_are_interchangeable_and_feed_the_console_from_above():
    a, b = _of("catalog")
    assert (a.w, a.h, a.y) == (b.w, b.h, b.y)
    console = _one("console")
    for c in (a, b):
        assert c.y + c.h <= console.y
        assert _inside_x(c, console)


def test_the_console_is_small_beside_the_fleet_it_manages():
    """One virtual appliance against a fleet: the servers and their iDRACs
    together cover more of the map than the console and its services."""
    area = lambda rs: sum(r.w * r.h for r in rs)  # noqa: E731
    assert area(_of("server", "idrac")) > area(_of("console", *SERVICE_KINDS))


def test_no_photos_ship():
    assert ANATOMY.photo is None
    for r in ANATOMY.regions:
        assert r.photo is None, r.id


def test_sources_are_carried_and_figures_are_labelled():
    urls = [s.url for s in ANATOMY.sources]
    assert len(urls) == len(set(urls)) >= 4
    assert any("dell.com" in u for u in urls)
    assert all(u.startswith("https://") for u in urls)
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "illustrative" in stats["Fleet in this twin"]
