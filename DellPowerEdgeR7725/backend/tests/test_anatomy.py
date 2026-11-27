"""Geometry/data invariants for the PowerEdge R7725 block map."""

from typing import get_args

from app.anatomy import (
    ANATOMY,
    CXL_GB,
    CXL_MODULES,
    DIMM_GB,
    DIMM_SLOTS,
    SOCKETS,
    TOTAL_GB,
)
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _x_within(inner, outer) -> bool:
    return outer.x <= inner.x and inner.x + inner.w <= outer.x + outer.w


def _x_overlap(a, b) -> bool:
    return a.x < b.x + b.w and b.x < a.x + a.w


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


def test_two_sockets_each_with_its_own_dimm_bank():
    """Two processors, two DIMM banks, one of everything else that is not a
    NUMA node."""
    assert len(_of("cpu")) == SOCKETS == 2
    assert len(_of("dimm")) == SOCKETS
    for kind in EXPECTED_KINDS - {"cpu", "dimm", "numanode"}:
        assert len(_of(kind)) == 1, kind


def test_the_capacities_add_up():
    assert TOTAL_GB == DIMM_GB + CXL_GB
    assert DIMM_SLOTS == 24 and DIMM_GB % DIMM_SLOTS == 0
    assert CXL_GB % CXL_MODULES == 0
    assert CXL_GB > 0


def test_every_dimm_bank_sits_directly_on_its_own_processor():
    """DIMM memory is the memory with nothing in the way: each bank lies
    within its processor's width, directly above it, with no other region
    between the two."""
    cpus = sorted(_of("cpu"), key=lambda r: r.x)
    banks = sorted(_of("dimm"), key=lambda r: r.x)
    for cpu, bank in zip(cpus, banks):
        assert _x_within(bank, cpu), (bank.id, cpu.id)
        assert bank.y + bank.h <= cpu.y
        gap_top, gap_bottom = bank.y + bank.h, cpu.y
        for r in ANATOMY.regions:
            if r in (cpu, bank):
                continue
            between = r.y < gap_bottom and r.y + r.h > gap_top
            assert not (between and _x_overlap(r, cpu)), f"{r.id} sits between {bank.id} and {cpu.id}"
    assert banks[0].w * banks[0].h == banks[1].w * banks[1].h, "the banks are twins"


def test_the_cxl_memory_is_outside_the_dimm_field_and_behind_the_link():
    """The one idea as geometry. The CXL modules lie strictly to one side of
    every processor and every DIMM bank, and the link strip lies strictly
    between them, covering the full height of the processor and DIMM rows:
    there is no way from a processor to that memory that does not cross it."""
    (link,) = _of("cxllink")
    (cxl,) = _of("cxlmemory")
    near = _of("cpu") + _of("dimm")
    for r in near:
        assert r.x + r.w <= link.x, f"{r.id} is not on the processor side of the link"
    assert link.x + link.w <= cxl.x
    top = min(r.y for r in near)
    bottom = max(r.y + r.h for r in near)
    assert link.y <= top and link.y + link.h >= bottom
    assert link.y <= cxl.y and cxl.y + cxl.h <= link.y + link.h


def test_the_cxl_memory_lives_among_the_expansion_cards():
    """It is not in a motherboard DIMM slot: it shares its column, edge for
    edge, with the PCIe riser slots, because it occupies some of them. The
    drive bays are a different place (Dell describes them as NVMe only)."""
    (cxl,) = _of("cxlmemory")
    (riser,) = _of("riser")
    (nvme,) = _of("storage")
    assert (cxl.x, cxl.w) == (riser.x, riser.w)
    assert not _x_overlap(cxl, nvme)
    for bank in _of("dimm"):
        assert not _x_overlap(cxl, bank)


def test_three_numa_nodes_and_exactly_one_has_no_processor():
    """What the OS sees, drawn over what is there. Each band lies above the
    hardware it describes. Two bands each cover one processor and its DIMM
    bank; the third covers the CXL modules and no processor at all."""
    nodes = sorted(_of("numanode"), key=lambda r: r.x)
    assert len(nodes) == SOCKETS + 1
    cpus = _of("cpu")
    (cxl,) = _of("cxlmemory")
    hardware_top = min(r.y for r in cpus + _of("dimm") + [cxl])
    covers_cpu = []
    for node in nodes:
        assert node.y + node.h <= hardware_top, f"{node.id} is not above the hardware"
        under = [c for c in cpus if _x_overlap(node, c)]
        covers_cpu.append(len(under))
        for c in under:
            assert _x_within(c, node), "a node covers a whole processor or none of it"
    assert sorted(covers_cpu) == [0, 1, 1]
    cpuless = nodes[covers_cpu.index(0)]
    assert _x_within(cxl, cpuless)
    for bank in _of("dimm"):
        assert not _x_overlap(cpuless, bank), "the processor-less node holds no DIMMs"
    for node in nodes:
        if node is not cpuless:
            assert not _x_overlap(node, cxl)
            assert sum(_x_within(b, node) for b in _of("dimm")) == 1


def test_the_memories_are_drawn_in_proportion_to_capacity():
    """The expansion must not be flattered: the CXL block's drawn area over
    the DIMM banks' combined area matches CXL_GB / DIMM_GB within 5%."""
    (cxl,) = _of("cxlmemory")
    dimm_area = sum(r.w * r.h for r in _of("dimm"))
    drawn = (cxl.w * cxl.h) / dimm_area
    actual = CXL_GB / DIMM_GB
    assert abs(drawn - actual) / actual < 0.05, (drawn, actual)


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "local files only"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.url


def test_the_illustrative_build_is_labelled_as_one():
    """The DIMM and CXL quantities are this twin's build, not a Dell
    configuration; the stats say so where they give them."""
    values = " ".join(s.value for s in ANATOMY.stats)
    assert "illustrative" in values.lower()
    assert f"{TOTAL_GB:,}" in values


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
