"""Full-trace invariants for the cluster-join engine (house style: assert
over the whole simulate() trace, no HTTP layer).

The signature invariants are the launch claims made testable: downtime is
identically zero, service never pauses, the mixed-generation join happens
exactly once, the live rebalance is the honest longest stage, and the 3x
performance multiplier is earned once every volume has moved — never before."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "steady", "power", "join", "mesh", "rebalance", "cutover", "repurpose",
    "elite",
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


def test_downtime_is_always_zero():
    """The twin's reason for existing: host-visible downtime across the
    entire modernization is identically zero, on every single step."""
    for state in simulate():
        assert state.downtime_seconds == 0, (
            f"step {state.step} ({state.label!r}) reports downtime — the "
            f"no-forklift claim just failed"
        )


def test_service_never_pauses():
    """IOPS is positive on every step and never falls below 85% of the
    starting baseline — the rebalance may tax service, never stop it."""
    trace = simulate()
    base = trace[0].iops_thousands
    assert base > 0
    for state in trace:
        assert state.iops_thousands > 0, f"step {state.step}: service stopped"
        assert state.iops_thousands >= 0.85 * base, (
            f"step {state.step}: served IOPS fell below the floor"
        )


def test_generations_join_exactly_once():
    """One generation before the join, two from the join to the end —
    monotone, exactly one increment, and it lands in the join phase.
    Mixed-generation membership is the end state, not a transition."""
    trace = simulate()
    gens = [s.generations_in_cluster for s in trace]
    assert gens[0] == 1
    assert gens[-1] == 2
    assert all(a <= b for a, b in zip(gens, gens[1:])), "generations regressed"
    increments = [
        i for i in range(1, len(trace)) if gens[i] == gens[i - 1] + 1
    ]
    assert len(increments) == 1, "the join must happen exactly once"
    assert trace[increments[0]].phase == "join"


def test_rebalance_is_the_longest_stage():
    """Moving petabytes live takes hours; the trace dwells there. The
    honest location of the cost of 'no migration project' is duration."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1, "the longest stage must be unique"
    assert longest[0].phase == "rebalance"


def test_performance_triples_only_after_cutover():
    """The 3x claim is earned by the sequence: while anything is still being
    moved or checked the cluster stays within the trace's workload limit
    (≤1.2x), and from the step that lifts it (phase ``cutover``) it serves
    ≥3x, with every volume already on the Elite."""
    trace = simulate()
    base = trace[0].iops_thousands
    cut = next(i for i, s in enumerate(trace) if s.phase == "cutover")
    for state in trace[:cut]:
        assert state.iops_thousands <= 1.2 * base, (
            f"step {state.step}: the 3x showed up before cutover earned it"
        )
    for state in trace[cut:]:
        assert state.data_on_elite_pct == 100
        assert state.iops_thousands >= 3 * base, (
            f"step {state.step}: post-cutover service below the 3x claim"
        )


def test_effective_capacity_only_grows_and_jumps_at_the_join():
    """Capacity is monotone and its single jump is the join — joining a
    cluster is what adds a pool; nothing else in the trace does."""
    trace = simulate()
    caps = [s.effective_tb for s in trace]
    assert all(a <= b for a, b in zip(caps, caps[1:])), "capacity shrank"
    jumps = [i for i in range(1, len(trace)) if caps[i] > caps[i - 1]]
    assert len(jumps) == 1, "capacity must jump exactly once"
    assert trace[jumps[0]].phase == "join"
    assert caps[-1] >= 5800, "the Elite pool alone is 5.8 PB effective"


def test_the_mesh_carries_the_migration():
    """The cluster network lights first in the mesh phase — never
    before — and is active on every rebalance step: all cross-generation
    data movement rides it."""
    trace = simulate()
    first_mesh = next(i for i, s in enumerate(trace) if s.phase == "mesh")
    for state in trace[:first_mesh]:
        assert "cluster-mesh" not in state.active_regions, (
            f"step {state.step}: the mesh lit before the mesh phase"
        )
    for state in trace:
        if state.phase == "rebalance":
            assert "cluster-mesh" in state.active_regions, (
                f"step {state.step}: rebalancing without the interconnect"
            )


def test_elite_nodes_wake_in_lockstep():
    """In the power phase, whatever lights on node A lights on node B too —
    the dual-canister habit inherited from the PowerStore twin."""
    for state in simulate():
        if state.phase != "power":
            continue
        active = set(state.active_regions)
        for rid in active:
            if rid.endswith("-a"):
                twin = rid[:-2] + "-b"
                assert twin in active, (
                    f"step {state.step}: {rid} lit without its twin {twin}"
                )
            elif rid.endswith("-b"):
                twin = rid[:-2] + "-a"
                assert twin in active, (
                    f"step {state.step}: {rid} lit without its twin {twin}"
                )


def test_the_prior_generation_is_never_evicted():
    """The final steady state still lights prior-generation hardware —
    repurposed, not retired. Mixed-generation is where the story ends."""
    trace = simulate()
    last = trace[-1]
    assert any(rid.startswith("prior-") for rid in last.active_regions), (
        "the old array vanished from the end state — that's a forklift "
        "with extra steps"
    )
    assert last.generations_in_cluster == 2


# --- DCI-160: where the data lives and which door the hosts use -------------


def test_data_moves_only_during_the_rebalance_and_never_back():
    """Nothing is on the Elite until the copy starts, the share only grows,
    and it is all there before cutover — the copy and the cutover are two
    separate events."""
    trace = simulate()
    pcts = [s.data_on_elite_pct for s in trace]
    assert all(0 <= p <= 100 for p in pcts)
    assert all(a <= b for a, b in zip(pcts, pcts[1:])), "data moved back"
    first_rebalance = next(
        i for i, s in enumerate(trace) if s.phase == "rebalance"
    )
    assert all(p == 0 for p in pcts[:first_rebalance]), (
        "volumes moved before the rebalance began"
    )
    cut = next(i for i, s in enumerate(trace) if s.phase == "cutover")
    assert pcts[cut - 1] == 100, "cutover began before the data had moved"
    assert all(p == 100 for p in pcts[cut:])
    moving = [s for s in trace if 0 < s.data_on_elite_pct < 100]
    assert moving, "the trace never shows the copy part-way"
    assert all(s.phase == "rebalance" for s in moving)


def test_the_share_moved_is_the_trace_clock_at_a_constant_rate():
    """The drawing's stated assumption, re-derived here from the trace's own
    clock: the copy runs from the mesh step to the last rebalance step, so the
    step between them reads (14,400 - 720) / (21,600 - 720) = 65.5 %, drawn
    as 66 %."""
    trace = simulate()
    start = next(s for s in trace if s.phase == "mesh").elapsed_seconds
    end = [s for s in trace if s.phase == "rebalance"][-1].elapsed_seconds
    assert (start, end) == (720, 21600)
    for s in trace:
        frac = min(max(s.elapsed_seconds - start, 0), end - start) / (end - start)
        assert abs(s.data_on_elite_pct - 100 * frac) <= 0.5, s.step
    assert [s.data_on_elite_pct for s in trace] == [
        0, 0, 0, 0, 0, 0, 66, 100, 100, 100, 100,
    ]


def test_host_paths_move_with_the_volumes():
    """A volume is served by the appliance that holds it, so the share served
    by the Elite is the share resident on it, on every step: no step reads
    migrated data through the prior array."""
    for s in simulate():
        assert s.served_by_elite_pct == s.data_on_elite_pct, s.step


def test_each_front_end_is_lit_while_it_holds_volumes():
    """The Elite's ports light as soon as it serves anything, and the prior
    array's while it still holds any volume. The repurpose step lights the
    prior ports again for the second job, with nothing moved back."""
    trace = simulate()
    for s in trace:
        active = set(s.active_regions)
        prior = {r for r in active if r.startswith("prior-io-")}
        elite = {r for r in active if r.startswith("elite-io-")}
        if s.served_by_elite_pct < 100:
            assert prior == {"prior-io-a", "prior-io-b"}, s.step
        if s.phase == "rebalance":
            assert elite == {"elite-io-a", "elite-io-b"}, s.step
        if elite:
            assert s.served_by_elite_pct > 0, s.step
    last_move = [s for s in trace if s.phase == "rebalance"][-1]
    assert not any(r.startswith("prior-io-") for r in last_move.active_regions)


def test_served_iops_rises_with_the_share_moved_and_is_then_released():
    """During the move IOPS goes from baseline to the trace's 1.2x limit in
    proportion to the volumes moved: 250 + 50 x 66 % = 283, then 300."""
    trace = simulate()
    rebalance = [s for s in trace if s.phase == "rebalance"]
    assert [s.iops_thousands for s in rebalance] == [283, 300]
    for s in trace:
        if s.phase in ("steady", "power", "join", "mesh", "rebalance"):
            assert s.iops_thousands == 250 + 50 * s.served_by_elite_pct // 100


def test_hosts_are_mapped_to_both_appliances_before_the_first_move():
    """Said at every reading level on the step before anything moves."""
    from app.leveling import LEVELS, variant_for

    trace = simulate()
    mesh = next(s for s in trace if s.phase == "mesh")
    assert mesh.data_on_elite_pct == 0
    for level in LEVELS:
        text = variant_for(mesh.description, level)
        assert "mapped to both" in text.lower(), level


def test_no_prose_says_the_prior_array_serves_migrated_data():
    """The retired story: copy everything while the old array serves it, then
    switch every path later. None of its phrases may come back."""
    from pathlib import Path

    retired = [
        "front end stays dark", "stays dark until", "until cutover",
        "through the prior array's ports", "served through the paths they always",
        "hosts stay on the prior", "front-end cutover is still",
        "old array keeps answering", "paths never close",
    ]
    app_dir = Path(__file__).resolve().parents[1] / "app"
    for name in ("engine", "tour", "anatomy", "catalog", "usecases", "models"):
        source = (app_dir / f"{name}.py").read_text(encoding="utf-8")
        flat = __import__("re").sub(r'"\s*\n\s*"', "", source).lower()
        for phrase in retired:
            assert phrase not in flat, (name, phrase)


def test_the_floor_the_map_draws_is_the_floor_the_trace_keeps():
    """SERVICE_FLOOR_PCT is what the floor strip's tick is drawn at; every
    step's served IOPS is at or above it."""
    from app.engine import SERVICE_FLOOR_PCT

    trace = simulate()
    base = trace[0].iops_thousands
    assert SERVICE_FLOOR_PCT == 85
    assert all(100 * s.iops_thousands >= SERVICE_FLOOR_PCT * base for s in trace)
