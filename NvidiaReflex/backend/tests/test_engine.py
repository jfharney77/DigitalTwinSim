"""Full-trace invariants for the NVIDIA Reflex click engine: assert over the
whole simulate() trace and the frame-loop model behind it, no HTTP layer. The
test names state the claims.

The hero counter is not authored. ``frame_timing`` runs a frame loop in each
mode, and these tests check both halves: the queue is empty with Reflex on,
and the same loop with Reflex off really does hold the frame. All figures
are multiples of 0.5 ms, so every sum is compared with ``==``.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CPU_BOUND,
    CPU_MS,
    DISPLAY_MS,
    FRAME_WARP_SHIPPING,
    GPU_BOUND,
    GPU_MS,
    PERIPHERAL_MS,
    SCANOUT_MS,
    STAGES,
    WARP_MS,
    aim_age_with_frame_warp,
    end_to_end,
    frame_timing,
    ledger,
    mode_rows,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "peripheral", "sample", "simulate", "submit", "driver", "queue",
    "render", "scanout", "photons", "warp",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ROWS = {r.id: r for r in mode_rows()}


def _at(phase: str):
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)
    assert_deterministic(mode_rows)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_every_phase_is_one_step_and_the_ledger_stages_are_the_middle():
    trace = simulate()
    assert [s.phase for s in trace] == PHASE_ORDER
    assert tuple(PHASE_ORDER[1:-1]) == STAGES


# --- the one idea ---------------------------------------------------------


def test_the_click_never_waits_in_the_render_queue():
    """The hero counter: 0 on every step with Reflex on."""
    for s in simulate():
        assert s.ms_waiting_in_render_queue == 0, s.step
        assert s.ms_blocked_by_back_pressure == 0, s.step


def test_the_same_frame_loop_without_reflex_does_queue_the_frame():
    """The other half: the counterfactual is not zero, and it comes from the
    model, not from the trace's authoring."""
    off = frame_timing("off", CPU_MS, GPU_MS)
    assert off.queue == GPU_MS == 10.0
    assert off.back_pressure == GPU_MS - CPU_MS == 5.0
    trace = simulate()
    for s in trace:
        before = PHASE_ORDER.index(s.phase) < PHASE_ORDER.index("queue")
        assert s.cf_ms_waiting_in_render_queue == (0 if before else off.queue), s.step
        assert s.cf_ms_blocked_by_back_pressure == (0 if before else off.back_pressure), s.step


def test_the_render_queue_region_is_never_lit():
    """With Reflex on no step puts the frame in the queue, so the map never
    lights it, including on the hand-off step."""
    for s in simulate():
        assert "render-queue" not in s.active_regions, s.step
    assert {"driver", "gpu"} <= set(_at("queue").active_regions)


def test_the_ledgers_agree_until_the_hand_off_and_differ_only_there():
    trace = simulate()
    for s in trace:
        if s.phase == "queue":
            assert s.stage_ms == 0
            assert s.cf_stage_ms == 15.0
        else:
            assert s.stage_ms == s.cf_stage_ms, s.step
    q = PHASE_ORDER.index("queue")
    for s in trace[:q]:
        assert s.click_age_ms == s.cf_click_age_ms
    for s in trace[q:]:
        assert s.cf_click_age_ms - s.click_age_ms == 15.0


def test_the_queue_line_is_back_pressure_plus_queue():
    for mode in ("off", "driver-ultra", "reflex"):
        row = ledger(mode)
        assert row["queue"] == row["_back_pressure"] + row["_queue"]


# --- the ledger -----------------------------------------------------------


def test_the_ledger_sums_exactly_to_end_to_end_latency():
    """No tolerance: the running age is the sum of the stages so far, and the
    last stage closes on the model's end-to-end figure."""
    trace = simulate()
    age = cf_age = 0.0
    for s in trace:
        age += s.stage_ms
        cf_age += s.cf_stage_ms
        assert s.click_age_ms == age, s.step
        assert s.cf_click_age_ms == cf_age, s.step
    assert _at("photons").click_age_ms == end_to_end(ledger("reflex")) == 25.0
    assert _at("photons").cf_click_age_ms == end_to_end(ledger("off")) == 40.0


def test_the_stage_lines_are_the_ones_the_prose_quotes():
    got = {s.phase: s.stage_ms for s in simulate()}
    assert got == {
        "idle": 0.0, "peripheral": 1.5, "sample": 5.0, "simulate": 2.0,
        "submit": 2.0, "driver": 1.0, "queue": 0.0, "render": 10.0,
        "scanout": 2.0, "photons": 1.5, "warp": 0.0,
    }
    assert PERIPHERAL_MS + SCANOUT_MS + DISPLAY_MS == 5.0


def test_the_click_only_gets_older():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.click_age_ms >= a.click_age_ms
        assert b.cf_click_age_ms >= a.cf_click_age_ms


def test_the_sample_wait_is_half_a_frame_in_both_runs():
    """Reflex does not shorten the wait to be sampled: the game samples once
    per frame and the frame period is the same."""
    on, off = ledger("reflex"), ledger("off")
    assert on["sample"] == on["_period"] / 2 == 5.0
    assert off["sample"] == off["_period"] / 2 == 5.0


# --- the honest limits ----------------------------------------------------


def test_the_frame_rate_does_not_rise():
    for s in simulate():
        assert s.frames_per_second == s.cf_frames_per_second == 100.0
    gpu = [r for r in mode_rows() if r.bottleneck == "gpu-bound"]
    assert {r.frames_per_second for r in gpu} == {100.0}
    assert {r.frame_period_ms for r in gpu} == {GPU_MS}


def test_gpu_render_is_the_unique_longest_stage_and_reflex_leaves_it_alone():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    render = _at("render")
    assert render.cycle_cost == max(costs) and costs.count(max(costs)) == 1
    assert render.stage_ms == render.cf_stage_ms == GPU_MS
    assert render.stage_ms == max(s.stage_ms for s in trace)


def test_the_idle_time_is_moved_not_destroyed():
    """The CPU has g - c spare per frame either way. Without Reflex it is
    spent blocked after the sample; with Reflex it is the sleep before it."""
    on = frame_timing("reflex", CPU_MS, GPU_MS)
    off = frame_timing("off", CPU_MS, GPU_MS)
    assert on.sleep == off.back_pressure == GPU_MS - CPU_MS
    assert on.sleep + CPU_MS == on.period
    assert off.sleep == 0
    for s in simulate():
        assert s.pacer_sleep_ms == on.sleep == 5.0


def test_the_pacer_is_lit_while_the_click_waits_and_at_the_hand_off():
    assert "frame-pacer" in _at("sample").active_regions
    assert "frame-pacer" in _at("queue").active_regions
    for phase in ("simulate", "submit", "driver", "render"):
        assert "frame-pacer" not in _at(phase).active_regions


def test_reflex_saves_nothing_when_the_cpu_is_the_bottleneck():
    off, on = ROWS["cpu-off"], ROWS["cpu-reflex"]
    assert off.cpu_ms > off.gpu_ms
    assert off.queue_ms == off.back_pressure_ms == 0
    assert on.pacer_sleep_ms == 0
    assert on.end_to_end_ms == off.end_to_end_ms
    assert on.saved_ms == 0
    assert on.frames_per_second == off.frames_per_second == 125.0
    work = CPU_BOUND
    assert ledger("reflex", **work) == ledger("off", **work)


def test_the_driver_setting_removes_the_queue_but_not_the_back_pressure():
    """NVIDIA's own account of Ultra Low Latency, reproduced by the model."""
    ultra = ROWS["gpu-driver-ultra"]
    assert ultra.queue_ms == 0
    assert ultra.back_pressure_ms == GPU_MS - CPU_MS
    assert ROWS["gpu-reflex"].end_to_end_ms < ultra.end_to_end_ms < ROWS["gpu-off"].end_to_end_ms
    assert (ROWS["gpu-off"].end_to_end_ms, ultra.end_to_end_ms,
            ROWS["gpu-reflex"].end_to_end_ms) == (40.0, 30.0, 25.0)


def test_mode_rows_match_the_trace_and_their_own_ledgers():
    trace = simulate()
    assert ROWS["gpu-reflex"].end_to_end_ms == trace[-1].click_age_ms
    assert ROWS["gpu-off"].end_to_end_ms == trace[-1].cf_click_age_ms
    assert ROWS["gpu-reflex"].saved_ms == 15.0
    for r in mode_rows():
        work = GPU_BOUND if r.bottleneck == "gpu-bound" else CPU_BOUND
        assert r.end_to_end_ms == end_to_end(ledger(r.mode, **work)), r.id
        assert r.frames_per_second == 1000.0 / r.frame_period_ms
        assert r.saved_ms >= 0


@pytest.mark.parametrize("cpu,gpu", [(1.0, 10.0), (5.0, 10.0), (9.5, 10.0),
                                     (10.0, 10.0), (12.0, 4.0), (3.0, 3.5)])
def test_the_model_holds_for_other_machines(cpu, gpu):
    """Not a property of the one authored machine: for any CPU and GPU time
    Reflex leaves no queue and no back pressure, never changes the frame
    period, and never does worse than off."""
    on = frame_timing("reflex", cpu, gpu)
    off = frame_timing("off", cpu, gpu)
    ultra = frame_timing("driver-ultra", cpu, gpu)
    assert on.queue == 0 and on.back_pressure == 0
    assert on.period == off.period == ultra.period == max(cpu, gpu)
    assert on.sleep == max(0.0, gpu - cpu)
    assert ultra.queue == 0 and ultra.back_pressure == max(0.0, gpu - cpu)
    if cpu < gpu:
        assert off.queue == gpu and off.back_pressure == gpu - cpu
    else:
        assert off.queue == 0 and off.back_pressure == 0


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        frame_timing("turbo", 5.0, 10.0)


# --- Frame Warp -----------------------------------------------------------


def test_frame_warp_is_not_claimed_to_ship():
    assert FRAME_WARP_SHIPPING is False
    for s in simulate():
        assert s.frame_warp_shipping is False


def test_frame_warp_is_outside_the_ledger():
    """The epilogue adds nothing to either ledger, lights the warp block only
    there, and its figure is the model's arithmetic."""
    trace = simulate()
    warp = trace[-1]
    assert warp.phase == "warp"
    assert warp.stage_ms == warp.cf_stage_ms == 0
    assert warp.click_age_ms == trace[-2].click_age_ms == 25.0
    assert warp.aim_age_ms_with_frame_warp == aim_age_with_frame_warp()
    assert aim_age_with_frame_warp() == PERIPHERAL_MS + WARP_MS + SCANOUT_MS + DISPLAY_MS == 6.0
    for s in trace[:-1]:
        assert s.aim_age_ms_with_frame_warp is None
        assert "frame-warp" not in s.active_regions


def test_claims_and_status_are_labelled_in_the_prose():
    """Every level of the Frame Warp step says it was not released and whose
    the 75% is; the closing step labels the 50% as NVIDIA's."""
    from app.leveling import LEVELS, leveled_all

    for level in LEVELS:
        trace = leveled_all(simulate(), level)
        warp = trace[-1].description
        assert "2026" in warp, level
        # The date NVIDIA's own pages were last read, not only the reporting.
        assert "November" in warp, level
        assert any(w in warp.lower() for w in ("not released", "unreleased",
                                       "no game", "no shipping game", "could not yet use")), level
        for s in trace:
            if "75%" in s.description or "50%" in s.description:
                assert "NVIDIA" in s.description, (level, s.step)
