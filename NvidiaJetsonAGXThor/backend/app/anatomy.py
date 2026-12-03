"""Robot-and-module map for the NVIDIA Jetson AGX Thor twin, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 64 coordinate space that the frontend renders as SVG.
Geometry is stylized: a mental model of where a control cycle goes, not a
board layout (project scope guardrail).

The drawing is read left to right and it makes the twin's argument in
space. On the left is the robot's body: cameras and joint sensors at the
top, joint drives below them, the battery at the bottom. Next comes the
carrier board, with the two ways signals reach the module (the QSFP28 cage
for cameras over Ethernet, the CAN bus for joints). In the middle is the
Jetson T5000 module, where the GPU is the largest block and the memory
strip spans both the GPU and the CPU, because the two share it. Then the
Wi-Fi radio, the last thing on the robot. Then a gap, and to the right of
the gap the things that are not on the robot: the wireless round trip and a
remote GPU server. The loop's stages light regions on the left of that gap
and nothing on the right of it. ``tests/test_anatomy.py`` pins the gap and
``tests/test_engine.py`` pins that the trace never crosses it.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, BoardRegion, RobotAnatomy, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_JETSON_AGX_ORIN_DEVKIT = Photo(
    url="/photos/jetson-agx-orin-devkit-1600.webp",
    caption=(
        "Not Thor: the Jetson AGX Orin Developer Kit, the generation before, "
        "with its box. The module with the processor, GPU and memory is "
        "inside, under the finned heatsink. No openly licensed photograph of "
        "the Jetson AGX Thor kit was found."
    ),
    credit="Auledas · CC BY 4.0 · Wikimedia Commons",
)

ANATOMY = RobotAnatomy(
    id="jetson-agx-thor",
    name="NVIDIA Jetson AGX Thor · Jetson T5000 module",
    vendor="NVIDIA",
    form_factor=(
        "Developer kit, 243.19 x 112.40 x 56.88 mm with carrier board, "
        "module and heatsink (NVIDIA)"
    ),
    generation="Jetson Thor (T5000), Blackwell GPU, JetPack 7",
    year=2025,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is the computer that goes inside a robot. NVIDIA calls it "
            "Jetson AGX Thor: a module about the size of a paperback, the "
            "Jetson T5000, which the developer kit puts on a board with "
            "sockets and a fan. A robot works in a loop. It looks at "
            "the world through its cameras and feels where its joints are, "
            "decides what to do, and moves. Then it does it again, many "
            "times a second. Each trip round the loop has a deadline: if "
            "the decision arrives late, the robot is acting on an old "
            "picture of the world. The deciding is done by a large AI "
            "model, and the point of this module is that the model runs "
            "here, on the robot, so nothing in the loop waits for a radio "
            "link. The drawing shows the robot's body on the left, the "
            "module in the middle, and on the far right, past a gap, a "
            "remote computer that the loop never uses. The module may draw "
            "between 40 and 130 watts (NVIDIA's figures), which matters on "
            "a machine that carries its own battery."
        ),
        plain=(
            "Jetson AGX Thor is NVIDIA's robotics computer: the Jetson "
            "T5000 module on a carrier board, sold as a developer kit since "
            "August 2025. The module has a Blackwell GPU, 14 Arm "
            "Neoverse-V3AE CPU cores and 128 GB of memory that the two "
            "share, inside a power range of 40 to 130 W (NVIDIA). A robot "
            "runs a control loop: sensors in, a model decides, commands "
            "out, on a fixed period with a deadline. The model here is a "
            "vision-language-action model (VLA), which takes camera images "
            "and an instruction and produces joint targets. This twin "
            "follows one cycle of that loop as a time ledger whose stages "
            "add up exactly to the period. Every stage runs on the robot. "
            "The same cycle with the model moved to a faster remote GPU is "
            "computed beside it, and it misses the deadline, because the "
            "wireless round trip costs more than the faster GPU saves."
        ),
        standard=(
            "The NVIDIA Jetson AGX Thor developer kit carries the Jetson "
            "T5000 module: a 2,560-core Blackwell GPU, 14 Arm "
            "Neoverse-V3AE cores, and 128 GB of LPDDR5X that the CPU and "
            "GPU share, in a module power range of 40 to 130 W (NVIDIA's "
            "figures; generally available since August 25, 2025). It is "
            "built to run a robot's control loop on the robot. One cycle "
            "of that loop is the subject here: camera frames and joint "
            "state arrive, fixed-function vision engines prepare them, a "
            "vision-language-action model (VLA) runs on the GPU in two "
            "parts, the real-time CPU cores check the result, and joint "
            "targets leave on the CAN bus. The stages are a ledger in "
            "microseconds that sums exactly to the loop period, and two "
            "counters exist to be zero: deadlines missed, and network hops "
            "in the loop. Both are computed. Beside the real ledger the "
            "twin runs the same cycle with inference offloaded to a faster "
            "GPU over a wireless link; that one takes two hops and misses "
            "the deadline. The drawing puts everything the loop touches to "
            "the left of a gap and the remote GPU to the right of it. The "
            "period, the stage times and the watts are illustrative; the "
            "inference time follows an independent developer's published "
            "measurement made with his own engine, and NVIDIA's own "
            "figures for the same hardware differ (they are given on the "
            "GPU block and in the trace)."
        ),
        technical=(
            "Jetson AGX Thor (T5000): 2,560-core Blackwell GPU, 96 "
            "tensor cores, 14x Neoverse-V3AE at 2.6 GHz, 128 GB LPDDR5X at "
            "273 GB/s, 40-130 W, 2,070 sparse FP4 TFLOPS (NVIDIA). Dev kit "
            "I/O: QSFP28 (4x 25 GbE), 5 GbE, 2x CAN, M.2 NVMe, Wi-Fi 6E. "
            "JetPack 7 (7.2.2 current), kernel 6.8, preemptible real-time "
            "kernel; nvpmodel modes MAXN, 120W (default), 90W, 70W. Trace: "
            "one 50,000 us control cycle (20 Hz, illustrative) as an "
            "integer ledger: tick, sense, ingest, reason, act, check, "
            "actuate, slack. Asserted: stage durations sum to the period "
            "exactly; deadlinesMissed = 0 and networkHopsInLoop = 0, both "
            "computed (running total versus period; stages lighting a "
            "network-kind region); the offloaded counterfactual takes 2 "
            "hops and overruns; it fits only below a computed break-even "
            "round trip. Energy is integer microjoules; average power "
            "stays inside 130 W."
        ),
        expert=(
            "T5000: Blackwell 2,560 cores, 14x V3AE, 128 GB unified, "
            "40-130 W. One 50 ms VLA cycle as an exact us ledger; "
            "deadlinesMissed = 0, networkHopsInLoop = 0, computed. "
            "Offloaded counterfactual: 2 hops, overruns."
        ),
    ),
    regions=[
        # --- the robot's body ------------------------------------------
        BoardRegion(
            id="cameras", kind="sensor", label="Cameras", tile="robot",
            x=2, y=4, w=16, h=12,
            description=(
                "The robot's cameras. In this twin they are Ethernet "
                "cameras that reach the module through Holoscan Sensor "
                "Bridge (HSB), NVIDIA's scheme for carrying sensor data "
                "over Ethernet; NVIDIA says the module supports up to 20 "
                "cameras over HSB, or up to 6 over 16 lanes of MIPI CSI-2 "
                "(the short-reach camera interface found in phones). The "
                "camera count, resolution and frame rate of the robot drawn "
                "here are illustrative."
            ),
        ),
        BoardRegion(
            id="proprio", kind="sensor", label="Joint sensors · IMU",
            tile="robot", x=2, y=18, w=16, h=10,
            description=(
                "Proprioception: the robot's sense of its own body. Each "
                "joint reports its angle, speed and motor current, and an "
                "inertial measurement unit (IMU) reports which way is down "
                "and how the body is turning. The model needs this "
                "alongside the camera images, because the same picture "
                "calls for a different move depending on where the arm "
                "already is. The readings arrive on the CAN bus."
            ),
        ),
        BoardRegion(
            id="actuators", kind="actuator", label="Joint drives",
            tile="robot", x=2, y=30, w=16, h=14,
            description=(
                "The joint drives: a motor, a gearbox and a small "
                "controller at each joint. Each drive runs its own fast "
                "inner loop, typically thousands of times a second, holding "
                "the joint at the target it was last given. That inner "
                "loop is in the drive, not on the Jetson module; the module "
                "sends targets, and the drives track them. This split is "
                "general robotics practice and the twin's reading, not an "
                "NVIDIA specification."
            ),
        ),
        BoardRegion(
            id="battery", kind="power", label="Robot battery", tile="robot",
            x=2, y=48, w=16, h=12,
            description=(
                "The robot's battery pack. It feeds the motors and the "
                "computer from the same store, so every watt the module "
                "draws is a watt the legs do not get. No capacity is given "
                "here because none is published for a generic robot; the "
                "twin counts the energy the module draws in one cycle and "
                "leaves the pack size out."
            ),
        ),
        # --- the carrier board -----------------------------------------
        BoardRegion(
            id="sensor-bridge", kind="sensorlink", label="QSFP28 · 4× 25 GbE",
            tile="carrier", x=22, y=4, w=16, h=12,
            description=(
                "The developer kit's QSFP28 cage, which carries four 25 "
                "gigabit Ethernet lanes (NVIDIA). This is a wired link "
                "inside the robot, a few centimetres to a metre of cable "
                "from each camera, and it is how Holoscan Sensor Bridge "
                "cameras reach the module. NVIDIA describes camera over "
                "Ethernet as streaming sensor data directly into GPU "
                "memory. It is Ethernet, but it is not a network hop in the "
                "sense this twin counts: nothing on it leaves the robot."
            ),
        ),
        BoardRegion(
            id="can", kind="fieldbus", label="CAN bus", tile="carrier",
            x=22, y=18, w=16, h=26,
            description=(
                "CAN (Controller Area Network), the two-wire bus that cars "
                "and robots use to talk to motor controllers. The "
                "developer kit has two CAN headers (NVIDIA). It is drawn "
                "spanning both the joint sensors and the joint drives "
                "because it carries traffic both ways: joint state in at "
                "the start of the cycle, joint targets out at the end. "
                "Many robots use EtherCAT, an Ethernet-based fieldbus, for "
                "the same job; the twin draws CAN because the kit has it."
            ),
        ),
        BoardRegion(
            id="nvme", kind="storage", label="NVMe", tile="carrier",
            x=22, y=48, w=7, h=12,
            description=(
                "A 1 TB NVMe solid-state drive in an M.2 slot, included "
                "with the developer kit (NVIDIA). The model's weights live "
                "here when the robot is off and are read into memory once, "
                "at start-up. The drive is not lit in any stage of the "
                "cycle: a control loop that touched storage would inherit "
                "storage's worst-case latency."
            ),
        ),
        BoardRegion(
            id="fan", kind="cooling", label="Fan", tile="carrier",
            x=31, y=48, w=7, h=12,
            description=(
                "The developer kit's fan and heatsink. In this twin the "
                "fan is lit during the two inference stages, when the "
                "module draws over 100 W (illustrative). Heat is the "
                "practical ceiling on the power mode a robot can run: "
                "130 W of heat has to leave a sealed torso somehow."
            ),
        ),
        # --- the Jetson T5000 module -----------------------------------
        BoardRegion(
            id="gpu", kind="gpu", label="Blackwell GPU", tile="module",
            photo=PHOTO_JETSON_AGX_ORIN_DEVKIT,
            x=42, y=4, w=32, h=20,
            description=(
                "The module's GPU: 2,560 cores of NVIDIA's Blackwell "
                "architecture with 96 tensor cores, rated by NVIDIA at up "
                "to 2,070 TFLOPS in sparse FP4 (a 4-bit floating-point "
                "format; the dense FP4 figure NVIDIA lists is 1,035). It "
                "runs both halves of the vision-language-action model. It "
                "is the largest block on the module because inference is "
                "the largest share of the cycle: 41 of 50 milliseconds in "
                "this twin. That 41 ms is an independent engine's figure "
                "(FlashRT, GR00T N1.6). NVIDIA's own Isaac-GR00T "
                "repository reports 92 ms for N1.6 on Jetson AGX Thor with "
                "TensorRT, and 35.6 ms (about 28 Hz) for the current N1.7 "
                "with TensorRT and mixed NVFP4 in MAXN. "
                "NVIDIA's Multi-Instance GPU feature can split "
                "it into isolated slices so that a second model does not "
                "disturb the control model's timing. Why inference takes "
                "the time it does is the subject of the GPU twin."
            ),
        ),
        BoardRegion(
            id="pva", kind="vision", label="Vision engines", tile="module",
            x=42, y=26, w=12, h=8,
            description=(
                "The fixed-function vision hardware: the Programmable "
                "Vision Accelerator (PVA v3.0), an optical flow "
                "accelerator, and video encoders and decoders (NVIDIA). "
                "They debayer, resize and normalize camera frames into the "
                "form the model expects without spending GPU time on it. "
                "Fixed-function means the block does one job in a known "
                "time, which is what a loop with a deadline wants."
            ),
        ),
        BoardRegion(
            id="cpu", kind="cpu", label="14 Arm cores · real-time",
            tile="module", x=56, y=26, w=18, h=8,
            description=(
                "Fourteen Arm Neoverse-V3AE cores at up to 2.6 GHz "
                "(NVIDIA); the AE suffix is Arm's automotive-enhanced "
                "line. JetPack 7 offers a preemptible real-time kernel, "
                "which bounds how late a scheduled task can start. In this "
                "twin the cores start the cycle on a timer, read the CAN "
                "bus, check the model's output against joint limits, and "
                "write the commands. They do the parts of the loop that "
                "must be predictable; the GPU does the part that is large. "
                "The DellPowerEdgeXR8720t twin is another edge machine "
                "ruled by a clock."
            ),
        ),
        BoardRegion(
            id="lpddr5x", kind="memory", label="128 GB LPDDR5X · shared",
            tile="module", x=42, y=36, w=32, h=8,
            description=(
                "128 GB of LPDDR5X memory with 273 GB/s of bandwidth "
                "(NVIDIA), shared by the CPU and the GPU. It is drawn "
                "spanning both because there is one pool: a camera frame "
                "placed in memory by the vision engines is read by the GPU "
                "where it lies, with no copy across a bus. The capacity is "
                "what lets a multi-billion-parameter model, its camera "
                "buffers and a second model stay resident together."
            ),
        ),
        BoardRegion(
            id="power-tree", kind="power", label="Power modes · 40–130 W",
            tile="module", x=42, y=48, w=32, h=12,
            description=(
                "The module's power management. NVIDIA gives the T5000 a "
                "range of 40 to 130 W, and Jetson Linux selects a mode "
                "with the nvpmodel tool. NVIDIA's developer guide lists "
                "four stock modes for the T5000: MAXN (unconstrained, no "
                "power budget), 120W (the default), 90W and 70W; the last "
                "two arrived after JetPack 7.0. A mode caps clock "
                "frequencies and takes cores offline: 120W holds the GPU "
                "to 1,386 MHz against 1,575 MHz in MAXN, and 90W and 70W "
                "run 12 of the 14 CPU cores and 6 of the GPU's 10 "
                "processing clusters. NVIDIA calls MAXN experimental and "
                "advises against long heavy workloads in it. The twin "
                "does not model any of that. It computes the trade with a "
                "simple stated model of its own, the same joules at fewer "
                "watts take proportionally longer, which understates the "
                "cost of the 120W mode for GPU-bound work."
            ),
        ),
        # --- the radio: the last thing on the robot ----------------------
        BoardRegion(
            id="wifi", kind="radio", label="Wi-Fi 6E", tile="radio",
            x=78, y=4, w=5, h=40,
            description=(
                "The developer kit's Wi-Fi 6E and Bluetooth card in an M.2 "
                "Key E slot (NVIDIA). A robot uses it for instructions, "
                "logs, software updates and fleet management, all of which "
                "can wait. It is drawn as the last thing before the gap, "
                "and no stage of the control cycle lights it. Managing a "
                "fleet of machines like this one over that link is the "
                "subject of the DellNativeEdge twin."
            ),
        ),
        # --- off the robot -----------------------------------------------
        BoardRegion(
            id="round-trip", kind="network", label="Wireless round trip",
            tile="offboard", x=88, y=4, w=10, h=18,
            description=(
                "The path a request would take to a computer that is not "
                "on the robot: radio, access point, switch, server, and "
                "back. The twin's counterfactual uses a 30 ms round trip, "
                "an illustrative figure for a good wireless link, plus 4 ms "
                "to compress and decompress the images. Real links also "
                "vary from one packet to the next and sometimes drop out; "
                "the counterfactual is generous and uses a fixed figure. "
                "This region is never lit by the real trace."
            ),
        ),
        BoardRegion(
            id="remote-gpu", kind="offboard", label="Remote GPU server",
            tile="offboard", x=88, y=26, w=10, h=18,
            description=(
                "A GPU server somewhere else. It is faster than the module: "
                "an independent developer's post on NVIDIA's developer "
                "forum gives GR00T N1.6 76 to 80 Hz (13.08 and 12.53 ms) "
                "on a desktop RTX 5090 against 22 to 24 Hz (45 and 41 ms) "
                "on Jetson AGX Thor, using his own engine, and the "
                "twin's counterfactual gives the remote GPU 13 ms where the "
                "module takes 41. NVIDIA's own table for N1.6 with "
                "TensorRT has the same ratio at slower speeds: 31 ms on an "
                "RTX 5090, 92 ms on Thor. The counterfactual still misses the "
                "deadline, because the round trip costs more than the "
                "faster GPU saves. On a wired tether with a 2 ms round trip "
                "it would win; a robot that walks is not on a tether. The "
                "DellProMaxPlus twin keeps inference on the device for a "
                "different reason, privacy; here the reason is a deadline."
            ),
        ),
    ],
    stats=[
        Stat(label="Module", value="Jetson T5000 (developer kit: Jetson AGX Thor)"),
        Stat(label="GPU (NVIDIA)", value="2,560-core Blackwell, 96 tensor cores, up to 1.57 GHz"),
        Stat(label="AI compute (NVIDIA's rating)", value="2,070 TFLOPS sparse FP4 · 1,035 dense FP4"),
        Stat(label="CPU (NVIDIA)", value="14× Arm Neoverse-V3AE, up to 2.6 GHz"),
        Stat(label="Memory (NVIDIA)", value="128 GB LPDDR5X, 273 GB/s, shared by CPU and GPU"),
        Stat(label="Module power (NVIDIA)", value="40–130 W, configurable"),
        Stat(label="Sensor inputs (NVIDIA)", value="QSFP28 4× 25 GbE (Holoscan Sensor Bridge) · 16-lane MIPI CSI-2"),
        Stat(label="Control I/O on the kit (NVIDIA)", value="2× CAN headers · 5 GbE RJ45 · USB"),
        Stat(label="Software (NVIDIA)", value="JetPack 7 (7.2.2 current, November 2026) · Linux 6.8 · Ubuntu 24.04 · preemptible real-time kernel"),
        Stat(label="Stock power modes (NVIDIA)", value="MAXN · 120W (default) · 90W · 70W"),
        Stat(label="Loop in this twin (illustrative)", value="20 Hz: 50,000 µs period, 41,000 µs of inference"),
        Stat(label="Inference time used (independent engine)", value="GR00T N1.6: 41 ms on Thor, FlashRT, action horizon 16"),
        Stat(label="NVIDIA's own VLA timing on Thor", value="GR00T N1.6: 92 ms (TensorRT) · N1.7: 35.6 ms (TensorRT + mixed NVFP4, MAXN)"),
        Stat(label="Price and availability (NVIDIA)", value="$3,499 developer kit · generally available August 25, 2025"),
        Stat(label="Family since", value="T4000 (January 2026) · T3000 and T2000 announced for Q1 2027"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA developer blog, August 25, 2025 — Introducing NVIDIA Jetson Thor (T5000 specifications, developer kit I/O, JetPack 7, benchmark table). Read as raw page text, November 27, 2026.",
            url="https://developer.nvidia.com/blog/introducing-nvidia-jetson-thor-the-ultimate-platform-for-physical-ai/",
        ),
        SourceLink(
            label="NVIDIA newsroom, August 25, 2025 — Jetson Thor now available ($3,499 developer kit, 130 W, named adopters). Read as raw page text, November 27, 2026.",
            url="https://nvidianews.nvidia.com/news/nvidia-blackwell-powered-jetson-thor-now-available-accelerating-the-age-of-general-robotics",
        ),
        SourceLink(
            label="NVIDIA blog, July 15, 2026 — new Jetson Thor computers (T3000 and T2000 for Q1 2027; emulation on the developer kit; companies building on Jetson AGX Thor). Read as raw page text, November 27, 2026.",
            url="https://blogs.nvidia.com/blog/2026/07/15/jetson-thor-robotics-edge-ai-agent/",
        ),
        SourceLink(
            label="NVIDIA developer blog, January 5, 2026 — Jetson T4000 and JetPack 7.1 (the 64 GB, 40–70 W sibling; same form factor and pin compatibility as the T5000). Read as raw page text, November 27, 2026.",
            url="https://developer.nvidia.com/blog/accelerate-ai-inference-for-edge-and-robotics-with-nvidia-jetson-t4000-and-nvidia-jetpack-7-1",
        ),
        SourceLink(
            label="arXiv 2503.14734 — GR00T N1: An Open Foundation Model for Generalist Humanoid Robots (System 2 backbone and System 1 action head, action horizon 16, four denoising steps). Read as PDF text, November 27, 2026.",
            url="https://arxiv.org/abs/2503.14734",
        ),
        SourceLink(
            label="NVIDIA developer forum, May 2, 2026 — real-time inference on Thor and RTX (an independent developer's figures from his own engine: GR00T N1.6 at 41–45 ms on Jetson AGX Thor, 12.53–13.08 ms on an RTX 5090). Read as raw post text, November 27, 2026.",
            url="https://forums.developer.nvidia.com/t/real-time-inference-on-thor-rtx-pi0-5-gr00t-n1-6-1-7-thor-23-hz-rtx-5090-50-80hz/368788",
        ),
        SourceLink(
            label="RidgeRun wiki — Jetson AGX Thor, JetPack 7.0, tuning power (MAXN and 120W, default 120W; superseded by NVIDIA's later four-mode table). Read as raw page text, November 27, 2026.",
            url="https://developer.ridgerun.com/wiki/index.php/NVIDIA_Jetson_AGX_Thor/JetPack_7.0/Performance_Tuning/Tuning_Power",
        ),
        SourceLink(
            label="NVIDIA — Jetson Thor product page (T5000 and T4000 specification table, developer kit I/O). Read as raw page text, November 27, 2026.",
            url="https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-thor/",
        ),
        SourceLink(
            label="NVIDIA Jetson Linux Developer Guide r39.2 — Jetson Thor power, Supported Modes and Power Efficiency (T5000 nvpmodel modes MAXN, 120W default, 90W, 70W, with clock and core limits). Read as raw page text, November 27, 2026.",
            url="https://docs.nvidia.com/jetson/archives/r39.2/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonThor.html",
        ),
        SourceLink(
            label="NVIDIA Isaac-GR00T repository, main branch README — GR00T N1.7 (about 28 Hz on Jetson AGX Thor with TensorRT; action horizon 40; JetPack 7.2). Read as raw Markdown, November 27, 2026.",
            url="https://github.com/NVIDIA/Isaac-GR00T/blob/main/README.md",
        ),
        SourceLink(
            label="NVIDIA Isaac-GR00T repository, main branch deployment guide — N1.7 benchmark table (AGX Thor in MAXN: 76.8 ms TensorRT, 35.6 ms TensorRT with mixed NVFP4). Read as raw Markdown, November 27, 2026.",
            url="https://github.com/NVIDIA/Isaac-GR00T/blob/main/scripts/deployment/README.md",
        ),
        SourceLink(
            label="NVIDIA Isaac-GR00T repository, n1d6 branch deployment guide — N1.6 timing table (Thor with TensorRT: backbone 38 ms, action head 49 ms, 92 ms end to end; RTX 5090: 31 ms). Read as raw Markdown, November 27, 2026.",
            url="https://github.com/NVIDIA/Isaac-GR00T/blob/n1d6/scripts/deployment/README.md",
        ),
        SourceLink(
            label="FlashRT project, Thor examples README — the forum poster's engine: GR00T N1.6 stage breakdown on Jetson AGX Thor (6.0 ms vision encoder, 8.8 ms language model, 26 ms action head, 41 ms at action horizon 16). Read as raw Markdown, November 27, 2026.",
            url="https://github.com/flashrt-project/FlashRT/blob/main/examples/thor/README.md",
        ),
        SourceLink(
            label="NVIDIA JetPack downloads page — current release JetPack 7.2.2 with Jetson Linux 39.2.2. Read as raw page text, November 27, 2026.",
            url="https://developer.nvidia.com/embedded/jetpack/downloads",
        ),
    ],
)


LOOP_INTRO_TITLE = L(
    novice="One trip round a robot's loop, and why it never leaves the robot",
    plain="One control cycle on the robot, stage by stage",
    standard="One control cycle: the loop closes on the robot",
    technical="Jetson AGX Thor loop trace: a 50,000 µs ledger",
    expert="Thor control-cycle ledger",
)

LOOP_INTRO = L(
    novice=(
        "A robot looks, decides and moves, over and over, twenty times a "
        "second in this example. Follow one of those trips. It lasts fifty "
        "thousandths of a second, and every stage takes a share of that "
        "time: getting the camera pictures in, running the AI model that "
        "decides what to do, checking the answer is safe, and sending it to "
        "the motors. The shares add up to exactly the time available. Watch "
        "two counters that stay at zero: deadlines missed, and trips over a "
        "radio link. Beside them the page works out what would happen if "
        "the AI model ran on a faster computer somewhere else. That version "
        "finishes late."
    ),
    plain=(
        "Follow one cycle of a robot's control loop on the Jetson T5000 "
        "module: 50 milliseconds, twenty times a second. Sensors in, "
        "vision engines, the two parts of the vision-language-action model "
        "on the GPU, a safety check on the CPU, commands out, and the "
        "margin that is left. The stage times add up exactly to the "
        "period. Deadlines missed and network hops in the loop both read "
        "zero, and both are computed. The offloaded column runs the same "
        "cycle with the model on a faster remote GPU; it takes two hops and "
        "overruns."
    ),
    standard=(
        "Follow one cycle of a robot's control loop on the Jetson T5000 "
        "module. The period is 50,000 microseconds (20 Hz, illustrative). "
        "Camera frames and joint state arrive, the vision engines prepare "
        "them, the vision-language-action model runs on the GPU in two "
        "stages, the real-time CPU cores check the result, and joint "
        "targets leave on the CAN bus. The stages are an integer ledger "
        "that sums exactly to the period. Deadlines missed and network "
        "hops in the loop read zero on every step, and both are computed "
        "from the ledger and the map. The offloaded column is the same "
        "cycle with inference on a faster remote GPU over a 30 ms wireless "
        "round trip: two hops, and a missed deadline."
    ),
    technical=(
        "One 50,000 µs cycle: tick, sense, ingest, reason, act, check, "
        "actuate, slack. Integer ledger, sums to the period exactly. "
        "deadlinesMissed and networkHopsInLoop computed, both 0. "
        "Counterfactual: 13 ms remote inference + 4 ms codec + 30 ms round "
        "trip, 2 hops, overruns by 4 ms. Stage times and watts "
        "illustrative; the 41 ms of inference is a third-party engine's "
        "figure, not NVIDIA's."
    ),
    expert=(
        "50 ms VLA cycle, exact µs ledger; 0 misses, 0 hops. Offloaded "
        "counterfactual: 2 hops, +4 ms over."
    ),
)
