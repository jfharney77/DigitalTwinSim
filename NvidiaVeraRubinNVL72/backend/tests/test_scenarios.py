"""The module-not-seated failure scenario (app/scenarios.py), in the house
style: full-trace assertions, and the HTTP layer only for the endpoint
checks at the bottom.

The happy trace proves a tray with no cable inside can be assembled and
serviced. This one leaves one blind mate unmade and checks that the tray is
never powered or released with it missing, and that nobody cables round it.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY, INTERNAL, MODULE_IDS, cables_in
from app.engine import simulate
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    UNSEATED,
    simulate_module_not_seated,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

# sha256 of the happy path's trace as served at reading levels 1, 3 and 5.
# Re-pinned on 5 December 2026, when DCI-020 rebuilt the default trace on the
# part list of NVIDIA's MGX 1.2 specification (see ../../trace_decision.json).
# The digests before that rebuild were 74397006..., a5638a69... and
# 27f87163...; the scenario below must never change the ones pinned here.
HAPPY_SHA256 = {
    1: "19a1a34a3794d45701e078f3e47cb14d3aa70dea0d8f368b8d357e674594bdef",
    3: "1ce52c48215da18ba737820275dea2c033e8098a3d6e2cb3b42fb0425be071ef",
    5: "ba9c0be1b9515d3842c3230176c9bfd3cea1b65eb36151f2336d575f5bc10ad5",
}
HAPPY_KEYS = ["arithmetic", "intro", "introTitle", "trace", "viz", "wear"]
# DCI-111 (9 December 2026) added three keys to every step for the map to
# draw. The digests above are taken with those keys removed, so they still
# show that nothing that was served before has changed.
ADDED_BY_DCI_111 = ("cfGhosts", "cfGhostsDisturbed", "unverifiedMates")
# DCI-254 added two more keys to every step, and ``wear`` beside the trace.
ADDED_BY_DCI_254 = ("cyclesUsedMax", "cyclesRated")
ADDED = ADDED_BY_DCI_111 + ADDED_BY_DCI_254


def _without_dci_111(trace):
    for step in trace:
        for key in ADDED:
            assert key in step, f"step {step['step']} lacks {key}"
    return [{k: v for k, v in step.items() if k not in ADDED} for step in trace]


def _digest(trace) -> str:
    blob = json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _phase(name: str):
    return next(s for s in simulate_module_not_seated() if s.phase == name)


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_module_not_seated(), PROFILE)
    assert_deterministic(simulate_module_not_seated)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module, also_ban=("random",))


# --- the happy path is untouched ----------------------------------------------


def test_the_happy_path_is_byte_identical_to_before():
    client = TestClient(app)
    for level, want in HAPPY_SHA256.items():
        body = client.get(f"/api/assemble?level={level}").json()
        assert sorted(body) == HAPPY_KEYS, "the happy response gained or lost a key"
        assert _digest(_without_dci_111(body["trace"])) == want, f"level {level}"
        assert "mateCheck" not in body["trace"][0]
    assert client.get("/api/assemble").json() == client.get("/api/assemble?scenario=assemble").json()


def test_the_first_three_steps_are_the_happy_paths_own():
    happy = [s.model_dump() for s in simulate()[:3]]
    mine = simulate_module_not_seated()[:3]
    for a, b in zip(happy, mine):
        assert a == {k: v for k, v in b.model_dump().items() if k in a}


# --- what must still hold because a module is not seated -------------------------


def test_the_missing_mate_is_counted_from_the_connection_ledger():
    """Recount from the ledger: the unseated module's joins are exactly the
    ones missing, on every step until it is reseated."""
    its = [c.id for c in INTERNAL if c.source == UNSEATED]
    assert sorted(its) == [f"fluid-{UNSEATED}", f"mate-{UNSEATED}"]
    for name in ("frontbays", "check-fails", "held"):
        s = _phase(name)
        assert s.modules_not_seated == [UNSEATED]
        assert s.internal_mates == len(INTERNAL) - len(its) == 8
        assert set(s.mated_connections) == {c.id for c in INTERNAL} - set(its)
    for name in ("reseat", "retest"):
        s = _phase(name)
        assert s.modules_not_seated == []
        assert s.internal_mates == s.mates_expected == len(INTERNAL) == 10


def test_the_check_finds_it_and_fails():
    failed = _phase("check-fails")
    assert failed.mate_check == "failed" and failed.checks_run == 1
    assert (failed.modules_detected, failed.modules_expected) == (4, len(MODULE_IDS))
    assert (failed.mates_verified, failed.mates_expected) == (8, 10)
    assert _phase("frontbays").mate_check == "not-run"


def test_the_tray_does_not_power_or_leave_the_bench_with_a_mate_missing():
    """Main power, the tested flag, the rack and service all wait for a
    check that passes. A reseat alone is not enough."""
    for s in simulate_module_not_seated():
        ok = s.mate_check == "passed"
        assert s.main_power_applied is ok, s.phase
        assert s.tray_tested is ok, s.phase
        assert not s.tray_in_rack and not s.tray_serving
        assert s.edge_mates == 0 and s.faceplate_cables == 0
        if s.internal_mates < s.mates_expected:
            assert not ok
    reseat = _phase("reseat")
    assert reseat.internal_mates == 10 and not reseat.main_power_applied
    assert reseat.mates_verified == 8, "the last check is still the failed one"
    assert [s.phase for s in simulate_module_not_seated() if s.main_power_applied] == ["retest"]


def test_no_cable_is_added_to_work_around_it():
    """The hero counter is the same sum over the ledger as on the happy
    path, recomputed here, and it is zero on every step."""
    by_id = {c.id: c for c in INTERNAL}
    for s in simulate_module_not_seated():
        counted = sum(cables_in(by_id[cid], "midplane") for cid in s.mated_connections)
        assert s.internal_cables_in_tray == counted == 0, s.phase
        assert s.internal_hoses_in_tray == 0
        # Every connection in place is a ledger entry, never an improvised one.
        assert set(s.mated_connections) <= set(by_id)
        cabled = sum(cables_in(by_id[cid], "cabled") for cid in s.mated_connections)
        assert s.cf_internal_cables == cabled
    assert (_phase("held").cf_internal_cables, _phase("held").cf_internal_hoses) == (8, 8)
    assert (_phase("retest").cf_internal_cables, _phase("retest").cf_internal_hoses) == (10, 10)


def test_the_fix_is_one_reseat_and_every_mate_is_made_once():
    reseat, retest = _phase("reseat"), _phase("retest")
    assert reseat.service_seconds == 40 and reseat.mates_disturbed == 2
    assert reseat.cf_service_seconds == 980
    assert (reseat.cf_cables_disturbed, reseat.cf_hoses_disturbed) == (2, 2)
    assert retest.mates_made_total == 10
    assert retest.mate_check == "passed" and retest.checks_run == 2
    assert (retest.modules_detected, retest.mates_verified) == (5, 10)


def test_the_cost_of_the_fault_is_time_and_it_is_all_on_the_clock():
    trace = simulate_module_not_seated()
    assert _phase("frontbays").elapsed_seconds == 120 == _phase("frontbays").assembly_seconds
    assert trace[-1].elapsed_seconds - 120 == 2_440
    assert trace[-1].assembly_seconds == 120, "the fault does not change the assembly figure"


def test_the_longest_dwell_is_the_passing_check_and_is_unique():
    costs = {s.phase: s.cycle_cost for s in simulate_module_not_seated()}
    assert max(costs, key=costs.get) == "retest"
    assert list(costs.values()).count(max(costs.values())) == 1


def test_the_new_prose_is_leveled_and_the_levels_differ():
    for s in simulate_module_not_seated():
        novice, standard, expert = (resolve(s.description, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, s.phase
        assert len(novice) > len(expert), s.phase


def test_the_scenario_says_it_is_illustrative():
    assert "Documented" in SCENARIO.basis and "twin's reading" in SCENARIO.basis
    assert "illustrative" in SCENARIO.basis and "not published" in SCENARIO.basis
    anatomy_urls = {src.url for src in ANATOMY.sources}
    assert SCENARIO.sources and {src.url for src in SCENARIO.sources} <= anatomy_urls


# --- the endpoints -------------------------------------------------------------


def test_the_endpoint_serves_the_scenario_lists_it_and_404s_an_unknown_id():
    client = TestClient(app)
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [
        s.id for s in SCENARIOS
    ] == ["assemble", SCENARIO_ID, "midplane-fault"]
    body = client.get(f"/api/assemble?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][4]["mateCheck"] == "failed"
    assert body["trace"][4]["mainPowerApplied"] is False
    assert all(s["internalCablesInTray"] == 0 for s in body["trace"])
    assert client.get("/api/assemble?scenario=no-such").status_code == 404
    for level in (1, 3, 5):
        assert client.get(f"/api/assemble?scenario={SCENARIO_ID}&level={level}").status_code == 200


# --- DCI-111: what the map draws on the failure trace ---------------------------


def test_ghosts_and_unverified_mates_follow_the_seat_check():
    """The short-seated bay has no ghost until it is home, the strands equal
    the counterfactual counters on every step, a failed check verifies the
    mates it found, and the reseated bay's two stay unverified until the
    check that passes."""
    its = sorted(c.id for c in INTERNAL if c.source == UNSEATED)
    for s in simulate_module_not_seated():
        assert sum(g.count for g in s.cf_ghosts if g.kind == "cable") == s.cf_internal_cables, s.phase
        assert sum(g.count for g in s.cf_ghosts if g.kind == "hose") == s.cf_internal_hoses, s.phase
        assert sum(g.count for g in s.cf_ghosts_disturbed if g.kind == "cable") == s.cf_cables_disturbed
        assert sum(g.count for g in s.cf_ghosts_disturbed if g.kind == "hose") == s.cf_hoses_disturbed
        assert set(s.unverified_mates) <= set(s.mated_connections)
    assert all(g.connection not in its for g in _phase("check-fails").cf_ghosts)
    assert _phase("check-fails").unverified_mates == []
    assert _phase("held").unverified_mates == []
    assert sorted(_phase("reseat").unverified_mates) == its
    assert sorted(g.connection for g in _phase("reseat").cf_ghosts_disturbed) == its
    assert _phase("retest").unverified_mates == []
