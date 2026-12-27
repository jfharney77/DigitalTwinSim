"""Geometry/data invariants for the Pro Precision 5 16 service-view map."""

from typing import get_args

from app.anatomy import ANATOMY, MEMORY_SLOTS, MEMORY_SPEED_MTPS, MODULE_SIZES_GB
from app.models import Attach, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _gap(a, b) -> float:
    """Edge-to-edge distance between two boxes (0 if they touch)."""
    dx = max(b.x - (a.x + a.w), a.x - (b.x + b.w), 0)
    dy = max(b.y - (a.y + a.h), a.y - (b.y + b.h), 0)
    return (dx * dx + dy * dy) ** 0.5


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


def test_every_region_described_and_attached():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id
        assert r.attach in get_args(Attach), r.id


def test_exactly_one_of_every_kind():
    for kind in EXPECTED_KINDS:
        assert len(_of(kind)) == 1, kind
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_there_is_one_memory_module_because_there_is_one_slot():
    """Dell's specification lists a single LPCAMM2 slot. The drawing must
    not suggest a second: an upgrade here replaces, it never adds."""
    assert MEMORY_SLOTS == 1
    assert len(_of("memory")) == MEMORY_SLOTS
    assert MODULE_SIZES_GB == (16, 32, 64)
    assert MEMORY_SPEED_MTPS == 8533


def test_the_module_sits_against_the_processor_with_only_the_connector_between():
    """The lesson as geometry. LPDDR5X needs a short path, so the module is
    drawn hard against the processor: the connector touches the module, the
    connector is narrower than either chip, and nothing else lies in the
    gap between the processor and the module."""
    (soc,) = _of("cpu")
    (conn,) = _of("connector")
    (mem,) = _of("memory")
    assert soc.x + soc.w <= conn.x and conn.x + conn.w <= mem.x
    assert conn.x + conn.w == mem.x, "the connector touches the module"
    assert mem.x - (soc.x + soc.w) <= conn.w + 1.5, "the path is short"
    assert conn.w < soc.w / 3 and conn.w < mem.w / 3
    # Same row, same height: the three read as one unit.
    assert soc.y == conn.y == mem.y and soc.h == conn.h == mem.h
    for r in ANATOMY.regions:
        if r.id in {soc.id, conn.id, mem.id}:
            continue
        between_x = r.x < mem.x and r.x + r.w > soc.x + soc.w
        between_y = r.y < soc.y + soc.h and r.y + r.h > soc.y
        assert not (between_x and between_y), f"{r.id} sits between SoC and module"


def test_no_part_is_nearer_the_processor_than_the_memory_path():
    """Nothing but the connector is closer to the processor than the module
    is: the drive, the graphics chip and the rest can afford longer wires."""
    (soc,) = _of("cpu")
    (mem,) = _of("memory")
    (conn,) = _of("connector")
    for r in ANATOMY.regions:
        if r.id in {soc.id, mem.id, conn.id}:
            continue
        assert _gap(soc, r) > _gap(soc, mem), r.id


def test_the_memory_is_the_only_main_silicon_not_soldered_to_the_mainboard():
    """Processor, graphics chip and graphics memory are soldered; the main
    memory is a module. That asymmetry is the whole claim, including its
    limit: the graphics memory does not come out."""
    (mem,) = _of("memory")
    assert mem.attach == "module"
    for kind in ("cpu", "gpu", "gpumemory", "connector"):
        (r,) = _of(kind)
        assert r.attach == "soldered", kind


def test_the_module_lies_inside_the_mainboard_outline():
    """The module is mounted on the board, not beside it: it falls within
    the bounding box of the soldered parts (which is the outline the
    frontend draws as the mainboard)."""
    soldered = [r for r in ANATOMY.regions if r.attach == "soldered"]
    x0 = min(r.x for r in soldered)
    x1 = max(r.x + r.w for r in soldered)
    y0 = min(r.y for r in soldered)
    y1 = max(r.y + r.h for r in soldered)
    (mem,) = _of("memory")
    assert x0 <= mem.x and mem.x + mem.w <= x1
    assert y0 <= mem.y and mem.y + mem.h <= y1
    for r in ANATOMY.regions:
        if r.kind in {"battery", "cooling", "cover"}:
            assert r.y >= y1 or r.y + r.h <= y0, f"{r.id} is drawn on the board"


def test_the_cover_is_the_outermost_strip_and_cooling_is_not_over_the_module():
    (cover,) = _of("cover")
    for r in ANATOMY.regions:
        if r.id != cover.id:
            assert r.y + r.h <= cover.y, r.id
    (cool,) = _of("cooling")
    (mem,) = _of("memory")
    assert cool.y + cool.h <= mem.y


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "local files only"
            if p.url.startswith("/photos/"):
                # a licensed photograph, locked in photos.lock.json; its
                # caption says it is a generic module, not Dell's
                assert "not Dell's" in p.caption
            else:
                assert "not a Dell product image" in p.credit


def test_the_schematic_ships():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_unconfirmed_details_are_labelled():
    """The service steps and several attachments are the twin's reading;
    the regions that rest on them say so."""
    for rid in ("thermal", "dgpu", "charger", "base-cover"):
        assert "twin's reading" in BOXES[rid].description, rid
    assert "not confirmed" in BOXES["lpcamm2"].description
    assert "not confirmed" in BOXES["battery"].description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "attach" in data["regions"][0]
