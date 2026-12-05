"""Geometry/data invariants for the ED-DCX7 fabric map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import DEVICES, ZONES
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
CONTROL_KINDS = {"control", "service", "manager"}
DATA_KINDS = {"host", "storage", "portblade", "core"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _area(r) -> float:
    return r.w * r.h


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


def test_every_kind_is_exercised():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_counts():
    assert len(_of("host")) == 3
    assert len(_of("storage")) == 2
    assert len(_of("portblade")) == 2
    assert len(_of("core")) == 2
    assert len(_of("control")) == 2
    assert len(_of("service")) == 3
    _one("manager")
    _one("chassis")


def test_redundant_pairs_are_drawn_identical():
    """Two core blades, two control processors, two port blades: each pair
    the same size, because neither member is the special one."""
    for kind in ("core", "control", "portblade"):
        a, b = _of(kind)
        assert (a.w, a.h) == (b.w, b.h), kind


def test_hosts_are_uniform_and_in_one_column():
    hosts = _of("host")
    assert len({(h.x, h.w, h.h) for h in hosts}) == 1


def test_nothing_reaches_storage_except_through_the_director():
    """Every host is strictly left of every blade and every array port
    strictly right, with only blades between them. There is no drawn way
    from a host to storage that does not cross the director."""
    hosts, stores = _of("host"), _of("storage")
    blades = _of("portblade") + _of("core")
    left = min(b.x for b in blades)
    right = max(b.x + b.w for b in blades)
    for h in hosts:
        assert h.x + h.w < left, h.id
    for s in stores:
        assert s.x > right, s.id
    host_edge = max(h.x + h.w for h in hosts)
    store_edge = min(s.x for s in stores)
    top = min(r.y for r in hosts + stores)
    bottom = max(r.y + r.h for r in hosts + stores)
    for r in ANATOMY.regions:
        between = host_edge <= r.x and r.x + r.w <= store_edge
        in_band = r.y < bottom and r.y + r.h > top
        if between and in_band:
            assert r.kind in {"portblade", "core"}, r.id


def test_the_core_blades_sit_between_the_port_blades():
    host_blade, storage_blade = sorted(_of("portblade"), key=lambda r: r.x)
    for c in _of("core"):
        assert host_blade.x + host_blade.w < c.x, c.id
        assert c.x + c.w < storage_blade.x, c.id
        assert host_blade.y <= c.y and c.y + c.h <= host_blade.y + host_blade.h, c.id


def test_hosts_face_the_host_blade_and_storage_the_storage_blade():
    host_blade, storage_blade = sorted(_of("portblade"), key=lambda r: r.x)
    for h in _of("host"):
        assert host_blade.y <= h.y and h.y + h.h <= host_blade.y + host_blade.h
    for s in _of("storage"):
        assert storage_blade.y <= s.y and s.y + s.h <= storage_blade.y + storage_blade.h


def test_the_control_plane_sits_above_the_data_path_and_off_it():
    """Login, the name server, zoning, the control processors and SANnav
    grant permission and carry no I/O. They are drawn above the data row and
    never inside it."""
    data_top = min(r.y for r in ANATOMY.regions if r.kind in DATA_KINDS)
    for r in ANATOMY.regions:
        if r.kind in CONTROL_KINDS:
            assert r.y + r.h <= data_top, r.id


def test_services_sit_above_the_control_processors_that_run_them():
    cp_top = min(r.y for r in _of("control"))
    for svc in _of("service"):
        assert svc.y + svc.h <= cp_top, svc.id
    sizes = {(s.w, s.h) for s in _of("service")}
    assert len(sizes) == 1, "the three services are drawn co-equal"


def test_the_manager_is_small_and_beside_the_director():
    """SANnav is where zones are written and it is in no frame's path: the
    smallest block drawn, and outside the chassis' width."""
    mgr = _one("manager")
    for r in ANATOMY.regions:
        if r.id != mgr.id:
            assert _area(mgr) < _area(r), r.id
    chassis_right = max(r.x + r.w for r in _of("portblade"))
    assert mgr.x > chassis_right


def test_power_and_cooling_span_the_chassis_below_the_blades():
    ch = _one("chassis")
    blades = _of("portblade") + _of("core")
    assert ch.y >= max(b.y + b.h for b in blades)
    assert ch.x <= min(b.x for b in blades)
    assert ch.x + ch.w >= max(b.x + b.w for b in blades)


def test_every_zone_member_is_a_drawn_device():
    ids = {r.id for r in ANATOMY.regions if r.kind in {"host", "storage"}}
    assert ids == set(DEVICES)
    for name, members in ZONES.items():
        assert set(members) <= ids, name
        kinds = {r.kind for r in ANATOMY.regions if r.id in members}
        assert kinds == {"host", "storage"}, f"{name}: one initiator, one target"


def test_photo_is_local_and_credited():
    photos = [p for p in [ANATOMY.photo, *(r.photo for r in ANATOMY.regions)] if p]
    for p in photos:
        assert p.url.startswith("/") and "//" not in p.url
        assert p.credit.strip()
        if p.url.startswith("/photos/"):
            # a licensed photograph of a generic part, locked in
            # photos.lock.json; the caption says it is not Dell's
            assert "not Dell's" in p.caption
        else:
            assert "not a Dell" in p.credit


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 5
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert any("h18421" in s.url for s in ANATOMY.sources)
    assert ANATOMY.stats and ANATOMY.overview.strip()


def test_vendor_figures_are_labelled_as_dells():
    """Bandwidth, latency, availability and scale figures come from Dell's
    specification sheet and say so."""
    for stat in ANATOMY.stats:
        if any(w in stat.label for w in ("bandwidth", "latency", "Availability", "limits")):
            assert "Dell" in stat.label, stat.label


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data. The rate
    behind every path is a trace field that exists, is a number, never goes
    negative and is above zero somewhere; it is zero before the port logins,
    so the no-flow drawing is reachable. No path crosses a block, so no
    marker sits on a label."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    assert trace[0].io_gbps == 0 and trace[-1].io_gbps > 0
    for path in ANATOMY.flow_paths:
        (x1, y1), (x2, y2) = path.points
        assert y1 == y2 and x1 < x2
        for r in ANATOMY.regions:
            inside = r.y < y1 < r.y + r.h and x1 < r.x + r.w and r.x < x2
            assert not inside, (path.id, r.id)
