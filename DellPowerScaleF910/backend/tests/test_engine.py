"""Full-trace invariants for the PowerScale F910 expansion engine: assert
over the whole ``simulate()`` trace and its one-node counterfactual, with no
HTTP layer. The four invariants DCI-006 names are the first four domain tests.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CLASS_OF,
    MAX_WIDENING_NODES,
    next_node_usable_tb,
    node_count_table,
    pool_usable_tb,
    stripe_units,
    F600_DRIVE_TB,
    F600_DRIVES,
    F600_NODES,
    F910_DRIVE_TB,
    F910_DRIVES,
    F910_NODES,
    HOT_PATH,
    MIN_NODES_PER_POOL,
    PATHS,
    POOL_F600,
    POOL_F910,
    TREE,
    node_raw_tb,
    simulate,
    simulate_single_node,
    usable_fraction,
)
from app.leveling import registry
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["running", "rack", "join", "pool", "policy", "move", "tiered"]
SINGLE_NODE_ORDER = ["running", "rack", "join", "stranded"]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
SINGLE_NODE_PROFILE = TraceProfile(phases=SINGLE_NODE_ORDER, anatomy=ANATOMY)

BOTH = [simulate, simulate_single_node]


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_counterfactual_trace_invariants():
    assert_trace_invariants(simulate_single_node(), SINGLE_NODE_PROFILE)
    assert_deterministic(simulate_single_node)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the spec's four invariants ----------------------------------------------


@pytest.mark.parametrize("produce", BOTH)
def test_used_data_is_conserved_across_the_policy_move(produce):
    """Total file data is the same on every step, the two pools always sum
    to it, and so do the placements. A move relocates; it never adds or
    loses."""
    total = sum(TREE.values())
    for s in produce():
        assert s.used_tb == total, f"step {s.step}: {s.used_tb} TB, expected {total}"
        assert s.used_f600_tb + s.used_f910_tb == s.used_tb, f"step {s.step}"
        assert sum(p.tb for p in s.placements) == s.used_tb, f"step {s.step}"
        assert sum(p.used_tb for p in s.node_pools) == s.used_tb, f"step {s.step}"


def test_the_move_actually_moves_something():
    """The conservation test would pass on a trace in which nothing moved."""
    trace = simulate()
    assert trace[0].used_f910_tb == 0
    moving = [s for s in trace if s.moving]
    assert moving and all(0 < s.used_f910_tb < TREE[HOT_PATH] for s in moving)
    assert trace[-1].used_f910_tb == TREE[HOT_PATH]
    assert trace[-1].used_f600_tb == sum(TREE.values()) - TREE[HOT_PATH]
    for s in trace:
        for m in s.moves:
            assert m.selected_tb == TREE[HOT_PATH]
            assert m.moved_tb == s.used_f910_tb
            assert (m.source_pool, m.target_pool) == (POOL_F600, POOL_F910)


@pytest.mark.parametrize("produce", BOTH)
def test_a_provisioned_pool_never_has_fewer_than_three_nodes(produce):
    for s in produce():
        for pool in s.node_pools:
            if pool.provisioned:
                assert len(pool.node_ids) >= MIN_NODES_PER_POOL, (
                    f"step {s.step}: {pool.id} provisioned with {len(pool.node_ids)} nodes"
                )
            else:
                assert pool.usable_tb == 0 and pool.used_tb == 0, (
                    f"step {s.step}: unprovisioned {pool.id} holds or offers space"
                )


@pytest.mark.parametrize("produce", BOTH)
def test_nodes_of_different_compatibility_classes_never_share_a_pool(produce):
    model_of = {**{n: "F600" for n in F600_NODES}, **{n: "F910" for n in F910_NODES}}
    assert CLASS_OF["F600"] != CLASS_OF["F910"]
    assert CLASS_OF["F910"] == CLASS_OF["F900"], "Dell: F910 is pool compatible with the F900"
    for s in produce():
        seen: set[str] = set()
        for pool in s.node_pools:
            classes = {CLASS_OF[model_of[n]] for n in pool.node_ids}
            assert classes == {pool.compatibility_class}, (
                f"step {s.step}: {pool.id} mixes classes {classes}"
            )
            assert not seen & set(pool.node_ids), f"step {s.step}: a node is in two pools"
            seen |= set(pool.node_ids)


@pytest.mark.parametrize("produce", BOTH)
def test_the_namespace_path_set_is_unchanged_by_expansion(produce):
    trace = produce()
    for s in trace:
        assert s.paths == PATHS == trace[0].paths, f"step {s.step}: paths changed"
        assert {p.path for p in s.placements} == set(PATHS), f"step {s.step}"
        assert s.namespaces == 1 and s.paths_changed == 0, f"step {s.step}"


# --- the rest of the model ---------------------------------------------------


def test_capacity_is_bays_times_drive_size():
    """An independent hand calculation of every capacity the trace states."""
    assert node_raw_tb(F910_DRIVES, F910_DRIVE_TB) == 368.64  # 24 x 15.36
    assert node_raw_tb(F600_DRIVES, F600_DRIVE_TB) == 61.44   # 8 x 7.68
    first, last = simulate()[0], simulate()[-1]
    assert first.raw_tb == 245.76 and first.usable_tb == 184.32   # x 3/4
    f910 = next(p for p in last.node_pools if p.id == POOL_F910)
    assert f910.raw_tb == 1105.92 and f910.usable_tb == 737.28    # x 2/3
    assert last.raw_tb == 1351.68 and last.usable_tb == 921.6
    assert first.used_percent == 81.4 and last.used_percent == 16.3
    assert f910.used_percent == 12.2
    assert next(p for p in last.node_pools if p.id == POOL_F600).used_percent == 32.6


def test_usable_fraction_limits():
    """(N - 1) / N: two thirds at the three-node minimum, rising towards one,
    and never above it. At two nodes a +2d:1n stripe would be half parity."""
    assert usable_fraction(3) == pytest.approx(2 / 3)
    assert usable_fraction(4) == 0.75
    assert usable_fraction(2) == 0.5
    values = [usable_fraction(n) for n in range(3, 253)]
    assert all(a < b < 1 for a, b in zip(values, values[1:]))


@pytest.mark.parametrize("produce", BOTH)
def test_no_pool_is_overfull(produce):
    for s in produce():
        for pool in s.node_pools:
            assert pool.used_tb <= pool.usable_tb, f"step {s.step}: {pool.id} overfull"


def test_capacity_grows_only_when_the_pool_is_provisioned():
    """Racking the nodes adds nothing and admitting them adds nothing; usable
    capacity changes on exactly one step, the one where the pool forms."""
    trace = simulate()
    grew = [i for i in range(1, len(trace)) if trace[i].usable_tb != trace[i - 1].usable_tb]
    assert [trace[i].phase for i in grew] == ["pool"]
    assert trace[grew[0]].pools == 2 and trace[grew[0] - 1].pools == 1
    assert trace[grew[0]].used_f910_tb == 0, "the new pool starts empty"


def test_joining_the_cluster_is_not_joining_a_pool():
    join = next(s for s in simulate() if s.phase == "join")
    assert join.cluster_nodes == 7 and join.provisioned_nodes == 4
    assert join.unprovisioned == F910_NODES and join.unprovisioned_nodes == 3
    assert join.pools == 1
    f600 = next(p for p in join.node_pools if p.id == POOL_F600)
    assert f600.node_ids == F600_NODES, "the F600 pool did not widen"


@pytest.mark.parametrize("produce", BOTH)
def test_node_counts_agree(produce):
    for s in produce():
        assert s.cluster_nodes == s.provisioned_nodes + s.unprovisioned_nodes
        assert s.pools == sum(1 for p in s.node_pools if p.provisioned)
        assert s.unprovisioned_nodes == len(s.unprovisioned)


def test_only_a_provisioned_pool_receives_data_and_only_under_a_policy():
    for s in simulate():
        if s.used_f910_tb:
            assert s.moves, f"step {s.step}: data on the F910 pool with no policy"
            assert next(p for p in s.node_pools if p.id == POOL_F910).provisioned
        for p in s.placements:
            if p.pool_id == POOL_F910:
                assert p.path == HOT_PATH, f"step {s.step}: {p.path} moved without a policy"


def test_the_move_is_the_longest_stage():
    trace = simulate()
    move = next(s for s in trace if s.phase == "move")
    costs = [s.cycle_cost for s in trace]
    assert move.cycle_cost == max(costs) and costs.count(max(costs)) == 1
    assert move.moving and [s.phase for s in trace if s.moving] == ["move"]


def test_clients_and_the_namespace_are_lit_while_data_moves():
    """The move is online: the step that moves data lights the clients."""
    move = next(s for s in simulate() if s.moving)
    assert {"clients", "namespace", "smartpools", "backend"} <= set(move.active_regions)


def test_unjoined_nodes_are_never_lit():
    for produce in BOTH:
        for s in produce():
            joined = {n for p in s.node_pools for n in p.node_ids}
            lit = {r for r in s.active_regions if r.startswith(("f600-", "f910-"))}
            assert lit <= joined, f"step {s.step}: lit before joining: {lit - joined}"


# --- the counterfactual ------------------------------------------------------


def test_one_node_cannot_form_a_pool_and_adds_nothing():
    trace = simulate_single_node()
    first, last = trace[0], trace[-1]
    assert last.phase == "stranded"
    assert last.cluster_nodes == 5 and last.unprovisioned == ["f910-1"]
    assert last.pools == 1
    assert (last.raw_tb, last.usable_tb, last.used_percent) == (
        first.raw_tb, first.usable_tb, first.used_percent,
    )
    assert not any(s.moves or s.moving for s in trace)
    waiting = next(p for p in last.node_pools if p.id == POOL_F910)
    assert not waiting.provisioned and waiting.raw_tb == 368.64


def test_the_counterfactual_starts_where_the_main_trace_starts():
    a, b = simulate()[0], simulate_single_node()[0]
    assert a.model_dump() == b.model_dump()


def test_the_default_trace_never_strands_a_node():
    assert "stranded" not in {s.phase for s in simulate()}
    assert simulate()[-1].unprovisioned_nodes == 0


# --- prose -------------------------------------------------------------------


@pytest.mark.parametrize("produce", BOTH)
def test_every_trace_step_is_authored_at_one_three_and_five(produce):
    reg = registry()
    for s in produce():
        variants = reg.get(s.description)
        assert variants is not None, f"step {s.step}: description not wrapped in L()"
        assert {1, 3, 5} <= set(variants), (s.phase, sorted(variants))
        assert len({variants[1], variants[3], variants[5]}) == 3, s.phase


@pytest.mark.parametrize("produce", BOTH)
def test_the_prose_quotes_the_numbers_the_state_carries(produce):
    """A description that states a capacity must state the one in the state."""
    for s in produce():
        if s.phase == "pool":
            assert "921.6 TB" in s.description and "184.32 TB" in s.description
            assert f"{round(s.used_percent)}%" in s.description
        if s.phase == "move":
            assert f"{s.used_f910_tb} TB" in s.description
        if s.phase == "stranded":
            assert f"{s.usable_tb} TB" in s.description


# --- the stripe, and what the next node buys (TI-136) -------------------------


@pytest.mark.parametrize("produce", BOTH)
def test_the_stripe_is_the_usable_fraction(produce):
    for s in produce():
        for p in s.node_pools:
            total = p.stripe_data_units + p.stripe_parity_units
            if not p.provisioned:
                assert total == 0 and p.next_node_usable_tb is None
                continue
            assert total == 2 * len(p.node_ids), "two cells per node"
            assert p.stripe_parity_units == 2
            assert p.stripe_data_units / total == pytest.approx(p.usable_tb / p.raw_tb)


def test_the_next_node_is_the_difference_of_two_pools():
    last = simulate()[-1]
    pools = {p.id: p for p in last.node_pools}
    assert pools[POOL_F910].next_node_usable_tb == 368.64
    assert pools[POOL_F600].next_node_usable_tb == 61.44
    for p in pools.values():
        n = len(p.node_ids)
        assert p.next_node_usable_tb == round(
            pool_usable_tb(n + 1, p.drives_per_node, p.drive_tb) - p.usable_tb, 2
        )
    assert (pools[POOL_F910].stripe_data_units, pools[POOL_F600].stripe_data_units) == (4, 6)


def test_the_stripe_is_not_extrapolated():
    assert stripe_units(2) is None
    assert stripe_units(3) == (4, 2) and stripe_units(4) == (6, 2)
    assert stripe_units(MAX_WIDENING_NODES) == (16, 2)
    assert stripe_units(MAX_WIDENING_NODES + 1) is None
    assert next_node_usable_tb(MAX_WIDENING_NODES, F910_DRIVES, F910_DRIVE_TB) is None


def test_the_node_count_table():
    rows = node_count_table()
    assert [r.nodes for r in rows] == [3, 4, 5, 6]
    assert [r.raw_per_usable for r in rows] == [1.5, 1.33, 1.25, 1.2]
    assert (rows[0].raw_tb, rows[0].usable_tb) == (1105.92, 737.28)
    for a, b in zip(rows, rows[1:]):
        assert round(b.usable_tb - a.usable_tb, 2) == 368.64
