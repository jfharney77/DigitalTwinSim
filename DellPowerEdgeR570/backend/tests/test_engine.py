"""Full-trace invariants for the R570 packing engine: assert over whole
simulate() traces, for every scenario the twin serves, no HTTP layer."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    RESOURCES,
    _Server,
    _snapshot,
    binding_resource,
    comparison,
    core_limit,
    dominant_share,
    expand,
    fits,
    outcome,
    packing_order,
    refusing,
    simulate,
)
from app.models import Fleet, Workload, WorkloadGroup
from app.presets import (
    ACCELERATOR_SLOTS,
    DEFAULT_SCENARIO,
    DEFAULT_SCENARIO_ID,
    PROCESSORS,
    SCENARIOS,
    scenario_id,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["fleet", "pack", "packed", "fault", "outcome"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ALL = sorted(SCENARIOS)
KIND = {r.id: r.kind for r in ANATOMY.regions}


def run(fleet: str, processor: str, power: str):
    s = SCENARIOS[scenario_id(fleet, processor, power)]
    return s, simulate(s)


def at(trace, phase):
    return next(s for s in trace if s.phase == phase)


# --- The shared trace rules ---------------------------------------------------


@pytest.mark.parametrize("sid", ALL)
def test_trace_invariants(sid):
    """Steps from zero, phases in order and all reached, only real regions
    lit, every step at least one cycle, and deterministic."""
    scenario = SCENARIOS[sid]
    assert_trace_invariants(simulate(scenario), PROFILE)
    assert_deterministic(lambda: simulate(scenario))


def test_the_default_trace_is_the_default_scenario():
    assert [s.model_dump() for s in simulate()] == [
        s.model_dump() for s in simulate(SCENARIOS[DEFAULT_SCENARIO_ID])
    ]
    assert DEFAULT_SCENARIO.processor.id == "e-core-144"
    assert DEFAULT_SCENARIO.power.id == "single-800"


def test_engine_and_presets_are_pure():
    import app.engine as engine_module
    import app.presets as presets_module

    assert_engine_is_pure(engine_module)
    assert_engine_is_pure(presets_module)


# --- The spec's invariants ----------------------------------------------------


@pytest.mark.parametrize("sid", ALL)
def test_no_server_ever_exceeds_a_limit(sid):
    """Per server: used <= limit on every resource on every step."""
    for state in simulate(SCENARIOS[sid]):
        assert state.servers_over_limit == 0, state.step
        for s in state.servers:
            assert 0 <= s.used_cores <= s.core_limit, (state.step, s.index)
            assert 0 <= s.used_memory_gb <= s.memory_limit_gb, (state.step, s.index)
            assert 0 <= s.used_accelerators <= s.accelerator_limit, (state.step, s.index)
            assert 0 <= s.used_watts <= s.watt_limit, (state.step, s.index)


def test_the_over_limit_counter_would_catch_an_overfilled_server():
    """The hero counter is computed from the servers, not typed in: hand the
    snapshot a server holding more memory than the ceiling and it counts."""
    server = _Server(1, "first", DEFAULT_SCENARIO)
    server.memory = DEFAULT_SCENARIO.processor.memory_ceiling_gb + 1
    state = _snapshot(
        step=0, phase="pack", label="x", description="x", scenario=DEFAULT_SCENARIO,
        servers=[server], remaining=[], placed=1, unplaceable=0, total=1, cycle_cost=1,
    )
    assert state.servers_over_limit == 1


@pytest.mark.parametrize("sid", ALL)
def test_what_was_placed_is_what_the_servers_hold(sid):
    """Sum of placed workloads' resources equals the sum over servers, on
    every step, for all four resources."""
    scenario = SCENARIOS[sid]
    placed: list[Workload] = []
    for state in simulate(scenario):
        if state.workload is not None and state.target_server is not None:
            placed.append(state.workload)
        servers = state.servers
        assert sum(w.vcpus for w in placed) == sum(s.used_cores for s in servers) == state.used_cores
        assert sum(w.memory_gb for w in placed) == sum(s.used_memory_gb for s in servers) == state.used_memory_gb
        assert sum(w.accelerators for w in placed) == sum(s.used_accelerators for s in servers) == state.used_accelerators
        assert sum(w.watts for w in placed) == sum(s.used_watts - scenario.base_watts for s in servers)
        assert len(placed) == sum(s.workloads for s in servers) == state.workloads_placed
        assert (
            state.workloads_placed + state.workloads_unplaceable + state.workloads_remaining
            == state.workloads_total
        )


@pytest.mark.parametrize("sid", ALL)
def test_server_count_never_falls_and_every_server_says_what_opened_it(sid):
    trace = simulate(SCENARIOS[sid])
    assert trace[0].server_count == 0 and trace[0].servers == []
    for before, after in zip(trace, trace[1:]):
        grew = after.server_count - before.server_count
        assert grew in (0, 1), after.step
        assert (after.opened_by is not None) == (grew == 1), after.step
        if grew:
            assert after.servers[-1].opened_by == after.opened_by
            if after.opened_by == "spare":
                # The N+1 spare is added when packing is done, and stays empty.
                assert after.phase == "packed" and after.servers[-1].workloads == 0
            else:
                assert after.target_server == after.server_count
    final = trace[-1]
    assert [s.index for s in final.servers] == list(range(1, final.server_count + 1))
    assert final.servers[0].opened_by == "first"
    for s in final.servers[1:]:
        assert s.opened_by in RESOURCES or (s.opened_by == "spare" and sid.endswith("--spare")), s.index
    assert (
        final.opened_first + final.opened_by_cores + final.opened_by_memory
        + final.opened_by_accelerators + final.opened_by_power
        + (final.opened_as_spare or 0)
    ) == final.server_count


@pytest.mark.parametrize("sid", ALL)
def test_the_named_resource_really_refused_the_workload(sid):
    """When a server is opened by X, the workload did not fit in X on the
    server opened before it, and it fitted on no open server at all."""
    scenario = SCENARIOS[sid]
    trace = simulate(scenario)
    for before, after in zip(trace, trace[1:]):
        w = after.workload
        if w is None or after.target_server is None:
            continue
        frees = [
            {
                "cores": s.core_limit - s.used_cores,
                "memory": s.memory_limit_gb - s.used_memory_gb,
                "accelerators": s.accelerator_limit - s.used_accelerators,
                "power": s.watt_limit - s.used_watts,
            }
            for s in before.servers
        ]
        if after.opened_by in RESOURCES:
            assert all(not fits(w, f) for f in frees), after.step
            assert after.opened_by in refusing(w, frees[-1]), after.step
        elif after.opened_by is None:
            # First fit: the target is the earliest server with room.
            first = next(i for i, f in enumerate(frees, start=1) if fits(w, f))
            assert after.target_server == first, after.step


@pytest.mark.parametrize("sid", ALL)
def test_workloads_are_placed_largest_dominant_share_first(sid):
    scenario = SCENARIOS[sid]
    trace = simulate(scenario)
    handled = [s.workload for s in trace if s.phase == "pack"]
    assert sorted(w.name for w in handled) == sorted(w.name for w in expand(scenario))
    shares = [dominant_share(w, scenario) for w in handled]
    assert shares == sorted(shares, reverse=True)
    assert [w.name for w in handled] == [w.name for w in packing_order(scenario)]


@pytest.mark.parametrize("sid", ALL)
def test_both_ledgers_close_on_every_step(sid):
    """Bought = used + stranded + open, for cores and for memory, and
    bought is the server count times the per-server limit."""
    scenario = SCENARIOS[sid]
    for s in simulate(scenario):
        assert s.used_cores + s.stranded_cores + s.open_cores == s.bought_cores, s.step
        assert (
            s.used_memory_gb + s.stranded_memory_gb + s.open_memory_gb == s.bought_memory_gb
        ), s.step
        assert s.bought_cores == s.server_count * core_limit(scenario)
        assert s.bought_memory_gb == s.server_count * scenario.processor.memory_ceiling_gb
        assert s.bought_accelerator_slots == s.server_count * ACCELERATOR_SLOTS


@pytest.mark.parametrize("sid", ALL)
def test_stranded_means_nothing_waiting_could_use_it(sid):
    """Recomputed independently of the engine's own flag: a server's free
    capacity is stranded exactly when no workload still waiting fits on it."""
    scenario = SCENARIOS[sid]
    order = packing_order(scenario)
    trace = simulate(scenario)
    for state in trace:
        waiting = order[state.workloads_placed + state.workloads_unplaceable:]
        assert len(waiting) == state.workloads_remaining
        cores = memory = 0
        for s in state.servers:
            room = any(
                w.vcpus <= s.core_limit - s.used_cores
                and w.memory_gb <= s.memory_limit_gb - s.used_memory_gb
                and w.accelerators <= s.accelerator_limit - s.used_accelerators
                and w.watts <= s.watt_limit - s.used_watts
                for w in waiting
            )
            assert s.closed == (not room), (state.step, s.index)
            if not room:
                cores += s.core_limit - s.used_cores
                memory += s.memory_limit_gb - s.used_memory_gb
        assert (state.stranded_cores, state.stranded_memory_gb) == (cores, memory), state.step
    packed = at(trace, "packed")
    assert packed.open_cores == 0 and packed.open_memory_gb == 0
    assert packed.stranded_cores == packed.bought_cores - packed.used_cores


# --- The memory ceiling, and the lesson ----------------------------------------


def test_the_memory_ceiling_follows_the_core_type():
    """1 TB with an E-core processor, 4 TB with a P-core processor, whatever
    the core count (tests/test_sources.py pins both to sources.json)."""
    for p in PROCESSORS.values():
        want = 1024 if p.core_type == "e-core" else 4096
        assert p.memory_ceiling_gb == want, p.id
        assert p.memory_ceiling_gb == 16 * p.largest_dimm_gb, p.id
    for sid in ALL:
        s = SCENARIOS[sid]
        for state in simulate(s)[1:3]:
            for server in state.servers:
                assert server.memory_limit_gb == s.processor.memory_ceiling_gb


def test_the_memory_heavy_fleet_binds_on_memory_with_e_cores_and_on_cores_with_p_cores():
    """The lesson. Same fleet, same supply: the E-core build opens every
    later server by memory, the P-core build by cores, and the counts differ."""
    _, e = run("memory-heavy", "e-core-144", "single-800")
    _, p = run("memory-heavy", "p-core-86", "single-800")
    e_final, p_final = at(e, "packed"), at(p, "packed")
    assert {s.opened_by for s in e_final.servers[1:]} == {"memory"}
    assert {s.opened_by for s in p_final.servers[1:]} == {"cores"}
    assert (e_final.server_count, p_final.server_count) == (4, 3)
    # What each leaves behind is the other resource.
    assert e_final.stranded_cores == 336 and e_final.bought_cores == 576
    assert p_final.stranded_memory_gb == 8448 and p_final.stranded_cores == 18


def test_the_core_heavy_fleet_binds_on_cores_on_both_and_the_winner_flips():
    """A core-heavy fleet cannot bind on memory on the P-core part (see the
    README: a server that fills 4 TB before 86 cores would fill 1 TB before
    144). What flips is which processor needs fewer servers."""
    _, e = run("core-heavy", "e-core-144", "single-800")
    _, p = run("core-heavy", "p-core-86", "single-800")
    e_final, p_final = at(e, "packed"), at(p, "packed")
    assert {s.opened_by for s in e_final.servers[1:]} == {"cores"}
    assert {s.opened_by for s in p_final.servers[1:]} == {"cores"}
    assert (e_final.server_count, p_final.server_count) == (2, 4)
    assert e_final.stranded_cores == 0
    # Memory-heavy: P-cores need fewer servers. Core-heavy: E-cores do.
    memory = {o.processor_id: o.server_count for o in comparison(SCENARIOS[scenario_id("memory-heavy", "e-core-144", "single-800")])}
    cores = {o.processor_id: o.server_count for o in comparison(SCENARIOS[scenario_id("core-heavy", "e-core-144", "single-800")])}
    assert memory["p-core-86"] < memory["e-core-144"]
    assert cores["e-core-144"] < cores["p-core-86"]


def test_more_e_cores_buy_nothing_when_memory_binds():
    """The mid SKUs: 96 E-cores and 144 E-cores need the same servers for the
    memory-heavy fleet, and the extra cores are all stranded."""
    big = outcome(SCENARIOS[scenario_id("memory-heavy", "e-core-144", "single-800")])
    mid = outcome(SCENARIOS[scenario_id("memory-heavy", "e-core-96", "single-800")])
    assert big.server_count == mid.server_count == 4
    assert big.binding == mid.binding == "memory"
    assert big.stranded_cores - mid.stranded_cores == 4 * (144 - 96)
    small = outcome(SCENARIOS[scenario_id("memory-heavy", "p-core-64", "single-800")])
    assert small.binding == "cores" and small.server_count == 4


def test_the_comparison_is_the_same_fleet_on_every_processor():
    rows = comparison(DEFAULT_SCENARIO)
    assert [r.processor_id for r in rows] == list(PROCESSORS)
    for r in rows:
        direct = outcome(SCENARIOS[scenario_id("memory-heavy", r.processor_id, "single-800")])
        assert r == direct


# --- Accelerators and power -----------------------------------------------------


def test_the_default_supply_cannot_feed_three_accelerators():
    """Dell's numbers: three 350 W cards are more than an 800 W supply. In
    the trace that makes power the binding resource, one card per server."""
    assert 3 * 350 > 800
    scenario, trace = run("inference", "p-core-86", "single-800")
    final = at(trace, "packed")
    assert final.server_count == 6
    assert {s.opened_by for s in final.servers[1:]} == {"power"}
    assert all(s.used_accelerators == 1 for s in final.servers)
    # One card and an otherwise empty server: the figure the use case quotes.
    assert trace[1].servers[0].used_watts == scenario.base_watts + 380 == 530
    assert 530 + 380 > scenario.power.rated_watts


def test_with_1500_watts_the_three_positions_bind_instead():
    _, trace = run("inference", "p-core-86", "redundant-1500")
    final = at(trace, "packed")
    assert final.server_count == 2
    assert {s.opened_by for s in final.servers[1:]} == {"accelerators"}
    assert [s.used_accelerators for s in final.servers] == [3, 3]
    assert max(s.used_watts for s in final.servers) <= 1500


def test_binding_resource_picks_the_largest_shortfall_then_the_fixed_order():
    limits = {"cores": 100, "memory": 1000, "accelerators": 3, "power": 1500}
    w = Workload(name="w", kind="w", vcpus=10, memory_gb=100, accelerators=1, watts=380)
    # Only power refuses.
    free = {"cores": 50, "memory": 500, "accelerators": 2, "power": 100}
    assert refusing(w, free) == ["power"]
    assert binding_resource(w, free, limits) == "power"
    # Accelerators (1/3 short) beat power (170/1500 short).
    free = {"cores": 50, "memory": 500, "accelerators": 0, "power": 210}
    assert binding_resource(w, free, limits) == "accelerators"
    # Equal shortfalls (10% each): the fixed order names cores before memory.
    free = {"cores": 0, "memory": 0, "accelerators": 3, "power": 1000}
    assert binding_resource(w, free, limits) == "cores"
    with pytest.raises(AssertionError):
        binding_resource(w, limits, limits)


# --- The power fault ------------------------------------------------------------


@pytest.mark.parametrize("sid", ALL)
def test_losing_feed_a_darkens_a_single_supply_fleet_and_no_other(sid):
    scenario = SCENARIOS[sid]
    trace = simulate(scenario)
    packed, fault, last = at(trace, "packed"), at(trace, "fault"), trace[-1]
    for s in trace:
        if s.phase in ("fleet", "pack", "packed"):
            assert s.servers_dark == 0 and s.workloads_offline == 0, s.step
            assert all(x.powered and x.psus_live == scenario.power.supplies for x in s.servers)
    for s in (fault, last):
        if scenario.power.redundant:
            assert s.servers_dark == 0 and s.workloads_offline == 0
            assert all(x.powered and x.psus_live == 1 for x in s.servers)
            assert s.fleet_watts == packed.fleet_watts
            # The surviving supply carries each server inside its rating.
            assert all(x.used_watts <= scenario.power.rated_watts for x in s.servers)
        else:
            assert s.servers_dark == s.server_count > 0
            assert s.workloads_offline == s.workloads_placed == s.workloads_total
            assert all(not x.powered and x.psus_live == 0 for x in s.servers)
            assert s.fleet_watts == 0 and s.active_regions == []
    # The fault changes power, not the placement.
    for s in (fault, last):
        assert (s.used_cores, s.used_memory_gb, s.server_count) == (
            packed.used_cores, packed.used_memory_gb, packed.server_count
        )


@pytest.mark.parametrize("fleet", ["memory-heavy", "core-heavy", "inference"])
def test_one_plus_zero_and_one_plus_one_pack_identically(fleet):
    """The budget is one supply's rating either way; only the fault differs."""
    _, single = run(fleet, "e-core-144", "single-800")
    _, pair = run(fleet, "e-core-144", "redundant-800")
    strip = {"servers", "active_regions"}
    for a, b in zip(single, pair):
        if a.phase in ("fault", "outcome"):
            break
        assert a.model_dump(exclude=strip) == b.model_dump(exclude=strip), a.step
        for x, y in zip(a.servers, b.servers):
            assert x.model_dump(exclude={"psus_fitted", "psus_live"}) == y.model_dump(
                exclude={"psus_fitted", "psus_live"}
            )
    assert single[-1].workloads_offline == 22 or fleet != "memory-heavy"
    assert pair[-1].workloads_offline == 0


# --- What is lit ---------------------------------------------------------------


@pytest.mark.parametrize("sid", ALL)
def test_lit_regions_are_the_target_servers_resources(sid):
    scenario = SCENARIOS[sid]
    for s in simulate(scenario):
        lit = set(s.active_regions)
        if not scenario.power.redundant:
            assert "psu-2" not in lit, f"step {s.step}: the blank bay is lit"
        if s.phase == "pack" and s.target_server is not None:
            target = s.servers[s.target_server - 1]
            accels = {r for r in lit if KIND[r] == "accelerator"}
            assert len(accels) == target.used_accelerators, s.step
            assert {"cpu", "dimm-a", "dimm-b", "psu-1"} <= lit, s.step
        if s.phase in ("fault", "outcome"):
            assert "psu-1" not in lit, s.step
            if scenario.power.redundant:
                assert "psu-2" in lit and "cpu" in lit, s.step


def test_the_fault_is_the_step_the_ui_dwells_on():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "fault"
    assert [s for s in trace if s.cycle_cost == longest.cycle_cost] == [longest]
    for s in trace:
        if s.phase == "pack":
            assert s.cycle_cost == (3 if s.opened_by else 1), s.step


def test_the_signature_step_of_the_default_trace():
    """Server 1 holds four databases: 64 of 144 cores and all 1,024 GB. The
    fifth opens server 2 by memory, stranding 80 cores."""
    trace = simulate()
    full, opens = trace[4], trace[5]
    assert (full.servers[0].used_cores, full.servers[0].used_memory_gb) == (64, 1024)
    assert full.servers[0].workloads == 4 and full.server_count == 1
    assert opens.label == "db-05 opens server 2: memory ran out first"
    assert opens.opened_by == "memory" and opens.server_count == 2
    assert opens.stranded_cores == 80 and opens.servers[0].closed


# --- Inputs outside the presets ---------------------------------------------------


def _custom(groups, **update):
    fleet = Fleet(id="custom", name="custom", summary="custom", groups=groups)
    return DEFAULT_SCENARIO.model_copy(update={"id": "custom", "fleet": fleet, **update})


def test_a_workload_no_server_can_hold_is_counted_and_opens_nothing():
    """2 TB does not fit under the 1 TB E-core ceiling, however many servers."""
    scenario = _custom([
        WorkloadGroup(kind="big", label="big", count=2, vcpus=8, memory_gb=2048, accelerators=0, watts=50),
        WorkloadGroup(kind="ok", label="ok", count=3, vcpus=8, memory_gb=64, accelerators=0, watts=50),
    ])
    trace = simulate(scenario)
    assert_trace_invariants(trace, PROFILE)
    final = at(trace, "packed")
    assert final.workloads_unplaceable == 2 and final.workloads_placed == 3
    assert final.server_count == 1
    refused = [s for s in trace if s.phase == "pack" and s.target_server is None]
    assert [s.label for s in refused] == ["big-01 fits no R570 of this build", "big-02 fits no R570 of this build"]
    assert all(s.opened_by is None and s.active_regions == [] for s in refused)
    # The same fleet on the P-core part places all five.
    p = simulate(scenario.model_copy(update={"processor": PROCESSORS["p-core-86"]}))
    assert at(p, "packed").workloads_unplaceable == 0


def test_overcommit_scales_the_core_limit_and_is_one_for_one_by_default():
    assert DEFAULT_SCENARIO.overcommit_percent == 100
    base = SCENARIOS[scenario_id("core-heavy", "p-core-86", "single-800")]
    assert core_limit(base) == 86
    doubled = base.model_copy(update={"overcommit_percent": 200})
    assert core_limit(doubled) == 172
    assert at(simulate(doubled), "packed").server_count < at(simulate(base), "packed").server_count


def test_an_empty_server_still_draws_its_base_watts():
    scenario, trace = run("memory-heavy", "e-core-144", "single-800")
    first = trace[1].servers[0]
    assert first.used_watts == scenario.base_watts + trace[1].workload.watts
    assert at(trace, "packed").fleet_watts == sum(s.used_watts for s in at(trace, "packed").servers)
