"""Geometry/data invariants for the GeForce RTX 5090 power map."""

from typing import get_args

from app.anatomy import ANATOMY, FULL_CONNECTOR_W
from app.engine import (
    CARD_TGP_W,
    CONNECTOR_LIMIT_W,
    PINS_MONITORED_INDIVIDUALLY,
    POWER_PINS,
    SLOT_LIMIT_W,
)
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _x_overlap(a, b) -> float:
    return max(0.0, min(a.x + a.w, b.x + b.w) - max(a.x, b.x))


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


def test_kinds_are_expected_set_and_counted():
    """Six power pins, two sense pins, and exactly one of everything else:
    one connector, one input plane, one slot."""
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS
    for kind in EXPECTED_KINDS:
        want = {"powerpin": POWER_PINS, "sense": 2}.get(kind, 1)
        assert len(_of(kind)) == want, kind


# --- the connector row ------------------------------------------------------

def test_six_identical_power_pins_in_one_row():
    """No pin is special: same size, same row, evenly spaced, left to right."""
    pins = _of("powerpin")
    assert [p.id for p in pins] == [f"pin-{i}" for i in range(1, POWER_PINS + 1)]
    assert len({(p.w, p.h, p.y) for p in pins}) == 1
    xs = [p.x for p in pins]
    assert xs == sorted(xs)
    gaps = {round(b - a, 6) for a, b in zip(xs, xs[1:])}
    assert len(gaps) == 1 and gaps.pop() > pins[0].w


def test_the_sense_pins_share_the_row_and_are_drawn_shorter():
    """SENSE0 and SENSE1 are in the same plug as the power pins (their far
    ends line up at the cable) and are the short pins: they mate last."""
    pins = _of("powerpin")
    sense = _of("sense")
    assert [s.id for s in sense] == ["sense0", "sense1"]
    bottom = pins[0].y + pins[0].h
    for s in sense:
        assert s.y + s.h == bottom, s.id
        assert s.h < pins[0].h, f"{s.id} is not drawn shorter than a power pin"
        assert s.x >= pins[-1].x + pins[-1].w, "sense pins sit beside the power pins"


def test_one_cable_spans_all_eight_pins_and_stands_on_the_supply():
    """One connector carries the card: a single cable covers the six power
    pins and both sense pins, between them and the supply."""
    (cable,) = _of("cable")
    (psu,) = _of("supply")
    for p in _of("powerpin") + _of("sense"):
        assert cable.x <= p.x and p.x + p.w <= cable.x + cable.w, p.id
        assert p.y + p.h <= cable.y, p.id
    assert cable.y + cable.h <= psu.y


def test_the_supply_lies_under_everything():
    (psu,) = _of("supply")
    for r in ANATOMY.regions:
        if r.kind != "supply":
            assert r.y + r.h <= psu.y, r.id
            assert psu.x <= r.x and r.x + r.w <= psu.x + psu.w, r.id


# --- the one idea, and its limit, as geometry -------------------------------

def test_the_input_plane_spans_all_six_power_pins_and_no_sense_pin():
    """Six pins become one: the plane covers every power pin's width, sits
    directly above them, and stops short of the sense pins, which carry a
    message and no current."""
    (plane,) = _of("merge")
    for p in _of("powerpin"):
        assert plane.x <= p.x and p.x + p.w <= plane.x + plane.w, p.id
        assert plane.y + plane.h <= p.y, p.id
    for s in _of("sense"):
        assert _x_overlap(plane, s) == 0, s.id


def test_nothing_above_the_pins_belongs_to_one_pin():
    """The honest half, drawn: on the input path, from the pin row up to and
    including the regulators, no region lines up with a single power pin.
    Anything above a pin there is above all six. There is no per-pin
    measurement to draw, and the count the engine carries agrees."""
    pins = _of("powerpin")
    (vrm,) = _of("vrm")
    row_top = pins[0].y
    for r in ANATOMY.regions:
        if r.kind == "powerpin" or r.y + r.h > row_top or r.y < vrm.y:
            continue
        covered = [p for p in pins if _x_overlap(r, p) > 0]
        assert len(covered) in (0, len(pins)), (r.id, [p.id for p in covered])
    assert PINS_MONITORED_INDIVIDUALLY == 0


def test_the_plane_is_the_only_thing_between_the_pins_and_the_regulators():
    (plane,) = _of("merge")
    (vrm,) = _of("vrm")
    pins = _of("powerpin")
    assert vrm.y + vrm.h <= plane.y
    between = [
        r for r in ANATOMY.regions
        if r.y >= vrm.y + vrm.h and r.y + r.h <= pins[0].y
        and any(_x_overlap(r, p) > 0 for p in pins)
    ]
    assert [r.id for r in between] == [plane.id]


def test_the_sense_pins_sit_under_the_power_logic():
    """The sense pins report to the logic that reads them: both lie within
    the controller's width, below it."""
    (ctl,) = _of("controller")
    for s in _of("sense"):
        assert ctl.x <= s.x and s.x + s.w <= ctl.x + ctl.w, s.id
        assert ctl.y + ctl.h <= s.y, s.id


def test_the_slot_is_a_separate_feed_drawn_to_scale():
    """The card is fed twice. The slot stands on the motherboard, apart from
    the cable, and is drawn as wide against the six-pin span as 75 W is
    against 600 W (within 5%)."""
    (slot,) = _of("slot")
    (board,) = _of("board")
    (cable,) = _of("cable")
    pins = _of("powerpin")
    assert board.x <= slot.x and slot.x + slot.w <= board.x + board.w
    assert slot.y + slot.h <= board.y
    assert _x_overlap(slot, cable) == 0 and _x_overlap(board, cable) == 0
    span = pins[-1].x + pins[-1].w - pins[0].x
    drawn = span / slot.w
    actual = CONNECTOR_LIMIT_W / SLOT_LIMIT_W
    assert abs(drawn - actual) / actual < 0.05, (drawn, actual)


def test_the_card_needs_the_connector():
    """Arithmetic the drawing rests on: the card's power is more than a slot
    can deliver and within what slot and connector deliver together."""
    assert CARD_TGP_W > SLOT_LIMIT_W
    assert FULL_CONNECTOR_W <= CONNECTOR_LIMIT_W
    assert CARD_TGP_W <= SLOT_LIMIT_W + CONNECTOR_LIMIT_W


def test_power_comes_in_below_and_heat_leaves_above():
    (cooler,) = _of("cooling")
    (vrm,) = _of("vrm")
    for r in ANATOMY.regions:
        if r.kind != "cooling":
            assert cooler.y + cooler.h <= r.y, r.id
    for kind in ("gpu", "memory", "rest"):
        (r,) = _of(kind)
        assert r.y + r.h <= vrm.y, kind


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            if p.url.startswith("/photos/"):
                continue    # a pipeline photograph: its credit is the lock's
            assert "not an NVIDIA product image" in p.credit
            assert p.url.startswith("/") and "//" not in p.url, "local files only"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_every_source_says_how_it_was_read():
    for s in ANATOMY.sources:
        assert any(w in s.label for w in ("opened", "summary", "not retrievable")), s.label


def test_the_stats_state_the_limitation():
    text = " ".join(f"{s.label} {s.value}" for s in ANATOMY.stats)
    assert f"{PINS_MONITORED_INDIVIDUALLY} of {POWER_PINS}" in text
    assert "575 W" in text and "illustrative" in text


def test_the_overview_names_the_related_twins():
    for name in ("GPU", "DellProMaxTowerT2", "DellAlienwareArea51", "DellThunderboltDock"):
        assert name in ANATOMY.overview, name


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
