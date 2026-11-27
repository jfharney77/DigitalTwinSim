"""Geometry/data invariants for the R9810 floorplan. The drawing carries the
twin's idea: there is one processor, all the memory touches it, and there is
nothing drawn, or drawable, between two sockets."""

from typing import get_args

from app.anatomy import ANATOMY, CHANNELS_PER_BANK
from app.models import RegionKind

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


def test_same_canvas_as_the_r760_and_r770_twins():
    """Drawn on the two-socket servers' 100 x 46 canvas so the floorplans
    can be compared."""
    assert (ANATOMY.width, ANATOMY.height) == (100, 46)


def test_there_is_exactly_one_processor():
    cpus = _by_kind("cpu")
    assert [c.id for c in cpus] == ["cpu"]


def test_there_is_no_inter_socket_link_to_draw():
    """No region kind exists for a link between sockets, so one cannot be
    added without changing the model; and no region is named for one."""
    for kind in EXPECTED_KINDS:
        assert kind not in {"link", "upi", "interconnect", "socketlink"}
    for r in ANATOMY.regions:
        assert "upi" not in r.id and "link" not in r.id, r.id


def test_the_processor_sits_on_the_centre_line():
    """Where a two-socket board has the gap between its processors, this
    one has its only processor."""
    cpu = _one("cpu")
    assert cpu.y + cpu.h / 2 == ANATOMY.height / 2
    assert cpu.y < ANATOMY.height / 2 < cpu.y + cpu.h


def test_the_processor_is_the_largest_thing_on_the_board():
    cpu = _one("cpu")
    for r in ANATOMY.regions:
        if r.kind in {"memory", "riser", "network", "boot", "management", "power", "cooling"}:
            assert cpu.w * cpu.h > r.w * r.h, r.id


def test_four_identical_memory_banks_mirror_across_the_processor():
    """Sixteen channels in four banks, two each side of the one socket,
    and the arrangement is symmetric about the socket's centre line: no
    bank is the far bank."""
    cpu = _one("cpu")
    axis = cpu.y + cpu.h / 2
    banks = sorted(_by_kind("memory"), key=lambda r: r.y)
    assert len(banks) == 4 and len(banks) * CHANNELS_PER_BANK == 16
    first = banks[0]
    for b in banks:
        assert (b.x, b.w, b.h) == (first.x, first.w, first.h), b.id
    above = [b for b in banks if b.y + b.h <= cpu.y]
    below = [b for b in banks if b.y >= cpu.y + cpu.h]
    assert len(above) == len(below) == 2
    for a, b in zip(above, reversed(below)):
        assert abs((axis - (a.y + a.h / 2)) - ((b.y + b.h / 2) - axis)) < 1e-9, (a.id, b.id)


def test_every_memory_bank_spans_the_processor_with_only_memory_between():
    """Each bank overlaps the processor's width, and the strip between a
    bank and the processor holds nothing but other memory banks. In a
    two-socket drawing this fails: the other processor is in the way."""
    cpu = _one("cpu")
    for bank in _by_kind("memory"):
        assert bank.x <= cpu.x and cpu.x + cpu.w <= bank.x + bank.w, bank.id
        lo, hi = sorted([(bank.y, bank.y + bank.h), (cpu.y, cpu.y + cpu.h)])
        gap_top, gap_bottom = lo[1], hi[0]
        for r in ANATOMY.regions:
            if r.id in {bank.id, "cpu"} or r.kind == "memory":
                continue
            in_x = r.x < bank.x + bank.w and r.x + r.w > bank.x
            in_y = r.y < gap_bottom and r.y + r.h > gap_top
            assert not (in_x and in_y), f"{r.id} sits between {bank.id} and the processor"


def test_airflow_axis_front_to_rear():
    """Drives, then fans, then the board, then the rear cards."""
    bay = _one("drive-bay")
    fans = _by_kind("cooling")
    board = [r for r in ANATOMY.regions if r.kind in {"cpu", "memory"}]
    board_x0 = min(r.x for r in board)
    board_x1 = max(r.x + r.w for r in board)
    assert bay.x == 0 and bay.h == ANATOMY.height
    for f in fans:
        assert bay.x + bay.w <= f.x and f.x + f.w <= board_x0, f.id
    for kind in ("riser", "network", "boot", "management", "power"):
        for r in _by_kind(kind):
            assert board_x1 <= r.x, r.id
            assert r.x + r.w == ANATOMY.width, f"{r.id} does not reach the rear face"


def test_six_identical_fans_span_the_chassis():
    fans = sorted(_by_kind("cooling"), key=lambda r: r.y)
    assert [f.id for f in fans] == [f"fan-{i}" for i in range(1, 7)]
    first = fans[0]
    for f in fans:
        assert (f.x, f.w, f.h) == (first.x, first.w, first.h), f.id
    assert fans[-1].y + fans[-1].h - fans[0].y >= 0.9 * ANATOMY.height


def test_supplies_in_the_rear_corners_with_the_cards_between():
    psus = sorted(_by_kind("power"), key=lambda r: r.y)
    assert len(psus) == 2
    top, bottom = psus
    assert (top.w, top.h) == (bottom.w, bottom.h)
    assert top.y == 0 and bottom.y + bottom.h == ANATOMY.height
    for kind in ("riser", "network", "boot", "management"):
        for r in _by_kind(kind):
            assert top.y + top.h <= r.y and r.y + r.h <= bottom.y, r.id


def test_expected_counts():
    for kind, n in {
        "storage": 1, "cooling": 6, "cpu": 1, "memory": 4, "riser": 2,
        "network": 1, "boot": 1, "management": 1, "power": 2,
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


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_availability_is_stated_as_announced_not_shipping():
    assert "2027" in ANATOMY.generation and "announced" in ANATOMY.generation
    assert "2027" in ANATOMY.overview
    status = next(s for s in ANATOMY.stats if s.label == "Status")
    assert "2027" in status.value and "No spec sheet" in status.value


def test_unpublished_details_are_said_to_be_unpublished():
    """Everything drawn that Dell has not described says so."""
    for rid in ("drive-bay", "fan-1", "dimm-a", "psu-1", "riser-1", "boss"):
        d = _one(rid).description
        assert "unpublished" in d or "not published" in d or "published nothing" in d, rid
    for rid in ("ocp-nic", "idrac"):
        assert "has not said" in _one(rid).description, rid
    cpu = _one("cpu").description
    assert "192" in cpu and "256" in cpu, "both published core figures are given"


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
