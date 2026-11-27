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

The 41 ms of on-board inference and its split (about 15 ms of backbone,
26 ms of action head) follow the FlashRT project's published GR00T N1.6
timings on Jetson AGX Thor, an independent engine, not NVIDIA's stack.
NVIDIA's own figures for the same hardware are different and the copy
states them: 92 ms for N1.6 with TensorRT, 35.6 ms for N1.7 with TensorRT
and mixed NVFP4.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import LoopArithmetic, LoopState, PowerModeRow

#: The loop period in microseconds: 20 Hz. Illustrative.
PERIOD_US = 50_000

#: A vision-language-action model emits a short run of future joint targets
#: per inference; 16 is the chunk length in the GR00T N1 paper.
ACTIONS_PER_CHUNK = 16

#: NVIDIA's module power range for the T5000, in watts.
ENVELOPE_MIN_W = 40
ENVELOPE_MAX_W = 130

#: The counterfactual's remote inference time: 13 ms, rounded from the same
#: independent measurement on a desktop RTX 5090 (12.53 ms at an action
#: horizon of 16, 13.08 ms at 50). No stage breakdown is published for the
#: RTX 5090, so it is split in the proportion of the on-board stages
#: (15 : 26). Illustrative split.
REMOTE_REASON_US = 4_800
REMOTE_ACT_US = 8_200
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
            us=15_000, watts=118, cost=4,
            cf_us=ENCODE_US + ROUND_TRIP_US // 2 + REMOTE_REASON_US,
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
            us=26_000, watts=112, cost=5,
            cf_us=REMOTE_ACT_US + ROUND_TRIP_US // 2 + DECODE_US,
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


_SLACK = dict(
    phase="slack",
    label="Slack: the margin before the next tick",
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


def _ledger() -> list[dict]:
    """All eight stages, the slack derived so the durations sum to the
    period. The counterfactual has no slack to give: its last stage is 0."""
    stages = _work_stages()
    slack = PERIOD_US - sum(s["us"] for s in stages)
    stages.append(dict(_SLACK, us=slack, cf_us=0))
    return stages


def simulate() -> list[LoopState]:
    """One control cycle as pure data, with both ledgers run over it."""
    states: list[LoopState] = []
    elapsed = 0
    energy = 0
    hops = 0
    cf_elapsed = 0
    cf_hops = 0
    for i, s in enumerate(_ledger()):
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
