"""Geometry/data invariants for the Pro 5 Micro map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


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


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_every_kind_is_exercised():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_the_only_power_supply_is_outside_the_chassis():
    """The twin's geometry lesson. Exactly one region converts AC to DC, it
    is outside the box, and it is strictly left of everything in the box."""
    (adapter,) = _of("adapter")
    assert adapter.zone == "outside"
    assert "adapter" not in {r.kind for r in _zone("chassis")}
    assert "mains" not in {r.kind for r in _zone("chassis")}
    edge = min(r.x for r in _zone("chassis"))
    for r in _zone("outside"):
        assert r.x + r.w < edge, f"{r.id} reaches the chassis"


def test_the_budget_enters_at_one_point_on_the_chassis_edge():
    """One DC-in jack, on the chassis's left edge, level with the adapter."""
    (jack,) = _of("dcin")
    (adapter,) = _of("adapter")
    assert jack.zone == "chassis"
    assert jack.x == min(r.x for r in _zone("chassis"))
    assert (jack.y, jack.h) == (adapter.y, adapter.h)


def test_the_usb_ports_face_the_devices_they_power():
    (ports,) = _of("usb")
    (devices,) = _of("peripheral")
    (jack,) = _of("dcin")
    assert devices.zone == "outside" and ports.zone == "chassis"
    assert ports.x == jack.x, "ports and DC-in share the chassis edge"
    assert (ports.y, ports.h) == (devices.y, devices.h)


def test_the_regulators_stand_between_the_jack_and_every_consumer():
    (jack,) = _of("dcin")
    (reg,) = _of("regulator")
    assert jack.x + jack.w <= reg.x
    for kind in ("soc", "memory", "storage", "wireless", "cooling"):
        for r in _of(kind):
            assert reg.x + reg.w <= r.x, r.id


def test_the_cooler_is_the_biggest_thing_in_the_box_and_covers_the_processor():
    """One heatsink and one blower: the largest part, directly over the
    processor and at least as wide."""
    (cooler,) = _of("cooling")
    (soc,) = _of("soc")
    for r in ANATOMY.regions:
        if r.id != cooler.id:
            assert _area(r) < _area(cooler), r.id
    assert cooler.y + cooler.h <= soc.y and soc.y - (cooler.y + cooler.h) <= 3
    assert cooler.x <= soc.x and soc.x + soc.w <= cooler.x + cooler.w


def test_the_adapter_is_drawn_larger_than_the_processor_it_feeds():
    (adapter,) = _of("adapter")
    (soc,) = _of("soc")
    assert _area(adapter) > _area(soc)


def test_memory_and_storage_come_in_identical_pairs():
    """Two SO-DIMM slots and two M.2 SSD slots, each pair drawn the same."""
    for kind in ("memory", "storage"):
        a, b = _of(kind)
        assert (a.w, a.h, a.x) == (b.w, b.h, b.x), kind
        assert a.y != b.y


def test_there_is_one_expansion_point_and_no_card_slot():
    assert len(_of("module")) == 1
    assert not EXPECTED_KINDS & {"gpu", "pcie", "slot", "psu"}


def test_the_box_is_mostly_laptop_parts_and_their_cooler():
    inside = _zone("chassis")
    parts = [r for r in inside if r.kind in ("soc", "memory", "storage", "wireless", "cooling")]
    assert sum(map(_area, parts)) > 0.5 * sum(map(_area, inside))


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 4
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_vendor_claims_and_stand_ins_are_labelled():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert any("Dell's claim" in label for label in stats)
    assert "Illustrative" in stats["Watts in this twin"]
    assert "illustrative" in BY_ID["soc"].description
    assert "Dell says" in BY_ID["cooling"].description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data. The rate behind
    each path is a trace field that exists, is a number, never goes negative,
    is above zero somewhere and is zero somewhere (so the no-flow drawing is
    reachable). Each hop runs in the gap between two blocks, so no marker
    sits on a region or its label."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert len(ANATOMY.flow_paths) == 3
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id
        (ax, ay), (bx, by) = path.points
        mx, my = (ax + bx) / 2, (ay + by) / 2
        for r in ANATOMY.regions:
            assert not (r.x < mx < r.x + r.w and r.y < my < r.y + r.h), (path.id, r.id)
