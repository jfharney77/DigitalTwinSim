"""Full-trace invariants for the DLSS pixel-ledger engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims.

A note on what can fail here. A step authors only the scene, the render mode,
the rendered frame rate, the multiplier and which stages are running; the
pixel, frame, latency and GPU-time figures are computed. The tests recompute
them independently from the resolution, the refresh rate and the map, and
check both halves of the hero counter: that 1/16 is reached, and that the
same model with DLSS off gives 1/1.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    COST_ROW_GPU,
    GENERATE_MODEL_VRAM_MB,
    MULTIPLIERS,
    NVIDIA_FG_US_4K_RTX_5090,
    NVIDIA_SR_US_PRESET_M_4K_RTX_5090,
    UPSCALE_US_PER_FRAME,
    frame_us,
    generate_us_per_frame,
    max_rendered_fps,
    NVIDIA_GENERATED_OF,
    NVIDIA_GENERATED_OF_6X,
    OUTPUT_FRAME_PIXELS,
    OUTPUT_HEIGHT_PX,
    OUTPUT_WIDTH_PX,
    PANEL_HZ,
    PANEL_PIXELS_PER_SECOND,
    SCENE_RENDER_US_1080P,
    SECOND_US,
    SR_SCALES,
    UPSCALE_MODEL_VRAM_MB,
    hold_back_intervals,
    mode_table,
    native_fps,
    pixel_ledger,
    render_size,
    render_us_per_frame,
    share,
    simulate,
)
from app.leveling import leveled
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "native", "render", "upscale", "generate", "pace", "display", "latency",
    "cost", "shift",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
TRACE = simulate()
BY_PHASE = {s.phase: s for s in TRACE}


def _area(kind: str) -> float:
    return sum(r.w * r.h for r in ANATOMY.regions if r.kind == kind)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_one_step_per_phase():
    assert [s.phase for s in TRACE] == PHASE_ORDER


# --- the pixel ledger --------------------------------------------------------


def test_the_panel_arithmetic():
    assert OUTPUT_FRAME_PIXELS == 3840 * 2160 == 8_294_400
    assert PANEL_PIXELS_PER_SECOND == 8_294_400 * 240 == 1_990_656_000


def test_the_ledger_closes_exactly_on_every_step():
    """rendered + upscaled + generated == displayed, to the pixel."""
    for s in TRACE:
        assert s.rendered_pixels + s.upscaled_pixels + s.generated_pixels == s.displayed_pixels, s.step
        assert s.pixels_unaccounted == 0, s.step


def test_every_ledger_term_is_recomputed_from_resolution_and_frame_counts():
    for s in TRACE:
        per_frame = s.render_width_px * s.render_height_px
        out = OUTPUT_FRAME_PIXELS if s.upscaling else per_frame
        assert s.rendered_pixels == s.rendered_frames * per_frame, s.step
        assert s.upscaled_pixels == s.rendered_frames * (out - per_frame), s.step
        assert s.generated_pixels == s.generated_frames * out, s.step
        assert s.frames_out == s.rendered_frames + s.generated_frames, s.step
        assert s.displayed_pixels == s.frames_out * out, s.step
        assert (s.generated_frames > 0) == s.generating, s.step
        assert (s.upscaled_pixels > 0) == s.upscaling, s.step


def test_the_pipeline_comes_within_frames_of_the_panel_and_counts_the_rest():
    """At NVIDIA's model costs the trace no longer fills the panel: 4 frames
    short at 4X, 12 at 6X. The shortfall is a counted row, never hidden."""
    for s in TRACE:
        assert s.panel_pixels_per_second == PANEL_PIXELS_PER_SECOND
        assert s.pixels_short_of_panel == PANEL_PIXELS_PER_SECOND - s.displayed_pixels
        assert s.displayed_pixels + s.pixels_short_of_panel == 1_990_656_000
        assert s.pixels_short_of_panel > 0, s.step
        assert s.pixels_short_of_panel % OUTPUT_FRAME_PIXELS == 0 or not s.upscaling
    four = [s for s in TRACE if s.generating and s.frame_multiplier == 4]
    assert {s.pixels_short_of_panel for s in four} == {4 * OUTPUT_FRAME_PIXELS} == {33_177_600}
    assert BY_PHASE["shift"].pixels_short_of_panel == 12 * OUTPUT_FRAME_PIXELS == 99_532_800
    shorts = [s.pixels_short_of_panel for s in TRACE[1:8]]
    assert shorts == sorted(shorts, reverse=True)


def test_the_headline_numbers():
    g = BY_PHASE["generate"]
    assert (g.rendered_pixels, g.upscaled_pixels, g.generated_pixels) == (
        122_342_400, 367_027_200, 1_468_108_800,
    )
    assert g.displayed_pixels == 1_957_478_400
    six = BY_PHASE["shift"]
    assert (six.rendered_pixels, six.upscaled_pixels, six.generated_pixels) == (
        78_796_800, 236_390_400, 1_575_936_000,
    )
    assert six.displayed_pixels == 1_891_123_200


# --- the hero counter, both halves -------------------------------------------


def test_rendered_share_is_the_ledger_ratio_in_lowest_terms():
    for s in TRACE:
        frac = Fraction(s.rendered_pixels, s.displayed_pixels)
        assert (s.rendered_share_num, s.rendered_share_den) == (frac.numerator, frac.denominator), s.step
        assert s.rendered_pixel_share == frac.numerator / frac.denominator
        assert s.pixel_multiple == s.displayed_pixels / s.rendered_pixels


def test_the_share_falls_one_quarter_at_a_time_to_one_sixteenth():
    shares = [Fraction(s.rendered_share_num, s.rendered_share_den) for s in TRACE]
    assert shares[:4] == [Fraction(1), Fraction(1), Fraction(1, 4), Fraction(1, 16)]
    assert all(x == Fraction(1, 16) for x in shares[3:8])
    assert shares[8] == Fraction(1, 24)
    assert shares == sorted(shares, reverse=True)


def test_one_sixteenth_is_scale_squared_over_multiplier():
    """The two factors, separately: a quarter of the pixels (0.5 per axis,
    squared) in a quarter of the frames."""
    num, den = SR_SCALES["performance"]
    per_frame = Fraction(num, den) ** 2
    assert per_frame == Fraction(1, 4)
    for s in TRACE:
        expected = Fraction(s.render_width_px * s.render_height_px, OUTPUT_FRAME_PIXELS) if s.upscaling else Fraction(1)
        if s.generating:
            expected /= s.frame_multiplier
        assert Fraction(s.rendered_share_num, s.rendered_share_den) == expected, s.step


def test_the_ledger_reproduces_nvidias_fifteen_of_sixteen():
    g = BY_PHASE["generate"]
    inferred = g.upscaled_pixels + g.generated_pixels
    assert Fraction(inferred, g.displayed_pixels) == Fraction(*NVIDIA_GENERATED_OF)
    assert g.frame_multiplier == 4 and (g.render_width_px, g.render_height_px) == (1920, 1080)


def test_the_ledger_reproduces_nvidias_twenty_three_of_twenty_four():
    """NVIDIA's statement about DLSS 4.5 (its DLSS 5 pages): AI draws 23 out
    of every 24 pixels. Performance mode at 6X is the arithmetic."""
    s = BY_PHASE["shift"]
    inferred = s.upscaled_pixels + s.generated_pixels
    assert Fraction(inferred, s.displayed_pixels) == Fraction(*NVIDIA_GENERATED_OF_6X)
    assert s.frame_multiplier == 6 and (s.render_width_px, s.render_height_px) == (1920, 1080)
    assert "23 out of every 24" in s.description and "NVIDIA" in s.description


def test_sr_scales_are_the_programming_guides_scaling_ratios():
    """NVIDIA's DLSS programming guide: scaling ratio 1.5 Quality, 2.0
    Performance, 3.0 Ultra Performance (Balanced, 1.724, is not exact at 4K
    and stays out of the ledger)."""
    assert SR_SCALES["quality"] == (2, 3)
    assert SR_SCALES["performance"] == (1, 2)
    assert SR_SCALES["ultra-performance"] == (1, 3)
    assert "balanced" not in SR_SCALES


def test_the_hold_back_ordering_is_attributed_to_nvidias_guide():
    text = BY_PHASE["latency"].description
    assert "held back" in text and "programming guide" in text
    assert "twin's arithmetic" in text


def test_with_dlss_off_the_same_model_renders_every_displayed_pixel():
    """The other half: the counter is not 1/16 by construction. Turn the
    stages off in the same ledger function and it is 1/1."""
    native = BY_PHASE["native"]
    assert (native.rendered_share_num, native.rendered_share_den) == (1, 1)
    assert native.upscaled_pixels == 0 and native.generated_pixels == 0
    assert (native.render_width_px, native.render_height_px) == (OUTPUT_WIDTH_PX, OUTPUT_HEIGHT_PX)
    off = pixel_ledger(1920, 1080, 60, 4, upscaling=False, generating=False)
    assert share(off["rendered"], off["displayed"]) == (1, 1)
    sr_only = pixel_ledger(1920, 1080, 60, 4, upscaling=True, generating=False)
    assert share(sr_only["rendered"], sr_only["displayed"]) == (1, 4)
    fg_only = pixel_ledger(3840, 2160, 60, 4, upscaling=True, generating=True)
    assert share(fg_only["rendered"], fg_only["displayed"]) == (1, 4)
    assert fg_only["upscaled"] == 0


def test_the_ledger_matches_the_strip_drawn_on_the_map():
    """Engine and geometry agree: 1 : 3 : 12 in pixels and in drawn area."""
    g = BY_PHASE["generate"]
    r, u, gen = _area("rendered"), _area("upscaled"), _area("generated")
    assert Fraction(g.upscaled_pixels, g.rendered_pixels) == Fraction(u / r).limit_denominator(100) == 3
    assert Fraction(g.generated_pixels, g.rendered_pixels) == Fraction(gen / r).limit_denominator(100) == 12
    drawn_generated = sum(r_.kind == "generated" for r_ in ANATOMY.regions)
    assert drawn_generated == g.frame_multiplier - 1


# --- frames and pacing -------------------------------------------------------


def test_frames_never_exceed_the_panels_slots_and_the_gap_is_stated():
    for s in TRACE:
        assert s.display_slots == PANEL_HZ
        assert s.slots_per_frame * s.frames_out == pytest.approx(PANEL_HZ), s.step
        assert s.frames_out <= PANEL_HZ, s.step
        if s.generating:
            assert s.generated_frames == s.rendered_frames * (s.frame_multiplier - 1)
    assert BY_PHASE["native"].slots_per_frame == 12
    assert BY_PHASE["upscale"].slots_per_frame == 4
    assert (BY_PHASE["display"].rendered_frames, BY_PHASE["display"].generated_frames,
            BY_PHASE["display"].frames_out) == (59, 177, 236)
    for phase in ("pace", "display"):
        assert "236" in BY_PHASE[phase].description and "240" in BY_PHASE[phase].description


# --- the model costs are NVIDIA's, and nothing is tuned around them ----------


def test_the_model_costs_are_nvidias_rtx_5090_rows_at_4k():
    """DLSS programming guide 310.6.0 (Preset M, 3840x2160, RTX 5090: 1.05
    ms) and DLSS Frame Generation programming guide 310.7.0 (RTX 5090, 4k:
    2x 1.72 ms, 4x 3.32 ms), both re-read on 5 December 2026."""
    assert UPSCALE_US_PER_FRAME == NVIDIA_SR_US_PRESET_M_4K_RTX_5090 == 1_050
    assert NVIDIA_FG_US_4K_RTX_5090 == {2: 1_720, 4: 3_320}
    for mult, us in NVIDIA_FG_US_4K_RTX_5090.items():
        assert generate_us_per_frame(mult) == us
    # The multipliers NVIDIA does not publish lie on the line through its two.
    assert [generate_us_per_frame(m) for m in (3, 5, 6)] == [2_520, 4_120, 4_920]
    assert COST_ROW_GPU == "GeForce RTX 5090"
    for s in TRACE:
        if s.upscaling:
            assert s.upscale_us == s.rendered_frames * 1_050, s.step
        if s.generating:
            assert s.generate_us == s.rendered_frames * generate_us_per_frame(s.frame_multiplier), s.step
    assert BY_PHASE["generate"].generate_us == 59 * 3_320 == 195_880


def test_once_generation_runs_the_rendered_rate_is_the_most_that_fits():
    """No frame rate is authored to look round. With the models' time in the
    second, one more rendered frame would not fit."""
    for s in TRACE:
        if not s.generating:
            continue
        scene = "heavy" if s.phase == "shift" else "standard"
        fits = max_rendered_fps(scene, "performance", s.frame_multiplier, True, True)
        assert s.rendered_frames == fits, s.step
        per_frame = frame_us(scene, "performance", s.frame_multiplier, True, True)
        assert s.unspent_us < per_frame, s.step
    assert frame_us("standard", "performance", 4, True, True) == 16_870
    assert max_rendered_fps("standard", "performance", 4, True, True) == 59
    assert 60 * 16_870 > SECOND_US
    assert max_rendered_fps("heavy", "performance", 6, True, True) == 38
    # The scene costs were left alone.
    assert SCENE_RENDER_US_1080P == {
        "standard": 12_500, "heavy": 20_000, "heavier": 16_000, "heaviest": 28_000,
    }


def test_the_model_costs_are_named_as_nvidias_on_the_steps_that_use_them():
    for phase in ("generate", "cost"):
        for level in (2, 3, 4):
            text = leveled(BY_PHASE[phase], level).description
            assert "3.32" in text or "3,320" in text, (phase, level)
            assert "RTX 5090" in text and "NVIDIA" in text, (phase, level)
    for level in (1, 2, 3, 4):
        text = leveled(BY_PHASE["shift"], level).description
        assert "NVIDIA publishes" in text, level


def test_stages_switch_on_in_order_and_stay_on():
    flags = [(s.upscaling, s.generating, s.paced) for s in TRACE[1:]]
    for a, b in zip(flags, flags[1:]):
        assert all(y >= x for x, y in zip(a, b))
    first = {name: next(i for i, s in enumerate(TRACE) if getattr(s, name) and s.phase != "native")
             for name in ("upscaling", "generating", "paced")}
    assert first["upscaling"] < first["generating"] < first["paced"]
    assert TRACE[first["paced"]].phase == "pace"
    on_panel = [s.phase for s in TRACE if s.on_panel]
    assert on_panel == ["native", "display", "latency", "cost", "shift"]


def test_pacing_changes_no_pixel():
    a, b = BY_PHASE["generate"], BY_PHASE["pace"]
    for f in ("rendered_pixels", "upscaled_pixels", "generated_pixels", "displayed_pixels"):
        assert getattr(a, f) == getattr(b, f)
    assert not a.paced and b.paced
    assert "flip-meter" in b.active_regions and "flip-meter" not in a.active_regions


# --- the honest cost: latency ------------------------------------------------


def test_input_is_sampled_at_the_rendered_rate_never_the_displayed_rate():
    for s in TRACE:
        assert s.input_sample_hz == s.rendered_frames, s.step
        assert s.displayed_hz == s.frames_out, s.step
        assert s.input_interval_ms == pytest.approx(1000 / s.rendered_frames, abs=1e-3)
        assert s.display_interval_ms == pytest.approx(1000 / s.frames_out, abs=1e-3)
        if s.generating:
            assert s.displayed_hz == s.frame_multiplier * s.input_sample_hz, s.step
            assert s.input_sample_hz < s.displayed_hz
        else:
            assert s.input_sample_hz == s.displayed_hz, s.step
    lat = BY_PHASE["latency"]
    assert (lat.input_sample_hz, lat.displayed_hz) == (59, 236)
    assert (lat.input_interval_ms, lat.display_interval_ms) == (16.949, 4.237)


def test_the_counterfactual_input_interval_is_the_display_interval():
    """Had every displayed frame been rendered, input would be read once per
    displayed frame."""
    for s in TRACE:
        assert s.cf_input_interval_ms == s.display_interval_ms, s.step
        if s.generating:
            assert s.input_interval_ms == pytest.approx(
                s.frame_multiplier * s.cf_input_interval_ms, abs=2e-3
            )


def test_hold_back_is_multiplier_minus_one_display_intervals():
    for s in TRACE:
        expected = s.frame_multiplier - 1 if s.generating else 0
        assert s.hold_back_intervals == expected, s.step
        assert s.hold_back_ms == pytest.approx(expected * 1000 / s.frames_out, abs=1e-3)
        assert s.hold_back_ms < s.input_interval_ms or not s.generating
    assert BY_PHASE["latency"].hold_back_ms == 12.712
    assert BY_PHASE["shift"].hold_back_ms == 21.93
    assert [hold_back_intervals(m, True) for m in MULTIPLIERS] == [0, 1, 2, 3, 4, 5]
    assert all(hold_back_intervals(m, False) == 0 for m in MULTIPLIERS)


def test_the_input_sample_region_is_lit_only_with_the_rendered_frame_it_reaches():
    for s in TRACE:
        if "sample-tick" in s.active_regions:
            assert "px-rendered" in s.active_regions, s.step
    lat = BY_PHASE["latency"]
    assert {"input", "game", "sample-tick"} <= set(lat.active_regions)
    assert not {"sr-model", "fg-model", "renderer"} & set(lat.active_regions)


def test_latency_is_the_unique_longest_stage():
    costs = [s.cycle_cost for s in TRACE]
    assert costs.count(max(costs)) == 1
    assert TRACE[costs.index(max(costs))].phase == "latency"


# --- the honest cost: GPU time and memory ------------------------------------


def test_the_gpu_second_is_fully_accounted_on_every_step():
    for s in TRACE:
        assert s.render_us + s.upscale_us + s.generate_us + s.unspent_us == SECOND_US, s.step
        assert s.unspent_us >= 0
        assert (s.upscale_us > 0) == s.upscaling and (s.generate_us > 0) == s.generating


def test_render_time_is_frames_times_the_scene_cost():
    for s in TRACE:
        scene = "heavy" if s.phase == "shift" else "standard"
        per_frame = render_us_per_frame(scene, s.render_width_px, s.render_height_px)
        assert s.render_us == s.rendered_frames * per_frame, s.step
    assert render_us_per_frame("standard", 1920, 1080) == SCENE_RENDER_US_1080P["standard"]
    assert render_us_per_frame("standard", 3840, 2160) == 4 * SCENE_RENDER_US_1080P["standard"]


def test_native_rendering_spends_the_whole_second_on_twenty_frames():
    native = BY_PHASE["native"]
    assert native.rendered_frames == 20 == native_fps("standard")
    assert native.render_us == SECOND_US and native.unspent_us == 0
    assert native.cf_native_fps == 20 and native.frame_rate_multiple == 1


def test_the_frame_rate_multiple_is_smaller_than_the_pixel_multiple():
    """The models are not free: the renderer shades fewer pixels a second
    than it did natively, so frames multiply by less than pixels do."""
    native = BY_PHASE["native"]
    for phase, frames, pixels in (("display", 11.8, 16.0), ("shift", 18.24, 24.0)):
        s = BY_PHASE[phase]
        assert s.frame_rate_multiple == frames == pytest.approx(s.frames_out / s.cf_native_fps)
        assert s.pixel_multiple == pixels
        assert s.frame_rate_multiple < s.pixel_multiple
    d = BY_PHASE["display"]
    assert d.rendered_pixels < native.rendered_pixels
    assert Fraction(d.rendered_pixels, native.rendered_pixels) == Fraction(d.render_us, SECOND_US)
    assert BY_PHASE["shift"].cf_native_fps == 12.5 == native_fps("heavy")


def test_model_memory_follows_the_models_running():
    for s in TRACE:
        expected = (UPSCALE_MODEL_VRAM_MB if s.upscaling else 0) + (
            GENERATE_MODEL_VRAM_MB if s.generating else 0
        )
        assert s.model_vram_mb == expected, s.step
    assert BY_PHASE["native"].model_vram_mb == 0
    # NVIDIA's approximate 4K figures: 456 MB (SR Preset M) + 598 MB (FG).
    assert (UPSCALE_MODEL_VRAM_MB, GENERATE_MODEL_VRAM_MB) == (456, 598)
    assert BY_PHASE["cost"].model_vram_mb == 1054
    cost = BY_PHASE["cost"]
    assert set(cost.active_regions) == {"renderer", "sr-model", "fg-model", "tensor-cores", "vram"}


# --- the shift to 6X ---------------------------------------------------------


def test_the_shift_nearly_holds_the_displayed_rate_and_moves_every_cost():
    before, after = BY_PHASE["cost"], BY_PHASE["shift"]
    assert (before.displayed_hz, after.displayed_hz) == (236, 228)
    # The picture loses 8 frames in 236; the input loses 21 reads in 59.
    assert Fraction(8, 236) < Fraction(1, 25) and Fraction(21, 59) > Fraction(1, 3)
    assert (before.frame_multiplier, after.frame_multiplier) == (4, 6)
    assert (after.rendered_frames, after.generated_frames) == (38, 190)
    assert after.rendered_pixel_share < before.rendered_pixel_share
    assert after.input_sample_hz < before.input_sample_hz
    assert after.hold_back_ms > before.hold_back_ms
    assert after.rendered_pixels < before.rendered_pixels


# --- lit regions -------------------------------------------------------------


def test_ledger_regions_light_only_when_their_column_is_nonzero():
    for s in TRACE:
        lit = {BY_ID[r].kind for r in s.active_regions}
        if "upscaled" in lit:
            assert s.upscaled_pixels > 0, s.step
        if "generated" in lit:
            assert s.generated_pixels > 0, s.step
        if "model" in lit:
            assert s.upscaling, s.step
        if "fg-model" in s.active_regions:
            assert s.generating, s.step
    assert len(BY_PHASE["shift"].active_regions) == len(ANATOMY.regions)
    assert set(BY_PHASE["display"].active_regions) == set(BY_ID)


def test_the_panel_is_lit_only_when_frames_reach_it():
    for s in TRACE:
        if s.phase in ("latency", "cost"):
            continue
        assert ("panel" in s.active_regions) == s.on_panel, s.step


# --- the mode table ----------------------------------------------------------


def test_every_mode_row_sums_to_the_panel():
    rows = mode_table()
    assert [r.id for r in rows] == [
        "native", "quality", "performance", "performance-2x", "performance-4x",
        "performance-6x", "ultra-6x",
    ]
    for r in rows:
        assert r.rendered_pixels + r.upscaled_pixels + r.generated_pixels == r.displayed_pixels == PANEL_PIXELS_PER_SECOND, r.id
        assert r.rendered_frames * r.frame_multiplier == PANEL_HZ, r.id
        frac = Fraction(r.rendered_pixels, r.displayed_pixels)
        assert (r.share_num, r.share_den) == (frac.numerator, frac.denominator), r.id
        assert r.input_sample_hz == r.rendered_frames
    shares = {r.id: (r.share_num, r.share_den) for r in rows}
    assert shares == {
        "native": (1, 1), "quality": (4, 9), "performance": (1, 4),
        "performance-2x": (1, 8), "performance-4x": (1, 16),
        "performance-6x": (1, 24), "ultra-6x": (1, 54),
    }


def test_mode_rows_are_what_filling_the_panel_asks_and_the_trace_falls_short_of_them():
    """The table is the requirement (60 rendered at 4X, 40 at 6X). The trace
    is what NVIDIA's model costs leave (59 and 38). Same share either way."""
    rows = {r.id: r for r in mode_table()}
    g, six = BY_PHASE["generate"], BY_PHASE["shift"]
    assert (rows["performance-4x"].rendered_frames, g.rendered_frames) == (60, 59)
    assert (rows["performance-6x"].rendered_frames, six.rendered_frames) == (40, 38)
    assert (rows["performance-4x"].share_num, rows["performance-4x"].share_den) == (
        g.rendered_share_num, g.rendered_share_den)
    assert (rows["performance-6x"].share_num, rows["performance-6x"].share_den) == (
        six.rendered_share_num, six.rendered_share_den)
    assert "59" in rows["performance-4x"].basis and "38" in rows["performance-6x"].basis


def test_render_sizes_are_whole_pixels_and_refuse_otherwise():
    assert render_size("native") == (3840, 2160)
    assert render_size("quality") == (2560, 1440)
    assert render_size("performance") == (1920, 1080)
    assert render_size("ultra-performance") == (1280, 720)
    SR_SCALES["_odd"] = (58, 100)
    try:
        with pytest.raises(ValueError):
            render_size("_odd")
    finally:
        del SR_SCALES["_odd"]


# --- prose -------------------------------------------------------------------


def test_nvidias_figures_are_attributed_wherever_they_are_quoted():
    for s in TRACE:
        for needle in ("15 of every 16", "15 of 16", "23 out of every 24", "35%", "five times", "up to 8X"):
            if needle in s.description:
                assert "NVIDIA" in s.description, (s.step, needle)


def test_illustrative_timings_are_labelled():
    for phase in ("native", "render", "generate", "cost", "shift"):
        text = BY_PHASE[phase].description
        assert "illustrative" in text, phase
    # The upscale step's own time is no longer illustrative: it is NVIDIA's.
    assert "1.05 ms" in BY_PHASE["upscale"].description
    assert "NVIDIA" in BY_PHASE["upscale"].description
    assert "twin's" in BY_PHASE["latency"].description
