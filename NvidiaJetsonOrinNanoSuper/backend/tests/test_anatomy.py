"""Geometry/data invariants for the Jetson Orin Nano Super map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import MODES
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(*zones: str):
    return [r for r in ANATOMY.regions if r.zone in zones]


def _area(r) -> float:
    return r.w * r.h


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


def test_every_kind_is_exercised():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_software_and_hardware_are_two_sides_with_a_gap_between():
    """The twin's geometry lesson. Every software region lies strictly left
    of every hardware region, with clear space between, so nothing drawn is
    both a setting and a part."""
    software, hardware = _zone("software"), _zone("module", "carrier")
    assert software and hardware
    right_edge = max(r.x + r.w for r in software)
    left_edge = min(r.x for r in hardware)
    assert left_edge - right_edge >= 8
    assert {r.kind for r in software} == {"os", "mode", "governor"}
    assert not {r.kind for r in hardware} & {"os", "mode", "governor"}


def test_the_power_modes_are_identical_rows_of_one_table():
    """Three rows, the same size, in one column, in table order: a mode is
    a row of numbers, and none is drawn as a bigger machine."""
    rows = _of("mode")
    assert [r.id for r in rows] == ["mode-15w", "mode-25w", "mode-maxn"]
    assert len({(r.w, r.h, r.x) for r in rows}) == 1
    ys = [r.y for r in rows]
    assert ys == sorted(ys) and len(set(ys)) == 3
    assert all(r.zone == "software" for r in rows)


def test_the_map_draws_exactly_the_super_tables_rows():
    drawn = {m.region_id for m in MODES if m.region_id}
    assert drawn == {r.id for r in _of("mode")}
    assert {m.config for m in MODES if m.region_id} == {"super"}
    assert all(m.region_id is None for m in MODES if m.config == "original")


def test_the_silicon_is_drawn_once_not_once_per_mode():
    """One CPU, one GPU, one memory pool, one regulator, one cooler,
    whichever row is lit."""
    for kind in ("cpu", "gpu", "memory", "regulator", "cooling", "power"):
        assert len(_of(kind)) == 1, kind
    assert len(_of("mode")) > len(_of("gpu"))


def test_nvpmodel_is_the_only_governor_and_sits_with_the_rows():
    (tool,) = _of("governor")
    rows = _of("mode")
    assert tool.zone == "software"
    assert (tool.x, tool.w) == (rows[0].x, rows[0].w)
    assert tool.y >= max(r.y + r.h for r in rows)
    (os_,) = _of("os")
    assert os_.y + os_.h <= min(r.y for r in rows)


def test_the_memory_is_one_pool_spanning_the_cpu_and_the_gpu():
    """Unified memory: the memory region spans the CPU and the GPU, sits
    directly under both, and is the only module region that spans both."""
    (cpu,), (gpu,), (mem,) = _of("cpu"), _of("gpu"), _of("memory")
    assert cpu.x + cpu.w <= gpu.x and cpu.y == gpu.y
    assert mem.x <= cpu.x and gpu.x + gpu.w <= mem.x + mem.w
    assert 0 <= mem.y - (cpu.y + cpu.h) <= 3
    for r in _zone("module"):
        if r.id != mem.id:
            spans = r.x <= cpu.x and gpu.x + gpu.w <= r.x + r.w
            assert not spans, r.id


def test_the_module_is_cpu_gpu_memory_regulator_and_a_card_slot():
    module = _zone("module")
    assert {r.id for r in module} == {"cpu", "gpu", "memory", "pmic", "sd-card"}
    assert sum(_area(r) for r in module if r.kind in ("cpu", "gpu", "memory")) > (
        0.7 * sum(map(_area, module))
    )


def test_the_heatsink_covers_the_module_and_is_the_same_width():
    """One heatsink and fan, above the module and exactly as wide: every
    mode's heat leaves through it."""
    (cooler,) = _of("cooling")
    module = _zone("module")
    x0 = min(r.x for r in module)
    x1 = max(r.x + r.w for r in module)
    assert (cooler.x, cooler.x + cooler.w) == (x0, x1)
    assert cooler.y + cooler.h <= min(r.y for r in module)
    assert cooler.zone == "carrier"


def test_the_carrier_surrounds_the_module():
    module, carrier = _zone("module"), _zone("carrier")
    assert min(r.y for r in carrier) < min(r.y for r in module)
    assert max(r.y + r.h for r in carrier) > max(r.y + r.h for r in module)
    assert max(r.x + r.w for r in carrier) > max(r.x + r.w for r in module)
    assert len(_of("storage")) == 2 and {r.zone for r in _of("storage")} == {"module", "carrier"}


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 4
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_vendor_claims_and_stand_ins_are_labelled():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert sum("NVIDIA's" in label for label in stats) >= 3
    assert "Illustrative" in stats["Watts and temperatures in this twin"]
    assert "illustrative" in BY_ID["gpu"].description
    # The input range and the 19 V are NVIDIA's carrier specification; the
    # supply's wattage is still second-hand, and the copy says so.
    assert "9 to 20 V" in BY_ID["dc-jack"].description
    assert "second-hand" in BY_ID["dc-jack"].description
    # The no-reboot claim rests on NVIDIA's rule and NVIDIA's shipped mask.
    assert "240" in BY_ID["nvpmodel"].description
    # The price moved in 2026 and the map says so, with its source.
    assert "$399" in stats["List price now"] and "CNX" in stats["List price now"]
    assert "NVIDIA" in BY_ID["mode-maxn"].description
    assert "NVIDIA's claim" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
