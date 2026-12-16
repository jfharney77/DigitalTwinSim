"""The ``both-computers-fault`` scenario: the second computer faults during
the command hold.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because both
computers failed, and that adding the scenario left the happy path exactly
as it was."""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.doublefault as doublefault_module
from app.anatomy import ANATOMY
from app.engine import (
    CRUISE_KPH,
    HANDOVER_BUDGET_MS,
    HANDOVER_GAP_MS,
    count_single_points_of_failure,
    simulate,
    unsafe_ms,
)
from app.leveling import variant_for
from app.main import app as api
from app.doublefault import (
    DEFAULT,
    FALLBACK_DECEL_MM_S2,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SECOND_FAULT_AFTER_MS,
    fallback_stop_mm,
    fallback_stop_ms,
    rows,
    simulate_double_fault,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
CLIENT = TestClient(api)

# sha256 of the happy-path trace as served, per reading level, taken before
# the scenario was added (2026-12-04).
HAPPY_SHA256 = {
    1: "0e8b284200df946c3e1252e418e085de9b71b1aae1a2ddbcbebec4c76e83ef4c",
    3: "897cf6101bbc879f18c12e11d273da3811be419a92cd21a35a7fc234254ad590",
    5: "632e4f56264635c87f54450f5695fcd44d5eac61a32b29b895930b7b7eb7f5cc",
}


def _digest(trace: list[dict]) -> str:
    blob = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _at(phase: str):
    return next(s for s in simulate_double_fault() if s.phase == phase)


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, want in HAPPY_SHA256.items():
        body = CLIENT.get(f"/api/drive?level={level}").json()
        assert _digest(body["trace"]) == want, f"level {level}"
        assert "scenario" not in body
    named = CLIENT.get(f"/api/drive?scenario={DEFAULT.id}").json()
    assert _digest(named["trace"]) == HAPPY_SHA256[3]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_double_fault(), PROFILE)
    assert_deterministic(simulate_double_fault)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(doublefault_module)


def test_failed_regions_are_real_and_never_lit():
    known = {r.id for r in ANATOMY.regions}
    for s in simulate_double_fault():
        assert set(s.failed_regions) <= known, s.step
        assert not set(s.failed_regions) & set(s.active_regions), s.step


def test_it_starts_where_the_happy_paths_cruise_ends():
    """Step 0 is the happy path's cruise, ledger and all."""
    start = simulate_double_fault()[0]
    cruise = next(s for s in simulate() if s.phase == "cruise")
    same = (
        "label", "description", "active_regions", "channel_states", "authority",
        "speed_kph", "safe_controllers", "elapsed_ms", "authority_ms_a",
        "authority_ms_b", "authority_ms_held", "authority_ms_nobody", "shadow_ms",
        "seconds_without_a_safe_controller", "single_points_of_failure",
    )
    for name in same:
        assert getattr(start, name) == getattr(cruise, name), name
    assert start.authority_ms_vehicle == 0 and not start.failed_regions


# --- what fails ----------------------------------------------------------------


def test_both_computers_really_fault_and_the_second_does_so_during_the_hold():
    trace = simulate_double_fault()
    assert _at("fault").failed_regions == ["thor-a"]
    assert _at("fault").channel_states == ["faulted", "standby"]
    for phase in ("second-fault", "fallback", "stopped"):
        s = _at(phase)
        assert s.failed_regions == ["thor-a", "thor-b"]
        assert s.safe_controllers == 0
    # B faults while the actuators are still holding, and before the moment
    # its commands would have been accepted on the happy path.
    assert _at("fault").authority == _at("second-fault").authority == "held"
    assert _at("fault").duration_ms == SECOND_FAULT_AFTER_MS < HANDOVER_GAP_MS
    assert all(s.authority_ms_b == 0 for s in trace), "B never held authority"


def test_the_hero_counter_counts_the_time_with_no_safe_controller():
    """Zero on the happy path, 6.39 s here, by the same function."""
    trace = simulate_double_fault()
    readings = [s.seconds_without_a_safe_controller for s in trace]
    assert readings == [0, 0, 0.14, 6.39, 6.39]
    assert trace[-1].seconds_without_a_safe_controller == unsafe_ms(rows(), "hot") / 1000
    assert all(s.seconds_without_a_safe_controller == 0 for s in simulate())


def test_a_double_fault_is_not_a_single_point_of_failure():
    assert all(s.single_points_of_failure == 0 for s in simulate_double_fault())
    assert count_single_points_of_failure(ANATOMY.regions) == 0


# --- what must still hold --------------------------------------------------------


def test_no_step_has_nobody_in_charge():
    trace = simulate_double_fault()
    for s in trace:
        assert s.authority != "none", s.step
        assert "actuation" in s.active_regions, s.step
    # The nobody column is what the parked car accumulated; it never grows.
    assert {s.authority_ms_nobody for s in trace} == {25_000}
    assert [s.authority for s in trace] == ["a", "held", "held", "vehicle", "vehicle"]


def test_the_authority_ledger_sums_to_the_clock_with_the_last_resort_as_a_row():
    for s in simulate_double_fault():
        total = (
            s.authority_ms_a + s.authority_ms_b + s.authority_ms_held
            + s.authority_ms_nobody + s.authority_ms_vehicle
        )
        assert total == s.elapsed_ms, s.step
    last = simulate_double_fault()[-1]
    assert last.authority_ms_vehicle == fallback_stop_ms() + 10_000 == 16_250


def test_the_hold_runs_to_the_budget_and_never_past_it():
    trace = simulate_double_fault()
    assert all(s.handover_gap_ms <= HANDOVER_BUDGET_MS for s in trace)
    assert _at("second-fault").handover_gap_ms == HANDOVER_BUDGET_MS == 200
    assert _at("fault").handover_gap_metres == 1.5
    assert _at("second-fault").handover_gap_metres == 5.0
    assert trace[-1].authority_ms_held == HANDOVER_BUDGET_MS


def test_the_car_reaches_a_stop_by_the_last_resort_path():
    f = _at("fallback")
    assert f.authority == "vehicle" and f.automated and f.speed_kph == 0
    # v / a and v^2 / 2a from 25 m/s at 4 m/s2.
    assert CRUISE_KPH == 90 and FALLBACK_DECEL_MM_S2 == 4_000
    assert f.duration_ms == fallback_stop_ms() == 6_250
    assert fallback_stop_mm() == 78_125 and f.fallback_stop_metres == 78.125
    stopped = _at("stopped")
    assert stopped.speed_kph == 0 and not stopped.automated
    speeds = [s.speed_kph for s in simulate_double_fault()]
    assert speeds == sorted(speeds, reverse=True), "the car sped up"


def test_the_stop_is_not_the_happy_paths_manoeuvre():
    """No computer survives to pull over: nothing after the second fault
    lights a Thor, its software or a command path."""
    for phase in ("second-fault", "fallback", "stopped"):
        lit = set(_at(phase).active_regions)
        assert not {r for r in lit if r.startswith(("thor-", "os-", "link-"))}, phase
        assert not lit & {"cameras", "radars", "lidar", "ultrasonics"}, phase


# --- the API -------------------------------------------------------------------


def test_the_endpoint_serves_the_scenario():
    body = CLIENT.get(f"/api/drive?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    last = body["trace"][-1]
    assert last["secondsWithoutASafeController"] == 6.39
    assert last["authorityMsVehicle"] == 16_250 and last["authority"] == "vehicle"
    assert body["counterfactuals"] == []
    assert_viz(body)


def test_the_scenarios_are_listed_and_an_unknown_one_is_a_404():
    listed = CLIENT.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT.id, SCENARIO_ID, "silent-wrong-answer"]
    failure = listed[1]
    assert failure["whatFails"] and failure["whatHolds"] and failure["basis"]
    assert CLIENT.get("/api/drive?scenario=no-such-thing").status_code == 404


def test_every_cited_url_is_one_the_twin_already_cites():
    known = {s.url for s in ANATOMY.sources}
    assert {s.url for s in SCENARIO.sources} <= known


def test_the_copy_says_the_scenario_is_illustrative():
    assert "Nothing NVIDIA publishes describes a fault in both" in SCENARIO.basis
    assert "illustration" in SCENARIO.basis


def test_the_new_prose_is_leveled():
    for s in simulate_double_fault()[1:]:
        novice = variant_for(s.description, 1)
        expert = variant_for(s.description, 5)
        assert novice != s.description != expert, s.step
        assert len(novice) > len(expert), s.step
    one = CLIENT.get(f"/api/drive?scenario={SCENARIO_ID}&level=1").json()
    five = CLIENT.get(f"/api/drive?scenario={SCENARIO_ID}&level=5").json()
    assert one["trace"][2]["description"] != five["trace"][2]["description"]
    strip = lambda body: [{k: v for k, v in s.items() if k != "description"} for s in body["trace"]]
    assert strip(one) == strip(five)
    assert one["scenario"]["summary"] != five["scenario"]["summary"]
