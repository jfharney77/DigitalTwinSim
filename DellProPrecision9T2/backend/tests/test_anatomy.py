"""Geometry/data invariants for the Pro Precision 9 T2 power map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.budget import SUPPLIES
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


def test_one_of_every_kind_and_two_card_positions():
    kinds = [r.kind for r in ANATOMY.regions]
    for kind in EXPECTED_KINDS:
        assert kinds.count(kind) == (2 if kind == "gpu" else 1), kind


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


CONSUMER_KINDS = ("cpu", "gpu", "memory", "storage", "board", "cooling")


def test_the_supply_lies_under_everything_it_feeds():
    """The one idea as geometry: the supply is the bottom of the drawing and
    every part that draws power sits strictly above it. Nothing draws power
    from anywhere else."""
    (psu,) = _of("supply")
    for r in ANATOMY.regions:
        if r.kind in ("supply", "wall"):
            continue
        assert r.y + r.h <= psu.y, f"{r.id} is not above the supply"
    (wall,) = _of("wall")
    # The wall inlet is level with the supply: AC comes in beside it.
    assert wall.y < psu.y + psu.h and psu.y < wall.y + wall.h
    assert wall.x + wall.w <= psu.x


def test_one_rail_spans_every_consumer_and_nothing_else_does():
    """A single 12 V band covers the full horizontal extent of every part
    that draws power and lies between them and the supply. No other region
    spans them all: there is one budget, not one per part."""
    (rail,) = _of("rail")
    (psu,) = _of("supply")
    consumers = [r for k in CONSUMER_KINDS for r in _of(k)]
    lo = min(r.x for r in consumers)
    hi = max(r.x + r.w for r in consumers)
    assert rail.x <= lo and rail.x + rail.w >= hi
    assert rail.y + rail.h <= psu.y, "the rail sits above the supply"
    for r in consumers:
        assert r.y + r.h <= rail.y, f"{r.id} is not above the rail"
    for r in ANATOMY.regions:
        if r.kind == "rail":
            continue
        assert not (r.x <= lo and r.x + r.w >= hi), f"{r.id} spans every consumer"


def test_the_two_card_positions_are_the_same_size_and_side_by_side():
    """The question the twin asks is what may go in the second position, so
    the drawing gives neither position an advantage: equal boxes, level with
    each other, the second to the right of the first."""
    a, b = BOXES["card-a"], BOXES["card-b"]
    assert (a.w, a.h, a.y) == (b.w, b.h, b.y)
    assert a.x + a.w <= b.x


def test_one_cable_strip_runs_under_both_card_positions():
    """Any card above a slot's 75 W takes the rest by cable, so the strip
    lies between the rail and the cards and spans both of them."""
    (aux,) = _of("aux")
    (rail,) = _of("rail")
    a, b = BOXES["card-a"], BOXES["card-b"]
    assert aux.x <= a.x and b.x + b.w <= aux.x + aux.w
    for card in (a, b):
        assert card.y + card.h <= aux.y
    assert aux.y + aux.h <= rail.y


def test_the_cooler_sits_over_the_cpu():
    (cpu,) = _of("cpu")
    (cooler,) = _of("cooling")
    assert cpu.x <= cooler.x and cooler.x + cooler.w <= cpu.x + cpu.w
    assert cooler.y + cooler.h <= cpu.y


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "local files only"


def test_the_schematic_file_exists():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_every_supply_option_is_named_in_the_stats():
    text = " ".join(s.value for s in ANATOMY.stats)
    for psu in SUPPLIES.values():
        assert f"{psu.rating_w:,} W" in text, psu.id


def test_every_source_says_when_it_was_read():
    """Sourcing is strict here: each cited page was read on a stated date."""
    for source in ANATOMY.sources:
        assert "read 2026-12-18" in source.label, source.url


def test_the_estimate_is_called_an_estimate_wherever_the_overview_uses_it():
    from fastapi.testclient import TestClient

    from app.main import app as api

    for level in (1, 2, 3, 4, 5):
        text = TestClient(api).get(f"/api/anatomy?level={level}").json()["overview"]
        assert any(w in text for w in ("estimate", "est.", "guess")), level


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data. The rate
    behind each path is a trace field that exists, is a number, never goes
    negative, is above zero somewhere and is zero somewhere (so the no-flow
    drawing is reachable)."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_no_flow_line_runs_through_the_middle_of_a_labelled_block():
    """A marker must not sit on a region's label. Labels are drawn about a
    block's centre, so no segment may pass within a line's width of the
    centre of any block it crosses."""
    for path in ANATOMY.flow_paths:
        for (x1, y1), (x2, y2) in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                cx, cy = r.x + r.w / 2, r.y + r.h / 2
                if x1 == x2:
                    crosses = r.x < x1 < r.x + r.w and min(y1, y2) < r.y + r.h and max(y1, y2) > r.y
                    off = abs(x1 - cx)
                else:
                    assert y1 == y2, "flow segments are axis-aligned"
                    crosses = r.y < y1 < r.y + r.h and min(x1, x2) < r.x + r.w and max(x1, x2) > r.x
                    off = abs(y1 - cy)
                if crosses:
                    assert off >= 1.5, (path.id, r.id, off)
