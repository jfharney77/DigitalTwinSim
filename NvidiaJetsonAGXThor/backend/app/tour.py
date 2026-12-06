"""The narrated tour of the NVIDIA Jetson AGX Thor twin — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the robot-and-module map, peel it from the world
outside the robot to the robot's body and carrier board and then to the
module itself, pin the loop trace at the stages that carry the story, and
narrate each one. The frontend player owns the clock; nothing here knows
about time, IO or the web (AST-checked in ``tests/test_tour.py``, the same
rule as ``engine.py``).

The signature beat is ``loop-closes-on-the-robot``: joint targets leave on
the CAN bus, the ledger stands at 46,900 of 50,000 microseconds, and both
hero counters read zero. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``RobotAnatomy`` is unchanged:

    0  off the robot, and the radio that reaches it
    1  the robot's body and the carrier board
    2  the Jetson T5000 module
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import RobotAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "loop-closes-on-the-robot"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="jetson-agx-orin-devkit",
        url="/photos/jetson-agx-orin-devkit-1600.webp",
        caption=(
            "Not Thor: the Jetson AGX Orin Developer Kit, the generation before, "
            "with its box. The module with the processor, GPU and memory is "
            "inside, under the finned heatsink. No openly licensed photograph of "
            "the Jetson AGX Thor kit was found."
        ),
        credit="Auledas · CC BY 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "jetson-agx-orin-devkit": ["gpu", "cpu", "lpddr5x"],
}

_OUTSIDE = 0
_BODY = 1
_MODULE = 2

#: Every region a stage of the control cycle passes data through.
LOOP_PATH = [
    "cameras", "proprio", "sensor-bridge", "can", "pva", "lpddr5x", "gpu",
    "cpu", "actuators",
]


def layer_map(anatomy: RobotAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its zone so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.tile == "module":
            layers[region.id] = _MODULE
        elif region.tile in {"robot", "carrier"}:
            layers[region.id] = _BODY
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: RobotAnatomy) -> Tour:
    """The Jetson AGX Thor tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-robot-and-its-computer",
            title="A robot and its computer",
            script=L(
                novice=(
                    "This is a map of a robot and the computer inside it. "
                    "On the left is the robot's body: cameras, joint "
                    "sensors, motors and a battery. In the middle is the "
                    "computer, NVIDIA's Jetson T5000 module, sitting on a "
                    "board that connects it to everything else. On the far "
                    "right, past a gap, is a bigger computer somewhere "
                    "else, which the robot could reach by radio. A robot "
                    "works in a loop: look, decide, move, twenty times a "
                    "second here. This tour follows one trip round that "
                    "loop, which has fifty thousandths of a second to "
                    "finish, and shows that it never crosses the gap. A "
                    "timer has just ticked, and the trip begins."
                ),
                standard=(
                    "NVIDIA's Jetson AGX Thor, drawn as a map of where one "
                    "control cycle goes. Left: the robot's body. Middle: "
                    "the carrier board and the Jetson T5000 module, with a "
                    "Blackwell GPU, 14 Arm cores and 128 GB of shared "
                    "memory (NVIDIA). Right, past a gap: a wireless round "
                    "trip and a remote GPU server. The loop here runs at "
                    "20 Hz, so one cycle has 50,000 microseconds "
                    "(illustrative). A timer has fired on the real-time "
                    "kernel and the ledger is open. Two counters exist to "
                    "be zero: deadlines missed, and network hops in the "
                    "loop."
                ),
                expert=(
                    "Thor T5000: robot left, module centre, remote GPU "
                    "past the gap. 50,000 µs cycle, ledger open, counters "
                    "at 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="sensors-arrive-on-wires",
            title="Sensors arrive on wires",
            script=L(
                novice=(
                    "First the robot takes in the world. Its cameras send "
                    "their newest pictures down short cables to the "
                    "computer, and every joint reports its angle over a "
                    "shared pair of wires called the CAN bus. The camera "
                    "cables carry Ethernet, like an office network, but "
                    "they start and end inside the robot. The pictures are "
                    "put straight into the memory the AI chip reads from. "
                    "This takes two thousandths of a second. Nothing has "
                    "left the robot, so the radio counter stays at zero."
                ),
                standard=(
                    "Inputs arrive. Camera frames come in over the QSFP28 "
                    "cage's four 25 GbE lanes using Holoscan Sensor "
                    "Bridge, which NVIDIA describes as streaming sensor "
                    "data directly into GPU memory, and joint state comes "
                    "in over CAN. It is Ethernet, but it is wiring inside "
                    "the robot: the hop counter is computed from the "
                    "regions a stage lights, and none of these is past the "
                    "gap. 2,000 µs (illustrative); 2,500 of 50,000 used."
                ),
                expert=(
                    "HSB frames over 4x 25 GbE into shared memory; CAN "
                    "joint state. In-robot wiring, 0 hops. 2,000 µs."
                ),
            ),
            camera=frame("cameras", "actuators", "sensor-bridge", "can"),
            region_ids=["cameras", "proprio", "sensor-bridge", "can"],
            layer_reveal=_BODY,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-model-runs-on-the-module",
            title="The model starts, on the module",
            script=L(
                novice=(
                    "Now the expensive part. A large AI model looks at the "
                    "pictures and the instruction the robot was given and "
                    "works out what the scene means. It runs on the "
                    "module's own graphics processor, the big block in the "
                    "drawing, and it takes a little under 14 thousandths of a second. The second half of the model comes next and takes longer. A computer in a server room would do both in about 25, against 40 here. The robot does them here anyway, and the rest of the tour shows why. These are NVIDIA's own published times for its newest robot model, in the fastest setup NVIDIA publishes: the model squeezed into a compact number format, and the computer in its top power setting. In NVIDIA's slower setups the trip would not finish in time. The module draws its highest "
                    "power in this stage, about 118 watts in this "
                    "illustration, and the fan runs."
                ),
                standard=(
                    "The honest cost begins. The model's vision-language "
                    "backbone runs on the module's Blackwell GPU for "
                    "13,600 µs. With the next stage it makes 39.9 ms of inference: NVIDIA's published figure for GR00T N1.7 on this hardware, with TensorRT and mixed NVFP4 quantization in the MAXN power mode (13.6 ms backbone, 17.2 ms action head, 39.9 ms end to end). It is the fastest configuration NVIDIA publishes, and the loop depends on it: NVIDIA's unquantized TensorRT figure is about 81 ms and its older N1.6 figure 92 ms, and neither fits this period. NVIDIA's table gives a server GPU 24.7 ms for the same model, so the module is the slow option, and the robot uses it anyway. The "
                    "frames are read from the shared memory where they "
                    "landed. Module power peaks at 118 W (illustrative)."
                ),
                expert=(
                    "VLM backbone on the Blackwell GPU: 13,600 µs. 39.9 ms total inference (NVIDIA, N1.7, TRT + mixed NVFP4, MAXN; bf16 TRT ~81 ms would miss). 118 W illustrative."
                ),
            ),
            camera=frame("gpu", "pva", "cpu", "lpddr5x"),
            region_ids=["gpu", "lpddr5x"],
            layer_reveal=_MODULE,
            trace_cursor=3,
            duration_ms=30_000,
            photo_id="jetson-agx-orin-devkit",
        ),
        TourStep(
            id="a-chunk-of-actions",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The robot has 50,000 microseconds for each cycle. So far the "
                        "stages add up to 43,900, the safety check on the processor "
                        "cores takes 2,000 more, and the commands still have to be "
                        "sent out to the joints. Where do you think the total ends up "
                        "when the cycle is finished?"
                    ),
                    standard=(
                        "The running total is 43,900 µs, the limit check takes 2,000 "
                        "µs, and the write to the joints is still to come. Against a "
                        "50,000 µs period, where does the on-robot ledger end?"
                    ),
                    expert=(
                        "43,900 µs cumulative, 2,000 µs check, CAN write pending. "
                        "Final ledger versus the 50,000 µs period?"
                    ),
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            "At 46,900 microseconds. The cycle finishes inside its time, "
                            "and no deadline is missed"
                        ),
                        standard=(
                            "46,900 µs: inside the period, with no deadline missed"
                        ),
                        expert=(
                            "46,900 µs; fits, zero misses"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "At exactly 50,000 microseconds. The work fills the cycle "
                            "completely, with nothing left over"
                        ),
                        standard=(
                            "Exactly 50,000 µs: the stages fill the period with nothing "
                            "left over"
                        ),
                        expert=(
                            "50,000 µs; no slack"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "At 65,700 microseconds. The cycle runs past its time, and "
                            "one deadline is missed"
                        ),
                        standard=(
                            "65,700 µs: past the period, one deadline missed"
                        ),
                        expert=(
                            "65,700 µs; one miss"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "One of the processor cores sends the first commands out over "
                        "the CAN bus, the two-wire connection to the joints, and the "
                        "motor controllers at the joints take them. The twin allows "
                        "1,000 microseconds for that, an illustrative figure. The "
                        "total for the cycle done on the robot comes to 46,900 microseconds, and the cycle has 50,000. Both of the main "
                        "counters read zero. No stage ran past the deadline, and no "
                        "stage used anything on the far side of the gap in the "
                        "drawing. The 65,700 belongs to the other ledger, the one "
                        "where the model runs on a computer off the robot."
                    ),
                    standard=(
                        "A CPU core writes the first targets to the CAN bus and the "
                        "joint drives take them; the twin charges 1,000 µs "
                        "(illustrative). The on-robot ledger stands at 46,900 µs of a 50,000 µs period, and both hero counters read zero: no stage ran past the deadline and none lit a region on the far side of the gap. The offloaded ledger stands at 65,700 µs."
                    ),
                    expert=(
                        "CAN write, 1,000 µs (illustrative): on-robot ledger 46,900 of 50,000 µs, both hero counters zero. 65,700 µs is the offloaded ledger."
                    ),
                ),
            ),
            title="The longest stage: a chunk of forty actions",
            script=L(
                novice=(
                    "The second half of the model turns that understanding "
                    "into movement. It does not write one command. It "
                    "writes forty in a row, describing how every joint should move over the next moments, so the motors always have a little of the future in hand. With the rest of the model's work that takes 26 thousandths of a second on the same chip, more than half the time available. It is the longest stage of the loop. Just under 44 of the fifty are now used. Then the ordinary processor cores, below the graphics chip, check the movements against the limits "
                    "of each joint before anything is allowed to move."
                ),
                standard=(
                    "The action head runs next on the same GPU: a "
                    "diffusion transformer that refines noise into a chunk "
                    "of 40 future joint targets in four passes. The stage is charged 26,300 µs, more than half the period and the longest in the trace: NVIDIA's 17.2 ms for the action head plus the 9.1 ms of its 39.9 ms call that its table assigns to neither half. The running total is 43,900. Because a chunk covers more than one period, the joint drives always "
                    "hold targets slightly ahead of the present. The "
                    "real-time CPU cores then clamp the chunk to joint "
                    "limits in 2,000 µs. That check is conventional, "
                    "deterministic code, the part of the loop whose timing "
                    "has to be boring."
                ),
                expert=(
                    "Action head: 40-action chunk, 26,300 µs (17,200 + 9,100 unattributed), max dwell, cum. 43,900. RT-core limit check follows, 2,000 µs."
                ),
            ),
            camera=frame("gpu", "cpu", "lpddr5x", pad=3.0),
            region_ids=["gpu", "cpu"],
            layer_reveal=_MODULE,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The loop closes on the robot",
            script=L(
                novice=(
                    "Here is the idea this computer is built around. The "
                    "checked movements go out to the motors over the same "
                    "wires the joint readings came in on. Trace the path "
                    "that is lit: cameras and joints, into the computer, "
                    "through the model, and back out to the motors. It is "
                    "a closed loop, and all of it is inside the robot. "
                    "Just under 47 of the fifty thousandths of a second are used, so the trip finishes on time. Deadlines missed: zero. Trips over a radio link: zero. The radio at the edge of the robot and the big computer beyond the gap were never used. The first zero depends on NVIDIA's fastest published setup for the model. The second does not depend on speed at all."
                ),
                standard=(
                    "The twin's one idea. A CPU core writes the first "
                    "targets to the CAN bus and the joint drives take "
                    "them. The lit path is the whole cycle: sensors, "
                    "carrier board, vision engines, shared memory, GPU, "
                    "CPU, and back out to the joints. Every region on it "
                    "is to the left of the gap. The ledger stands at "
                    "46,900 µs of a 50,000 µs period. Deadlines missed reads zero, computed from the running total. Network hops in the loop reads zero, computed from the regions each stage lit. The radio and the remote GPU were never touched. The hop count holds whatever the model costs. The deadline holds on NVIDIA's 39.9 ms, its mixed NVFP4 build in MAXN, and not on its slower published builds."
                ),
                expert=(
                    "Targets out on CAN. Whole path on-robot, 46,900 of 50,000 µs (NVIDIA's 39.9 ms NVFP4 MAXN build). deadlinesMissed = 0, networkHopsInLoop = "
                    "0, both computed."
                ),
            ),
            camera=frame("cameras", "actuators", "gpu", "wifi"),
            region_ids=list(LOOP_PATH),
            layer_reveal=_MODULE,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="the-same-loop-offloaded",
            title="The same loop, offloaded",
            script=L(
                novice=(
                    "Now suppose the AI model ran on the bigger computer "
                    "past the gap instead. That computer is faster: about 25 thousandths of a second where the robot's own chip takes about 40. But the pictures would first have to be "
                    "squeezed down, sent out by radio, and the answer sent "
                    "back. With a good radio link that round trip takes "
                    "about 30 thousandths of a second. Add it all up and "
                    "this version of the trip takes almost 66, not 47, and the "
                    "deadline was 50. It crossed the radio link twice and "
                    "finished late. And a radio link is not always good."
                ),
                standard=(
                    "The counterfactual, computed by the same ledger. Move "
                    "inference to a remote GPU: 24,700 µs there (NVIDIA's figure for an RTX PRO 6000 Blackwell server GPU) against 39,900 on the module. Add 4,000 µs to compress and "
                    "unpack the images and a 30,000 µs wireless round "
                    "trip, an illustrative figure for a good link. The "
                    "cycle now takes 65,700 µs against a 50,000 µs period: "
                    "two hops, and one missed deadline. It would fit only "
                    "with a round trip of 14,300 µs or less, and the "
                    "figure used here is fixed, where a real link also "
                    "jitters and drops out. On a wired tether the remote "
                    "GPU would win."
                ),
                expert=(
                    "Offloaded: 24,700 remote + 4,000 codec + 30,000 RTT; 65,700 µs, 2 hops, 1 miss. Break-even RTT 14,300 µs."
                ),
            ),
            camera=frame("gpu", "wifi", "round-trip", "remote-gpu"),
            region_ids=["wifi", "round-trip", "remote-gpu"],
            layer_reveal=_MODULE,
            trace_cursor=6,
            duration_ms=32_000,
        ),
        TourStep(
            id="slack-and-watts",
            title="Slack, and what the watts buy",
            script=L(
                novice=(
                    "Back on the robot, about three thousandths of a second are left before the next tick. That spare time is the "
                    "margin, and all eight stages now add up to exactly "
                    "fifty. The trip used a little over five joules of "
                    "energy, an average of about 102 watts, taken from the "
                    "same battery that drives the motors. The module can "
                    "be told to use less, as little as 40 watts. Then the "
                    "AI steps take longer, the trip no longer fits, and "
                    "the robot has to loop more slowly. Power buys speed, "
                    "and on a robot both come out of one battery."
                ),
                standard=(
                    "What is left is slack: 3,100 µs, derived as the "
                    "period minus the work. The eight durations sum to "
                    "exactly 50,000 µs. The energy ledger closes too: "
                    "5,077,100 µJ this cycle, an average of 101.54 W "
                    "inside NVIDIA's 40 to 130 W range, with illustrative "
                    "per-stage watts. That is the second lesson. Cap the "
                    "module lower to spare the battery and, on the twin's "
                    "simple model, the same joules take longer, so the "
                    "rate the loop can hold falls: about 13.9 Hz at a 70 W cap. NVIDIA's real modes (MAXN, 120W by default, 90W "
                    "and 70W) cap clocks and switch off cores instead, and "
                    "the default 120W mode clocks the GPU lower than MAXN, "
                    "which the twin's model does not show. NVIDIA measured the 39.9 ms in MAXN."
                ),
                expert=(
                    "Slack 3,100 µs, derived; Σ = 50,000 µs. 5.0771 J, 101.54 W average. Lower cap, lower loop rate."
                ),
            ),
            camera=frame("power-tree", "battery", "lpddr5x", "fan"),
            region_ids=["power-tree", "battery"],
            layer_reveal=_MODULE,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-next-tick",
            title="The next tick",
            script=L(
                novice=(
                    "The timer ticks again and the robot starts another "
                    "trip, with newer pictures. It will do this twenty "
                    "times every second for as long as it is working. The "
                    "radio is still there for the things that can wait: "
                    "new instructions, records of what the robot did, and "
                    "software updates. The looking, deciding and moving "
                    "stay on the robot."
                ),
                standard=(
                    "The next tick starts the next cycle with fresher "
                    "frames. The radio still has work: tasks, logs and "
                    "model updates, none of which has a deadline measured "
                    "in milliseconds. The control cycle itself stays to "
                    "the left of the gap. Stage times and watts in this "
                    "tour are illustrative; the module's specifications "
                    "are NVIDIA's."
                ),
                expert=(
                    "Next cycle. Radio for tasks, logs, updates only. "
                    "Stage times illustrative; specs NVIDIA's."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=20_000,
        ),
    ]

    return Tour(
        id="jetson-agx-thor-tour",
        title="One control cycle inside a robot",
        intro=L(
            novice=(
                "A guided walk through one trip round a robot's loop, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one control cycle. Watch it play, "
                "or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated control cycle. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: RobotAnatomy) -> TourResponse:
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
