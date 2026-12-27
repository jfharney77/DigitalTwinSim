"""Geometry/data invariants for the R9825 map. The drawing carries the twin's
idea: thirteen boxes on one side, one on the other, at the same scale."""

from typing import get_args

from app.anatomy import ANATOMY, OLD_SERVER_COUNT, UNITS_PER_RU
from app.engine import NEW_RU, OLD_RU_EACH, OLD_SERVERS
from app.models import NEW_SERVER_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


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


def test_the_old_row_is_thirteen_identical_servers_in_one_column():
    """Nothing about any one old server is special: same size, same x, one
    column, evenly pitched at two rack units."""
    old = sorted(_by_kind("legacy"), key=lambda r: r.y)
    assert len(old) == OLD_SERVER_COUNT == OLD_SERVERS == 13
    assert [r.id for r in old] == [f"old-s{i:02d}" for i in range(1, 14)]
    first = old[0]
    for r in old:
        assert (r.x, r.w, r.h) == (first.x, first.w, first.h), r.id
    pitches = {round(b.y - a.y, 6) for a, b in zip(old, old[1:])}
    assert pitches == {OLD_RU_EACH * UNITS_PER_RU}
    assert first.h <= OLD_RU_EACH * UNITS_PER_RU


def test_the_footprint_is_drawn_to_the_old_rows_scale():
    """3U beside 26U: the footprint's height over the old column's pitch
    span is 3/26, and it is as wide as an old server."""
    old = sorted(_by_kind("legacy"), key=lambda r: r.y)
    (foot,) = _by_kind("footprint")
    column = len(old) * OLD_RU_EACH * UNITS_PER_RU
    assert foot.h == NEW_RU * UNITS_PER_RU
    assert abs(foot.h / column - NEW_RU / (OLD_SERVERS * OLD_RU_EACH)) < 1e-9
    assert foot.w == old[0].w
    # It stands on the same floor line as the bottom of the old column.
    assert abs((foot.y + foot.h) - (old[-1].y + old[-1].h)) < 1e-6


def test_the_old_column_is_much_taller_than_the_footprint():
    old = _by_kind("legacy")
    (foot,) = _by_kind("footprint")
    span = max(r.y + r.h for r in old) - min(r.y for r in old)
    assert span > 8 * foot.h
    assert sum(r.w * r.h for r in old) > 7 * foot.w * foot.h


def test_the_network_lies_strictly_between_the_two_sides():
    (net,) = _by_kind("network")
    old = _by_kind("legacy")
    assert max(r.x + r.w for r in old) < net.x
    for r in ANATOMY.regions:
        if r.kind in NEW_SERVER_KINDS or r.kind == "footprint":
            assert net.x + net.w < r.x, r.id
    # It is as tall as the old column: every old server reaches it.
    assert net.y <= min(r.y for r in old)
    assert net.y + net.h >= max(r.y + r.h for r in old) - 1e-6


def test_airflow_axis_front_to_rear():
    """Drives, then fans, then memory and processors, then the rear: the
    order air meets them."""
    bay = _one("e3s-bay")
    fans = _by_kind("cooling")
    silicon = _by_kind("cpu") + _by_kind("memory")
    rear = _by_kind("pcie") + _by_kind("management") + _by_kind("power")
    for f in fans:
        assert bay.x + bay.w <= f.x, f.id
        for s in silicon:
            assert f.x + f.w <= s.x, (f.id, s.id)
    for s in silicon:
        for r in rear:
            assert s.x + s.w <= r.x, (s.id, r.id)
    assert len({r.x + r.w for r in rear}) == 1, "the rear parts share one face"


def test_five_identical_fans_span_the_bay():
    fans = sorted(_by_kind("cooling"), key=lambda r: r.y)
    bay = _one("e3s-bay")
    assert [f.id for f in fans] == [f"fan-{i}" for i in range(1, 6)]
    first = fans[0]
    for f in fans:
        assert (f.x, f.w, f.h) == (first.x, first.w, first.h), f.id
    assert fans[0].y == bay.y
    assert abs(fans[-1].y + fans[-1].h - (bay.y + bay.h)) < 1e-6


def test_two_identical_processors_each_between_two_memory_banks():
    cpus = sorted(_by_kind("cpu"), key=lambda r: r.y)
    dimms = _by_kind("memory")
    assert len(cpus) == 2 and len(dimms) == 4
    assert (cpus[0].w, cpus[0].h, cpus[0].x) == (cpus[1].w, cpus[1].h, cpus[1].x)
    assert len({(d.w, d.h) for d in dimms}) == 1
    for cpu in cpus:
        row = sorted((d for d in dimms if d.y == cpu.y and d.h == cpu.h), key=lambda d: d.x)
        assert len(row) == 2, cpu.id
        assert row[0].x + row[0].w <= cpu.x and cpu.x + cpu.w <= row[1].x, cpu.id


def test_one_processor_is_drawn_larger_than_any_old_server():
    """256 cores against 32: the drawing does not shrink the part that
    replaces eight servers below the size of one of them."""
    old = _by_kind("legacy")[0]
    for cpu in _by_kind("cpu"):
        assert cpu.w * cpu.h > old.w * old.h


def test_expected_counts():
    for kind, n in {
        "legacy": 13, "network": 1, "footprint": 1, "storage": 1,
        "cooling": 5, "cpu": 2, "memory": 4, "pcie": 2, "management": 1,
        "power": 2,
    }.items():
        assert len(_by_kind(kind)) == n, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_and_are_local():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "no external image URLs"
            assert "not a Dell product image" in p.credit


def test_the_schematic_ships():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_unpublished_details_are_said_to_be_unpublished():
    """Dell's baseline for 13 to 1, the processors' power ratings and the
    iDRAC version are not in the sources; the copy says so."""
    old = _by_kind("legacy")[0]
    assert "has not published" in old.description
    assert "illustrative" in old.description
    for cpu in _by_kind("cpu"):
        assert "lists no model numbers or power ratings" in cpu.description
    assert "does not state the version" in _one("idrac").description


def test_availability_is_stated_as_announced():
    from app.leveling import LEVELS, leveled

    for level in LEVELS:
        overview = leveled(ANATOMY, level).overview
        assert "2026" in overview, level
    availability = next(s for s in ANATOMY.stats if s.label == "Availability")
    assert "Announced" in availability.value and "2H 2026" in availability.value


def test_dells_claim_is_labelled_as_dells():
    claim = next(s for s in ANATOMY.stats if "claim" in s.label)
    assert claim.label.startswith("Dell's")
    assert "unpublished" in claim.value


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
