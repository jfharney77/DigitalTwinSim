"""The uncontained-memory-error scenario: the fault MIG cannot contain.

What stays here is what must hold because the error happened, and that
adding the scenario left the happy path exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY, MEMORY_SLICES, SM_SLICES
from app.engine import ACTOR, IDLE_W, SIZES, simulate
from app.leveling import leveled
from app.main import app as api
from app.scenarios import (
    DEFAULT_SCENARIO_ID,
    PHASE_ORDER,
    POWER_SCENARIO_ID,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_uncontained_error,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate_uncontained_error()
BY_PHASE = {s.phase: s for s in TRACE}

# sha256 of the happy-path trace at each reading level, taken before the
# scenario was added (2026-12-04). Nothing about the failure may move these.
HAPPY_DIGESTS = {
    1: "5631d0cbbec4c318618c595845945ccf98f77ad0de84749ab11ee92520e8bd75",
    2: "60f74c07a170ca0825f355387f1b06544bc5be730097e526a4e78764f46146de",
    3: "d56abbb6feeab60506c1c0ae408e25b131d9e3b4d40ecb4fcd475ebc1a14028c",
    4: "991e2ca7e3875c4628aab466708df918783297c99f3ddb49f5acd32afe803346",
    5: "8af926a64ad0245a45848b9d5ffc28f93ba80f259aed1fe2b1eba0895aac5983",
}


def _digest(trace, level: int) -> str:
    body = json.dumps(
        [leveled(s, level).model_dump(by_alias=True) for s in trace],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(body.encode()).hexdigest()


def _stopped(s) -> int:
    """Tenants delivering less than they ask for and less than their own
    instance would give them: the engine's "disturbed", with the faulting
    tenant counted too."""
    return sum(
        1
        for i in range(4)
        if s.delivered_units[i] < min(s.demand_units[i], SIZES[i])
    )


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, digest in HAPPY_DIGESTS.items():
        assert _digest(simulate(), level) == digest, f"level {level}"


def test_the_happy_path_never_uses_the_reset_phase():
    for s in simulate():
        assert "reset" not in s.instance_phases


def test_the_default_request_is_the_happy_path():
    client = TestClient(api)
    plain = client.get("/api/slice").json()
    named = client.get(f"/api/slice?scenario={DEFAULT_SCENARIO_ID}").json()
    assert plain == named
    assert [s["phase"] for s in plain["trace"]] == [s.phase for s in simulate()]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_uncontained_error)
    assert [s.phase for s in TRACE] == PHASE_ORDER


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module, also_ban=("random",))


def test_it_starts_where_the_happy_path_runs_four_tenants():
    running = next(s for s in simulate() if s.phase == "running")
    start = TRACE[0]
    assert start.demand_units == running.demand_units
    assert start.delivered_units == running.delivered_units
    assert start.instance_phases == running.instance_phases
    assert start.gpu_watts == running.gpu_watts


# --- what must hold because the error was not contained ----------------------


def test_the_whole_gpu_resets_and_all_four_tenants_are_counted():
    """The scenario's invariant."""
    reset = BY_PHASE["reset"]
    assert reset.instance_phases == ["reset"] * 4
    assert all(d > 0 for d in reset.demand_units), "every tenant has work waiting"
    assert reset.delivered_units == [0, 0, 0, 0]
    assert reset.delivered_total == 0
    assert _stopped(reset) == 4
    assert reset.neighbours_disturbed == 3
    assert reset.gpu_watts == IDLE_W


def test_isolation_has_an_edge_time_slicing_reads_the_same():
    reset = BY_PHASE["reset"]
    assert reset.cf_delivered_units == [0, 0, 0, 0]
    assert reset.cf_neighbours_disturbed == reset.neighbours_disturbed == 3


def test_before_the_reset_only_the_faulting_instance_is_down():
    """What MIG still buys: the neighbours finish their work, where the
    unpartitioned GPU is rebooted at once."""
    s = BY_PHASE["uncontained"]
    assert s.instance_phases[ACTOR - 1] == "faulted"
    assert s.delivered_units[ACTOR - 1] == 0
    assert s.neighbours_disturbed == 0
    for i in range(4):
        if i != ACTOR - 1:
            assert s.delivered_units[i] == TRACE[0].delivered_units[i]
    assert s.cf_neighbours_disturbed == 3
    assert s.cf_delivered_total == 0


def test_the_slice_ledger_never_moves():
    """The partition is not what failed."""
    for s in TRACE:
        assert s.memory_slices_allocated == MEMORY_SLICES and s.memory_slices_free == 0
        assert s.sm_slices_allocated == SM_SLICES and s.sm_slices_free == 0
        assert s.instance_memory_gb == TRACE[0].instance_memory_gb


def test_no_instance_ever_delivers_more_than_its_own_size():
    for s in TRACE:
        for i in range(4):
            assert s.delivered_units[i] <= SIZES[i]
        assert s.delivered_total == sum(s.delivered_units)


def test_everything_comes_back():
    first, last = TRACE[0], TRACE[-1]
    assert last.delivered_units == first.delivered_units
    assert last.neighbours_disturbed == 0 and _stopped(last) == 0


def test_the_reset_is_the_unique_longest_stage():
    costs = [s.cycle_cost for s in TRACE]
    assert costs.index(max(costs)) == PHASE_ORDER.index("reset")
    assert costs.count(max(costs)) == 1


# --- the API -----------------------------------------------------------------


def test_the_scenario_is_listed_and_served():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [
        DEFAULT_SCENARIO_ID, SCENARIO_ID, POWER_SCENARIO_ID,
    ]
    assert listed == [s.model_dump(by_alias=True) for s in SCENARIOS]
    body = client.get(f"/api/slice?scenario={SCENARIO_ID}").json()
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][2]["neighboursDisturbed"] == 3


def test_an_unknown_scenario_is_a_404():
    client = TestClient(api)
    assert client.get("/api/slice?scenario=no-such-thing").status_code == 404


def test_the_scenario_says_what_is_sourced_and_cites_only_read_sources():
    assert "twin's reading" in SCENARIO.basis
    assert "A100 only" in SCENARIO.basis
    known = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and {s.url for s in SCENARIO.sources} <= known
    assert "A100 only" in BY_PHASE["uncontained"].description


def test_the_prose_is_leveled_and_the_levels_differ():
    for s in TRACE:
        novice = leveled(s, 1).description
        expert = leveled(s, 5).description
        assert novice != s.description != expert
        assert len(novice) > len(expert), f"step {s.step}"
