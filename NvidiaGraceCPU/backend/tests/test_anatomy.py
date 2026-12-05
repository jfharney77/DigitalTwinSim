"""Geometry/data invariants for the Grace CPU Superchip node map. The drawing
carries the twin's idea: the memory is on the module, beside the processor it
serves, and there is nothing drawn, or drawable, that is a DIMM slot."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import CF_DIMM_GB, CF_DIMM_SLOTS, simulate
from app.models import RegionKind
from app.scenarios import simulate_memory_fault

EXPECTED_KINDS = set(get_args(RegionKind))
NODE_HEIGHT = 46  # the node occupies the PowerEdge twins' 100 x 46 footprint


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


def _module():
    return [r for r in ANATOMY.regions if r.on_module]


def _bbox(regions):
    return (
        min(r.x for r in regions),
        min(r.y for r in regions),
        max(r.x + r.w for r in regions),
        max(r.y + r.h for r in regions),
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


# --- the idea, in geometry ---------------------------------------------------


def test_there_is_no_dimm_slot_to_draw():
    """No region kind exists for a memory slot, so one cannot be added
    without changing the model; and no region is named for one."""
    for kind in EXPECTED_KINDS:
        assert kind not in {"dimm", "slot", "dimmslot", "socket"}
    for r in ANATOMY.regions:
        assert "dimm" not in r.id and "slot" not in r.id, r.id


def test_the_dashed_outlines_are_the_other_designs_slots_and_not_this_nodes():
    """The only place DIMM slots appear on the map is as kind "ghost": a
    dashed outline of where the counterfactual node's slots would be. It says
    it is not here, it is off the module and clear of the outline the view
    draws around it, its numbers are the engine's, and no step of either
    trace lights it or counts a slot."""
    ghosts = _by_kind("ghost")
    assert [g.id for g in ghosts] == ["ghost-ddr5-a", "ghost-ddr5-b"]
    x0, y0, x1, y1 = _bbox(_module())
    # NodeView pads the outline by 1.4 units (and 1.6 more above, for its
    # caption); the ghosts sit below all of it and inside the node.
    drawn_bottom = y1 + 1.4
    for g in ghosts:
        assert "not here" in g.label, g.id
        assert not g.on_module, g.id
        assert g.photo is None, g.id
        assert drawn_bottom <= g.y and g.y + g.h <= NODE_HEIGHT, g.id
        assert x0 <= g.x and g.x + g.w <= x1, g.id
        assert "Not part of this node" in g.description
        assert f"{CF_DIMM_SLOTS} DDR5 slots" in g.description
        assert f"{CF_DIMM_GB} GB modules" in g.description
        assert "illustrative" in g.description
    assert (ghosts[0].w, ghosts[0].h, ghosts[0].y) == (ghosts[1].w, ghosts[1].h, ghosts[1].y)
    ids = {g.id for g in ghosts}
    for trace in (simulate(), simulate_memory_fault()):
        for s in trace:
            assert not ids & set(s.active_regions), s.step
            assert s.dimm_slots == 0, s.step


def test_all_the_memory_is_on_the_module_and_nowhere_else():
    """Every memory region is on the module, and the module holds only
    processors, their memory and the link between the processors."""
    memory = _by_kind("memory")
    assert len(memory) == 4
    for m in memory:
        assert m.on_module, m.id
    assert {r.kind for r in _module()} == {"cpu", "memory", "c2c"}
    for r in ANATOMY.regions:
        if r.kind in {"cpu", "memory", "c2c"}:
            assert r.on_module, r.id


def test_the_module_outline_encloses_nothing_else():
    """The bounding box of the on-module regions, which the renderer draws
    as the module's outline, overlaps no other region."""
    x0, y0, x1, y1 = _bbox(_module())
    for r in ANATOMY.regions:
        if r.on_module:
            continue
        outside = r.x + r.w <= x0 or x1 <= r.x or r.y + r.h <= y0 or y1 <= r.y
        assert outside, f"{r.id} is inside the module outline"


def test_every_memory_bank_sits_directly_beside_its_own_processor():
    """mem-a-* flank cpu-a and mem-b-* flank cpu-b: same height, same row, a
    gap of at most one unit, and so nothing in between. On a DIMM board the
    memory is centimetres of trace away in a row of slots."""
    for cpu_id, bank_ids in (("cpu-a", ("mem-a-1", "mem-a-2")), ("cpu-b", ("mem-b-1", "mem-b-2"))):
        cpu = _one(cpu_id)
        left, right = (_one(b) for b in bank_ids)
        for bank in (left, right):
            assert (bank.y, bank.h) == (cpu.y, cpu.h), bank.id
        assert 0 <= cpu.x - (left.x + left.w) <= 1
        assert 0 <= right.x - (cpu.x + cpu.w) <= 1
        assert (left.w, left.h) == (right.w, right.h)


def test_two_identical_processors_mirror_across_the_module_with_the_link_between():
    a, b = _one("cpu-a"), _one("cpu-b")
    link = _one("c2c")
    assert (a.x, a.w, a.h) == (b.x, b.w, b.h)
    _x0, y0, _x1, y1 = _bbox(_module())
    axis = (y0 + y1) / 2
    assert axis == NODE_HEIGHT / 2, "the module sits on the node's centre line"
    assert abs((axis - (a.y + a.h / 2)) - ((b.y + b.h / 2) - axis)) < 1e-9
    assert a.y + a.h <= link.y and link.y + link.h <= b.y
    assert a.x <= link.x and link.x + link.w <= a.x + a.w
    assert link.y + link.h / 2 == axis


def test_each_processor_has_the_same_memory():
    area = lambda ids: sum(_one(i).w * _one(i).h for i in ids)
    assert area(("mem-a-1", "mem-a-2")) == area(("mem-b-1", "mem-b-2"))


def test_the_processors_are_the_largest_things_on_the_node():
    cpu = _one("cpu-a")
    for r in ANATOMY.regions:
        if r.kind in {"memory", "c2c", "riser", "network", "management", "cooling"}:
            assert cpu.w * cpu.h > r.w * r.h, r.id


# --- the node and the rack -----------------------------------------------------


def test_airflow_axis_front_to_rear():
    """Drives, then fans, then the module, then the rear cards."""
    bay = _one("drive-bay")
    fans = _by_kind("cooling")
    x0, _y0, x1, _y1 = _bbox(_module())
    assert bay.x == 0 and bay.h == NODE_HEIGHT
    for f in fans:
        assert bay.x + bay.w <= f.x and f.x + f.w <= x0, f.id
    for kind in ("riser", "network", "management", "power"):
        for r in _by_kind(kind):
            assert x1 <= r.x, r.id
            assert r.x + r.w == ANATOMY.width, f"{r.id} does not reach the rear face"


def test_six_identical_fans_span_the_node():
    fans = sorted(_by_kind("cooling"), key=lambda r: r.y)
    assert [f.id for f in fans] == [f"fan-{i}" for i in range(1, 7)]
    first = fans[0]
    for f in fans:
        assert (f.x, f.w, f.h) == (first.x, first.w, first.h), f.id
    assert fans[-1].y + fans[-1].h - fans[0].y >= 0.9 * NODE_HEIGHT


def test_supplies_in_the_rear_corners_with_the_cards_between():
    psus = sorted(_by_kind("power"), key=lambda r: r.y)
    assert len(psus) == 2
    top, bottom = psus
    assert (top.w, top.h) == (bottom.w, bottom.h)
    assert top.y == 0 and bottom.y + bottom.h == NODE_HEIGHT
    for kind in ("riser", "network", "management"):
        for r in _by_kind(kind):
            assert top.y + top.h <= r.y and r.y + r.h <= bottom.y, r.id


def test_the_rack_strip_lies_under_the_node_with_the_feed_first():
    """The rack is drawn below the node it is made of, and the feed, the
    budget everything is divided into, comes before the nodes it powers."""
    feed, nodes = _one("rack-feed"), _one("rack-nodes")
    for r in ANATOMY.regions:
        if r.kind not in {"feed", "rack"}:
            assert r.y + r.h <= NODE_HEIGHT < feed.y, r.id
    assert (feed.y, feed.h) == (nodes.y, nodes.h)
    assert feed.x == 0 and feed.x + feed.w <= nodes.x
    assert nodes.x + nodes.w == ANATOMY.width
    assert feed.y + feed.h == ANATOMY.height
    assert nodes.w > feed.w


def test_expected_counts():
    for kind, n in {
        "storage": 1, "cooling": 6, "cpu": 2, "memory": 4, "c2c": 1, "riser": 2,
        "network": 1, "management": 1, "power": 2, "feed": 1, "rack": 1,
        "ghost": 2,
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
            if p.url.startswith("/photos/"):
                continue    # a pipeline photograph: its credit is the lock's
            assert "not an NVIDIA product image" in p.credit


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_status_names_grace_as_shipping_and_vera_as_the_successor():
    assert "2023" in ANATOMY.generation and "Vera" in ANATOMY.generation
    status = next(s for s in ANATOMY.stats if s.label == "Status")
    assert "Shipping" in status.value and "Vera" in status.value
    assert "Vera" in ANATOMY.overview and "SOCAMM" in ANATOMY.overview


def test_vendor_claims_are_attributed_and_stand_ins_are_labelled():
    """The power ratio is NVIDIA's claim wherever it appears; everything the
    drawing invents says it is illustrative or an assumption."""
    assert "NVIDIA" in ANATOMY.overview and "illustrative" in ANATOMY.overview
    mem = _one("mem-a-1").description
    assert "NVIDIA" in mem and "one-fifth" in mem
    assert "cannot be exchanged on its own" in mem
    for rid in ("drive-bay", "nic", "riser-1", "rack-feed", "rack-nodes"):
        assert "illustrative" in _one(rid).description, rid
    for rid in ("fan-1", "psu-1"):
        assert "assumption" in _one(rid).description, rid
    power = next(s for s in ANATOMY.stats if s.label == "Memory power")
    assert "NVIDIA's claim" in power.value


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "onModule" in data["regions"][0]
