"""The memory-fault-on-module scenario: one fault absorbed, one not.

What stays here is what must hold because the fault happened, and that
adding the scenario left the happy path exactly as it was.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import (
    BUDGET_WATTS,
    CF_NODE_WATTS,
    CF_NODES,
    CORES,
    DIMM_SWAP_MINUTES,
    MEMORY_GB,
    MODULE_SWAP_MINUTES,
    NODE_WATTS,
    NODES,
    simulate,
)
from app.leveling import leveled
from app.main import app as api
from app.scenarios import (
    DEFAULT_SCENARIO_ID,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_memory_fault,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate_memory_fault()
BY_PHASE = {s.phase: s for s in TRACE}

# sha256 of the happy-path trace at each reading level. First taken before
# the scenario was added (2026-12-04); retaken on 2026-12-05 when DCI-020's
# relabel added the what-if caveat to step 0's description. Only that prose
# moved: NUMBERS_DIGEST below, which leaves descriptions out, equals the
# value computed from the engine committed at HEAD before the relabel.
HAPPY_DIGESTS = {
    1: "2854f206da8f0ee9497d383f0ce023602ca4a8dafcec5694119c429665eee8fc",
    2: "b918eb62ea29e42d2d8f4b1f96daf916b08c8552575e3df81765a4e6f47f9a78",
    3: "93b7dd4a987a5d7230c3b63234b0d81bbf6ae98f3b4291d4a8aae580ad1ec763",
    4: "81e8abbda44221d7f24c90e15dc179b38880c569abf972471675eefcb9bd5d61",
    5: "a2f186c84c0115f2240d83d38c5d4378c8b7b2524c817eda181f73121ea36886",
}
NUMBERS_DIGEST = "520ca426c527170bc9fe193e49f491995d77231f8559805cd7c2dd7f3c6047bb"


def _digest(trace, level: int) -> str:
    body = json.dumps(
        [leveled(s, level).model_dump(by_alias=True) for s in trace],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(body.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, digest in HAPPY_DIGESTS.items():
        assert _digest(simulate(), level) == digest, f"level {level}"


def test_every_number_in_the_happy_path_is_unchanged():
    rows = [
        {k: v for k, v in s.model_dump(by_alias=True).items() if k != "description"}
        for s in simulate()
    ]
    body = json.dumps(rows, sort_keys=True)
    assert hashlib.sha256(body.encode()).hexdigest() == NUMBERS_DIGEST


def test_the_default_request_is_the_happy_path():
    client = TestClient(api)
    plain = client.get("/api/watts").json()
    named = client.get(f"/api/watts?scenario={DEFAULT_SCENARIO_ID}").json()
    assert plain == named
    assert [s["phase"] for s in plain["trace"]] == [s.phase for s in simulate()]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_memory_fault)
    assert [s.phase for s in TRACE] == PHASE_ORDER


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module, also_ban=("random",))


def test_it_starts_and_ends_on_the_full_rack_the_happy_path_builds():
    full = next(s for s in simulate() if s.phase == "fill")
    for s in (TRACE[0], TRACE[-1]):
        assert s.nodes_online == full.nodes_online == NODES
        assert s.rack_watts == full.rack_watts == NODES * NODE_WATTS
        assert s.node_watts == full.node_watts


# --- what must hold because the memory failed --------------------------------


def test_the_node_ledger_closes_on_every_step():
    for s in TRACE:
        assert s.cores_watts + s.memory_watts + s.rest_watts == s.node_watts, s.step


def test_the_rack_budget_arithmetic_is_unchanged_on_every_step():
    """The scenario's invariant: a fault changes how many nodes are working,
    never how many fit."""
    for s in TRACE:
        assert s.budget_watts == BUDGET_WATTS
        assert s.nodes_within_budget == NODES == BUDGET_WATTS // NODE_WATTS
        assert s.cf_nodes_within_budget == CF_NODES == BUDGET_WATTS // CF_NODE_WATTS
        assert s.rack_watts <= s.budget_watts
        assert s.rack_watts + s.headroom_watts == s.budget_watts
        assert s.nodes_racked == NODES
        assert s.dimm_slots == 0 and s.memory_upgradable_gb == 0


def test_the_rack_draw_is_the_working_nodes_plus_the_one_in_focus():
    for s in TRACE:
        others = NODES - 1
        assert s.rack_watts == others * NODE_WATTS + s.node_watts, s.step


def test_the_first_fault_is_absorbed_and_nothing_is_replaced():
    """NVIDIA's datasheet claim, played as written."""
    before, absorbed = BY_PHASE["serving"], BY_PHASE["absorbed"]
    assert absorbed.nodes_online == before.nodes_online == NODES
    assert absorbed.rack_watts == before.rack_watts
    assert absorbed.memory_replaced_gb == 0
    assert absorbed.cores_replaced_with_memory == 0
    assert absorbed.service_minutes == 0
    assert "eliminates the need to service or replace failed memory" in absorbed.description


def test_the_second_fault_takes_one_node_out_and_only_one():
    for phase in ("drained", "swap"):
        assert BY_PHASE[phase].nodes_online == NODES - 1
    assert BY_PHASE["drained"].rack_watts == (NODES - 1) * NODE_WATTS + 10
    assert BY_PHASE["swap"].rack_watts == (NODES - 1) * NODE_WATTS


def test_the_replaced_unit_is_the_whole_module():
    """The scenario's other invariant: all the memory and every core leave
    together, where a DIMM node gives up one DIMM and no cores."""
    for s in TRACE:
        if s.phase in ("swap", "restored"):
            assert s.memory_replaced_gb == MEMORY_GB == s.memory_on_module_gb
            assert s.cores_replaced_with_memory == CORES
            assert s.cf_memory_replaced_gb == MEMORY_GB // s.cf_dimm_slots
            assert s.cf_cores_replaced_with_memory == 0
            assert s.service_minutes == MODULE_SWAP_MINUTES
            assert s.cf_service_minutes == DIMM_SWAP_MINUTES
        else:
            assert s.memory_replaced_gb == 0 and s.cores_replaced_with_memory == 0
            assert s.service_minutes == 0


def test_the_swap_is_the_unique_longest_stage():
    costs = [s.cycle_cost for s in TRACE]
    assert costs.index(max(costs)) == PHASE_ORDER.index("swap")
    assert costs.count(max(costs)) == 1


# --- the API -----------------------------------------------------------------


def test_the_scenario_is_listed_and_served():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT_SCENARIO_ID, SCENARIO_ID]
    assert listed == [s.model_dump(by_alias=True) for s in SCENARIOS]
    body = client.get(f"/api/watts?scenario={SCENARIO_ID}").json()
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][3]["coresReplacedWithMemory"] == 144


def test_an_unknown_scenario_is_a_404():
    client = TestClient(api)
    assert client.get("/api/watts?scenario=no-such-thing").status_code == 404


def test_the_scenario_says_what_is_sourced_and_cites_only_read_sources():
    assert "twin's reading" in SCENARIO.basis
    assert "NVIDIA" in SCENARIO.basis
    known = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and {s.url for s in SCENARIO.sources} <= known
    # The steps NVIDIA does not describe say so in their own prose.
    for phase in ("drained", "swap"):
        assert "twin's reading" in BY_PHASE[phase].description


def test_the_prose_is_leveled_and_the_levels_differ():
    for s in TRACE:
        novice = leveled(s, 1).description
        expert = leveled(s, 5).description
        assert novice != s.description != expert
        assert len(novice) > len(expert), f"step {s.step}"
