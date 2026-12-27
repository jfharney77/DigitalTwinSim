"""Full-trace invariants for the PowerScale namespace engine (style of the
GPU, R760, and PowerFlex twins): assert over the whole simulate() trace,
no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    ADDED_NODES,
    ALL_NODES,
    INITIAL_NODES,
    PROTOCOLS,
    SERVING_PHASES,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "form", "stripe", "serve",
    "fill", "addnode", "rebalance", "served",
]


PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_there_is_only_ever_one_namespace():
    """THE invariant, and this twin's reason for existing. Conventional NAS
    accumulates volumes, each a future migration. OneFS presents one file
    system at four nodes and at six — growth never mints a second one."""
    for s in simulate():
        assert s.namespaces == 1, (
            f"step {s.step} ({s.phase}): {s.namespaces} namespaces — "
            f"someone provisioned a volume"
        )


def test_growing_the_cluster_requires_no_migration():
    """The administrative cost conventional NAS pays forever and this
    architecture does not pay at all. migrations_required is zero on every
    step, including across the expansion and the rebalance."""
    trace = simulate()
    assert any(s.phase == "addnode" for s in trace), (
        "no expansion step — the invariant would be untested"
    )
    for s in trace:
        assert s.migrations_required == 0, (
            f"step {s.step} ({s.phase}): {s.migrations_required} migrations "
            f"required — that is a volume architecture wearing a disguise"
        )


def test_capacity_grows_with_nodes_not_with_planning():
    """capacity_tb increases only at the addnode step, in lockstep with the
    node count — never because anything was provisioned. And used_percent
    falls there as a consequence of new hardware, not because anything was
    deleted or moved by hand."""
    trace = simulate()
    addnode_index = next(i for i, s in enumerate(trace) if s.phase == "addnode")
    growth_steps = [
        i for i in range(1, len(trace))
        if trace[i].capacity_tb > trace[i - 1].capacity_tb
    ]
    assert growth_steps == [addnode_index], (
        f"capacity changed at steps {growth_steps}, expected only the "
        f"addnode step {addnode_index}"
    )
    # Capacity never shrinks, and the jump rides on nodes joining.
    caps = [s.capacity_tb for s in trace]
    assert all(a <= b for a, b in zip(caps, caps[1:])), "capacity shrank"
    assert trace[addnode_index].nodes > trace[addnode_index - 1].nodes
    # Fullness falls at the expansion — the consequence, not an action.
    assert trace[addnode_index].used_percent < trace[addnode_index - 1].used_percent
    # And nowhere else: no step deletes or moves data to free space.
    for i in range(1, len(trace)):
        if i != addnode_index:
            assert trace[i].used_percent >= trace[i - 1].used_percent, (
                f"step {i}: usage fell outside the expansion"
            )


def test_service_continues_during_rebalance():
    """Expansion is a background task, not an outage. From the serve phase
    onward every step keeps all four protocols up — including while
    rebalancing is true."""
    trace = simulate()
    rebalancing = [s for s in trace if s.phase == "rebalance"]
    assert rebalancing, "no rebalance step — the invariant would be untested"
    assert all(s.rebalancing for s in rebalancing)
    first_serve = next(i for i, s in enumerate(trace) if s.phase == "serve")
    for s in trace[first_serve:]:
        assert s.phase in SERVING_PHASES
        for proto in PROTOCOLS:
            assert proto in s.active_regions, (
                f"step {s.step} ({s.phase}): {proto} down — clients "
                f"noticed the expansion"
            )


def test_rebalancing_flag_only_during_rebalance():
    for s in simulate():
        assert s.rebalancing == (s.phase == "rebalance"), (
            f"step {s.step} ({s.phase}): rebalancing={s.rebalancing}"
        )


def test_all_nodes_serve_all_protocols():
    """No node is the 'NFS node' or the 'SMB head'. Whenever any protocol
    is up, all four are up and every online node is lit — which is what
    makes the single namespace usable rather than merely true."""
    for s in simulate():
        lit_protos = [p for p in s.active_regions if p in PROTOCOLS]
        if lit_protos:
            assert set(lit_protos) == set(PROTOCOLS), (
                f"step {s.step}: only {lit_protos} up — a protocol head "
                f"exists somewhere"
            )
            lit_nodes = {r for r in s.active_regions if r.startswith("node-")}
            assert len(lit_nodes) == s.nodes, (
                f"step {s.step}: {len(lit_nodes)} nodes serving but "
                f"{s.nodes} online"
            )


def test_nodes_are_never_partitioned():
    """Striping spans the cluster: no step lights a strict subset of the
    online nodes for data placement. The lit node set is always empty, the
    initial four, or all six."""
    allowed = [set(), set(INITIAL_NODES), set(ALL_NODES)]
    for s in simulate():
        lit = {r for r in s.active_regions if r.startswith("node-")}
        assert lit in allowed, f"step {s.step}: partitioned node set {lit}"
        if lit:
            assert len(lit) == s.nodes, (
                f"step {s.step}: {len(lit)} nodes lit, {s.nodes} online"
            )


def test_the_new_nodes_join_and_stay():
    """Nodes five and six appear at the addnode step and serve on every
    step after — the cluster grew, it did not gain spares."""
    trace = simulate()
    addnode_index = next(i for i, s in enumerate(trace) if s.phase == "addnode")
    for s in trace[:addnode_index]:
        for n in ADDED_NODES:
            assert n not in s.active_regions, (
                f"step {s.step}: {n} active before it joined"
            )
    for s in trace[addnode_index:]:
        assert s.nodes == len(ALL_NODES)
        for n in ADDED_NODES:
            assert n in s.active_regions, f"step {s.step}: {n} idle after joining"


def test_rebalancing_is_the_longest_stage():
    """Unique max cycle_cost. Redistributing data onto new nodes is
    genuinely slow, and it is the price of never having to migrate."""
    trace = simulate()
    rebalance = next(s for s in trace if s.phase == "rebalance")
    max_cost = max(s.cycle_cost for s in trace)
    assert rebalance.cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1, (
        "the rebalance must be the single longest stage"
    )


def test_the_namespace_region_is_lit_from_stripe_onward():
    """Once the file system is laid out, the one namespace never goes
    dark — it is the thing every later step is about."""
    trace = simulate()
    first_stripe = next(i for i, s in enumerate(trace) if s.phase == "stripe")
    for s in trace[first_stripe:]:
        assert "namespace" in s.active_regions, (
            f"step {s.step} ({s.phase}): the namespace went dark"
        )


def test_no_usage_before_the_namespace_is_served():
    for s in simulate():
        if s.used_percent > 0:
            assert s.phase in SERVING_PHASES, (
                f"step {s.step}: data present before clients could write it"
            )


def test_growth_is_never_described_as_a_volume_growing():
    # The twin's thesis is "there are no volumes"; a step label or spec stat
    # saying the volume grows would contradict the hero copy on the same page.
    texts = [s.label for s in simulate()] + [st.value for st in ANATOMY.stats]
    for text in texts:
        assert "volume becomes larger" not in text, text
        assert "volume simply becomes larger" not in text, text


def test_every_trace_step_is_authored_at_every_level():
    # The reading-level control must change the step prose on the main page,
    # not only the anatomy overview.
    from app.leveling import LEVELS, resolve

    for s in simulate():
        texts = {lv: resolve(s.description, lv) for lv in LEVELS}
        assert len(set(texts.values())) == len(LEVELS), s.phase


# --- Per-node fill (DCI-007) -------------------------------------------------

# Per-node values are rounded to 0.001 TB in the engine, so a sum over n
# nodes may sit up to n * 0.0005 TB from the cluster figure.
def _sum_tolerance(n: int) -> float:
    return n * 0.0005 + 1e-9


def _populated():
    return [s for s in simulate() if s.node_used_tb]


def _percentages(s) -> dict[str, float]:
    return {
        n: 100 * s.node_used_tb[n] / s.node_capacity_tb[n] for n in s.node_used_tb
    }


def _spread(s) -> float:
    pct = _percentages(s).values()
    return max(pct) - min(pct)


def test_node_fill_is_keyed_by_the_nodes_in_the_cluster():
    """Empty before the cluster forms; afterwards exactly the live nodes, in
    both dicts, and every key is a node region in the map."""
    node_ids = {r.id for r in ANATOMY.regions if r.kind == "node"}
    for s in simulate():
        if s.nodes == 0:
            assert s.node_used_tb == {} and s.node_capacity_tb == {}
            continue
        assert list(s.node_used_tb) == ALL_NODES[: s.nodes], s.phase
        assert list(s.node_capacity_tb) == ALL_NODES[: s.nodes], s.phase
        assert set(s.node_used_tb) <= node_ids


def test_node_fill_sums_to_the_cluster_used_tb():
    """Sum of node_used_tb == capacity_tb * used_percent / 100 in every state
    where it is populated, to the engine's 0.001 TB rounding per node."""
    states = _populated()
    assert len(states) == len(simulate()) - 1  # all but the unjoined state
    for s in states:
        cluster_used = s.capacity_tb * s.used_percent / 100
        assert abs(sum(s.node_used_tb.values()) - cluster_used) <= _sum_tolerance(
            s.nodes
        ), s.phase


def test_node_capacity_sums_to_the_cluster_capacity():
    for s in _populated():
        assert abs(sum(s.node_capacity_tb.values()) - s.capacity_tb) <= _sum_tolerance(
            s.nodes
        ), s.phase
        assert all(c > 0 for c in s.node_capacity_tb.values())
        assert all(
            0 <= s.node_used_tb[n] <= s.node_capacity_tb[n] for n in s.node_used_tb
        )


def test_new_nodes_arrive_empty():
    """At the first addnode state the two new nodes read 0 and the four old
    ones still hold everything they held when the cluster was filling."""
    trace = simulate()
    first = next(s for s in trace if s.phase == "addnode")
    before = trace[first.step - 1]
    for n in ADDED_NODES:
        assert n not in before.node_used_tb
        assert first.node_used_tb[n] == 0
    for n in INITIAL_NODES:
        assert first.node_used_tb[n] == before.node_used_tb[n] > 0


def test_rebalance_never_raises_the_spread():
    """Fullest minus emptiest, in percentage points, never goes up across a
    rebalancing state or the state that follows it; and the rebalance in
    this trace strictly narrows it."""
    trace = simulate()
    narrowed = False
    for prev, s in zip(trace, trace[1:]):
        if not (s.rebalancing or prev.rebalancing):
            continue
        assert _spread(s) <= _spread(prev) + 1e-9, s.phase
        narrowed = narrowed or _spread(s) < _spread(prev)
    assert narrowed


def test_rebalance_moves_data_onto_the_new_nodes_without_adding_any():
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if not s.rebalancing:
            continue
        assert abs(
            sum(s.node_used_tb.values()) - sum(prev.node_used_tb.values())
        ) <= _sum_tolerance(s.nodes)
        for n in ADDED_NODES:
            assert s.node_used_tb[n] > prev.node_used_tb[n]
        for n in INITIAL_NODES:
            assert s.node_used_tb[n] < prev.node_used_tb[n]


def test_every_node_is_level_once_served():
    """At served, every node is within 1 percentage point of the mean."""
    s = simulate()[-1]
    assert s.phase == "served"
    pct = _percentages(s)
    mean = sum(pct.values()) / len(pct)
    assert abs(mean - s.used_percent) < 1e-6
    assert all(abs(p - mean) <= 1.0 for p in pct.values())


def test_data_spreads_evenly_while_the_cluster_fills():
    for s in simulate():
        if s.phase in {"serve", "fill"}:
            assert _spread(s) < 1e-6
