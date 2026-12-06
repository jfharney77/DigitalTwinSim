"""The left-in-dpu-mode failure scenario (app/scenarios.py).

The happy path's second zero belongs to Zero Trust mode. This trace is the
same tenancy with the restriction never applied. What must hold because the
failure happened: every attempt is still counted, and every policy change is
attributed to the side that made it.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import _steps, mode_rows, simulate
from app.leveling import variant_for
from app.main import app
from app.scenarios import (
    HEALTHY,
    LEFT_IN_DPU_MODE,
    PHASES,
    SCENARIOS,
    TRACES,
    left_in_dpu_mode_steps,
    simulate_left_in_dpu_mode,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)

# The fields TenantState had before this work, and the sha256 of the
# happy-path trace over exactly those fields (by alias, sorted keys), taken
# before engine.py was touched. Editing the happy path's prose or numbers on
# purpose means updating this on purpose.
ORIGINAL_FIELDS = [
    "activeRegions", "attempts", "batches", "cycleCost", "description",
    "dpuArmCoresBusy", "dpuMode", "dpuUp", "elapsedMs", "flowsOffloaded",
    "hostAttemptsTotal", "hostCores", "hostCoresForTenant",
    "hostCoresSpentOnInfrastructure", "hostHostile", "hostPowered",
    "hostReadsOfDpuState", "label", "packetsDropped", "packetsForwarded",
    "packetsFromHost", "packetsInHardware", "packetsViaArm", "phase",
    "policyChangesFromHost", "policyChangesFromOperator", "policyRules",
    "policyVersion", "quarantined", "step", "tasks", "tenantHasRoot",
]
# Re-pinned on purpose on 5 December 2026 (DCI-020): the power cycle NVIDIA
# requires after the restriction became step 4, so the trace has 14 steps,
# the mode changes on that step and not on the command, and every later step
# index and elapsed time moved. Was 7962cb81...2d95cb for the 13-step trace.
HEALTHY_SHA256 = "5ac2d0e0427b05d7aa5f50266b15d979e293f127c02ed1d01e189eb70c85f82e"
# Added since, for the flow markers (future_enhancements/52): this step's
# share of the packet ledger. Nothing else may appear.
ADDED_FIELDS = {"packetsForwardedAtStep", "packetsDroppedAtStep"}


def _digest(trace) -> str:
    dumped = [s.model_dump(by_alias=True) for s in trace]
    original = [{k: d[k] for k in ORIGINAL_FIELDS} for d in dumped]
    blob = json.dumps(original, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical_to_the_pinned_trace():
    assert _digest(simulate()) == HEALTHY_SHA256


def test_nothing_was_added_beyond_the_declared_fields():
    for s in simulate():
        assert set(s.model_dump(by_alias=True)) == set(ORIGINAL_FIELDS) | ADDED_FIELDS


def test_the_default_request_is_the_happy_path():
    client = TestClient(app)
    plain = client.get("/api/tenant").json()
    named = client.get(f"/api/tenant?scenario={HEALTHY}").json()
    assert plain == named
    assert plain["scenario"] == HEALTHY
    assert plain["trace"] == [s.model_dump(by_alias=True) for s in simulate()]


# --- the shared invariants ----------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_left_in_dpu_mode(), PROFILE)
    assert_deterministic(simulate_left_in_dpu_mode)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module)


# --- the only input that differs is the mode ----------------------------------


def test_only_the_mode_and_the_words_differ_from_the_happy_path():
    """Tasks, attempts, packets, rules and operator changes are the happy
    path's own records. The scenario may change a step's mode, label, prose,
    lit blocks and dwell, and nothing that feeds a counter."""
    cosmetic = {"mode", "label", "description", "active_regions", "duration", "cost"}
    for healthy, failing in zip(_steps(), left_in_dpu_mode_steps(), strict=True):
        for key in healthy:
            if key not in cosmetic:
                assert failing[key] == healthy[key], (healthy["label"], key)


def test_the_card_is_never_restricted():
    trace = simulate_left_in_dpu_mode()
    assert {s.dpu_mode for s in trace} == {"off", "dpu"}
    assert all(s.dpu_mode == "dpu" for s in trace if s.phase != "off")


# --- what must hold because the failure happened ------------------------------


def test_every_attempt_is_counted():
    """Six attempts are made, as on the happy path, and the running total is
    the number of attempt records so far on every step."""
    trace = simulate_left_in_dpu_mode()
    seen = 0
    for s in trace:
        seen += len(s.attempts)
        assert s.host_attempts_total == seen, s.step
    assert trace[-1].host_attempts_total == 6 == simulate()[-1].host_attempts_total


def test_every_policy_change_is_attributed():
    """THE point. The version is a ledger: on every step it equals the
    operator's changes plus the host's, so no change is unowned."""
    trace = simulate_left_in_dpu_mode()
    for s in trace:
        assert s.policy_version == (
            s.policy_changes_from_operator + s.policy_changes_from_host
        ), s.step
    last = trace[-1]
    assert last.policy_changes_from_host == 3
    assert last.policy_changes_from_operator == 2
    assert last.policy_version == 5


def test_the_host_changes_are_the_attempts_that_succeeded():
    trace = simulate_left_in_dpu_mode()
    allowed_changes = [
        a.id for s in trace for a in s.attempts
        if a.effect == "change" and a.outcome in {"allowed", "forwarded"}
    ]
    assert allowed_changes == ["push-dpu-image", "flash-firmware", "take-port-ownership"]
    reads = [a.id for s in trace for a in s.attempts if a.effect == "read"]
    assert reads == ["read-counters", "start-tracer"]
    assert trace[-1].host_reads_of_dpu_state == 2


def test_the_totals_are_the_mode_tables_dpu_row():
    """The happy path's page already prints these numbers as the middle row
    of its mode table. The failure trace must arrive at the same ones."""
    row = next(r for r in mode_rows() if r.id == "dpu")
    last = simulate_left_in_dpu_mode()[-1]
    assert last.host_attempts_total == row.attempts_made
    assert last.policy_changes_from_host == row.policy_changes_from_host
    assert last.host_reads_of_dpu_state == row.host_reads_of_dpu_state


def test_nothing_changes_before_the_compromise():
    """Why the failure is hard to see: until the host turns, every counter
    reads what it reads on the happy path."""
    for healthy, failing in zip(simulate(), simulate_left_in_dpu_mode(), strict=True):
        if failing.phase == "compromise":
            break
        assert failing.policy_changes_from_host == 0
        assert failing.policy_version == healthy.policy_version


def test_the_first_hero_counter_survives():
    for s in simulate_left_in_dpu_mode():
        assert s.host_cores_spent_on_infrastructure == 0, s.step


def test_the_packet_ledger_still_closes():
    healthy = simulate()
    for h, s in zip(healthy, simulate_left_in_dpu_mode(), strict=True):
        assert s.packets_from_host == s.packets_forwarded + s.packets_dropped
        assert s.packets_from_host == s.packets_via_arm + s.packets_in_hardware
        assert s.packets_from_host == h.packets_from_host


# --- the registry, the prose and the endpoints --------------------------------


def test_the_registry_lists_the_happy_path_first():
    assert [s.id for s in SCENARIOS] == [HEALTHY, LEFT_IN_DPU_MODE]
    assert set(TRACES) == {s.id for s in SCENARIOS}
    failing = SCENARIOS[1]
    assert failing.sources and failing.intro and failing.reading
    cited = {s.url for s in ANATOMY.sources}
    assert all(s.url in cited for s in failing.sources)


def test_the_new_steps_are_written_at_levels_one_three_and_five():
    healthy = {s.description for s in simulate()}
    new = [s for s in simulate_left_in_dpu_mode() if s.description not in healthy]
    assert len(new) == 8
    for s in new:
        novice = variant_for(s.description, 1)
        expert = variant_for(s.description, 5)
        assert novice != s.description != expert
        assert len(novice) > len(expert), s.label
        assert len(s.description) > len(expert), s.label


def test_the_copy_says_which_part_is_the_twins_reading():
    failing = SCENARIOS[1]
    assert "twin's reading" in failing.reading
    assert "Documented" in failing.reading
    breach = next(s for s in simulate_left_in_dpu_mode() if s.phase == "compromise")
    assert "this twin's reading" in breach.description


def test_the_endpoints():
    client = TestClient(app)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [HEALTHY, LEFT_IN_DPU_MODE]
    body = client.get(f"/api/tenant?scenario={LEFT_IN_DPU_MODE}").json()
    assert body["scenario"] == LEFT_IN_DPU_MODE
    assert body["trace"][-1]["policyChangesFromHost"] == 3
    assert body["trace"][-1]["policyVersion"] == 5
    assert client.get(f"/api/tenant?scenario={LEFT_IN_DPU_MODE}&level=1").status_code == 200
    assert client.get("/api/tenant?scenario=no-such-thing").status_code == 404
