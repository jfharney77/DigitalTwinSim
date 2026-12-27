"""Full-trace invariants for the NVIDIA Reflex click engine: assert over the
whole simulate() trace and the frame-loop model behind it, no HTTP layer. The
test names state the claims.

The hero counter is not authored. ``frame_timing`` runs a frame loop in each
mode, and these tests check both halves: the queue is empty with Reflex on,
and the same loop with Reflex off really does hold the frame. All figures
are multiples of 0.5 ms, so every figure is compared with ``==``.

Since December 5, 2026 (DCI-020) the click's latency is an interval on one
clock and not a sum of stage times: NVIDIA says the stages overlap, and the
tests below hold the trace to that.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CPU_BOUND,
    CPU_MS,
    CPU_OVERLAP_MS,
    DISPLAY_MS,
    DRIVER_GPU_LEAD_MS,
    FRAME_WARP_SHIPPING,
    GPU_BOUND,
    GPU_MS,
    PERIPHERAL_MS,
    SCANOUT_MS,
    STAGES,
    WARP_MS,
    aim_age_with_frame_warp,
    cpu_span,
    end_to_end,
    frame_timing,
    ledger,
    mode_rows,
    overlap_total,
    simulate,
    stage_sum,
)

#: The CPU side's clock span on the default machine: 2 + 2 + 1 less two
#: half-millisecond overlaps.
SPAN = cpu_span(2.0, 2.0, 1.0)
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
    assert SPAN == CPU_MS - CPU_OVERLAP_MS == 4.0
    off = frame_timing("off", SPAN, GPU_MS)
    assert off.queue == GPU_MS == 10.0
    assert off.back_pressure == GPU_MS - SPAN == 6.0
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
            assert s.cf_stage_ms == 16.0
        else:
            assert s.stage_ms == s.cf_stage_ms, s.step
    q = PHASE_ORDER.index("queue")
    for s in trace[:q]:
        assert s.click_age_ms == s.cf_click_age_ms
        assert (s.stage_start_ms, s.stage_end_ms) == (s.cf_stage_start_ms, s.cf_stage_end_ms)
    # At the hand-off the runs part by the wait; from GPU render on, by the
    # wait plus the head start a free GPU takes on the driver's last packets.
    assert trace[q].cf_click_age_ms - trace[q].click_age_ms == 16.0
    for s in trace[q + 1:]:
        assert s.cf_click_age_ms - s.click_age_ms == 16.0 + DRIVER_GPU_LEAD_MS == 16.5


def test_the_queue_line_is_back_pressure_plus_queue():
    for mode in ("off", "driver-ultra", "reflex"):
        row = ledger(mode)
        assert row["queue"] == row["_back_pressure"] + row["_queue"]


# --- the ledger -----------------------------------------------------------


def _union(spans) -> float:
    """Total clock time covered by a set of intervals."""
    covered, reach = 0.0, None
    for a, b in sorted(spans):
        if reach is None or a > reach:
            covered += b - a
            reach = b
        elif b > reach:
            covered += b - reach
            reach = b
    return covered


def test_latency_is_an_interval_on_one_clock_not_a_sum_of_stage_times():
    """The DCI-020 rebuild. End to end is the last stage's end less the first
    stage's start; it equals the time the stages cover between them (no gap,
    nothing counted twice); and the naive sum overshoots it by exactly the
    overlap. NVIDIA: "simply adding them together won't produce a correct
    latency sum"."""
    for mode, total, summed in (("reflex", 23.5, 25.0), ("off", 40.0, 41.0),
                                ("driver-ultra", 30.0, 31.0)):
        row = ledger(mode)
        spans = [row["_spans"][s] for s in STAGES]
        assert end_to_end(row) == spans[-1][1] - spans[0][0] == total, mode
        assert _union(spans) == end_to_end(row), mode
        assert stage_sum(row) == summed, mode
        assert stage_sum(row) > end_to_end(row), mode
        assert overlap_total(row) == stage_sum(row) - end_to_end(row), mode
    # Three half-millisecond overlaps with Reflex; without it the GPU is
    # busy when the frame arrives, so the third never happens.
    assert overlap_total(ledger("reflex")) == CPU_OVERLAP_MS + DRIVER_GPU_LEAD_MS == 1.5
    assert overlap_total(ledger("off")) == CPU_OVERLAP_MS == 1.0


def test_the_trace_reads_the_clock_and_carries_the_naive_sum_beside_it():
    trace = simulate()
    total = cf_total = 0.0
    age = cf_age = 0.0
    for s in trace:
        total += s.stage_ms
        cf_total += s.cf_stage_ms
        age = max(age, s.stage_end_ms)
        cf_age = max(cf_age, s.cf_stage_end_ms)
        assert s.stage_sum_ms == total and s.cf_stage_sum_ms == cf_total, s.step
        assert s.click_age_ms == age and s.cf_click_age_ms == cf_age, s.step
        assert s.stage_end_ms - s.stage_start_ms == s.stage_ms, s.step
        assert s.cf_stage_end_ms - s.cf_stage_start_ms == s.cf_stage_ms, s.step
        assert s.click_age_ms <= s.stage_sum_ms, s.step
    photons = _at("photons")
    assert photons.click_age_ms == end_to_end(ledger("reflex")) == 23.5
    assert photons.cf_click_age_ms == end_to_end(ledger("off")) == 40.0
    assert (photons.stage_sum_ms, photons.cf_stage_sum_ms) == (25.0, 41.0)


def test_the_overlaps_are_the_ones_nvidia_names_and_nowhere_else():
    """NVIDIA puts the overlap "between simulation and the GPU render being
    complete". Nothing overlaps at the mouse, the sample wait or the display."""
    got = {s.phase: (s.overlap_ms, s.cf_overlap_ms) for s in simulate()}
    assert got["submit"] == (0.5, 0.5)
    assert got["driver"] == (0.5, 0.5)
    assert got["render"] == (0.5, 0.0)
    for phase in ("idle", "peripheral", "sample", "simulate", "queue",
                  "scanout", "photons", "warp"):
        assert got[phase] == (0.0, 0.0), phase


def test_stages_start_and_finish_in_left_to_right_order():
    """NVIDIA: "while there is overlap between these stages, they do need to
    start and finish in left-to-right order". A stage of zero length (the
    empty queue) is a point and is left out."""
    for mode in ("reflex", "off", "driver-ultra"):
        for work in (GPU_BOUND, CPU_BOUND):
            row = ledger(mode, **work)
            spans = [row["_spans"][s] for s in STAGES if row[s] > 0]
            for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
                assert a0 <= b0 and a1 <= b1, (mode, spans)


def test_the_running_ages_are_the_ones_the_prose_quotes():
    got = {s.phase: (s.click_age_ms, s.cf_click_age_ms) for s in simulate()}
    assert got == {
        "idle": (0.0, 0.0), "peripheral": (1.5, 1.5), "sample": (6.5, 6.5),
        "simulate": (8.5, 8.5), "submit": (10.0, 10.0), "driver": (10.5, 10.5),
        "queue": (10.5, 26.5), "render": (20.0, 36.5), "scanout": (22.0, 38.5),
        "photons": (23.5, 40.0), "warp": (23.5, 40.0),
    }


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
    on = frame_timing("reflex", SPAN, GPU_MS)
    off = frame_timing("off", SPAN, GPU_MS)
    assert on.sleep == off.back_pressure == GPU_MS - SPAN
    assert on.sleep + SPAN == on.period
    assert off.sleep == 0
    for s in simulate():
        assert s.pacer_sleep_ms == on.sleep == 6.0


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
    assert on.frame_period_ms == off.frame_period_ms == 7.0
    assert on.frames_per_second == off.frames_per_second == 1000.0 / 7.0
    assert on.end_to_end_ms == 19.0 and on.stage_sum_ms == 20.5
    work = CPU_BOUND
    assert ledger("reflex", **work) == ledger("off", **work)


def test_the_driver_setting_removes_the_queue_but_not_the_back_pressure():
    """NVIDIA's own account of Ultra Low Latency, reproduced by the model."""
    ultra = ROWS["gpu-driver-ultra"]
    assert ultra.queue_ms == 0
    assert ultra.back_pressure_ms == GPU_MS - SPAN == 6.0
    assert ROWS["gpu-reflex"].end_to_end_ms < ultra.end_to_end_ms < ROWS["gpu-off"].end_to_end_ms
    assert (ROWS["gpu-off"].end_to_end_ms, ultra.end_to_end_ms,
            ROWS["gpu-reflex"].end_to_end_ms) == (40.0, 30.0, 23.5)


def test_mode_rows_match_the_trace_and_their_own_ledgers():
    trace = simulate()
    assert ROWS["gpu-reflex"].end_to_end_ms == trace[-1].click_age_ms
    assert ROWS["gpu-off"].end_to_end_ms == trace[-1].cf_click_age_ms
    assert ROWS["gpu-reflex"].saved_ms == 16.5
    assert ROWS["gpu-reflex"].stage_sum_ms == trace[-1].stage_sum_ms == 25.0
    for r in mode_rows():
        work = GPU_BOUND if r.bottleneck == "gpu-bound" else CPU_BOUND
        assert r.end_to_end_ms == end_to_end(ledger(r.mode, **work)), r.id
        assert r.stage_sum_ms - r.overlap_ms == r.end_to_end_ms, r.id
        assert r.cpu_ms == r.cpu_stage_sum_ms - CPU_OVERLAP_MS, r.id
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
    assert warp.click_age_ms == trace[-2].click_age_ms == 23.5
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
