"""Pure pixel-ledger engine for NVIDIA DLSS (DLSS 4.5).

``simulate()`` returns the deterministic trace of one second of picture on a
3840 x 2160, 240 Hz display, assembled one stage at a time: every pixel
rendered (the counterfactual), a quarter of them rendered, Super Resolution
filling each frame out, Multi Frame Generation adding three frames per
rendered one, flip metering spacing them, the panel showing them, and then
the costs: latency, GPU time and memory, and the 6X mode. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

Very little of a step is authored. A step says which scene is on screen,
which render scale, frame rate and multiplier are set, and which stages are
running. Everything else is computed here and recomputed in
``tests/test_engine.py``:

* pixels: ``displayed == rendered + upscaled + generated`` exactly, and from
  the generate step on ``displayed`` is the panel's 1,990,656,000 a second;
* the hero counter: ``rendered / displayed`` as a fraction in lowest terms,
  1/16 at Performance mode with 4X and 1/24 with 6X;
* frames: rendered + generated frames fill the panel's 240 refresh slots;
* latency: input is read once per rendered frame, and interpolation holds the
  newest rendered frame back by ``multiplier - 1`` display intervals;
* GPU time: ``render + upscale + generate + unspent == 1,000,000`` microseconds;
* the counterfactual: the frame rate the same renderer reaches when all of
  that second goes on rendering every output pixel.

"15 of every 16 pixels" is NVIDIA's statement about DLSS 4 and "23 out of
every 24" its statement about DLSS 4.5; the ledger here reproduces both by
arithmetic. The render scales are the scaling ratios in NVIDIA's DLSS
programming guide (3.0, 2.0, 1.724, 1.5). The two video-memory figures are
NVIDIA's approximate 4K figures from its programming guides. The scene, the
frame rates, every microsecond, the linear-in-pixels render cost and the
timings are illustrative. That the newest rendered frame is held back and
shown after the generated ones is documented by NVIDIA (DLSS Frame Generation
programming guide); the millisecond figure is the twin's arithmetic on that
ordering, not a figure NVIDIA publishes.
"""

from __future__ import annotations

from math import gcd

from .leveling import L
from .models import ModeRow, PixelState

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

#: Illustrative GPU time, microseconds. A scene's cost is what the renderer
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
UPSCALE_US_PER_FRAME = 1_600
GENERATE_US_BASE = 1_200
GENERATE_US_PER_EXTRA_FRAME = 400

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


def render_us_per_frame(scene: str, render_w: int, render_h: int) -> int:
    """Illustrative render time for one frame: the scene's 1080p cost scaled
    by pixel count."""
    us = SCENE_RENDER_US_1080P[scene] * render_w * render_h
    if us % REFERENCE_RENDER_PIXELS:
        raise ValueError("render time does not land on a whole microsecond")
    return us // REFERENCE_RENDER_PIXELS


def generate_us_per_frame(multiplier: int) -> int:
    """Illustrative frame-generation time per rendered frame: one model run
    plus a smaller cost for each frame it produces."""
    return GENERATE_US_BASE + GENERATE_US_PER_EXTRA_FRAME * (multiplier - 1)


def native_fps(scene: str) -> float:
    """The counterfactual: frames per second when the whole second goes on
    rendering every output pixel of this scene."""
    return SECOND_US / render_us_per_frame(scene, OUTPUT_WIDTH_PX, OUTPUT_HEIGHT_PX)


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
     "The arithmetic behind NVIDIA's 15 of 16; used in the trace."),
    ("performance-6x", "Performance + Multi Frame Generation 6X", "performance", 6,
     "DLSS 4.5's highest multiplier; NVIDIA's 23 of 24; the trace's last step."),
    ("ultra-6x", "Ultra Performance + Multi Frame Generation 6X", "ultra-performance", 6,
     "The furthest the published settings go: 1280 x 720 rendered."),
]


def mode_table() -> list[ModeRow]:
    """The same second of 4K at 240 Hz under seven settings. Every row's
    ledger sums to the panel."""
    rows: list[ModeRow] = []
    for rid, label, mode, mult, basis in _MODE_ROWS:
        w, h = render_size(mode)
        fps = PANEL_HZ // mult
        led = pixel_ledger(w, h, fps, mult, upscaling=True, generating=mult > 1)
        num, den = share(led["rendered"], led["displayed"])
        hold = hold_back_intervals(mult, mult > 1)
        rows.append(
            ModeRow(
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
        )
    return rows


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
                    "The other 250 ms is what the later stages will "
                    "spend. Three things leave the renderer with each "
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
                    "The model takes about 1.6 ms a frame here, which is "
                    "illustrative, and about 456 MB of video memory, "
                    "which is NVIDIA's approximate figure for this model "
                    "at 4K."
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
                    "writes every output pixel. Cost: 1.6 ms a frame "
                    "(illustrative; NVIDIA's programming guide lists 1.05 "
                    "ms on a GeForce RTX 5090 and 2.98 ms on an RTX 5070 "
                    "for this model at 4K, measured without a game) and "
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
                    "497,664,000; share 1/4. +96,000 us (illustrative; "
                    "NVIDIA guide, Preset M at 4K: 1.05 ms RTX 5090 to "
                    "2.98 ms RTX 5070) and 456 MB (NVIDIA guide, ~456.02 "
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
            label="Three frames generated for each one rendered — 1 pixel in 16",
            description=L(
                novice=(
                    "The screen wants 240 pictures a second and the game "
                    "has supplied 60. Multi Frame Generation makes up the "
                    "difference. A second neural network takes two "
                    "finished pictures that follow one another, together "
                    "with the game's information about how things moved, "
                    "and produces three new pictures that belong in "
                    "between them. The game never drew these three. No "
                    "part of the game ran for them at all. Now add up the "
                    "second. There are 240 full pictures: 60 that came "
                    "from the game and 180 that were generated. Inside "
                    "each of the 60, only a quarter of the pixels were "
                    "drawn by the game. A quarter of a quarter is one "
                    "sixteenth. Out of nearly two billion pixels shown in "
                    "the second, about 124 million were drawn and the "
                    "other fifteen sixteenths were worked out by "
                    "networks. NVIDIA says the same thing about this "
                    "version of DLSS: it generates 15 of every 16 pixels. "
                    "The sums on this page are checked exactly, to the "
                    "pixel, with nothing left over."
                ),
                plain=(
                    "Multi Frame Generation at 4X produces three extra "
                    "frames for each rendered frame, so 60 rendered "
                    "frames become 240. The frame generation model works "
                    "from two consecutive finished frames and game data, "
                    "and runs once per rendered frame. The ledger gains "
                    "its third column: 180 frames x 8,294,400 = "
                    "1,492,992,000 generated pixels. Rendered 124,416,000 "
                    "+ upscaled 373,248,000 + generated 1,492,992,000 = "
                    "1,990,656,000, which is exactly what the panel shows "
                    "in a second. The rendered share is 1 in 16. NVIDIA's "
                    "own statement for DLSS 4 is that it generates 15 of "
                    "every 16 pixels."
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
                    "rendered frame to generate multiple "
                    "frames. At 4X the second now holds 60 "
                    "rendered frames and 180 generated ones. The ledger's "
                    "third column is 180 x 8,294,400 = 1,492,992,000, and "
                    "it closes: 124,416,000 rendered + 373,248,000 "
                    "upscaled + 1,492,992,000 generated = 1,990,656,000 "
                    "displayed, the panel's whole second, with zero pixels "
                    "unaccounted. The hero counter is the first term over "
                    "the sum: exactly 1/16. NVIDIA states the complement "
                    "for DLSS 4, that it generates 15 of every 16 pixels; "
                    "its page gives the figure and not the derivation, "
                    "and a quarter of the pixels in a quarter of the "
                    "frames is the arithmetic that produces it. The "
                    "generated frames are whole frames that no game code "
                    "ran for, which is where the next steps' costs come "
                    "from. Generation adds 2.4 ms per rendered frame "
                    "here, which is illustrative and optimistic: NVIDIA's "
                    "frame generation guide lists 3.32 ms for 4X at 4K on "
                    "a GeForce RTX 5090 and 5.25 ms on an RTX 5080. It "
                    "also adds about 598 MB of video memory, NVIDIA's "
                    "estimate at 4K."
                ),
                technical=(
                    "MFG 4X: 3 generated per rendered, one model run per "
                    "rendered frame (NVIDIA). 60 + 180 = 240 frames. "
                    "Ledger: 124,416,000 + 373,248,000 + 1,492,992,000 = "
                    "1,990,656,000 = 3840 x 2160 x 240; pixelsUnaccounted "
                    "0; renderedPixelShare 1/16 (NVIDIA for DLSS 4: 15 of "
                    "16 generated). +144,000 us (illustrative, 2.4 ms per "
                    "rendered frame; NVIDIA FG guide: 3.32 ms on RTX 5090 "
                    "at 4K, 4X), +598 MB (NVIDIA FG guide, 4K estimate). "
                    "Frames exist; not yet paced."
                ),
                expert="MFG 4X: 60 + 180 frames. 124.4 + 373.2 + 1493.0 = 1990.7 Mpx. Share 1/16.",
            ),
            scene="standard", mode="performance", fps=60, mult=4,
            upscaling=True, generating=True, paced=False, on_panel=False,
            duration=1000, cost=3,
        ),
        dict(
            phase="pace",
            label="Flip metering spaces 240 frames evenly",
            description=L(
                novice=(
                    "Having 240 pictures is not enough. They have to "
                    "reach the screen evenly spaced, one every 240th of a "
                    "second. The trouble is that they are not made evenly. "
                    "The three generated pictures for each pair come out "
                    "of the network in a burst. If they were shown the "
                    "moment they were ready, motion would look uneven, "
                    "fast then slow then fast, even though the count per "
                    "second was right. So the last part of the graphics "
                    "card, the part that actually sends pictures to the "
                    "screen, is given a timetable. It holds each picture "
                    "until its exact moment. NVIDIA calls this flip "
                    "metering and says it moved the job into the display "
                    "hardware of its RTX 50 cards for this purpose. The "
                    "screen has 240 slots in the second, and each slot "
                    "now gets exactly one picture."
                ),
                plain=(
                    "The 240 frames must be shown at even intervals of "
                    "4.167 ms, but they are not produced evenly: the "
                    "three generated frames for an interval are ready "
                    "almost together. Flip metering fixes the timing. "
                    "NVIDIA says GeForce RTX 50 Series cards moved this "
                    "frame pacing logic into the display engine, the "
                    "hardware that sends frames to the monitor. The frame "
                    "count meets the panel exactly: 60 rendered + 180 "
                    "generated = 240 frames for 240 refresh slots, one "
                    "frame per slot."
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
                    "The second's frame ledger closes against the panel "
                    "the same way the pixel ledger did: 60 rendered + 180 "
                    "generated = 240 frames, the panel has 240 refresh "
                    "slots, and each slot holds exactly one frame for "
                    "4.167 ms. No pixel count changes at this step. What "
                    "pacing settles is when each frame is seen, and in "
                    "particular that a rendered frame is not shown until "
                    "the generated frames that precede it have been."
                ),
                technical=(
                    "Flip metering in the display engine (NVIDIA, RTX 50): "
                    "presentation scheduled at 1/240 s = 4.167 ms. 60 + "
                    "180 = 240 frames into 240 slots, 1 slot per frame. "
                    "Pixel ledger unchanged, share 1/16."
                ),
                expert="Flip metering: 240 frames, 240 slots, 4.167 ms apart.",
            ),
            scene="standard", mode="performance", fps=60, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=False,
            duration=1000, cost=2,
        ),
        dict(
            phase="display",
            label="The panel shows 1,990,656,000 pixels; 124,416,000 were rendered",
            description=L(
                novice=(
                    "The pictures reach the screen. For one second it "
                    "shows 240 full 4K pictures, nearly two billion "
                    "pixels, in smooth motion. Put that beside where this "
                    "page started. Drawn the ordinary way, this game "
                    "managed 20 pictures a second. Now the screen is "
                    "showing 240, twelve times as many. Notice that it is "
                    "twelve times and not sixteen. The game is drawing "
                    "only a sixteenth of the pixels, but the two networks "
                    "need some of the graphics card's time themselves, "
                    "about a quarter of it here, and that time is no "
                    "longer available for drawing. These timings are "
                    "made-up but reasonable. NVIDIA's own claim for this "
                    "technology is up to eight times the frame rate in "
                    "the games it tested. The pixel count is exact: 1 "
                    "pixel in 16 came from the game."
                ),
                plain=(
                    "The panel shows 240 frames of 3840 x 2160: "
                    "1,990,656,000 pixels in the second, of which "
                    "124,416,000 were rendered. The pipeline owes the "
                    "panel nothing. Against the baseline, the frame rate "
                    "is 12 times higher (240 against 20) from 16 times "
                    "fewer rendered pixels per displayed pixel; the gap "
                    "is the GPU time the two models take, about a quarter "
                    "of the second here (illustrative). NVIDIA's claim "
                    "for DLSS 4 is up to 8X over traditional rendering."
                ),
                standard=(
                    "The panel receives 240 evenly spaced frames. The "
                    "ledger for the second is final: 1,990,656,000 "
                    "displayed = 124,416,000 rendered + 373,248,000 "
                    "upscaled + 1,492,992,000 generated, the pipeline is "
                    "zero pixels short of the panel, and the rendered "
                    "share is 1/16. Two multiples describe what happened "
                    "and they are not the same number. The pixel multiple "
                    "is 16: displayed pixels over rendered pixels. The "
                    "frame-rate multiple is 12: 240 frames a second "
                    "against the 20 the same renderer reached natively. "
                    "They differ because the models are not free. The "
                    "renderer gave up a quarter of the GPU's second to "
                    "them, so it shades 124 million pixels a second "
                    "where it shaded 166 million before. Those timings "
                    "are illustrative; NVIDIA's own claim for DLSS 4 is a "
                    "frame-rate multiple of up to 8X over brute-force "
                    "rendering in the games it tested. What the ledger "
                    "does not show is that 15 of the 16 are estimates. "
                    "How good they are is the model's whole job, and "
                    "this twin does not measure image quality."
                ),
                technical=(
                    "On panel: 240 x 8,294,400 = 1,990,656,000 px/s, "
                    "pixelsShortOfPanel 0, pixelsUnaccounted 0, share "
                    "1/16. pixelMultiple 16; frameRateMultiple 240 / 20 = "
                    "12 (models take 240,000 us of the second; "
                    "illustrative). NVIDIA: up to 8X for DLSS 4. Image "
                    "quality not modelled."
                ),
                expert="1990.7 Mpx displayed, 124.4 rendered. 16x pixels, 12x frames vs native.",
            ),
            scene="standard", mode="performance", fps=60, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=2,
        ),
        dict(
            phase="latency",
            label="The cost: input is read 60 times a second, not 240",
            description=L(
                novice=(
                    "Here is the first cost, and it is the one you can "
                    "feel. The game reads your mouse and keyboard once "
                    "for each picture it draws. It drew 60. The 180 "
                    "generated pictures were made without the game "
                    "running, so they contain nothing new from your "
                    "hands. The screen shows 240 pictures a second, but "
                    "the game is responding to you 60 times a second, "
                    "every 16.7 thousandths of a second. If all 240 were "
                    "truly drawn it would be every 4.2. There is a second "
                    "delay on top. A generated picture sits in between "
                    "two drawn ones, so the later drawn one has to exist "
                    "before the in-between ones can be made. It is "
                    "finished first and shown last, after the three "
                    "generated pictures ahead of it: a wait of three "
                    "screen refreshes, 12.5 thousandths of a second. "
                    "NVIDIA's guide for game developers describes this "
                    "wait: the drawn picture is held back so the "
                    "in-between ones can go first. The 12.5 is this "
                    "page's own arithmetic; NVIDIA gives no such number, "
                    "and says that with its Reflex feature the extra "
                    "frames have minimal impact on responsiveness. The "
                    "motion is 240 a second. The feel is 60, slightly "
                    "delayed."
                ),
                plain=(
                    "Generated frames do not sample input. The game reads "
                    "input once per rendered frame, so the input rate is "
                    "60 Hz (every 16.667 ms) while the displayed rate is "
                    "240 Hz (every 4.167 ms). Interpolation also delays "
                    "the picture: the generated frames lie between two "
                    "rendered frames, so the later rendered frame is "
                    "shown after the three generated before it, a "
                    "hold-back of 3 display intervals, 12.5 ms. NVIDIA's "
                    "Frame Generation programming guide documents the "
                    "ordering (the rendered frame is held back and shown "
                    "after the generated ones). The 12.5 ms is the "
                    "twin's arithmetic on that ordering, not a figure "
                    "from NVIDIA, which says that with Reflex the "
                    "additional frames have minimal impact on "
                    "responsiveness."
                ),
                standard=(
                    "The first honest cost. A generated frame is made "
                    "from two finished frames; no game code runs for it, "
                    "so it carries no new input. Input is read once per "
                    "rendered frame: 60 times a second, 16.667 ms apart, "
                    "while frames reach the eye 240 times a second, "
                    "4.167 ms apart. Had all 240 been rendered, input "
                    "would be read every 4.167 ms. The displayed rate "
                    "describes motion smoothness; responsiveness follows "
                    "the rendered rate. Interpolation adds a second term. "
                    "The three generated frames lie between rendered "
                    "frames N and N+1, so N+1 must be complete before "
                    "they can be made, and it is then shown after them: "
                    "held back by 3 display intervals, 12.5 ms, plus the "
                    "model's own time. The ordering is NVIDIA's own: its "
                    "Frame Generation programming guide says the later "
                    "rendered frame \"is essentially held back\" so the "
                    "interpolated frames can be shown in order, and that "
                    "with Multi Frame Generation the pacer shows \"three "
                    "generated frames followed by one rendered frame\". "
                    "The 12.5 ms is the twin's arithmetic on that "
                    "ordering with even spacing, and not a measurement. "
                    "NVIDIA publishes no per-multiplier latency figure in "
                    "the guide or on its DLSS pages; it requires Reflex, "
                    "its low-latency feature, with frame generation, and "
                    "says the additional frames then have minimal impact "
                    "on responsiveness. "
                    "The practical reading is the one NVIDIA's settings "
                    "imply: frame generation multiplies a frame rate that "
                    "is already responsive enough, and does not repair "
                    "one that is not."
                ),
                technical=(
                    "inputSampleHz 60 vs displayedHz 240: 16.667 ms vs "
                    "4.167 ms (cf: 4.167 ms if all frames were rendered). "
                    "Interpolation hold-back = (4 - 1) x 4.167 = 12.5 ms "
                    "before model time (twin's arithmetic on the ordering "
                    "NVIDIA's FG programming guide documents: generated "
                    "frames first, the held-back rendered frame last). "
                    "NVIDIA: with Reflex, minimal impact to "
                    "responsiveness; no per-multiplier figure published. "
                    "Ledger unchanged."
                ),
                expert="Input 60 Hz under 240 Hz output. Hold-back 3 intervals = 12.5 ms.",
            ),
            scene="standard", mode="performance", fps=60, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=5,
        ),
        dict(
            phase="cost",
            label="The cost: GPU time and memory for the models",
            description=L(
                novice=(
                    "The second cost is inside the graphics card. The "
                    "networks are programs, and running them takes time "
                    "and memory that the game then cannot use. In this "
                    "example the card's second is divided like this: 750 "
                    "thousandths go on drawing the 60 small pictures, 96 "
                    "on enlarging them, 144 on generating the extra "
                    "pictures, and 10 are left over. The networks also "
                    "hold about 1,054 megabytes of the card's memory, "
                    "which matters on cards that have little. The memory "
                    "figure is NVIDIA's own estimate from its guides for "
                    "game developers. The times are made up to be "
                    "plausible, and they are on the kind side: NVIDIA's "
                    "guides list longer times for generating pictures "
                    "than this example uses. NVIDIA also says that its newest "
                    "enlarging network needs five times the computing "
                    "work of the previous one, and that older cards, the "
                    "RTX 20 and 30 series, pay a heavier price for it "
                    "because they lack a faster number format the newer "
                    "cards have. The work itself runs on a part of the "
                    "card called tensor cores, built for exactly this "
                    "kind of arithmetic."
                ),
                plain=(
                    "The models run on the GPU and take time and memory "
                    "from the game. The second's GPU time here: 750 ms "
                    "rendering, 96 ms Super Resolution, 144 ms frame "
                    "generation, 10 ms unspent, which is 1,000 ms. These "
                    "times are illustrative. The models hold about 1,054 "
                    "MB of video memory, which is NVIDIA's estimate: 456 "
                    "MB for Super Resolution and 598 MB for frame "
                    "generation at 4K. NVIDIA's programming guides also "
                    "list run times, and its frame generation figure "
                    "(3.32 ms per rendered frame for 4X at 4K on a "
                    "GeForce RTX 5090) is higher than the 2.4 ms used "
                    "here. NVIDIA's other statements are "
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
                    "750,000 us rendering 60 frames, 96,000 us of Super "
                    "Resolution, 144,000 us of frame generation and "
                    "10,000 us unspent make 1,000,000. Those times are "
                    "illustrative. The models hold about 1,054 MB of "
                    "video memory at 4K, and that figure is NVIDIA's: its "
                    "programming guides give about 456 MB for the Super "
                    "Resolution model used in Performance mode (Preset "
                    "M) and an estimate of 598 MB for frame generation. "
                    "The same guides publish run times: Super Resolution, "
                    "measured without a game, takes 1.05 ms per "
                    "4K frame on a GeForce RTX 5090 and 2.98 ms on an RTX "
                    "5070, so the 1.6 ms here is inside NVIDIA's range; "
                    "4X frame generation at 4K, measured in games, costs 3.32 ms per "
                    "rendered frame on an RTX 5090 and 5.25 ms on an RTX "
                    "5080, so the 2.4 ms here is lower than NVIDIA "
                    "lists for any card, and a real card gives up more "
                    "of its second than this trace shows. NVIDIA's other "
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
                    "This is why the frame-rate multiple is 12 where the "
                    "pixel multiple is 16, and why a card short of video "
                    "memory can lose more from the models than it gains."
                ),
                technical=(
                    "GPU second: render 750,000 + SR 96,000 + FG 144,000 "
                    "+ unspent 10,000 = 1,000,000 us (illustrative); "
                    "models 456 + 598 = 1,054 MB (NVIDIA guides, 4K, "
                    "approximate). NVIDIA guides, 4K: SR Preset M 1.05 "
                    "ms (RTX 5090) to 2.98 ms (RTX 5070) vs 1.6 ms here; "
                    "FG 4X 3.32 ms (RTX 5090), 5.25 ms (RTX 5080) vs 2.4 "
                    "ms here. NVIDIA: SR gen-2 transformer = "
                    "5x compute of gen-1; FP8 on RTX 40/50 doubles "
                    "inference throughput; RTX 20/30 heavier; DLSS 4 FG "
                    "model 40% faster, 30% less VRAM than DLSS 3's."
                ),
                expert="750 + 96 + 144 + 10 = 1000 ms (illustrative). 1,054 MB models (NVIDIA, 4K).",
            ),
            scene="standard", mode="performance", fps=60, mult=4,
            upscaling=True, generating=True, paced=True, on_panel=True,
            duration=1000, cost=3,
        ),
        dict(
            phase="shift",
            label="A heavier scene: Dynamic Multi Frame Generation shifts to 6X",
            description=L(
                novice=(
                    "The game moves into a harder scene, and drawing each "
                    "small picture now takes longer: the card manages 40 "
                    "a second where it managed 60. DLSS 4.5, the 2026 "
                    "version, has a feature for this. NVIDIA compares it "
                    "to an automatic gearbox. It watches the gap between "
                    "what the card is producing and what the screen can "
                    "show, and changes how many pictures it generates. "
                    "Here it moves up to its highest setting, six times: "
                    "five generated pictures for each one the game draws. "
                    "40 drawn plus 200 generated is still 240, so the "
                    "screen looks as smooth as before. But look at the "
                    "other numbers. Only 1 pixel in 24 now comes from the "
                    "game, and NVIDIA says the same of DLSS 4.5: it can "
                    "draw 23 of every 24 pixels. The game reads your "
                    "hands 40 times a second, "
                    "not 60. And the newest drawn picture waits behind "
                    "five generated ones, about 21 thousandths of a "
                    "second. The smoothness was kept by spending "
                    "responsiveness. NVIDIA limits this setting to its "
                    "RTX 50 cards."
                ),
                plain=(
                    "A heavier scene takes 20 ms per rendered frame "
                    "(illustrative), so the renderer reaches 40 frames a "
                    "second. Dynamic Multi Frame Generation, released "
                    "with DLSS 4.5 on 31 March 2026 for GeForce RTX 50 "
                    "Series cards, raises the multiplier to hold the "
                    "display's refresh rate: at 6X, 40 rendered + 200 "
                    "generated = 240 frames. The ledger closes again: "
                    "82,944,000 + 248,832,000 + 1,658,880,000 = "
                    "1,990,656,000. The rendered share falls to 1 in 24, "
                    "which NVIDIA states as DLSS 4.5 drawing 23 out of "
                    "every 24 pixels with AI. Input is read at 40 Hz, and "
                    "the hold-back grows to 5 display intervals, "
                    "20.833 ms."
                ),
                standard=(
                    "The scene gets heavier, 20 ms per rendered frame "
                    "(illustrative), and the renderer falls to 40 frames "
                    "a second. This is the case DLSS 4.5 added a feature "
                    "for. Dynamic Multi Frame Generation, which NVIDIA "
                    "describes as an automatic transmission, monitors "
                    "the gap between the GPU's output and the display's "
                    "refresh rate and changes the multiplier as it runs, "
                    "up to the 6X mode released with it: five generated "
                    "frames per rendered frame. At 6X, 40 rendered + 200 "
                    "generated = 240, so the panel still gets one frame "
                    "per slot. The pixel ledger closes on the same total "
                    "with different terms: 82,944,000 rendered + "
                    "248,832,000 upscaled + 1,658,880,000 generated = "
                    "1,990,656,000, and the rendered share is exactly "
                    "1/24. NVIDIA states this one too: its DLSS 5 pages "
                    "say the DLSS 4.5 technologies \"can use AI to draw 23 "
                    "out of every 24 pixels seen on the screen\". Every "
                    "cost from the last two steps moved the "
                    "wrong way. Input is read at 40 Hz, every 25 ms. The "
                    "hold-back is 5 display intervals, 20.833 ms; almost "
                    "all of that growth comes from the lower rendered "
                    "rate, since at an unchanged 60 rendered frames a "
                    "second 6X would hold back 13.9 ms against 4X's "
                    "12.5. And "
                    "each generated frame now spans a longer gap in game "
                    "time, which gives the model more motion to estimate. "
                    "The displayed rate did not change at all, and that "
                    "is the point of watching the other counters. NVIDIA "
                    "limits Dynamic and 6X to RTX 50 Series cards, says "
                    "6X raises 4K path-traced frame rates by up to 35% "
                    "over 4X, and notes that Dynamic mode does not work "
                    "with frame-rate limiters or V-Sync."
                ),
                technical=(
                    "Scene 20,000 us/frame at 1080p (illustrative) -> 40 "
                    "fps. Dynamic MFG (DLSS 4.5, RTX 50, 31 Mar 2026) "
                    "shifts 4X -> 6X: 40 + 200 = 240 frames. Ledger "
                    "82,944,000 + 248,832,000 + 1,658,880,000 = "
                    "1,990,656,000; share 1/24. Input 40 Hz (25 ms); "
                    "hold-back 5 x 4.167 = 20.833 ms. GPU: 800,000 + "
                    "64,000 + 128,000 + 8,000 us. cf native 12.5 fps; "
                    "19.2x frames from 24x pixels. NVIDIA: 6X up to 35% "
                    "over 4X in 4K path-traced titles; DLSS 4.5 draws 23 "
                    "of every 24 pixels with AI."
                ),
                expert="Dynamic MFG -> 6X: 40 + 200 frames, share 1/24, input 40 Hz, hold-back 20.8 ms.",
            ),
            scene="heavy", mode="performance", fps=40, mult=6,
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
        render_us = s["fps"] * render_us_per_frame(s["scene"], w, h)
        upscale_us = s["fps"] * UPSCALE_US_PER_FRAME if s["upscaling"] else 0
        generate_us = (
            s["fps"] * generate_us_per_frame(s["mult"]) if s["generating"] else 0
        )
        cf_fps = native_fps(s["scene"])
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
