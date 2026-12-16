"""Pure frame-and-stop engine for the NVIDIA IGX twin.

``simulate()`` returns the deterministic trace of one video frame crossing an
IGX Thor system from the camera's glass to the display's glass, followed by a
hang of the AI stack and the safe stop that happens anyway. Same purity rule
as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock; each ``FrameState`` is
plain data. ``cycle_cost`` marks the long stage (the heartbeat window) so the
UI dwells on it.

Two ledgers drive the numbers, and both close exactly:

* ``FRAME_LEDGER``: the stages a frame passes between the two pieces of
  glass. ``glass_to_glass_ms`` is their running sum.
* ``STOP_LEDGER``: the stages between the AI stack hanging and the machine's
  drive removing torque. ``stop_latency_ms`` is their running sum.

The ledger ends at torque removal, not at standstill. What the mass does after
that is ``app/motion.py``'s: the last step carries ``torque_removed_ms``,
``standstill_ms`` and ``coast_mm``, and ``machine_moving`` stays True on it
unless the machine was already at rest.

The hero counter, ``safety_actions_depending_on_ai_stack``, is not typed in.
``actions_depending_on_ai`` walks the anatomy's ``requires`` graph from each
safety action's path and counts the actions that reach a part of the AI
stack. ``safe_stop_asserted`` is computed the same way, from the graph and
the set of parts that have hung. ``COUNTERFACTUAL_LINKS`` is the same board
with the stop commanded by software on the CPU complex; under it the counter
reads 2 and the stop never happens.

What is sourced and what is not: NVIDIA documents the parts (a Functional
Safety Island on the SoC with its own I/O, power and clocks; a safety MCU on
the carrier board; a BMC; heartbeats at several layers; hardware errors
dispatched to the island and the MCU). The chain drawn here, the size of the
heartbeat window and every millisecond are this twin's illustration, not a
published NVIDIA sequence or measurement. The only heartbeat NVIDIA has
documented in detail is the IGX Orin reference firmware's: the safety MCU
polls the CPU complex every 3 seconds, sends PAUSE, and sends STOP after 3
minutes without recovery. Nothing equivalent is published for IGX Thor.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import (
    AI_STACK_KINDS,
    BoardAnatomy,
    FrameState,
    LedgerLine,
    Link,
    MachineSpec,
    SafetyAction,
)
from .motion import DEFAULT_MACHINE, motion

#: The frame ledger: illustrative milliseconds per stage, glass to glass.
FRAME_LEDGER: list[LedgerLine] = [
    LedgerLine(id="capture", label="Sensor exposure and readout", ms=8, phase="capture"),
    LedgerLine(id="ingest", label="Sensor Bridge, Ethernet, RDMA into memory", ms=3, phase="ingest"),
    LedgerLine(id="preprocess", label="Format conversion and resize on the GPU", ms=3, phase="preprocess"),
    LedgerLine(id="infer", label="Model inference", ms=14, phase="infer"),
    LedgerLine(id="render", label="Overlay composited by Holoviz", ms=4, phase="render"),
    LedgerLine(id="display", label="Scan-out and panel response", ms=14, phase="display"),
]

#: Illustrative heartbeat period and the number of missed beats that make a
#: window. The window is their product.
HEARTBEAT_PERIOD_MS = 10
HEARTBEATS_IN_WINDOW = 3

#: The stop ledger: illustrative milliseconds from the hang to torque removal.
STOP_LEDGER: list[LedgerLine] = [
    LedgerLine(
        id="window", label="Heartbeat window runs out",
        ms=HEARTBEAT_PERIOD_MS * HEARTBEATS_IN_WINDOW, phase="detect",
    ),
    LedgerLine(id="decide", label="Safety island decides to stop", ms=1, phase="stop"),
    LedgerLine(id="output", label="Safety MCU drives the safe-stop output", ms=1, phase="stop"),
    LedgerLine(id="actuate", label="Drive removes torque", ms=10, phase="safe"),
]

GLASS_TO_GLASS_MS = sum(line.ms for line in FRAME_LEDGER)  # 46
STOP_LATENCY_MS = sum(line.ms for line in STOP_LEDGER)  # 42

_FRAME_MS = {line.id: line.ms for line in FRAME_LEDGER}

#: The same board with the stop routed through the application: the safe-stop
#: output is commanded by software on the CPU complex, and the safety MCU
#: only relays it. The counterfactual the hero counter is tested against.
COUNTERFACTUAL_LINKS: list[Link] = [
    *ANATOMY.links,
    Link(
        source="safe-stop", target="ccplex", kind="requires",
        label="counterfactual: the application commands the stop",
    ),
]


def ai_stack_regions(anatomy: BoardAnatomy = ANATOMY) -> list[str]:
    """The region ids that make up the AI stack, in map order."""
    return [r.id for r in anatomy.regions if r.kind in AI_STACK_KINDS]


def requirements(region_id: str, links: list[Link]) -> set[str]:
    """Everything ``region_id`` needs healthy, following ``requires`` edges.

    ``monitors`` and ``manages`` edges are not followed: a watcher acts when
    the watched part goes quiet, so it does not need it."""
    needed: set[str] = set()
    frontier = [region_id]
    while frontier:
        current = frontier.pop()
        for link in links:
            if link.kind == "requires" and link.source == current:
                if link.target not in needed:
                    needed.add(link.target)
                    frontier.append(link.target)
    return needed


def action_needs(action: SafetyAction, links: list[Link]) -> set[str]:
    """Every region a safety action needs: its path, and what the path needs."""
    needed = set(action.path)
    for region_id in action.path:
        needed |= requirements(region_id, links)
    return needed


def actions_depending_on_ai(
    links: list[Link] | None = None,
    anatomy: BoardAnatomy = ANATOMY,
) -> int:
    """The hero counter: safety actions that need a part of the AI stack."""
    graph = anatomy.links if links is None else links
    ai = set(ai_stack_regions(anatomy))
    return sum(
        1 for action in anatomy.safety_actions if action_needs(action, graph) & ai
    )


def action_can_complete(
    action: SafetyAction, links: list[Link], failed: set[str]
) -> bool:
    """True when nothing the action needs is in the failed set."""
    return not (action_needs(action, links) & failed)


def _heartbeat_action(anatomy: BoardAnatomy) -> SafetyAction:
    return next(a for a in anatomy.safety_actions if a.id == "heartbeat-stop")


def simulate(
    links: list[Link] | None = None, machine: MachineSpec = DEFAULT_MACHINE
) -> list[FrameState]:
    """One frame glass to glass, then a hang and the stop, as pure data.

    ``links`` replaces the anatomy's dependency graph, which is how the tests
    run the counterfactual: pass ``COUNTERFACTUAL_LINKS`` and the same model
    never asserts the stop. ``machine`` is what the stop output drives; the
    prose describes the default one."""
    graph = ANATOMY.links if links is None else links
    depending = actions_depending_on_ai(graph)
    hung = ai_stack_regions()
    stop_reaches_the_output = action_can_complete(
        _heartbeat_action(ANATOMY), graph, set(hung)
    )
    watch = ["fsi", "smcu", "power"]  # lit on every step: the watch never stops

    states: list[FrameState] = []
    clock = 0

    def add(
        *,
        phase: str,
        label: str,
        description: str,
        regions: list[str],
        stage_ms: int,
        g2g: int,
        frames: int,
        alive: bool = True,
        missed: int = 0,
        stop_ms: int = 0,
        stop_due: bool = False,
        stopped: bool = False,
        hung_regions: list[str] | None = None,
        cycle_cost: int = 1,
    ) -> None:
        nonlocal clock
        clock += stage_ms
        asserted = stop_due and stop_reaches_the_output
        mech = motion(machine, stop_ms) if stopped and asserted else None
        states.append(
            FrameState(
                step=len(states),
                phase=phase,
                label=label,
                description=description,
                active_regions=[*regions, *[w for w in watch if w not in regions]],
                hung_regions=hung_regions or [],
                stage_ms=stage_ms,
                glass_to_glass_ms=g2g,
                frames_displayed=frames,
                ai_path_alive=alive,
                heartbeats_missed=missed,
                stop_latency_ms=stop_ms,
                safe_stop_asserted=asserted,
                machine_moving=mech is None or mech.standstill_ms > stop_ms,
                torque_removed_ms=mech.torque_removed_ms if mech else None,
                standstill_ms=mech.standstill_ms if mech else None,
                coast_mm=mech.coast_mm if mech else None,
                safety_actions_depending_on_ai_stack=depending,
                elapsed_ms=clock,
                cycle_cost=cycle_cost,
            )
        )

    g2g = 0

    add(
        phase="idle",
        label="Running, safety chain armed",
        stage_ms=0, g2g=0, frames=0,
        regions=["ccplex", "bmc"],
        description=L(
            novice=(
                "Everything is switched on and nothing has happened yet. "
                "Look at the drawing in two rows. Along the top is the "
                "path a picture takes: a camera on the left, a network "
                "link, the big processors in the middle, a graphics card, "
                "and a screen on the right. Along the bottom is a second, "
                "smaller path: a block called the Safety Island, a small "
                "chip called the Safety MCU, a stop output, and the "
                "machine. The program on the big processors sends the "
                "Safety Island a regular signal that means I am still "
                "running. Engineers call it a heartbeat. As long as it "
                "keeps arriving, the bottom row does nothing but listen."
            ),
            plain=(
                "The system is powered and the application is running. The "
                "top row of the map is the frame's path: camera, Sensor "
                "Bridge, network adapter, the CPU complex and GPU with "
                "their memory, the graphics card, the display. The bottom "
                "row is the safety path: the Functional Safety Island, the "
                "safety microcontroller, the stop output and the machine. "
                "The application sends the safety island a heartbeat at a "
                "fixed interval. While it arrives, the safety path only "
                "watches."
            ),
            standard=(
                "The IGX system is up and the Holoscan application is "
                "running on the CPU complex. Two paths cross the map. The "
                "top one carries frames, left to right, from the camera's "
                "glass to the display's glass. The bottom one is the "
                "safety chain: the Functional Safety Island (FSI), the "
                "safety microcontroller (sMCU), the safe-stop output and "
                "the machine. The application sends the FSI a heartbeat "
                "every 10 ms in this illustration. The FSI and the sMCU "
                "are lit on every step of the trace, because they never "
                "stop watching. The board management controller is up as "
                "well, off to one side. No frame is in flight and every "
                "ledger reads zero."
            ),
            technical=(
                "Steady state before the first frame. Application on the "
                "CCPLEX, heartbeat to the FSI at an illustrative 10 ms "
                "period, sMCU monitoring the FSI and the rails, BMC up. "
                "glassToGlassMs 0, stopLatencyMs 0, "
                "safetyActionsDependingOnAiStack computed from the "
                "requires graph as 0."
            ),
            expert=(
                "Idle. Heartbeat CCPLEX to FSI, sMCU watching. Ledgers "
                "zero, 0 safety actions on the AI stack."
            ),
        ),
    )

    g2g += _FRAME_MS["capture"]
    add(
        phase="capture",
        label="The sensor exposes and reads out a frame",
        stage_ms=_FRAME_MS["capture"], g2g=g2g, frames=0,
        regions=["camera"],
        cycle_cost=2,
        description=L(
            novice=(
                "Light comes through the camera's lens and lands on its "
                "sensor. The sensor collects it for a moment, then the "
                "camera reads the picture off the sensor one row at a "
                "time. No computer has seen the picture yet, and already "
                "8 thousandths of a second have gone, in this example. "
                "The clock that matters started when the light arrived. "
                "It will stop when the same picture appears on the "
                "screen. Engineers call that total the glass-to-glass "
                "time, from the glass of the lens to the glass of the "
                "screen."
            ),
            plain=(
                "The camera exposes its sensor and reads the frame out. "
                "This takes 8 ms in this illustration, before the "
                "computer has received anything. The total being measured "
                "is glass-to-glass latency: the time from light entering "
                "the lens to the matching picture leaving the display. "
                "Capture is its first stage."
            ),
            standard=(
                "The camera exposes its sensor and reads the frame out "
                "row by row: 8 ms in this illustration, spent before any "
                "part of the IGX board has the frame. This is the first "
                "line of the glass-to-glass ledger, which counts from "
                "light entering the lens to the matching picture leaving "
                "the display. The running total is 8 ms. The safety "
                "island and safety MCU stay lit; they are listening for "
                "the heartbeat, not looking at the frame."
            ),
            technical=(
                "Capture: exposure plus rolling readout, 8 ms "
                "(illustrative). glassToGlassMs = 8. Nothing on the board "
                "is on the frame's path yet. FSI and sMCU monitoring."
            ),
            expert="Capture, 8 ms. g2g 8.",
        ),
    )

    g2g += _FRAME_MS["ingest"]
    add(
        phase="ingest",
        label="The frame crosses Ethernet into GPU-readable memory",
        stage_ms=_FRAME_MS["ingest"], g2g=g2g, frames=0,
        regions=["sensor-bridge", "connectx", "memory"],
        description=L(
            novice=(
                "The picture has to get from the camera into the "
                "computer. A small board next to the camera, the Holoscan "
                "Sensor Bridge, chops the picture into network packets "
                "and sends them down an Ethernet cable. At the other end "
                "a network card receives them and writes the picture "
                "directly into the computer's memory, in a place the "
                "graphics processor can read. The main processor does not "
                "have to pick each piece up and put it down again, which "
                "is what saves time here. This stage takes 3 thousandths "
                "of a second in this example. Running total: 11."
            ),
            plain=(
                "The Holoscan Sensor Bridge, a small board beside the "
                "camera, sends the frame as Ethernet packets. The "
                "ConnectX-7 network adapter receives them and writes the "
                "frame straight into memory the GPU can read, without "
                "copying it through the operating system. This stage is "
                "3 ms here; the running total is 11 ms."
            ),
            standard=(
                "The Holoscan Sensor Bridge turns the sensor's output "
                "into Ethernet packets, and the ConnectX-7 adapter "
                "receives them. Using RDMA (remote direct memory access), "
                "the adapter writes the payload directly into memory the "
                "GPU reads, so the frame is not copied through the "
                "operating system's network stack. The CPU complex "
                "schedules this but does not carry the pixels. The stage "
                "is 3 ms in this illustration and the running total is "
                "11 ms."
            ),
            technical=(
                "Ingest: HSB packetization, 200 GbE, ConnectX-7 RDMA into "
                "GPU-readable LPDDR5X; no kernel network-stack copy. 3 ms "
                "(illustrative). glassToGlassMs = 11."
            ),
            expert="HSB, CX-7 RDMA into memory, 3 ms. g2g 11.",
        ),
    )

    g2g += _FRAME_MS["preprocess"]
    add(
        phase="preprocess",
        label="Holoscan operators prepare the frame",
        stage_ms=_FRAME_MS["preprocess"], g2g=g2g, frames=0,
        regions=["ccplex", "gpu", "memory"],
        description=L(
            novice=(
                "The program that handles the video is built like a row "
                "of workers passing the picture along, each doing one "
                "job. NVIDIA's software for building it is called "
                "Holoscan, and each worker is called an operator. The "
                "first operators get the picture ready: the camera's raw "
                "readings are turned into ordinary colours, and the "
                "picture is shrunk to the size the next step expects. The "
                "graphics processor does the arithmetic. The main "
                "processor decides which worker goes next. This takes 3 "
                "thousandths of a second in this example. Running total: "
                "14."
            ),
            plain=(
                "The application is a Holoscan pipeline: a chain of "
                "operators that each do one job on the frame. The first "
                "ones convert the sensor's raw format to colour and "
                "resize the frame for the model. The GPU does the work "
                "and the CPU complex schedules the operators. This stage "
                "is 3 ms here; the running total is 14 ms."
            ),
            standard=(
                "The Holoscan application is a graph of operators, and "
                "its scheduler runs on the CPU complex. The first "
                "operators after ingest convert the sensor's raw format "
                "(demosaicing) and resize the frame to the model's input, "
                "both on the integrated GPU, working on the frame where "
                "the adapter left it. The stage is 3 ms in this "
                "illustration and the running total is 14 ms. From here "
                "until the display, every stage depends on the scheduler "
                "on the CPU complex continuing to run."
            ),
            technical=(
                "Preprocess: demosaic and resize operators on the iGPU, "
                "scheduled from the CCPLEX, in place in shared memory. "
                "3 ms (illustrative). glassToGlassMs = 14."
            ),
            expert="Demosaic and resize on the iGPU, 3 ms. g2g 14.",
        ),
    )

    g2g += _FRAME_MS["infer"]
    add(
        phase="infer",
        label="The model runs on the frame",
        stage_ms=_FRAME_MS["infer"], g2g=g2g, frames=0,
        regions=["ccplex", "gpu", "memory"],
        cycle_cost=3,
        description=L(
            novice=(
                "Now the artificial intelligence part. A trained model "
                "looks at the picture and marks what it finds: the tip of "
                "a surgical tool, say, or a person's arm inside a robot's "
                "working area. This is the biggest single job in the "
                "whole chain, 14 thousandths of a second in this example, "
                "and it is done by the graphics processor. It is also the "
                "most complicated software on the board. Running total: "
                "28."
            ),
            plain=(
                "The model runs on the frame and marks what it finds, "
                "such as a surgical tool or a person inside a robot cell. "
                "Inference is the largest computing stage, 14 ms in this "
                "illustration, and it runs on the GPU. The running total "
                "is 28 ms."
            ),
            standard=(
                "The inference operator runs the model on the prepared "
                "frame: a segmentation or tracking network that marks a "
                "surgical tool, or a person inside a robot's working "
                "volume. It is the largest stage the computer itself "
                "contributes, 14 ms in this illustration, on the "
                "integrated GPU. The running total is 28 ms. This is also "
                "where the software stack is deepest: an inference "
                "runtime, a GPU driver, the model, and the application "
                "that calls them, all on the CPU complex and the GPU."
            ),
            technical=(
                "Inference operator on the iGPU, 14 ms (illustrative), "
                "the largest compute line of the frame ledger. "
                "glassToGlassMs = 28."
            ),
            expert="Inference on the iGPU, 14 ms. g2g 28.",
        ),
    )

    g2g += _FRAME_MS["render"]
    add(
        phase="render",
        label="The overlay is drawn over the frame",
        stage_ms=_FRAME_MS["render"], g2g=g2g, frames=0,
        regions=["ccplex", "dgpu"],
        description=L(
            novice=(
                "The model's answer is a set of marks, and somebody has "
                "to see them. A drawing step lays the marks over the "
                "original picture, like tracing an outline onto a "
                "photograph. Holoscan's drawing operator is called "
                "Holoviz. In this example the separate graphics card does "
                "the drawing, which takes 4 thousandths of a second. "
                "Running total: 32."
            ),
            plain=(
                "Holoviz, Holoscan's visualization operator, draws the "
                "model's result over the video frame. In this "
                "illustration the discrete RTX card does this, in 4 ms. "
                "The running total is 32 ms."
            ),
            standard=(
                "Holoviz, Holoscan's visualization operator, composites "
                "the model's output over the video frame. In this twin "
                "the discrete RTX PRO card does the drawing, which is an "
                "illustrative division of work between the two GPUs. The "
                "stage is 4 ms and the running total is 32 ms. The frame "
                "now exists as a finished picture in the card's memory "
                "and has not yet left the board."
            ),
            technical=(
                "Holoviz composite on the dGPU (the twin's placement), "
                "4 ms (illustrative). glassToGlassMs = 32."
            ),
            expert="Holoviz on the dGPU, 4 ms. g2g 32.",
        ),
    )

    g2g += _FRAME_MS["display"]
    add(
        phase="display",
        label="The frame reaches the display: glass to glass",
        stage_ms=_FRAME_MS["display"], g2g=g2g, frames=1,
        regions=["dgpu", "display"],
        cycle_cost=3,
        description=L(
            novice=(
                "The finished picture goes down a cable to the screen. A "
                "screen redraws itself a fixed number of times a second "
                "and the picture has to wait for the next redraw, and "
                "then the screen itself takes a moment to change. That "
                "costs 14 thousandths of a second in this example, as "
                "much as the artificial intelligence did. The picture is "
                "now on the glass. Add the six stages up: 8, 3, 3, 14, 4 "
                "and 14 make 46 thousandths of a second from lens to "
                "screen. The counter shows the same 46, because it is "
                "that sum and nothing else. These numbers are examples, "
                "not measurements."
            ),
            plain=(
                "The graphics card sends the picture to the display, "
                "which shows it on its next refresh. Waiting for the "
                "refresh and the panel's own response take 14 ms in this "
                "illustration. The frame has now gone from glass to "
                "glass. The six stages are 8, 3, 3, 14, 4 and 14 ms, and "
                "the total is exactly their sum: 46 ms. NVIDIA publishes "
                "no figure for IGX Thor; these are illustrative."
            ),
            standard=(
                "The card scans the picture out and the display shows it "
                "on its next refresh: 14 ms in this illustration for the "
                "wait and the panel's response. The frame has travelled "
                "from glass to glass, and the ledger closes: 8 + 3 + 3 + "
                "14 + 4 + 14 = 46 ms, which is what the counter reads, "
                "because the counter is that sum. For scale, NVIDIA said "
                "in 2022 that Holoscan could stream 4K at 60 Hz in under "
                "50 ms on the IGX Orin Developer Kit; it has published no "
                "comparable figure for IGX Thor, and every line here is "
                "illustrative. One frame has been displayed."
            ),
            technical=(
                "Scan-out plus refresh wait and panel response, 14 ms "
                "(illustrative). Frame ledger closes: glassToGlassMs = 46 "
                "= sum of six stages, asserted with no tolerance. "
                "framesDisplayed = 1. No IGX Thor latency figure is "
                "published."
            ),
            expert="Scan-out, 14 ms. g2g 46 = sum of ledger. 1 frame shown.",
        ),
    )

    hang_ms = _FRAME_MS["capture"] + _FRAME_MS["ingest"] + _FRAME_MS["preprocess"]
    add(
        phase="hang",
        label="The next frame stalls: the AI stack stops answering",
        stage_ms=hang_ms, g2g=hang_ms, frames=1,
        regions=["camera", "sensor-bridge", "connectx", "display"],
        alive=False, hung_regions=hung,
        description=L(
            novice=(
                "The next picture sets off the same way: camera, cable, "
                "memory, the first few workers. Then the program freezes. "
                "It does not matter why; large programs sometimes do. "
                "Look at what has not changed. The camera is still "
                "sending pictures. The screen is still lit, showing the "
                "last picture it was given, so it looks as if everything "
                "is fine. The machine is still moving. And the frozen "
                "program is the part that understood the pictures, so it "
                "cannot be the part that raises the alarm. The blocks "
                "drawn with a broken red outline are the frozen ones. The "
                "one thing that has changed is that the regular signal to "
                "the Safety Island has stopped."
            ),
            plain=(
                "The next frame is captured, ingested and preprocessed as "
                "before, and then the application on the CPU complex "
                "hangs. The camera keeps sending frames. The display "
                "keeps showing the last one, so the picture looks live "
                "and is not. The machine keeps moving. The hung software "
                "cannot report its own failure. What has changed is that "
                "the heartbeat to the safety island has stopped. The "
                "hung parts are drawn dashed."
            ),
            standard=(
                "The next frame gets as far as inference, 14 ms in, and "
                "the application on the CPU complex hangs. The cause does "
                "not matter to what follows. Frames keep arriving at the "
                "network adapter and nothing consumes them. The discrete "
                "GPU keeps scanning out the last picture it was given, so "
                "the display shows a frozen frame that looks live. The "
                "machine is still moving. The stack that would have "
                "recognised a hazard is the stack that has stopped, so it "
                "cannot be asked to act. The CPU complex, the GPU, the "
                "memory and the RTX card are drawn dashed: this twin "
                "treats the whole AI stack as lost. The heartbeat to the "
                "safety island has stopped, and the stop ledger starts "
                "counting from here."
            ),
            technical=(
                "Frame 2 stalls at the inference operator at 14 ms; the "
                "application on the CCPLEX is hung. hungRegions = the AI "
                "stack (CCPLEX, iGPU, memory, dGPU). aiPathAlive false, "
                "framesDisplayed stays 1, dGPU repeats the last frame. "
                "Heartbeat to the FSI ceases; stopLatencyMs counts from "
                "this step."
            ),
            expert=(
                "CCPLEX application hangs at inference. Frozen frame on "
                "screen, machine moving, heartbeat gone."
            ),
        ),
    )

    stop_ms = STOP_LEDGER[0].ms
    add(
        phase="detect",
        label="The heartbeat window runs out",
        stage_ms=STOP_LEDGER[0].ms, g2g=hang_ms, frames=1,
        regions=["fsi", "smcu"],
        alive=False, hung_regions=hung,
        missed=HEARTBEATS_IN_WINDOW, stop_ms=stop_ms,
        cycle_cost=6,
        description=L(
            novice=(
                "The Safety Island is waiting for the regular signal. One "
                "does not come. That alone proves nothing, because a busy "
                "program can be a little late. So the Safety Island waits "
                "for a second one, and a third. Three in a row missing, "
                "30 thousandths of a second in this example, and it "
                "accepts that the program is not coming back. This is the "
                "longest wait in the whole story, and it is the price of "
                "doing things this way. A separate watcher cannot see "
                "inside the frozen program. It can only notice silence, "
                "and silence takes time to be sure of. For all of that "
                "time the machine keeps moving. Make the wait shorter and "
                "the machine would stop every time the program was "
                "briefly slow."
            ),
            plain=(
                "The safety island misses one heartbeat, then a second, "
                "then a third. Only after a full window of three, 30 ms "
                "in this illustration, does it conclude the application "
                "has hung. This is the longest stage in the trace and "
                "the real cost of an independent safety path: a watchdog "
                "can only detect silence, and it cannot tell a hung "
                "program from a slow one until the window has passed. "
                "The machine moves the whole time. A shorter window would "
                "cause false stops whenever a frame ran long."
            ),
            standard=(
                "The Functional Safety Island expects a heartbeat every "
                "10 ms and tolerates none for a window of three. It "
                "misses one, two, three: 30 ms in this illustration, the "
                "longest stage in the trace. This is the honest cost of "
                "keeping safety off the AI path. The island cannot "
                "inspect the hung application; it can only observe that "
                "the heartbeat has stopped, and it cannot tell hung from "
                "slow until the window has run out. The machine is moving "
                "for all of it. The window is a design choice with two "
                "bad ends: too long and the machine travels further "
                "before stopping, too short and an inference that runs "
                "late causes a stop nobody wanted. NVIDIA's brief lists a "
                "heartbeat mechanism at several layers; the period and "
                "window here are illustrative. The only figures NVIDIA "
                "has published are for the IGX Orin reference firmware, "
                "where the safety MCU polls the CPU complex every 3 "
                "seconds and sends a stop after 3 minutes without "
                "recovery."
            ),
            technical=(
                "FSI heartbeat watchdog: period 10 ms, window 3 beats, "
                "30 ms to detection (all illustrative). heartbeatsMissed "
                "= 3, stopLatencyMs = 30. Unique max cycleCost. The "
                "window bounds stop latency from below and the "
                "false-trip rate from above. Published reference point: "
                "IGX Orin SEP firmware, sMCU polls a CCPLEX client over "
                "SPI every 3 s, PAUSE on loss, STOP after 3 min."
            ),
            expert=(
                "Watchdog window, 3 x 10 ms. The cost of independence: "
                "detection by timeout only."
            ),
        ),
    )

    stop_ms += STOP_LEDGER[1].ms + STOP_LEDGER[2].ms
    add(
        phase="stop",
        label="Safe stop asserted with the AI stack hung",
        stage_ms=STOP_LEDGER[1].ms + STOP_LEDGER[2].ms, g2g=hang_ms, frames=1,
        regions=["fsi", "smcu", "safe-stop"],
        alive=False, hung_regions=hung,
        missed=HEARTBEATS_IN_WINDOW, stop_ms=stop_ms, stop_due=True,
        description=L(
            novice=(
                "The Safety Island decides: stop. It tells the Safety "
                "MCU, the small separate chip next to it, and that chip "
                "switches the stop output. Both steps together take 2 "
                "thousandths of a second in this example. Now look at "
                "the top row. The big processors, the memory and the "
                "graphics card are all still frozen, and none of them was "
                "asked for anything. The decision and the signal both "
                "happened in the bottom row. That is what the counter "
                "called safety actions depending on the AI stack is "
                "counting. It is worked out from the drawing itself, by "
                "following what each safety part needs in order to work, "
                "and the answer is none. If the stop had instead been "
                "sent by the frozen program, the same working-out gives "
                "two, and no stop would have happened."
            ),
            plain=(
                "The safety island decides to stop and signals the safety "
                "microcontroller, which drives the safe-stop output: 1 ms "
                "each in this illustration. The CPU complex, GPU, memory "
                "and graphics card are still hung and took no part. The "
                "counter of safety actions depending on the AI stack is "
                "computed from the map's dependency graph and reads 0. "
                "Run the same model with the stop commanded by the "
                "application and it reads 2, and the stop never happens."
            ),
            standard=(
                "The safety island's state machine moves to stop and "
                "signals the safety MCU, and the safety MCU drives the "
                "safe-stop output: 1 ms each in this illustration, 32 ms "
                "since the hang. Every part of the AI stack is still "
                "hung, and none of them was needed. That is not a "
                "sentence typed into the trace. The engine walks the "
                "map's dependency graph from each safety action's path, "
                "collects everything that path requires, and counts the "
                "actions that reach the CPU complex, the GPU, the memory "
                "or the RTX card: zero. It then checks that the stop's "
                "requirements do not intersect the hung set, and only "
                "then marks the output asserted. Under the counterfactual "
                "graph, where the application commands the output, the "
                "count is 2 and the output is never asserted. The island "
                "watches the CPU complex; it does not require it."
            ),
            technical=(
                "FSI decision 1 ms, sMCU output 1 ms (illustrative). "
                "stopLatencyMs = 32. safeStopAsserted = the heartbeat "
                "action's requirement closure does not intersect the "
                "hung set. safetyActionsDependingOnAiStack = 0 by graph "
                "walk; 2 under COUNTERFACTUAL_LINKS, where the same "
                "simulate() never asserts. Monitors edges are not "
                "requirements."
            ),
            expert=(
                "FSI to sMCU to safe-stop, 2 ms, AI stack still hung. "
                "Counter 0 by graph walk, 2 in the counterfactual."
            ),
        ),
    )

    stop_ms += STOP_LEDGER[3].ms
    add(
        phase="safe",
        label="Torque removed",
        stage_ms=STOP_LEDGER[3].ms, g2g=hang_ms, frames=1,
        regions=["fsi", "smcu", "safe-stop", "machine", "bmc"],
        alive=False, hung_regions=hung,
        missed=HEARTBEATS_IN_WINDOW, stop_ms=stop_ms,
        stop_due=True, stopped=True,
        cycle_cost=2,
        description=L(
            novice=(
                "The machine's motor drive receives the stop signal and "
                "takes the force off the motors, which takes 10 "
                "thousandths of a second in this example. Add the stop up "
                "the same way as the picture: 30 to be sure of the silence, "
                "1 to decide, 1 to signal and 10 for the drive make 42 "
                "thousandths of a second from the freeze to the force "
                "coming off. That is not the same as stopping. A moving arm "
                "keeps going. In this example a brake needs 40 more "
                "thousandths of a second to clamp and then 160 to bring the "
                "arm to rest, so it comes to rest 242 thousandths of a "
                "second after the freeze, having travelled 120 millimetres "
                "after the drive let go. These machine figures are "
                "estimates. Nothing has been repaired either: the program "
                "is still frozen and the screen still shows the old picture."
            ),
            plain=(
                "The drive removes torque, 10 ms in this illustration, and "
                "the stop ledger closes: 30 + 1 + 1 + 10 = 42 ms from the "
                "hang. The machine has not stopped yet. A holding brake "
                "takes 40 ms to engage and 160 ms to bring the moving axis "
                "to rest, so standstill comes 242 ms after the hang, 120 mm "
                "further on. The machine figures are estimates. The AI "
                "stack is still hung and the display still shows the old "
                "frame. Recovery is a separate job for the board management "
                "controller, through which an engineer can inspect and reset "
                "the system remotely."
            ),
            standard=(
                "The machine's drive removes torque, 10 ms in this "
                "illustration, and the stop ledger closes exactly: 30 + 1 + "
                "1 + 10 = 42 ms from the hang, of which 30 was waiting to be "
                "sure. Removing torque is not stopping. The axis drawn here "
                "moves at 1 m/s; its holding brake takes 40 ms to engage and "
                "then brakes it at 6.25 m/s², so it reaches standstill 242 "
                "ms after the hang, 120 mm after the drive let go. Those "
                "machine figures are estimates, and they are what a safety "
                "distance has to count. Nothing has been fixed: the AI stack "
                "is still hung and the one displayed frame is still on the "
                "screen. Recovery is management, not safety: the board "
                "management controller gives an engineer a console and a "
                "reset from elsewhere, and on IGX Orin NVIDIA documents it "
                "reaching the safety MCU as well. Nothing in the stop waited "
                "for it; the graph has no requires edge into it. DellIDRAC "
                "and DellPowerEdgeR770 in this repo cover the same kind of "
                "controller acting before a host starts; here the point is "
                "the part that acts after one fails."
            ),
            technical=(
                "Actuator stage 10 ms (illustrative). Stop ledger closes: "
                "stopLatencyMs = 42 = 30 + 1 + 1 + 10, no tolerance. "
                "torqueRemovedMs 42; brake delay 40 ms plus 160 ms of "
                "braking gives standstillMs 242 and coastMm 120 (1 m/s, "
                "6.25 m/s², estimates). machineMoving stays true. AI stack "
                "still in hungRegions; framesDisplayed 1. BMC lit for "
                "out-of-band recovery; no requires edge targets it."
            ),
            expert=(
                "Torque off at 42 ms from the hang; standstill at 242 ms, "
                "120 mm on (estimates). AI stack still hung; BMC recovery "
                "is management."
            ),
        ),
    )

    return states
