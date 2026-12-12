"""DCI-190: the part of a frame that does not shrink with resolution.

The fixed share is illustrative. What is pinned here is that it is off by
default (every current number reproduced), that the engine computes the
table, and that the GPU-time ledger closes at any share.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    FIXED_SHARE,
    FIXED_SHARE_STEPS,
    OUTPUT_FRAME_PIXELS,
    PANEL_HZ,
    REFERENCE_RENDER_PIXELS,
    SCENE_RENDER_US_1080P,
    SECOND_US,
    SR_SCALES,
    UPSCALE_US_PER_FRAME,
    fixed_share_table,
    max_rendered_fps,
    mode_table,
    render_size,
    render_us,
    render_us_per_frame,
    run_steps,
    simulate,
    speedup_vs_native,
)
from app.main import app
from app.scenarios import FIXED_SHARE_PHASES, simulate_fixed_share
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

SHARES = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)


def test_the_default_is_the_linear_model():
    assert FIXED_SHARE == 0
    for scene, c1 in SCENE_RENDER_US_1080P.items():
        for mode in SR_SCALES:
            w, h = render_size(mode)
            assert render_us(scene, w * h) * REFERENCE_RENDER_PIXELS == c1 * w * h
    assert render_us_per_frame("standard", 3840, 2160) == 50_000
    assert render_us_per_frame("standard", 1920, 1080) == 12_500
    assert simulate()[0].cf_native_fps == 20


def test_the_table():
    """The spec's table, computed by the engine from its own constants."""
    want = {
        # share: native ms, quality, performance, ultra
        0.0: (50.0, 2.15, 3.69, 7.57),
        0.2: (42.5, 1.99, 3.14, 5.32),
        0.4: (35.0, 1.81, 2.58, 3.73),
        0.6: (27.5, 1.58, 2.03, 2.55),
    }
    for column in fixed_share_table():
        ms, quality, performance, ultra = want[column.fixed_share]
        rows = {r.id: r.speedup_vs_native for r in column.rows}
        assert column.native_ms == ms
        assert rows == {
            "native": 1.0, "quality": quality,
            "performance": performance, "ultra-performance": ultra,
        }, column.fixed_share
    assert [c.native_fps for c in fixed_share_table()] == [20.0, 23.5, 28.6, 36.4]
    assert [c.fixed_share for c in fixed_share_table()] == list(FIXED_SHARE_STEPS)


def test_the_heavy_scene():
    assert speedup_vs_native("heavy", "performance", 0.0) == 3.80
    assert speedup_vs_native("heavy", "performance", 0.4) == 2.66


def test_the_1080p_anchor_does_not_move():
    """Performance mode's own frame costs the same at every share, so only
    the native comparison moves."""
    for f in SHARES:
        assert render_us_per_frame("standard", 1920, 1080, f) == 12_500
        assert max_rendered_fps("standard", "performance", 1, True, False, f) == 73
        assert max_rendered_fps("standard", "performance", 4, True, True, f) == 59
        assert max_rendered_fps("heavy", "performance", 6, True, True, f) == 38


def test_at_a_fully_fixed_cost_upscaling_only_adds_the_models_time():
    c1 = SCENE_RENDER_US_1080P["standard"]
    for mode in ("quality", "performance", "ultra-performance"):
        limit = c1 / (c1 + UPSCALE_US_PER_FRAME)
        assert speedup_vs_native("standard", mode, 1.0) == round(limit, 2) < 1
        values = [speedup_vs_native("standard", mode, f) for f in SHARES]
        assert values == sorted(values, reverse=True)


def test_the_gpu_time_ledger_sums_at_every_share_and_setting():
    # Quality and Ultra Performance do not land on whole microseconds under
    # the linear model and no trace has ever played them.
    for f in SHARES:
        for scene in SCENE_RENDER_US_1080P:
            for mode in ("native", "performance"):
                for mult in (1, 2, 4, 6):
                    upscaling = mode != "native"
                    # Never more frames than the panel has slots for.
                    fps = min(
                        max_rendered_fps(scene, mode, mult, upscaling, mult > 1, f),
                        PANEL_HZ // mult,
                    )
                    (s,) = run_steps([dict(
                        phase="share-0", label="x", description="x",
                        scene=scene, mode=mode, fps=fps, mult=mult,
                        upscaling=upscaling, generating=mult > 1,
                        paced=False, on_panel=True, duration=1, cost=1,
                        fixed_share=f,
                    )])
                    assert s.render_us + s.upscale_us + s.generate_us + s.unspent_us == SECOND_US
                    assert s.unspent_us >= 0


def test_a_share_outside_the_frame_is_refused():
    with pytest.raises(ValueError):
        render_us("standard", OUTPUT_FRAME_PIXELS, 1.5)


def test_the_mode_table_carries_no_new_field():
    assert "speedupVsNative" not in mode_table()[0].model_dump(by_alias=True)


def test_the_what_if_trace():
    trace = simulate_fixed_share()
    assert_trace_invariants(trace, TraceProfile(phases=FIXED_SHARE_PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate_fixed_share)
    assert [s.cf_native_fps for s in trace] == [20.0, SECOND_US / 42_500, SECOND_US / 35_000, SECOND_US / 27_500]
    assert {(s.rendered_frames, s.displayed_pixels, s.unspent_us) for s in trace} == {
        (73, 73 * OUTPUT_FRAME_PIXELS, SECOND_US - 73 * 13_550)
    }
    assert all("illustrative" in s.label for s in trace)


def test_the_requests():
    client = TestClient(app)
    body = client.get("/api/fixedshare").json()
    assert "illustrative" in body["basis"]
    assert body["columns"][2]["rows"][2]["speedupVsNative"] == 2.58
    for level in range(1, 6):
        r = client.get(f"/api/pixels?scenario=fixed-share&level={level}")
        assert r.status_code == 200 and len(r.json()["trace"]) == 4
    assert "fixed-share" in [s["id"] for s in client.get("/api/scenarios").json()]
