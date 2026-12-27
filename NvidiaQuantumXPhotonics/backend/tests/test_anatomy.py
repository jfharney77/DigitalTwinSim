"""Geometry/data invariants for the co-packaged-optics switch map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import GHOSTS, OSAS, OSAS_PER_PACKAGE, REAL_REGIONS
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
#: Kinds a pluggable data path would add. None may exist as a real region.
PLUGGABLE_WORDS = ("cage", "transceiver", "dsp", "module")


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _by_id(rid: str):
    return next(r for r in ANATOMY.regions if r.id == rid)


def _gap(a, b) -> float:
    """Shortest distance between two rectangles' edges (0 if they touch)."""
    dx = max(b.x - (a.x + a.w), a.x - (b.x + b.w), 0)
    dy = max(b.y - (a.y + a.h), a.y - (b.y + b.h), 0)
    return max(dx, dy) if min(dx, dy) == 0 else (dx * dx + dy * dy) ** 0.5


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


def test_the_engine_and_the_map_agree_on_what_is_real():
    """The engine's region lists are the map's: six sub-assemblies, two
    ghosts, and every other region real."""
    assert [r.id for r in _of("engine")] == OSAS
    assert len(OSAS) == OSAS_PER_PACKAGE == 6
    assert {r.id for r in _of("ghost")} == set(GHOSTS)
    assert {r.id for r in ANATOMY.regions if r.kind != "ghost"} == set(REAL_REGIONS)
    for kind in ("cooling", "power", "asic", "faceplate", "laser", "farend", "package"):
        _one(kind)
    assert {r.id for r in _of("fiber")} == {"data-fiber", "laser-fiber"}


def test_there_is_no_transceiver_on_the_map_except_as_a_ghost():
    """The hero counter in geometry: no real region is a cage, a module or a
    DSP. Those words belong only to the dashed regions."""
    for r in ANATOMY.regions:
        named = any(w in r.id or w in r.label.lower() for w in PLUGGABLE_WORDS)
        if r.kind == "ghost":
            continue
        if r.kind == "laser":  # "ELS" modules are lasers, not transceivers
            continue
        assert not named, f"{r.id} reads as a pluggable part"
    cages = _by_id("ghost-cages")
    assert "cage" in cages.label.lower()
    assert "not there" in cages.description
    assert "not built" in _by_id("ghost-trace").label


def test_every_optical_sub_assembly_touches_the_asic():
    """The optics are on the switch package: each sub-assembly is drawn
    within one unit of the ASIC, uniformly sized, three above and three
    below, and inside the ASIC's width."""
    asic = _one("asic")
    osas = _of("engine")
    first = osas[0]
    for o in osas:
        assert (o.w, o.h) == (first.w, first.h), o.id
        assert _gap(asic, o) <= 1.0, f"{o.id} is not beside the ASIC"
        assert asic.x <= o.x and o.x + o.w <= asic.x + asic.w, o.id
    assert sum(o.y < asic.y for o in osas) == 3
    assert sum(o.y > asic.y for o in osas) == 3


def test_the_engines_are_nowhere_near_the_faceplate():
    """Nearer the ASIC than the faceplate by a wide margin: the conversion
    happens at the chip, not at the front."""
    asic, mpo = _one("asic"), _one("faceplate")
    for o in _of("engine"):
        assert _gap(o, mpo) >= 20 * max(_gap(o, asic), 1.0), o.id
        assert o.x + o.w < mpo.x


def test_the_ghost_trace_is_drawn_to_scale_against_the_package_gap():
    """NVIDIA: 14 to 16 inches of board against under half an inch. The
    dashed trace is at least 28 times the widest ASIC-to-engine gap, starts
    at the package and ends at the ghost cages."""
    asic = _one("asic")
    trace, cages = _by_id("ghost-trace"), _by_id("ghost-cages")
    widest_gap = max(_gap(asic, o) for o in _of("engine"))
    assert 0 < widest_gap <= 1.0
    assert trace.w >= 28 * widest_gap
    assert trace.x >= asic.x + asic.w
    assert trace.x + trace.w <= cages.x
    assert cages.y <= trace.y and trace.y + trace.h <= cages.y + cages.h


def test_the_faceplate_is_one_column_and_the_ghost_cages_stand_in_it():
    """Connectors, the deleted cages and the laser sources share the
    faceplate column, in that order top to bottom; the far end is beyond
    it."""
    mpo, cages, els = _one("faceplate"), _by_id("ghost-cages"), _one("laser")
    for r in (cages, els):
        assert (r.x, r.w) == (mpo.x, mpo.w), r.id
    assert mpo.y + mpo.h <= cages.y and cages.y + cages.h <= els.y
    far = _one("farend")
    assert far.x >= mpo.x + mpo.w
    assert far.y <= mpo.y and far.y + far.h >= els.y + els.h


def test_the_lasers_are_at_the_faceplate_not_on_the_package():
    asic, els = _one("asic"), _one("laser")
    assert els.x >= asic.x + asic.w + 20
    laser_fiber = _by_id("laser-fiber")
    assert asic.x + asic.w <= laser_fiber.x
    assert laser_fiber.x + laser_fiber.w <= els.x
    assert els.y <= laser_fiber.y and laser_fiber.y + laser_fiber.h <= els.y + els.h


def test_fibre_not_copper_spans_package_to_faceplate():
    """Both real runs between the package and the faceplate are fibre, and
    the data fibre lands on the connectors."""
    asic, mpo = _one("asic"), _one("faceplate")
    data = _by_id("data-fiber")
    assert asic.x + asic.w <= data.x and data.x + data.w <= mpo.x
    assert mpo.y <= data.y and data.y + data.h <= mpo.y + mpo.h
    between = [
        r for r in ANATOMY.regions
        if r.x >= asic.x + asic.w and r.x + r.w <= mpo.x
    ]
    assert {r.kind for r in between} == {"fiber", "ghost"}


def test_the_path_reads_left_to_right():
    plant = [_one("cooling"), _one("power")]
    asic, mpo, far = _one("asic"), _one("faceplate"), _one("farend")
    assert max(r.x + r.w for r in plant) <= asic.x
    assert asic.x + asic.w <= mpo.x
    assert mpo.x + mpo.w <= far.x


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "no hotlinking"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
