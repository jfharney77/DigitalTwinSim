"""Full-trace invariants for the IGX frame-and-stop engine (house style):
assert over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    COUNTERFACTUAL_LINKS,
    FRAME_LEDGER,
    GLASS_TO_GLASS_MS,
    HEARTBEAT_PERIOD_MS,
    HEARTBEATS_IN_WINDOW,
    STOP_LATENCY_MS,
    STOP_LEDGER,
    action_can_complete,
    action_needs,
    actions_depending_on_ai,
    ai_stack_regions,
    requirements,
    simulate,
)
from app.models import AI_STACK_KINDS, SAFETY_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "capture", "ingest", "preprocess", "infer", "render", "display",
    "hang", "detect", "stop", "safe",
]
PIPELINE = PHASE_ORDER[1:7]
AFTER_HANG = PHASE_ORDER[7:]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}
AI = set(ai_stack_regions())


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


# --- the frame ledger ------------------------------------------------------


def test_the_frame_ledger_closes_exactly():
    """Glass-to-glass latency is the sum of the stages, with no tolerance,
    and it is reached on the display step."""
    trace = simulate()
    assert GLASS_TO_GLASS_MS == sum(line.ms for line in FRAME_LEDGER) == 46
    shown = trace[_first(trace, "display")]
    assert shown.glass_to_glass_ms == GLASS_TO_GLASS_MS
    assert shown.frames_displayed == 1


def test_the_running_total_is_the_ledger_stage_by_stage():
    """Each pipeline step charges its own ledger line, and the running total
    is the cumulative sum to that line."""
    trace = simulate()
    assert [line.phase for line in FRAME_LEDGER] == PIPELINE
    running = 0
    for line in FRAME_LEDGER:
        state = trace[_first(trace, line.phase)]
        running += line.ms
        assert state.stage_ms == line.ms, line.id
        assert state.glass_to_glass_ms == running, line.id
    assert trace[0].glass_to_glass_ms == 0


def test_the_clock_is_the_sum_of_the_stages():
    """Elapsed time advances by exactly each step's stage, so no time is
    unaccounted for anywhere in the trace."""
    trace = simulate()
    assert trace[0].elapsed_ms == 0
    for a, b in zip(trace, trace[1:]):
        assert b.elapsed_ms - a.elapsed_ms == b.stage_ms > 0, b.step
    assert trace[-1].elapsed_ms == sum(s.stage_ms for s in trace)


def test_no_frame_is_counted_before_it_reaches_the_glass():
    trace = simulate()
    shown = _first(trace, "display")
    for i, s in enumerate(trace):
        assert s.frames_displayed == (0 if i < shown else 1), s.step


# --- the hang --------------------------------------------------------------


def test_the_ai_stack_hangs_and_stays_hung():
    """From the hang to the end the AI stack is dark and marked hung: the
    twin never repairs it, so the stop cannot have relied on it."""
    trace = simulate()
    hang = _first(trace, "hang")
    for i, s in enumerate(trace):
        if i < hang:
            assert s.ai_path_alive and not s.hung_regions, s.step
        else:
            assert not s.ai_path_alive, s.step
            assert set(s.hung_regions) == AI, s.step
            assert not set(s.active_regions) & AI, s.step
            assert s.frames_displayed == 1, s.step


def test_the_display_holds_a_stale_frame_while_the_machine_still_moves():
    trace = simulate()
    hang = trace[_first(trace, "hang")]
    assert "display" in hang.active_regions and "camera" in hang.active_regions
    assert hang.machine_moving and not hang.safe_stop_asserted


# --- the stop ledger -------------------------------------------------------


def test_the_stop_ledger_closes_exactly():
    trace = simulate()
    assert STOP_LATENCY_MS == sum(line.ms for line in STOP_LEDGER) == 42
    assert trace[-1].phase == "safe"
    assert trace[-1].stop_latency_ms == STOP_LATENCY_MS
    for s in trace:
        if s.phase not in AFTER_HANG[1:]:
            assert s.stop_latency_ms == 0, s.step


def test_stop_latency_is_the_running_sum_of_its_stages():
    trace = simulate()
    running = 0
    for phase in ("detect", "stop", "safe"):
        state = trace[_first(trace, phase)]
        charged = sum(line.ms for line in STOP_LEDGER if line.phase == phase)
        running += charged
        assert state.stage_ms == charged, phase
        assert state.stop_latency_ms == running, phase
    hang_at = trace[_first(trace, "hang")].elapsed_ms
    assert trace[-1].elapsed_ms - hang_at == STOP_LATENCY_MS


def test_the_window_is_period_times_beats_and_all_are_missed():
    trace = simulate()
    window = next(line for line in STOP_LEDGER if line.id == "window")
    assert window.ms == HEARTBEAT_PERIOD_MS * HEARTBEATS_IN_WINDOW
    for s in trace:
        expected = HEARTBEATS_IN_WINDOW if s.phase in ("detect", "stop", "safe") else 0
        assert s.heartbeats_missed == expected, s.step


def test_the_window_outlasts_the_slowest_healthy_stage():
    """Otherwise an ordinary frame would trip the watchdog."""
    window = next(line for line in STOP_LEDGER if line.id == "window")
    assert window.ms > max(line.ms for line in FRAME_LEDGER)


def test_the_heartbeat_window_is_the_longest_stage():
    """The honest cost of an independent safety path: it detects by timeout."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "detect"
    assert longest[0].label == "The heartbeat window runs out"
    assert longest[0].stage_ms == max(s.stage_ms for s in trace)
    assert sum(1 for s in trace if s.stage_ms == longest[0].stage_ms) == 1
    assert longest[0].machine_moving, "the machine moves for the whole window"


# --- the hero counter ------------------------------------------------------


def test_no_safety_action_depends_on_the_ai_stack_on_any_step():
    """The hero counter exists to be zero, and it is computed from the
    anatomy's dependency graph, not typed in."""
    assert actions_depending_on_ai() == 0
    for s in simulate():
        assert s.safety_actions_depending_on_ai_stack == actions_depending_on_ai(), s.step
        assert s.safety_actions_depending_on_ai_stack == 0, s.step


def test_the_counter_would_catch_a_stop_routed_through_the_application():
    """Not a constant: the same board with the stop commanded from the CPU
    complex counts both actions."""
    assert actions_depending_on_ai(COUNTERFACTUAL_LINKS) == 2
    assert len(ANATOMY.safety_actions) == 2


def test_no_safety_action_needs_any_ai_region_or_the_bmc():
    for action in ANATOMY.safety_actions:
        needs = action_needs(action, ANATOMY.links)
        assert not needs & AI, (action.id, needs & AI)
        assert "bmc" not in needs, action.id
        assert {KIND[r] for r in action.path} <= set(SAFETY_KINDS), action.id
        assert needs == set(action.path) | {"power"}, (action.id, needs)


def test_watching_is_not_requiring():
    """The island monitors the CPU complex and does not require it: a
    watchdog fires on absence."""
    assert any(
        l.kind == "monitors" and l.source == "fsi" and l.target == "ccplex"
        for l in ANATOMY.links
    )
    assert "ccplex" not in requirements("fsi", ANATOMY.links)
    # The frame's path, by contrast, does require the AI stack.
    assert AI <= requirements("display", ANATOMY.links)


def test_the_stop_is_asserted_because_the_graph_allows_it():
    """safe_stop_asserted is derived: the action completes with the whole AI
    stack failed, and is asserted from the stop step on."""
    heartbeat = next(a for a in ANATOMY.safety_actions if a.id == "heartbeat-stop")
    assert action_can_complete(heartbeat, ANATOMY.links, AI)
    assert not action_can_complete(heartbeat, ANATOMY.links, {"smcu"})
    trace = simulate()
    stop = _first(trace, "stop")
    for i, s in enumerate(trace):
        assert s.safe_stop_asserted == (i >= stop), s.step
    assert trace[stop].label == "Safe stop asserted with the AI stack hung"
    assert set(trace[stop].hung_regions) == AI


def test_the_counterfactual_run_never_stops_the_machine():
    """The same simulate() over the graph where the application commands the
    stop: the counter reads 2, the output is never asserted, and the machine
    is still moving at the end."""
    trace = simulate(COUNTERFACTUAL_LINKS)
    assert len(trace) == len(simulate())
    for s in trace:
        assert s.safety_actions_depending_on_ai_stack == 2, s.step
        assert not s.safe_stop_asserted, s.step
        assert s.machine_moving, s.step
    heartbeat = next(a for a in ANATOMY.safety_actions if a.id == "heartbeat-stop")
    assert not action_can_complete(heartbeat, COUNTERFACTUAL_LINKS, AI)


def test_torque_comes_off_only_after_the_output_and_the_mass_is_still_moving():
    trace = simulate()
    safe = _first(trace, "safe")
    for i, s in enumerate(trace):
        assert s.machine_moving, s.step
        assert (s.torque_removed_ms is not None) == (i >= safe), s.step
        assert (s.standstill_ms is not None) == (i >= safe), s.step
    assert trace[safe].torque_removed_ms == STOP_LATENCY_MS < trace[safe].standstill_ms
    assert trace[safe].safe_stop_asserted and trace[safe - 1].safe_stop_asserted
    assert "machine" in trace[safe].active_regions


# --- who is lit when -------------------------------------------------------


def test_the_watchers_are_lit_on_every_step():
    """The safety island and the safety MCU never stop watching."""
    for s in simulate():
        assert {"fsi", "smcu", "power"} <= set(s.active_regions), s.step


def test_the_stop_output_and_machine_light_only_for_the_stop():
    trace = simulate()
    for s in trace:
        assert ("safe-stop" in s.active_regions) == (s.phase in ("stop", "safe")), s.step
        assert ("machine" in s.active_regions) == (s.phase == "safe"), s.step


def test_each_pipeline_stage_lights_the_parts_it_runs_on():
    trace = simulate()
    lit = {p: set(trace[_first(trace, p)].active_regions) for p in PIPELINE}
    assert "camera" in lit["capture"] and not lit["capture"] & AI
    assert {"sensor-bridge", "connectx"} <= lit["ingest"]
    assert "ccplex" not in lit["ingest"], "RDMA ingest does not pass through the CPU complex"
    assert {"ccplex", "gpu"} <= lit["preprocess"] and {"ccplex", "gpu"} <= lit["infer"]
    assert "dgpu" in lit["render"]
    assert {"dgpu", "display"} <= lit["display"]


def test_the_bmc_is_never_part_of_the_stop():
    """It is lit when the system is managed (idle, and after the machine is
    safe) and dark while the stop is being decided and driven."""
    trace = simulate()
    for s in trace:
        if s.phase in ("hang", "detect", "stop"):
            assert "bmc" not in s.active_regions, s.step
    assert "bmc" in trace[-1].active_regions


def test_ai_stack_kinds_cover_the_processors_and_memory():
    assert {KIND[r] for r in AI} == set(AI_STACK_KINDS)
    assert AI == {"ccplex", "gpu", "memory", "dgpu"}
