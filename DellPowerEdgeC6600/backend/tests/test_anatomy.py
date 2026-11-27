"""Geometry/data invariants for the C6600 enclosure map. The geometry is the
lesson: only power, cooling and their boards cross a lane boundary."""

from typing import get_args

from app.anatomy import ANATOMY, LANE_H, LANE_Y, SLEDS
from app.engine import count_shared_beyond_plant
from app.models import PLANT_KINDS, ChassisRegion, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PER_SLED_KINDS = EXPECTED_KINDS - set(PLANT_KINDS)


def _sled(r) -> int | None:
    suffix = r.id.rpartition("-")[2]
    return int(suffix[1:]) if suffix[:1] == "s" and suffix[1:].isdigit() else None


def _lanes_crossed(r) -> set[int]:
    return {
        s for s in SLEDS
        if r.y < LANE_Y[s] + LANE_H and LANE_Y[s] < r.y + r.h
    }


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


def test_lanes_do_not_touch():
    """Four lanes with a visible gap between each pair."""
    ys = [LANE_Y[s] for s in SLEDS]
    assert ys == sorted(ys)
    for a, b in zip(SLEDS, SLEDS[1:]):
        assert LANE_Y[a] + LANE_H < LANE_Y[b]


def test_everything_that_is_not_plant_sits_inside_exactly_one_lane():
    """A sled's processor, iDRAC, ports and drive bays are drawn wholly
    inside that sled's lane: nothing a sled owns reaches into a neighbour's."""
    for r in ANATOMY.regions:
        if r.kind in PLANT_KINDS:
            continue
        sled = _sled(r)
        assert sled in SLEDS, f"{r.id} is not plant and belongs to no sled"
        assert LANE_Y[sled] <= r.y and r.y + r.h <= LANE_Y[sled] + LANE_H, r.id
        assert _lanes_crossed(r) == {sled}, r.id


def test_everything_that_crosses_a_lane_boundary_is_power_or_cooling():
    """The lesson, stated the other way round: every shape that touches
    more than one lane is a fan, a power supply, or the distribution
    boards, and each of those touches all four."""
    crossers = [r for r in ANATOMY.regions if len(_lanes_crossed(r)) > 1]
    assert crossers, "nothing is drawn as shared"
    for r in crossers:
        assert r.kind in {"cooling", "power", "distribution"}, r.id
        assert _lanes_crossed(r) == set(SLEDS), f"{r.id} serves only some sleds"
    kinds = {r.kind for r in crossers}
    assert kinds == {"cooling", "power", "distribution"}


def test_every_fan_and_every_supply_serves_all_four_sleds():
    for r in ANATOMY.regions:
        if r.kind in {"cooling", "power"}:
            assert _lanes_crossed(r) == set(SLEDS), r.id


def test_shared_counts_match_the_enclosure():
    """Dell: up to four hot-swap fans, two power supplies, one CM board."""
    count = lambda kind: sum(1 for r in ANATOMY.regions if r.kind == kind)  # noqa: E731
    assert count("cooling") == 4
    assert count("power") == 2
    assert count("distribution") == 1
    assert count("chassis") == 1


def test_the_four_lanes_are_identical():
    """Same parts, same sizes, same x positions in every lane: no sled is
    special, and the enclosure gives each the same things."""
    def shape(sled):
        return sorted(
            (r.id.rpartition("-")[0], r.kind, r.x, r.w, r.h, r.y - LANE_Y[sled])
            for r in ANATOMY.regions if _sled(r) == sled
        )
    first = shape(1)
    assert len(first) == 4
    for sled in SLEDS[1:]:
        assert shape(sled) == first, f"sled {sled} is drawn differently"


def test_every_sled_has_one_of_each_thing_it_owns():
    for sled in SLEDS:
        kinds = sorted(r.kind for r in ANATOMY.regions if _sled(r) == sled)
        assert kinds == sorted(PER_SLED_KINDS), f"sled {sled}: {kinds}"


def test_there_are_four_management_controllers_and_none_for_the_chassis():
    """One iDRAC per sled; the chassis board is not a management console."""
    mgmt = [r for r in ANATOMY.regions if r.kind == "management"]
    assert sorted(_sled(r) for r in mgmt) == SLEDS


def test_the_chassis_board_is_small_and_outside_every_lane():
    """The enclosure's one piece of shared logic is the smallest thing a
    sled could mistake for a controller: smaller than any sled's processor
    block, smaller than any iDRAC, and in nobody's lane."""
    cm = next(r for r in ANATOMY.regions if r.kind == "chassis")
    assert _lanes_crossed(cm) == set()
    for r in ANATOMY.regions:
        if r.kind in {"compute", "management"}:
            assert cm.w * cm.h < r.w * r.h, r.id


def test_the_plant_sits_between_the_bays_and_the_sleds():
    """Front to rear: drive bays, then fans, supplies and distribution,
    then each sled's processor, iDRAC and ports."""
    bays = [r for r in ANATOMY.regions if r.kind == "storage"]
    plant = [r for r in ANATOMY.regions if r.kind in {"cooling", "power", "distribution"}]
    cpus = [r for r in ANATOMY.regions if r.kind == "compute"]
    assert max(r.x + r.w for r in bays) <= min(r.x for r in plant)
    assert max(r.x + r.w for r in plant) <= min(r.x for r in cpus)
    for sled in SLEDS:
        cpu, idrac, nic = (
            next(r for r in ANATOMY.regions if r.id == f"{p}-s{sled}")
            for p in ("cpu", "idrac", "nic")
        )
        assert cpu.x + cpu.w <= idrac.x and idrac.x + idrac.w <= nic.x


def test_the_map_shares_nothing_beyond_the_plant():
    assert count_shared_beyond_plant(ANATOMY.regions) == 0


def test_the_shared_counter_would_count_a_shared_part():
    """The zero is not vacuous: draw one datastore across the lanes, or one
    console for the whole chassis, and the counter sees it."""
    pool = ChassisRegion(
        id="datastore", kind="storage", label="pool", x=2, y=10, w=11, h=43,
        description="x",
    )
    assert count_shared_beyond_plant([*ANATOMY.regions, pool]) >= 1
    console = ChassisRegion(
        id="chassis-console", kind="management", label="cmc", x=30, y=2, w=5, h=5,
        description="x",
    )
    assert count_shared_beyond_plant([*ANATOMY.regions, console]) == 1
    straddler = ChassisRegion(
        id="nic-s1", kind="network", label="switch", x=81, y=10, w=17, h=20,
        description="x",
    )
    others = [r for r in ANATOMY.regions if r.id != "nic-s1"]
    assert count_shared_beyond_plant([*others, straddler]) >= 1


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "photos are local files only"


def test_the_illustration_exists_and_is_credited_as_ours():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert ANATOMY.photo is not None
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()
    assert "not a Dell product image" in ANATOMY.photo.credit


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "links" not in data
