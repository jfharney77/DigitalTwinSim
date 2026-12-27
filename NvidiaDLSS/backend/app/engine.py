"""Pure pixel-ledger engine for NVIDIA DLSS (DLSS 4.5).

``simulate()`` returns the deterministic trace of one second of picture on a
3840 x 2160, 240 Hz display, assembled one stage at a time: every pixel
rendered (the counterfactual), a quarter of them rendered, Super Resolution
filling each frame out, Multi Frame Generation adding three frames per
rendered one, flip metering spacing them, the panel showing them, and then
the costs: latency, GPU time and memory, and the 6X mode. Since the trace
decision of 5 December 2026 the two models cost what NVIDIA's programming
guides publish for a GeForce RTX 5090 at 4K, and at that cost the second
holds 59 rendered frames at 4X, not 60: 236 frames for the panel's 240 slots. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

Very little of a step is authored. A step says which scene is on screen,
which render scale, frame rate and multiplier are set, and which stages are
running. Everything else is computed here and recomputed in
``tests/test_engine.py``:

* pixels: ``displayed == rendered + upscaled + generated`` exactly, and
  ``displayed + short of panel`` is the panel's 1,990,656,000 a second;
* the hero counter: ``rendered / displayed`` as a fraction in lowest terms,
  1/16 at Performance mode with 4X and 1/24 with 6X;
* frames: the rendered frames are the most that fit in the GPU's second at
  NVIDIA's model costs, and rendered + generated never exceed the panel's
  240 refresh slots;
* latency: input is read once per rendered frame, and interpolation holds the
  newest rendered frame back by ``multiplier - 1`` display intervals;
* GPU time: ``render + upscale + generate + unspent == 1,000,000`` microseconds;
* the counterfactual: the frame rate the same renderer reaches when all of
  that second goes on rendering every output pixel.

"15 of every 16 pixels" is NVIDIA's statement about DLSS 4 and "23 out of
every 24" its statement about DLSS 4.5; the ledger here reproduces both by
arithmetic. The render scales are the scaling ratios in NVIDIA's DLSS
programming guide (3.0, 2.0, 1.724, 1.5). The two video-memory figures are
NVIDIA's approximate 4K figures from its programming guides, and the two
model run times are NVIDIA's published GeForce RTX 5090 figures at 4K (1.05
ms Super Resolution, 3.32 ms 4X frame generation). The scene, its render
time and the linear-in-pixels render cost are illustrative, and the 6X
frame generation time is the twin's straight-line extension of NVIDIA's 2X
and 4X figures. That the newest rendered frame is held back and
shown after the generated ones is documented by NVIDIA (DLSS Frame Generation
programming guide); the millisecond figure is the twin's arithmetic on that
ordering, not a figure NVIDIA publishes.
"""

from __future__ import annotations

from fractions import Fraction
from math import gcd

from .leveling import L
from .models import (
    FixedShareColumn,
    LadderRow,
    LadderTable,
    ModeRow,
    PixelState,
    SceneLadder,
    SpeedupRow,
)

#: The display: 3840 x 2160 at 240 Hz.
OUTPUT_WIDTH_PX = 3840
OUTPUT_HEIGHT_PX = 2160
OUTPUT_FRAME_PIXELS = OUTPUT_WIDTH_PX * OUTPUT_HEIGHT_PX  # 8,294,400
PANEL_HZ = 240
PANEL_PIXELS_PER_SECOND = OUTPUT_FRAME_PIXELS * PANEL_HZ  # 1,990,656,000

#: DLSS Super Resolution modes as a per-axis render scale (numerator,
#: denominator). The scale applies to width and to height, so Performance
#: renders a quarter of the pixels, not half.
SR_SCALES: dict[str, tuple[int, int]] = {
    "native": (1, 1),
    "quality": (2, 3),
    "performance": (1, 2),
    "ultra-performance": (1, 3),
}

#: NVIDIA's statement about DLSS 4: it generates 15 of every 16 pixels.
NVIDIA_GENERATED_OF = (15, 16)

#: NVIDIA's statement about DLSS 4.5 (DLSS 5 pages, March and September
#: 2026): it "can use AI to draw 23 out of every 24 pixels".
NVIDIA_GENERATED_OF_6X = (23, 24)

#: Frame multipliers DLSS offers: off, Frame Generation (2X), Multi Frame
#: Generation 3X and 4X (DLSS 4), 5X and 6X (DLSS 4.5).
MULTIPLIERS = (1, 2, 3, 4, 5, 6)

SECOND_US = 1_000_000

#: Illustrative render time, microseconds. A scene's cost is what the renderer
#: takes for one 1920 x 1080 frame; other resolutions scale with the pixel
#: count, which is a simplification.
SCENE_RENDER_US_1080P = {
    "standard": 12_500,
    "heavy": 20_000,
    # Used only by the input-starved failure scenario (``app/scenarios.py``).
    "heavier": 16_000,
    "heaviest": 28_000,
}
REFERENCE_RENDER_PIXELS = 1920 * 1080

#: The part of a 1080p frame's render cost that does not scale with the number
#: of pixels (geometry, skinning, shadow maps at their own resolution,
#: simulation, culling, CPU submission). **Illustrative**, and 0 by default,
#: which is the linear model every default number on this twin was built on.
FIXED_SHARE = 0.0

#: The shares the ``fixed-share`` what-if replays (illustrative).
FIXED_SHARE_STEPS = (0.0, 0.2, 0.4, 0.6)

#: GPU time the two models take, microseconds per rendered frame. These are
#: NVIDIA's published figures, not illustrative ones, and all three are the
#: GeForce RTX 5090 row at 3840 x 2160 (trace decision of 5 December 2026,
#: ``trace_decision.json``; both guides re-read that day).
#:
#: * Super Resolution, Preset M, Performance mode, 3840 x 2160, RTX 5090:
#:   1.05 ms (DLSS programming guide 310.6.0, "DLSS Execution Times & GPU RAM
#:   Usage"; measured by NVIDIA "without a 3D renderer", "a rough estimate").
#: * Frame generation, RTX 5090, 4k: "2x Cost (ms)" 1.72 and "4x Cost (ms)"
#:   3.32 (DLSS Frame Generation programming guide 310.7.0, "Execution Time";
#:   "benchmarked ... across multiple games"). That the cost is per rendered
#:   frame is the twin's reading of the table header.
#:
#: NVIDIA publishes two points for frame generation and the engine draws the
#: straight line through them: 920 us plus 800 us for each generated frame
#: gives 1,720 at 2X and 3,320 at 4X exactly. 3X (2,520) lies between the
#: published points; 5X (4,120) and 6X (4,920) lie beyond them. NVIDIA
#: publishes no 3X, 5X or 6X time, and every place that uses one says it is
#: the twin's extension of NVIDIA's two figures.
COST_ROW_GPU = "GeForce RTX 5090"
COST_ROW_RESOLUTION = "3840 x 2160"
NVIDIA_SR_US_PRESET_M_4K_RTX_5090 = 1_050
NVIDIA_FG_US_4K_RTX_5090 = {2: 1_720, 4: 3_320}
UPSCALE_US_PER_FRAME = NVIDIA_SR_US_PRESET_M_4K_RTX_5090
GENERATE_US_PER_GENERATED_FRAME = (
    NVIDIA_FG_US_4K_RTX_5090[4] - NVIDIA_FG_US_4K_RTX_5090[2]
) // 2  # 800
GENERATE_US_BASE = NVIDIA_FG_US_4K_RTX_5090[2] - GENERATE_US_PER_GENERATED_FRAME  # 920

#: Video memory, megabytes, at 4K output. NVIDIA's approximate figures, not
#: illustrative ones: 456.02 MB for Super Resolution Preset M at 3840 x 2160
#: on RTX 40 / 50 Series (DLSS programming guide 310.6.0, which calls its
#: table a ballpark), and a 598 MB estimate for frame generation at 4K, which
#: NVIDIA says does not change significantly between single- and multi-frame
#: generation (DLSS Frame Generation programming guide 310.7.0).
UPSCALE_MODEL_VRAM_MB = 456
GENERATE_MODEL_VRAM_MB = 598


def render_size(mode: str) -> tuple[int, int]:
    """Render resolution for a Super Resolution mode at this output. Refuses
    a scale that does not land on whole pixels."""
    num, den = SR_SCALES[mode]
    if (OUTPUT_WIDTH_PX * num) % den or (OUTPUT_HEIGHT_PX * num) % den:
        raise ValueError(f"{mode} does not give whole pixels at this output")
    return OUTPUT_WIDTH_PX * num // den, OUTPUT_HEIGHT_PX * num // den


def pixel_ledger(
    render_w: int,
    render_h: int,
    rendered_fps: int,
    multiplier: int,
    upscaling: bool,
    generating: bool,
) -> dict[str, int]:
    """One second's pixels by where they came from.

    A rendered frame counts one displayed pixel as rendered for each pixel
    the renderer shaded; the rest of that frame's displayed pixels are
    upscaled. Every pixel of a generated frame is generated.
    """
    per_frame = render_w * render_h
    out_frame = OUTPUT_FRAME_PIXELS if upscaling else per_frame
    rendered = rendered_fps * per_frame
    upscaled = rendered_fps * (out_frame - per_frame)
    generated_frames = rendered_fps * (multiplier - 1) if generating else 0
    generated = generated_frames * out_frame
    return {
        "rendered_frames": rendered_fps,
        "generated_frames": generated_frames,
        "rendered": rendered,
        "upscaled": upscaled,
        "generated": generated,
        "displayed": rendered + upscaled + generated,
    }


def share(part: int, whole: int) -> tuple[int, int]:
    """``part / whole`` in lowest terms."""
    g = gcd(part, whole)
    return part // g, whole // g


def hold_back_intervals(multiplier: int, generating: bool) -> int:
    """Display intervals the newest rendered frame waits while the frames
    generated before it are shown. Interpolation needs both of its
    neighbours, so the later one cannot be shown first."""
    return multiplier - 1 if generating else 0


def render_us(scene: str, pixels: int, fixed_share: float = FIXED_SHARE) -> Fraction:
    """Illustrative render time of one frame of ``pixels`` pixels, exactly, in
    microseconds: ``t(p) = f*c1 + (1 - f)*c1 * p / p1``, anchored at the
    scene's 1080p cost ``c1``. With ``f = 0`` the cost is linear in pixels."""
    if not 0 <= fixed_share <= 1:
        raise ValueError("the fixed share is a part of the frame, 0 to 1")
    f = Fraction(str(fixed_share))
    c1 = SCENE_RENDER_US_1080P[scene]
    return c1 * (f + (1 - f) * Fraction(pixels, REFERENCE_RENDER_PIXELS))


def render_us_per_frame(
    scene: str, render_w: int, render_h: int, fixed_share: float = FIXED_SHARE
) -> int:
    """``render_us`` in the whole microseconds the GPU-time ledger is kept in.
    Under the linear model every setting lands on a whole microsecond and
    anything else is refused; with a fixed share the nearest one is used."""
    us = render_us(scene, render_w * render_h, fixed_share)
    if not fixed_share and us.denominator != 1:
        raise ValueError("render time does not land on a whole microsecond")
    return round(us)


def speedup_vs_native(scene: str, mode: str, fixed_share: float = FIXED_SHARE) -> float:
    """How many times faster a frame is with Super Resolution in ``mode`` than
    the same frame rendered natively at 4K: ``t(p4K) / (t(p4K * s^2) + SR)``.
    Native against itself is 1. No frame generation in this figure."""
    if mode == "native":
        return 1.0
    w, h = render_size(mode)
    native = render_us(scene, OUTPUT_FRAME_PIXELS, fixed_share)
    upscaled = render_us(scene, w * h, fixed_share) + UPSCALE_US_PER_FRAME
    return round(float(native / upscaled), 2)


def generate_us_per_frame(multiplier: int) -> int:
    """Frame-generation time per rendered frame on NVIDIA's RTX 5090 row at
    4K: NVIDIA's published 1,720 us at 2X and 3,320 us at 4X, and the
    straight line through those two points for the multipliers NVIDIA does
    not publish (3X, 5X, 6X)."""
    return GENERATE_US_BASE + GENERATE_US_PER_GENERATED_FRAME * (multiplier - 1)


def frame_us(
    scene: str, mode: str, multiplier: int, upscaling: bool, generating: bool,
    fixed_share: float = FIXED_SHARE,
) -> int:
    """GPU time one rendered frame costs with everything that runs for it:
    the render, Super Resolution if it is on, frame generation if it is on."""
    w, h = render_size(mode)
    us = render_us_per_frame(scene, w, h, fixed_share)
    if upscaling:
        us += UPSCALE_US_PER_FRAME
    if generating:
        us += generate_us_per_frame(multiplier)
    return us


def max_rendered_fps(
    scene: str, mode: str, multiplier: int, upscaling: bool, generating: bool,
    fixed_share: float = FIXED_SHARE,
) -> int:
    """Whole rendered frames that fit in the GPU's second. Nothing is tuned
    to make this land on a round number: with NVIDIA's model costs the
    standard scene at 4X fits 59, not 60."""
    return SECOND_US // frame_us(scene, mode, multiplier, upscaling, generating, fixed_share)


def native_fps(scene: str, fixed_share: float = FIXED_SHARE) -> float:
    """The counterfactual: frames per second when the whole second goes on
    rendering every output pixel of this scene."""
    return SECOND_US / render_us_per_frame(
        scene, OUTPUT_WIDTH_PX, OUTPUT_HEIGHT_PX, fixed_share
    )


_MODE_ROWS: list[tuple[str, str, str, int, str]] = [
    ("native", "Native 4K, every pixel rendered", "native", 1,
     "The counterfactual. Needs 240 rendered frames a second."),
    ("quality", "Quality upscaling only", "quality", 1,
     "2560 x 1440 rendered: four ninths of the pixels."),
    ("performance", "Performance upscaling only", "performance", 1,
     "1920 x 1080 rendered: a quarter of the pixels."),
    ("performance-2x", "Performance + Frame Generation 2X", "performance", 2,
     "One generated frame per rendered frame (DLSS 3 onward)."),
    ("performance-4x", "Performance + Multi Frame Generation 4X", "performance", 4,
     "The arithmetic behind NVIDIA's 15 of 16. At NVIDIA's model costs the trace reaches 59 rendered frames, not this row's 60."),
    ("performance-6x", "Performance + Multi Frame Generation 6X", "performance", 6,
     "DLSS 4.5's highest multiplier; NVIDIA's 23 of 24. The trace's last step reaches 38 rendered frames, not this row's 40."),
    ("ultra-6x", "Ultra Performance + Multi Frame Generation 6X", "ultra-performance", 6,
     "The furthest the published settings go: 1280 x 720 rendered."),
]


def _mode_row(rid: str, label: str, mode: str, mult: int, basis: str) -> ModeRow:
    w, h = render_size(mode)
    fps = PANEL_HZ // mult
    led = pixel_ledger(w, h, fps, mult, upscaling=True, generating=mult > 1)
    num, den = share(led["rendered"], led["displayed"])
    hold = hold_back_intervals(mult, mult > 1)
    return ModeRow(
        id=rid,
        label=label,
        render_width_px=w,
        render_height_px=h,
        frame_multiplier=mult,
        rendered_frames=fps,
        rendered_pixels=led["rendered"],
        upscaled_pixels=led["upscaled"],
        generated_pixels=led["generated"],
        displayed_pixels=led["displayed"],
        share_num=num,
        share_den=den,
        input_sample_hz=float(fps),
        hold_back_ms=round(hold * 1000 / PANEL_HZ, 3),
        basis=basis,
    )


def mode_table() -> list[ModeRow]:
    """The same second of 4K at 240 Hz under seven settings, each at the
    rendered frame rate that would fill the panel. Every row's ledger sums
    to the panel. This is a table of what filling 240 slots asks of the
    renderer; it does not say a card reaches that rate, and the trace does
    not at 4X or 6X."""
    return [_mode_row(*row) for row in _MODE_ROWS]


#: The settings the fixed-share what-if compares: Super Resolution only.
_SHARE_ROWS: list[tuple[str, str, str, int, str]] = [
    ("native", "Native 4K", "native", 1, "The comparison: every pixel rendered."),
    ("quality", "Quality", "quality", 1, "2560 x 1440 rendered, Super Resolution to 4K."),
    ("performance", "Performance", "performance", 1,
     "1920 x 1080 rendered, Super Resolution to 4K."),
    ("ultra-performance", "Ultra Performance", "ultra-performance", 1,
     "1280 x 720 rendered, Super Resolution to 4K."),
]


def fixed_share_table(scene: str = "standard") -> list[FixedShareColumn]:
    """The mode comparison at each illustrative fixed share: what native 4K
    costs and how many times faster Super Resolution makes a frame."""
    columns: list[FixedShareColumn] = []
    for f in FIXED_SHARE_STEPS:
        native = render_us(scene, OUTPUT_FRAME_PIXELS, f)
        columns.append(
            FixedShareColumn(
                fixed_share=f,
                native_ms=round(float(native) / 1000, 3),
                native_fps=round(float(SECOND_US / native), 1),
                rows=[
                    SpeedupRow(
                        **_mode_row(*row).model_dump(),
                        speedup_vs_native=speedup_vs_native(scene, row[2], f),
                    )
                    for row in _SHARE_ROWS
                ],
            )
        )
    return columns


#: Multipliers whose frame generation time NVIDIA publishes (2X and 4X); "off"
#: runs no frame generation, so it needs none.
_PUBLISHED_OR_NONE = (1, *NVIDIA_FG_US_4K_RTX_5090)


def multiplier_ladder(scene: str = "standard") -> list[LadderRow]:
    """Every frame-generation setting on one scene, Super Resolution in
    Performance mode throughout, one row per multiplier 1 (off) to 6.

    ``rendered = min(max_rendered_fps, 240 // multiplier)``: the card renders
    what fits, and no more than the panel has slots for. **That second limit
    is an assumption**: it takes V-Sync or a frame limiter holding the output
    to 240 frames. NVIDIA's frame generation guides, as read, state no rule
    that a fixed multiplier limits the rendered rate by itself, so ``card_fps``
    carries what the card would render with nothing holding it back.

    Read for that: the DLSS Frame Generation programming guide (310.7.0) and
    the Streamline DLSS-G guide, which covers V-Sync and names the Reflex frame
    limiter (https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideDLSS_G.md)."""
    rows: list[LadderRow] = []
    for m in MULTIPLIERS:
        fits = max_rendered_fps(scene, "performance", m, True, m > 1)
        rendered = min(fits, PANEL_HZ // m)
        shown = rendered * m
        rows.append(
            LadderRow(
                multiplier=m,
                rendered_fps=rendered,
                card_fps=fits,
                panel_limited=rendered < fits,
                frames_shown=shown,
                added_wait_ms=round(
                    hold_back_intervals(m, m > 1) * 1000 / shown, 3
                ),
                frames_added=shown - rows[-1].frames_shown if rows else 0,
                reads_lost=rows[-1].rendered_fps - rendered if rows else 0,
                cost_estimated=m not in _PUBLISHED_OR_NONE,
            )
        )
    return rows


#: A step up the ladder that shows fewer extra frames a second than this, and
#: reads input less often, buys next to nothing.
SMALL_GAIN_FRAMES = 5

#: The scenes of the ladder, lightest first.
LADDER_SCENES = tuple(sorted(SCENE_RENDER_US_1080P, key=SCENE_RENDER_US_1080P.get))


def small_gains(rows: list[LadderRow]) -> list[int]:
    """Multipliers that add fewer than ``SMALL_GAIN_FRAMES`` frames a second
    over the one below and lose input reads."""
    return [
        r.multiplier
        for r in rows
        if r.multiplier > 1
        and r.frames_added < SMALL_GAIN_FRAMES
        and r.reads_lost > 0
    ]


def _ladder_note(rows: list[LadderRow]) -> str:
    """What this scene's ladder says, every number read from its rows."""
    wasted = small_gains(rows)
    off, top = rows[0], rows[-1]
    if not wasted:
        return L(
            novice=(
                "On this scene every higher setting puts clearly more "
                "pictures on the screen, and every one also lets the game "
                f"look at your mouse less often: from {off.rendered_fps} "
                f"times a second with no made pictures to {top.rendered_fps} "
                "at the highest setting."
            ),
            standard=(
                "On this scene every step up the ladder shows more frames "
                "and reads input less often: 6X shows "
                f"{top.frames_shown - off.frames_shown} more frames a second "
                "than generation off and reads input "
                f"{off.rendered_fps} - {top.rendered_fps} = "
                f"{off.rendered_fps - top.rendered_fps} fewer times."
            ),
            expert=(
                f"Off to 6X: {off.frames_shown} -> {top.frames_shown} shown, "
                f"input {off.rendered_fps} -> {top.rendered_fps} Hz."
            ),
        )
    base = rows[wasted[0] - 2]
    past = [rows[m - 1] for m in wasted]
    parts = "; ".join(
        f"{r.multiplier}X shows {r.frames_shown - base.frames_shown} more "
        f"frames a second than {base.multiplier}X and reads input "
        f"{base.rendered_fps - r.rendered_fps} fewer times"
        for r in past
    )
    return L(
        novice=(
            f"At {base.multiplier} times the screen is already nearly full. "
            "Going higher adds almost nothing you can see, and the game then "
            f"looks at your mouse less often. {parts}."
        ),
        standard=f"Past {base.multiplier}X the panel is nearly full. {parts}.",
        expert=(
            f"Beyond {base.multiplier}X: "
            + ", ".join(
                f"{r.multiplier}X +{r.frames_shown - base.frames_shown} frames "
                f"/ -{base.rendered_fps - r.rendered_fps} Hz input"
                for r in past
            )
            + "."
        ),
    )


def ladder_table() -> LadderTable:
    """The ladder for every scene, with the prose around it."""
    standard = multiplier_ladder("standard")
    off, four = standard[0].rendered_fps, standard[3].rendered_fps
    scenes = []
    for scene in LADDER_SCENES:
        rows = multiplier_ladder(scene)
        scenes.append(
            SceneLadder(
                scene=scene,
                render_ms=SCENE_RENDER_US_1080P[scene] / 1000,
                native_fps=native_fps(scene),
                rows=rows,
                note=_ladder_note(rows),
            )
        )
    return LadderTable(
        title="Every frame generation setting, side by side",
        pointer=L(
            novice=(
                "To judge this cost, compare with the made pictures switched "
                "off. The card, still drawing small pictures and enlarging "
                f"them, then looks at your mouse {off} times a second, against "
                f"{four} at four times. The table under this text shows every "
                "setting."
            ),
            standard=(
                "The comparison you can act on is with generation off: the "
                "same renderer with Super Resolution alone reads input "
                f"{off} times a second, and 4X reads it {four} times. The "
                "table under the trace gives every multiplier."
            ),
            expert=f"Generation off: {off} Hz input; 4X: {four} Hz. Table below.",
        ),
        basis=L(
            novice=(
                "This table assumes the game is told to send no more than 240 "
                "pictures a second, the most the screen can show. Without that "
                "the card would draw more, look at your mouse more often and "
                "send pictures the screen cannot show whole. NVIDIA's guides, "
                "as far as this page read them, do not say a setting does "
                "this by itself. The drawing times are made up; NVIDIA gives "
                "the network's time for 2X and 4X only. The added wait is not "
                "the whole delay from a click to the screen."
            ),
            standard=(
                "Performance mode on every row. The rendered rate is the "
                "smaller of what fits in the GPU's second and 240 divided by "
                "the multiplier. The second limit is an assumption: it takes "
                "V-Sync or a frame limiter holding the output to 240 frames, "
                "and the NVIDIA guides read for this twin state no rule that "
                "a fixed multiplier does that itself; with nothing holding "
                "it, the card would render its own figure and tear. Scene "
                "times are illustrative, the 3X, 5X and 6X model times are "
                "the twin's extension of NVIDIA's 2X and 4X figures, and the "
                "added wait is the hold-back alone, not click-to-photon "
                "latency."
            ),
            expert=(
                "SR Performance; rendered = min(fit, 240 // m). The cap is "
                "assumed (V-Sync or a limiter), not documented. Scene times "
                "illustrative; 3X/5X/6X FG costs extrapolated. Added wait = "
                "hold-back only."
            ),
        ),
        scenes=scenes,
    )


#: Regions lit by each running stage. Derived, never authored per step.
_STAGE_REGIONS: dict[str, list[str]] = {
    "base": ["game", "input", "renderer", "buf-color"],
    "buffers": ["buf-depth", "buf-motion", "px-rendered", "sample-tick"],
    "upscaling": ["sr-model", "history", "tensor-cores", "vram",
                  "px-upscaled-1", "px-upscaled-2", "px-upscaled-3"],
    "generating": ["fg-model", "frame-gen-1", "frame-gen-2", "frame-gen-3"],
    "paced": ["flip-meter", "slot-band"],
    "on_panel": ["panel"],
}

#: Steps that look at one part of the finished pipeline light only that part.
_FOCUS: dict[str, set[str]] = {
    "latency": {"input", "game", "sample-tick", "px-rendered", "px-upscaled-1",
                "px-upscaled-2", "px-upscaled-3", "frame-gen-1", "frame-gen-2",
                "frame-gen-3", "slot-band", "flip-meter"},
    "cost": {"renderer", "sr-model", "fg-model", "tensor-cores", "vram"},
}


def _active_regions(s: dict) -> list[str]:
    lit = list(_STAGE_REGIONS["base"])
    if s["mode"] != "native":
        lit += _STAGE_REGIONS["buffers"]
    for flag in ("upscaling", "generating", "paced", "on_panel"):
        if s[flag]:
            lit += _STAGE_REGIONS[flag]
    focus = _FOCUS.get(s["phase"])
    return [r for r in lit if r in focus] if focus else lit


def _steps() -> list[dict]:
    """The second as a list of stages, before the ledgers are run."""
    return [
        dict(
            phase="native",
            label="Every pixel rendered — 20 frames a second",
            description=L(
                novice=(
                    "Start with a game drawn the ordinary way, with no help. "
                    "The screen is a 4K screen: 3,840 dots across and 2,160 "
                    "down, about 8.3 million dots, called pixels. It can "
                    "show a new picture 240 times a second, so in one second "
                    "it can show nearly two billion pixels. The graphics "
                    "card has to work out the colour of every one, and this "
                    "game is demanding: each full picture takes a twentieth "
                    "of a second, a made-up but plausible figure. So the "
                    "card produces 20 pictures a second, about 166 million "
                    "pixels, and the screen shows each picture twelve times "
                    "over while it waits for the next. Every pixel you see "
                    "was truly drawn by the game. The counter for that "
                    "reads 1 in 1. The rest of this page is about how that "
                    "number becomes 1 in 16, and what it costs."
                ),
                plain=(
                    "The baseline. The game renders every pixel of a 3840 x "
                    "2160 frame, 8,294,400 pixels, and this scene takes "
                    "50 ms a frame (illustrative), so it reaches 20 frames "
                    "a second: 165,888,000 pixels. The 240 Hz panel could "
                    "show 1,990,656,000 pixels in that second, so each "
                    "frame is held for twelve refreshes. All displayed "
                    "pixels are rendered: the share is 1 in 1. Input is "
                    "read 20 times a second."
                ),
                standard=(
                    "The counterfactual first, so that everything after it "
                    "has something to be measured against. The display is "
                    "3840 x 2160 at 240 Hz: 8,294,400 pixels a frame and "
                    "1,990,656,000 a second. The game renders every one of "
                    "them the ordinary way, and in this scene a full frame "
                    "takes 50 ms of GPU time (illustrative), so the second "
                    "holds 20 frames and 165,888,000 rendered pixels. The "
                    "panel repeats each frame for twelve refresh slots. "
                    "The ledger has one column in use: rendered. Upscaled "
                    "and generated are zero, and the rendered share of "
                    "what is displayed is 1/1. Input is read once per "
                    "rendered frame, so 20 times a second, 50 ms apart. "
                    "Keep the 20: the same renderer, with the same second "
                    "of GPU time, is what every later step is compared to."
                ),
                technical=(
                    "Native 3840 x 2160, scene cost 50,000 us/frame "
                    "(illustrative; 12,500 us at 1080p scaled by pixels) -> "
                    "20 fps, 165,888,000 px/s rendered, GPU second fully "
                    "spent. Panel 240 Hz = 1,990,656,000 px/s; 12 slots per "
                    "frame. renderedPixelShare 1/1, input 20 Hz."
                ),
                expert="Native 4K: 20 fps, 165.9 Mpx/s, share 1/1, input 20 Hz.",
            ),
            scene="standard", mode="native", fps=20, mult=1,
            upscaling=False, generating=False, paced=False, on_panel=True,
            duration=1000, cost=1,
        ),
        dict(
            phase="render",
            label="Render a quarter of the pixels, and say how they moved",
            description=L(
                novice=(
                    "Now turn the setting called DLSS Performance on. The "
                    "game stops drawing pictures at the screen's full size. "
                    "It draws them at half the width and half the height, "
                    "1,920 by 1,080, which is a quarter of the pixels, so "
                    "each picture takes a quarter of the time and the game "
                    "can make 60 of them a second. Along with each small "
                    "picture the game hands over two extra pieces of "
                    "information that an ordinary video never has. One is "
                    "depth: how far away the thing in each pixel is. The "
                    "other is motion vectors: for each pixel, which way "
                    "and how far that bit of the scene moved since the "
                    "last picture. The game knows these exactly because it "
                    "is the one moving the objects. They are what the "
                    "later stages use in place of guessing. So far the "
                    "second holds 60 small pictures, about 124 million "
                    "pixels, all truly drawn."
                ),
                plain=(
                    "DLSS Super Resolution in Performance mode sets the "
                    "render resolution to half the output on each axis: "
                    "1920 x 1080, a quarter of the pixels. The scene now "
                    "takes 12.5 ms a frame (illustrative) and the game "
                    "renders 60 frames a second, 124,416,000 pixels. With "
                    "each frame it supplies a depth buffer and motion "
                    "vectors, and it shifts the camera by a fraction of a "
                    "pixel each frame so that successive frames sample "
                    "different points. Nothing is inferred yet: the share "
                    "of rendered pixels is still 1 in 1, of frames that "
                    "are too small for the panel."
                ),
                standard=(
                    "Performance mode sets the render resolution to half "
                    "the output on each axis, 1920 x 1080, which is a "
                    "quarter of the pixels and not half. At the same cost "
                    "per pixel the scene takes 12.5 ms a frame "
                    "(illustrative) and the renderer produces 60 frames, "
                    "124,416,000 pixels, in 750 ms of the GPU's second. "
                    "The other 250 ms is what the later stages have to "
                    "fit into, and at 60 frames they will not quite. Three things leave the renderer with each "
                    "frame: the colour buffer, a depth buffer, and motion "
                    "vectors, a per-pixel record of where each surface was "
                    "in the previous frame. The game also jitters the "
                    "camera by a sub-pixel offset every frame, so that "
                    "over several frames the same surface is sampled at "
                    "different points. That is the integration contract "
                    "in NVIDIA's DLSS programming guide (colour, motion "
                    "vectors and depth on every frame, with sub-pixel "
                    "jitter), and it is why this is "
                    "reconstruction over time and not the enlarging of one "
                    "picture. Input is now read 60 times a second. The "
                    "ledger still has one column: 124,416,000 rendered."
                ),
                technical=(
                    "Performance: 0.5x per axis -> 1920 x 1080, 2,073,600 "
                    "px/frame. 60 fps x 12,500 us = 750,000 us (illustrative); "
                    "124,416,000 px/s rendered. Outputs: jittered colour, "
                    "depth, motion vectors. No inference yet: share 1/1 of "
                    "a 1080p stream; 1,866,240,000 px/s short of the panel. "
                    "Input 60 Hz."
                ),
                expert="1080p60 render + depth + motion vectors. 124.4 Mpx/s. Share 1/1.",
            ),
            scene="standard", mode="performance", fps=60, mult=1,
            upscaling=False, generating=False, paced=False, on_panel=False,
            duration=1000, cost=1,
        ),
        dict(
            phase="upscale",
            label="Super Resolution fills each frame out to 4K",
            description=L(
                novice=(
                    "Each small picture has to become a full-size one. A "
                    "simple enlargement would look soft, because three out "
                    "of every four pixels would just be blends of their "
                    "neighbours. DLSS does something different. A neural "
                    "network, a program trained by NVIDIA on a great many "
                    "examples of high-quality pictures, looks at the new "
                    "small picture, at the depth and motion information, "
                    "and at the full-size pictures it produced a moment "
                    "ago. Because the game shifts its viewpoint very "
                    "slightly every picture, the last few pictures between "
                    "them contain more detail than any one of them. The "
                    "network uses the motion vectors to line them up and "
                    "works out a full 4K picture. This part is called "
                    "Super Resolution. Now count. Each full picture has "
                    "8.3 million pixels and the game drew 2.1 million of "
                    "them. The other 6.2 million were worked out. Across "
                    "the second that is 124 million drawn and 373 million "
                    "worked out: one pixel in four is the game's."
                ),
                plain=(
                    "Super Resolution turns each 1920 x 1080 frame into a "
                    "3840 x 2160 frame. It is a neural network (a "
                    "transformer model since DLSS 4, a second-generation "
                    "one in DLSS 4.5) that takes the new frame, its depth "
                    "and motion vectors, and its own previous output, and "
                    "reconstructs the full frame. The ledger gains a "
                    "second column: 60 frames x 6,220,800 = 373,248,000 "
                    "upscaled pixels beside 124,416,000 rendered, "
                    "497,664,000 in all. The rendered share is 1 in 4. "
                    "The model takes 1.05 ms a frame here, which is "
                    "NVIDIA's published figure for this model at 4K on a "
                    "GeForce RTX 5090, and about 456 MB of video memory, "
                    "NVIDIA's approximate figure for it at 4K."
                ),
                standard=(
                    "Super Resolution reconstructs a 3840 x 2160 frame "
                    "from each 1920 x 1080 one. Its inputs are the "
                    "jittered colour buffer, depth, motion vectors and "
                    "its own previous output frames; the motion vectors "
                    "let it line the history up with the present, and the "
                    "jitter means that history holds samples the current "
                    "frame does not. Since DLSS 4 the network is a "
                    "transformer, and DLSS 4.5 replaced it with a "
                    "second-generation model that NVIDIA says uses five "
                    "times the compute of the first. In games with ray "
                    "tracing, Ray Reconstruction is the variant of this "
                    "stage that also replaces the denoisers. The ledger "
                    "now has two columns. Each output frame has 8,294,400 "
                    "pixels; 2,073,600 are counted as rendered and "
                    "6,220,800 as upscaled. Over the second: 124,416,000 "
                    "+ 373,248,000 = 497,664,000, and the rendered share "
                    "is exactly 1/4. Counting one output pixel as rendered "
                    "per shaded sample is an accounting convention, the "
                    "one behind NVIDIA's own figure; in practice the model "
                    "writes every output pixel. Cost: 1.05 ms a frame, "
                    "the GeForce RTX 5090 row of NVIDIA's programming "
                    "guide for this model at 4K (measured without a game; "
                    "the same table lists 2.98 ms on an RTX 5070), and "
                    "about 456 MB of video memory (NVIDIA's approximate "
                    "figure for Preset M at 4K). The panel is still owed "
                    "three quarters of its pixels, because 60 frames are "
                    "not 240."
                ),
                technical=(
                    "SR (2nd-gen transformer, DLSS 4.5; NVIDIA: 5x the "
                    "compute of the first) : 1080p + depth + MVs + history "
                    "-> 2160p. Per frame 2,073,600 rendered + 6,220,800 "
                    "upscaled. Second: 124,416,000 + 373,248,000 = "
                    "497,664,000; share 1/4. +63,000 us (60 x 1,050; "
                    "NVIDIA guide, Preset M at 4K, RTX 5090 row; 2.98 ms "
                    "on an RTX 5070) and 456 MB (NVIDIA guide, ~456.02 "
                    "MB). 1,492,992,000 px/s short of the panel."
                ),
                expert="SR 1080p->2160p. 124.4 + 373.2 = 497.7 Mpx/s. Share 1/4.",
            ),
            scene="standard", mode="performance", fps=60, mult=1,
            upscaling=True, generating=False, paced=False, on_panel=False,
            duration=1000, cost=2,
        ),
        dict(
            phase="generate",
            label='Three frames generated for each one rendered — 1 pixel in 16',
            description=L(
                novice=(
                    "The screen wants 240 pictures a second and the game "
                    "has supplied 60. Multi Frame Generation makes up the "
                    "difference. A second neural network takes two "
                    "finished pictures that follow one another, together "
                    "with the game's information about how things moved, "
                    "and produces three new pictures that belong in "
                    "between them. The game never drew these three. No "
                    "part of the game ran for them at all. The network is "
                    "not free, though. On NVIDIA's own figures for its "
                    "fastest card it takes 3.32 thousandths of a second "
                    "for every picture the game draws, and that time comes "
                    "out of the same second. With it, the card has room "
                    "for 59 drawn pictures, not 60. Now add up the second. "
                    "There are 236 full pictures: 59 that came from the "
                    "game and 177 that were generated. That is 4 fewer "
                    "than the screen could show. Inside each of the 59, "
                    "only a quarter of the pixels were drawn by the game. "
                    "A quarter of a quarter is one sixteenth. Of the "
                    "pixels shown in the second, about 122 million were "
                    "drawn and the other fifteen sixteenths were worked "
                    "out by networks. NVIDIA says the same thing about "
                    "this version of DLSS: it generates 15 of every 16 "
                    "pixels. The sums on this page are checked exactly, "
                    "to the pixel, with nothing left over."
                ),
                plain=(
                    "Multi Frame Generation at 4X produces three extra "
                    "frames for each rendered frame. The frame generation "
                    "model works from two consecutive finished frames and "
                    "game data, and runs once per rendered frame. It "
                    "costs 3.32 ms per rendered frame, NVIDIA's published "
                    "figure for 4X at 4K on a GeForce RTX 5090. With that "
                    "cost each rendered frame takes 16.87 ms in all, so 59 "
                    "fit in the second and a 60th does not. 59 rendered "
                    "frames become 236, four short of the panel's 240. "
                    "The ledger gains its third column: 177 frames x "
                    "8,294,400 = 1,468,108,800 generated pixels. Rendered "
                    "122,342,400 + upscaled 367,027,200 + generated "
                    "1,468,108,800 = 1,957,478,400 displayed. The "
                    "rendered share is 1 in 16. NVIDIA's own statement "
                    "for DLSS 4 is that it generates 15 of every 16 "
                    "pixels."
                ),
                standard=(
                    "Multi Frame Generation, introduced with DLSS 4 for "
                    "GeForce RTX 50 Series cards, generates up to three "
                    "additional frames per rendered frame. The model takes "
                    "two consecutive output frames and produces the "
                    "frames between them, helped by the game's depth "
                    "buffer and motion vectors; NVIDIA says it replaced "
                    "the hardware optical flow of DLSS 3 with an AI model "
                    "and that the model needs to run only once per "
                    "rendered frame to generate multiple frames. Its "
                    "cost here is NVIDIA's published one: the frame "
                    "generation guide lists 3.32 ms for 4X at 4K on a "
                    "GeForce RTX 5090 (5.25 ms on an RTX 5080). That "
                    "changes the second. A rendered frame now costs "
                    "12.5 ms of rendering, 1.05 ms of Super Resolution "
                    "and 3.32 ms of generation, 16.87 ms in all, and 60 "
                    "of those would need 1,012.2 ms. So the second holds "
                    "59 rendered frames and 177 generated ones: 236 "
                    "frames for a panel with 240 refresh slots. The "
                    "ledger's third column is 177 x 8,294,400 = "
                    "1,468,108,800, and it closes on what is displayed: "
                    "122,342,400 rendered + 367,027,200 upscaled + "
                    "1,468,108,800 generated = 1,957,478,400, with zero "
                    "pixels unaccounted and 33,177,600, four frames, "
                    "short of the panel. The hero counter is the first "
                    "term over the sum: exactly 1/16, whatever the frame "
                    "count. NVIDIA states the complement for DLSS 4, that "
                    "it generates 15 of every 16 pixels; its page gives "
                    "the figure and not the derivation, and a quarter of "
                    "the pixels in a quarter of the frames is the "
                    "arithmetic that produces it. The generated frames "
                    "are whole frames that no game code ran for, which is "
                    "where the next steps' costs come from. Generation "
                    "also adds about 598 MB of video memory, NVIDIA's "
                    "estimate at 4K. The scene's 12.5 ms is still "
                    "illustrative, and it was not changed to make 60 fit."
                ),
                technical=(
                    "MFG 4X: 3 generated per rendered, one model run per "
                    "rendered frame (NVIDIA). FG cost 3,320 us per "
                    "rendered frame (NVIDIA FG guide, RTX 5090, 4k, 4x). "
                    "Frame = 12,500 + 1,050 + 3,320 = 16,870 us -> 59 "
                    "fit (60 would need 1,012,200 us). 59 + 177 = 236 "
                    "frames. Ledger: 122,342,400 + 367,027,200 + "
                    "1,468,108,800 = 1,957,478,400 = 3840 x 2160 x 236; "
                    "pixelsUnaccounted 0; pixelsShortOfPanel 33,177,600 "
                    "(4 frames); renderedPixelShare 1/16 (NVIDIA for DLSS "
                    "4: 15 of 16 generated). +195,880 us, +598 MB (NVIDIA "
                    "FG guide, 4K estimate). Frames exist; not yet paced."
                ),
                expert="MFG 4X at 3.32 ms (NVIDIA, RTX 5090): 59 + 177 = 236 frames. 122.3 + 367.0 + 1468.1 = 1957.5 Mpx. Share 1/16.",
            ),
            scene="standard", mode="performance", fps=59, mult=4,
            upscaling=True, generating=True, paced=False, on_panel=False,
            duration=1000, cost=3,
        ),
        dict(
            phase="pace",
            label='Flip metering spaces 236 frames evenly',
            description=L(
                novice=(
                    "Having 236 pictures is not enough. They have to "
                    "reach the screen evenly spaced. The trouble is that "
                    "they are not made evenly. The three generated "
                    "pictures for each pair come out of the network in a "
                    "burst. If they were shown the moment they were "
                    "ready, motion would look uneven, fast then slow then "
                    "fast, even though the count per second was right. So "
                    "the last part of the graphics card, the part that "
                    "actually sends pictures to the screen, is given a "
                    "timetable. It holds each picture until its exact "
                    "moment. NVIDIA calls this flip metering and says it "
                    "moved the job into the display hardware of its RTX "
                    "50 cards for this purpose. The screen could take 240 "
                    "pictures in the second and there are 236 to give "
                    "it. A screen that can change its own pace shows them "
                    "evenly, a little over 4.2 thousandths of a second "
                    "apart. A screen that cannot would show an old "
                    "picture again 4 times in the second."
                ),
                plain=(
                    "The 236 frames must be shown at even intervals, but "
                    "they are not produced evenly: the three generated "
                    "frames for an interval are ready almost together. "
                    "Flip metering fixes the timing. NVIDIA says GeForce "
                    "RTX 50 Series cards moved this frame pacing logic "
                    "into the display engine, the hardware that sends "
                    "frames to the monitor. The frame count does not "
                    "quite meet the panel: 59 rendered + 177 generated = "
                    "236 frames for 240 refresh slots. Spaced evenly "
                    "that is one frame every 4.237 ms, which a "
                    "variable-refresh panel can follow. A fixed 240 Hz "
                    "panel would repeat a frame in 4 of its slots."
                ),
                standard=(
                    "A frame rate is a count; smoothness is a spacing. "
                    "The three generated frames for each interval come "
                    "out of one model run nearly together, so showing "
                    "frames as they complete would give the right count "
                    "and the wrong rhythm. Flip metering schedules each "
                    "frame's presentation, and NVIDIA says the RTX 50 "
                    "Series moved that pacing logic into the display "
                    "engine, which it describes as having twice "
                    "the pixel processing capability of its predecessor. "
                    "The second's frame ledger is 59 rendered + 177 "
                    "generated = 236 frames against 240 refresh slots. "
                    "Paced evenly, that is one frame every 4.237 ms, "
                    "where a full panel would have one every 4.167 ms. "
                    "What a panel does with the difference is this "
                    "twin's arithmetic, not NVIDIA's: a variable-refresh "
                    "panel follows the frames at 236 Hz, and a "
                    "fixed-refresh one repeats a frame in 4 slots of the "
                    "240. No pixel count changes at this step. What "
                    "pacing settles is when each frame is seen, and in "
                    "particular that a rendered frame is not shown until "
                    "the generated frames that precede it have been."
                ),
                technical=(
                    "Flip metering in the display engine (NVIDIA, RTX 50): "
                    "presentation scheduled evenly, 1/236 s = 4.237 ms "
                    "(panel slot 1/240 s = 4.167 ms). 59 + 177 = 236 "
                    "frames for 240 slots; 4 slots without a new frame "
                    "(twin's arithmetic). Pixel ledger unchanged, share "
                    "1/16."
                ),
                expert="Flip metering: 236 frames, 4.237 ms apart, for 240 slots.",
            ),
            scene="standard", mode="performance", fps=59, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=False,
            duration=1000, cost=2,
        ),
        dict(
            phase="display",
            label='The panel is sent 1,957,478,400 pixels; 122,342,400 were rendered',
            description=L(
                novice=(
                    "The pictures reach the screen. For one second it "
                    "shows 236 full 4K pictures, nearly two billion "
                    "pixels, in smooth motion. Put that beside where this "
                    "page started. Drawn the ordinary way, this game "
                    "managed 20 pictures a second. Now the screen is "
                    "showing 236, nearly twelve times as many. Notice "
                    "that it is not sixteen times. The game is drawing "
                    "only a sixteenth of the pixels, but the two networks "
                    "need some of the graphics card's time themselves, "
                    "about a quarter of it here, and that time is no "
                    "longer available for drawing. It is also why the "
                    "screen gets 236 pictures and not the 240 it has room "
                    "for. The networks' times are the ones NVIDIA "
                    "publishes for its fastest card. The game's own "
                    "drawing time is made up but reasonable. NVIDIA's "
                    "claim for this technology is up to eight times the "
                    "frame rate in the games it tested. The pixel count "
                    "is exact: 1 pixel in 16 came from the game."
                ),
                plain=(
                    "The panel shows 236 frames of 3840 x 2160: "
                    "1,957,478,400 pixels in the second, of which "
                    "122,342,400 were rendered. That is 33,177,600 "
                    "pixels, four frames, short of what a 240 Hz panel "
                    "can show. Against the baseline, the frame rate is "
                    "11.8 times higher (236 against 20) from 16 times "
                    "fewer rendered pixels per displayed pixel; the gap "
                    "is the GPU time the two models take, about a quarter "
                    "of the second, at NVIDIA's published costs for a "
                    "GeForce RTX 5090. NVIDIA's claim for DLSS 4 is up "
                    "to 8X over traditional rendering."
                ),
                standard=(
                    "The panel receives 236 evenly spaced frames. The "
                    "ledger for the second is final: 1,957,478,400 "
                    "displayed = 122,342,400 rendered + 367,027,200 "
                    "upscaled + 1,468,108,800 generated, and the rendered "
                    "share is 1/16. The pipeline is 33,177,600 pixels, "
                    "four frames, short of the panel's 1,990,656,000, "
                    "and the ledger counts that as its own row. Before "
                    "this trace used NVIDIA's published model costs it "
                    "filled all 240 slots; it did so with a frame "
                    "generation time below anything NVIDIA lists. Two "
                    "multiples describe what happened and they are not "
                    "the same number. The pixel multiple is 16: displayed "
                    "pixels over rendered pixels. The frame-rate multiple "
                    "is 11.8: 236 frames a second against the 20 the same "
                    "renderer reached natively. They differ because the "
                    "models are not free. The renderer gave up about a "
                    "quarter of the GPU's second to them, so it shades "
                    "122 million pixels a second where it shaded 166 "
                    "million before. The scene cost is illustrative; "
                    "NVIDIA's own claim for DLSS 4 is a frame-rate "
                    "multiple of up to 8X over brute-force rendering in "
                    "the games it tested. On the same costs 5X would "
                    "fill the panel from 48 rendered frames, which is "
                    "the twin's arithmetic and where the failure "
                    "scenario starts. What the ledger does not show is "
                    "that 15 of the 16 are estimates. How good they are "
                    "is the model's whole job, and this twin does not "
                    "measure image quality."
                ),
                technical=(
                    "On panel: 236 x 8,294,400 = 1,957,478,400 px/s, "
                    "pixelsShortOfPanel 33,177,600 (4 frames), "
                    "pixelsUnaccounted 0, share 1/16. pixelMultiple 16; "
                    "frameRateMultiple 236 / 20 = 11.8 (models take "
                    "257,830 us of the second at NVIDIA's RTX 5090 "
                    "costs). NVIDIA: up to 8X for DLSS 4. Image quality "
                    "not modelled."
                ),
                expert="1957.5 Mpx displayed, 122.3 rendered, 4 frames short of 240. 16x pixels, 11.8x frames vs native.",
            ),
            scene="standard", mode="performance", fps=59, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=2,
        ),
        dict(
            phase="latency",
            label='The cost: input is read 59 times a second, not 236',
            description=L(
                novice=(
                    "Here is the first cost, and it is the one you can "
                    "feel. The game reads your mouse and keyboard once "
                    "for each picture it draws. It drew 59. The 177 "
                    "generated pictures were made without the game "
                    "running, so they contain nothing new from your "
                    "hands. The screen shows 236 pictures a second, but "
                    "the game is responding to you 59 times a second, "
                    "about every 16.9 thousandths of a second. If all "
                    "236 were truly drawn it would be every 4.2. There "
                    "is a second delay on top. A generated picture sits "
                    "in between two drawn ones, so the later drawn one "
                    "has to exist before the in-between ones can be "
                    "made. It is finished first and shown last, after the "
                    "three generated pictures ahead of it: a wait of "
                    "three pictures, 12.7 thousandths of a second. "
                    "NVIDIA's guide for game developers describes this "
                    "wait: the drawn picture is held back so the "
                    "in-between ones can go first. The 12.7 is this "
                    "page's own arithmetic; NVIDIA gives no such number, "
                    "and says that with its Reflex feature the extra "
                    "frames have minimal impact on responsiveness. The "
                    "motion is 236 a second. The feel is 59, slightly "
                    "delayed."
                ),
                plain=(
                    "Generated frames do not sample input. The game reads "
                    "input once per rendered frame, so the input rate is "
                    "59 Hz (every 16.949 ms) while the displayed rate is "
                    "236 Hz (every 4.237 ms). Interpolation also delays "
                    "the picture: the generated frames lie between two "
                    "rendered frames, so the later rendered frame is "
                    "shown after the three generated before it, a "
                    "hold-back of 3 display intervals, 12.712 ms. "
                    "NVIDIA's Frame Generation programming guide "
                    "documents the ordering (the rendered frame is held "
                    "back and shown after the generated ones). The "
                    "12.712 ms is the twin's arithmetic on that "
                    "ordering, not a figure from NVIDIA, which says that "
                    "with Reflex the additional frames have minimal "
                    "impact on responsiveness."
                ),
                standard=(
                    "The first honest cost. A generated frame is made "
                    "from two finished frames; no game code runs for it, "
                    "so it carries no new input. Input is read once per "
                    "rendered frame: 59 times a second, 16.949 ms apart, "
                    "while frames reach the eye 236 times a second, "
                    "4.237 ms apart. Had all 236 been rendered, input "
                    "would be read every 4.237 ms. The displayed rate "
                    "describes motion smoothness; responsiveness follows "
                    "the rendered rate. Interpolation adds a second term. "
                    "The three generated frames lie between rendered "
                    "frames N and N+1, so N+1 must be complete before "
                    "they can be made, and it is then shown after them: "
                    "held back by 3 display intervals, 12.712 ms, plus "
                    "the model's own time. The ordering is NVIDIA's own: "
                    "its Frame Generation programming guide says the "
                    "later rendered frame \"is essentially held back\" so "
                    "the interpolated frames can be shown in order, and "
                    "that with Multi Frame Generation the pacer shows "
                    "\"three generated frames followed by one rendered "
                    "frame\". The 12.712 ms is the twin's arithmetic on "
                    "that ordering with even spacing, and not a "
                    "measurement. NVIDIA publishes no per-multiplier "
                    "latency figure in the guide or on its DLSS pages; "
                    "it requires Reflex, its low-latency feature, with "
                    "frame generation, and says the additional frames "
                    "then have minimal impact on responsiveness. "
                    "The practical reading is the one NVIDIA's settings "
                    "imply: frame generation multiplies a frame rate that "
                    "is already responsive enough, and does not repair "
                    "one that is not."
                ),
                technical=(
                    "inputSampleHz 59 vs displayedHz 236: 16.949 ms vs "
                    "4.237 ms (cf: 4.237 ms if all frames were rendered). "
                    "Interpolation hold-back = (4 - 1) x 4.237 = 12.712 "
                    "ms before model time (twin's arithmetic on the "
                    "ordering NVIDIA's FG programming guide documents: "
                    "generated frames first, the held-back rendered frame "
                    "last). NVIDIA: with Reflex, minimal impact to "
                    "responsiveness; no per-multiplier figure published. "
                    "Ledger unchanged."
                ),
                expert="Input 59 Hz under 236 Hz output. Hold-back 3 intervals = 12.712 ms.",
            ),
            scene="standard", mode="performance", fps=59, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=5,
        ),
        dict(
            phase="cost",
            label='The cost: GPU time and memory for the models',
            description=L(
                novice=(
                    "The second cost is inside the graphics card. The "
                    "networks are programs, and running them takes time "
                    "and memory that the game then cannot use. In this "
                    "example the card's second is divided like this: "
                    "737.5 thousandths go on drawing the 59 small "
                    "pictures, about 62 on enlarging them, about 196 on "
                    "generating the extra pictures, and under 5 are left "
                    "over, which is not enough for one more picture. The "
                    "networks also hold about 1,054 megabytes of the "
                    "card's memory, which matters on cards that have "
                    "little. The networks' times and the memory figure "
                    "are NVIDIA's own, from its guides for game "
                    "developers, for its fastest card, the GeForce RTX "
                    "5090. Slower cards take longer: NVIDIA lists more "
                    "than half as much again for generating pictures on "
                    "an RTX 5080. Only the game's own drawing time is "
                    "made up. NVIDIA also says that its newest enlarging "
                    "network needs five times the computing work of the "
                    "previous one, and that older cards, the RTX 20 and "
                    "30 series, pay a heavier price for it because they "
                    "lack a faster number format the newer cards have. "
                    "The work itself runs on a part of the card called "
                    "tensor cores, built for exactly this kind of "
                    "arithmetic."
                ),
                plain=(
                    "The models run on the GPU and take time and memory "
                    "from the game. The second's GPU time here: 737.5 ms "
                    "rendering, 61.95 ms Super Resolution, 195.88 ms "
                    "frame generation, 4.67 ms unspent, which is 1,000 "
                    "ms. The two model times are NVIDIA's published "
                    "figures for a GeForce RTX 5090 at 4K: 1.05 ms per "
                    "frame for Super Resolution and 3.32 ms per rendered "
                    "frame for 4X frame generation. Only the render time "
                    "is illustrative. The models hold about 1,054 MB of "
                    "video memory, which is NVIDIA's estimate: 456 MB "
                    "for Super Resolution and 598 MB for frame "
                    "generation at 4K. NVIDIA's other statements are "
                    "relative ones: the DLSS 4.5 Super Resolution model "
                    "uses five times the compute of the first transformer "
                    "model, RTX 40 and 50 Series cards run it in FP8 on "
                    "their tensor cores, and RTX 20 and 30 Series cards "
                    "take a heavier performance cost."
                ),
                standard=(
                    "The second honest cost. Inference is GPU work, done "
                    "on the tensor cores the GPU twin in this collection "
                    "describes, and it comes out of the same second the "
                    "renderer uses. The time ledger for this second: "
                    "737,500 us rendering 59 frames, 61,950 us of Super "
                    "Resolution, 195,880 us of frame generation and "
                    "4,670 us unspent make 1,000,000. A 60th frame would "
                    "need 16,870 us and 4,670 are left. The two model "
                    "times are the GeForce RTX 5090 rows of NVIDIA's "
                    "programming guides at 4K: Super Resolution, Preset "
                    "M, 1.05 ms per frame, which NVIDIA measured without "
                    "a game and calls a rough estimate; and 4X frame "
                    "generation, 3.32 ms per rendered frame, benchmarked "
                    "across several games. Reading the 4X figure as a "
                    "cost per rendered frame is this twin's reading of "
                    "the table's heading. Slower cards give up more: the "
                    "same tables list 2.98 ms on an RTX 5070 for Super "
                    "Resolution and 5.25 ms on an RTX 5080 for 4X "
                    "generation. The render time is the illustrative "
                    "part. The models hold about 1,054 MB of video "
                    "memory at 4K, and that figure is NVIDIA's too: "
                    "about 456 MB for the Super Resolution model used in "
                    "Performance mode (Preset M) and an estimate of 598 "
                    "MB for frame generation. NVIDIA's other "
                    "statements are comparisons: the second-generation "
                    "Super Resolution transformer uses five times the "
                    "compute of the first; on GeForce RTX 40 and 50 "
                    "Series the tensor cores run it in an 8-bit "
                    "floating-point format, FP8, which NVIDIA says "
                    "doubles inference throughput; RTX 20 and 30 Series "
                    "cards lack FP8 and take a heavier performance cost, "
                    "for which NVIDIA suggests the older model; and the "
                    "DLSS 4 frame generation model is 40% faster and "
                    "uses 30% less video memory than the DLSS 3 one. "
                    "This is why the frame-rate multiple is 11.8 where "
                    "the pixel multiple is 16, why the panel is four "
                    "frames short, and why a card short of video memory "
                    "can lose more from the models than it gains."
                ),
                technical=(
                    "GPU second: render 737,500 + SR 61,950 + FG 195,880 "
                    "+ unspent 4,670 = 1,000,000 us; frame 16,870 us, so "
                    "59 fit. Model times are NVIDIA's RTX 5090 rows at "
                    "4K: SR Preset M 1.05 ms (no renderer; 2.98 ms on RTX "
                    "5070), FG 4X 3.32 ms per rendered frame (5.25 ms on "
                    "RTX 5080). Render time illustrative. Models 456 + "
                    "598 = 1,054 MB (NVIDIA guides, 4K, approximate). "
                    "NVIDIA: SR gen-2 transformer = "
                    "5x compute of gen-1; FP8 on RTX 40/50 doubles "
                    "inference throughput; RTX 20/30 heavier; DLSS 4 FG "
                    "model 40% faster, 30% less VRAM than DLSS 3's."
                ),
                expert="737.5 + 61.95 + 195.88 + 4.67 = 1000 ms (models: NVIDIA, RTX 5090). 1,054 MB models (NVIDIA, 4K).",
            ),
            scene="standard", mode="performance", fps=59, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
        dict(
            phase="shift",
            label='A heavier scene: Dynamic Multi Frame Generation shifts to 6X',
            description=L(
                novice=(
                    "The game moves into a harder scene, and drawing each "
                    "small picture now takes longer: the card manages 38 "
                    "a second where it managed 59. DLSS 4.5, the 2026 "
                    "version, has a feature for this. NVIDIA compares it "
                    "to an automatic gearbox. It watches the gap between "
                    "what the card is producing and what the screen can "
                    "show, and changes how many pictures it generates. "
                    "Here it moves up to its highest setting, six times: "
                    "five generated pictures for each one the game draws. "
                    "38 drawn plus 190 generated is 228, so the screen "
                    "looks nearly as smooth as before, 12 pictures short "
                    "of its 240. But look at the other numbers. Only 1 "
                    "pixel in 24 now comes from the game, and NVIDIA "
                    "says the same of DLSS 4.5: it can draw 23 of every "
                    "24 pixels. The game reads your hands 38 times a "
                    "second, not 59. And the newest drawn picture waits "
                    "behind five generated ones, about 22 thousandths of "
                    "a second. The smoothness was nearly kept by "
                    "spending responsiveness. NVIDIA limits this setting "
                    "to its RTX 50 cards. NVIDIA publishes how long its "
                    "network takes to make one extra picture and to make "
                    "three, and not five, so the time used here for five "
                    "is this page's own estimate from those two."
                ),
                plain=(
                    "A heavier scene takes 20 ms per rendered frame "
                    "(illustrative). Dynamic Multi Frame Generation, "
                    "released with DLSS 4.5 on 31 March 2026 for GeForce "
                    "RTX 50 Series cards, raises the multiplier towards "
                    "the display's refresh rate, here to its highest, "
                    "6X. With the models' time each rendered frame takes "
                    "25.97 ms, so 38 fit: 38 rendered + 190 generated = "
                    "228 frames, 12 short of the panel. The ledger "
                    "closes on what is shown: 78,796,800 + 236,390,400 + "
                    "1,575,936,000 = 1,891,123,200. The rendered share "
                    "falls to 1 in 24, which NVIDIA states as DLSS 4.5 "
                    "drawing 23 out of every 24 pixels with AI. Input is "
                    "read at 38 Hz, and the hold-back grows to 5 display "
                    "intervals, 21.93 ms. NVIDIA publishes no 6X time; "
                    "the 4.92 ms used is the twin's straight-line "
                    "extension of NVIDIA's 2X and 4X figures."
                ),
                standard=(
                    "The scene gets heavier, 20 ms per rendered frame "
                    "(illustrative). This is the case DLSS 4.5 added a "
                    "feature for. Dynamic Multi Frame Generation, which "
                    "NVIDIA describes as an automatic transmission, "
                    "monitors the gap between the GPU's output and the "
                    "display's refresh rate and changes the multiplier as "
                    "it runs, up to the 6X mode released with it: five "
                    "generated frames per rendered frame. NVIDIA "
                    "publishes frame generation times for 2X and 4X "
                    "only. The 6X time here, 4.92 ms per rendered frame, "
                    "is the twin's straight-line extension of NVIDIA's "
                    "two RTX 5090 figures (1.72 and 3.32 ms), and is not "
                    "NVIDIA's number. With it a rendered frame costs 20 "
                    "+ 1.05 + 4.92 = 25.97 ms and 38 fit in the second. "
                    "At 6X, 38 rendered + 190 generated = 228, so even "
                    "the highest multiplier leaves the panel 12 frames "
                    "short. The pixel ledger closes on what is displayed: "
                    "78,796,800 rendered + 236,390,400 upscaled + "
                    "1,575,936,000 generated = 1,891,123,200, and the "
                    "rendered share is exactly 1/24. NVIDIA states this "
                    "one too: its DLSS 5 pages say the DLSS 4.5 "
                    "technologies \"can use AI to draw 23 out of every 24 "
                    "pixels seen on the screen\". Every cost from the "
                    "last two steps moved the wrong way. Input is read "
                    "at 38 Hz, every 26.316 ms. The hold-back is 5 "
                    "display intervals, 21.93 ms; most of that growth "
                    "comes from the lower rendered rate, since at an "
                    "unchanged 59 rendered frames a second 6X would hold "
                    "back 14.1 ms against 4X's 12.7. And each generated "
                    "frame now spans a longer gap in game time, which "
                    "gives the model more motion to estimate. The "
                    "displayed rate moved by 8 frames in 236 while the "
                    "input rate lost 21 reads in 59, and that is the "
                    "point of watching the other counters. NVIDIA limits "
                    "Dynamic and 6X to RTX 50 Series cards, says 6X "
                    "raises 4K path-traced frame rates by up to 35% over "
                    "4X, and notes that Dynamic mode does not work with "
                    "frame-rate limiters or V-Sync."
                ),
                technical=(
                    "Scene 20,000 us/frame at 1080p (illustrative). "
                    "Dynamic MFG (DLSS 4.5, RTX 50, 31 Mar 2026) shifts "
                    "4X -> 6X. FG 6X 4,920 us (twin's linear extension "
                    "of NVIDIA's RTX 5090 2x 1.72 / 4x 3.32 ms; NVIDIA "
                    "publishes no 6X figure). Frame 25,970 us -> 38 fps; 38 + "
                    "190 = 228 frames, 12 short. Ledger 78,796,800 + "
                    "236,390,400 + 1,575,936,000 = 1,891,123,200; share "
                    "1/24. Input 38 Hz (26.316 ms); hold-back 5 x 4.386 "
                    "= 21.93 ms. GPU: 760,000 + 39,900 + 186,960 + "
                    "13,140 us. cf native 12.5 fps; 18.24x frames from "
                    "24x pixels. NVIDIA: 6X up to 35% over 4X in 4K "
                    "path-traced titles; DLSS 4.5 draws 23 of every 24 "
                    "pixels with AI."
                ),
                expert="Dynamic MFG -> 6X: 38 + 190 = 228 frames, share 1/24, input 38 Hz, hold-back 21.9 ms.",
            ),
            scene="heavy", mode="performance", fps=38, mult=6,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
    ]


def simulate() -> list[PixelState]:
    """The second as pure data, with every ledger run over it."""
    return run_steps(_steps())


def run_steps(steps: list[dict]) -> list[PixelState]:
    """Run every ledger over a list of authored stages. ``simulate()`` passes
    the trace's own stages; the failure scenario passes its own."""
    states: list[PixelState] = []
    elapsed = 0
    for i, s in enumerate(steps):
        elapsed += s["duration"]
        w, h = render_size(s["mode"])
        led = pixel_ledger(w, h, s["fps"], s["mult"], s["upscaling"], s["generating"])
        frames_out = led["rendered_frames"] + led["generated_frames"]
        num, den = share(led["rendered"], led["displayed"])
        hold = hold_back_intervals(s["mult"], s["generating"])
        fixed = s.get("fixed_share", FIXED_SHARE)
        render_us = s["fps"] * render_us_per_frame(s["scene"], w, h, fixed)
        upscale_us = s["fps"] * UPSCALE_US_PER_FRAME if s["upscaling"] else 0
        generate_us = (
            s["fps"] * generate_us_per_frame(s["mult"]) if s["generating"] else 0
        )
        cf_fps = native_fps(s["scene"], fixed)
        states.append(
            PixelState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=_active_regions(s),
                render_width_px=w,
                render_height_px=h,
                output_width_px=OUTPUT_WIDTH_PX,
                output_height_px=OUTPUT_HEIGHT_PX,
                frame_multiplier=s["mult"],
                upscaling=s["upscaling"],
                generating=s["generating"],
                paced=s["paced"],
                on_panel=s["on_panel"],
                rendered_frames=led["rendered_frames"],
                generated_frames=led["generated_frames"],
                frames_out=frames_out,
                display_slots=PANEL_HZ,
                slots_per_frame=PANEL_HZ / frames_out,
                rendered_pixels=led["rendered"],
                upscaled_pixels=led["upscaled"],
                generated_pixels=led["generated"],
                displayed_pixels=led["displayed"],
                pixels_unaccounted=(
                    led["displayed"] - led["rendered"] - led["upscaled"] - led["generated"]
                ),
                panel_pixels_per_second=PANEL_PIXELS_PER_SECOND,
                pixels_short_of_panel=PANEL_PIXELS_PER_SECOND - led["displayed"],
                rendered_share_num=num,
                rendered_share_den=den,
                rendered_pixel_share=num / den,
                input_sample_hz=float(s["fps"]),
                displayed_hz=float(frames_out),
                input_interval_ms=round(1000 / s["fps"], 3),
                display_interval_ms=round(1000 / frames_out, 3),
                hold_back_intervals=hold,
                hold_back_ms=round(hold * 1000 / frames_out, 3),
                cf_input_interval_ms=round(1000 / frames_out, 3),
                render_us=render_us,
                upscale_us=upscale_us,
                generate_us=generate_us,
                unspent_us=SECOND_US - render_us - upscale_us - generate_us,
                model_vram_mb=(
                    (UPSCALE_MODEL_VRAM_MB if s["upscaling"] else 0)
                    + (GENERATE_MODEL_VRAM_MB if s["generating"] else 0)
                ),
                cf_native_fps=cf_fps,
                frame_rate_multiple=round(frames_out / cf_fps, 3),
                pixel_multiple=led["displayed"] / led["rendered"],
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
