"""Geometry and data invariants for the XE7740 map, in both populations.

Two tests the template carried are gone on purpose. The photograph test is
replaced by ``test_no_photographs_ship``: no licensed photograph of this
server exists in the repo. The isometric-depth test is deleted with the
isometric view: the map already separates the two stacked zones into two
panels, and per-region heights would have been invented numbers."""

from typing import get_args

import pytest

from app.anatomy import ANATOMY, ANATOMY_FULL, POPULATION_LIST, ZONES, anatomy_for
from app.engine import (
    DW_CAP_WATTS,
    DW_SLOTS,
    GPU_SLOTS,
    MAX_INLET_C,
    POPULATIONS,
    SW_CAP_WATTS,
)
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
MAPS = {pop: anatomy_for(pop) for pop in POPULATIONS}


def _cage(anatomy):
    return [r for r in anatomy.regions if r.kind == "gpu"]


@pytest.mark.parametrize("pop", sorted(MAPS))
def test_regions_are_unique_in_bounds_and_positive(pop):
    regions = MAPS[pop].regions
    ids = [r.id for r in regions]
    assert len(ids) == len(set(ids))
    for r in regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
        assert r.description.strip(), r.id
        assert r.label.strip(), r.id


@pytest.mark.parametrize("pop", sorted(MAPS))
def test_regions_do_not_overlap(pop):
    rs = MAPS[pop].regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x or b.x + b.w <= a.x
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_the_default_map_is_the_double_wide_population():
    assert ANATOMY.model_dump() == MAPS["dw"].model_dump()
    assert ANATOMY_FULL.model_dump() == MAPS["sw"].model_dump()


def test_both_populations_are_served_as_data():
    """The endpoint carries each cage; the numbers on it are the engine's."""
    by_id = {p.id: p for p in POPULATION_LIST}
    assert set(by_id) == set(POPULATIONS) == {"dw", "sw"}
    dw, sw = by_id["dw"], by_id["sw"]
    assert (dw.card_count, dw.slots_per_card, dw.card_cap_watts) == (8, 2, DW_CAP_WATTS)
    assert (sw.card_count, sw.slots_per_card, sw.card_cap_watts) == (16, 1, SW_CAP_WATTS)
    assert (dw.max_inlet_c, sw.max_inlet_c) == (MAX_INLET_C["dw"], MAX_INLET_C["sw"])
    assert dw.card_count * dw.slots_per_card == sw.card_count * sw.slots_per_card == 16
    for pop in (dw, sw):
        assert len(pop.regions) == pop.card_count
        assert [r.model_dump() for r in pop.regions] == [r.model_dump() for r in _cage(MAPS[pop.id])]
        assert all(r.kind == "gpu" for r in pop.regions)


def test_switching_population_changes_the_cage_and_nothing_else():
    rest = {
        pop: [r.model_dump() for r in MAPS[pop].regions if r.kind != "gpu"]
        for pop in MAPS
    }
    assert rest["dw"] == rest["sw"]
    assert MAPS["dw"].stats == MAPS["sw"].stats
    assert [r.id for r in _cage(MAPS["dw"])] != [r.id for r in _cage(MAPS["sw"])]


def test_slot_ids_follow_dells_numbering():
    """Sixteen GPU slots, 21 to 36; a double-wide card sits in an odd one."""
    assert [r.id for r in _cage(MAPS["sw"])] == [f"slot-{n}" for n in GPU_SLOTS]
    assert [r.id for r in _cage(MAPS["dw"])] == [f"slot-{n}" for n in DW_SLOTS]
    assert GPU_SLOTS == tuple(range(21, 37))
    assert all(n % 2 == 1 for n in DW_SLOTS) and len(DW_SLOTS) == 8


def test_the_eight_card_ids_are_a_subset_of_the_sixteen_card_ids():
    """Which is why the sixteen-card map resolves every id the trace or the
    tour names, whichever population a step is in."""
    assert {r.id for r in MAPS["dw"].regions} < {r.id for r in MAPS["sw"].regions}


def test_a_double_wide_card_covers_its_slot_and_the_next():
    """Drawn as data: the card's box spans exactly the odd slot it plugs into
    and the even slot beside it, and the two cages fill the same space."""
    thin = {r.id: r for r in _cage(MAPS["sw"])}
    for card in _cage(MAPS["dw"]):
        n = int(card.id.split("-")[1])
        own, neighbour = thin[f"slot-{n}"], thin[f"slot-{n + 1}"]
        assert card.x == own.x
        assert card.x + card.w == pytest.approx(neighbour.x + neighbour.w)
        assert (card.y, card.h) == (own.y, own.h)
    for pop in MAPS:
        sizes = {(r.w, r.h) for r in _cage(MAPS[pop])}
        assert len(sizes) == 1, "cards of one population are drawn identically"

    def extent(regions):
        return (min(r.x for r in regions), max(r.x + r.w for r in regions))

    lo, hi = extent(_cage(MAPS["dw"]))
    lo2, hi2 = extent(_cage(MAPS["sw"]))
    assert lo == lo2 and hi == pytest.approx(hi2)


def test_the_two_zones_hold_what_dell_puts_in_them():
    """Supplies 1 and 2, the processors, the DIMMs and the drive bay are in
    the CPU zone; supplies 3 to 8, the cage, the front fans and the rear
    slots are in the GPU zone. Every region is inside exactly one zone."""
    zones = {z.id: z for z in ZONES}
    assert set(zones) == {"cpu-zone", "gpu-zone"}

    def inside(r, z):
        return z.x <= r.x and r.x + r.w <= z.x + z.w + 1e-6 and z.y <= r.y and r.y + r.h <= z.y + z.h + 1e-6

    home = {}
    for r in ANATOMY_FULL.regions:
        owners = [z.id for z in ZONES if inside(r, z)]
        assert len(owners) == 1, (r.id, owners)
        home[r.id] = owners[0]
    cpu_zone = {i for i, z in home.items() if z == "cpu-zone"}
    assert cpu_zone == {
        "e3s-bay", "mid-fans", "dimms-0", "cpu-0", "cpu-1", "dimms-1", "dc-scm", "psu-1", "psu-2",
    }
    assert {f"psu-{n}" for n in range(3, 9)} <= set(home) - cpu_zone
    assert {"gpu-fans", "boss-n1", "pcie-6-9", "ocp", "pcie-1-4"} <= set(home) - cpu_zone
    a, b = zones["cpu-zone"], zones["gpu-zone"]
    assert a.x + a.w <= b.x, "the two panels do not overlap"


def test_expected_counts():
    kinds = [r.kind for r in ANATOMY_FULL.regions]
    assert kinds.count("power") == 8
    assert kinds.count("compute") == 2 and kinds.count("memory") == 2
    assert kinds.count("cooling") == 2 and kinds.count("management") == 1
    assert kinds.count("gpu") == 16
    assert set(kinds) == EXPECTED_KINDS


def test_no_photographs_ship():
    """None is licensed for this twin, so none is referenced anywhere."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY_FULL.regions)


def test_stats_sources_and_overview():
    assert ANATOMY.stats and ANATOMY.overview.strip()
    assert len(ANATOMY.sources) >= 10
    assert all(s.url.startswith("https://www.dell.com/") for s in ANATOMY.sources)
    values = " ".join(s.value for s in ANATOMY.stats)
    for needle in ("600 W", "75 W", "3,200 W", "2,900 W", "3,360 W", "4 TB", "122.88 TB"):
        assert needle in values, needle


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data and "zones" in data
    pop = data["populations"][0]
    assert {"cardCount", "slotsPerCard", "cardCapWatts", "maxInletC", "exampleCard"} <= set(pop)
