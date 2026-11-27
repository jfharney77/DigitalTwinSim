"""Pure click-to-photon engine for the NVIDIA Reflex twin.

``simulate()`` returns the deterministic trace of one mouse click's journey
to the screen in a GPU-bound game with Reflex Low Latency on, as a
millisecond ledger, beside the same click with Reflex off. Same purity rule
as every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

Nothing about the queue is authored. ``frame_timing()`` runs a small
frame-loop model, CPU work, an optional render queue, GPU work, frame after
frame until it settles, in three modes:

* ``off``: the CPU starts the next frame as soon as it can. When the GPU is
  the slower side the CPU runs ahead, one finished frame waits in the render
  queue, and the CPU's next frame blocks until a slot frees (NVIDIA's "CPU
  back pressure").
* ``driver-ultra``: the driver's just-in-time setting, modelled as a queue of
  depth 0. The queue wait goes; the back pressure stays, because the driver
  cannot tell the game when to sample input.
* ``reflex``: the game calls the SDK's sleep before it samples input, so the
  CPU starts each frame just late enough to finish as the GPU comes free.
  No queue, no back pressure; the idle time still exists but sits before the
  sample, where it does not age the click.

``ledger()`` turns one mode into the click's stage-by-stage budget, and the
trace is built from two ledgers, ``reflex`` and ``off``, so every total in
the trace is a sum the tests recompute. All figures are illustrative and are
multiples of 0.5 ms, which binary floating point holds exactly, so the sums
are asserted with no tolerance.

The one idea is ``ms_waiting_in_render_queue``: 0 on every step, with
``cf_ms_waiting_in_render_queue`` showing what the same model gives without
Reflex. The honest limits are modelled too: the frame rate is the same in
every mode, and when the CPU is the slower side there is no queue to remove.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import ClickState, ModeRow

# --- the illustrative machine --------------------------------------------
# A GPU-bound shooter: the CPU needs 5 ms per frame, the GPU 10 ms.

#: Mouse switch debounce and microcontroller, ms. Illustrative.
MOUSE_MS = 1.0
#: Average wait for the next USB report at a 1,000 Hz polling rate: half of
#: the 1 ms interval.
USB_POLL_WAIT_MS = 0.5
PERIPHERAL_MS = MOUSE_MS + USB_POLL_WAIT_MS

#: CPU work per frame, ms. Illustrative.
SIM_MS = 2.0
SUBMIT_MS = 2.0
DRIVER_MS = 1.0
CPU_MS = SIM_MS + SUBMIT_MS + DRIVER_MS  # 5.0

#: GPU work per frame, ms. Illustrative: 100 frames per second when GPU-bound.
GPU_MS = 10.0

#: Sending the frame to mid-screen on a 240 Hz variable-refresh monitor:
#: about half of a 4.17 ms refresh, rounded. Illustrative.
SCANOUT_MS = 2.0
#: Monitor processing plus pixel response. Illustrative.
DISPLAY_MS = 1.5

#: The cost of a late reprojection pass in the Frame Warp epilogue. A
#: stand-in: NVIDIA has published no figure.
WARP_MS = 1.0

#: Reflex 2 Frame Warp had not been released when this twin was last
#: verified (announced January 2025; no release in July 2026 reporting;
#: still "coming soon" on NVIDIA's Reflex page and "sign up to be notified"
#: on its developer page on November 27, 2026).
FRAME_WARP_SHIPPING = False

#: The CPU-bound contrast: a light esports scene where the CPU is the slower
#: side. Illustrative.
CPU_BOUND = dict(sim=4.0, submit=3.0, driver=1.0, gpu=4.0)
GPU_BOUND = dict(sim=SIM_MS, submit=SUBMIT_MS, driver=DRIVER_MS, gpu=GPU_MS)

#: Frames allowed to wait in the render queue, by mode. One queued frame with
#: everything off is the twin's choice; real queue depths vary by game and
#: driver (the example in NVIDIA's 2020 launch post runs two frames ahead).
#: Depth 0 for the driver's Ultra setting follows NVIDIA's SDK integration
#: guide: Present-block based, queueing minimized, backpressure kept.
QUEUE_DEPTH = {"off": 1, "driver-ultra": 0}

MODES = ("off", "driver-ultra", "reflex")

#: The ledger's stages, in the order the click meets them.
STAGES = (
    "peripheral", "sample", "simulate", "submit", "driver", "queue",
    "render", "scanout", "photons",
)


class FrameTiming(NamedTuple):
    """Steady-state timing of one frame, in ms."""

    period: float         # time between frames reaching the GPU
    back_pressure: float  # finished CPU work blocked, waiting for a queue slot
    queue: float          # the frame waiting in the render queue
    sleep: float          # CPU held back before the input sample (Reflex)


def frame_timing(mode: str, cpu_ms: float, gpu_ms: float, frames: int = 64) -> FrameTiming:
    """Run the frame loop until it settles and report the last frame.

    ``start[i]`` is when the CPU samples input for frame i, ``handoff[i]``
    when the frame leaves the CPU side, ``gpu_start[i]`` when the GPU begins
    it. The click's wait after its sample is ``gpu_start - start - cpu_ms``,
    split into back pressure (before the hand-off) and queue (after it).
    """
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    start = [0.0]
    handoff: list[float] = []
    gpu_start: list[float] = []
    sleeps = [0.0]
    for i in range(frames):
        ready = start[i] + cpu_ms
        gpu_free = gpu_start[i - 1] + gpu_ms if i else 0.0
        if mode == "reflex":
            # The sleep already put ``ready`` where the GPU comes free.
            h = ready
        else:
            depth = QUEUE_DEPTH[mode]
            if depth == 0:
                # No queue: the frame is handed over only when the GPU can
                # start it.
                h = max(ready, gpu_free)
            else:
                # A slot frees when the GPU starts the frame ``depth`` back.
                slot = gpu_start[i - depth] if i - depth >= 0 else 0.0
                h = max(ready, slot)
        g = max(h, gpu_free)
        handoff.append(h)
        gpu_start.append(g)
        # When may the CPU sample input for the next frame?
        nxt = h
        sleep = 0.0
        if mode == "reflex":
            # Just in time: late enough that the work finishes as the GPU
            # comes free, never earlier than the CPU itself is free.
            nxt = max(h, g + gpu_ms - cpu_ms)
            sleep = nxt - h
        start.append(nxt)
        sleeps.append(sleep)
    i = frames - 1
    return FrameTiming(
        period=gpu_start[i] - gpu_start[i - 1],
        back_pressure=handoff[i] - (start[i] + cpu_ms),
        queue=gpu_start[i] - handoff[i],
        sleep=sleeps[i],
    )


def ledger(
    mode: str,
    sim: float = SIM_MS,
    submit: float = SUBMIT_MS,
    driver: float = DRIVER_MS,
    gpu: float = GPU_MS,
) -> dict[str, float]:
    """The click's budget, stage by stage, for one mode. The ``queue`` stage
    is back pressure plus queue wait; both are also returned on their own."""
    t = frame_timing(mode, sim + submit + driver, gpu)
    return {
        "peripheral": PERIPHERAL_MS,
        # An average click lands half-way between two input samples, and the
        # game samples once per frame in every mode.
        "sample": t.period / 2,
        "simulate": sim,
        "submit": submit,
        "driver": driver,
        "queue": t.back_pressure + t.queue,
        "render": gpu,
        "scanout": SCANOUT_MS,
        "photons": DISPLAY_MS,
        # Not stages: carried for the counters.
        "_back_pressure": t.back_pressure,
        "_queue": t.queue,
        "_sleep": t.sleep,
        "_period": t.period,
    }


def end_to_end(row: dict[str, float]) -> float:
    return sum(row[stage] for stage in STAGES)


def aim_age_with_frame_warp() -> float:
    """The modelled age of a camera movement if a late warp re-reads the
    mouse just before scanout: the mouse, the warp pass, scanout and the
    monitor. The twin's arithmetic on a stand-in warp cost, not a
    measurement and not NVIDIA's figure."""
    return PERIPHERAL_MS + WARP_MS + SCANOUT_MS + DISPLAY_MS


_MODE_ROWS = [
    ("gpu-off", "GPU-bound, Reflex off", "gpu-bound", "off",
     "The counterfactual in the trace: the CPU runs ahead, one frame waits in the queue."),
    ("gpu-driver-ultra", "GPU-bound, driver Ultra Low Latency only", "gpu-bound", "driver-ultra",
     "NVIDIA: the driver setting can reduce the render queue but cannot remove the CPU back pressure. Modelled as a queue of depth 0."),
    ("gpu-reflex", "GPU-bound, Reflex on", "gpu-bound", "reflex",
     "The trace: the SDK's sleep sits before the input sample, so nothing waits after it."),
    ("cpu-off", "CPU-bound, Reflex off", "cpu-bound", "off",
     "The CPU is the slower side, so the GPU waits for it and no queue forms."),
    ("cpu-reflex", "CPU-bound, Reflex on", "cpu-bound", "reflex",
     "Nothing to remove: the same ledger as Reflex off. NVIDIA: most effective when GPU bottlenecked."),
]


def mode_rows() -> list[ModeRow]:
    """The honest contrast: three settings GPU-bound, two CPU-bound, all from
    ``frame_timing``."""
    rows: list[ModeRow] = []
    baseline: dict[str, float] = {}
    for rid, label, bottleneck, mode, basis in _MODE_ROWS:
        work = GPU_BOUND if bottleneck == "gpu-bound" else CPU_BOUND
        row = ledger(mode, **work)
        total = end_to_end(row)
        if mode == "off":
            baseline[bottleneck] = total
        rows.append(
            ModeRow(
                id=rid,
                label=label,
                bottleneck=bottleneck,
                mode=mode,
                cpu_ms=work["sim"] + work["submit"] + work["driver"],
                gpu_ms=work["gpu"],
                frame_period_ms=row["_period"],
                frames_per_second=1000.0 / row["_period"],
                back_pressure_ms=row["_back_pressure"],
                queue_ms=row["_queue"],
                pacer_sleep_ms=row["_sleep"],
                end_to_end_ms=total,
                saved_ms=baseline[bottleneck] - total,
                basis=basis,
            )
        )
    return rows


_PATH = [
    "mouse", "input-buffer", "sim", "submit", "driver", "gpu", "scanout",
    "panel",
]


def _steps() -> list[dict]:
    """The click's journey as a list of stages, before the ledgers are run.
    ``stage`` names the ledger line each step adds; ``None`` adds nothing."""
    return [
        dict(
            phase="idle",
            stage=None,
            label="A GPU-bound game, before the click",
            description=L(
                novice=(
                    "A shooting game is running on a PC. Two parts take turns "
                    "to make every picture: the processor (the CPU) works out "
                    "what happened in the game, and the graphics chip (the "
                    "GPU) draws it. In this scene the drawing is the slow "
                    "part. The CPU needs 5 thousandths of a second, "
                    "5 milliseconds, for its share, and the GPU needs 10. A "
                    "game like that is called GPU-bound, and it shows 100 "
                    "pictures, or frames, every second. NVIDIA Reflex is "
                    "switched on. Its job is to stop the CPU from getting "
                    "ahead of the GPU, so it makes the CPU rest for "
                    "5 milliseconds at the start of every frame. Nobody has "
                    "clicked yet. All the numbers in this twin are made up "
                    "to be plausible; the sums are exact."
                ),
                plain=(
                    "A shooter is running GPU-bound: the CPU needs 5 ms per "
                    "frame and the GPU needs 10 ms, so the game runs at "
                    "100 frames per second. Reflex Low Latency is on. Each "
                    "frame, it holds the CPU back for 5 ms before the game "
                    "reads its input, so the CPU's work finishes as the GPU "
                    "comes free. No click yet. Figures are illustrative."
                ),
                standard=(
                    "A shooter is running with the GPU as the bottleneck: "
                    "the CPU's share of a frame (simulation, render "
                    "submission, driver) takes 5 ms and the GPU's takes "
                    "10 ms, so frames leave at 100 per second. Reflex Low "
                    "Latency is on. The game calls the Reflex SDK once per "
                    "frame before it samples input, and the SDK sleeps the "
                    "thread for 5 ms, the difference between the two sides, "
                    "so that the CPU's work lands on the GPU just as the GPU "
                    "finishes the frame before. With Reflex off, the same "
                    "machine runs at the same 100 frames per second; what "
                    "differs is where the spare 5 ms and one whole queued "
                    "frame sit. No click yet: both ledgers read zero. Every "
                    "figure is illustrative and a multiple of 0.5 ms, so the "
                    "sums that follow are exact."
                ),
                technical=(
                    "GPU-bound steady state: CPU 5 ms (2 sim + 2 submit + "
                    "1 driver), GPU 10 ms, 100 fps in both runs. Reflex on: "
                    "SDK sleep 5 ms per frame ahead of the input sample. "
                    "Both ledgers at 0. Figures illustrative, sums exact."
                ),
                expert=(
                    "GPU-bound: CPU 5 ms, GPU 10 ms, 100 fps. Reflex sleep "
                    "5 ms pre-sample. Ledgers 0."
                ),
            ),
            active_regions=["frame-pacer", "sim", "submit", "driver", "gpu",
                            "scanout", "panel"],
        ),
        dict(
            phase="peripheral",
            stage="peripheral",
            label="The switch closes and the mouse reports it",
            description=L(
                novice=(
                    "The player presses the mouse button. Inside the mouse a "
                    "tiny switch closes, and a small chip in the mouse "
                    "checks that it was a real press and not a bounce of the "
                    "metal contact. That takes about 1 millisecond here. The "
                    "mouse then has to wait for its next turn to talk to the "
                    "PC. This mouse reports 1,000 times a second, so on "
                    "average the wait is half a millisecond. The click is "
                    "now 1.5 milliseconds old, and it has only just reached "
                    "the computer. Reflex has no say in this part, so the "
                    "number is the same with it on or off."
                ),
                plain=(
                    "The button is pressed. The mouse's switch and "
                    "microcontroller take about 1 ms to register it, and "
                    "the report waits on average 0.5 ms for the next USB "
                    "poll at 1,000 Hz. The click is 1.5 ms old when the PC "
                    "receives it. Reflex does not act here: both ledgers "
                    "read 1.5 ms."
                ),
                standard=(
                    "The button is pressed. NVIDIA calls this first stretch "
                    "peripheral latency: the time for the input device to "
                    "process a mechanical input and send it to the PC. Here "
                    "the switch and the mouse's microcontroller take 1 ms, "
                    "and the report then waits for the next USB poll, on "
                    "average half of the 1 ms interval at a 1,000 Hz polling "
                    "rate. The click reaches the PC 1.5 ms old. Reflex Low "
                    "Latency is a change to how the game paces its frames, "
                    "so it cannot touch this stage; the ledger with Reflex "
                    "off reads the same 1.5 ms."
                ),
                technical=(
                    "Peripheral latency: 1.0 ms switch + MCU, 0.5 ms mean "
                    "USB poll wait at 1 kHz. Click age 1.5 ms in both runs. "
                    "Outside Reflex's reach."
                ),
                expert="Peripheral 1.5 ms (1.0 + 0.5 poll). Same both runs.",
            ),
            active_regions=["mouse"],
        ),
        dict(
            phase="sample",
            stage="sample",
            label="The click waits to be sampled",
            description=L(
                novice=(
                    "The click has reached the PC, but the game is not "
                    "listening all the time. It looks at the mouse once at "
                    "the start of each frame, and there is a frame every "
                    "10 milliseconds. A click can land at any moment "
                    "between two looks, so on average it waits half of "
                    "that, 5 milliseconds. That is true with Reflex on or "
                    "off, because the game makes the same number of frames "
                    "either way. What Reflex changes is what the CPU is "
                    "doing during this wait. With Reflex on, the CPU is "
                    "resting on purpose, before the look. With Reflex off, "
                    "it looked earlier and is already busy on a frame that "
                    "will then have to stand in line. The click is "
                    "6.5 milliseconds old in both cases."
                ),
                plain=(
                    "The game samples input once per frame, and frames "
                    "start every 10 ms in both runs, so an average click "
                    "waits 5 ms in the operating system's input buffer. "
                    "With Reflex on, this is where the SDK's 5 ms sleep "
                    "happens: before the sample. Click age: 6.5 ms in both "
                    "ledgers."
                ),
                standard=(
                    "The report sits in the operating system's input buffer "
                    "until the game next reads it. The game samples once "
                    "per frame, and a frame starts every 10 ms in both "
                    "runs, so a click that arrives at an average moment "
                    "waits half a frame: 5 ms. Reflex does not shorten this "
                    "wait. What it does is decide when the sample is taken. "
                    "The Reflex SDK's sleep sits in front of the sample, so "
                    "the CPU idles first and reads the mouse last, as late "
                    "as it can while still finishing in time for the GPU. "
                    "With Reflex off the CPU samples the moment it is free "
                    "and does its waiting afterwards, holding an input that "
                    "is getting older. Click age: 6.5 ms in both ledgers; "
                    "the two part company four stages from here."
                ),
                technical=(
                    "Input sampled once per frame; frame period 10 ms in "
                    "both runs, so mean wait 5 ms. Reflex places its 5 ms "
                    "sleep ahead of the sample (sample as late as "
                    "possible). Click age 6.5 ms both runs."
                ),
                expert="Mean sample wait = period/2 = 5 ms. Sleep precedes sample. 6.5 ms.",
            ),
            active_regions=["input-buffer", "frame-pacer"],
        ),
        dict(
            phase="simulate",
            stage="simulate",
            label="Simulation — the game acts on the click",
            description=L(
                novice=(
                    "The game reads the mouse and finds the click. Now its "
                    "logic runs: the gun fires, the game works out where "
                    "the shot goes, and everything in the world moves "
                    "forward one small step. Programmers call this the "
                    "simulation. It takes 2 milliseconds here. The click is "
                    "8.5 milliseconds old. Reflex does not make this work "
                    "any quicker; the number is the same with it off."
                ),
                plain=(
                    "The game samples input, sees the click and runs its "
                    "logic for the frame: 2 ms of simulation. Click age "
                    "8.5 ms in both ledgers. Reflex does not speed up the "
                    "work itself."
                ),
                standard=(
                    "The game samples input, finds the click and runs the "
                    "frame's simulation: the shot is registered, physics "
                    "and animation advance, the camera is placed. That is "
                    "2 ms of CPU work here, and from this moment the frame "
                    "carries the click with it. The Reflex SDK marks the "
                    "start and end of simulation with latency markers, "
                    "which is how a game can report this stage as a number. "
                    "Reflex does not make simulation faster. Click age: "
                    "8.5 ms in both ledgers."
                ),
                technical=(
                    "Input sample, then 2 ms simulation (bracketed by SDK "
                    "latency markers). Click age 8.5 ms both runs; the work "
                    "is not shortened."
                ),
                expert="Simulation 2 ms. 8.5 ms both runs.",
            ),
            active_regions=["sim", "latency-markers"],
        ),
        dict(
            phase="submit",
            stage="submit",
            label="Render submission — the frame becomes draw calls",
            description=L(
                novice=(
                    "The game now knows what the next picture should show. "
                    "It has to describe that picture to the graphics chip, "
                    "as a long list of instructions: draw this wall, this "
                    "player, this muzzle flash. Writing the list is called "
                    "render submission, and it takes 2 milliseconds here. "
                    "The click is 10.5 milliseconds old, with Reflex on or "
                    "off."
                ),
                plain=(
                    "The render thread turns the simulated world into draw "
                    "calls for the frame: 2 ms of render submission. Click "
                    "age 10.5 ms in both ledgers."
                ),
                standard=(
                    "The render thread walks the scene and issues the "
                    "frame's draw calls through the graphics API (Direct3D "
                    "or Vulkan). NVIDIA's name for this stage is render "
                    "submission, and it takes 2 ms here. It is still CPU "
                    "work, and it is the same work with Reflex on or off. "
                    "Click age: 10.5 ms in both ledgers."
                ),
                technical=(
                    "Render submission: 2 ms of draw-call issue on the "
                    "render thread. Click age 10.5 ms both runs."
                ),
                expert="Render submission 2 ms. 10.5 ms.",
            ),
            active_regions=["submit", "latency-markers"],
        ),
        dict(
            phase="driver",
            stage="driver",
            label="Driver — the last of the CPU's work",
            description=L(
                novice=(
                    "The list of drawing instructions goes to the graphics "
                    "driver, the piece of software that knows how to talk "
                    "to this particular graphics chip. It translates the "
                    "list into the chip's own language, which takes "
                    "1 millisecond. That is the end of the CPU's share: "
                    "5 milliseconds in all. The click is 11.5 milliseconds "
                    "old, and up to this point Reflex has made no "
                    "difference at all to the count. The next step is where "
                    "it does."
                ),
                plain=(
                    "The graphics driver turns the draw calls into command "
                    "buffers for the GPU: 1 ms. The CPU's 5 ms share is "
                    "done. Click age 11.5 ms in both ledgers, which are "
                    "still identical. They separate at the next stage."
                ),
                standard=(
                    "The graphics driver translates the draw calls into "
                    "command buffers the GPU can execute, 1 ms here. That "
                    "completes the CPU's 5 ms share of the frame. The click "
                    "is 11.5 ms old, and the two ledgers are still "
                    "identical line for line: every stage so far is work, "
                    "and Reflex removes no work. What happens next depends "
                    "on one question, whether the GPU is ready for this "
                    "frame at this instant."
                ),
                technical=(
                    "Driver: 1 ms to build command buffers. CPU share "
                    "complete at 5 ms. Click age 11.5 ms; ledgers identical "
                    "to here."
                ),
                expert="Driver 1 ms; CPU done at 5 ms. 11.5 ms, ledgers equal.",
            ),
            active_regions=["driver", "latency-markers"],
        ),
        dict(
            phase="queue",
            stage="queue",
            label="The hand-off — no queue to wait in",
            description=L(
                novice=(
                    "The frame is ready for the graphics chip. With Reflex "
                    "on, the chip is ready too, at this very moment, "
                    "because the CPU's rest at the start of the frame was "
                    "timed for exactly this. The frame goes straight in. "
                    "Time spent waiting: zero. Now picture the same click "
                    "with Reflex off. The CPU did not rest; it started "
                    "early, so its frame is finished long before the chip "
                    "can take it. There is a waiting line between the two, "
                    "called the render queue, and it already holds one "
                    "frame. The new frame first waits 5 milliseconds for a "
                    "place in the line, then stands in the line for another "
                    "10 while the chip draws the frame in front. That is "
                    "15 milliseconds in which the click only gets older. "
                    "Reflex on: 11.5 milliseconds so far. Reflex off: 26.5."
                ),
                plain=(
                    "With Reflex on the GPU comes free exactly as the "
                    "driver finishes, so the frame starts rendering at "
                    "once: 0 ms in the render queue. With Reflex off the "
                    "CPU has run ahead. Its finished frame is blocked for "
                    "5 ms until the queue has room (CPU back pressure), "
                    "then waits 10 ms in the render queue behind the frame "
                    "the GPU is drawing. Click age: 11.5 ms with Reflex, "
                    "26.5 ms without."
                ),
                standard=(
                    "With Reflex on, the driver's work ends at the instant "
                    "the GPU finishes the previous frame, because the SDK's "
                    "sleep was sized to make that so. The frame begins "
                    "rendering immediately. Time in the render queue: 0 ms. "
                    "The counterfactual is the same frame loop with Reflex "
                    "off. There the CPU starts each frame as soon as it "
                    "can, and since it needs 5 ms where the GPU needs 10, "
                    "it runs ahead until the render queue is full. The "
                    "click's frame is finished but cannot be handed over "
                    "for 5 ms (NVIDIA's term is CPU back pressure), and "
                    "once in the queue it waits a full 10 ms GPU frame "
                    "behind the one already being drawn. That is 15 ms in "
                    "which nothing is computed and the input ages. The "
                    "5 ms of CPU idle time exists in both runs; Reflex "
                    "moved it in front of the input sample. The 10 ms of "
                    "queueing exists only without it. Click age: 11.5 ms "
                    "with Reflex, 26.5 ms without. NVIDIA describes this as "
                    "effectively eliminating the render queue, and is "
                    "precise that the queue is not disabled, only emptied; "
                    "its SDK guide says the stall that would have happened "
                    "in Present is moved to the sleep at the start of the "
                    "frame."
                ),
                technical=(
                    "Reflex: driver completion coincides with GPU free; "
                    "render queue wait 0 ms, back pressure 0 ms. "
                    "Counterfactual (queue depth 1): back pressure "
                    "g - c = 5 ms, queue wait g = 10 ms, 15 ms total. The "
                    "5 ms idle is relocated ahead of the sample; the 10 ms "
                    "queue is removed. Click age 11.5 vs 26.5 ms."
                ),
                expert=(
                    "Queue 0 ms, back pressure 0. Cf: 5 + 10 = 15 ms. "
                    "11.5 vs 26.5 ms."
                ),
            ),
            # The render queue is not lit: with Reflex on it never holds the
            # frame.
            active_regions=["frame-pacer", "driver", "gpu"],
        ),
        dict(
            phase="render",
            stage="render",
            label="GPU render — ten milliseconds Reflex cannot shorten",
            description=L(
                novice=(
                    "The graphics chip draws the picture. In this scene "
                    "that takes 10 milliseconds, and it is now the largest "
                    "single line in the count. Reflex does nothing about "
                    "it. Reflex removes waiting, not work, so the chip is "
                    "exactly as fast as before and the game still shows "
                    "100 frames a second, the same as with Reflex off. "
                    "Anyone who wants this line smaller needs a faster "
                    "graphics chip or lighter graphics settings. The click "
                    "is 21.5 milliseconds old with Reflex, and 36.5 "
                    "without."
                ),
                plain=(
                    "The GPU renders the frame: 10 ms, the biggest line "
                    "left in the ledger. Reflex removes waiting, not work, "
                    "so this is unchanged and the frame rate is 100 per "
                    "second in both runs. Click age: 21.5 ms with Reflex, "
                    "36.5 ms without."
                ),
                standard=(
                    "The GPU executes the frame's commands: 10 ms. This is "
                    "now the largest line in the ledger and it is the "
                    "honest limit of the idea. Reflex removes time spent "
                    "waiting between the CPU and the GPU; it does not make "
                    "either of them faster. The GPU was the bottleneck "
                    "before and it still is, so the game produces 100 "
                    "frames per second with Reflex on, exactly as with it "
                    "off. A smaller number here comes from a faster GPU, a "
                    "lower resolution or lighter settings (the "
                    "NvidiaDLSS twin covers rendering fewer pixels). Click age: "
                    "21.5 ms with Reflex, 36.5 ms without; the gap is still "
                    "the 15 ms from the hand-off."
                ),
                technical=(
                    "GPU render 10 ms, unchanged: the largest remaining "
                    "ledger line. Frame rate 100 fps in both runs. Click "
                    "age 21.5 vs 36.5 ms; delta still 15 ms."
                ),
                expert="GPU 10 ms, unchanged; 100 fps both. 21.5 vs 36.5 ms.",
            ),
            active_regions=["gpu", "latency-markers"],
        ),
        dict(
            phase="scanout",
            stage="scanout",
            label="Scanout — the frame goes down the cable",
            description=L(
                novice=(
                    "The finished picture is sent to the monitor. A monitor "
                    "is not painted all at once. The picture is sent line "
                    "by line from the top, and the place the player is "
                    "aiming at is in the middle of the screen. This monitor "
                    "can start a new picture whenever one is ready, a "
                    "feature called variable refresh rate, so there is no "
                    "wait for it to begin, and reaching the middle takes "
                    "about 2 milliseconds. The click is 23.5 milliseconds "
                    "old with Reflex, and 38.5 without."
                ),
                plain=(
                    "The frame is scanned out to the monitor line by line. "
                    "On a 240 Hz variable-refresh display the scan starts "
                    "when the frame is ready, and reaching mid-screen takes "
                    "about 2 ms. Click age: 23.5 ms with Reflex, 38.5 ms "
                    "without. Reflex does not act here."
                ),
                standard=(
                    "The GPU's display output scans the finished frame out "
                    "to the monitor, top line first. The monitor in this "
                    "trace is a 240 Hz variable-refresh panel (the "
                    "NvidiaGSync twin's subject), so the scan begins when the frame is "
                    "ready and does not wait for a fixed tick. The "
                    "crosshair is at mid-screen, about half of a 4.17 ms "
                    "refresh away, rounded here to 2 ms. NVIDIA counts this "
                    "under display latency, and Reflex Low Latency leaves "
                    "it alone. Click age: 23.5 ms with Reflex, 38.5 ms "
                    "without."
                ),
                technical=(
                    "Scanout to mid-screen on a 240 Hz VRR panel: ~2 ms "
                    "(half a 4.17 ms refresh, rounded), no wait for a "
                    "fixed vblank. Click age 23.5 vs 38.5 ms."
                ),
                expert="Scanout to mid-screen 2 ms (240 Hz VRR). 23.5 vs 38.5 ms.",
            ),
            active_regions=["scanout", "panel"],
        ),
        dict(
            phase="photons",
            stage="photons",
            label="Photons — the ledger closes at 25 ms",
            description=L(
                novice=(
                    "The monitor handles the new picture and its pixels "
                    "change colour, which takes about 1.5 milliseconds "
                    "here. The muzzle flash is on the screen. Add the "
                    "lines up: 1.5 for the mouse, 5 waiting to be noticed, "
                    "2 for the game logic, 2 to list the drawing, 1 for the "
                    "driver, 0 in the waiting line, 10 for the graphics "
                    "chip, 2 down the cable and 1.5 in the monitor. That is "
                    "25 milliseconds from finger to light. With Reflex off "
                    "the same sum has 15 where the zero is, and comes to "
                    "40. The game ran at 100 frames a second both times. "
                    "The picture did not come more often; each picture was "
                    "simply fresher when it arrived."
                ),
                plain=(
                    "The monitor processes the frame and the pixels "
                    "change: 1.5 ms. The ledger closes: 1.5 + 5 + 2 + 2 + 1 "
                    "+ 0 + 10 + 2 + 1.5 = 25 ms from click to photons with "
                    "Reflex on. With Reflex off the queue line is 15 and "
                    "the total is 40 ms. The saving is 15 ms, the frame "
                    "rate is 100 per second in both runs, and every figure "
                    "is illustrative."
                ),
                standard=(
                    "The monitor's processing and the pixels' response take "
                    "1.5 ms, and light leaves the panel. The ledger closes "
                    "with no remainder: 1.5 peripheral + 5 waiting for the "
                    "sample + 2 simulation + 2 render submission + 1 driver "
                    "+ 0 in the render queue + 10 GPU render + 2 scanout + "
                    "1.5 display = 25 ms of end-to-end system latency. The "
                    "same click with Reflex off sums to 40 ms, and the "
                    "whole difference is the 15 ms hand-off line: 5 ms of "
                    "back pressure and 10 ms of queue. The frame rate is "
                    "100 per second in both runs. These figures are "
                    "illustrative; NVIDIA's own are an average 50% "
                    "reduction in PC latency across top competitive games, "
                    "and it states that Reflex Low Latency is most "
                    "effective when the PC is GPU bottlenecked. The table "
                    "beside the map runs the same model CPU-bound, where "
                    "the saving is zero. One simplification to keep in "
                    "mind: NVIDIA notes that real pipeline stages overlap, "
                    "so measured stage times do not add up this cleanly."
                ),
                technical=(
                    "Display 1.5 ms. Ledger: 1.5 + 5 + 2 + 2 + 1 + 0 + 10 + "
                    "2 + 1.5 = 25.0 ms. Counterfactual: 40.0 ms (queue line "
                    "15 = 5 back pressure + 10 queue). Saved 15 ms; 100 fps "
                    "both. Illustrative; CPU-bound rows save 0."
                ),
                expert="Closes at 25.0 ms; cf 40.0 ms; saved 15 ms; fps equal.",
            ),
            active_regions=_PATH,
        ),
        dict(
            phase="warp",
            stage=None,
            label="Reflex 2 Frame Warp — announced, not released",
            description=L(
                novice=(
                    "One more idea, which you could not yet use when this "
                    "twin was written. NVIDIA announced Reflex 2 with a "
                    "feature called Frame Warp in January 2025. The idea: "
                    "when the graphics chip has finished a picture, look at "
                    "the mouse one more time, and if the player has turned "
                    "since the picture was planned, shift the picture "
                    "sideways to match before sending it to the screen, "
                    "filling the small gaps that the shift leaves at the "
                    "edges. A turn of the mouse would then show up without "
                    "waiting for a whole new picture. In this twin's sum "
                    "that would make a camera movement about 6 milliseconds "
                    "old on screen, a figure this twin worked out from a "
                    "made-up cost for the shift. It would not help the "
                    "click itself: a shot being fired is something the game "
                    "has to work out, and it still takes the 25 "
                    "milliseconds. In the latest reports found, from July "
                    "2026, no game had Frame Warp, and NVIDIA's own page "
                    "still said coming soon on November 27, 2026."
                ),
                plain=(
                    "An epilogue, not part of the ledger. Reflex 2's Frame "
                    "Warp, announced by NVIDIA in January 2025, re-reads "
                    "the mouse after the GPU has rendered and shifts the "
                    "frame to the newer camera position just before "
                    "scanout, filling the holes the shift leaves. In this "
                    "twin's model a camera movement would then be about "
                    "6 ms old on screen (the twin's arithmetic on a "
                    "stand-in 1 ms warp cost). The click itself still "
                    "takes 25 ms, because a shot is game state, not camera "
                    "position. As of the latest reporting found (July "
                    "2026), Frame Warp was in no shipping game, and "
                    "NVIDIA's page still read coming soon on November 27, "
                    "2026."
                ),
                standard=(
                    "An epilogue outside the ledger. NVIDIA announced "
                    "Reflex 2 with Frame Warp in January 2025: while the "
                    "GPU renders, the CPU computes the camera position from "
                    "the latest mouse input, and the finished frame is "
                    "warped to that newer position as late as possible "
                    "before display; the holes the shift opens are filled "
                    "by what NVIDIA calls predictive rendering, using "
                    "colour and depth from prior frames. NVIDIA's claims "
                    "are up to 75% lower latency, its example being THE "
                    "FINALS at 4K on an RTX 5070 going from 56 ms to 27 ms "
                    "with Reflex and 14 ms with Frame Warp. In this twin's "
                    "model the age of a camera movement would fall to "
                    "6 ms: mouse 1.5 + a stand-in 1 ms warp + scanout 2 + "
                    "display 1.5. That is the twin's arithmetic, not a "
                    "measurement. It is also the twin's reading that the "
                    "click in this trace is not helped: a warp moves the "
                    "camera, and a shot is game state that must be "
                    "simulated and rendered, so its ledger stays at 25 ms. "
                    "NVIDIA's announcement is consistent with that reading "
                    "without stating it: it describes the gain as reduced "
                    "latency for actions that shift the in-game camera. "
                    "Availability: announced for THE FINALS and VALORANT "
                    "on GeForce RTX 50 Series first; in the latest "
                    "reporting found, from July 2026, no game shipped it "
                    "and no driver exposed it, and on November 27, 2026 "
                    "NVIDIA's Reflex page still read coming soon."
                ),
                technical=(
                    "Epilogue, outside the ledger. Reflex 2 Frame Warp "
                    "(announced January 2025): late reprojection to the "
                    "newest camera pose plus inpainting. Modelled aim age "
                    "1.5 + 1.0 + 2.0 + 1.5 = 6.0 ms (stand-in warp cost; "
                    "the twin's arithmetic). Click ledger unchanged at "
                    "25 ms: game state is not warped. NVIDIA's claim: up "
                    "to 75%. Not released: still coming soon on NVIDIA's "
                    "pages, November 27, 2026."
                ),
                expert=(
                    "Frame Warp: announced, unreleased (November 2026). "
                    "Modelled aim age 6.0 ms; click still 25 ms."
                ),
            ),
            active_regions=["mouse", "gpu", "frame-warp", "scanout", "panel"],
        ),
    ]


def simulate() -> list[ClickState]:
    """The click's journey as pure data, with both ledgers run over it."""
    on = ledger("reflex")
    off = ledger("off")
    fps = 1000.0 / on["_period"]
    cf_fps = 1000.0 / off["_period"]
    states: list[ClickState] = []
    age = cf_age = 0.0
    queue = cf_queue = 0.0
    pressure = cf_pressure = 0.0
    for i, s in enumerate(_steps()):
        stage = s["stage"]
        stage_ms = on[stage] if stage else 0.0
        cf_stage_ms = off[stage] if stage else 0.0
        age += stage_ms
        cf_age += cf_stage_ms
        if stage == "queue":
            queue += on["_queue"]
            cf_queue += off["_queue"]
            pressure += on["_back_pressure"]
            cf_pressure += off["_back_pressure"]
        warp = s["phase"] == "warp"
        states.append(
            ClickState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                stage_ms=stage_ms,
                cf_stage_ms=cf_stage_ms,
                click_age_ms=age,
                cf_click_age_ms=cf_age,
                ms_waiting_in_render_queue=queue,
                cf_ms_waiting_in_render_queue=cf_queue,
                ms_blocked_by_back_pressure=pressure,
                cf_ms_blocked_by_back_pressure=cf_pressure,
                pacer_sleep_ms=on["_sleep"],
                frames_per_second=fps,
                cf_frames_per_second=cf_fps,
                frame_warp_shipping=FRAME_WARP_SHIPPING,
                aim_age_ms_with_frame_warp=aim_age_with_frame_warp() if warp else None,
                # Dwell follows the milliseconds the stage really takes.
                cycle_cost=2 if warp else max(1, round(stage_ms)),
            )
        )
    return states
