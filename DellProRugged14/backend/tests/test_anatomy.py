"""Geometry/data invariants for the Pro Rugged 14 power map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
LOAD_KINDS = ("cpu", "memory", "storage", "display", "radio")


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


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_two_identical_bays_on_one_row():
    """The packs are interchangeable, so the bays are drawn the same."""
    bays = _of("battery")
    assert {r.id for r in bays} == {"bay-left", "bay-right"}
    left, right = BY_ID["bay-left"], BY_ID["bay-right"]
    assert (left.w, left.h, left.y) == (right.w, right.h, right.y)
    assert left.x + left.w < right.x


def test_one_bus_spans_both_bays_and_every_load():
    """The twin's geometry lesson. There is exactly one bus, and both bays
    and every load fall within its span: all of them connect to it."""
    (bus,) = _of("bus")
    for r in ANATOMY.regions:
        if r.kind == "battery" or r.kind in LOAD_KINDS:
            assert bus.x <= r.x and r.x + r.w <= bus.x + bus.w, r.id


def test_the_bus_separates_the_sources_from_the_loads():
    """Every load sits above the bus and every source below it, so no load
    touches a bay: pull either pack and the loads are still on the bus."""
    (bus,) = _of("bus")
    for r in ANATOMY.regions:
        if r.kind in LOAD_KINDS:
            assert r.y + r.h <= bus.y, f"{r.id} is not above the bus"
        if r.kind in ("battery", "latch", "charger", "selector"):
            assert r.y >= bus.y + bus.h, f"{r.id} is not below the bus"
    assert {r.kind for r in ANATOMY.regions} - set(LOAD_KINDS) == {
        "battery", "latch", "charger", "selector", "bus",
    }


def test_the_panel_reaches_the_bus_without_crossing_another_load():
    """The panel spans the top, and its line to the bus drops from its
    centre; no other load sits under that point, so the drawing never
    suggests the panel is fed through another part."""
    (panel,) = _of("display")
    centre = panel.x + panel.w / 2
    for r in ANATOMY.regions:
        if r.kind in LOAD_KINDS and r.id != panel.id:
            assert not (r.x < centre < r.x + r.w), r.id


def test_the_selector_sits_between_the_bays():
    """Choosing between the bays is its job, so it is drawn between them,
    nearer the bus than the charger is."""
    (sel,) = _of("selector")
    (charger,) = _of("charger")
    left, right = BY_ID["bay-left"], BY_ID["bay-right"]
    for r in (sel, charger):
        assert left.x + left.w <= r.x and r.x + r.w <= right.x, r.id
    assert sel.y + sel.h <= charger.y


def test_each_bay_has_its_own_latch_on_its_outer_side():
    left, right = BY_ID["bay-left"], BY_ID["bay-right"]
    ll, lr = BY_ID["latch-left"], BY_ID["latch-right"]
    assert len(_of("latch")) == 2
    assert ll.x + ll.w <= left.x and lr.x >= right.x + right.w
    assert (ll.y, ll.h) == (left.y, left.h) and (lr.y, lr.h) == (right.y, right.h)


def test_the_bays_are_the_biggest_things_drawn():
    """The packs are the budget the shift is spent against."""
    bay = BY_ID["bay-left"]
    for r in ANATOMY.regions:
        if r.kind != "battery":
            assert r.w * r.h < bay.w * bay.h, r.id


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_no_product_photos_ship():
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    urls = [s.url for s in ANATOMY.sources]
    assert len(urls) == len(set(urls))


def test_no_dell_battery_life_figure_is_quoted():
    """The twin could not open a source for a Dell runtime claim, so the
    stats say so instead of printing a number of hours."""
    (stat,) = [s for s in ANATOMY.stats if s.label == "Battery life"]
    assert "illustrative" in stat.value and "No Dell figure" in stat.value


def test_the_load_sharing_scheme_is_labelled_as_the_twins_reading():
    (stat,) = [s for s in ANATOMY.stats if "share load" in s.label]
    assert "twin's reading" in stat.value
    assert "twin's reading" in BY_ID["selector"].description
    assert "twin's reading" in ANATOMY.overview


def test_generation_facts_are_attributed():
    """Facts that differ by generation name the generation."""
    for s in ANATOMY.stats:
        if s.label.startswith(("Display", "Processor")):
            assert "RB14250" in s.label or "2026 refresh" in s.label, s.label
    assert "RB14250" in ANATOMY.generation and "PR514260" in ANATOMY.generation


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
