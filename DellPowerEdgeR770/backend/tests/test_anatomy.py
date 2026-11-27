"""Geometry/data invariants for the R770 floorplan. The drawing carries the
twin's idea: the management card is a separate part from the board with the
processors, and one standard connector is all that joins them."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import HPM_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


def _hpm_box():
    parts = [r for r in ANATOMY.regions if r.kind in HPM_KINDS]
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


def test_same_canvas_as_the_r760_twin():
    """The successor is drawn on the predecessor's 100 x 46 canvas so the
    two floorplans can be compared."""
    assert (ANATOMY.width, ANATOMY.height) == (100, 46)


def test_the_management_card_is_outside_the_host_processor_module():
    """The motherboard stops being the server: the DC-SCM is not drawn on
    the board with the processors, but strictly behind it."""
    scm = _one("dc-scm")
    x0, _y0, x1, _y1 = _hpm_box()
    assert x1 <= scm.x, "the DC-SCM is drawn on the HPM"
    for r in ANATOMY.regions:
        if r.kind in HPM_KINDS:
            assert r.x + r.w <= scm.x, r.id
    assert len(_by_kind("scm")) == 1


def test_one_connector_is_all_that_joins_them():
    """Exactly one connector region, the DC-SCI, and it lies strictly
    between the HPM's stem and the DC-SCM, on the DC-SCM's own row. No other
    region sits in that gap."""
    connectors = _by_kind("connector")
    assert [c.id for c in connectors] == ["dc-sci"]
    sci = connectors[0]
    scm = _one("dc-scm")
    stem = _one("hpm-stem")
    assert stem.x + stem.w <= sci.x and sci.x + sci.w <= scm.x
    assert sci.y == scm.y and sci.h == scm.h
    assert stem.y <= sci.y and sci.y + sci.h <= stem.y + stem.h
    for r in ANATOMY.regions:
        if r.id in {"dc-sci", "dc-scm", "hpm-stem"}:
            continue
        in_gap_x = r.x < scm.x and r.x + r.w > stem.x + stem.w
        in_row_y = r.y < scm.y + scm.h and r.y + r.h > scm.y
        assert not (in_gap_x and in_row_y), f"{r.id} sits between the HPM and the DC-SCM"


def test_the_management_card_is_small():
    """The part the whole server waits for is smaller than either
    processor, and far smaller than the module it gates."""
    scm = _one("dc-scm")
    scm_area = scm.w * scm.h
    for cpu in _by_kind("cpu"):
        assert scm_area < cpu.w * cpu.h
    hpm_area = sum(r.w * r.h for r in ANATOMY.regions if r.kind in HPM_KINDS)
    assert scm_area * 4 < hpm_area


def test_the_hpm_is_a_t_with_its_stem_between_the_supplies():
    """ITPro: the board is T-shaped so the supplies sit one each side. The
    stem is narrower than the bar, the supplies are in the rear corners, and
    the stem's span lies between them."""
    stem = _one("hpm-stem")
    psus = sorted(_by_kind("power"), key=lambda r: r.y)
    assert len(psus) == 2
    top, bottom = psus
    assert top.w == bottom.w and top.h == bottom.h
    assert top.y == 0 and bottom.y + bottom.h == ANATOMY.height
    assert top.x + top.w == ANATOMY.width and bottom.x + bottom.w == ANATOMY.width
    assert top.y + top.h <= stem.y and stem.y + stem.h <= bottom.y
    bar = [r for r in ANATOMY.regions if r.kind in {"cpu", "memory"}]
    bar_span = max(r.y + r.h for r in bar) - min(r.y for r in bar)
    assert stem.h < bar_span
    assert max(r.x + r.w for r in bar) <= stem.x


def test_everything_that_plugs_in_sits_behind_the_stem():
    """Risers, the network card, the boot module and the management card
    all lie to the rear of the stem and between the supplies."""
    stem = _one("hpm-stem")
    psus = sorted(_by_kind("power"), key=lambda r: r.y)
    for kind in ("riser", "network", "boot", "scm"):
        for r in _by_kind(kind):
            assert stem.x + stem.w <= r.x, r.id
            assert psus[0].y + psus[0].h <= r.y and r.y + r.h <= psus[1].y, r.id
            assert r.x + r.w == ANATOMY.width, f"{r.id} does not reach the rear face"


def test_airflow_axis_front_to_rear():
    """Drives, then fans, then the HPM, then the rear: the order air meets
    them."""
    bay = _one("drive-bay")
    fans = _by_kind("cooling")
    x0, _y0, _x1, _y1 = _hpm_box()
    assert bay.x == 0 and bay.h == ANATOMY.height
    for f in fans:
        assert bay.x + bay.w <= f.x and f.x + f.w <= x0, f.id


def test_six_identical_fans_span_the_chassis():
    fans = sorted(_by_kind("cooling"), key=lambda r: r.y)
    assert [f.id for f in fans] == [f"fan-{i}" for i in range(1, 7)]
    first = fans[0]
    for f in fans:
        assert (f.x, f.w, f.h) == (first.x, first.w, first.h), f.id
    assert fans[-1].y + fans[-1].h - fans[0].y >= 0.9 * ANATOMY.height


def test_two_processors_each_flanked_by_memory():
    cpus = sorted(_by_kind("cpu"), key=lambda r: r.y)
    dimms = sorted(_by_kind("memory"), key=lambda r: r.y)
    assert len(cpus) == 2 and len(dimms) == 4
    assert cpus[0].w == cpus[1].w and cpus[0].h == cpus[1].h
    for cpu, (above, below) in zip(cpus, (dimms[:2], dimms[2:])):
        assert above.y + above.h <= cpu.y and cpu.y + cpu.h <= below.y, cpu.id


def test_expected_counts():
    for kind, n in {
        "storage": 1, "cooling": 6, "cpu": 2, "memory": 4, "hpm": 1,
        "connector": 1, "scm": 1, "network": 1, "boot": 1, "riser": 2,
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


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_unpublished_details_are_said_to_be_unpublished():
    """The HPM outline Dell uses and whether its supplies follow M-CRPS are
    not in the sources; the copy says so and does not guess."""
    stem = _one("hpm-stem")
    assert "do not say which" in stem.description
    for psu in _by_kind("power"):
        assert "do not say whether" in psu.description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
