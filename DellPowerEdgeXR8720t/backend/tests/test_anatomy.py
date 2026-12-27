"""Geometry/data invariants for the XR8720t sled floorplan. The drawing
carries the twin's idea: everything a cell site's distributed unit needs is
in one sled. Every port and the timing connectors are on its one front face,
the accelerator is inside the processor, and there is no slot for a card."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import PORT_KINDS, SOC_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


def _soc_box():
    parts = [r for r in ANATOMY.regions if r.kind in SOC_KINDS]
    return (
        min(r.x for r in parts),
        min(r.y for r in parts),
        max(r.x + r.w for r in parts),
        max(r.y + r.h for r in parts),
    )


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


def test_same_canvas_as_the_r760_and_r770_twins():
    assert (ANATOMY.width, ANATOMY.height) == (100, 46)


def test_every_port_and_the_timing_connectors_are_on_the_one_front_face():
    """One sled, one face: every region a site cable lands on (ports,
    network cards, timing, management) starts at x = 0, and they are the
    only regions that do. Together they cover the whole height of the face."""
    face_kinds = PORT_KINDS | {"timing", "mgmt"}
    face = [r for r in ANATOMY.regions if r.kind in face_kinds]
    for r in face:
        assert r.x == 0, f"{r.id} is not on the front face"
    for r in ANATOMY.regions:
        if r.kind not in face_kinds:
            assert r.x > max(f.x + f.w for f in face), f"{r.id} intrudes on the face"
    widths = {r.w for r in face}
    assert len(widths) == 1, "the face is one flat column"
    assert sum(r.h for r in face) >= 0.9 * ANATOMY.height


def test_the_timing_hardware_is_in_the_same_box_beside_the_ports():
    """Exactly one timing region, on the face, directly adjacent to a
    port-bearing region."""
    timing = _by_kind("timing")
    assert len(timing) == 1
    t = timing[0]
    ports = [r for r in ANATOMY.regions if r.kind in PORT_KINDS]
    gap = min(
        min(abs(p.y - (t.y + t.h)), abs(t.y - (p.y + p.h))) for p in ports
    )
    assert gap <= 1.5


def test_three_identical_port_groups():
    """Eight embedded ports and two eight-port cards are drawn the same
    size: 24 ports is three equal groups."""
    groups = sorted(
        (r for r in ANATOMY.regions if r.kind in PORT_KINDS), key=lambda r: r.y
    )
    assert [g.id for g in groups] == ["ocp-1", "ports-embedded", "ocp-2"]
    first = groups[0]
    for g in groups:
        assert (g.x, g.w, g.h) == (first.x, first.w, first.h), g.id
    assert len(_by_kind("nic")) == 2 and len(_by_kind("ports")) == 1


def test_the_accelerator_is_inside_the_processor_package():
    """The package outline is the bounding box of the cores and the
    accelerator. The accelerator lies within the cores' vertical span and
    directly beside them, so the box it sits in is the processor's; and no
    other region enters that box."""
    cores = _one("cores")
    accel = _one("vran-boost")
    assert len(_by_kind("accelerator")) == 1 and len(_by_kind("cores")) == 1
    assert cores.y <= accel.y and accel.y + accel.h <= cores.y + cores.h
    assert 0 <= accel.x - (cores.x + cores.w) <= 1.5
    x0, y0, x1, y1 = _soc_box()
    assert (y0, y1) == (cores.y, cores.y + cores.h)
    for r in ANATOMY.regions:
        if r.kind in SOC_KINDS:
            continue
        outside = r.x + r.w <= x0 or x1 <= r.x or r.y + r.h <= y0 or y1 <= r.y
        assert outside, f"{r.id} is drawn inside the processor package"


def test_the_accelerator_is_smaller_than_the_cores():
    cores = _one("cores")
    accel = _one("vran-boost")
    assert accel.w * accel.h * 3 < cores.w * cores.h


def test_there_is_no_slot_for_an_accelerator_card():
    """The network-optimized build has no PCIe slot. No region kind names
    one, and the only cards on the map are the two network cards, both on
    the front face."""
    assert not EXPECTED_KINDS & {"slot", "riser", "pcie", "card"}
    for r in ANATOMY.regions:
        label = r.label.lower()
        assert "pcie" not in label and "riser" not in label, r.id
    assert {r.id for r in _by_kind("nic")} == {"ocp-1", "ocp-2"}


def test_one_processor_flanked_by_memory():
    cores = _one("cores")
    dimms = sorted(_by_kind("memory"), key=lambda r: r.y)
    assert len(dimms) == 2
    above, below = dimms
    assert (above.x, above.w, above.h) == (below.x, below.w, below.h)
    assert above.y + above.h <= cores.y and cores.y + cores.h <= below.y


def test_the_sled_has_no_power_supply_of_its_own():
    """One power region, a feed at the rear edge, and its copy says the
    supplies are the chassis's."""
    power = _by_kind("power")
    assert [p.id for p in power] == ["power-in"]
    p = power[0]
    assert p.x + p.w == ANATOMY.width
    assert "no power supply of its own" in p.description
    assert "psu" not in p.label.lower()
    # It is small: a connector, not a supply.
    assert p.w * p.h < _one("cores").w * _one("cores").h / 3


def test_fans_are_at_the_rear_and_span_the_sled():
    fans = sorted(_by_kind("cooling"), key=lambda r: r.y)
    assert [f.id for f in fans] == [f"fan-{i}" for i in range(1, 5)]
    first = fans[0]
    _x0, _y0, x1, _y1 = _soc_box()
    for f in fans:
        assert (f.x, f.w, f.h) == (first.x, first.w, first.h), f.id
        assert f.x >= x1, f.id
    assert fans[-1].y + fans[-1].h - fans[0].y >= 0.9 * ANATOMY.height


def test_front_to_rear_order():
    """Face, processor, storage, fans, DC feed: the order a hand reaching
    in from the front meets them."""
    face_edge = max(r.x + r.w for r in ANATOMY.regions if r.x == 0)
    x0, _y0, x1, _y1 = _soc_box()
    m2 = _one("m2")
    fan = _one("fan-1")
    feed = _one("power-in")
    assert face_edge <= x0 and x1 <= m2.x and m2.x + m2.w <= fan.x
    assert fan.x + fan.w <= feed.x


def test_expected_counts():
    for kind, n in {
        "timing": 1, "nic": 2, "ports": 1, "mgmt": 1, "cores": 1,
        "accelerator": 1, "memory": 2, "storage": 1, "cooling": 4, "power": 1,
    }.items():
        assert len(_by_kind(kind)) == n, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_and_are_local():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "no external image URLs"
            assert "not a Dell product image" in p.credit
            assert (public / p.url.lstrip("/")).is_file(), p.url


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_unpublished_and_claimed_figures_are_labelled():
    """Dell publishes no sector count; the single-server claim is Dell's
    own; the integration of the accelerator predates this sled. The copy
    says each of those."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in stats["Sectors per sled"]
    assert "illustrative" in stats["Sectors per sled"]
    assert "Dell stated" in stats["Status"]
    assert "internal analysis" in ANATOMY.overview
    assert "illustrative" in ANATOMY.overview
    assert "inherited" in ANATOMY.overview
    assert "inherited, not new" in _one("vran-boost").description
    assert "does not say" in _one("ports-embedded").description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
