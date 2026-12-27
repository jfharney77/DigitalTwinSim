"""The input-starved scenario: the render rate falls and the panel hides it.

What stays here is what must hold because the failure happened, and that
the happy path is the trace pinned below. The happy path was rebuilt on
5 December 2026 (DCI-020, ``trace_decision.json``): the two model run times
became NVIDIA's published GeForce RTX 5090 figures, and the digests were
re-taken then. The scenario was rebuilt with it, on the same costs.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.scenarios as scenarios_module
from app.anatomy import ANATOMY
from app.engine import (
    max_rendered_fps,
    MULTIPLIERS,
    OUTPUT_FRAME_PIXELS,
    PANEL_HZ,
    PANEL_PIXELS_PER_SECOND,
    SECOND_US,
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
    simulate_input_starved,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate_input_starved()
BY_PHASE = {s.phase: s for s in TRACE}

# sha256 of the happy-path trace at each reading level, re-taken on
# 2026-12-05 when the trace was rebuilt on NVIDIA's published model costs
# (DCI-020). Nothing about the failure scenario may move these.
HAPPY_DIGESTS = {
    1: "a4778d423ad3dd7aaa31e4d5b39f9056546dcce5b517cdf5b7b7659c709eebcf",
    2: "3735bccb2a412fd662079ea38a76dee2f726282277dd915bef989f731d39ade5",
    3: "8dd31d3be46f9c26ac0bcee7a9f0ee530f3f6887f1dd8df85c96562ce40da7b4",
    4: "b0d9e2749d69b0925752cb1a6bf60f04e1faf9c78d209f2064474b68da8323e4",
    5: "b1531f08bf544fc402dbb080691d20c2c1e8d99a19ca08bbc2688c49f4e1983e",
}

# Which illustrative scene each step plays (``engine.SCENE_RENDER_US_1080P``).
SCENES = {"steady": "standard", "heavier": "heavier", "ceiling": "heavy", "starved": "heaviest"}


def _digest(trace, level: int) -> str:
    body = json.dumps(
        [leveled(s, level).model_dump(by_alias=True) for s in trace],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(body.encode()).hexdigest()


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    """Byte-identical to the trace decided on 5 December 2026."""
    for level, digest in HAPPY_DIGESTS.items():
        assert _digest(simulate(), level) == digest, f"level {level}"


def test_the_default_request_is_the_happy_path():
    client = TestClient(api)
    plain = client.get("/api/pixels").json()
    named = client.get(f"/api/pixels?scenario={DEFAULT_SCENARIO_ID}").json()
    assert plain == named
    assert [s["phase"] for s in plain["trace"]] == [s.phase for s in simulate()]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_input_starved)
    assert [s.phase for s in TRACE] == PHASE_ORDER


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(scenarios_module, also_ban=("random",))


def test_it_starts_on_the_happy_paths_scene_with_dynamic_mode_on():
    """The happy path's fixed 4X leaves the panel 4 frames short. Dynamic
    mode, as this twin reads it, fills it with 5X from fewer rendered frames,
    so the scenario opens with a full panel and a lower input rate."""
    start = TRACE[0]
    display = next(s for s in simulate() if s.phase == "display")
    assert (display.frame_multiplier, display.frames_out, display.input_sample_hz) == (4, 236, 59)
    assert (start.frame_multiplier, start.frames_out, start.input_sample_hz) == (5, 240, 48)
    assert start.pixels_short_of_panel == 0 < display.pixels_short_of_panel
    # Same scene: the render time per frame is the happy path's.
    assert start.render_us // start.rendered_frames == display.render_us // display.rendered_frames


def test_the_scenario_ceiling_is_the_step_the_happy_path_ends_on():
    last = simulate()[-1]
    ceiling = BY_PHASE["ceiling"]
    for field in (
        "rendered_pixels", "upscaled_pixels", "generated_pixels",
        "displayed_pixels", "input_sample_hz", "displayed_hz",
        "frame_multiplier", "hold_back_ms", "pixels_short_of_panel",
    ):
        assert getattr(ceiling, field) == getattr(last, field), field


# --- what must hold because the render rate fell -----------------------------


def test_input_is_read_once_per_rendered_frame_on_every_step():
    """The scenario's invariant: no input read is ever generated."""
    for s in TRACE:
        assert s.input_sample_hz == s.rendered_frames, f"step {s.step}"
        assert s.input_interval_ms == round(1000 / s.rendered_frames, 3)


def test_the_pixel_ledger_sums_on_every_step():
    for s in TRACE:
        assert s.rendered_pixels + s.upscaled_pixels + s.generated_pixels == s.displayed_pixels
        assert s.pixels_unaccounted == 0
        assert s.displayed_pixels + s.pixels_short_of_panel == PANEL_PIXELS_PER_SECOND
        assert s.displayed_pixels == s.frames_out * OUTPUT_FRAME_PIXELS


def test_the_panel_holds_240_while_the_input_rate_falls():
    """The failure itself: two steps on which the displayed rate does not
    move and the input rate does, and a third on which the picture loses a
    twentieth while the input has lost far more."""
    held = [BY_PHASE[p] for p in ("steady", "heavier")]
    assert [s.displayed_hz for s in held] == [PANEL_HZ] * 2
    assert [s.pixels_short_of_panel for s in held] == [0, 0]
    assert [s.input_sample_hz for s in held] == [48, 40]
    assert [s.frame_multiplier for s in held] == [5, 6]
    assert [s.rendered_share_den for s in held] == [20, 24]
    holds = [s.hold_back_ms for s in held]
    assert holds == [16.667, 20.833]
    # Before Dynamic mode the same scene read input 59 times a second.
    assert next(s for s in simulate() if s.phase == "display").input_sample_hz == 59
    ceiling = BY_PHASE["ceiling"]
    assert (ceiling.displayed_hz, ceiling.input_sample_hz, ceiling.frame_multiplier) == (228, 38, 6)
    assert ceiling.pixels_short_of_panel == 12 * OUTPUT_FRAME_PIXELS == 99_532_800
    assert ceiling.hold_back_ms == 21.93


def test_the_input_rate_only_ever_falls():
    rates = [s.input_sample_hz for s in TRACE]
    assert rates == sorted(rates, reverse=True)
    assert len(set(rates)) == len(rates)


def test_when_the_multiplier_runs_out_the_shortfall_is_a_counted_row():
    last = BY_PHASE["starved"]
    assert last.frame_multiplier == max(MULTIPLIERS)
    assert last.frames_out == 174 < PANEL_HZ
    assert last.pixels_short_of_panel == (PANEL_HZ - last.frames_out) * OUTPUT_FRAME_PIXELS
    assert last.pixels_short_of_panel == 66 * OUTPUT_FRAME_PIXELS == 547_430_400
    assert last.input_sample_hz == 29


def test_no_step_spends_more_than_the_gpu_second():
    for s in TRACE:
        assert s.render_us + s.upscale_us + s.generate_us + s.unspent_us == SECOND_US
        assert s.unspent_us >= 0


def test_the_multiplier_is_the_smallest_that_fills_the_panel():
    """Dynamic mode, as this twin reads it: the smallest multiplier whose
    rendered frames fit in the GPU's second and fill the panel, rendering
    only the frames it needs; the highest multiplier and every frame that
    fits when none does. No step's frame rate is authored outside this rule."""
    for s in TRACE:
        scene = SCENES[s.phase]
        fits = {m: max_rendered_fps(scene, "performance", m, True, True) for m in MULTIPLIERS if m > 1}
        fills = [m for m, fps in fits.items() if fps * m >= PANEL_HZ]
        if fills:
            assert s.frame_multiplier == fills[0], s.phase
            assert s.rendered_frames * s.frame_multiplier == PANEL_HZ, s.phase
        else:
            assert s.frame_multiplier == max(MULTIPLIERS), s.phase
            assert s.rendered_frames == fits[max(MULTIPLIERS)], s.phase
    # The near miss that sends the heavier scene to 6X: 5X reaches 235.
    assert max_rendered_fps("heavier", "performance", 5, True, True) * 5 == 235


# --- the API -----------------------------------------------------------------


def test_the_scenario_is_listed_and_served():
    client = TestClient(api)
    listed = client.get("/api/scenarios").json()
    # The third entry is the fixed-share what-if (tests/test_fixed_share.py).
    assert [s["id"] for s in listed] == [DEFAULT_SCENARIO_ID, SCENARIO_ID, "fixed-share"]
    assert listed == [s.model_dump(by_alias=True) for s in SCENARIOS]
    body = client.get(f"/api/pixels?scenario={SCENARIO_ID}").json()
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][-1]["pixelsShortOfPanel"] == 547_430_400


def test_an_unknown_scenario_is_a_404():
    client = TestClient(api)
    assert client.get("/api/pixels?scenario=no-such-thing").status_code == 404


def test_the_scenario_says_what_is_sourced_and_cites_only_read_sources():
    assert "twin's reading" in SCENARIO.basis
    assert "NVIDIA" in SCENARIO.basis
    known = {s.url for s in ANATOMY.sources}
    assert SCENARIO.sources and {s.url for s in SCENARIO.sources} <= known


def test_the_prose_is_leveled_and_the_levels_differ():
    for s in TRACE:
        novice = leveled(s, 1).description
        expert = leveled(s, 5).description
        assert novice != s.description != expert
        assert len(novice) > len(expert), f"step {s.step}"
