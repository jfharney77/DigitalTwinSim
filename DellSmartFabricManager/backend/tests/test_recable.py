"""The recabling plan (DCI-159): app/recable.py and the recable step's plan.

The plan reads the manager's reading, never the cabled truth; the property
test runs every permutation of the eight leaf ends (8! = 40,320)."""

from __future__ import annotations

import itertools

import app.recable as recable_module
from app.engine import CROSSED_PAIR, new_fabric, simulate
from app.recable import NEEDS_A_CABLE, Cabling, apply, decompose, misplacement, plan, plan_raw
from twinkit.testing import assert_engine_is_pure


def _blueprint() -> Cabling:
    links = new_fabric(miscabled=False)["links"]
    bp = {l["id"]: (l["bp_spine"], l["bp_port"]) for l in links}
    return Cabling(bp, dict(bp), {l["id"]: l["leaf"] for l in links})


BP = _blueprint()
PORTS = sorted(BP.blueprint)


def _with(seen: dict) -> Cabling:
    return Cabling(BP.blueprint, {**BP.seen, **seen}, BP.leaf)


def test_module_is_pure():
    assert_engine_is_pure(recable_module)


def test_trace_reading_is_one_two_cycle():
    (step,) = [s for s in simulate() if s.recabling_plan is not None]
    assert step.phase == "recable"
    p = step.recabling_plan
    assert p.cycles == [list(CROSSED_PAIR)] and p.chains == []
    assert p.misplaced_ends == p.cable_moves == step.cables_moved_by_hand == 2
    assert p.swaps == 1
    assert all(not m.leaves_with_no_uplink for m in p.moves)
    # leaf 3 and leaf 4 are one spine from isolation at the start (the twin's
    # own counter before the fix) and neither is after the second plug
    before = {l.leaf for l in step.links}
    assert set(p.moves[0].leaves_one_spine_from_isolation) == {"leaf-3", "leaf-4"}
    assert p.moves[-1].leaves_one_spine_from_isolation == []
    assert before


def test_plan_reads_the_reading_not_the_cables():
    """Before the first validation the manager has seen nothing: no plan."""
    fabric = new_fabric(miscabled=True)
    assert misplacement(recable_module.from_links(fabric["links"])) == {}


def test_three_cycle_starts_at_l3_s1():
    seen = {"l2-s1": BP.blueprint["l2-s2"], "l2-s2": BP.blueprint["l3-s1"],
            "l3-s1": BP.blueprint["l2-s1"]}
    p = plan(_with(seen))
    assert p.cable_moves == 3 and p.swaps == 2
    (start,) = p.starts
    assert start.start == "l3-s1"
    assert sorted(start.starts_that_darken_a_leaf) == ["l2-s1", "l2-s2"]
    assert all(not m.leaves_with_no_uplink for m in p.moves)
    assert apply(_with(seen), p) == BP.blueprint


def test_chain_into_an_unused_port():
    """A cable on a port the blueprint leaves empty: every plug lands in an
    empty port (apply() asserts it) and the chain ends right."""
    blueprint = dict(BP.blueprint)
    leaf = {**BP.leaf, "l1-e3": "leaf-1"}
    seen = {**BP.seen, "l1-e3": BP.blueprint["l1-s1"], "l1-s1": None}
    c = Cabling(blueprint, seen, leaf)
    p = plan(c)
    assert p.cycles == [] and p.chains == [["l1-e3", "l1-s1"]]
    assert [m.action for m in p.moves] == ["unplug", "plug"]
    end = apply(c, p)
    assert end["l1-s1"] == BP.blueprint["l1-s1"] and end["l1-e3"] is None


def test_chain_with_a_cable_on_an_unused_spine_port_needs_a_cable():
    seen = {"l1-s1": ("spine-1", "Eth1/9")}
    c = _with(seen)
    p = plan(c)
    assert p.chains == [["l1-s1", "(nowhere)"]]
    assert p.moves[0].action == "remove" and p.moves[0].note == NEEDS_A_CABLE
    # a longer chain: l2-s1 holds l1-s1's cable, l1-s1 holds a foreign one
    seen = {"l1-s1": ("spine-1", "Eth1/9"), "l2-s1": BP.blueprint["l1-s1"], "l2-s2": None}
    c = _with(seen)
    p = plan(c)
    assert p.chains == [["l2-s1", "l1-s1", "(nowhere)"]]
    assert [m.action for m in p.moves] == ["remove", "unplug", "plug"]
    assert apply(c, p)["l1-s1"] == BP.blueprint["l1-s1"]


def _darkens(cycle: list[str], leaf: dict[str, str]) -> bool:
    """Independent check: with this rotation, does a leaf ever have all its
    ports out at once?"""
    ports_of: dict[str, set[str]] = {}
    for p, lf in leaf.items():
        ports_of.setdefault(lf, set()).add(p)
    out = {cycle[0]}
    events = [set(out)]
    for p in cycle[1:]:
        out.add(p)
        events.append(set(out))
        out.discard(p)
    return any(ports_of[leaf[p]] <= ev for ev in events for p in ev)


def test_every_permutation_of_the_eight_leaf_ends():
    cables = [BP.blueprint[p] for p in PORTS]
    checked = dark_avoidable = 0
    darkens: dict[tuple[str, ...], bool] = {}
    for perm in itertools.permutations(cables):
        c = Cabling(BP.blueprint, dict(zip(PORTS, perm)), BP.leaf)
        p = plan_raw(c)
        n = p.misplaced
        assert n == sum(1 for port, cable in zip(PORTS, perm) if BP.blueprint[port] != cable)
        plugs = [m.port for m in p.moves if m.action == "plug"]
        assert len(plugs) == len(set(plugs)) == n          # every end moved once
        assert n - len(p.cycles) == sum(len(cy) - 1 for cy in p.cycles)  # swaps
        assert p.chains == []
        assert apply(c, p) == BP.blueprint
        assert max((m.ends_out for m in p.moves), default=0) <= 2
        for cycle, _start, score, _ in p.starts:
            i = cycle.index(min(cycle))
            key = tuple(cycle[i:] + cycle[:i])
            if key not in darkens:
                rotations = [cycle[i:] + cycle[:i] for i in range(len(cycle))]
                darkens[key] = all(_darkens(r, BP.leaf) for r in rotations)
            if not darkens[key]:
                dark_avoidable += 1
                assert score[0] == 0, cycle
            else:
                assert score[0] > 0
        checked += 1
    assert checked == 40_320 and dark_avoidable > 0
    # the dressed plan agrees with the raw one on a sample
    for perm in itertools.islice(itertools.permutations(cables), 0, 40_320, 997):
        c = Cabling(BP.blueprint, dict(zip(PORTS, perm)), BP.leaf)
        full = plan(c)
        assert full.cable_moves == full.misplaced_ends
        assert full.swaps == full.misplaced_ends - len(full.cycles)


def test_decompose_orders_cycles_by_length():
    m = {"a": "b", "b": "c", "c": "a", "x": "y", "y": "x"}
    cycles, chains = decompose(m)
    assert [len(cy) for cy in cycles] == [2, 3] and chains == []


def test_tour_names_the_plans_start():
    from app.tour import TOUR_RESPONSE

    (step,) = [s for s in simulate() if s.recabling_plan is not None]
    (start,) = step.recabling_plan.starts
    (tour_step,) = [t for t in TOUR_RESPONSE.tour.steps if t.id == "software-cannot-move-a-cable"]
    assert tour_step.trace_cursor == step.step
    assert f"starts at {start.start}" in tour_step.script
    assert start.starts_that_darken_a_leaf == []
