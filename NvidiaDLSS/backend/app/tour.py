"""The narrated tour of NVIDIA DLSS — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
follow one second of 4K output as it is assembled, pin the trace at the
moments that carry the story, and narrate each one. The frontend player owns
the clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``one-pixel-in-sixteen``: the ledger strip, where one
quarter of one frame in four is rendered. Every claim the scripts make is one
the engine, the anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PipelineAnatomy`` is unchanged. The peel goes from the outside in:

    0  what the player can touch: the game, the mouse and keyboard, the panel
    1  what is inside the graphics card, and the ledger of what it produced
"""

from __future__ import annotations

from twinkit.glossary import term
from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import PipelineAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "one-pixel-in-sixteen"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="rtx5090-palit-card",
        url="/photos/rtx5090-palit-card-1600.webp",
        caption=(
            "A GeForce RTX 5090 (a Palit GameRock card). DLSS is software; this "
            "is the kind of hardware it runs on. The tensor cores and the video "
            "memory this map draws are under the cooler."
        ),
        credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "rtx5090-palit-card": ["tensor-cores", "vram"],
}

_OUTSIDE = 0
_INSIDE = 1


def layer_map(anatomy: PipelineAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its zone so a new region lands
    somewhere sensible without an edit here."""
    return {
        region.id: _OUTSIDE if region.zone in {"pc", "display"} else _INSIDE
        for region in anatomy.regions
    }


def build_tour(anatomy: PipelineAnatomy) -> Tour:
    """The pixel tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    quarters = ["px-rendered", "px-upscaled-1", "px-upscaled-2", "px-upscaled-3"]
    upscaled = quarters[1:]
    generated = ["frame-gen-1", "frame-gen-2", "frame-gen-3"]
    buffers = ["buf-color", "buf-depth", "buf-motion"]

    steps = [
        TourStep(
            id="a-second-of-4k",
            title="One second of 4K, drawn the ordinary way",
            script=L(
                novice=(
                    "This is a map of how a game's picture gets to a "
                    "screen. Along the top, from left to right: the game "
                    "and your mouse and keyboard, then the inside of the "
                    "graphics card, then the screen. Along the bottom is a "
                    "strip of four pictures, which we will come to. Start "
                    "with no help switched on. The screen is a 4K screen "
                    "that can show a new picture 240 times a second, which "
                    "comes to nearly two billion coloured dots, or pixels, "
                    "every second. The game has to work out each one, and "
                    "this game is demanding. It manages 20 pictures a "
                    "second, a made-up but plausible figure. Every pixel "
                    "you see was truly drawn by the game. Remember the 20."
                ),
                standard=(
                    "NVIDIA DLSS, drawn as a pipeline over a ledger. Top "
                    "row: the game and the player's input, the GPU, the "
                    "panel. Bottom strip: four frames to scale. Begin with "
                    "DLSS off. The panel is 3840 x 2160 at 240 Hz, "
                    "1,990,656,000 pixels a second. The game renders every "
                    "pixel and this scene takes 50 ms a frame "
                    "(illustrative): 20 frames a second, 165,888,000 "
                    "pixels, each frame repeated for twelve refreshes. The "
                    "rendered share of what is displayed is 1/1. The 20 "
                    "is the baseline for everything that follows."
                ),
                expert=(
                    "DLSS off: native 4K at 20 fps, 165.9 Mpx/s against a "
                    "1,990.7 Mpx/s panel. Share 1/1."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["renderer", "panel"],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="render-a-quarter",
            title="Render a quarter, and say how it moved",
            script=L(
                novice=(
                    "Now the first change. The game stops drawing pictures "
                    "at the screen's full size. It draws them at half the "
                    "width and half the height, which is a quarter of the "
                    "pixels, so it can make 60 a second where it made 20. "
                    "And it hands over more than a picture. The three "
                    "small blocks are what leaves the renderer each time: "
                    "the colours, the depth of everything in view, and "
                    "motion vectors, which record for every pixel which "
                    "way that bit of the scene just moved. A film has "
                    "none of this. A game has it exactly, because the "
                    "game is the one moving things. The later stages rely "
                    "on it."
                ),
                standard=(
                    "DLSS Super Resolution in Performance mode: the "
                    "renderer draws 1920 x 1080, half the output on each "
                    "axis and a quarter of the pixels, and reaches 60 "
                    "frames a second in 750 ms of the GPU's second "
                    "(illustrative). Three buffers leave it with each "
                    "frame: colour, depth, and motion vectors, "
                    + term("motion vector", "the per-pixel record of where each surface was in the previous frame")
                    + ". The camera is also jittered by a "
                    "sub-pixel offset each frame. So far the ledger has "
                    "one column: 124,416,000 rendered pixels, in frames "
                    "too small for the panel."
                ),
                expert=(
                    "Performance mode: 1080p60 with depth, motion vectors "
                    "and jitter. 124.4 Mpx/s rendered."
                ),
            ),
            camera=frame("game", "renderer", *buffers, "vram"),
            region_ids=["renderer", *buffers],
            layer_reveal=_INSIDE,
            trace_cursor=1,
            duration_ms=30_000,
        ),
        TourStep(
            id="upscale-from-history",
            title="Super Resolution fills the frame out",
            script=L(
                novice=(
                    "Each small picture has to become a full-size one. "
                    "The block that lights now is a neural network, a "
                    "program NVIDIA trained on a great many high-quality "
                    "pictures. It does not simply stretch the small "
                    "picture. It looks at the new picture, at the depth "
                    "and motion information, and at the full-size "
                    "pictures it made a moment ago, kept in the block "
                    "beside it. Because the game shifts its viewpoint "
                    "very slightly every time, those recent pictures "
                    "together hold more detail than any one. The network "
                    "lines them up and works out a 4K picture. Each one "
                    "has 8.3 million pixels, and the game drew 2.1 "
                    "million. One pixel in four is the game's."
                ),
                standard=(
                    "Super Resolution reconstructs 3840 x 2160 from each "
                    "1920 x 1080 frame, using depth, motion vectors and "
                    "its own previous output, the frame history beside "
                    "it. Since DLSS 4 the network is a transformer; DLSS "
                    "4.5 replaced it with a second-generation model that "
                    "NVIDIA says uses five times the compute of the "
                    "first. In ray-traced games, Ray Reconstruction is "
                    "the variant that also does the denoising. The ledger "
                    "gains a column: 124,416,000 rendered + 373,248,000 "
                    "upscaled = 497,664,000, a rendered share of 1/4. It "
                    "costs 1.05 ms a frame on the tensor cores (NVIDIA's "
                    "figure for a GeForce RTX 5090 at 4K) and about 456 "
                    "MB of video memory (NVIDIA's approximate figure at "
                    "4K)."
                ),
                expert=(
                    "SR transformer: 1080p + depth + MVs + history -> "
                    "2160p. 124.4 + 373.2 Mpx/s. Share 1/4."
                ),
            ),
            camera=frame(*buffers, "sr-model", "fg-model", "history", "tensor-cores"),
            region_ids=["sr-model", "history", "buf-depth", "buf-motion", "tensor-cores"],
            layer_reveal=_INSIDE,
            trace_cursor=2,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "So far the game draws one pixel in every four that reach "
                        "the screen, and a network fills in the other three. Now "
                        "frame generation at 4X is switched on, which adds three "
                        "whole made-up frames after every frame the game draws. "
                        "What share of the pixels on the screen do you think the "
                        "game itself draws now?"
                    ),
                    standard=(
                        "With Performance upscaling the rendered share is 1/4. "
                        "Multi Frame Generation at 4X now adds three generated "
                        "frames for each rendered one. What share of the displayed "
                        "pixels did the game render?"
                    ),
                    expert=(
                        "Performance SR (1/4) plus MFG 4X: rendered share of "
                        "displayed pixels?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Still one in four. Frame generation adds frames, so it "
                            "changes how smooth the picture is and not the share"
                        ),
                        standard=(
                            "Still 1/4: frame generation changes the frame rate, not "
                            "the share"
                        ),
                        expert=(
                            "1/4, unchanged"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One in seven. There is one drawn quarter, next to three "
                            "filled-in quarters and three made-up frames"
                        ),
                        standard=(
                            "1/7: one rendered quarter beside three upscaled quarters "
                            "and three generated frames"
                        ),
                        expert=(
                            "1/7, counting pieces"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "One in sixteen. The game draws a quarter of the pixels, "
                            "and only in a quarter of the frames"
                        ),
                        standard=(
                            "1/16: a quarter of the pixels in a quarter of the frames"
                        ),
                        expert=(
                            "1/16 = 1/4 x 1/4"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The game draws a quarter of each of its own frames, and "
                        "with three made-up frames after each one, its frames are "
                        "only a quarter of what is shown. A quarter of a quarter "
                        "is one sixteenth. The twin's count for one second agrees "
                        "to the pixel: 122,342,400 drawn, 367,027,200 filled in "
                        "and 1,468,108,800 in made-up frames, which add up to the "
                        "1,957,478,400 the screen shows. The game draws 59 "
                        "frames in that second and not 60, because the network "
                        "that makes the extra frames takes time too, and the "
                        "share is one sixteenth either way. NVIDIA says the same "
                        "thing the other way round for DLSS 4: 15 of every 16 "
                        "pixels are generated."
                    ),
                    standard=(
                        "At 4X, and at NVIDIA's published 3.32 ms of frame "
                        "generation per rendered frame, the second holds 59 "
                        "rendered frames and 177 generated ones, and the ledger "
                        "closes: 122,342,400 rendered + 367,027,200 upscaled + "
                        "1,468,108,800 generated = 1,957,478,400 displayed. The "
                        "rendered share is exactly 1/16 at any frame count. NVIDIA states it for DLSS 4 as 15 of every 16 "
                        "pixels generated; a quarter of the pixels in a quarter of "
                        "the frames is the arithmetic that gives it."
                    ),
                    expert=(
                        "122.3 + 367.0 + 1,468.1 = 1,957.5 Mpx: rendered share "
                        "1/16 (NVIDIA: 15 of 16 generated)."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One pixel in sixteen",
            script=L(
                novice=(
                    "Now look at the strip of four pictures. This is what "
                    "the screen shows in the time it takes the game to "
                    "draw once. The first picture is the one the game "
                    "drew, enlarged. It is cut into four equal parts, and "
                    "only one part, the bright one, stands for pixels the "
                    "game really worked out. The other three parts were "
                    "filled in by the first network. The next three "
                    "pictures were not drawn by the game at all. A second "
                    "network, Multi Frame Generation, made them to sit in "
                    "between the game's pictures. So count the bright "
                    "part against the whole strip. It is one quarter of "
                    "one picture in four: one sixteenth. The drawing is "
                    "to scale. Over the whole second that is about 122 "
                    "million pixels drawn out of nearly two billion "
                    "shown, and the three kinds add up exactly. The "
                    "second network takes time of its own, the time "
                    "NVIDIA publishes for its fastest card, so the game "
                    "draws 59 pictures in the second and the screen gets "
                    "236, four fewer than it could show. The share does "
                    "not depend on that. NVIDIA "
                    "says the same of this version of DLSS: it generates "
                    "15 of every 16 pixels."
                ),
                standard=(
                    "The ledger strip is one rendered-frame interval as "
                    "the panel shows it: four frames, to scale. Multi "
                    "Frame Generation at 4X made the three on the right "
                    "from the rendered frames on either side; no game "
                    "code ran for them. In the first frame, one quarter "
                    "is rendered and three are upscaled. The rendered "
                    "quarter is one sixteenth of the strip's area, and "
                    "the second's ledger says the same to the pixel: "
                    "122,342,400 rendered + 367,027,200 upscaled + "
                    "1,468,108,800 generated = 1,957,478,400 displayed, "
                    "nothing unaccounted. Generation costs 3.32 ms per "
                    "rendered frame, NVIDIA's figure for 4X at 4K on a "
                    "GeForce RTX 5090, so 59 rendered frames fit in the "
                    "second and the panel gets 236 of its 240. The share "
                    "is 1/16 at any frame count. NVIDIA states it for DLSS 4 as "
                    "15 of every 16 pixels generated. A quarter of the "
                    "pixels in a quarter of the frames is the arithmetic "
                    "that gives it."
                ),
                expert=(
                    "MFG 4X, 59 + 177 frames: 122.3 + 367.0 + 1,468.1 = "
                    "1,957.5 Mpx. Rendered share 1/16 (NVIDIA: 15 of 16)."
                ),
            ),
            camera=frame(*quarters, *generated, "fg-model"),
            region_ids=[*quarters, *generated, "fg-model"],
            layer_reveal=_INSIDE,
            trace_cursor=3,
            duration_ms=36_000,
        ),
        TourStep(
            id="one-frame-per-slot",
            title="One frame per refresh slot",
            script=L(
                novice=(
                    "Having enough pictures is not the same as showing "
                    "them smoothly. The three generated pictures come out "
                    "of the network almost together, and if they went to "
                    "the screen as they arrived, motion would stutter: "
                    "fast, then slow. The band under the strip is the "
                    "screen's timetable, four slots for these four "
                    "pictures. The last part of the graphics card holds "
                    "every picture until its slot comes round. NVIDIA "
                    "calls this flip metering and built it into the "
                    "display hardware of its RTX 50 cards. Across the "
                    "second the screen has 240 slots and there are 236 "
                    "pictures. A screen that can change its own pace "
                    "shows them evenly; one that cannot shows an old "
                    "picture again in 4 of the slots."
                ),
                standard=(
                    "A frame rate is a count; smoothness is a spacing. "
                    "The generated frames of an interval leave the model "
                    "nearly together, so something must hold each one "
                    "until its moment. NVIDIA calls it flip metering and "
                    "says the RTX 50 Series moved that pacing logic into "
                    "the display engine. The slot band is the timetable: "
                    "four slots for these four frames. Over the second, "
                    "59 rendered + 177 generated = 236 frames for 240 "
                    "slots, 4.237 ms apart when spaced evenly, where a "
                    "full panel would have one every 4.167 ms. A "
                    "variable-refresh panel follows the frames; a fixed "
                    "one repeats a frame in 4 slots, which is the twin's "
                    "arithmetic. No pixel count changes here; what is "
                    "settled is when each frame is seen."
                ),
                expert=(
                    "Flip metering: 59 + 177 = 236 frames for 240 slots, "
                    "4.237 ms apart."
                ),
            ),
            camera=frame(*quarters, *generated, "slot-band", "flip-meter"),
            region_ids=["flip-meter", "slot-band", *generated],
            layer_reveal=_INSIDE,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="input-follows-the-rendered-rate",
            title="Input follows the rendered rate",
            script=L(
                novice=(
                    "Now the cost you can feel. Look under the strip. "
                    "There is one small bar, under the first picture "
                    "only. It marks the moment the game read your mouse "
                    "and keyboard. The game does that once for each "
                    "picture it draws, and it drew one of these four. "
                    "The other three were made without the game running, "
                    "so they hold nothing new from your hands. The screen "
                    "shows 236 pictures a second, but the game answers "
                    "you 59 times a second. There is a second delay too. "
                    "The in-between pictures need the picture after them "
                    "to exist first, so that later picture is finished "
                    "and then waits while the three ahead of it are "
                    "shown: three slots, 12.7 thousandths of a second. "
                    "NVIDIA's guide for game makers describes that wait. "
                    "The 12.7 is this page's own arithmetic, not "
                    "NVIDIA's. NVIDIA says that with its Reflex feature "
                    "the extra frames have minimal impact on "
                    "responsiveness."
                ),
                standard=(
                    "The first honest cost. There is one input sample in "
                    "this interval and it is drawn under the only frame "
                    "it reaches. A generated frame is made from finished "
                    "frames, so it carries no input: the game reads input "
                    "59 times a second, 16.949 ms apart, under a picture "
                    "that changes every 4.237 ms. Interpolation adds a "
                    "hold-back as well. The generated frames lie between "
                    "two rendered ones, so the later rendered frame is "
                    "shown after them: three display intervals, 12.712 ms. "
                    "NVIDIA's Frame Generation programming guide "
                    "documents that order, the rendered frame held back "
                    "and shown after the generated ones. The 12.712 ms is "
                    "the twin's arithmetic on it; NVIDIA publishes no "
                    "such figure and says that with "
                    "Reflex the additional frames have minimal impact on "
                    "responsiveness. The displayed rate describes motion. "
                    "Responsiveness follows the rendered rate."
                ),
                expert=(
                    "Input 59 Hz under 236 Hz output; hold-back 3 "
                    "intervals = 12.712 ms (twin's arithmetic; ordering per "
                    "NVIDIA's FG guide)."
                ),
            ),
            camera=frame(*quarters, *generated, "slot-band", "sample-tick"),
            region_ids=["sample-tick", "px-rendered", *generated, "slot-band"],
            layer_reveal=_INSIDE,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="what-the-models-cost",
            title="What the networks cost",
            script=L(
                novice=(
                    "The second cost is inside the graphics card. The two "
                    "networks are programs, and they run on a part of the "
                    "card called tensor cores, built for this kind of "
                    "arithmetic. The time they take is time the game "
                    "cannot use for drawing. In this example, nearly "
                    "three quarters of the card's second goes on drawing "
                    "and just over a quarter on the networks. They also "
                    "hold about 1,054 megabytes of the card's memory. "
                    "The networks' times and the memory are NVIDIA's own "
                    "published figures for its fastest card; only the "
                    "game's drawing time is made up. This is why the "
                    "screen shows nearly twelve times as many pictures as "
                    "at the start and not sixteen times, even though the game "
                    "draws a sixteenth of the pixels. NVIDIA says its "
                    "newest enlarging network needs five times the "
                    "computing work of the one before, and that its older "
                    "cards pay more for it."
                ),
                standard=(
                    "The second honest cost. Inference runs on the "
                    "tensor cores and comes out of the same second as "
                    "rendering: 737,500 us rendering + 61,950 Super "
                    "Resolution + 195,880 frame generation + 4,670 "
                    "unspent = 1,000,000. The two model times are "
                    "NVIDIA's published ones for a GeForce RTX 5090 at "
                    "4K, 1.05 ms and 3.32 ms per rendered frame; the "
                    "render time is illustrative. A 60th frame would "
                    "need 16,870 us, so the second holds 59. The models "
                    "hold about 1,054 MB of video memory (NVIDIA's "
                    "approximate 4K figures, 456 + 598). That "
                    "is why the frame-rate multiple over native is 11.8 "
                    "where the pixel multiple is 16. NVIDIA's own "
                    "statements are comparisons: the DLSS 4.5 Super "
                    "Resolution model uses five times the compute of the "
                    "first transformer, RTX 40 and 50 Series cards run it "
                    "in FP8, and RTX 20 and 30 Series cards take a "
                    "heavier cost."
                ),
                expert=(
                    "737.5 + 61.95 + 195.88 + 4.67 = 1,000 ms (models: "
                    "NVIDIA, RTX 5090); 1,054 MB (NVIDIA). 11.8x frames "
                    "from 16x pixels."
                ),
            ),
            camera=frame("renderer", "sr-model", "fg-model", "tensor-cores", "vram"),
            region_ids=["renderer", "sr-model", "fg-model", "tensor-cores", "vram"],
            layer_reveal=_INSIDE,
            trace_cursor=7,
            duration_ms=30_000,
            photo_id="rtx5090-palit-card",
        ),
        TourStep(
            id="sixth-gear",
            title="A heavier scene, and 6X",
            script=L(
                novice=(
                    "The whole map again. The game has moved into a "
                    "harder scene and now draws 38 pictures a second, not "
                    "59. The 2026 version, DLSS 4.5, responds the way "
                    "an automatic gearbox does, which is NVIDIA's own "
                    "comparison: it changes up. It now generates five "
                    "pictures for each one drawn. 38 and 190 make 228, so "
                    "the screen looks nearly as smooth, 12 pictures short "
                    "of its 240. But only 1 "
                    "pixel in 24 now comes from the game, the game "
                    "listens to your hands 38 times a second, and the "
                    "newest drawn picture waits behind five others. The "
                    "strip on this map shows the earlier setting, with "
                    "three generated pictures; here there would be five. "
                    "So that is DLSS. Most of what you see was worked "
                    "out, not drawn. The count of pixels is exact. How "
                    "good the worked-out pixels look is the networks' "
                    "whole job, and this page does not measure it."
                ),
                standard=(
                    "The whole pipeline, in a heavier scene: 20 ms per "
                    "rendered frame (illustrative). "
                    "Dynamic Multi Frame Generation, released with DLSS "
                    "4.5 on 31 March 2026 for RTX 50 Series cards, shifts "
                    "the multiplier towards the refresh rate, here to "
                    "6X. With the models a frame costs 25.97 ms and 38 "
                    "fit: 38 rendered + 190 generated = 228, 12 short of "
                    "the panel. The ledger closes on what is shown, "
                    "78,796,800 + 236,390,400 + 1,575,936,000 = "
                    "1,891,123,200, and the rendered "
                    "share is 1/24, which NVIDIA states as DLSS 4.5 "
                    "drawing 23 of every 24 pixels with AI. Input is read "
                    "at 38 Hz and the hold-back is five intervals, 21.93 "
                    "ms. The displayed rate moved by 8 frames; the input "
                    "rate lost 21 reads of 59. NVIDIA says 6X raises 4K "
                    "path-traced frame rates by up to 35% over 4X. "
                    "NVIDIA publishes no 6X run time; the 4.92 ms used "
                    "is the twin's straight line through NVIDIA's 2X and "
                    "4X figures. The pixel arithmetic here is exact, the "
                    "render times are illustrative, and image quality is "
                    "not modelled."
                ),
                expert=(
                    "Dynamic MFG to 6X at 38 fps: share 1/24, input 38 "
                    "Hz, hold-back 21.9 ms. 228 of 240 Hz."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["fg-model", "panel", "sample-tick"],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=34_000,
        ),
    ]

    return Tour(
        id="dlss-tour",
        title="One second of pixels",
        intro=L(
            novice=(
                "A guided walk through one second of a game's picture, "
                "counting which pixels the game drew and which were worked "
                "out for it, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one second of 4K output as DLSS "
                "assembles it. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated pixel ledger. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PipelineAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
