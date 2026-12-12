"""Geometry/data invariants for the U5226KW desk map. The drawing carries the
twin's argument, so the argument is pinned here."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import PANEL_HEIGHT_PX, PANEL_WIDTH_PX
from app.models import RegionKind

# "sensor" is drawn only on the U3225QE's map (tests/test_monitors.py).
EXPECTED_KINDS = set(get_args(RegionKind)) - {"sensor"}
BY_ID = {r.id: r for r in ANATOMY.regions}
CABLE_KINDS = {"cable", "videolink", "usblink"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _neighbours(rid: str) -> set[str]:
    out = set()
    for w in ANATOMY.wires:
        if w.a == rid:
            out.add(w.b)
        if w.b == rid:
            out.add(w.a)
    return out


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


def test_counts_match_the_port_list():
    """Four computers; one Thunderbolt port; three USB-C upstream ports, so
    four upstream paths in all; one of everything inside the hub."""
    assert len(_of("source")) == 4
    assert len(_of("thunderbolt")) == 1
    assert len(_of("usbup")) == 3
    assert len(_of("thunderbolt")) + len(_of("usbup")) == len(_of("source"))
    assert len(_of("videoin")) == 3
    assert len(_of("panel")) == 4
    for kind in ("scaler", "kvm", "backlight", "hub", "peripheral", "network", "power"):
        assert len(_of(kind)) == 1, kind


def test_wires_join_real_regions():
    for w in ANATOMY.wires:
        assert w.a in BY_ID and w.b in BY_ID, (w.a, w.b)
        assert w.path in {"all", "video", "usb", "power"}


# --- the lesson, in space ---------------------------------------------------


def test_there_is_no_dock_on_the_map():
    """Nothing but cables lies between a computer and the monitor: every
    neighbour of a source is a cable, and every cable joins exactly one source
    to exactly one socket inside the monitor."""
    assert "dock" not in EXPECTED_KINDS
    for src in _of("source"):
        near = _neighbours(src.id)
        assert near and all(BY_ID[n].kind in CABLE_KINDS for n in near), src.id
    for cable in [r for r in ANATOMY.regions if r.kind in CABLE_KINDS]:
        near = [BY_ID[n] for n in _neighbours(cable.id)]
        assert sorted(n.zone for n in near) == ["desk", "monitor"], cable.id
        assert sorted(n.kind in {"source"} for n in near) == [False, True]


def test_one_cable_for_the_thunderbolt_computer_and_two_for_each_other():
    cables = {s.id: len(_neighbours(s.id)) for s in _of("source")}
    assert cables == {"pc-a": 1, "pc-b": 2, "pc-c": 2, "pc-d": 2}
    (only,) = _neighbours("pc-a")
    assert BY_ID[only].kind == "cable"
    assert _neighbours(only) == {"pc-a", "tb-in"}
    for sid in ("pc-b", "pc-c", "pc-d"):
        kinds = sorted(BY_ID[n].kind for n in _neighbours(sid))
        assert kinds == ["usblink", "videolink"], sid


def test_the_thunderbolt_cable_is_the_only_one_that_reaches_both_scaler_and_kvm():
    """Video goes to the scaler and USB to the KVM switch. One socket feeds
    both, which is what makes it the dock's host port."""
    both = [
        r.id for r in ANATOMY.regions
        if {"scaler", "kvm"} <= _neighbours(r.id)
    ]
    assert both == ["tb-in"]
    for r in _of("videoin"):
        assert "scaler" in _neighbours(r.id) and "kvm" not in _neighbours(r.id)
    for r in _of("usbup"):
        assert "kvm" in _neighbours(r.id) and "scaler" not in _neighbours(r.id)


def test_every_dock_function_is_inside_the_monitor():
    """Charging and video in, USB ports, network and a power supply: each is
    a region in the monitor zone, reachable from laptop A through its one
    cable."""
    seen, frontier = {"pc-a"}, ["pc-a"]
    while frontier:
        for n in _neighbours(frontier.pop()):
            if n not in seen and BY_ID[n].kind not in {"source"}:
                seen.add(n)
                frontier.append(n)
    reached = {BY_ID[i].kind for i in seen}
    assert {"thunderbolt", "scaler", "panel", "kvm", "hub", "peripheral", "network"} <= reached
    for kind in ("thunderbolt", "hub", "network", "power", "kvm", "scaler"):
        assert all(r.zone == "monitor" for r in _of(kind)), kind


def test_cables_are_the_thinnest_things_drawn():
    cables = [r for r in ANATOMY.regions if r.kind in CABLE_KINDS]
    thinnest = min(r.h for r in ANATOMY.regions if r.kind not in CABLE_KINDS)
    assert all(c.h < thinnest for c in cables)


def test_columns_run_computers_cables_sockets_then_the_monitors_insides():
    def right(kinds):
        return max(r.x + r.w for r in ANATOMY.regions if r.kind in kinds)

    def left(kinds):
        return min(r.x for r in ANATOMY.regions if r.kind in kinds)

    sockets = {"thunderbolt", "videoin", "usbup"}
    inside = EXPECTED_KINDS - {"source"} - CABLE_KINDS - sockets
    assert right({"source"}) <= left(CABLE_KINDS)
    assert right(CABLE_KINDS) <= left(sockets)
    assert right(sockets) <= left(inside)


def test_the_panel_is_four_equal_quarters_in_the_panels_true_proportion():
    quads = _of("panel")
    assert len({(q.w, q.h) for q in quads}) == 1
    x0 = min(q.x for q in quads)
    y0 = min(q.y for q in quads)
    x1 = max(q.x + q.w for q in quads)
    y1 = max(q.y + q.h for q in quads)
    # They tile their bounding box exactly: no gap, no overlap.
    assert sum(q.w * q.h for q in quads) == (x1 - x0) * (y1 - y0)
    assert abs((x1 - x0) / (y1 - y0) - PANEL_WIDTH_PX / PANEL_HEIGHT_PX) < 1e-9
    # Two columns and two rows.
    assert len({q.x for q in quads}) == 2 and len({q.y for q in quads}) == 2


def test_the_panel_is_the_biggest_thing_drawn():
    area = {}
    for r in ANATOMY.regions:
        area[r.kind] = area.get(r.kind, 0) + r.w * r.h
    assert max(area, key=area.get) == "panel"


def test_one_backlight_lies_under_the_whole_panel():
    (bl,) = _of("backlight")
    quads = _of("panel")
    assert bl.x == min(q.x for q in quads)
    assert bl.x + bl.w == max(q.x + q.w for q in quads)
    assert bl.y >= max(q.y + q.h for q in quads)


def test_video_goes_up_and_usb_goes_down():
    """The scaler sits beside the panel rows and above the KVM switch; the
    hub, the keyboard and the network sit below the panel."""
    scaler, kvm = BY_ID["scaler"], BY_ID["kvm"]
    assert scaler.y + scaler.h <= kvm.y
    bottom = max(q.y + q.h for q in _of("panel"))
    for rid in ("usb-hub", "peripherals", "ethernet", "psu", "kvm"):
        assert BY_ID[rid].y >= bottom, rid


def test_sources_are_identical_and_stacked_in_arrival_order():
    srcs = _of("source")
    assert len({(s.x, s.w, s.h) for s in srcs}) == 1
    assert [s.id for s in sorted(srcs, key=lambda s: s.y)] == ["pc-a", "pc-b", "pc-c", "pc-d"]


def test_no_photos_ship_and_sources_are_cited():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)
    assert len(ANATOMY.sources) >= 4
    assert any("dell.com" in s.url for s in ANATOMY.sources)
