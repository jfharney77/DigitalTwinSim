"""Geometry/data invariants for the XE9780 server map and its baseboard wiring."""

from typing import get_args

from app.anatomy import ANATOMY, HOST_Y0, HOST_Y1, TRAY_Y0, TRAY_Y1
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
GPUS = [f"g{i}" for i in range(1, 9)]
GPU_IDS = {f"gpu-{g}" for g in GPUS}
BY_ID = {r.id: r for r in ANATOMY.regions}
#: Everything that is part of the HGX baseboard.
BASEBOARD_KINDS = {"gpu", "nvswitch", "supernic", "fabricport"}
#: Everything that belongs to the host.
HOST_KINDS = {"compute", "slot", "storage", "management"}


def _kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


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


def test_eight_identical_gpus():
    gpus = _kind("gpu")
    assert {r.id for r in gpus} == GPU_IDS
    first = gpus[0]
    for r in gpus[1:]:
        assert r.w == first.w and r.h == first.h, f"{r.id} differs in size"


def test_the_network_is_drawn_on_the_gpu_board():
    """The lesson, in space: every SuperNIC and every OSFP cage lies inside
    the vertical band the GPUs occupy, and that band is the tray's."""
    gpus = _kind("gpu")
    band_top = min(r.y for r in gpus)
    band_bottom = max(r.y + r.h for r in gpus)
    assert (band_top, band_bottom) == (TRAY_Y0, TRAY_Y1)
    for r in ANATOMY.regions:
        if r.kind in BASEBOARD_KINDS:
            assert band_top <= r.y and r.y + r.h <= band_bottom + 1e-6, r.id


def test_no_host_part_and_no_slot_is_in_the_gpu_tray_band():
    """The host band sits strictly above the tray band, with a gap, and
    every PCIe slot is in the host band: no slot is beside a GPU."""
    assert HOST_Y1 < TRAY_Y0
    for r in ANATOMY.regions:
        if r.kind in HOST_KINDS:
            assert HOST_Y0 <= r.y and r.y + r.h <= HOST_Y1, r.id
            assert r.y + r.h < TRAY_Y0, r.id


def test_each_gpu_has_its_own_supernic_and_port_in_order_along_the_tray():
    """One SuperNIC and one cage per GPU, paired by id suffix and drawn in
    the same row as each other; left to right the tray reads GPUs, NVLink
    switches, SuperNICs, ports, with the ports at the tray's edge."""
    nics = _kind("supernic")
    ports = _kind("fabricport")
    assert {r.id for r in nics} == {f"supernic-{g}" for g in GPUS}
    assert {r.id for r in ports} == {f"port-{g}" for g in GPUS}
    switch = BY_ID["nvswitch"]
    gpu_right = max(r.x + r.w for r in _kind("gpu"))
    assert gpu_right <= switch.x
    for g in GPUS:
        nic, port = BY_ID[f"supernic-{g}"], BY_ID[f"port-{g}"]
        assert (nic.y, nic.h) == (port.y, port.h), g
        assert (nic.w, nic.h) == (nics[0].w, nics[0].h), g
        assert (port.w, port.h) == (ports[0].w, ports[0].h), g
        assert switch.x + switch.w <= nic.x and nic.x + nic.w <= port.x, g
    rightmost = max(r.x + r.w for r in ANATOMY.regions if r.kind in BASEBOARD_KINDS)
    assert all(p.x + p.w == rightmost for p in ports)


def test_the_wiring_is_complete_and_stays_on_the_baseboard():
    """24 links: each GPU to the NVLink switches, to its SuperNIC, and the
    SuperNIC to its cage. Every link end is a baseboard part; no link
    touches a slot, the host, or anything else."""
    links = ANATOMY.links
    assert len(links) == 24 and len({l.id for l in links}) == 24
    for l in links:
        assert BY_ID[l.a].kind in BASEBOARD_KINDS, l.id
        assert BY_ID[l.b].kind in BASEBOARD_KINDS, l.id
    nvl = {(l.a, l.b) for l in links if l.kind == "nvlink"}
    assert nvl == {(g, "nvswitch") for g in GPU_IDS}
    fab = {(l.a, l.b) for l in links if l.kind == "fabric"}
    assert fab == (
        {(f"gpu-{g}", f"supernic-{g}") for g in GPUS}
        | {(f"supernic-{g}", f"port-{g}") for g in GPUS}
    )


def test_four_slots_and_eight_ports():
    """A B300 build's counts, per Dell: four card slots, eight embedded
    cages. Fewer slots than GPUs is what makes the on-board network a
    necessity and not a preference."""
    slots = _kind("slot")
    assert len(slots) == 4
    assert len(_kind("fabricport")) == 8
    first = slots[0]
    for r in slots:
        assert (r.w, r.h, r.y) == (first.w, first.h, first.y), r.id


def test_the_gpu_fans_cover_the_whole_gpu_field():
    """Air is the only coolant: the three GPU fan banks together span the
    full height of the tray band with no row of GPUs left out, and sit
    upstream (left) of every GPU."""
    banks = sorted(
        (r for r in _kind("airflow") if r.id.startswith("gpu-fans")),
        key=lambda r: r.y,
    )
    assert len(banks) == 3
    assert banks[0].y == TRAY_Y0 and banks[-1].y + banks[-1].h == TRAY_Y1
    assert len({(r.w, r.h) for r in banks}) == 1
    for a, b in zip(banks, banks[1:]):
        assert b.y - (a.y + a.h) <= 1.0, "a gap in the fan wall"
    for g in _kind("gpu"):
        assert all(f.x + f.w <= g.x for f in banks), g.id
    cpu_fans = [r for r in _kind("airflow") if r.id == "cpu-fans"]
    assert len(cpu_fans) == 1 and cpu_fans[0].y + cpu_fans[0].h <= HOST_Y1


def test_the_gpu_field_dominates_the_map():
    area: dict[str, float] = {}
    for r in ANATOMY.regions:
        area[r.kind] = area.get(r.kind, 0.0) + r.w * r.h
    gpu_area = area.pop("gpu")
    for kind, a in area.items():
        assert gpu_area > a, f"{kind} ({a}) out-draws the GPU field ({gpu_area})"


def test_two_equal_power_banks_underlie_everything():
    banks = _kind("power")
    assert len(banks) == 2
    assert (banks[0].w, banks[0].h) == (banks[1].w, banks[1].h)
    for r in ANATOMY.regions:
        if r.kind != "power":
            assert r.y + r.h <= min(b.y for b in banks), r.id


def test_expected_shared_counts():
    assert len(_kind("airflow")) == 4
    for kind in ("compute", "storage", "management", "nvswitch"):
        assert len(_kind(kind)) == 1, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "local, self-made visuals only"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "links" in data and set(data["links"][0]) == {"id", "kind", "a", "b"}
