"""Geometry/data invariants for the Pro Max with GB300 block map."""

from typing import get_args

from app.anatomy import ANATOMY, COHERENT_GB, HBM_GB, LPDDR_GB
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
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


def test_exactly_one_of_every_kind():
    """One superchip, one of each memory, one link, one address space: the
    machine has no duplicated blocks, and every kind is drawn once."""
    for kind in EXPECTED_KINDS:
        assert len(_of(kind)) == 1, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_the_capacities_add_up_to_the_coherent_space():
    assert (LPDDR_GB, HBM_GB, COHERENT_GB) == (496, 252, 748)


def test_one_address_space_spans_both_memories_and_nothing_else_does():
    """The one idea as geometry: a single band covers the full horizontal
    extent of both memories and sits directly above them. No other region
    spans both — a second shape doing so would suggest a second path, or a
    second copy."""
    (space,) = _of("addressspace")
    (lp,) = _of("cpumemory")
    (hbm,) = _of("gpumemory")
    lo, hi = min(lp.x, hbm.x), max(lp.x + lp.w, hbm.x + hbm.w)
    assert space.x <= lo and space.x + space.w >= hi
    assert space.y + space.h <= min(lp.y, hbm.y), "the space sits above the pools"
    for r in ANATOMY.regions:
        if r.kind == "addressspace":
            continue
        assert not (r.x <= lo and r.x + r.w >= hi), f"{r.id} spans both memories"


def test_the_memories_are_drawn_in_proportion_to_capacity():
    """The fast pool is the small one, and the drawing must not flatter it:
    HBM's drawn area over LPDDR5X's matches 252 / 496 within 5%."""
    (lp,) = _of("cpumemory")
    (hbm,) = _of("gpumemory")
    drawn = (hbm.w * hbm.h) / (lp.w * lp.h)
    actual = HBM_GB / LPDDR_GB
    assert abs(drawn - actual) / actual < 0.05, (drawn, actual)
    assert hbm.w * hbm.h < lp.w * lp.h


def test_each_memory_sits_over_its_own_chip():
    (lp,) = _of("cpumemory")
    (hbm,) = _of("gpumemory")
    (cpu,) = _of("cpu")
    (gpu,) = _of("gpu")
    assert cpu.x <= lp.x and lp.x + lp.w <= cpu.x + cpu.w
    assert gpu.x <= hbm.x and hbm.x + hbm.w <= gpu.x + gpu.w
    assert lp.y + lp.h <= cpu.y and hbm.y + hbm.h <= gpu.y


def test_nvlink_c2c_sits_between_the_cpu_and_the_gpu():
    (cpu,) = _of("cpu")
    (gpu,) = _of("gpu")
    (c2c,) = _of("c2c")
    assert cpu.x + cpu.w <= c2c.x and c2c.x + c2c.w <= gpu.x
    # Same row: the link is level with the chips it joins.
    assert c2c.y < cpu.y + cpu.h and cpu.y < c2c.y + c2c.h


def test_pcie_runs_below_the_superchip_never_between_its_halves():
    """PCIe carries peripherals. It lies strictly below the CPU, the link and
    the GPU, and it lies nowhere in the gap between the two chips' row —
    because it is not the path between the two memories."""
    superchip = _of("cpu") + _of("c2c") + _of("gpu")
    bottom = max(r.y + r.h for r in superchip)
    for kind in ("pcie", "storage", "display", "network"):
        for r in _of(kind):
            assert r.y >= bottom, f"{r.id} is not below the superchip"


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


def test_the_announced_and_shipping_memory_figures_are_both_named():
    """Sources quote 784 GB (announcement) and 748 GB (shipping); the twin
    uses the shipping figure and says so rather than silently picking one."""
    text = " ".join([s.value for s in ANATOMY.stats] + [r.description for r in ANATOMY.regions])
    assert "748" in text and "784" in text and "288" in text


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_flow_path_is_on_the_map_and_reads_the_c2c_rate():
    """future_enhancements/11: the moving markers follow data. The one path
    runs from the CPU-side memory through the C2C link into the GPU, and its
    rate is the trace's own C2C figure: zero before the first token, above
    zero after, and never anything the trace does not say."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert [p.id for p in ANATOMY.flow_paths] == ["c2c-loads"]
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    path = ANATOMY.flow_paths[0]
    assert min(s.c2c_gbps for s in trace) == 0 < max(s.c2c_gbps for s in trace)
    assert path.rate_key in trace[0].model_dump(by_alias=True)
    by_kind = {r.kind: r for r in ANATOMY.regions}
    first, last = path.points[0], path.points[-1]
    for kind, (x, y) in (("cpumemory", first), ("gpu", last)):
        r = by_kind[kind]
        assert r.x < x < r.x + r.w and r.y < y < r.y + r.h, kind
    # Clear of the label line near the top of each block it starts or ends in.
    assert first[1] - by_kind["cpumemory"].y >= 4.5
    assert last[1] - by_kind["gpu"].y >= 4.5
