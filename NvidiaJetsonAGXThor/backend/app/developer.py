"""Counterfactual scenario: the cycle with an independent developer's engine.

Until 5 December 2026 this was the twin's default trace. It closes the 50 ms
loop with 41 ms of inference for GR00T N1.6 on Jetson AGX Thor, a figure one
developer posted for his own engine (FlashRT, hand-written CUDA kernels),
split 15 ms and 26 ms after that project's published breakdown, and it sets a
desktop RTX 5090 at 13 ms from the same post against it. NVIDIA's own figure
for that model on that hardware is 92 ms (the ``loop-overruns`` scenario).

DCI-020 moved the default trace to NVIDIA's own published figure for the
current model (``engine.py``). This module keeps the former default
selectable, stage for stage and number for number, so a reader can set the
two beside each other. The labels and prose are the former default's,
unchanged, and ``tests/test_developer.py`` pins the trace to the digests the
former default had.

Same purity rule as the engine (AST-checked in ``tests/test_developer.py``):
no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from .engine import (
    DECODE_US,
    ENCODE_US,
    ENVELOPE_MAX_W,
    ENVELOPE_MIN_W,
    PERIOD_US,
    POWER_CAPS_W,
    ROUND_TRIP_US,
    _CAP_SOURCES,
    _SLACK,
    _work_stages,
    run_ledger,
)
from .leveling import L
from .models import LoopArithmetic, LoopState, PowerModeRow, ScenarioInfo, SourceLink

SCENARIO_ID = "developer-engine"

#: FlashRT's published GR00T N1.6 breakdown on Jetson AGX Thor at an action
#: horizon of 16: 6.0 ms vision encoder + 8.8 ms language model (rounded to
#: 15 ms), then 26 ms of action head; 41 ms end to end.
DEV_REASON_US = 15_000
DEV_ACT_US = 26_000
#: The same developer's RTX 5090 figure, 12.53 to 13.08 ms, rounded to 13 ms
#: and split in the on-board proportion (15 : 26). Illustrative split.
DEV_REMOTE_REASON_US = 4_800
DEV_REMOTE_ACT_US = 8_200
#: GR00T N1 and N1.6 predict 16 actions per call.
DEV_ACTIONS_PER_CHUNK = 16

#: Stages kept from the default trace unchanged, prose included.
_KEPT = ("tick", "sense", "ingest")

_FORUM = SourceLink(
    label=(
        "NVIDIA developer forum, May 2, 2026 — real-time inference on Thor "
        "and RTX (an independent developer's figures from his own engine: "
        "GR00T N1.6 at 41 ms on Jetson AGX Thor, 12.53 to 13.08 ms on an RTX "
        "5090). Read as raw post text, November 27, 2026."
    ),
    url="https://forums.developer.nvidia.com/t/real-time-inference-on-thor-rtx-pi0-5-gr00t-n1-6-1-7-thor-23-hz-rtx-5090-50-80hz/368788",
)
_FLASHRT = SourceLink(
    label=(
        "FlashRT project, Thor examples README — GR00T N1.6 stage breakdown "
        "on Jetson AGX Thor (6.0 ms vision encoder, 8.8 ms language model, "
        "26 ms action head, 41 ms). Read as raw Markdown, November 27, 2026."
    ),
    url="https://github.com/flashrt-project/FlashRT/blob/main/examples/thor/README.md",
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="An independent developer's engine",
    summary=(
        "The same cycle with one developer's self-reported 41 ms for the "
        "older GR00T N1.6, from his own engine, not NVIDIA's software. The "
        "loop closes with 2 ms to spare. This was the twin's default trace "
        "until 5 December 2026."
    ),
    hero_metric="deadlines missed",
    basis=(
        "Documented: an independent developer's post on NVIDIA's forum gives "
        "GR00T N1.6 41 ms on Jetson AGX Thor and about 13 ms on an RTX 5090, "
        "with his own engine, FlashRT, whose README publishes the 15 and "
        "26 ms split. Nobody else is known to have reproduced it, and "
        "NVIDIA's own figure for the same model on Thor is 92 ms. This "
        "twin's reading: the 20 Hz period, every other stage time, the "
        "watts, the 30 ms round trip and the split of the 13 ms."
    ),
    sources=[_FORUM, _FLASHRT],
)


def _stages() -> list[dict]:
    """The developer-engine cycle's work stages."""
    kept = [s for s in _work_stages() if s["phase"] in _KEPT]
    return kept + [
        dict(
            phase="reason",
            label="The vision-language backbone runs on the GPU",
            description=L(
                novice=(
                    "Now the big step. An AI model looks at the camera "
                    "pictures together with the instruction the robot was "
                    "given, such as put the cup on the shelf, and works out "
                    "what the scene means for that task. This model is very "
                    "large, and it runs on the module's own graphics "
                    "processor, inside the robot. That takes 15 thousandths "
                    "of a second, and the second half of the model, which "
                    "comes next, takes longer still. A big computer in a "
                    "server room would do both about three times faster. "
                    "The robot does them here anyway, because asking that "
                    "computer would mean sending the pictures out over a "
                    "radio link and waiting for the answer to come back, "
                    "and that wait is longer than the time the faster "
                    "computer saves. These times were measured by an "
                    "independent developer using his own software. NVIDIA's "
                    "own published software has been slower on this model: "
                    "92 thousandths of a second for both halves, which "
                    "would not fit this loop at all. The module draws its "
                    "highest power here, and the fan runs."
                ),
                plain=(
                    "The first half of the vision-language-action model "
                    "runs on the module's Blackwell GPU: a vision-language "
                    "backbone reads the camera images and the instruction "
                    "and produces a compact description of what matters. "
                    "It takes 15,000 µs; the action head that follows takes "
                    "26,000. Together they are 41 ms, the price of keeping "
                    "the loop on the robot, since a server GPU would be "
                    "about three times faster. Those times come from an "
                    "independent engine, FlashRT, not from NVIDIA: NVIDIA's "
                    "own repository reports 92 ms for the same model "
                    "(GR00T N1.6) on Thor with TensorRT, which would not "
                    "fit a 50 ms period, and 35.6 ms for the newer N1.7. "
                    "The offloaded column shows why the robot pays the "
                    "price: sending the images out costs 3 ms to compress "
                    "and half of a 30 ms round trip before the remote GPU "
                    "even starts. Module power peaks at 118 W "
                    "(illustrative)."
                ),
                standard=(
                    "The first half of the honest cost. The model's first "
                    "part, a vision-language backbone (what the GR00T N1 "
                    "paper calls System 2), reads the frames and the "
                    "instruction on the module's Blackwell GPU and emits "
                    "the features the action head will use. It takes "
                    "15,000 µs here. That figure and the next stage's "
                    "26,000 µs add up to 41 ms, which is what an "
                    "independent developer posted on NVIDIA's developer "
                    "forum for GR00T N1.6 on Jetson AGX Thor at an action "
                    "horizon of 16. His project, FlashRT, publishes the "
                    "breakdown: 6.0 ms of vision encoder and 8.8 ms of "
                    "language model, then 26 ms of action head; the twin "
                    "rounds the first two to 15,000 µs. The same post gives "
                    "a desktop RTX 5090 12.5 to 13.1 ms (76 to 80 Hz), "
                    "roughly three times faster. This is not NVIDIA's "
                    "figure, and NVIDIA's own are different. Its "
                    "Isaac-GR00T repository reports 92 ms (10.9 Hz) for "
                    "N1.6 on Thor with TensorRT, 38 ms of it backbone, "
                    "which would not fit this 50 ms period; for the "
                    "current N1.7 it reports 35.6 ms (about 28 Hz) on Thor "
                    "in MAXN with TensorRT and mixed NVFP4, which would. "
                    "FlashRT is an engine of hand-written CUDA kernels, not "
                    "NVIDIA's stack. Either way the module is the slow "
                    "option, and the offloaded column shows why it is "
                    "still the right one: the counterfactual spends "
                    "3,000 µs compressing the images and 15,000 µs on the "
                    "uplink before the remote GPU's 4,800 µs, and has "
                    "already used more time than the module did. Module "
                    "power peaks at 118 W (illustrative), inside NVIDIA's "
                    "130 W ceiling."
                ),
                technical=(
                    "VLM backbone (System 2) on the Blackwell GPU: 15,000 "
                    "µs (FlashRT's published 6.0 ms SigLIP + 8.8 ms LLM, "
                    "rounded). With the action head, 41 ms total: an "
                    "independent engine's GR00T N1.6 figure on Thor at "
                    "T=16, not NVIDIA's. NVIDIA's Isaac-GR00T repository: "
                    "N1.6 on Thor 92 ms with TensorRT (backbone 38 ms); "
                    "N1.7 on Thor 35.6 ms, MAXN, TensorRT + mixed NVFP4. "
                    "Counterfactual stage: 3,000 encode + 15,000 uplink + "
                    "4,800 remote = 22,800 µs, 1 hop. 118 W (illustrative). "
                    "Cumulative 19,000 µs."
                ),
                expert=(
                    "VLM backbone on-module, 15,000 µs (third-party "
                    "engine; NVIDIA's own N1.6: 38 of 92 ms). CF: 22,800 "
                    "µs, 1 hop. Cum. 19,000."
                ),
            ),
            active_regions=["gpu", "lpddr5x", "fan"],
            cf_regions=["wifi", "round-trip", "remote-gpu"],
            us=DEV_REASON_US, watts=118, cost=4,
            cf_us=ENCODE_US + ROUND_TRIP_US // 2 + DEV_REMOTE_REASON_US,
        ),
        dict(
            phase="act",
            label="The action head produces a chunk of joint targets",
            description=L(
                novice=(
                    "The second half of the model turns that understanding "
                    "into movement. It does not produce one command. It "
                    "produces a short run of them, sixteen in a row, "
                    "describing how every joint should move over the next "
                    "fraction of a second. It starts from random noise and "
                    "refines it in a few passes until a smooth motion "
                    "appears, a little like a sculptor roughing out a shape "
                    "and then tidying it. This takes 26 thousandths of a "
                    "second on the same graphics processor, more than half "
                    "the time available, and it is the longest stage in "
                    "the loop. Forty-five of "
                    "the fifty are now used. In the other version of this "
                    "trip, where the model lives on a far-away computer, "
                    "the answer is still on its way back at this point and "
                    "the deadline has already passed."
                ),
                plain=(
                    "The second half of the model, the action head, turns "
                    "the backbone's output and the joint state into "
                    "motion: a chunk of 16 future joint targets, produced "
                    "by a few denoising passes on the GPU. This is the "
                    "longest stage, 26,000 µs, more than half the period "
                    "(an independent engine's published figure, not "
                    "NVIDIA's). The "
                    "running total is 45,000 of 50,000 µs. In the offloaded "
                    "column the reply is still crossing the downlink: that "
                    "ledger reaches 51,000 µs at this stage, past the "
                    "period, and its deadline counter turns to 1."
                ),
                standard=(
                    "The honest cost of the idea, and the longest stage. "
                    "The model's second part, the action head (System 1 in "
                    "the GR00T N1 paper), takes the backbone's features and "
                    "the joint state and produces an action chunk: 16 "
                    "consecutive joint targets, refined from noise in four "
                    "denoising passes of a diffusion transformer (the "
                    "paper's figures). It costs 26,000 µs on the GPU, more "
                    "than half the period: FlashRT's published time for "
                    "N1.6's 32-layer action head at four steps on Thor. "
                    "NVIDIA's own table for the same model on Thor gives "
                    "the action head 49 ms with TensorRT. The on-robot "
                    "total is 45,000 µs. The chunk matters for timing. "
                    "Sixteen targets cover more than one period (the "
                    "twin's reading), so the joint drives always hold "
                    "targets a little into the future. The current GR00T "
                    "N1.7 predicts 40 actions per call. Now read the "
                    "offloaded column: 8,200 µs of "
                    "remote inference, 15,000 µs of downlink and 1,000 µs "
                    "to unpack put that ledger at 51,000 µs, past the "
                    "50,000 µs period. Its deadline counter turns to 1 "
                    "here, having crossed the link twice. The robot's own "
                    "counters still read zero."
                ),
                technical=(
                    "Action head (System 1): diffusion transformer, 4 "
                    "denoising steps, emits a 16-action chunk. 26,000 µs, "
                    "the unique max dwell (FlashRT's published DiT time "
                    "for N1.6 on Thor; NVIDIA's own table: 49 ms with "
                    "TensorRT), cumulative 45,000 µs, 112 W "
                    "(illustrative). Counterfactual stage: 8,200 remote + "
                    "15,000 downlink + 1,000 decode = 24,200 µs; "
                    "cumulative 51,000 µs > period; cfDeadlinesMissed = 1, "
                    "cfNetworkHops = 2."
                ),
                expert=(
                    "Action head, 16-action chunk, 26,000 µs, max dwell, "
                    "cum. 45,000. CF cum. 51,000: missed, 2 hops."
                ),
            ),
            active_regions=["gpu", "lpddr5x", "fan"],
            cf_regions=["remote-gpu", "round-trip", "wifi"],
            us=DEV_ACT_US, watts=112, cost=5,
            cf_us=DEV_REMOTE_ACT_US + ROUND_TRIP_US // 2 + DECODE_US,
        ),
        dict(
            phase="check",
            label="The real-time cores check the chunk",
            description=L(
                novice=(
                    "An AI model's answer is a suggestion, not an order. "
                    "Before anything moves, ordinary hand-written software "
                    "on the module's processor cores checks the sixteen "
                    "proposed movements: is any joint being asked to bend "
                    "further or faster than it can, would the robot lose "
                    "its balance, would an arm pass through the robot's own "
                    "body? Anything out of bounds is trimmed back. This "
                    "takes two thousandths of a second and runs on the "
                    "predictable part of the computer, not the AI chip. "
                    "Forty-seven of the fifty are used."
                ),
                plain=(
                    "The model's output is checked before it is used. "
                    "Conventional code on the real-time CPU cores clamps "
                    "the 16 targets to joint position, velocity and torque "
                    "limits and hands them to the controller that keeps the "
                    "robot balanced. It is deterministic software on the "
                    "CPU, not on the GPU. 2,000 µs (illustrative); 47,000 "
                    "of 50,000 used. This safety layer is general robotics "
                    "practice and the twin's reading, not an NVIDIA "
                    "specification."
                ),
                standard=(
                    "A learned policy proposes; conventional software "
                    "disposes. On the real-time CPU cores, deterministic "
                    "code clamps the 16 targets to each joint's position, "
                    "velocity and torque limits, checks for self-collision, "
                    "and passes the result to the whole-body controller "
                    "that keeps the robot balanced. The GPU is not "
                    "involved, which is the point: this is the part of the "
                    "loop whose timing has to be boring. The twin charges "
                    "2,000 µs (illustrative), for 47,000 µs in all. This "
                    "division of labour is common robotics practice and is "
                    "the twin's reading; NVIDIA does not specify it for the "
                    "module."
                ),
                technical=(
                    "Deterministic limit clamp, self-collision check and "
                    "hand-off to the whole-body controller on the RT CPU "
                    "cores; no GPU. 2,000 µs (illustrative), cumulative "
                    "47,000 µs. The twin's reading of common practice."
                ),
                expert=(
                    "RT-core limit and collision check. 2,000 µs, cum. "
                    "47,000."
                ),
            ),
            active_regions=["cpu", "lpddr5x"],
            cf_regions=["cpu", "lpddr5x"],
            us=2_000, watts=62, cost=1,
        ),
        dict(
            phase="actuate",
            label="Joint targets leave on the CAN bus",
            description=L(
                novice=(
                    "The checked movements go out to the motors over the "
                    "same pair of wires the joint readings came in on. Each "
                    "joint has its own small controller, which takes the "
                    "target it is given and holds the motor to it thousands "
                    "of times a second. The loop that began with the "
                    "cameras has now ended at the motors, and every stage "
                    "of it happened inside the robot. One thousandth of a "
                    "second for this stage, 48 of 50 used. Deadlines "
                    "missed: zero. Trips over a radio link: zero."
                ),
                plain=(
                    "The first targets of the chunk are written to the CAN "
                    "bus and the joint drives take them. Each drive runs "
                    "its own fast inner loop to track the target, so the "
                    "module sets where the joints should go and the drives "
                    "get them there. The loop has closed: sensors, model, "
                    "check and actuators, all on the robot. 1,000 µs "
                    "(illustrative), 48,000 of 50,000 used. Deadlines "
                    "missed 0, network hops 0."
                ),
                standard=(
                    "The loop closes. A CPU core writes the first targets "
                    "of the chunk to the CAN bus and the joint drives take "
                    "them; each drive's own inner loop, running at "
                    "kilohertz rates inside the drive, tracks the target "
                    "until the next one arrives. The twin charges 1,000 µs "
                    "(illustrative). The on-robot ledger stands at 48,000 "
                    "µs against a 50,000 µs period, and both hero counters "
                    "read zero: no stage ran past the deadline, and no "
                    "stage lit a region on the far side of the gap in the "
                    "drawing. The offloaded ledger stands at 54,000 µs."
                ),
                technical=(
                    "CPU writes chunk head to CAN; drives track at kHz in "
                    "their own loops. 1,000 µs (illustrative), cumulative "
                    "48,000 µs of 50,000. deadlinesMissed = 0, "
                    "networkHopsInLoop = 0. Counterfactual cumulative "
                    "54,000 µs."
                ),
                expert=(
                    "Targets out on CAN. 1,000 µs, cum. 48,000 / 50,000. "
                    "0 misses, 0 hops. CF 54,000."
                ),
            ),
            active_regions=["cpu", "can", "actuators"],
            cf_regions=["cpu", "can", "actuators"],
            us=1_000, watts=50, cost=2,
        ),
    ]


_DEV_SLACK = dict(
    _SLACK,
    description=L(
        novice=(
            "Two thousandths of a second are left over before the next "
            "tick. That spare time is the margin: if a stage runs a "
            "little long one time, the margin absorbs it. It is not much, "
            "and a real robot builder would want to know how often it "
            "runs out. Add up all eight stages and you get exactly fifty "
            "thousandths of a second, with nothing unaccounted for. Over "
            "this one trip the module used about five joules of energy, "
            "an average of roughly 103 watts. Turn the module's power "
            "limit down to save battery and the AI steps take longer, so "
            "the robot must loop more slowly. Meanwhile the version with "
            "the far-away computer finished four thousandths of a second "
            "late, after two trips over the radio."
        ),
        plain=(
            "What is left of the period is slack: 2,000 µs, the margin "
            "that absorbs a stage running long. The eight stages sum to "
            "exactly 50,000 µs. Energy for the cycle is 5.1625 joules, an "
            "average of about 103 W, inside NVIDIA's 130 W ceiling "
            "(stage watts illustrative). A lower power cap stretches "
            "inference and lowers the rate the loop can hold; the table "
            "beside the counters works that out with a simple model of "
            "the twin's own. NVIDIA's real power modes (MAXN, 120W, 90W "
            "and 70W) work differently, by capping clocks and switching "
            "off cores. The offloaded ledger "
            "ended at 54,000 µs: two hops, 4,000 µs late."
        ),
        standard=(
            "The remainder of the period is slack: 2,000 µs, derived as "
            "the period minus the work, not chosen. It is the margin that "
            "absorbs a stage running long, and four percent is thin; a "
            "builder who wanted more would shorten the model or lengthen "
            "the period. The ledger closes exactly: eight durations, "
            "50,000 µs. The energy ledger closes too: 5,162,500 µJ this "
            "cycle, an average of 103.25 W, inside NVIDIA's 40 to 130 W "
            "range (the per-stage watts are illustrative). That is the "
            "second lesson. Cap the module lower to spare the battery and "
            "the same joules take longer, so the highest rate the loop "
            "can hold falls; the power table shows the twin's arithmetic "
            "for it. The table's model is the twin's and NVIDIA's "
            "documentation contradicts it in one row. Jetson Linux "
            "ships four modes for the T5000: MAXN, 120W (the default), "
            "90W and 70W. They cap clock frequencies and take cores "
            "offline. The 120W mode limits the GPU to 1,386 MHz against "
            "1,575 MHz in MAXN, so GPU-bound inference would be slower "
            "in the default mode than in MAXN, where the twin's model "
            "shows no change; with 2,000 µs of slack, that could cost "
            "the 20 Hz loop its deadline. NVIDIA also calls MAXN "
            "experimental and advises against long heavy workloads in "
            "it. The offloaded ledger finished at 54,000 µs, 4,000 µs "
            "late after two hops. It would fit only if the round trip "
            "were 26,000 µs or less."
        ),
        technical=(
            "Slack = period - work = 2,000 µs (4%), derived. Sum of "
            "durations = 50,000 µs exactly. Energy 5,162,500 µJ, average "
            "103.25 W (stage watts illustrative; envelope 40-130 W, "
            "NVIDIA). Cap table is the twin's model; NVIDIA's nvpmodel "
            "modes (MAXN, 120W default, 90W, 70W) cap clocks and cores: "
            "120W holds the GPU to 1,386 MHz vs 1,575 MHz in MAXN, which "
            "the model does not show. Counterfactual: 54,000 µs, 2 hops, "
            "4,000 µs overrun; break-even round trip 26,000 µs."
        ),
        expert=(
            "Slack 2,000 µs, derived. Σ = 50,000 µs. 5.1625 J, 103.25 W "
            "avg. CF +4,000 µs, 2 hops; break-even RTT 26,000 µs."
        ),
    ),
)


# --- pure arithmetic --------------------------------------------------------

def work_us() -> int:
    return sum(s["us"] for s in _stages())


def offloaded_total_us() -> int:
    return sum(s.get("cf_us", s["us"]) for s in _stages())


def simulate_developer_engine() -> list[LoopState]:
    """The former default cycle as pure data, both ledgers run over it."""
    stages = _stages()
    slack = PERIOD_US - sum(s["us"] for s in stages)
    return run_ledger(stages + [dict(_DEV_SLACK, us=slack, cf_us=0)])


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def _work_us_at_cap(cap_watts: int) -> int:
    """The engine's cap model over this trace's stages."""
    total = 0
    for s in _stages():
        if s["watts"] > cap_watts:
            total += _ceil_div(s["us"] * s["watts"], cap_watts)
        else:
            total += s["us"]
    return total


def arithmetic() -> LoopArithmetic:
    """The sums behind this trace, in the default path's shape."""
    trace = simulate_developer_engine()
    energy = trace[-1].energy_uj
    total = offloaded_total_us()
    return LoopArithmetic(
        period_us=PERIOD_US,
        rate_hz=1_000_000 / PERIOD_US,
        work_us=work_us(),
        slack_us=PERIOD_US - work_us(),
        onboard_inference_us=DEV_REASON_US + DEV_ACT_US,
        remote_inference_us=DEV_REMOTE_REASON_US + DEV_REMOTE_ACT_US,
        codec_us=ENCODE_US + DECODE_US,
        round_trip_us=ROUND_TRIP_US,
        offloaded_total_us=total,
        offloaded_overrun_us=max(total - PERIOD_US, 0),
        break_even_round_trip_us=max(PERIOD_US - (total - ROUND_TRIP_US), 0),
        energy_per_cycle_uj=energy,
        average_watts=round(energy / PERIOD_US, 2),
        envelope_min_watts=ENVELOPE_MIN_W,
        envelope_max_watts=ENVELOPE_MAX_W,
        actions_per_chunk=DEV_ACTIONS_PER_CHUNK,
        power_modes=[
            PowerModeRow(
                cap_watts=cap,
                work_us=_work_us_at_cap(cap),
                fits_period=_work_us_at_cap(cap) <= PERIOD_US,
                max_rate_hz=round(1_000_000 / _work_us_at_cap(cap), 2),
                source=_CAP_SOURCES.get(
                    cap, "illustrative cap (bottom of NVIDIA's range; no stock mode)"
                ),
            )
            for cap in POWER_CAPS_W
        ],
    )
