"""Full-trace invariants for the XE9785L power-on engine (style of the GPU,
XE9680 and XE9712 twins): assert over the whole simulate() trace, no HTTP
layer."""

from __future__ import annotations

from collections import deque

from app.anatomy import ANATOMY
from app.engine import GPUS, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "coolant", "power", "post", "gpuinit", "mesh", "fabric", "ready"]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def _switches_on_worst_path() -> int:
    """Intermediate nodes on the longest shortest path between two GPUs,
    computed from the anatomy's link graph (BFS). A switched fabric would
    make this 1; a full mesh makes it 0."""
    gpus = [r.id for r in ANATOMY.regions if r.kind == "gpu"]
    adj: dict[str, set[str]] = {g: set() for g in gpus}
    for link in ANATOMY.links:
        adj[link.a].add(link.b)
        adj[link.b].add(link.a)
    worst = 0
    for src in gpus:
        dist = {src: 0}
        queue = deque([src])
        while queue:
            u = queue.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    queue.append(v)
        assert set(dist) == set(gpus), f"{src} cannot reach every GPU"
        worst = max(worst, max(dist.values()))
    return worst - 1


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_switch_hops_is_zero_on_every_step_and_matches_the_drawn_mesh():
    """The hero counter exists to be zero, and it is not asserted in a
    vacuum: the anatomy's own link graph has diameter one, so the number of
    switches between the two most distant GPUs really is zero."""
    assert _switches_on_worst_path() == 0
    for s in simulate():
        assert s.switch_hops == 0, f"step {s.step}: switch_hops={s.switch_hops}"


def test_the_mesh_is_all_or_nothing():
    """linksTrained is 0 before the mesh phase and exactly 28 (the number of
    links the anatomy draws) from then on; a partial mesh never appears."""
    trace = simulate()
    mesh_at = _first(trace, "mesh")
    n_links = len(ANATOMY.links)
    assert n_links == 28
    for i, s in enumerate(trace):
        assert s.links_trained == (0 if i < mesh_at else n_links), (
            f"step {s.step} ({s.phase}): links_trained={s.links_trained}"
        )
    gpu_regions = {r.id for r in ANATOMY.regions if r.kind == "gpu"}
    assert gpu_regions <= set(trace[mesh_at].active_regions)


def test_a_pair_gets_one_link_and_a_gpu_gets_seven():
    """The honest trade, as numbers: once the mesh is up, one pair's
    bandwidth is one 153.6 GB/s link and a GPU's total is seven of them, so
    a pair talking alone gets a seventh of what a switch would give it."""
    for s in simulate():
        if s.links_trained == 0:
            assert s.pair_gbps == 0 and s.gpu_fabric_gbps == 0, s.step
            continue
        assert s.pair_gbps == 153.6
        assert abs(s.gpu_fabric_gbps - 7 * s.pair_gbps) < 1e-6
        assert s.pair_gbps < s.gpu_fabric_gbps


def test_hbm_comes_online_at_gpuinit_as_eight_times_288():
    trace = simulate()
    gi = _first(trace, "gpuinit")
    for i, s in enumerate(trace):
        assert s.hbm_gb_online == (0 if i < gi else 8 * 288), s.step
    assert trace[-1].hbm_gb_online == 2304


def test_liquid_flows_before_any_silicon_draws_power():
    """Liquid before silicon, as in the XE9712 twin: the coolant phase
    precedes the first watt, and every step with power has flow."""
    trace = simulate()
    first_watt = next(i for i, s in enumerate(trace) if s.power_watts > 0)
    assert _first(trace, "coolant") < first_watt
    for s in trace:
        if s.power_watts > 0:
            assert s.coolant_lpm > 0, f"step {s.step}: power without flow"
    assert trace[_first(trace, "coolant")].power_watts == 0


def test_power_watts_monotonic_with_the_jump_at_gpuinit():
    trace = simulate()
    watts = [s.power_watts for s in trace]
    assert watts[0] == 0
    assert watts == sorted(watts), "power draw regressed during bring-up"
    assert watts[-1] == max(watts) and watts[-1] >= 8 * 1400, "ends above the GPUs' 11.2 kW"
    jumps = {b.phase: b.power_watts - a.power_watts for a, b in zip(trace, trace[1:])}
    assert max(jumps, key=lambda p: jumps[p]) == "gpuinit"


def test_the_host_boots_before_any_gpu():
    trace = simulate()
    assert _first(trace, "post") < _first(trace, "gpuinit")


def test_gpu_init_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "gpuinit")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_gpus_light_in_lockstep():
    for state in simulate():
        active = set(state.active_regions)
        for rid in active:
            base, _, suffix = rid.rpartition("-")
            if suffix in GPUS:
                for g in GPUS:
                    assert f"{base}-{g}" in active, (
                        f"step {state.step}: {rid} lit without {base}-{g}"
                    )


def test_one_nic_per_gpu_joins_the_fabric_after_the_mesh():
    trace = simulate()
    mesh_at = _first(trace, "mesh")
    fabric_at = _first(trace, "fabric")
    assert mesh_at < fabric_at
    for i, s in enumerate(trace):
        assert s.nics_up == (0 if i < fabric_at else 8), s.step
    nic_regions = {r.id for r in ANATOMY.regions if r.kind == "network"}
    assert nic_regions <= set(trace[fabric_at].active_regions)
    assert trace[-1].links_trained == 28 and trace[-1].nics_up == 8


def test_the_mesh_never_grows_past_the_node():
    """Joining the cluster adds NICs, not links: linksTrained is 28 at the
    end, as at the mesh step."""
    trace = simulate()
    assert max(s.links_trained for s in trace) == 28


def test_coolant_and_fans_run_whenever_gpus_draw_power():
    """Cold plates take the GPU heat; residual fans take the rest. From the
    first GPU step to the end, both are active."""
    trace = simulate()
    need = {
        r.id for r in ANATOMY.regions if r.kind in {"coolant", "airflow"}
    }
    for s in trace[_first(trace, "gpuinit"):]:
        assert need <= set(s.active_regions), f"step {s.step}"
