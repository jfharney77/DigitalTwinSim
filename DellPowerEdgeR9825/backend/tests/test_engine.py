"""Full-trace invariants for the R9825 consolidation engine: assert over the
whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import json
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import (
    CORES_PER_WORKLOAD,
    DENSE_OLD_CORES_EACH,
    NEW_CORES,
    NEW_RU,
    OLD_CORES_EACH,
    OLD_RU_EACH,
    OLD_SERVERS,
    PSU_MAX_W,
    WORKLOADS_PER_OLD,
    WORKLOADS_TOTAL,
    Plan,
    arithmetic,
    plans,
    retired,
    servers_that_fit,
    simulate,
    stranded,
)
from app.models import NEW_SERVER_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "legacy", "rack", "power", "post", "join", "pilot", "migrate", "soak",
    "retire", "reclaim", "consolidated",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}
OLD_IDS = {r.id for r in ANATOMY.regions if r.kind == "legacy"}
NEW_IDS = {r.id for r in ANATOMY.regions if r.kind in NEW_SERVER_KINDS}


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_there_is_one_plan_per_step():
    assert len(plans()) == len(simulate())
    for plan in plans():
        assert len(plan.on_old) == len(plan.powered) == OLD_SERVERS


# --- The workload ledger --------------------------------------------------


def test_the_workload_ledger_closes_on_every_step():
    """Old row + new server + stranded = 104, exactly, on every step."""
    for s in simulate():
        assert (
            s.workloads_on_old + s.workloads_on_new + s.workloads_stranded
            == s.workloads_total == WORKLOADS_TOTAL
        ), s.step


def test_no_workload_is_ever_stranded():
    """The hero counter exists to be zero, and it is computed from the
    per-server plan, not typed in."""
    for s, plan in zip(simulate(), plans()):
        assert s.workloads_stranded == stranded(plan), s.step
        assert s.workloads_stranded == 0, s.step


def test_the_counter_would_catch_a_server_switched_off_early():
    """Not a constant: power one loaded server down, or lose a workload in
    transit, and the counter shows it."""
    full = (WORKLOADS_PER_OLD,) * OLD_SERVERS
    early = Plan(full, (False, *([True] * (OLD_SERVERS - 1))), 0, 0, "online")
    assert stranded(early) == WORKLOADS_PER_OLD
    lost = Plan((0, *full[1:]), (True,) * OLD_SERVERS, 0, WORKLOADS_PER_OLD - 1, "online")
    assert stranded(lost) == 1
    duplicated = Plan(full, (True,) * OLD_SERVERS, 0, 1, "online")
    assert stranded(duplicated) == 1
    assert stranded(Plan(full, (True,) * OLD_SERVERS, 0, 0, "absent")) == 0


def test_no_old_server_is_powered_off_while_it_holds_a_workload():
    for i, plan in enumerate(plans()):
        for n, up in zip(plan.on_old, plan.powered):
            assert up or n == 0, f"step {i}: a loaded server is off"


def test_no_old_server_is_pulled_before_it_is_retired():
    for i, plan in enumerate(plans()):
        assert plan.pulled <= retired(plan), i


def test_workloads_only_ever_move_one_way():
    trace = simulate()
    on_new = [s.workloads_on_new for s in trace]
    on_old = [s.workloads_on_old for s in trace]
    assert on_new == sorted(on_new)
    assert on_old == sorted(on_old, reverse=True)
    assert on_new[0] == 0 and on_new[-1] == WORKLOADS_TOTAL
    assert on_old[0] == WORKLOADS_TOTAL and on_old[-1] == 0


def test_one_planned_restart_per_workload_moved():
    """Intel to AMD: nothing moves live, and nothing restarts twice."""
    trace = simulate()
    for s in trace:
        assert s.planned_restarts == s.workloads_on_new, s.step
    assert trace[-1].planned_restarts == WORKLOADS_TOTAL


# --- Retirement -----------------------------------------------------------


def test_retired_means_drained_and_off():
    full = (WORKLOADS_PER_OLD,) * OLD_SERVERS
    empty = (0,) * OLD_SERVERS
    on, off = (True,) * OLD_SERVERS, (False,) * OLD_SERVERS
    assert retired(Plan(empty, on, 0, 104, "online")) == 0   # drained, not off
    assert retired(Plan(full, off, 0, 0, "online")) == 0     # off, not drained
    assert retired(Plan(empty, off, 0, 104, "online")) == OLD_SERVERS


def test_thirteen_servers_are_retired_at_the_retire_step_and_not_before():
    trace = simulate()
    at = _first(trace, "retire")
    for i, (s, plan) in enumerate(zip(trace, plans())):
        assert s.old_servers_retired == retired(plan), s.step
        assert s.old_servers_retired == (0 if i < at else OLD_SERVERS), s.step
    assert trace[at].label == "Thirteen old servers powered off, none holding a workload"


def test_the_old_row_stays_powered_through_the_soak():
    """Drained is not retired: the row is the way back until the soak ends."""
    trace = simulate()
    soak = trace[_first(trace, "soak")]
    assert soak.workloads_on_old == 0
    assert soak.old_servers_powered == OLD_SERVERS
    assert soak.old_servers_retired == 0
    assert OLD_IDS <= set(soak.active_regions)


def test_a_pilot_precedes_the_bulk_move():
    trace = simulate()
    pilot = trace[_first(trace, "pilot")]
    assert pilot.workloads_on_new == WORKLOADS_PER_OLD
    assert _first(trace, "pilot") < _first(trace, "migrate")


# --- Capacity -------------------------------------------------------------


def test_the_row_fits_by_core_count_alone():
    """A new core is counted as one old core. 13 x 32 = 416 <= 512."""
    a = arithmetic()
    assert a.old_cores_total == OLD_SERVERS * OLD_CORES_EACH == 416
    assert a.new_cores == NEW_CORES == 512
    assert a.old_cores_total <= a.new_cores
    assert a.core_headroom == 96
    assert a.fit_by_cores_this_build == servers_that_fit(512, 32) == 16
    assert a.fit_by_cores_this_build >= OLD_SERVERS


def test_a_dense_old_row_does_not_fit_by_core_count():
    """The honest edge of Dell's 13: against two 28-core processors per old
    server, only nine fit by counting."""
    a = arithmetic()
    assert DENSE_OLD_CORES_EACH == 56
    assert a.fit_by_cores_dense_build == servers_that_fit(512, 56) == 9
    assert a.fit_by_cores_dense_build < OLD_SERVERS


def test_an_old_server_is_exactly_full():
    assert WORKLOADS_PER_OLD * CORES_PER_WORKLOAD == OLD_CORES_EACH


def test_committed_cores_never_exceed_cores_online():
    trace = simulate()
    for s in trace:
        assert s.cores_committed_new == s.workloads_on_new * CORES_PER_WORKLOAD
        assert s.cores_committed_new <= s.cores_online_new, s.step
    assert trace[-1].cores_committed_new == 416
    assert trace[-1].cores_online_new == 512


def test_no_workload_lands_before_the_cores_are_online():
    trace = simulate()
    online = next(i for i, s in enumerate(trace) if s.cores_online_new > 0)
    first_moved = next(i for i, s in enumerate(trace) if s.workloads_on_new > 0)
    assert trace[online].phase == "post"
    assert online < _first(trace, "join") < first_moved


# --- Power and space ------------------------------------------------------


def test_the_power_ledger_closes_on_every_step():
    for s in simulate():
        assert s.old_watts + s.new_watts == s.total_watts, s.step


def test_power_rises_before_it_falls():
    """The overlap is the honest cost: the peak is above the starting draw
    and falls inside the project, and only retirement gets below the start."""
    trace = simulate()
    start = trace[0].total_watts
    top = max(s.total_watts for s in trace)
    assert top > start
    # The whole old row loaded plus the new server idling: from POST until
    # the first workload leaves an old server.
    assert {s.phase for s in trace if s.total_watts == top} == {"post", "join"}
    retire = _first(trace, "retire")
    for s in trace[1:retire]:
        assert s.total_watts > 0.95 * start, s.step
    for s in trace[retire:]:
        assert s.total_watts < 0.5 * start, s.step


def test_the_loaded_server_fits_one_supply():
    for s in simulate():
        assert s.new_watts <= PSU_MAX_W, s.step


def test_rack_space_rises_before_it_falls():
    trace = simulate()
    ru = [s.rack_units_occupied for s in trace]
    old = OLD_SERVERS * OLD_RU_EACH
    assert ru[0] == old == 26
    assert max(ru) == old + NEW_RU == 29
    assert ru[-1] == NEW_RU == 3
    assert arithmetic().rack_units_freed == old - NEW_RU == 23
    # Space comes back only at reclaim: powering off frees nothing.
    reclaim = _first(trace, "reclaim")
    assert all(u == 29 for u in ru[1:reclaim])
    assert all(u == 3 for u in ru[reclaim:])


# --- Dwell and lighting ---------------------------------------------------


def test_the_bulk_move_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "migrate"
    assert "dc-network" in longest[0].active_regions
    # It is also the longest in illustrative hours.
    spans = {b.step: b.elapsed_hours - a.elapsed_hours for a, b in zip(trace, trace[1:])}
    assert max(spans, key=lambda k: spans[k]) == longest[0].step


def test_old_servers_are_lit_exactly_while_powered():
    for s in simulate():
        lit = OLD_IDS & set(s.active_regions)
        assert len(lit) == s.old_servers_powered, s.step
        assert not lit or lit == OLD_IDS, s.step


def test_the_new_server_is_lit_only_once_it_has_power():
    trace = simulate()
    for s in trace:
        lit = NEW_IDS & set(s.active_regions)
        if s.new_watts == 0:
            assert not lit, s.step
        if s.cores_online_new:
            assert lit == NEW_IDS, s.step
    standby = trace[_first(trace, "power")]
    assert {KIND[r] for r in NEW_IDS & set(standby.active_regions)} == {
        "power", "management",
    }


def test_the_network_is_lit_exactly_while_the_two_sides_are_joined():
    for s in simulate():
        joined = s.phase in {"join", "pilot", "migrate", "soak"}
        assert ("dc-network" in s.active_regions) == joined, s.step


def test_the_footprint_is_lit_from_racking_on():
    for s in simulate():
        assert ("new-3u" in s.active_regions) == (s.phase != "legacy"), s.step


def test_the_final_step_is_the_new_server_alone():
    last = simulate()[-1]
    assert last.phase == "consolidated"
    assert set(last.active_regions) == NEW_IDS | {"new-3u"}
    assert last.workloads_on_new == WORKLOADS_TOTAL
    assert last.old_servers_retired == OLD_SERVERS
    assert last.rack_units_occupied == NEW_RU


def test_the_per_server_fields_add_up_to_the_totals():
    """DCI-191: the map draws these, so they must be the ledger itself."""
    trace = simulate()
    for state in trace:
        assert len(state.old_per_server) == len(state.old_powered_per_server) == OLD_SERVERS
        assert sum(state.old_per_server) == state.workloads_on_old
        assert sum(state.old_powered_per_server) == state.old_servers_powered
    by_step = {s.step: s for s in trace}
    assert by_step[5].old_per_server == [0] + [8] * 12
    assert all(s.old_per_server == [0] * OLD_SERVERS for s in trace if s.step >= 6)
    assert all(all(s.old_powered_per_server) for s in trace if s.step <= 7)
    assert not any(any(s.old_powered_per_server) for s in trace if s.step >= 8)


def test_the_map_fixture_is_the_engines_trace():
    """``frontend/test/nodeGlyphs.test.ts`` runs on this saved trace."""
    keys = {
        "phase", "workloadsOnOld", "workloadsOnNew", "oldPerServer",
        "oldPoweredPerServer", "coresOnlineNew", "coresCommittedNew",
        "oldWatts", "rackUnitsOccupied",
    }
    path = Path(__file__).resolve().parents[2] / "frontend/test/fixtures/trace.json"
    saved = json.loads(path.read_text())
    assert saved == [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k in keys}
        for s in simulate()
    ]
