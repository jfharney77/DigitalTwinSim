"""Geometry/data invariants for the IGX block map. The drawing carries the
twin's idea: the safety chain lies below the frame's path, the safety island
is on the chip but outside its compute domain, and the management controller
is beside the chain, not in it."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import (
    AI_STACK_KINDS,
    FRAME_PATH_KINDS,
    SAFETY_KINDS,
    SOC_KINDS,
    RegionKind,
)

EXPECTED_KINDS = set(get_args(RegionKind))
IDS = {r.id for r in ANATOMY.regions}


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


def _area(r):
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


def test_every_kind_is_drawn_exactly_once():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "one region per kind on this map"


def test_the_kind_sets_partition_sensibly():
    assert AI_STACK_KINDS < FRAME_PATH_KINDS
    assert not SAFETY_KINDS & FRAME_PATH_KINDS
    assert SOC_KINDS & SAFETY_KINDS == {"fsi"}


def test_the_safety_chain_lies_strictly_below_the_frames_path():
    """The lesson in space: nothing a frame passes through is level with or
    below any safety part, and there is a visible gap between the bands."""
    frame_bottom = max(r.y + r.h for r in ANATOMY.regions if r.kind in FRAME_PATH_KINDS)
    safety_top = min(r.y for r in ANATOMY.regions if r.kind in SAFETY_KINDS)
    assert frame_bottom < safety_top
    assert safety_top - frame_bottom >= 4, "the two bands should read as two"


def test_the_safety_island_is_on_the_die_but_outside_the_compute_domain():
    """Same chip, different domain: the island sits inside the horizontal
    extent of the CPU complex and GPU, and below both."""
    fsi = _one("fsi")
    compute = [r for r in ANATOMY.regions if r.kind in SOC_KINDS and r.kind != "fsi"]
    assert {r.kind for r in compute} == {"cpu", "gpu"}
    x0 = min(r.x for r in compute)
    x1 = max(r.x + r.w for r in compute)
    assert x0 <= fsi.x and fsi.x + fsi.w <= x1, "the island is drawn off the chip"
    assert all(r.y + r.h < fsi.y for r in compute)


def test_the_frame_path_reads_left_to_right():
    order = ["camera", "sensor-bridge", "connectx", "gpu", "dgpu", "display"]
    xs = [_one(rid).x for rid in order]
    assert xs == sorted(xs) and len(set(xs)) == len(xs)
    for a, b in zip(order, order[1:]):
        assert _one(a).x + _one(a).w <= _one(b).x, (a, b)


def test_the_safety_chain_reads_left_to_right_and_ends_at_the_machine():
    order = ["fsi", "smcu", "safe-stop", "machine"]
    for a, b in zip(order, order[1:]):
        assert _one(a).x + _one(a).w < _one(b).x, (a, b)


def test_the_two_paths_end_at_the_same_edge():
    """The display and the machine are both outside the board, at the right:
    what the person sees, and what can hurt them."""
    display, machine = _one("display"), _one("machine")
    assert display.x == machine.x and display.x + display.w == ANATOMY.width
    assert display.y + display.h < machine.y


def test_the_safety_parts_are_smaller_than_the_processors_they_outlive():
    for small in ("fsi", "smcu", "safe-stop"):
        for big in ("ccplex", "gpu", "dgpu"):
            assert _area(_one(small)) < _area(_one(big)), (small, big)


def test_the_management_controller_is_beside_the_chain_not_in_it():
    """The BMC is left of and below every safety part, and no safety action
    passes through it."""
    bmc = _one("bmc")
    for r in ANATOMY.regions:
        if r.kind in SAFETY_KINDS:
            assert bmc.x + bmc.w < r.x and bmc.y > r.y + r.h, r.id
    for action in ANATOMY.safety_actions:
        assert "bmc" not in action.path
    assert not [l for l in ANATOMY.links if l.target == "bmc"]
    assert {l.kind for l in ANATOMY.links if l.source == "bmc"} == {"requires", "manages"}


# --- the dependency graph --------------------------------------------------


def test_every_link_joins_two_real_regions():
    for l in ANATOMY.links:
        assert l.source in IDS and l.target in IDS, (l.source, l.target)
        assert l.source != l.target


def test_the_frame_links_form_one_chain_from_glass_to_glass():
    frame = [l for l in ANATOMY.links if l.kind == "frame"]
    chain = ["camera"]
    while True:
        nxt = [l.target for l in frame if l.source == chain[-1]]
        if not nxt:
            break
        assert len(nxt) == 1, chain[-1]
        chain.append(nxt[0])
    assert chain == ["camera", "sensor-bridge", "connectx", "gpu", "dgpu", "display"]
    assert len(frame) == len(chain) - 1
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    assert {kinds[rid] for rid in chain} <= FRAME_PATH_KINDS
    assert kinds[chain[0]] == "sensor" and kinds[chain[-1]] == "display"


def test_no_frame_link_touches_a_safety_part():
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    for l in ANATOMY.links:
        if l.kind == "frame":
            assert kinds[l.source] not in SAFETY_KINDS
            assert kinds[l.target] not in SAFETY_KINDS


def test_no_safety_part_requires_anything_in_the_frame_path():
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    for l in ANATOMY.links:
        if l.kind == "requires" and kinds[l.source] in SAFETY_KINDS:
            assert kinds[l.target] not in FRAME_PATH_KINDS, (l.source, l.target)


def test_safety_actions_run_along_the_chain_to_the_output():
    assert {a.id for a in ANATOMY.safety_actions} == {"heartbeat-stop", "fault-stop"}
    for action in ANATOMY.safety_actions:
        assert set(action.path) <= IDS
        assert action.path[-1] == "safe-stop"
        xs = [_one(rid).x for rid in action.path]
        assert xs == sorted(xs), action.id
        assert action.trigger.strip() and action.description.strip()


def test_sources_and_credit():
    assert ANATOMY.sources and all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert ANATOMY.photo.url.startswith("/"), "no hotlinked images"
    assert "not an NVIDIA product image" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.credit.strip(), r.id


def test_both_generations_are_named():
    """The current generation is the subject and the previous one is named."""
    assert "IGX Thor" in ANATOMY.name
    assert "IGX Orin" in ANATOMY.generation and "IGX Orin" in ANATOMY.overview


def test_the_latency_stat_is_labelled_illustrative():
    stat = next(s for s in ANATOMY.stats if "latency" in s.label.lower())
    assert "illustrative" in stat.value
