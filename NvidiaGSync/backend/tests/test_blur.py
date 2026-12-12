"""DCI-224: motion blur in pixels, and the cliff at the Pulsar floor.

The 960 px/s pan is illustrative; the figures pinned are that one formula over
the twin's own frames.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import blur
from app.anatomy import ANATOMY
from app.engine import (
    MAX_REFRESH_HZ,
    PULSAR_MAX_TICKS,
    PULSAR_MIN_HZ,
    SCAN_TICKS,
    TICKS_PER_SECOND,
    simulate,
    strobes,
)
from app.main import app
from app.scenarios import BLUR_CLIFF_PHASES, simulate_blur_cliff
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

BY_PHASE = {s.phase: s for s in simulate()}


def test_the_pulsar_phase():
    state = BY_PHASE["pulsar"]
    assert state.held_blur_px == 5.55
    assert state.blur_px == 1.3875
    held = [f.held_blur_px for f in state.frames]
    shown = [f.blur_px for f in state.frames]
    assert (min(held), max(held)) == (3.2, 9.6)
    assert (min(shown), max(shown)) == (0.8, 2.4)
    assert len(shown) == 16


def test_the_floor_is_as_sharp_as_holding_at_the_ceiling():
    floor = TICKS_PER_SECOND / PULSAR_MIN_HZ
    at_floor = blur.blur_px(floor, strobes(int(floor)))
    ceiling = blur.blur_px(TICKS_PER_SECOND / MAX_REFRESH_HZ, False)
    assert round(at_floor, 3) == round(ceiling, 3) == 2.667


def test_one_frame_rate_step_under_the_floor():
    under = TICKS_PER_SECOND / 89
    assert not strobes(round(under))
    assert round(blur.blur_px(under, False), 2) == 10.79


def test_the_slow_frames_are_all_held():
    low = BY_PHASE["low"]
    assert not any(f.strobed for f in low.frames)
    assert low.blur_px == low.held_blur_px
    assert (min(f.blur_px for f in low.frames), max(f.blur_px for f in low.frames)) == (22.0, 38.4)


def test_a_quarter_pulse_is_four_times_the_rate_at_every_interval():
    for interval in range(SCAN_TICKS, PULSAR_MAX_TICKS + 1):
        strobed = blur.equivalent_hold_hz(interval, True)
        held = blur.equivalent_hold_hz(interval, False)
        assert abs(strobed - 4 * held) < 1e-9, interval
        assert blur.blur_px(interval, True) == blur.blur_px(interval / 4, False)


def test_only_strobes_decides():
    for trace in (simulate(), simulate_blur_cliff()):
        for state in trace:
            for f in state.frames:
                assert f.strobed == (
                    state.pulsar_enabled and strobes(f.variable_interval_ticks)
                )


def test_the_cliff():
    trace = simulate_blur_cliff()
    assert_trace_invariants(trace, TraceProfile(phases=BLUR_CLIFF_PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate_blur_cliff)
    by_phase = {s.phase: s for s in trace}
    straddle = [f.blur_px for f in by_phase["straddle"].frames]
    assert straddle == [2.6, 10.933] * 8
    assert {f.blur_px for f in by_phase["sharp"].frames} == {2.6}
    assert {f.blur_px for f in by_phase["smeared"].frames} == {10.933}
    assert straddle[1] / straddle[0] > 4


def test_the_copy_and_the_requests():
    assert_engine_is_pure(blur, also_ban=("random",))
    client = TestClient(app)
    model = client.get("/api/blur").json()
    assert model["speedPxPerS"] == 960
    assert "illustrative" in model["note"]
    assert "response time" in model["limits"]
    for level in range(1, 6):
        body = client.get(f"/api/frames?scenario=blur-cliff&level={level}").json()
        assert [s["phase"] for s in body["trace"]] == BLUR_CLIFF_PHASES
