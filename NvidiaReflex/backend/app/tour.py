"""The narrated tour of NVIDIA Reflex — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one mouse click along the map from the mouse to the panel, pin
the trace at the stages that carry the story, and narrate each one. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``queue-deleted``: the frame reaches the GPU with 0 ms
in the render queue where the same frame loop with Reflex off waits 16 ms
(6 ms blocked, 10 ms queued). The click's latency is read off one clock
throughout; the stage times are never added (NVIDIA: they overlap).
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PipelineAnatomy`` is unchanged. The peel follows the click:

    0  outside the game: the mouse, the input buffer, the latency markers
    1  the CPU side: the frame pacer, simulation, submission, the driver
    2  the GPU side: the render queue, the GPU, Frame Warp, scanout, display
"""

from __future__ import annotations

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
SIGNATURE_STEP_ID = "queue-deleted"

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
            "A GeForce RTX 5090 (a Palit GameRock card). Reflex is software in "
            "the game and the driver; this is an example of the graphics card the"
            " GPU stage of the pipeline is."
        ),
        credit="PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "rtx5090-palit-card": ["gpu"],
}

_OUTSIDE = 0
_CPU = 1
_GPU = 2


def layer_map(anatomy: PipelineAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"peripheral", "input", "markers"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"pacer", "simulation", "submission", "driver"}:
            layers[region.id] = _CPU
        else:
            layers[region.id] = _GPU
    return layers


def build_tour(anatomy: PipelineAnatomy) -> Tour:
    """The Reflex tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-click-to-photons",
            title="One click, on its way to photons",
            script=L(
                novice=(
                    "This is the path a mouse click takes to become light "
                    "on a screen. Read the row from left to right: the "
                    "mouse, the place where the click waits to be noticed, "
                    "the game's logic, the list of things to draw, the "
                    "driver, the graphics chip, the cable and the monitor. "
                    "Every stop takes a little time, measured in "
                    "milliseconds, thousandths of a second. In this game "
                    "the graphics chip, or GPU, is the slow part: it needs "
                    "10 milliseconds for each picture and the processor, "
                    "the CPU, needs only 4. NVIDIA Reflex is on. Look for "
                    "the thin dashed box just in front of the GPU. It is a "
                    "waiting line, and this tour is about why it is empty. "
                    "All the timings are made up to be plausible."
                ),
                standard=(
                    "NVIDIA Reflex, drawn as the path of one mouse click: "
                    "mouse, input buffer, simulation, render submission, "
                    "driver, GPU, scanout and display, left to right in "
                    "the order the stages start and finish. The game is "
                    "GPU-bound, a CPU side that spans 4 ms and 10 ms of GPU "
                    "work per frame, so it runs at 100 frames per second. "
                    "One thin dashed block lies between the driver and the "
                    "GPU: the render queue. Reflex is on, and both clocks, "
                    "with Reflex and without, read zero. The tour reads the "
                    "click's age off a clock and never adds stage times, "
                    "because NVIDIA says the stages overlap. Timings and "
                    "overlap amounts are illustrative."
                ),
                expert=(
                    "Click-to-photon pipeline, GPU-bound: CPU span 4 ms, GPU "
                    "10 ms, 100 fps. Render queue between driver and GPU."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-click-waits-to-be-sampled",
            title="The click waits to be sampled",
            script=L(
                novice=(
                    "The button is pressed. The mouse takes about one and a "
                    "half milliseconds to notice the press and report it to "
                    "the PC. Then the click waits, because the game only "
                    "looks at the mouse once for each picture it makes, "
                    "every 10 milliseconds. On average a click waits half "
                    "of that, 5 milliseconds. Reflex cannot shorten this "
                    "wait. But look at the block above, the frame pacer. "
                    "That is Reflex making the CPU rest now, before the "
                    "game looks at the mouse, so that it will not have to "
                    "wait later with the click already in its hands. The "
                    "click is six and a half milliseconds old."
                ),
                standard=(
                    "The mouse takes 1.5 ms to register the press and "
                    "report it, and the report then waits in the input "
                    "buffer for the game's next sample: on average half a "
                    "10 ms frame, 5 ms, with Reflex on or off. The block "
                    "above is the Reflex frame pacer, the SDK's sleep. It "
                    "holds the CPU for 6 ms here, before the sample, so "
                    "the input is read as late as possible. Click age: "
                    "6.5 ms in both runs."
                ),
                expert=(
                    "Peripheral 1.5 ms, mean sample wait 5 ms. SDK sleep "
                    "precedes the sample. 6.5 ms both runs."
                ),
            ),
            camera=frame("mouse", "input-buffer", "frame-pacer", "sim"),
            region_ids=["mouse", "input-buffer", "frame-pacer"],
            layer_reveal=_OUTSIDE,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="five-milliseconds-of-cpu-work",
            title="Three CPU stages in four milliseconds",
            script=L(
                novice=(
                    "Now the CPU does its share. The game's logic reads "
                    "the click and fires the shot: 2 milliseconds. The "
                    "game lists everything the next picture must show: "
                    "2 more. The graphics driver translates that list for "
                    "the graphics chip: 1 more. That is 5 milliseconds of "
                    "real work, but only 4 go by on the clock, because "
                    "each job starts half a millisecond before the one in "
                    "front has finished. Reflex does not make any of it "
                    "quicker. The clock is the same with Reflex off. The "
                    "click is ten and a half milliseconds old either way, "
                    "not eleven and a half. What matters is what happens when this finished "
                    "work reaches the graphics chip."
                ),
                standard=(
                    "Simulation takes 2 ms, render submission 2 ms and the "
                    "driver 1 ms. NVIDIA says these stages overlap, each "
                    "starting on the frame's first pieces before the stage "
                    "before it has finished; here each starts 0.5 ms "
                    "early, so the three span 4 ms. All of it is work, and "
                    "Reflex removes no work, so the two runs still agree "
                    "at 10.5 ms on the clock, where the stage times add to "
                    "11.5. The "
                    "strip above these blocks is the SDK's latency "
                    "markers, which is how a game can report each of "
                    "these stages as a number."
                ),
                expert=(
                    "Sim 2, submit 2, driver 1, overlapping 0.5 ms pairwise: "
                    "4 ms span. Runs equal at 10.5 ms (stage sum 11.5)."
                ),
            ),
            camera=frame("sim", "submit", "driver", "latency-markers"),
            region_ids=["sim", "submit", "driver"],
            layer_reveal=_CPU,
            trace_cursor=5,
            duration_ms=28_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The main processor has just finished its "
                        "work on the frame that holds your click. The graphics "
                        "processor needs 10 milliseconds for every frame, so it is the "
                        "slower of the two. Reflex is on. How long do you think this "
                        "frame will now wait in line before the graphics processor "
                        "starts drawing it?"
                    ),
                    standard=(
                        "The CPU's work on the click's frame is done, and the "
                        "GPU needs 10 ms per frame. With Reflex on, how long does this "
                        "frame wait in the render queue before the GPU starts on it?"
                    ),
                    expert=(
                        "CPU work done, GPU-bound at 10 ms, Reflex on: render queue "
                        "wait?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "10 milliseconds. The graphics processor is the slower side, so "
                            "the frame has to wait behind the whole of the frame that is "
                            "being drawn"
                        ),
                        standard=(
                            "10 ms: the GPU is the slower side, so the frame queues behind "
                            "the one being drawn"
                        ),
                        expert=(
                            "10 ms; one frame behind"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "6 milliseconds. The main processor finished 6 milliseconds "
                            "before the graphics processor could be ready, and the frame "
                            "waits out that difference"
                        ),
                        standard=(
                            "6 ms: the CPU finished 6 ms ahead of the GPU, and the frame "
                            "waits out the difference"
                        ),
                        expert=(
                            "6 ms; the CPU-GPU difference"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "No time at all. The short rest the main processor took before "
                            "reading the mouse was timed so that this frame arrives just as "
                            "the graphics processor comes free"
                        ),
                        standard=(
                            "0 ms: the pacer's earlier sleep was sized so the frame arrives "
                            "as the GPU comes free"
                        ),
                        expert=(
                            "0 ms; pacer-timed arrival"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The frame's first part reaches the graphics processor at the "
                        "very moment it comes free, because the pacer's rest was sized "
                        "to make that happen. Drawing starts at once: 0 milliseconds "
                        "in the line. With Reflex off, the main processor gets ahead "
                        "until the line is full. The click's frame is then held up for "
                        "6 milliseconds and waits another 10 behind the frame being "
                        "drawn, 16 milliseconds in all. The 6 milliseconds of idle time "
                        "exists either way. Reflex moved it to before the mouse is "
                        "read. The 10 milliseconds of waiting in line exists only "
                        "without Reflex."
                    ),
                    standard=(
                        "The frame's first packets arrive at the instant the GPU comes "
                        "free, because the pacer's sleep was sized to make that so. "
                        "Rendering starts at once: 0 ms in the render queue. With Reflex off "
                        "the CPU runs ahead until the queue is full, so the click's "
                        "frame is blocked for 6 ms and then queued for 10 ms: 16 ms of "
                        "waiting. The 6 ms of CPU idle time exists in both runs; Reflex "
                        "moved it in front of the input sample. The 10 ms of queueing "
                        "exists only without it."
                    ),
                    expert=(
                        "Pacer-sized arrival: 0 ms in the render queue. Reflex off: 6 "
                        "ms back pressure plus 10 ms queued. The 6 ms idle exists in "
                        "both runs, moved ahead of the input sample; the 10 ms only "
                        "without Reflex."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The render queue is deleted",
            script=L(
                novice=(
                    "This is the moment the whole twin is about. The CPU's "
                    "work is done and the picture is ready for the "
                    "graphics chip. With Reflex on, the chip came free "
                    "just as the first part of the picture arrived, "
                    "because the CPU's rest at the start was timed for it. "
                    "The picture goes straight in. Time in the waiting line, the render queue: zero. "
                    "Now the same click with Reflex off. The CPU did not "
                    "rest. It started early and finished early, and the "
                    "chip was still busy. The picture waits 6 milliseconds "
                    "for a place in the line and 10 more standing in it. "
                    "That is 16 milliseconds in which nothing is worked "
                    "out and the click just gets older. The CPU has 6 "
                    "spare milliseconds either way. Reflex spends them "
                    "before the game reads the mouse, where they cost the "
                    "click nothing. The line itself is simply gone."
                ),
                standard=(
                    "The frame's first packets reach the GPU at the instant "
                    "it comes free, half a millisecond before the driver "
                    "finishes the rest, because the pacer's sleep was "
                    "sized to make that so. Rendering starts at once: 0 ms "
                    "in the render queue. The counterfactual is the same "
                    "frame loop with Reflex off. The CPU runs ahead until "
                    "the queue is full, so the click's frame is blocked "
                    "for 6 ms (NVIDIA's term is CPU back pressure) and "
                    "then queued for 10 ms behind the frame being drawn: "
                    "16 ms of waiting. The 6 ms of CPU idle time exists in "
                    "both runs; Reflex moved it in front of the input "
                    "sample. The 10 ms of queueing exists only without it. "
                    "Click age: 10.5 ms against 26.5 ms. NVIDIA describes "
                    "this as effectively eliminating the render queue."
                ),
                expert=(
                    "Queue 0 ms, back pressure 0. Cf: 6 + 10 = 16 ms. Idle "
                    "moved pre-sample. 10.5 vs 26.5 ms."
                ),
            ),
            camera=frame("frame-pacer", "input-buffer", "sim", "submit",
                         "driver", "render-queue", "gpu"),
            region_ids=["frame-pacer", "driver", "render-queue", "gpu"],
            layer_reveal=_CPU,
            trace_cursor=6,
            duration_ms=46_000,
        ),
        TourStep(
            id="ten-milliseconds-remain",
            title="Ten milliseconds Reflex cannot shorten",
            script=L(
                novice=(
                    "The graphics chip draws the picture, and that takes "
                    "10 milliseconds. It is now the biggest single part of "
                    "the click's journey, and Reflex leaves it alone. "
                    "Reflex removes waiting, not work. So the chip is "
                    "exactly as fast as it was, and the game still shows "
                    "100 pictures every second, the same as with Reflex "
                    "off. If you want this part shorter you need a faster "
                    "graphics chip or lighter settings. This is why the "
                    "GPU is the widest block on the map."
                ),
                standard=(
                    "The GPU renders for 10 ms. This is the longest "
                    "stage and the honest limit of the idea: "
                    "Reflex removes waiting between the CPU and the GPU "
                    "and makes neither faster. The frame rate is 100 per "
                    "second in both runs. Click age: 20 ms with Reflex, "
                    "36.5 ms without, 16.5 ms apart: the 16 ms of waiting "
                    "and the half millisecond's head start a free GPU gets "
                    "on a frame that is still arriving."
                ),
                expert="GPU 10 ms unchanged; 100 fps both. 20.0 vs 36.5 ms.",
            ),
            camera=frame("driver", "render-queue", "gpu", "latency-markers"),
            region_ids=["gpu"],
            layer_reveal=_GPU,
            trace_cursor=7,
            duration_ms=28_000,
            photo_id="rtx5090-palit-card",
        ),
        TourStep(
            id="the-ledger-closes",
            title="23.5 ms on the clock, 25 if you add",
            script=L(
                novice=(
                    "The finished picture goes down the cable, about "
                    "2 milliseconds to reach the middle of the screen, and "
                    "the monitor's pixels change, about one and a half "
                    "more. Light, 23.5 milliseconds after the finger "
                    "pressed. If you add every stop's time together you "
                    "get 25, which is wrong: three stops each began half a "
                    "millisecond before the one in front had ended, and "
                    "adding counts that time twice. NVIDIA gives the same "
                    "warning about its own measurements. With Reflex off "
                    "the clock reads 40, and almost the whole difference "
                    "is the 16 milliseconds in and around the waiting "
                    "line. The game showed 100 pictures a second "
                    "both times. And if the CPU had been the slow part, "
                    "there would have been no line and Reflex would have "
                    "saved nothing; NVIDIA says so itself."
                ),
                standard=(
                    "Scanout to mid-screen takes 2 ms and the display "
                    "1.5 ms. Light leaves the panel 23.5 ms after the "
                    "click, read as one interval on the clock. The stage "
                    "times add to 25 ms, 1.5 ms too many, because three "
                    "pairs of stages overlapped; NVIDIA says that simply "
                    "adding its stage latencies will not produce a correct "
                    "sum. The same click with Reflex off takes 40 ms, and "
                    "the 16.5 ms between them is the hand-off: 16 ms of "
                    "waiting and a half millisecond's head start. Frame "
                    "rate is equal. The overlap amounts are the twin's. Run CPU-bound, the same model saves "
                    "0 ms, and NVIDIA states that Reflex Low Latency is "
                    "most effective when the PC is GPU bottlenecked."
                ),
                expert="23.5 ms (stage sum 25.0) vs 40.0 ms; saved 16.5. CPU-bound: 0.",
            ),
            camera=frame("gpu", "scanout", "panel"),
            region_ids=["scanout", "panel"],
            layer_reveal=_GPU,
            trace_cursor=9,
            duration_ms=30_000,
        ),
        TourStep(
            id="frame-warp-announced",
            title="Frame Warp, announced and not released",
            script=L(
                novice=(
                    "The dashed block under the graphics chip is something "
                    "you could not yet use when this twin was written. "
                    "NVIDIA announced Reflex 2 with Frame Warp in January "
                    "2025. The idea is to look at the mouse once more "
                    "after the picture is drawn and slide the picture to "
                    "match where the player is now aiming, just before it "
                    "goes to the screen. NVIDIA claims this cuts the delay "
                    "by up to 75 percent. In this twin's own sum a turn of "
                    "the mouse would be about 6 milliseconds old on "
                    "screen. The click would not be helped: firing a shot "
                    "has to be worked out by the game, and that still "
                    "takes 23.5. In the latest reports found, from July "
                    "2026, no game had it, and NVIDIA's own page still "
                    "said coming soon in November 2026."
                ),
                standard=(
                    "Below the GPU, dashed: Reflex 2 Frame Warp. NVIDIA "
                    "announced it in January 2025 as a late warp of the "
                    "rendered frame to the newest camera position, with "
                    "the holes filled from prior frames, and claims up to "
                    "75% lower latency. In this twin's model a camera "
                    "movement would be 6 ms old on screen, the twin's "
                    "arithmetic on a stand-in warp cost. The click's own "
                    "latency stays at 23.5 ms, since a shot is game state and "
                    "not camera position; that is the twin's reading. In "
                    "the latest reporting found, July 2026, no game "
                    "shipped Frame Warp, and NVIDIA's page still read "
                    "coming soon on November 27, 2026."
                ),
                expert=(
                    "Frame Warp: NVIDIA claims up to 75%; unreleased "
                    "(November 2026). Modelled aim age 6 ms; click still 23.5 ms."
                ),
            ),
            camera=frame("gpu", "frame-warp", "scanout", "panel"),
            region_ids=["gpu", "frame-warp", "scanout"],
            layer_reveal=_GPU,
            trace_cursor=10,
            duration_ms=32_000,
        ),
        TourStep(
            id="fresher-not-faster",
            title="Fresher frames, not more of them",
            script=L(
                novice=(
                    "Here is the whole path again. Nothing on it got "
                    "faster. The mouse, the game, the graphics chip and "
                    "the monitor each took exactly as long as they would "
                    "have without Reflex, and the game showed the same "
                    "number of pictures every second. One thing changed: "
                    "the CPU waited before it read the mouse and not "
                    "after, so no finished picture ever stood in line. "
                    "Each picture reached the screen 16.5 milliseconds "
                    "fresher. That is all Reflex does, and it only does "
                    "it when the graphics chip is the slow part."
                ),
                standard=(
                    "The whole path again. No stage got faster and the "
                    "frame rate did not move. The CPU's wait was put in "
                    "front of the input sample, the render queue stayed "
                    "empty, and each frame reached the display 16.5 ms "
                    "fresher: 23.5 ms against 40 ms. That holds when the "
                    "GPU is the bottleneck and only then. The timings are "
                    "illustrative; both clocks are checked on every step."
                ),
                expert="No stage faster, fps equal; queue 0. 23.5 vs 40 ms, GPU-bound only.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="nvidia-reflex-tour",
        title="One click, mouse to photons",
        intro=L(
            novice=(
                "A guided walk along the path one mouse click takes to "
                "become light on the screen, narrated beat by beat. Sit "
                "back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk along one click's timeline. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated click timeline. Pause to explore; resume restores framing.",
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
