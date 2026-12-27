"""The ``safety-mcu-heartbeat-lost`` scenario: the safety MCU goes silent
while the AI stack stays healthy.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because the safety
MCU stopped, and that adding the scenario left the happy path exactly as it
was."""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.smcusilent as smcusilent_module
from app.anatomy import ANATOMY
from app.engine import (
    COUNTERFACTUAL_LINKS,
    GLASS_TO_GLASS_MS,
    STOP_LATENCY_MS,
    ai_stack_regions,
    requirements,
    simulate,
)
from app.leveling import variant_for
from app.main import app as api
from app.smcusilent import (
    DEFAULT,
    PERMIT_PERIOD_MS,
    PERMIT_WINDOW_MS,
    PHASE_ORDER,
    REFRESHES_IN_WINDOW,
    SCENARIO,
    SCENARIO_ID,
    SILENT_STOP_LEDGER,
    SILENT_STOP_MS,
    run_permit_held,
    simulate_smcu_silent,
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

# sha256 of the happy-path trace as served, per reading level. Re-pinned
# 2026-12-12 (TI-039): the last step now says torque is removed, not that the
# machine is at rest, and every step carries the three standstill fields.
HAPPY_SHA256 = {
    1: "9550856179369e5a29e767110aa62bcb82015bb21edcfc5590c9d370eb823ffe",
    3: "60c9845e1c53beecc4ca3f38427ce5978c9501b8e139d07cd78492b7ffdf6a87",
    5: "d9675724049e679d712146cc28aef4fd361120b063997e63fddba5de3adc2f83",
}

# What a step says about the stop, without the fields that describe frames.
STOP_FIELDS = (
    "phase", "elapsed_ms", "smcu_alive", "permit_refreshes_missed",
    "run_permit_held", "safe_stop_asserted", "machine_moving", "stop_latency_ms",
    "torque_removed_ms", "standstill_ms",
)


def _digest(trace: list[dict]) -> str:
    blob = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _at(phase: str):
    return next(s for s in simulate_smcu_silent() if s.phase == phase)


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, want in HAPPY_SHA256.items():
        body = CLIENT.get(f"/api/frame?level={level}").json()
        assert _digest(body["trace"]) == want, f"level {level}"
        assert "scenario" not in body
    named = CLIENT.get(f"/api/frame?scenario={DEFAULT.id}").json()
    assert _digest(named["trace"]) == HAPPY_SHA256[3]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_smcu_silent(), PROFILE)
    assert_deterministic(simulate_smcu_silent)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(smcusilent_module)


def test_stopped_regions_are_real_and_never_lit():
    known = {r.id for r in ANATOMY.regions}
    for s in simulate_smcu_silent():
        assert set(s.hung_regions) <= known, s.step
        assert not set(s.hung_regions) & set(s.active_regions), s.step


# --- what fails ----------------------------------------------------------------


def test_the_safety_mcu_is_the_part_that_stops_and_nothing_else_does():
    trace = simulate_smcu_silent()
    assert trace[0].smcu_alive and trace[0].hung_regions == []
    for s in trace[1:]:
        assert not s.smcu_alive and s.hung_regions == ["smcu"], s.step
    # It is the only route to the stop output: the output requires it.
    assert "smcu" in requirements("safe-stop", ANATOMY.links)
    assert "fsi" not in requirements("safe-stop", ANATOMY.links)


def test_the_stop_costs_availability_while_the_application_is_healthy():
    last = simulate_smcu_silent()[-1]
    assert last.ai_path_alive
    assert (last.torque_removed_ms, last.standstill_ms, last.coast_mm) == (40, 240, 120)


# --- what must still hold --------------------------------------------------------


def test_the_machine_stops():
    trace = simulate_smcu_silent()
    # Torque comes off at 40 ms. The mass is at rest at 240 ms, after the
    # trace's last step, so it is in motion on every step shown.
    assert all(s.machine_moving for s in trace)
    assert [s.torque_removed_ms for s in trace] == [None, None, None, 40, 40]
    assert [s.standstill_ms for s in trace] == [None, None, None, 240, 240]
    assert [s.safe_stop_asserted for s in trace] == [False, False, True, True, True]
    assert [s.run_permit_held for s in trace] == [True, True, False, False, False]
    assert [s.permit_refreshes_missed for s in trace] == [0, 1, 3, 3, 3]
    for s in trace:
        assert s.safe_stop_asserted == (not s.run_permit_held), s.step


def test_the_stop_is_computed_from_the_graph_not_typed_in():
    """The permit is held while everything the stop output requires is
    healthy. A stop output that has to be commanded never stops the
    machine once the part that commands it is gone."""
    assert run_permit_held(set())
    assert not run_permit_held({"smcu"})
    assert not run_permit_held({"power"})
    assert run_permit_held(set(ai_stack_regions())), "the AI stack is not in it"
    assert run_permit_held({"smcu"}, output="command")
    commanded = simulate_smcu_silent(output="command")
    assert all(s.machine_moving and not s.safe_stop_asserted for s in commanded)


def test_the_ai_stacks_health_is_irrelevant_to_the_stop():
    """Run again with the AI stack hung as well: every stop field is the
    same on every step."""
    healthy = simulate_smcu_silent()
    hung = simulate_smcu_silent(ai_stack_hung=True)
    assert all(s.ai_path_alive for s in healthy)
    assert not any(s.ai_path_alive for s in hung)
    for a, b in zip(healthy, hung, strict=True):
        assert [getattr(a, f) for f in STOP_FIELDS] == [getattr(b, f) for f in STOP_FIELDS], a.step
    # And with the application commanding the stop (the happy path's
    # counterfactual graph) the permit still lapses: it never needed it.
    rewired = simulate_smcu_silent(links=COUNTERFACTUAL_LINKS, ai_stack_hung=False)
    assert rewired[-1].safe_stop_asserted and rewired[-1].torque_removed_ms == 40


def test_the_hero_counter_stays_zero_and_is_computed():
    assert all(s.safety_actions_depending_on_ai_stack == 0 for s in simulate_smcu_silent())
    assert simulate_smcu_silent(links=COUNTERFACTUAL_LINKS)[0].safety_actions_depending_on_ai_stack == 2


def test_the_stop_ledger_closes():
    assert [(line.id, line.ms) for line in SILENT_STOP_LEDGER] == [("lapse", 30), ("actuate", 10)]
    assert PERMIT_WINDOW_MS == PERMIT_PERIOD_MS * REFRESHES_IN_WINDOW == 30
    assert SILENT_STOP_MS == sum(line.ms for line in SILENT_STOP_LEDGER) == 40
    trace = simulate_smcu_silent()
    assert [s.stop_latency_ms for s in trace] == [0, 10, 30, 40, 40]
    assert trace[-1].stop_latency_ms == SILENT_STOP_MS
    # Clock minus the instant the MCU stopped is the running stop latency.
    t0 = trace[0].elapsed_ms
    for s in trace[1:4]:
        assert s.elapsed_ms - t0 == s.stop_latency_ms, s.step
    # No decision stage: two milliseconds shorter than the happy path's stop.
    assert STOP_LATENCY_MS - SILENT_STOP_MS == 2


def test_the_frame_path_is_untouched():
    """The frame in flight when the MCU stopped reaches the display in the
    same glass-to-glass time as the happy path's frame."""
    trace = simulate_smcu_silent()
    assert trace[0].glass_to_glass_ms == trace[-1].glass_to_glass_ms == GLASS_TO_GLASS_MS == 46
    assert [s.frames_displayed for s in trace] == [1, 1, 1, 1, 2]
    assert trace[-1].elapsed_ms - trace[0].elapsed_ms == GLASS_TO_GLASS_MS
    happy_display = next(s for s in simulate() if s.phase == "display")
    assert happy_display.glass_to_glass_ms == trace[-1].glass_to_glass_ms
    assert all(s.heartbeats_missed == 0 for s in trace)


# --- the API -------------------------------------------------------------------


def test_the_endpoint_serves_the_scenario():
    body = CLIENT.get(f"/api/frame?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    last = body["trace"][-1]
    assert last["torqueRemovedMs"] == 40 and last["standstillMs"] == 240
    assert last["machineMoving"] is True and last["aiPathAlive"] is True
    assert last["smcuAlive"] is False and last["runPermitHeld"] is False
    assert sum(line["ms"] for line in body["stopLedger"]) == last["stopLatencyMs"] == 40
    assert sum(line["ms"] for line in body["frameLedger"]) == 46
    assert_viz(body)


def test_the_scenarios_are_listed_and_an_unknown_one_is_a_404():
    listed = CLIENT.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT.id, SCENARIO_ID]
    failure = listed[1]
    assert failure["whatFails"] and failure["whatHolds"] and failure["basis"]
    assert CLIENT.get("/api/frame?scenario=no-such-thing").status_code == 404


def test_every_cited_url_is_one_the_twin_already_cites():
    known = {s.url for s in ANATOMY.sources}
    assert {s.url for s in SCENARIO.sources} <= known


def test_the_copy_says_the_stop_circuit_is_illustrative():
    assert "NVIDIA publishes no stop circuit" in SCENARIO.basis
    assert "illustration" in SCENARIO.basis


def test_the_new_prose_is_leveled():
    for s in simulate_smcu_silent():
        novice = variant_for(s.description, 1)
        expert = variant_for(s.description, 5)
        assert novice != s.description != expert, s.step
        assert len(novice) > len(expert), s.step
    one = CLIENT.get(f"/api/frame?scenario={SCENARIO_ID}&level=1").json()
    five = CLIENT.get(f"/api/frame?scenario={SCENARIO_ID}&level=5").json()
    assert one["trace"][2]["description"] != five["trace"][2]["description"]
    strip = lambda body: [{k: v for k, v in s.items() if k != "description"} for s in body["trace"]]
    assert strip(one) == strip(five)
    assert one["scenario"]["summary"] != five["scenario"]["summary"]
