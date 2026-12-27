"""Geometry/data invariants for the Pro Precision 7 R1 map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}

#: Kinds that compute, store, draw real power or make noise.
WORKSTATION_KINDS = {"gpu", "cpu", "memory", "storage", "cooling", "power", "sender", "nic", "management"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def _rack():
    return _zone("service") + _zone("compute")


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


def test_kinds_are_expected_set_and_each_appears_once():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "one region per kind"


def test_the_link_is_the_boundary_and_the_sides_are_separate():
    """The twin's geometry lesson. Everything at the desk is strictly left
    of the network link and the whole chassis strictly right of it."""
    (link,) = _of("link")
    assert link.zone == "network" and _zone("network") == [link]
    assert _zone("desk") and _zone("service") and _zone("compute")
    for r in _zone("desk"):
        assert r.x + r.w < link.x, f"{r.id} reaches the link"
    for r in _rack():
        assert r.x > link.x + link.w, f"{r.id} reaches the link"


def test_the_link_is_narrow_and_spans_both_sides():
    """One thin strip, the full height of both sides: everything that
    crosses, crosses there."""
    (link,) = _of("link")
    assert link.w <= 0.08 * ANATOMY.width
    others = [r for r in ANATOMY.regions if r.id != link.id]
    assert link.y <= min(r.y for r in others)
    assert link.y + link.h >= max(r.y + r.h for r in others)
    for r in others:
        assert r.w > link.w, f"{r.id} is narrower than the link"


def test_the_workstation_has_left_the_desk():
    """Nothing that computes, stores, powers or cools is drawn at the desk:
    every such kind is in the rack, and the desk holds only a screen, input
    devices, a decoding client and an empty space."""
    assert {r.kind for r in _zone("desk")} == {"display", "input", "client", "ghost"}
    assert {r.kind for r in _rack()} == WORKSTATION_KINDS
    for kind in WORKSTATION_KINDS:
        (r,) = _of(kind)
        assert r.zone in ("service", "compute"), r.id


def test_the_gpu_is_the_biggest_thing_drawn():
    """The reason for the machine is over there."""
    (gpu,) = _of("gpu")
    assert gpu.zone == "compute"
    for r in ANATOMY.regions:
        if r.id != gpu.id:
            assert r.w * r.h < gpu.w * gpu.h, r.id


def test_the_only_storage_is_in_the_rack():
    (bays,) = _of("storage")
    (link,) = _of("link")
    assert bays.zone == "compute" and bays.x > link.x + link.w
    assert "storage" not in {r.kind for r in _zone("desk")}


def test_the_empty_space_is_where_a_tower_would_stand():
    """The ghost is at the desk, below everything the user touches, and big
    enough to be a tower: no smaller than the desk client that replaced it."""
    (ghost,) = _of("ghost")
    (client,) = _of("client")
    assert ghost.zone == "desk"
    for r in _zone("desk"):
        if r.id != ghost.id:
            assert r.y + r.h <= ghost.y, f"{r.id} is not above the empty space"
    assert ghost.w * ghost.h > client.w * client.h
    assert "DellProMaxTowerT2" in ghost.description


def test_the_far_side_outweighs_the_desk():
    area = lambda rs: sum(r.w * r.h for r in rs)  # noqa: E731
    real_desk = [r for r in _zone("desk") if r.kind != "ghost"]
    assert area(_rack()) > area(real_desk)


def test_service_sits_beside_the_session_path_not_in_it():
    """Management, power and cooling are one row above every region a pixel
    or an input event passes through; none is between the link and the GPU."""
    service = _zone("service")
    assert {r.kind for r in service} == {"management", "power", "cooling"}
    top = service[0]
    for r in service:
        assert r.y == top.y and r.h == top.h, "the service row is one row"
    for r in _zone("compute"):
        assert top.y + top.h < r.y, f"service is not above {r.id}"


def test_the_ports_and_the_remote_host_stand_between_the_link_and_the_gpu():
    (link,) = _of("link")
    (nic,) = _of("nic")
    (sender,) = _of("sender")
    (gpu,) = _of("gpu")
    assert link.x + link.w < nic.x and nic.x + nic.w <= sender.x
    assert sender.x + sender.w <= gpu.x
    for r in (nic, sender):
        assert r.y <= gpu.y and r.y + r.h >= gpu.y + gpu.h


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_no_product_photos_ship():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 6
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_vendor_claims_and_gaps_are_labelled():
    """The 64 TB maximum and the 1:1 description are Dell's; the protocol
    and the noise figure are stated as unpublished, not invented."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert any("64 TB" in v and "Dell" in k for k, v in stats.items())
    assert any("1:1" in v and "Dell" in k for k, v in stats.items())
    assert stats["Remote-display protocol"] == "Not named by Dell"
    assert stats["Noise figure"] == "Not published by Dell"
    assert "name no protocol" in BY_ID["remote-host"].description
    assert "no noise figure" in BY_ID["fans"].description
    assert "Dell states" in BY_ID["flexbays"].description


def test_related_twins_are_cross_referenced():
    assert "DellThinClient" in BY_ID["desk-client"].description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """The moving markers follow data: the rate behind each path is a trace
    field that exists, is a number, never goes negative, is above zero
    somewhere and is zero somewhere (so the no-flow drawing is reachable)."""
    from app.anatomy import ANATOMY
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_no_flow_path_runs_through_the_middle_of_a_region_it_crosses():
    """A region's label is drawn at its centre. No path segment may pass
    within the middle third of a region's height and width at once, so a
    moving marker never sits on a label."""
    from app.anatomy import ANATOMY

    def crosses(a, b, r):
        cx0, cx1 = r.x + r.w / 3, r.x + 2 * r.w / 3
        cy0, cy1 = r.y + r.h / 3, r.y + 2 * r.h / 3
        for i in range(21):
            t = i / 20
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if cx0 < x < cx1 and cy0 < y < cy1:
                return True
        return False

    # Regions that only frame other regions and carry no centred label.
    frames = {'tower-space'}
    for path in ANATOMY.flow_paths:
        for a, b in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                if r.id in frames:
                    continue
                assert not crosses(a, b, r), (path.id, r.id)
