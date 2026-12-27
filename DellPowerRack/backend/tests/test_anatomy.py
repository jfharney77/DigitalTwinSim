"""Geometry/data invariants for the PowerRack site drawing."""

from typing import get_args

import pytest

from app.anatomy import (
    ANATOMY,
    CONNECTIONS,
    INTERNAL,
    LIQUID_RACKS,
    RACKS,
    SITE,
    SWITCH_TBPS,
    SWITCHES_PER_RACK,
    device_ids,
    rack_regions,
    scope_of,
)
from app.models import SITE_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _box(rack: str) -> tuple[float, float, float, float]:
    rs = [r for r in ANATOMY.regions if r.rack == rack]
    x0, y0 = min(r.x for r in rs), min(r.y for r in rs)
    return x0, y0, max(r.x + r.w for r in rs), max(r.y + r.h for r in rs)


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


def test_the_racks_are_drawn_as_peers():
    """Three racks, one of each kind, with identical outlines side by side:
    the product is a family of units, and no rack is drawn as the main one."""
    assert {r.rack for r in ANATOMY.regions if r.rack} == set(RACKS)
    boxes = [_box(rack) for rack in RACKS]
    sizes = {(round(x1 - x0, 6), round(y1 - y0, 6), y0) for x0, y0, x1, y1 in boxes}
    assert len(sizes) == 1, sizes
    for (_, _, right, _), (left, _, _, _) in zip(boxes, boxes[1:]):
        assert right < left, "racks overlap or touch"


def test_site_services_lie_outside_every_rack():
    """Power, the site network and facility water belong to the building.
    Each is drawn entirely outside every rack's outline, and belongs to no
    rack in the data."""
    services = [r for r in ANATOMY.regions if r.kind in SITE_KINDS]
    assert {r.kind for r in services} == SITE_KINDS and len(services) == 3
    for s in services:
        assert s.rack is None
        for rack in RACKS:
            _, top, _, bottom = _box(rack)
            assert s.y + s.h <= top or s.y >= bottom, f"{s.id} intrudes on {rack}"
    for r in ANATOMY.regions:
        if r.kind not in SITE_KINDS:
            assert r.rack in RACKS, f"{r.id} belongs to no rack"


def test_every_dock_sits_on_its_racks_edge_facing_its_service():
    """A dock is on the top or bottom edge of its rack, on the side its
    service is on, and within the service's horizontal span. Power and
    uplinks land from above; coolant lands from below."""
    for d in _of("dock"):
        _, top, _, bottom = _box(d.rack)
        service = BY_ID[
            "facility-water" if d.id.startswith("coolant-in-")
            else "site-power" if d.id.startswith("power-in-") else "site-network"
        ]
        if service.y < top:
            assert d.y == top, f"{d.id} is not on the top edge"
        else:
            assert d.y + d.h == bottom, f"{d.id} is not on the bottom edge"
        assert service.x <= d.x and d.x + d.w <= service.x + service.w, d.id


def test_every_rack_has_exactly_one_rack_controller_in_the_same_place():
    """One Integrated Rack Controller per rack, same size, same position
    relative to the rack: every rack answers as a unit in the same way."""
    ircs = _of("management")
    assert sorted(r.rack for r in ircs) == sorted(RACKS)
    rel = {(round(r.x - _box(r.rack)[0], 6), r.y, r.w, r.h) for r in ircs}
    assert len(rel) == 1


def test_connections_are_only_internal_or_dock_landings():
    """The lesson as a graph. Every connection either stays inside one rack
    or joins a site service to a dock. No site service reaches a device, and
    no connection joins two racks directly."""
    assert len(CONNECTIONS) == len({c.id for c in CONNECTIONS})
    for c in CONNECTIONS:
        a, b = BY_ID[c.source], BY_ID[c.target]
        assert c.scope == scope_of(c.source, c.target)
        if c.scope == "internal":
            assert a.rack == b.rack and a.rack in RACKS, c.id
        else:
            assert a.kind in SITE_KINDS and b.kind == "dock", c.id
    assert len(INTERNAL) + len(SITE) == len(CONNECTIONS)


def test_a_boundary_crossing_outside_a_dock_cannot_be_built():
    """The scope is derived, and the forbidden cases raise: a site service
    wired straight to a device, and a device wired to another rack."""
    with pytest.raises(ValueError):
        scope_of("site-power", device_ids("compute")[0])
    with pytest.raises(ValueError):
        scope_of(device_ids("compute")[0], device_ids("network")[0])
    with pytest.raises(ValueError):
        scope_of("uplinks-c", "uplinks-n")


def test_the_sites_work_is_three_services_at_the_docks():
    """Eight landings: power to every rack, uplinks to every rack, coolant
    to the liquid-cooled racks only. Every dock gets exactly one."""
    by_medium = {m: [c for c in SITE if c.medium == m] for m in ("power", "coolant", "data")}
    assert len(by_medium["power"]) == len(RACKS)
    assert len(by_medium["data"]) == len(RACKS)
    assert len(by_medium["coolant"]) == len(LIQUID_RACKS)
    assert not [c for c in SITE if c.medium == "management"]
    assert sorted(c.target for c in SITE) == sorted(r.id for r in _of("dock"))
    assert len(SITE) == 8 and len(INTERNAL) == 70


def test_every_device_is_fully_connected_inside_its_rack():
    """Each device has power, data and management inside its own rack, plus
    coolant in the liquid-cooled racks, so nothing is left for the site."""
    for rack in RACKS:
        want = {"power", "data", "management"} | ({"coolant"} if rack in LIQUID_RACKS else set())
        for dev in device_ids(rack):
            got = {c.medium for c in INTERNAL if dev in (c.source, c.target)}
            assert got == want, (dev, got)


def test_the_networking_rack_draws_all_eight_switches():
    """Dell's count is eight SN6600 per rack, and all eight are drawn. Eight
    times the per-switch figure is more than Dell's 800 Tb/s."""
    switches = _of("switch")
    assert len(switches) == SWITCHES_PER_RACK == 8
    assert {s.rack for s in switches} == {"network"}
    assert SWITCHES_PER_RACK * SWITCH_TBPS > 800
    assert len({(s.x, s.w, s.h) for s in switches}) == 1


def test_only_the_liquid_cooled_racks_have_a_coolant_dock():
    for rack in RACKS:
        ids = rack_regions(rack)
        has_dock = any(i.startswith("coolant-in-") for i in ids)
        has_cdu = any(i.startswith("cdu-") for i in ids)
        has_air = any(i.startswith("air-") for i in ids)
        assert has_dock == has_cdu == (rack in LIQUID_RACKS)
        assert has_air == (rack not in LIQUID_RACKS)


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_availability_and_vendor_claims_are_labelled():
    """Staggered availability is stated, and the figures that are Dell's
    say so."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "September 2026" in stats["Status"] and "2H 2026" in stats["Status"]
    assert "Dell" in stats["Site time"] and "claim" in stats["Site time"]
    assert "not confirmed" in stats["Per-switch capacity"]
    assert "unpublished" in stats["Connections drawn"]
    assert "September 2026" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "connections" in data and "scope" in data["connections"][0]
    assert "rack" in data["regions"][0]
