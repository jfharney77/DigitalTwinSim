"""Pure control-loop engine for the NVIDIA Jetson AGX Thor twin.

``simulate()`` returns the deterministic trace of one control cycle of a
robot running a vision-language-action model on the Jetson T5000 module:
tick, sense, ingest, reason, act, check, actuate, slack. Same purity rule
as every twin in this repo: no FastAPI, no IO, no timers, no randomness.
The frontend owns the playback clock; the only "time" in here is the
ledger's own arithmetic.

The arithmetic is exact even though the stage times are illustrative.
Every duration is an integer number of microseconds, the slack stage is
derived as ``period - work``, and so the durations sum to the period with
no tolerance. Energy is watts times microseconds, an integer number of
microjoules.

The one idea is that the loop closes on the robot, and it is carried by
two counters that exist to be zero and are both computed:

* ``deadlines_missed`` is 1 from the stage where the running total passes
  the period, and 0 otherwise.
* ``network_hops_in_loop`` counts the stages that light a ``network``-kind
  region of the anatomy: each one is a traversal of the wireless link.

The same two functions are run over a second ledger, the counterfactual in
which inference is offloaded to a faster remote GPU. That ledger takes two
hops (out and back) and overruns, and ``offloaded_total_us(round_trip)``
makes the boundary explicit: it fits exactly when the round trip is at or
below ``break_even_round_trip_us()``. The unique longest dwell is the
action-head stage on the module's own GPU: the honest cost of keeping the
loop on the robot is that the module is slower than a server.

The on-board inference time is NVIDIA's own (DCI-020, 5 December 2026):
the Jetson AI Lab recipe for GR00T N1.7 on Jetson AGX Thor gives, for
TensorRT optimized with mixed NVFP4 in MAXN on JetPack 7.2, a backbone of
13.6 ms, an action head of 17.2 ms and 39.9 ms end to end (25.1 Hz). The
twin charges the whole 39.9 ms: 13,600 µs to the backbone stage and the
remaining 26,300 µs (the 17.2 ms action head plus the 9.1 ms of the policy
call that NVIDIA's table does not attribute) to the action stage. NVIDIA's
other published configurations on Thor are slower than the 43 ms this loop
can spare and the copy states them: 44 ms with FP8, 76.8 to 81 ms with
plain TensorRT, and 92 ms for the older N1.6. The former default, an
independent developer's 41 ms for N1.6, is the ``developer-engine``
scenario in ``scenarios.py``.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import LoopArithmetic, LoopState, PowerModeRow

#: The loop period in microseconds: 20 Hz. Illustrative.
PERIOD_US = 50_000

#: A vision-language-action model emits a short run of future joint targets
#: per inference. GR00T N1.7 predicts 40 (NVIDIA's Isaac-GR00T README:
#: ``action_horizon`` expanded from 16 to 40); N1 and N1.6 predicted 16.
ACTIONS_PER_CHUNK = 40

#: NVIDIA's published GR00T N1.7 timing on Jetson AGX Thor, TensorRT
#: optimized + mixed NVFP4, MAXN, JetPack 7.2, one camera, batch 1, four
#: denoising steps (Jetson AI Lab recipe "GR00T N1.7 on Thor").
NVIDIA_BACKBONE_US = 13_600
NVIDIA_ACTION_HEAD_US = 17_200
NVIDIA_E2E_US = 39_900
#: The backbone stage is NVIDIA's backbone figure. The action stage carries
#: the rest of the published end-to-end call, so the two sum to 39.9 ms and
#: nothing NVIDIA measured is left out of the ledger.
REASON_US = NVIDIA_BACKBONE_US
ACT_US = NVIDIA_E2E_US - NVIDIA_BACKBONE_US

#: NVIDIA's module power range for the T5000, in watts.
ENVELOPE_MIN_W = 40
ENVELOPE_MAX_W = 130

#: The counterfactual's remote inference time: 24.7 ms, NVIDIA's published
#: figure for the same GR00T N1.7 checkpoint on an RTX PRO 6000 Blackwell
#: Server Edition with the TensorRT full pipeline (Isaac-GR00T deployment
#: README, the "~40 Hz" its README headlines). NVIDIA publishes no stage
#: breakdown for it, so it is split in the proportion of the on-board
#: stages (13.6 : 26.3), rounded to 100 µs. Illustrative split.
NVIDIA_REMOTE_US = 24_700
REMOTE_REASON_US = 8_400
REMOTE_ACT_US = NVIDIA_REMOTE_US - REMOTE_REASON_US
#: Compressing the camera images before the uplink, and unpacking the
#: reply after the downlink. Illustrative.
ENCODE_US = 3_000
DECODE_US = 1_000
#: The wireless round trip the counterfactual assumes. Illustrative, fixed,
#: and generous: a real link also jitters and sometimes drops.
ROUND_TRIP_US = 30_000

#: Stages that are model inference: the ones offloading would move.
INFERENCE_PHASES = ("reason", "act")

#: Power caps the arithmetic block tabulates. 120, 90 and 70 are the power
#: budgets of NVIDIA's stock nvpmodel modes for the T5000 (Jetson Linux
#: 38.4 and 39.2; 38.2 had only MAXN and 120W). MAXN has no power budget;
#: the twin files it under the module's 130 W ceiling. 40 W is the bottom
#: of NVIDIA's stated range and has no stock mode. The work times are the
#: twin's cap model in every row, not NVIDIA's.
POWER_CAPS_W = (130, 120, 90, 70, 40)

_CAP_SOURCES = {
    130: "MAXN (NVIDIA stock mode 0: unconstrained, no power budget; 130 W is the module's stated ceiling)",
    120: "120W (NVIDIA stock mode 1, the default)",
    90: "90W (NVIDIA stock mode 2)",
    70: "70W (NVIDIA stock mode 3)",
}


def _work_stages() -> list[dict]:
    """Every stage but the slack, before the ledger is run over it."""
    return [
        dict(
            phase="tick",
            label="The period timer fires",
            description=L(
                novice=(
                    "The robot's computer keeps a metronome. Twenty times a "
                    "second it ticks, and each tick starts one trip round "
                    "the loop: look, decide, move. This trip has fifty "
                    "thousandths of a second to finish, because that is "
                    "when the next tick comes. The first thing that has to "
                    "happen is that the program in charge of the loop wakes "
                    "up promptly. Ordinary computers can be late for that "
                    "by an unpredictable amount. This one runs a special "
                    "version of its operating system, called a real-time "
                    "kernel, that keeps the delay small and bounded. Here "
                    "it costs half a thousandth of a second. Two counters "
                    "start at zero and are meant to stay there: deadlines "
                    "missed, and trips over a radio link."
                ),
                plain=(
                    "A timer on the module fires every 50 milliseconds "
                    "(20 Hz, illustrative) and each firing starts one "
                    "control cycle. The loop's task has to wake promptly, "
                    "so it runs on JetPack's preemptible real-time kernel, "
                    "which bounds how late a scheduled task can start. The "
                    "wake costs 500 microseconds here (illustrative). The "
                    "deadline is the next tick. Deadlines missed: 0. "
                    "Network hops in the loop: 0."
                ),
                standard=(
                    "A periodic timer fires on one of the module's 14 Arm "
                    "cores and the control task wakes. The period is "
                    "50,000 microseconds (20 Hz), an illustrative figure "
                    "for a vision-language-action policy; the deadline is "
                    "the next tick. The task runs on the preemptible "
                    "real-time kernel that JetPack 7 offers, which bounds "
                    "the delay between the timer and the task running. The "
                    "twin charges 500 µs for that wake-up (illustrative). "
                    "Everything that follows is a ledger against the "
                    "period, and two counters exist to be zero in it: "
                    "deadlines missed, and network hops in the loop. Both "
                    "are computed at every step, not set."
                ),
                technical=(
                    "Periodic timer on a V3AE core; control task wakes "
                    "under the PREEMPT_RT kernel. Period 50,000 µs (20 Hz, "
                    "illustrative); wake latency charged at 500 µs "
                    "(illustrative). Ledger opens. deadlinesMissed = 0, "
                    "networkHopsInLoop = 0, both computed per step."
                ),
                expert=(
                    "Timer tick, RT wake 500 µs (illustr.). 50,000 µs "
                    "period. Counters at 0."
                ),
            ),
            active_regions=["cpu", "power-tree", "battery"],
            cf_regions=["cpu", "power-tree", "battery"],
            us=500, watts=45, cost=1,
        ),
        dict(
            phase="sense",
            label="Camera frames and joint state arrive",
            description=L(
                novice=(
                    "The robot takes in the world. Its cameras send their "
                    "latest pictures down short cables into the computer, "
                    "and every joint reports its angle over a shared pair "
                    "of wires called the CAN bus. The pictures travel as "
                    "Ethernet, the same kind of signalling an office "
                    "network uses, but these cables start and end inside "
                    "the robot, so nothing leaves it. The pictures are "
                    "placed straight into the memory that the AI chip "
                    "reads from, which saves copying them. This takes two "
                    "thousandths of a second. So far the loop has used two "
                    "and a half of its fifty."
                ),
                plain=(
                    "Inputs arrive. The cameras deliver their latest frames "
                    "over the QSFP28 port's 25-gigabit Ethernet lanes using "
                    "Holoscan Sensor Bridge, and the joints report position "
                    "and speed over the CAN bus. NVIDIA describes camera "
                    "over Ethernet as streaming directly into GPU memory, "
                    "so the frames land where the model will read them. "
                    "This is wiring inside the robot, not a network hop. "
                    "2,000 µs (illustrative); 2,500 of 50,000 used."
                ),
                standard=(
                    "The cycle's inputs arrive on the module. Camera frames "
                    "come in over the QSFP28 cage's four 25 GbE lanes via "
                    "Holoscan Sensor Bridge, NVIDIA's sensor-over-Ethernet "
                    "scheme, which NVIDIA describes as streaming sensor "
                    "data directly into GPU memory; joint angles, "
                    "velocities and the inertial unit's reading come in "
                    "over CAN. The frames land in the 128 GB pool the CPU "
                    "and GPU share, so no later stage copies them. The "
                    "link is Ethernet, but it begins and ends inside the "
                    "robot, and the hop counter does not count it: the "
                    "counter is computed from the regions a stage lights, "
                    "and none of these is off the robot. The twin charges "
                    "2,000 µs (illustrative). Running total 2,500 µs."
                ),
                technical=(
                    "Frames via HSB over QSFP28 (4x 25 GbE) into shared "
                    "LPDDR5X; joint state and IMU over CAN. In-robot "
                    "wiring: no network-kind region lit, hops stay 0. "
                    "2,000 µs (illustrative), cumulative 2,500 µs."
                ),
                expert=(
                    "HSB frames into unified memory; CAN joint state. "
                    "2,000 µs, cum. 2,500. Hops 0."
                ),
            ),
            active_regions=["cameras", "proprio", "sensor-bridge", "can", "lpddr5x"],
            cf_regions=["cameras", "proprio", "sensor-bridge", "can", "lpddr5x"],
            us=2_000, watts=55, cost=1,
        ),
        dict(
            phase="ingest",
            label="Vision engines prepare the model's inputs",
            description=L(
                novice=(
                    "Raw camera pictures are not what the AI model wants. "
                    "They have to be turned into ordinary colour images, "
                    "shrunk to the size the model expects, and lined up "
                    "with the joint readings taken at the same moment. The "
                    "module has small special-purpose circuits for exactly "
                    "this. Each does one job, always in the same amount of "
                    "time, which is a useful habit in a loop with a "
                    "deadline. It takes one and a half thousandths of a "
                    "second. Four of the fifty are now spent, and the "
                    "expensive part has not started."
                ),
                plain=(
                    "The frames are prepared for the model: converted from "
                    "raw sensor data, resized and normalized, and paired "
                    "with the joint state from the same instant. The "
                    "module's fixed-function vision engines (the "
                    "Programmable Vision Accelerator among them) do this "
                    "without using GPU time, and a CPU core packs the joint "
                    "readings. 1,500 µs (illustrative); 4,000 of 50,000 "
                    "used."
                ),
                standard=(
                    "The inputs are prepared. The module's fixed-function "
                    "vision hardware, including the Programmable Vision "
                    "Accelerator (PVA v3.0, per NVIDIA), converts the raw "
                    "frames, resizes and normalizes them, and a CPU core "
                    "packs the joint state taken at the same instant "
                    "alongside. Fixed-function blocks suit a deadline: "
                    "they take a known time and leave the GPU free for the "
                    "model. Everything happens in place in the shared "
                    "memory. The twin charges 1,500 µs (illustrative), for "
                    "a running total of 4,000 µs: eight percent of the "
                    "period gone before any inference."
                ),
                technical=(
                    "PVA and image engines: debayer, resize, normalize in "
                    "shared memory; CPU packs proprioception. No GPU time. "
                    "1,500 µs (illustrative), cumulative 4,000 µs (8% of "
                    "period)."
                ),
                expert=(
                    "PVA preprocess in place; CPU packs state. 1,500 µs, "
                    "cum. 4,000."
                ),
            ),
            active_regions=["pva", "cpu", "lpddr5x"],
            cf_regions=["pva", "cpu", "lpddr5x"],
            us=1_500, watts=60, cost=1,
        ),
        dict(
            phase="reason",
            label="The vision-language backbone runs on the GPU",
            description=L(
                novice=(
                    "Now the big step. An AI model looks at the camera pictures together with the instruction the robot was given, such as put the cup on the shelf, and works out what the scene means for that task. This model is very large, and it runs on the module's own graphics processor, inside the robot. That takes a little under 14 thousandths of a second, and the second half of the model, which comes next, takes longer. These are NVIDIA's own published times for its current robot model, GR00T N1.7, on this computer, and they come with conditions: the model has been squeezed into a compact number format, and the computer is in its fastest power setting, one NVIDIA does not recommend for long heavy work. Without the squeezing NVIDIA measures about 80 thousandths of a second for both halves, which would not fit this loop at all. A big computer in a server room would do the job in about 25. The robot does it here anyway, because asking that computer would mean sending the pictures out over a radio link and waiting for the answer to come back, and that wait is longer than the time the faster computer saves. The module draws its highest power here, and the fan runs."
                ),
                plain=(
                    "The first half of the vision-language-action model runs on the module's Blackwell GPU: a vision-language backbone reads the camera images and the instruction and produces a compact description of what matters. It takes 13,600 µs, and the rest of the model call takes 26,300 more. Together they are 39.9 ms, NVIDIA's own published time for GR00T N1.7 on Jetson AGX Thor, in the fastest configuration it publishes: TensorRT with mixed NVFP4 quantization, in the MAXN power mode. NVIDIA's other published configurations on Thor do not fit a 50 ms period: about 81 ms with plain TensorRT, and 92 ms for the older N1.6. A server GPU is faster, 24.7 ms on NVIDIA's table. The offloaded column shows why the robot runs the model itself: sending the images out costs 3 ms to compress and half of a 30 ms round trip before the remote GPU even starts. Module power peaks at 118 W (illustrative)."
                ),
                standard=(
                    "The first half of the honest cost. The model's first part, a vision-language backbone (what the GR00T N1 paper calls System 2), reads the frames and the instruction on the module's Blackwell GPU and emits the features the action head will use. It takes 13,600 µs here, and that is NVIDIA's figure: its Jetson AI Lab recipe for GR00T N1.7 on Jetson AGX Thor reports a 13.6 ms backbone, a 17.2 ms action head and 39.9 ms end to end (25.1 Hz) with TensorRT optimized and mixed NVFP4 quantization, in MAXN on JetPack 7.2, with one camera and four denoising steps. The twin charges the whole 39.9 ms across this stage and the next. The configuration matters. It is the fastest NVIDIA publishes for Thor, and the only kind that fits this 50 ms period: the same recipe gives about 44 ms with FP8, which this ledger would miss by a millisecond, about 81 ms with unquantized TensorRT and about 126 ms in plain PyTorch, and NVIDIA's older N1.6 table gives 92 ms. NVIDIA's deployment guide gives 35.6 ms for the same mixed NVFP4 build in a separate measurement with two cameras. MAXN is also the mode NVIDIA calls experimental and does not recommend for prolonged heavy workloads. The module is still the slow option: NVIDIA's table gives an RTX PRO 6000 Blackwell Server Edition 24.7 ms for the same model. The offloaded column shows why the module is the right one anyway: the counterfactual spends 3,000 µs compressing the images and 15,000 µs on the uplink before the remote GPU's 8,400 µs, and has already used more time than the module did. Module power peaks at 118 W (illustrative), inside NVIDIA's 130 W ceiling."
                ),
                technical=(
                    "VLM backbone (System 2) on the Blackwell GPU: 13,600 µs, NVIDIA's published GR00T N1.7 backbone time on Thor (Jetson AI Lab recipe: TensorRT optimized + mixed NVFP4, MAXN, JetPack 7.2, 1 camera, batch 1; 13.6 + 17.2 ms, 39.9 ms E2E, 25.1 Hz). NVIDIA's other Thor figures: 35.6 ms (deployment guide, same build, 2 cameras), ~44 ms FP8, 76.8 to 81 ms TensorRT bf16, 92 ms N1.6. Counterfactual stage: 3,000 encode + 15,000 uplink + 8,400 remote = 26,400 µs, 1 hop. 118 W (illustrative). Cumulative 17,600 µs."
                ),
                expert=(
                    'VLM backbone on-module, 13,600 µs (NVIDIA, N1.7, TRT + mixed NVFP4, MAXN). CF: 26,400 µs, 1 hop. Cum. 17,600.'
                ),
            ),
            active_regions=["gpu", "lpddr5x", "fan"],
            cf_regions=["wifi", "round-trip", "remote-gpu"],
            us=REASON_US, watts=118, cost=4,
            cf_us=ENCODE_US + ROUND_TRIP_US // 2 + REMOTE_REASON_US,
        ),
        dict(
            phase="act",
            label="The action head produces a chunk of joint targets",
            description=L(
                novice=(
                    "The second half of the model turns that understanding into movement. It does not produce one command. It produces a run of them, forty in a row, describing how every joint should move over the next moments. It starts from random noise and refines it in four passes until a smooth motion appears, a little like a sculptor roughing out a shape and then tidying it. NVIDIA measures 17 thousandths of a second for this half, and its whole model call, start to finish, at just under 40. The twin charges all of it: this stage is 26 thousandths of a second, the 17 plus the 9 of the call that NVIDIA's table does not assign to either half. It is more than half the time available and the longest stage in the loop. Just under 44 of the 50 are now used. In the other version of this trip, where the model lives on a far-away computer, the answer is still on its way back at this point and the deadline has already passed."
                ),
                plain=(
                    "The second half of the model, the action head, turns the backbone's output and the joint state into motion: a chunk of 40 future joint targets, produced by four denoising passes on the GPU. NVIDIA's figure for the action head is 17.2 ms and for the whole call 39.9 ms, so this stage is charged 26,300 µs: the action head plus the 9.1 ms of the call that NVIDIA does not attribute to either half. It is the longest stage, more than half the period. The running total is 43,900 of 50,000 µs. In the offloaded column the reply is still crossing the downlink: that ledger reaches 62,700 µs at this stage, past the period, and its deadline counter turns to 1."
                ),
                standard=(
                    "The honest cost of the idea, and the longest stage. The model's second part, the action head (System 1 in the GR00T N1 paper), takes the backbone's features and the joint state and produces an action chunk: 40 consecutive joint targets in GR00T N1.7, refined from noise in four denoising passes of a 32-layer diffusion transformer. NVIDIA's recipe gives the action head 17.2 ms on Thor, and the whole policy call 39.9 ms. The backbone and the action head add up to 30.8 ms; the other 9.1 ms is the rest of the call, which NVIDIA's guide says includes preprocessing and action decoding and does not break down. The twin does not drop it. This stage is charged 26,300 µs, so that the two inference stages sum to NVIDIA's 39.9 ms, and that makes it more than half the period. The twin's own sensing and checking stages are charged on top, which counts some preprocessing twice and errs against the loop. The on-robot total is 43,900 µs. The chunk matters for timing. Forty targets cover far more than one period, and NVIDIA's rollout default executes 16 of them per call, so the joint drives always hold targets a little into the future (how many a robot executes is the builder's choice; the twin's reading). Now read the offloaded column: 16,300 µs of remote inference, 15,000 µs of downlink and 1,000 µs to unpack put that ledger at 62,700 µs, past the 50,000 µs period. Its deadline counter turns to 1 here, having crossed the link twice. The robot's own counters still read zero."
                ),
                technical=(
                    "Action head (System 1): 32-layer diffusion transformer, 4 denoising steps, emits a 40-action chunk (N1.7). 26,300 µs, the unique max dwell: NVIDIA's 17.2 ms action head plus the 9.1 ms of its 39.9 ms E2E call that the table leaves unattributed (preprocessing, action decoding). Cumulative 43,900 µs, 112 W (illustrative). Counterfactual stage: 16,300 remote + 15,000 downlink + 1,000 decode = 32,300 µs; cumulative 62,700 µs > period; cfDeadlinesMissed = 1, cfNetworkHops = 2."
                ),
                expert=(
                    "Action head, 40-action chunk, 26,300 µs (17,200 + 9,100 unattributed of NVIDIA's E2E), max dwell, cum. 43,900. CF cum. 62,700: missed, 2 hops."
                ),
            ),
            active_regions=["gpu", "lpddr5x", "fan"],
            cf_regions=["remote-gpu", "round-trip", "wifi"],
            us=ACT_US, watts=112, cost=5,
            cf_us=REMOTE_ACT_US + ROUND_TRIP_US // 2 + DECODE_US,
        ),
        dict(
            phase="check",
            label="The real-time cores check the chunk",
            description=L(
                novice=(
                    "An AI model's answer is a suggestion, not an order. Before anything moves, ordinary hand-written software on the module's processor cores checks the proposed movements: is any joint being asked to bend further or faster than it can, would the robot lose its balance, would an arm pass through the robot's own body? Anything out of bounds is trimmed back. This takes two thousandths of a second and runs on the predictable part of the computer, not the AI chip. Just under 46 of the 50 are used."
                ),
                plain=(
                    "The model's output is checked before it is used. Conventional code on the real-time CPU cores clamps the targets to joint position, velocity and torque limits and hands them to the controller that keeps the robot balanced. It is deterministic software on the CPU, not on the GPU. 2,000 µs (illustrative); 45,900 of 50,000 used. This safety layer is general robotics practice and the twin's reading, not an NVIDIA specification."
                ),
                standard=(
                    "A learned policy proposes; conventional software disposes. On the real-time CPU cores, deterministic code clamps the targets to each joint's position, velocity and torque limits, checks for self-collision, and passes the result to the whole-body controller that keeps the robot balanced. The GPU is not involved, which is the point: this is the part of the loop whose timing has to be boring. The twin charges 2,000 µs (illustrative), for 45,900 µs in all. This division of labour is common robotics practice and is the twin's reading; NVIDIA does not specify it for the module."
                ),
                technical=(
                    "Deterministic limit clamp, self-collision check and hand-off to the whole-body controller on the RT CPU cores; no GPU. 2,000 µs (illustrative), cumulative 45,900 µs. The twin's reading of common practice."
                ),
                expert=(
                    'RT-core limit and collision check. 2,000 µs, cum. 45,900.'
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
                    "The checked movements go out to the motors over the same pair of wires the joint readings came in on. Each joint has its own small controller, which takes the target it is given and holds the motor to it thousands of times a second. The loop that began with the cameras has now ended at the motors, and every stage of it happened inside the robot. One thousandth of a second for this stage, just under 47 of 50 used. Deadlines missed: zero. Trips over a radio link: zero. Both zeros rest on NVIDIA's fastest published setup for this model; with its slower ones the first counter would not read zero."
                ),
                plain=(
                    "The first targets of the chunk are written to the CAN bus and the joint drives take them. Each drive runs its own fast inner loop to track the target, so the module sets where the joints should go and the drives get them there. The loop has closed: sensors, model, check and actuators, all on the robot. 1,000 µs (illustrative), 46,900 of 50,000 used. Deadlines missed 0, network hops 0. The zero for deadlines holds for NVIDIA's mixed NVFP4 build in MAXN, not for its slower published builds."
                ),
                standard=(
                    "The loop closes. A CPU core writes the first targets of the chunk to the CAN bus and the joint drives take them; each drive's own inner loop, running at kilohertz rates inside the drive, tracks the target until the next one arrives. The twin charges 1,000 µs (illustrative). The on-robot ledger stands at 46,900 µs against a 50,000 µs period, and both hero counters read zero: no stage ran past the deadline, and no stage lit a region on the far side of the gap in the drawing. The hop counter is zero whatever the model costs. The deadline counter is zero because the inference is NVIDIA's 39.9 ms, its mixed NVFP4 TensorRT build in MAXN; at NVIDIA's 44 ms FP8 figure it would read 1. The offloaded ledger stands at 65,700 µs."
                ),
                technical=(
                    "CPU writes chunk head to CAN; drives track at kHz in their own loops. 1,000 µs (illustrative), cumulative 46,900 µs of 50,000. deadlinesMissed = 0 (holds for NVIDIA's 39.9 ms mixed NVFP4 MAXN figure only), networkHopsInLoop = 0. Counterfactual cumulative 65,700 µs."
                ),
                expert=(
                    'Targets out on CAN. 1,000 µs, cum. 46,900 / 50,000. 0 misses, 0 hops. CF 65,700.'
                ),
            ),
            active_regions=["cpu", "can", "actuators"],
            cf_regions=["cpu", "can", "actuators"],
            us=1_000, watts=50, cost=2,
        ),
    ]


_SLACK = dict(
    phase="slack",
    label="Slack: the margin before the next tick",
    description=L(
        novice=(
            "About three thousandths of a second are left over before the next tick. That spare time is the margin: if a stage runs a little long one time, the margin absorbs it. It is not much, and a real robot builder would want to know how often it runs out. Add up all eight stages and you get exactly fifty thousandths of a second, with nothing unaccounted for. Over this one trip the module used about five joules of energy, an average of roughly 102 watts. Turn the module's power limit down to save battery and the AI steps take longer, so the robot must loop more slowly. NVIDIA measured its model time in the computer's fastest power setting, which it does not recommend for long heavy work, so a careful builder would expect less margin than this. Meanwhile the version with the far-away computer finished almost sixteen thousandths of a second late, after two trips over the radio."
        ),
        plain=(
            "What is left of the period is slack: 3,100 µs, the margin that absorbs a stage running long. The eight stages sum to exactly 50,000 µs. Energy for the cycle is 5.0771 joules, an average of about 102 W, inside NVIDIA's 130 W ceiling (stage watts illustrative). A lower power cap stretches inference and lowers the rate the loop can hold; the table beside the counters works that out with a simple model of the twin's own. NVIDIA's real power modes (MAXN, 120W, 90W and 70W) work differently, by capping clocks and switching off cores, and NVIDIA's 39.9 ms was measured in MAXN. The offloaded ledger ended at 65,700 µs: two hops, 15,700 µs late."
        ),
        standard=(
            "The remainder of the period is slack: 3,100 µs, derived as the period minus the work, not chosen. It is the margin that absorbs a stage running long, and six percent is thin; a builder who wanted more would shorten the model or lengthen the period. The ledger closes exactly: eight durations, 50,000 µs. The energy ledger closes too: 5,077,100 µJ this cycle, an average of 101.54 W, inside NVIDIA's 40 to 130 W range (the per-stage watts are illustrative). That is the second lesson. Cap the module lower to spare the battery and the same joules take longer, so the highest rate the loop can hold falls; the power table shows the twin's arithmetic for it. The table's model is the twin's and NVIDIA's documentation contradicts it in one row. Jetson Linux ships four modes for the T5000: MAXN, 120W (the default), 90W and 70W. They cap clock frequencies and take cores offline. The 120W mode limits the GPU to 1,386 MHz against 1,575 MHz in MAXN, so GPU-bound inference would be slower in the default mode than in MAXN, where the twin's model shows no change. NVIDIA measured the 39.9 ms in MAXN with clocks pinned, and calls MAXN experimental and advises against long heavy workloads in it; with 3,100 µs of slack, the default 120W mode could cost the 20 Hz loop its deadline. The offloaded ledger finished at 65,700 µs, 15,700 µs late after two hops. It would fit only if the round trip were 14,300 µs or less."
        ),
        technical=(
            "Slack = period - work = 3,100 µs (6.2%), derived. Sum of durations = 50,000 µs exactly. Energy 5,077,100 µJ, average 101.54 W (stage watts illustrative; envelope 40-130 W, NVIDIA). Cap table is the twin's model; NVIDIA's nvpmodel modes (MAXN, 120W default, 90W, 70W) cap clocks and cores: 120W holds the GPU to 1,386 MHz vs 1,575 MHz in MAXN, which the model does not show, and the 39.9 ms is a MAXN measurement. Counterfactual: 65,700 µs, 2 hops, 15,700 µs overrun; break-even round trip 14,300 µs."
        ),
        expert=(
            'Slack 3,100 µs, derived. Σ = 50,000 µs. 5.0771 J, 101.54 W avg. CF +15,700 µs, 2 hops; break-even RTT 14,300 µs.'
        ),
    ),
    active_regions=["power-tree", "battery"],
    cf_regions=["power-tree", "battery"],
    watts=42, cost=2,
)


# --- pure arithmetic --------------------------------------------------------

def work_us() -> int:
    """Microseconds of work in one on-robot cycle, slack excluded."""
    return sum(s["us"] for s in _work_stages())


def onboard_inference_us() -> int:
    return sum(s["us"] for s in _work_stages() if s["phase"] in INFERENCE_PHASES)


def remote_inference_us() -> int:
    return REMOTE_REASON_US + REMOTE_ACT_US


def offloaded_total_us(round_trip_us: int = ROUND_TRIP_US) -> int:
    """The same cycle with inference on a remote GPU ``round_trip_us`` away.

    Everything that is not inference stays on the robot and costs what it
    costs there; the two inference stages are replaced by compressing the
    images, the round trip, the remote GPU's time, and unpacking the reply.
    """
    return (
        work_us()
        - onboard_inference_us()
        + remote_inference_us()
        + ENCODE_US
        + DECODE_US
        + round_trip_us
    )


def break_even_round_trip_us() -> int:
    """The longest round trip at which the offloaded cycle still fits."""
    return PERIOD_US - offloaded_total_us(0)


def missed(cumulative_us: int, period_us: int = PERIOD_US) -> int:
    """1 if a running total has passed the period, else 0."""
    return 1 if cumulative_us > period_us else 0


def network_hops(region_ids: list[str]) -> int:
    """1 if a stage lights a ``network``-kind region of the anatomy: the
    stage crosses the wireless link once."""
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    return 1 if any(kinds[rid] == "network" for rid in region_ids) else 0


def _ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def work_us_at_cap(cap_watts: int) -> int:
    """Work per cycle under a module power cap: the twin's illustrative
    model. A stage that draws no more than the cap is unchanged; a stage
    that draws more is slowed so that it spends the same energy at the cap
    (``t' = t x watts / cap``, rounded up). Real clocks, voltages and
    kernels are not this tidy."""
    total = 0
    for s in _work_stages():
        if s["watts"] > cap_watts:
            total += _ceil_div(s["us"] * s["watts"], cap_watts)
        else:
            total += s["us"]
    return total


def power_modes() -> list[PowerModeRow]:
    rows = []
    for cap in POWER_CAPS_W:
        w = work_us_at_cap(cap)
        rows.append(
            PowerModeRow(
                cap_watts=cap,
                work_us=w,
                fits_period=w <= PERIOD_US,
                max_rate_hz=round(1_000_000 / w, 2),
                source=_CAP_SOURCES.get(
                    cap, "illustrative cap (bottom of NVIDIA's range; no stock mode)"
                ),
            )
        )
    return rows


def close_ledger(work_stages: list[dict]) -> list[dict]:
    """The work stages plus the slack, derived so the durations sum to the
    period. The counterfactual has no slack to give: its last stage is 0."""
    stages = list(work_stages)
    slack = PERIOD_US - sum(s["us"] for s in stages)
    stages.append(dict(_SLACK, us=slack, cf_us=0))
    return stages


def _ledger() -> list[dict]:
    """All eight stages of the default cycle."""
    return close_ledger(_work_stages())


def run_ledger(ledger: list[dict]) -> list[LoopState]:
    """Both ledgers run over a list of stages: the running totals, the two
    computed counters and the energy sum. ``simulate()`` is this over the
    default stages; the ``developer-engine`` scenario is this over its own."""
    states: list[LoopState] = []
    elapsed = 0
    energy = 0
    hops = 0
    cf_elapsed = 0
    cf_hops = 0
    for i, s in enumerate(ledger):
        cumulative = elapsed + s["us"]
        energy += s["watts"] * s["us"]
        hops += network_hops(s["active_regions"])
        cf_us = s.get("cf_us", s["us"])
        cf_elapsed += cf_us
        cf_hops += network_hops(s["cf_regions"])
        states.append(
            LoopState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                elapsed_us=elapsed,
                duration_us=s["us"],
                cumulative_us=cumulative,
                slack_us=max(PERIOD_US - cumulative, 0),
                deadlines_missed=missed(cumulative),
                network_hops_in_loop=hops,
                module_watts=s["watts"],
                energy_uj=energy,
                cf_duration_us=cf_us,
                cf_cumulative_us=cf_elapsed,
                cf_overrun_us=max(cf_elapsed - PERIOD_US, 0),
                cf_deadlines_missed=missed(cf_elapsed),
                cf_network_hops=cf_hops,
                cycle_cost=s["cost"],
            )
        )
        elapsed = cumulative
    return states


def simulate() -> list[LoopState]:
    """One control cycle as pure data, with both ledgers run over it."""
    return run_ledger(_ledger())


def arithmetic() -> LoopArithmetic:
    """The sums behind the trace, for the UI and the tests."""
    trace = simulate()
    energy = trace[-1].energy_uj
    total = offloaded_total_us()
    return LoopArithmetic(
        period_us=PERIOD_US,
        rate_hz=1_000_000 / PERIOD_US,
        work_us=work_us(),
        slack_us=PERIOD_US - work_us(),
        onboard_inference_us=onboard_inference_us(),
        remote_inference_us=remote_inference_us(),
        codec_us=ENCODE_US + DECODE_US,
        round_trip_us=ROUND_TRIP_US,
        offloaded_total_us=total,
        offloaded_overrun_us=max(total - PERIOD_US, 0),
        break_even_round_trip_us=break_even_round_trip_us(),
        energy_per_cycle_uj=energy,
        average_watts=round(energy / PERIOD_US, 2),
        envelope_min_watts=ENVELOPE_MIN_W,
        envelope_max_watts=ENVELOPE_MAX_W,
        actions_per_chunk=ACTIONS_PER_CHUNK,
        power_modes=power_modes(),
    )
