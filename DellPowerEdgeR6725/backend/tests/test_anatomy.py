"""Geometry/data invariants for the PowerEdge R6725 block map."""

from typing import get_args

from app.anatomy import ANATOMY, DIMM_SLOTS, SOCKETS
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


def test_two_sockets_each_with_a_cooler_and_a_dimm_bank():
    """Two processors, two coolers, two DIMM banks, one of everything else."""
    assert len(_of("cpu")) == SOCKETS == 2
    assert len(_of("coldplate")) == SOCKETS
    assert len(_of("dimm")) == SOCKETS
    assert DIMM_SLOTS == 24
    for kind in EXPECTED_KINDS - {"cpu", "coldplate", "dimm"}:
        assert len(_of(kind)) == 1, kind
    banks = _of("dimm")
    assert banks[0].w * banks[0].h == banks[1].w * banks[1].h, "the banks are twins"
    assert all("12" in b.label for b in banks)


def test_every_cooler_sits_directly_on_its_own_processor():
    """The one idea as geometry: what takes a processor's heat away is drawn
    on that processor, the same width, touching it, with nothing between,
    whether it turns out to be a heat sink or a DLC module."""
    cpus = sorted(_of("cpu"), key=lambda r: r.x)
    coolers = sorted(_of("coldplate"), key=lambda r: r.x)
    for cpu, cooler in zip(cpus, coolers):
        assert (cooler.x, cooler.w) == (cpu.x, cpu.w), (cooler.id, cpu.id)
        assert cooler.y + cooler.h == cpu.y, "the cooler touches its processor"
        assert cooler.id.endswith(cpu.id), "and is named for it"


def test_all_air_passes_the_fan_wall_before_anything_that_makes_heat():
    """Front at the bottom. The fan wall lies behind the drive bays and in
    front of every processor, cooler and DIMM bank, and is at least as wide
    as all of them together: there is no way round it."""
    (fans,) = _of("cooling")
    (drives,) = _of("storage")
    hot = _of("cpu") + _of("coldplate") + _of("dimm")
    assert drives.y >= fans.y + fans.h, "the bays are in front of the fans"
    for r in hot:
        assert r.y + r.h <= fans.y, f"{r.id} is not behind the fan wall"
        assert _x_within(r, fans), f"{r.id} sticks out past the fan wall"
    assert (fans.x, fans.w) == (drives.x, drives.w), "the inlet and the fan wall are the same width"


def test_the_coolant_band_is_the_only_way_from_a_cold_plate_to_the_rear():
    """The tubes lie between the coolers and everything at the rear, and
    cover both coolers' width, so liquid from either plate crosses them to
    leave."""
    (tubes,) = _of("coolant")
    rear = _of("power") + _of("riser") + _of("boot") + _of("network") + _of("management")
    for cooler in _of("coldplate"):
        assert tubes.y + tubes.h <= cooler.y, cooler.id
        assert _x_within(cooler, tubes), cooler.id
    for r in rear:
        assert r.y + r.h <= tubes.y, f"{r.id} is not at the rear of the tubes"
    assert "DLC" in tubes.label, "the label says the band is not on every build"


def test_no_photographs_ship_with_this_twin():
    """None are licensed (see README). If one is added it needs a credit and
    a local file, and this test should become the usual credit check."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.url
    # The manual (one page, its sections named in the label) and the store.
    assert sum("dell.com" in s.url for s in ANATOMY.sources) >= 2, "Dell's own pages carry the claims"
    assert len({s.url for s in ANATOMY.sources}) == len(ANATOMY.sources), "the UI keys sources by URL"


def test_the_third_party_copy_is_labelled_as_one():
    others = [s for s in ANATOMY.sources if "dell.com" not in s.url]
    assert len(others) == 1
    assert "not dell.com" in others[0].label


def test_the_illustrative_build_is_labelled_as_one():
    """The watts of everything that is not a processor are the twin's; the
    stats say so where they give them."""
    build = next(s for s in ANATOMY.stats if s.label == "The twin's build")
    assert build.value.startswith("Illustrative")


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
