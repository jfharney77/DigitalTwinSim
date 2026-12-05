"""Geometry/data invariants for the Pro Max Tower T2 power map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import AUX_LIMIT_W, CPU_PEAK_W, GPU_PEAK_W, PSUS, SLOT_LIMIT_W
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
    """One supply, one rail, one processor, one graphics card: the drawing has
    no duplicated blocks, and every kind is drawn once."""
    for kind in EXPECTED_KINDS:
        assert len(_of(kind)) == 1, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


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


def test_the_cpu_and_gpu_are_drawn_in_proportion_to_their_peak_watts():
    """The graphics card is the biggest consumer in the drawn build and the
    drawing must say so honestly: its area over the processor's matches the
    ratio of their published power limits within 5%."""
    (cpu,) = _of("cpu")
    (gpu,) = _of("gpu")
    drawn = (gpu.w * gpu.h) / (cpu.w * cpu.h)
    actual = GPU_PEAK_W / CPU_PEAK_W
    assert abs(drawn - actual) / actual < 0.05, (drawn, actual)


def test_the_gpu_is_the_biggest_consumer_drawn():
    (gpu,) = _of("gpu")
    for kind in CONSUMER_KINDS:
        for r in _of(kind):
            if r.kind != "gpu":
                assert r.w * r.h < gpu.w * gpu.h, r.id


def test_the_card_has_two_feeds_and_both_run_from_the_rail_to_the_card():
    """A graphics card is fed twice: through the slot it sits in (at most
    75 W) and through its own cable from the supply. Both are drawn strictly
    between the rail and the card, inside the card's width, side by side."""
    (gpu,) = _of("gpu")
    (rail,) = _of("rail")
    (slot,) = _of("slot")
    (aux,) = _of("aux")
    for feed in (slot, aux):
        assert gpu.y + gpu.h <= feed.y and feed.y + feed.h <= rail.y, feed.id
        assert gpu.x <= feed.x and feed.x + feed.w <= gpu.x + gpu.w, feed.id
    assert slot.x + slot.w <= aux.x or aux.x + aux.w <= slot.x


def test_the_cable_is_drawn_wider_than_the_slot():
    """The slot's 75 W is the small feed; the cable carries the rest. The
    drawing must not suggest the slot is the main supply of a big card."""
    (slot,) = _of("slot")
    (aux,) = _of("aux")
    assert SLOT_LIMIT_W < AUX_LIMIT_W
    assert aux.w > slot.w


def test_the_drawn_card_needs_the_cable():
    """Arithmetic the drawing rests on: the drawn card's board power is more
    than a slot can deliver, so the cable is not optional."""
    assert GPU_PEAK_W > SLOT_LIMIT_W
    assert GPU_PEAK_W <= SLOT_LIMIT_W + AUX_LIMIT_W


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


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_the_naming_is_stated_both_ways():
    """Dell sold this line as Precision, renamed it Dell Pro Max in 2025, and
    the twin says so rather than leaving a reader to guess which is which."""
    text = " ".join([s.value for s in ANATOMY.stats] + [ANATOMY.overview])
    assert "Precision" in text and "Pro Max" in text


def test_every_supply_option_is_named_in_the_stats():
    text = " ".join(s.value for s in ANATOMY.stats)
    for psu in PSUS.values():
        assert f"{psu.rating_w:,} W" in text or f"{psu.rating_w} W" in text, psu.id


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
