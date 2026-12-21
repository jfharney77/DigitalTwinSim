"""Pure click-to-photon engine for the NVIDIA Reflex twin.

``simulate()`` returns the deterministic trace of one mouse click's journey
to the screen in a GPU-bound game with Reflex Low Latency on, as a
timeline of stages that may overlap, beside the same click with Reflex off. Same purity rule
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

``ledger()`` turns one mode into the click's stages, each with a duration
and with a start and an end on one clock (milliseconds since the click). The
click's latency is an interval on that clock, the last stage's end less the
first stage's start (``end_to_end``). It is not the sum of the stage times:
NVIDIA says the stages between simulation and the end of GPU render overlap
("simply adding them together won't produce a correct latency sum"), and the
trace models three such overlaps, so ``stage_sum`` overshoots ``end_to_end``
by ``overlap_total``. Until December 5, 2026 this engine added the stage
times and reported 25 ms; see ``trace_decision.json``. All figures are
illustrative and are multiples of 0.5 ms on the default machine, which
binary floating point holds exactly, so they are asserted with no tolerance.

The one idea is ``ms_waiting_in_render_queue``: 0 on every step, with
``cf_ms_waiting_in_render_queue`` showing what the same model gives without
Reflex. The honest limits are modelled too: the frame rate is the same in
every mode, and when the CPU is the slower side there is no queue to remove.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import ClickState, ModeRow, StageSpan

# --- the illustrative machine --------------------------------------------
# A GPU-bound shooter: the CPU side spans 4 ms per frame (stages of 2, 2 and
# 1 ms that overlap), the GPU 10 ms.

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
#: The sum of the CPU's three stage times. Not its clock span: see
#: ``cpu_span``.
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

#: How far two neighbouring stages run at the same time, ms. NVIDIA's 2020
#: launch post ("Expert Mode") says "the majority of the overlap happens in
#: the core of PC Latency between simulation and the GPU render being
#: complete", because a frame is sent on in pieces: "This allows each of the
#: stages to start working before the prior stage has finished". Its SDK
#: integration guide says the end of simulation "may overlap in time with the
#: render submission region". NVIDIA names which stages overlap and publishes
#: no amounts. The three amounts below are the twin's, illustrative.
SIM_SUBMIT_OVERLAP_MS = 0.5
SUBMIT_DRIVER_OVERLAP_MS = 0.5
#: The GPU may begin on a frame's first packets this long before the driver
#: has finished the last, if it is free then.
DRIVER_GPU_LEAD_MS = 0.5
CPU_OVERLAP_MS = SIM_SUBMIT_OVERLAP_MS + SUBMIT_DRIVER_OVERLAP_MS

#: Frames allowed to wait in the render queue, by mode. One queued frame with
#: everything off is the twin's choice; real queue depths vary by game and
#: driver (the example in NVIDIA's 2020 launch post runs two frames ahead).
#: Depth 0 for the driver's Ultra setting follows NVIDIA's SDK integration
#: guide: Present-block based, queueing minimized, backpressure kept.
QUEUE_DEPTH = {"off": 1, "driver-ultra": 0}

MODES = ("off", "driver-ultra", "reflex")

#: The click's stages, in the order they start and finish.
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
    lead: float           # the GPU's head start on the driver's last packets


def cpu_span(sim: float, submit: float, driver: float) -> float:
    """Clock time from the input sample to the driver's last packet: the
    three CPU stages less the time they run side by side."""
    return sim + submit + driver - CPU_OVERLAP_MS


class FrameLoop(NamedTuple):
    """Every frame the loop ran, in ms from the first input sample."""

    start: list[float]      # the CPU samples input
    readys: list[float]     # the driver finishes the frame
    handoff: list[float]    # the frame leaves the CPU side
    gpu_start: list[float]  # the GPU begins it
    sleeps: list[float]     # CPU held back before this frame's sample


def frame_loop(
    mode: str,
    cpu_times: list[float],
    gpu_times: list[float],
    lead_ms: float,
    cpu_plan_ms: float,
    gpu_plan_ms: float,
    margin_ms: float = 0.0,
) -> FrameLoop:
    """The frame loop, one entry of ``cpu_times`` and ``gpu_times`` per frame.

    ``cpu_plan_ms`` and ``gpu_plan_ms`` are what Reflex's sleep expects each
    side to take, and ``margin_ms`` is how much earlier than that exact sleep
    the CPU starts. With constant times that equal the plan and no margin this
    is the loop behind the trace; ``jitter.py`` runs it with sampled times.
    """
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    start = [0.0]
    readys: list[float] = []
    handoff: list[float] = []
    gpu_start: list[float] = []
    sleeps = [0.0]
    for i, cpu_ms in enumerate(cpu_times):
        ready = start[i] + cpu_ms
        first = ready - lead_ms
        gpu_free = gpu_start[i - 1] + gpu_times[i - 1] if i else 0.0
        if mode == "reflex":
            # The sleep already put the first packets where the GPU comes
            # free; nothing blocks the hand-off.
            h = ready
            g = max(first, gpu_free)
        else:
            depth = QUEUE_DEPTH[mode]
            if depth == 0:
                # No queue: the frame is handed over only when the GPU can
                # take it.
                h = max(ready, gpu_free)
                g = max(first, gpu_free)
            else:
                # A slot frees when the GPU starts the frame ``depth`` back.
                slot = gpu_start[i - depth] if i - depth >= 0 else 0.0
                h = max(ready, slot)
                # A frame that was blocked reaches the GPU from the queue;
                # one that was not may be started on its first packets.
                g = max(first if h == ready else h, gpu_free)
        readys.append(ready)
        handoff.append(h)
        gpu_start.append(g)
        # When may the CPU sample input for the next frame?
        nxt = h
        sleep = 0.0
        if mode == "reflex":
            # Just in time: late enough that the next frame's first packets
            # arrive as the GPU is expected to come free, never earlier than
            # the CPU itself is free.
            nxt = max(h, g + gpu_plan_ms - (cpu_plan_ms - lead_ms) - margin_ms)
            sleep = nxt - h
        start.append(nxt)
        sleeps.append(sleep)
    return FrameLoop(start, readys, handoff, gpu_start, sleeps)


def frame_timing(
    mode: str,
    cpu_ms: float,
    gpu_ms: float,
    lead_ms: float = DRIVER_GPU_LEAD_MS,
    frames: int = 64,
) -> FrameTiming:
    """Run the frame loop until it settles and report the last frame.

    ``cpu_ms`` is the CPU side's clock span (``cpu_span``), not the sum of
    its stages. ``start[i]`` is when the CPU samples input for frame i,
    ``ready[i]`` when the driver finishes it, ``handoff[i]`` when the frame
    leaves the CPU side, ``gpu_start[i]`` when the GPU begins it. The frame's
    first packets exist ``lead_ms`` before ``ready``, and a free GPU starts
    on them then. Back pressure is the wait before the hand-off; queue is
    the wait after it.
    """
    loop = frame_loop(
        mode, [cpu_ms] * frames, [gpu_ms] * frames, lead_ms, cpu_ms, gpu_ms
    )
    i = frames - 1
    return FrameTiming(
        period=loop.gpu_start[i] - loop.gpu_start[i - 1],
        back_pressure=loop.handoff[i] - loop.readys[i],
        queue=max(0.0, loop.gpu_start[i] - loop.handoff[i]),
        sleep=loop.sleeps[i],
        lead=max(0.0, loop.readys[i] - loop.gpu_start[i]),
    )


def ledger(
    mode: str,
    sim: float = SIM_MS,
    submit: float = SUBMIT_MS,
    driver: float = DRIVER_MS,
    gpu: float = GPU_MS,
    consumer: float | None = None,
    scanout_ms: float = SCANOUT_MS,
    peripheral_ms: float = PERIPHERAL_MS,
) -> dict:
    """The click's stages for one mode: each stage's duration under its own
    name, and each stage's start and end on one clock (ms since the click)
    under ``_spans``. The ``queue`` stage is back pressure plus queue wait;
    both are also returned on their own.

    The durations do not add up to the click's latency, because three pairs
    of neighbours overlap. ``end_to_end`` reads the clock; ``stage_sum`` is
    the naive sum.

    ``consumer`` is how long whatever takes frames is busy with each one, when
    that is longer than the GPU's own ``gpu`` ms: a display's refresh period or
    a frame cap's (``ceiling.py``). The render stage still lasts ``gpu``.

    ``scanout_ms`` and ``peripheral_ms`` replace the two constants for a
    what-if (``ledger_study.py``): a monitor's own time to mid-screen
    (DCI-339) and a mouse's own report wait (DCI-347). Left alone, the row is
    the trace's."""
    taken_every = gpu if consumer is None else max(gpu, consumer)
    t = frame_timing(mode, cpu_span(sim, submit, driver), taken_every)
    row: dict = {
        "peripheral": peripheral_ms,
        # An average click lands half-way between two input samples, and the
        # game samples once per frame in every mode.
        "sample": t.period / 2,
        "simulate": sim,
        "submit": submit,
        "driver": driver,
        "queue": t.back_pressure + t.queue,
        "render": gpu,
        "scanout": scanout_ms,
        "photons": DISPLAY_MS,
        # Not stages: carried for the counters.
        "_back_pressure": t.back_pressure,
        "_queue": t.queue,
        "_sleep": t.sleep,
        "_period": t.period,
        "_lead": t.lead,
    }
    spans: dict[str, tuple[float, float]] = {}
    spans["peripheral"] = (0.0, row["peripheral"])
    spans["sample"] = (spans["peripheral"][1], spans["peripheral"][1] + row["sample"])
    spans["simulate"] = (spans["sample"][1], spans["sample"][1] + sim)
    s0 = spans["simulate"][1] - SIM_SUBMIT_OVERLAP_MS
    spans["submit"] = (s0, s0 + submit)
    d0 = spans["submit"][1] - SUBMIT_DRIVER_OVERLAP_MS
    spans["driver"] = (d0, d0 + driver)
    ready = spans["driver"][1]
    # The GPU starts after any wait, or ``lead`` early when nothing waited.
    g0 = ready + row["queue"] - t.lead
    # A wait runs from the driver's end to the GPU's start. With no wait the
    # stage is a point at the moment the GPU takes the frame.
    spans["queue"] = (min(ready, g0), g0)
    spans["render"] = (g0, g0 + gpu)
    spans["scanout"] = (spans["render"][1], spans["render"][1] + scanout_ms)
    spans["photons"] = (spans["scanout"][1], spans["scanout"][1] + DISPLAY_MS)
    row["_spans"] = spans
    return row


def end_to_end(row: dict) -> float:
    """Click to photons: the last stage's end less the first stage's start,
    read off one clock. Not a sum of stage times."""
    spans = row["_spans"]
    return spans[STAGES[-1]][1] - spans[STAGES[0]][0]


def stage_sum(row: dict) -> float:
    """What adding the stage times would give. NVIDIA: "simply adding them
    together won't produce a correct latency sum"."""
    return sum(row[stage] for stage in STAGES)


def overlap_total(row: dict) -> float:
    """Time counted twice by the naive sum: how far it overshoots the clock."""
    return stage_sum(row) - end_to_end(row)


def overlap_with_previous(row: dict, stage: str) -> float:
    """How long ``stage`` runs alongside the stage before it."""
    i = STAGES.index(stage)
    if i == 0 or row[stage] == 0:
        return 0.0
    prev = STAGES[i - 1]
    if row[prev] == 0:
        prev = STAGES[i - 2]
    spans = row["_spans"]
    return max(0.0, spans[prev][1] - spans[stage][0])


def aim_age_with_frame_warp(
    scanout_ms: float = SCANOUT_MS, peripheral_ms: float = PERIPHERAL_MS
) -> float:
    """The modelled age of a camera movement if a late warp re-reads the
    mouse just before scanout: the mouse, the warp pass, scanout and the
    monitor. The twin's arithmetic on a stand-in warp cost, not a
    measurement and not NVIDIA's figure."""
    return peripheral_ms + WARP_MS + scanout_ms + DISPLAY_MS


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
     "Nothing to remove: the same timeline as Reflex off. NVIDIA: most effective when GPU bottlenecked."),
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
                cpu_ms=cpu_span(work["sim"], work["submit"], work["driver"]),
                cpu_stage_sum_ms=work["sim"] + work["submit"] + work["driver"],
                gpu_ms=work["gpu"],
                frame_period_ms=row["_period"],
                frames_per_second=1000.0 / row["_period"],
                back_pressure_ms=row["_back_pressure"],
                queue_ms=row["_queue"],
                pacer_sleep_ms=row["_sleep"],
                end_to_end_ms=total,
                stage_sum_ms=stage_sum(row),
                overlap_ms=overlap_total(row),
                saved_ms=baseline[bottleneck] - total,
                basis=basis,
                spans_ms=[
                    StageSpan(
                        stage=stage,
                        start_ms=row["_spans"][stage][0],
                        end_ms=row["_spans"][stage][1],
                        overlap_ms=overlap_with_previous(row, stage),
                    )
                    for stage in STAGES
                ],
            )
        )
    return rows


_PATH = [
    "mouse", "input-buffer", "sim", "submit", "driver", "gpu", "scanout",
    "panel",
]


def _steps() -> list[dict]:
    """The click's journey as a list of stages, before the timelines are run.
    ``stage`` names the stage each step plays; ``None`` plays none."""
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
                    "part. The CPU has three jobs that take 2, 2 and 1 "
                    "thousandths of a second (milliseconds). Each job starts "
                    "half a millisecond before the one in front has finished, "
                    "so the three together take 4 milliseconds on the clock, "
                    "not 5. The GPU needs 10. A game like that is called "
                    "GPU-bound, and it shows 100 pictures, or frames, every "
                    "second. NVIDIA Reflex is switched on. Its job is to stop "
                    "the CPU from getting ahead of the GPU, so it makes the "
                    "CPU rest for 6 milliseconds at the start of every frame. "
                    "Nobody has clicked yet. All the times in this twin are "
                    "made up to be plausible. That the jobs overlap is "
                    "NVIDIA's statement; by how much is the twin's guess."
                ),
                plain=(
                    "A shooter is running GPU-bound: the CPU side takes 4 ms "
                    "per frame on the clock (stages of 2, 2 and 1 ms that "
                    "overlap by half a millisecond each) and the GPU needs "
                    "10 ms, so the game runs at 100 frames per second. Reflex "
                    "Low Latency is on. Each frame, it holds the CPU back for "
                    "6 ms before the game reads its input, so the CPU's work "
                    "reaches the GPU as the GPU comes free. No click yet. "
                    "Figures are illustrative."
                ),
                standard=(
                    "A shooter is running with the GPU as the bottleneck. The "
                    "CPU's share of a frame is three stages, simulation 2 ms, "
                    "render submission 2 ms and driver 1 ms. NVIDIA says "
                    "these stages overlap, because a frame is passed on in "
                    "pieces and each stage starts before the one before it "
                    "has finished. Here each starts 0.5 ms early, so the CPU "
                    "side spans 4 ms on the clock although its stage times "
                    "add to 5. The GPU takes 10 ms, so frames leave at 100 "
                    "per second. Reflex Low Latency is on. The game calls the "
                    "Reflex SDK once per frame before it samples input, and "
                    "the SDK sleeps the thread for 6 ms, the difference "
                    "between the two sides, so that the CPU's work reaches "
                    "the GPU just as the GPU finishes the frame before. With "
                    "Reflex off, the same machine runs at the same 100 frames "
                    "per second; what differs is where the spare 6 ms and one "
                    "whole queued frame sit. No click yet: both clocks read "
                    "zero. Every stage time and every overlap amount is "
                    "illustrative. From here on the click's age is read off "
                    "one clock, not added up from stage times."
                ),
                technical=(
                    "GPU-bound steady state: CPU stages 2 sim + 2 submit + "
                    "1 driver, overlapping 0.5 ms pairwise, 4 ms span; GPU "
                    "10 ms; 100 fps in both runs. Reflex on: SDK sleep 6 ms "
                    "per frame ahead of the input sample. Both clocks at 0. "
                    "Stage times and overlap amounts illustrative; that the "
                    "stages overlap is NVIDIA's."
                ),
                expert=(
                    "GPU-bound: CPU span 4 ms (stages sum 5), GPU 10 ms, "
                    "100 fps. Reflex sleep 6 ms pre-sample. Clocks 0."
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
                    "receives it. Reflex does not act here: both runs "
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
                    "so it cannot touch this stage; the run with Reflex "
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
                    "With Reflex on, this is where the SDK's 6 ms sleep "
                    "happens: before the sample. Click age: 6.5 ms in both "
                    "runs."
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
                    "is getting older. Click age: 6.5 ms in both runs; the "
                    "two part company four stages from here."
                ),
                technical=(
                    "Input sampled once per frame; frame period 10 ms in "
                    "both runs, so mean wait 5 ms. Reflex places its 6 ms "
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
                    "8.5 ms in both runs. Reflex does not speed up the "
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
                    "8.5 ms in both runs."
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
                    "It does not wait for the game logic to finish "
                    "completely. It starts half a millisecond early, on the "
                    "parts of the world that are already settled. So the "
                    "two jobs took 2 and 2 milliseconds, but only 3.5 "
                    "milliseconds went by. The click is 10 milliseconds "
                    "old, not 10.5, with Reflex on or off. This is why you "
                    "cannot find the click's age by adding the job times "
                    "together."
                ),
                plain=(
                    "The render thread turns the simulated world into draw "
                    "calls for the frame: 2 ms of render submission. It "
                    "starts 0.5 ms before simulation ends, so the click is "
                    "10 ms old when it finishes, not 10.5. Adding the stage "
                    "times so far gives 10.5 ms, which is already half a "
                    "millisecond too many. Same in both runs."
                ),
                standard=(
                    "The render thread walks the scene and issues the "
                    "frame's draw calls through the graphics API (Direct3D "
                    "or Vulkan). NVIDIA's name for this stage is render "
                    "submission, and it takes 2 ms here. It is the first "
                    "place the stages overlap: NVIDIA's SDK guide says the "
                    "end of simulation may overlap in time with the render "
                    "submission region. In this trace submission starts at "
                    "8.0 ms on the click's clock, half a millisecond before "
                    "simulation ends at 8.5, and finishes at 10.0. The "
                    "stage times so far add to 10.5 ms; the click is 10.0 "
                    "ms old. The half millisecond is the twin's "
                    "illustrative figure, and it is the same with Reflex "
                    "on or off."
                ),
                technical=(
                    "Render submission: 2 ms, spanning 8.0 to 10.0 ms, "
                    "overlapping simulation by 0.5 ms (illustrative; the "
                    "overlap itself is in NVIDIA's SDK guide). Click age "
                    "10.0 ms both runs; stage sum 10.5 ms."
                ),
                expert="Submit 2 ms over 8.0-10.0, 0.5 ms overlap. Age 10.0; sum 10.5.",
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
                    "1 millisecond. It also starts half a millisecond "
                    "early, on the first part of the list, while the rest "
                    "is still being written. That is the end of the CPU's "
                    "share: three jobs of 2, 2 and 1 milliseconds, done in "
                    "4 milliseconds of clock time. The click is 10.5 "
                    "milliseconds old, and up to this point Reflex has made "
                    "no difference at all. The next step is where it does."
                ),
                plain=(
                    "The graphics driver turns the draw calls into command "
                    "buffers for the GPU: 1 ms, starting 0.5 ms before "
                    "submission ends. The CPU's share is done, 4 ms after "
                    "the sample. Click age 10.5 ms in both runs, which are "
                    "still identical. They separate at the next stage."
                ),
                standard=(
                    "The graphics driver translates the draw calls into "
                    "command buffers the GPU can execute, 1 ms here. NVIDIA "
                    "describes draw calls being grouped into packets of "
                    "work that the driver sends on as they are ready, so "
                    "the driver is at work before submission has finished: "
                    "from 9.5 to 10.5 ms on the click's clock in this "
                    "trace. That completes the CPU's share of the frame, "
                    "4 ms after the sample although the three stage times "
                    "add to 5. The click is 10.5 ms old; the stage times "
                    "add to 11.5. The two runs are still identical: every "
                    "stage so far is work, and Reflex removes no work. What "
                    "happens next depends on one question, whether the GPU "
                    "is free for this frame."
                ),
                technical=(
                    "Driver: 1 ms over 9.5 to 10.5 ms, overlapping "
                    "submission by 0.5 ms. CPU side complete 4 ms after the "
                    "sample (stage sum 5). Click age 10.5 ms; stage sum "
                    "11.5 ms; runs identical to here."
                ),
                expert="Driver 1 ms over 9.5-10.5; CPU span 4 ms. Age 10.5, sum 11.5, runs equal.",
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
                    "on, the chip is ready too, because the CPU's rest at "
                    "the start of the frame was timed for exactly this. In "
                    "fact the chip came free half a millisecond ago and has "
                    "already begun on the first part of the frame while the "
                    "driver finished the rest. Time spent waiting: zero. "
                    "Now picture the same click with Reflex off. The CPU "
                    "did not rest; it started early, so its frame is "
                    "finished long before the chip can take it. There is a "
                    "waiting line between the two, called the render queue, "
                    "and it already holds one frame. The new frame first "
                    "waits 6 milliseconds for a place in the line, then "
                    "stands in the line for another 10 while the chip draws "
                    "the frame in front. That is 16 milliseconds in which "
                    "the click only gets older. Reflex on: 10.5 "
                    "milliseconds so far. Reflex off: 26.5."
                ),
                plain=(
                    "With Reflex on the GPU comes free just as the frame's "
                    "first packets arrive, half a millisecond before the "
                    "driver finishes, so rendering has already begun: 0 ms "
                    "in the render queue. With Reflex off the CPU has run "
                    "ahead. Its finished frame is blocked for 6 ms until "
                    "the queue has room (CPU back pressure), then waits "
                    "10 ms in the render queue behind the frame the GPU is "
                    "drawing. Click age: 10.5 ms with Reflex, 26.5 ms "
                    "without."
                ),
                standard=(
                    "With Reflex on, the frame's first packets reach the "
                    "GPU at the instant it finishes the previous frame, "
                    "because the SDK's sleep was sized to make that so. The "
                    "GPU starts on them at 10.0 ms on the click's clock, "
                    "half a millisecond before the driver hands over the "
                    "last of the frame at 10.5. Time in the render queue: "
                    "0 ms. The counterfactual is the same frame loop with "
                    "Reflex off. There the CPU starts each frame as soon as "
                    "it can, and since it needs 4 ms where the GPU needs "
                    "10, it runs ahead until the render queue is full. The "
                    "click's frame is finished but cannot be handed over "
                    "for 6 ms (NVIDIA's term is CPU back pressure), and "
                    "once in the queue it waits a full 10 ms GPU frame "
                    "behind the one already being drawn. That is 16 ms in "
                    "which nothing is computed and the input ages. The "
                    "6 ms of CPU idle time exists in both runs; Reflex "
                    "moved it in front of the input sample. The 10 ms of "
                    "queueing exists only without it. Click age: 10.5 ms "
                    "with Reflex, 26.5 ms without. NVIDIA describes this as "
                    "effectively eliminating the render queue, and is "
                    "precise that the queue is not disabled, only emptied; "
                    "its SDK guide says the stall that would have happened "
                    "in Present is moved to the sleep at the start of the "
                    "frame."
                ),
                technical=(
                    "Reflex: first packets coincide with GPU free at "
                    "10.0 ms, 0.5 ms ahead of driver completion; render "
                    "queue wait 0 ms, back pressure 0 ms. Counterfactual "
                    "(queue depth 1): back pressure g - c = 6 ms, queue "
                    "wait g = 10 ms, 16 ms total, GPU start at 26.5 ms. "
                    "The 6 ms idle is relocated ahead of the sample; the "
                    "10 ms queue is removed. Click age 10.5 vs 26.5 ms."
                ),
                expert=(
                    "Queue 0 ms, back pressure 0. Cf: 6 + 10 = 16 ms. "
                    "10.5 vs 26.5 ms."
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
                    "that takes 10 milliseconds, and it is the largest "
                    "single stage. Reflex does nothing about it. Reflex "
                    "removes waiting, not work, so the chip is exactly as "
                    "fast as before and the game still shows 100 frames a "
                    "second, the same as with Reflex off. Anyone who wants "
                    "this stage shorter needs a faster graphics chip or "
                    "lighter graphics settings. With Reflex the chip began "
                    "at 10 milliseconds and finishes at 20, so the click is "
                    "20 milliseconds old. Without Reflex it could not begin "
                    "until 26.5, and the click is 36.5 milliseconds old."
                ),
                plain=(
                    "The GPU renders the frame: 10 ms, the biggest stage. "
                    "Reflex removes waiting, not work, so this is unchanged "
                    "and the frame rate is 100 per second in both runs. "
                    "With Reflex the GPU works from 10 to 20 ms on the "
                    "click's clock; without, from 26.5 to 36.5. Click age: "
                    "20 ms with Reflex, 36.5 ms without."
                ),
                standard=(
                    "The GPU executes the frame's commands: 10 ms. This is "
                    "the largest stage and it is the honest limit of the "
                    "idea. Reflex removes time spent waiting between the "
                    "CPU and the GPU; it does not make either of them "
                    "faster. The GPU was the bottleneck before and it still "
                    "is, so the game produces 100 frames per second with "
                    "Reflex on, exactly as with it off. A smaller number "
                    "here comes from a faster GPU, a lower resolution or "
                    "lighter settings (the NvidiaDLSS twin covers rendering "
                    "fewer pixels). With Reflex the GPU works from 10.0 to "
                    "20.0 ms on the click's clock, its first half "
                    "millisecond alongside the driver. Without Reflex it "
                    "works from 26.5 to 36.5 ms. Click age: 20 ms with "
                    "Reflex, 36.5 ms without. The gap is 16.5 ms: the 16 ms "
                    "of waiting, and the half millisecond's head start a "
                    "free GPU gets on a frame that is still arriving."
                ),
                technical=(
                    "GPU render 10 ms, unchanged: the largest stage. Spans "
                    "10.0 to 20.0 ms with Reflex (0.5 ms alongside the "
                    "driver), 26.5 to 36.5 ms without. Frame rate 100 fps "
                    "in both runs. Click age 20.0 vs 36.5 ms; delta "
                    "16.5 ms."
                ),
                expert="GPU 10 ms, unchanged; 100 fps both. 20.0 vs 36.5 ms.",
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
                    "about 2 milliseconds. The click is 22 milliseconds "
                    "old with Reflex, and 38.5 without."
                ),
                plain=(
                    "The frame is scanned out to the monitor line by line. "
                    "On a 240 Hz variable-refresh display the scan starts "
                    "when the frame is ready, and reaching mid-screen takes "
                    "about 2 ms. Click age: 22 ms with Reflex, 38.5 ms "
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
                    "it alone. Nothing overlaps here: scanout cannot begin "
                    "until the frame is complete. Click age: 22 ms with "
                    "Reflex, 38.5 ms without."
                ),
                technical=(
                    "Scanout to mid-screen on a 240 Hz VRR panel: ~2 ms "
                    "(half a 4.17 ms refresh, rounded), no wait for a "
                    "fixed vblank, no overlap with render. Click age 22.0 "
                    "vs 38.5 ms."
                ),
                expert="Scanout to mid-screen 2 ms (240 Hz VRR). 22.0 vs 38.5 ms.",
            ),
            active_regions=["scanout", "panel"],
        ),
        dict(
            phase="photons",
            stage="photons",
            label="Photons: 23.5 ms after the click",
            description=L(
                novice=(
                    "The monitor handles the new picture and its pixels "
                    "change colour, which takes about 1.5 milliseconds "
                    "here. The muzzle flash is on the screen, 23.5 "
                    "milliseconds after the finger pressed. Now try adding "
                    "the stage times: 1.5 for the mouse, 5 waiting to be "
                    "noticed, 2 for the game logic, 2 to list the drawing, "
                    "1 for the driver, 0 in the waiting line, 10 for the "
                    "graphics chip, 2 down the cable and 1.5 in the "
                    "monitor. That comes to 25, which is too many. Three "
                    "times a stage started half a millisecond before the "
                    "one in front had finished, and adding counts those "
                    "moments twice. The clock says 23.5. With Reflex off "
                    "the clock says 40, because of the 16 milliseconds of "
                    "waiting. The game ran at 100 frames a second both "
                    "times. The picture did not come more often; each "
                    "picture was simply fresher when it arrived."
                ),
                plain=(
                    "The monitor processes the frame and the pixels "
                    "change: 1.5 ms. Light leaves the panel 23.5 ms after "
                    "the click with Reflex on. That is read off the clock. "
                    "The stage times add to 1.5 + 5 + 2 + 2 + 1 + 0 + 10 + "
                    "2 + 1.5 = 25 ms, which is 1.5 ms too many, because "
                    "three pairs of stages overlapped by 0.5 ms each. With "
                    "Reflex off the click takes 40 ms. The saving is "
                    "16.5 ms, the frame rate is 100 per second in both "
                    "runs, and every figure is illustrative."
                ),
                standard=(
                    "The monitor's processing and the pixels' response take "
                    "1.5 ms, and light leaves the panel 23.5 ms after the "
                    "click. That figure is an interval on one clock: the "
                    "end of the last stage less the start of the first. It "
                    "is not the sum of the stage times. Those add to 1.5 "
                    "peripheral + 5 waiting for the sample + 2 simulation + "
                    "2 render submission + 1 driver + 0 in the render queue "
                    "+ 10 GPU render + 2 scanout + 1.5 display = 25 ms, "
                    "which overshoots by the 1.5 ms in which two stages ran "
                    "at once. NVIDIA says exactly this of its own stage "
                    "measurements: game latency and render latency often "
                    "overlap, so simply adding them together will not "
                    "produce a correct latency sum. The same click with "
                    "Reflex off takes 40 ms on the clock (its stage times "
                    "add to 41). The 16.5 ms between the two runs is 6 ms "
                    "of back pressure, 10 ms of queue, and the half "
                    "millisecond's head start the GPU gets when it is free "
                    "as the frame arrives. The frame rate is 100 per second "
                    "in both runs. These figures are illustrative; "
                    "NVIDIA's own are an average 50% reduction in PC "
                    "latency across top competitive games, and it states "
                    "that Reflex Low Latency is most effective when the PC "
                    "is GPU bottlenecked. The table beside the map runs the "
                    "same model CPU-bound, where the saving is zero. Which "
                    "stages overlap is NVIDIA's account; how much they "
                    "overlap is not published and is the twin's choice."
                ),
                technical=(
                    "Display 1.5 ms. Click to photons 23.5 ms, read as "
                    "last end less first start. Stage sum 1.5 + 5 + 2 + 2 + "
                    "1 + 0 + 10 + 2 + 1.5 = 25.0 ms; overlap 1.5 ms (sim/"
                    "submit, submit/driver, driver/GPU, 0.5 each). "
                    "Counterfactual: 40.0 ms (stage sum 41.0; wait 16 = 6 "
                    "back pressure + 10 queue). Saved 16.5 ms; 100 fps "
                    "both. Illustrative; CPU-bound rows save 0."
                ),
                expert="23.5 ms end to end (stage sum 25.0); cf 40.0 ms; saved 16.5 ms; fps equal.",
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
                    "has to work out, and it still takes the 23.5 "
                    "milliseconds. In the latest reports found, from July "
                    "2026, no game had Frame Warp, and NVIDIA's own page "
                    "still said coming soon on November 27, 2026."
                ),
                plain=(
                    "An epilogue, not part of the click's timeline. Reflex 2's Frame "
                    "Warp, announced by NVIDIA in January 2025, re-reads "
                    "the mouse after the GPU has rendered and shifts the "
                    "frame to the newer camera position just before "
                    "scanout, filling the holes the shift leaves. In this "
                    "twin's model a camera movement would then be about "
                    "6 ms old on screen (the twin's arithmetic on a "
                    "stand-in 1 ms warp cost). The click itself still "
                    "takes 23.5 ms, because a shot is game state, not camera "
                    "position. As of the latest reporting found (July "
                    "2026), Frame Warp was in no shipping game, and "
                    "NVIDIA's page still read coming soon on November 27, "
                    "2026."
                ),
                standard=(
                    "An epilogue outside the click's timeline. NVIDIA announced "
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
                    "simulated and rendered, so its latency stays at 23.5 ms. "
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
                    "Epilogue, outside the timeline. Reflex 2 Frame Warp "
                    "(announced January 2025): late reprojection to the "
                    "newest camera pose plus inpainting. Modelled aim age "
                    "1.5 + 1.0 + 2.0 + 1.5 = 6.0 ms (stand-in warp cost; "
                    "the twin's arithmetic). Click latency unchanged at "
                    "23.5 ms: game state is not warped. NVIDIA's claim: up "
                    "to 75%. Not released: still coming soon on NVIDIA's "
                    "pages, November 27, 2026."
                ),
                expert=(
                    "Frame Warp: announced, unreleased (November 2026). "
                    "Modelled aim age 6.0 ms; click still 23.5 ms."
                ),
            ),
            active_regions=["mouse", "gpu", "frame-warp", "scanout", "panel"],
        ),
    ]


def build_states(steps: list[dict], on: dict, off: dict) -> list[ClickState]:
    """Run two timelines (Reflex on, Reflex off) over a list of steps.

    ``click_age_ms`` is read off the clock: the latest moment any stage so
    far has ended. ``stage_sum_ms`` is the running sum of stage times, which
    runs ahead of the clock wherever stages overlap."""
    fps = 1000.0 / on["_period"]
    cf_fps = 1000.0 / off["_period"]
    states: list[ClickState] = []
    age = cf_age = 0.0
    total = cf_total = 0.0
    queue = cf_queue = 0.0
    pressure = cf_pressure = 0.0
    for i, s in enumerate(steps):
        stage = s["stage"]
        stage_ms = on[stage] if stage else 0.0
        cf_stage_ms = off[stage] if stage else 0.0
        if stage:
            start, end = on["_spans"][stage]
            cf_start, cf_end = off["_spans"][stage]
            age = max(age, end)
            cf_age = max(cf_age, cf_end)
        else:
            start = end = age
            cf_start = cf_end = cf_age
        total += stage_ms
        cf_total += cf_stage_ms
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
                stage_start_ms=start,
                stage_end_ms=end,
                cf_stage_start_ms=cf_start,
                cf_stage_end_ms=cf_end,
                overlap_ms=overlap_with_previous(on, stage) if stage else 0.0,
                cf_overlap_ms=overlap_with_previous(off, stage) if stage else 0.0,
                click_age_ms=age,
                cf_click_age_ms=cf_age,
                stage_sum_ms=total,
                cf_stage_sum_ms=cf_total,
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


def simulate() -> list[ClickState]:
    """The click's journey as pure data, with both timelines run over it."""
    return build_states(_steps(), ledger("reflex"), ledger("off"))
