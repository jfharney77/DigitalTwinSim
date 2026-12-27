"""The narrated tour of the NVIDIA IGX twin: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that follow one frame across the top of the map, from the camera to the
display, then follow the stop across the bottom when the AI stack hangs. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``safety-off-the-ai-path``: the safety island decides
and the safety microcontroller drives the stop output while every part of the
AI stack is hung. Every claim the scripts make is one the engine, the anatomy
or ``tests/test_engine.py`` already makes; the trace index named in each beat
is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what is outside the board or beside its two paths: camera, Sensor
       Bridge, display, machine, power, the management controller
    1  the AI stack and its way in: network adapter, CPU complex, GPU,
       memory, the discrete GPU
    2  the safety chain: the safety island, the safety MCU, the stop output
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import AI_STACK_KINDS, SAFETY_KINDS, BoardAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "safety-off-the-ai-path"

_OUTSIDE = 0
_AI_STACK = 1
_SAFETY = 2

_INGEST = ["camera", "sensor-bridge", "connectx"]
_COMPUTE = ["ccplex", "gpu", "memory"]
_OUT = ["dgpu", "display"]
_WATCHERS = ["fsi", "smcu"]
_CHAIN = ["fsi", "smcu", "safe-stop"]
_STILL_RUNNING = ["camera", "sensor-bridge", "connectx", "display"]


def layer_map(anatomy: BoardAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in SAFETY_KINDS:
            layers[region.id] = _SAFETY
        elif region.kind in AI_STACK_KINDS or region.kind == "network":
            layers[region.id] = _AI_STACK
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: BoardAnatomy) -> Tour:
    """The IGX tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-paths-on-one-board",
            title="Two paths on one board",
            script=L(
                novice=(
                    "This is an NVIDIA IGX computer, drawn as blocks. It "
                    "is built to go inside machines that work close to "
                    "people, such as surgical equipment and factory "
                    "robots. The drawing has two rows. The top row is the "
                    "path a camera picture takes on its way to a screen, "
                    "through the large processors that run artificial "
                    "intelligence. The bottom row is a much smaller path "
                    "whose only job is to stop the machine. This tour "
                    "follows a picture along the top, then shows what the "
                    "bottom row does when the top row freezes."
                ),
                standard=(
                    "This is NVIDIA IGX in its current generation, IGX "
                    "Thor, drawn as a block map of the T7000 board kit. "
                    "The top band is a frame's path from a camera to a "
                    "display through the AI stack. The bottom band is the "
                    "safety chain: the Functional Safety Island, the "
                    "safety microcontroller, a stop output and the "
                    "machine. The tour follows one frame across the top "
                    "on a latency ledger, then hangs the AI stack and "
                    "follows the stop across the bottom."
                ),
                expert=(
                    "IGX Thor T7000 block map. Frame path above, safety "
                    "chain below. One frame, then a hang and the stop."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="a-frame-arrives",
            title="A frame arrives over Ethernet",
            script=L(
                novice=(
                    "A picture starts as light on the camera's sensor. A "
                    "small board beside the camera, the Holoscan Sensor "
                    "Bridge, sends the picture down a network cable. A "
                    "network card on the IGX board receives it and writes "
                    "it straight into the computer's memory, where the "
                    "graphics processor can read it, without the main "
                    "processor having to carry it. Reading the sensor "
                    "took 8 thousandths of a second and the trip took 3, "
                    "so 11 have gone before any thinking has been done. "
                    "The figures are illustrative."
                ),
                standard=(
                    "The camera exposes and reads out a frame, 8 ms in "
                    "this illustrative ledger. The Holoscan Sensor Bridge "
                    "sends it as Ethernet packets, and the ConnectX-7 "
                    "adapter writes it by RDMA, remote direct memory "
                    "access, into memory the GPU reads: 3 ms more, with "
                    "no copy through the operating system. The running "
                    "glass-to-glass total is 11 ms."
                ),
                expert=(
                    "Capture 8 ms, HSB and CX-7 RDMA ingest 3 ms "
                    "(illustrative). g2g 11."
                ),
            ),
            camera=frame(*_INGEST, "memory"),
            region_ids=[*_INGEST[1:], "memory"],
            layer_reveal=_OUTSIDE,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="operators-run-the-model",
            title="Operators run the model",
            script=L(
                novice=(
                    "Now the part of the board that does the thinking. "
                    "The program is built with NVIDIA's Holoscan "
                    "software as a row of workers called operators, each "
                    "doing one job on the picture. The main processor "
                    "decides who goes next, and the graphics processor "
                    "does the arithmetic. Here the model looks at the "
                    "picture and marks what it finds. It is the largest "
                    "single job, 14 thousandths of a second in this "
                    "illustrative example, and the running total is 28. "
                    "It is also the most complicated software on the "
                    "board."
                ),
                standard=(
                    "The Holoscan application is a graph of operators "
                    "scheduled from the CPU complex. After format "
                    "conversion and resizing, the inference operator "
                    "runs the model on the integrated GPU: 14 ms in this "
                    "illustrative ledger, the largest stage the computer "
                    "itself contributes. The running total is 28 ms. "
                    "This is where the software stack is deepest, which "
                    "is why it is the part the trace will hang."
                ),
                expert=(
                    "Operators scheduled on the CCPLEX; inference on the "
                    "iGPU, 14 ms (illustrative). g2g 28."
                ),
            ),
            camera=frame(*_COMPUTE, pad=3.0),
            region_ids=_COMPUTE,
            layer_reveal=_AI_STACK,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="glass-to-glass",
            title="Glass to glass, and the ledger closes",
            script=L(
                novice=(
                    "The graphics card draws the model's marks over the "
                    "picture and sends it to the screen, which shows it "
                    "at its next redraw. The picture has now gone from "
                    "the glass of the lens to the glass of the screen. "
                    "Add the stages: 8, 3, 3, 14, 4 and 14 make 46 "
                    "thousandths of a second. The counter reads 46 "
                    "because it is that sum and nothing else. Nearly "
                    "half of it was the camera and the screen, which no "
                    "computer can speed up. The numbers are "
                    "illustrative; NVIDIA has not published one for this "
                    "product."
                ),
                standard=(
                    "Holoviz composites the overlay on the discrete RTX "
                    "card, 4 ms, and the display shows the frame at its "
                    "next refresh, 14 ms. The ledger closes exactly: 8 + "
                    "3 + 3 + 14 + 4 + 14 = 46 ms glass to glass, and the "
                    "test asserts the counter is that sum with no "
                    "tolerance. Camera and display account for 22 ms of "
                    "it. Every line is illustrative; NVIDIA publishes no "
                    "latency figure for IGX Thor."
                ),
                expert=(
                    "Holoviz 4 ms, scan-out 14 ms. g2g 46 = sum of six "
                    "stages (illustrative), asserted exactly."
                ),
            ),
            camera=frame("gpu", *_OUT),
            region_ids=_OUT,
            layer_reveal=_AI_STACK,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-ai-path-hangs",
            title="The AI path hangs",
            script=L(
                novice=(
                    "On the next picture, the program freezes. Look at "
                    "what is still lit. The camera is still sending. The "
                    "screen is still showing a picture, the last one it "
                    "was given, so nothing looks wrong. The machine is "
                    "still moving. The frozen blocks are drawn with a "
                    "broken outline. The part that understood the "
                    "pictures is the part that has stopped, so it cannot "
                    "be the part that raises the alarm. One thing has "
                    "changed: a regular signal the program used to send, "
                    "called a heartbeat, is no longer arriving."
                ),
                standard=(
                    "The next frame reaches inference and the application "
                    "on the CPU complex hangs. Frames keep arriving at "
                    "the adapter. The display holds the last frame, which "
                    "looks live and is not. The machine is still moving. "
                    "The CPU complex, GPU, memory and RTX card are drawn "
                    "dashed: the twin treats the whole AI stack as lost. "
                    "The heartbeat to the safety island has stopped, and "
                    "the stop ledger counts from here."
                ),
                expert=(
                    "CCPLEX application hangs. Frozen frame on screen, "
                    "machine moving, heartbeat to the FSI gone."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=_STILL_RUNNING,
            layer_reveal=_AI_STACK,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-window-runs-out",
            title="The heartbeat window runs out",
            script=L(
                novice=(
                    "Below the big processors is a small block called "
                    "the Functional Safety Island. It is part of the "
                    "same chip, but it has its own power and its own "
                    "clock, so the freeze above does not reach it. It "
                    "has been waiting for the heartbeat. One is missing, "
                    "then two, then three. Only then does it accept that "
                    "the program is gone and not just slow. That wait is "
                    "30 thousandths of a second in this illustrative "
                    "example, the longest in the whole story, and the "
                    "machine moves all through it. This is the price of "
                    "a separate watcher: it can only notice silence, and "
                    "silence takes time to be sure of."
                ),
                standard=(
                    "The Functional Safety Island is on the Thor die "
                    "with, by NVIDIA's description, its own I/O, power "
                    "and clocks, isolated from the compute domain. It "
                    "expects a heartbeat every 10 ms and waits out a "
                    "window of three: 30 ms in this illustrative ledger, "
                    "the longest stage in the trace. This is the honest "
                    "cost of independence. The island cannot inspect the "
                    "hung application, so it detects by timeout, and it "
                    "cannot tell hung from slow until the window has "
                    "passed. The machine moves throughout."
                ),
                expert=(
                    "FSI watchdog: 3 x 10 ms window (illustrative), max "
                    "dwell. Detection by timeout is the cost of "
                    "independence."
                ),
            ),
            camera=frame("ccplex", "gpu", *_WATCHERS, pad=3.0),
            region_ids=_WATCHERS,
            layer_reveal=_SAFETY,
            trace_cursor=8,
            duration_ms=34_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The application has frozen, and the safety island "
                        "has now waited long enough to be sure the regular "
                        "signal from it has stopped. The machine is still "
                        "moving. The main processor, the graphics chips "
                        "and the memory are all still stuck. Which of "
                        "those stuck parts do you think has to start "
                        "working again before the machine can be told to "
                        "stop?"
                    ),
                    standard=(
                        "The window has passed and the whole AI stack is "
                        "still hung. Which part of that stack has to "
                        "recover before the stop can be driven?"
                    ),
                    expert=(
                        "Window expired, AI stack hung. What must recover "
                        "before the stop?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "The main processor. A stop is a command, "
                                "and some software running on the main "
                                "processor has to send it."
                            ),
                            standard=(
                                "The CPU complex: the stop is a command, "
                                "and software there has to issue it."
                            ),
                            expert=(
                                "The CPU complex."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "The frozen application itself. It has to "
                                "be restarted first, so that it can shut "
                                "the machine down in the proper order."
                            ),
                            standard=(
                                "The application: it must be restarted so "
                                "it can shut the machine down in order."
                            ),
                            expert=(
                                "The application."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "None of them. The safety island decides, "
                                "and a separate small safety chip sends "
                                "the stop signal, with every stuck part "
                                "still stuck."
                            ),
                            standard=(
                                "None: the island decides and the safety "
                                "microcontroller drives the stop with the "
                                "stack still hung."
                            ),
                            expert=(
                                "None of it."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "The safety island's own small program moves to "
                        "stop and tells the safety microcontroller, which "
                        "sends the stop signal: 32 ms after the freeze in "
                        "this illustration. Every part of the artificial "
                        "intelligence side is still stuck, and none was "
                        "needed. The part that decides is not the part "
                        "that failed. The twin does not just say so. Its "
                        "engine follows what each safety action depends on "
                        "and counts the ones that reach the main "
                        "processor, the graphics chips or the memory. It "
                        "finds zero. If the stop were sent by the "
                        "application, the same count would be two, and the "
                        "stop signal would never be sent."
                    ),
                    standard=(
                        "The island's state machine moves to stop and "
                        "signals the safety microcontroller, which drives "
                        "the safe-stop output: 32 ms after the hang in "
                        "this illustrative ledger. Every part of the AI "
                        "stack is still hung and none was needed. The "
                        "engine walks the map's dependency graph from each "
                        "safety action's path and counts those that reach "
                        "the CPU complex, GPU, memory or RTX card. It "
                        "finds zero. With the stop routed through the "
                        "application, the same model counts two and never "
                        "asserts the output."
                    ),
                    expert=(
                        "Island state machine to sMCU to safe-stop output, "
                        "32 ms after the hang, with the AI stack still "
                        "hung. The dependency walk counts zero safety "
                        "actions reaching CCPLEX, GPU, memory or RTX card; "
                        "routed through the application it counts two and "
                        "never asserts."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Safety off the AI path",
            script=L(
                novice=(
                    "The Safety Island decides to stop. It tells the "
                    "Safety MCU, a small separate chip beside it, and "
                    "that chip switches the stop output. Now look up. "
                    "The big processors, the memory and the graphics "
                    "card are all still frozen, and not one of them was "
                    "asked for anything. The part that decides is not "
                    "the part that froze. The counter that says how many "
                    "safety actions depend on the AI reads zero, and it "
                    "is worked out from this drawing by following what "
                    "each safety block needs in order to work. Wire the "
                    "stop through the frozen program instead and the "
                    "same working-out gives two, and the machine never "
                    "stops. The timings are illustrative."
                ),
                standard=(
                    "The island's state machine moves to stop and "
                    "signals the safety microcontroller, which drives "
                    "the safe-stop output: 32 ms after the hang in this "
                    "illustrative ledger. Every part of the AI stack is "
                    "still hung and none was needed. The part that "
                    "decides is not the part that failed. The hero "
                    "counter is computed, not asserted: the engine walks "
                    "the map's dependency graph from each safety "
                    "action's path and counts those that reach the CPU "
                    "complex, GPU, memory or RTX card. It finds zero. "
                    "With the stop routed through the application, the "
                    "same model counts two and never asserts the output. "
                    "The chain shown is this twin's reading of the parts "
                    "NVIDIA documents."
                ),
                expert=(
                    "FSI to sMCU to safe-stop at 32 ms (illustrative), "
                    "AI stack still hung. 0 safety actions on the AI "
                    "stack by graph walk; 2 in the counterfactual. The "
                    "part that decides is not the part that failed."
                ),
            ),
            camera=frame("ccplex", "gpu", *_CHAIN),
            region_ids=_CHAIN,
            layer_reveal=_SAFETY,
            trace_cursor=9,
            duration_ms=42_000,
        ),
        TourStep(
            id="stopped-and-still-hung",
            title="Torque off, and still hung",
            script=L(
                novice=(
                    "The drive takes the force off the motors, 42 "
                    "thousandths of a second after the freeze in this "
                    "illustrative example: 30 to be sure, 1 to decide, 1 "
                    "to signal and 10 for the drive. The arm has not "
                    "stopped yet. A brake needs until 242 to bring it to "
                    "rest, by this twin's estimate. Nothing has been "
                    "repaired. The program is still frozen and the screen "
                    "still shows the old picture. Getting the computer "
                    "going again is a separate job for another small part, "
                    "the management controller in the corner, which lets "
                    "an engineer look in and restart it from somewhere "
                    "else. The stop did not wait for that either."
                ),
                standard=(
                    "The drive removes torque. The stop ledger closes "
                    "exactly: 30 + 1 + 1 + 10 = 42 ms from the hang, "
                    "illustrative, of which 30 was the window. Torque off "
                    "is not standstill: the holding brake brings the axis "
                    "to rest at 242 ms, an estimate, and a safety distance "
                    "has to count that. The AI stack is still hung and the "
                    "display still shows the old frame. Recovery is "
                    "management: the board management controller gives a "
                    "console and a reset from elsewhere. It is drawn beside "
                    "the safety chain because nothing in the stop requires "
                    "it."
                ),
                expert=(
                    "Torque off at 42 ms = 30 + 1 + 1 + 10 (illustrative); "
                    "standstill at 242 ms (estimate). AI stack still hung; "
                    "BMC recovery is outside the stop."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*_CHAIN, "machine", "bmc"],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="igx-tour",
        title="Inside IGX: a frame, a hang, and a stop",
        intro=L(
            novice=(
                "A guided walk through the computer as one picture crosses "
                "it and then as it freezes, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk along the frame's path and then the stop's "
                "path. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated IGX frame and stop trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: BoardAnatomy) -> TourResponse:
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
