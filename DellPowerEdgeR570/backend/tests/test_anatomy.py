"""Geometry/data invariants for the R570 floorplan. The drawing carries the
server's limits: one processor, sixteen memory slots in two banks, three
double-wide positions, two supply bays."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind
from app.presets import ACCELERATOR_SLOTS, DIMM_SLOTS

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


def test_same_canvas_as_the_r770_twin():
    """Drawn on the two-socket R770's 100 x 46 canvas so the two floorplans
    can be compared."""
    assert (ANATOMY.width, ANATOMY.height) == (100, 46)


def test_one_processor_flanked_by_two_banks_of_eight():
    """One socket, and sixteen slots: the label on each bank says eight, and
    the bar holds nothing else."""
    cpus = _by_kind("cpu")
    assert [c.id for c in cpus] == ["cpu"]
    cpu = cpus[0]
    banks = sorted(_by_kind("memory"), key=lambda r: r.y)
    assert len(banks) == 2
    assert all("8 slots" in b.label for b in banks)
    assert 8 * len(banks) == DIMM_SLOTS
    above, below = banks
    assert above.y + above.h <= cpu.y and cpu.y + cpu.h <= below.y
    assert (above.x, above.w, above.h) == (below.x, below.w, below.h)
    assert above.x <= cpu.x and cpu.x + cpu.w <= above.x + above.w


def test_exactly_three_double_wide_positions():
    accels = sorted(_by_kind("accelerator"), key=lambda r: r.y)
    assert [a.id for a in accels] == ["accel-1", "accel-2", "accel-3"]
    assert len(accels) == ACCELERATOR_SLOTS
    first = accels[0]
    for a in accels:
        assert (a.x, a.w, a.h) == (first.x, first.w, first.h), a.id
        assert a.x + a.w == ANATOMY.width, "an accelerator position reaches the rear face"


def test_two_supply_bays_in_the_rear_corners_with_the_cards_between():
    psus = sorted(_by_kind("power"), key=lambda r: r.y)
    assert [p.id for p in psus] == ["psu-1", "psu-2"]
    top, bottom = psus
    assert top.w == bottom.w and top.h == bottom.h
    assert top.y == 0 and bottom.y + bottom.h == ANATOMY.height
    assert top.x + top.w == ANATOMY.width and bottom.x + bottom.w == ANATOMY.width
    for kind in ("accelerator", "network", "boot", "scm"):
        for r in _by_kind(kind):
            assert top.y + top.h <= r.y and r.y + r.h <= bottom.y, r.id


def test_airflow_axis_front_to_rear():
    """Drives, then fans, then the processor and memory, then the rear."""
    bay = _one("drive-bay")
    fans = _by_kind("cooling")
    bar = _by_kind("cpu") + _by_kind("memory")
    rear = _by_kind("power") + _by_kind("accelerator") + _by_kind("scm")
    assert bay.x == 0 and bay.h == ANATOMY.height
    for f in fans:
        assert bay.x + bay.w <= f.x
        assert f.x + f.w <= min(r.x for r in bar), f.id
    assert max(r.x + r.w for r in bar) <= _one("hpm-rear").x
    assert _one("hpm-rear").x + _one("hpm-rear").w <= min(r.x for r in rear)


def test_six_identical_fan_positions_span_the_chassis():
    """The manual says up to six fans; the description records that the
    product page says four."""
    fans = sorted(_by_kind("cooling"), key=lambda r: r.y)
    assert [f.id for f in fans] == [f"fan-{i}" for i in range(1, 7)]
    first = fans[0]
    for f in fans:
        assert (f.x, f.w, f.h) == (first.x, first.w, first.h), f.id
        assert "up to six" in f.description and "four hot-plug fans" in f.description
    assert fans[-1].y + fans[-1].h - fans[0].y >= 0.9 * ANATOMY.height


def test_expected_counts():
    for kind, n in {
        "storage": 1, "cooling": 6, "cpu": 1, "memory": 2, "hpm": 1,
        "distribution": 1, "accelerator": 3, "network": 1, "boot": 1,
        "scm": 1, "power": 2,
    }.items():
        assert len(_by_kind(kind)) == n, kind


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_no_photographs_are_shipped():
    """None are licensed for this product."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and "dell.com" in s.url, s.label


def test_the_stats_state_both_ceilings_and_the_default_supply():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert stats["Memory ceiling, E-core"].startswith("1 TB")
    assert stats["Memory ceiling, P-core"].startswith("4 TB")
    assert stats["Memory slots"].startswith(str(DIMM_SLOTS))
    assert "1+0" in stats["Default supply, US store"]


def test_unpublished_details_are_said_to_be_unpublished():
    """Why the E-core list stops at 64 GB and what "R1S" means are not in
    the pages read; the copy says so and does not guess."""
    for bank in _by_kind("memory"):
        assert "does not say why" in bank.description
        assert "does not guess" in bank.description
    assert "do not define" in _one("cpu").description
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert stats['What Dell\'s "R1S option" means'] == "Not published on the pages read"
    for accel in _by_kind("accelerator"):
        assert "this drawing's choice" in accel.description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
