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

from twinkit.glossary import term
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
            "period, the other stage times and the watts are illustrative; the inference time is NVIDIA's published 39.9 ms for GR00T N1.7 with TensorRT and mixed NVFP4 quantization in the MAXN power mode, the fastest configuration it publishes, and NVIDIA's slower configurations would not fit the period (they are given on the GPU block and in the trace)."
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
                L(
                    standard=(
                        "The robot's cameras. In this twin they are Ethernet "
                        "cameras that reach the module through Holoscan Sensor "
                        "Bridge (HSB), NVIDIA's scheme for carrying sensor data "
                        "over Ethernet; NVIDIA says the module supports up to 20 "
                        "cameras over HSB, or up to 6 over 16 lanes of MIPI CSI-2 "
                        "(the short-reach camera interface found in phones). The "
                        "camera count, resolution and frame rate of the robot drawn "
                        "here are illustrative."
                    ),
                    novice=(
                        "These are the robot's cameras. In this twin they are cameras "
                        "that send their pictures over Ethernet, ordinary network "
                        "cabling. They reach the module through Holoscan Sensor Bridge, "
                        "or HSB, which is NVIDIA's method for carrying sensor data "
                        "over Ethernet. NVIDIA says the module supports up to 20 "
                        "cameras connected that way. The other way to connect cameras "
                        "is MIPI CSI-2, the short-distance camera connection found in "
                        "phones, and the module supports up to 6 cameras over 16 lanes "
                        "of it. How many cameras the robot drawn here has, how sharp "
                        "their pictures are, and how many pictures they take each "
                        "second are all illustrative."
                    ),
                    expert=(
                        "The cameras: Ethernet cameras over HSB here. NVIDIA says the "
                        "module supports up to 20 over HSB or up to 6 over 16 MIPI "
                        "CSI-2 lanes. Camera count, resolution and frame rate are "
                        "illustrative."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="proprio", kind="sensor", label="Joint sensors · IMU",
            tile="robot", x=2, y=18, w=16, h=10,
            description=(
                L(
                    standard=(
                        (
                            "Proprioception: "
                            + term("proprioception", "the robot's sense of its own body.")
                            + " Each joint reports its angle, speed and motor current, and "
                            "an inertial measurement unit (IMU) reports which way is down "
                            "and how the body is turning. The model needs this alongside "
                            "the camera images, because the same picture calls for a "
                            "different move depending on where the arm already is. The "
                            "readings arrive on the CAN bus."
                        )
                    ),
                    novice=(
                        "Proprioception is the robot's sense of its own body, as "
                        "opposed to its view of the world. Every joint reports three "
                        "things: its angle, how fast it is turning, and how much "
                        "electric current its motor is using. A sensor called an "
                        "inertial measurement unit, or IMU, reports which way is down "
                        "and how the body is turning. The AI model needs these readings "
                        "as well as the camera pictures. The same picture calls for a "
                        "different movement depending on where the arm already is. The "
                        "readings arrive over the CAN bus, a two-wire connection used "
                        "to talk to motor controllers."
                    ),
                    expert=(
                        "Proprioception: per-joint angle, speed and motor current, plus "
                        "IMU attitude and rotation. The model needs it with the "
                        "images, since the right move depends on where the arm already "
                        "is. It arrives on the CAN bus."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="actuators", kind="actuator", label="Joint drives",
            tile="robot", x=2, y=30, w=16, h=14,
            description=(
                L(
                    standard=(
                        "The joint drives: a motor, a gearbox and a small "
                        "controller at each joint. Each drive runs its own fast "
                        "inner loop, typically thousands of times a second, holding "
                        "the joint at the target it was last given. That inner "
                        "loop is in the drive, not on the Jetson module; the module "
                        "sends targets, and the drives track them. This split is "
                        "general robotics practice and the twin's reading, not an "
                        "NVIDIA specification."
                    ),
                    novice=(
                        "These are the joint drives. At each joint there is a motor, a "
                        "gearbox and a small controller. Each drive runs a fast control "
                        "cycle of its own, typically thousands of times a second, "
                        "which holds the joint at whatever position it was last told to "
                        "reach. That fast cycle happens inside the drive. It does not "
                        "happen on the Jetson module. The module sends the positions to "
                        "aim for, and the drives follow them. This division of work is "
                        "general practice in robotics, and it is this twin's reading. "
                        "It is not an NVIDIA specification."
                    ),
                    expert=(
                        "The joint drives: motor, gearbox and controller per joint, "
                        "each running its own inner loop at typically thousands of "
                        "hertz to hold the last target. The module sends targets; the "
                        "drives track them. General robotics practice and the twin's "
                        "reading, not an NVIDIA specification."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="battery", kind="power", label="Robot battery", tile="robot",
            x=2, y=48, w=16, h=12,
            description=(
                L(
                    standard=(
                        "The robot's battery pack. It feeds the motors and the "
                        "computer from the same store, so every watt the module "
                        "draws is a watt the legs do not get. No capacity is given "
                        "here because none is published for a generic robot; the "
                        "twin counts the energy the module draws in one cycle and "
                        "leaves the pack size out."
                    ),
                    novice=(
                        "This is the robot's battery pack. The motors and the computer "
                        "both run from this one store of energy. So every watt the "
                        "module uses is a watt that is not available to the legs. No "
                        "size is given for the battery here, because no such figure is "
                        "published for a robot in general. The twin counts the energy "
                        "the module uses in one cycle and leaves the size of the pack "
                        "out."
                    ),
                    expert=(
                        "The battery, shared by motors and computer: every module watt "
                        "is a watt the legs do not get. No capacity is published for a "
                        "generic robot, so the twin counts module energy per cycle and "
                        "omits pack size."
                    ),
                )
            ),
        ),
        # --- the carrier board -----------------------------------------
        BoardRegion(
            id="sensor-bridge", kind="sensorlink", label="QSFP28 · 4× 25 GbE",
            tile="carrier", x=22, y=4, w=16, h=12,
            description=(
                L(
                    standard=(
                        "The developer kit's QSFP28 cage, which carries four 25 "
                        "gigabit Ethernet lanes (NVIDIA). This is a wired link "
                        "inside the robot, a few centimetres to a metre of cable "
                        "from each camera, and it is how Holoscan Sensor Bridge "
                        "cameras reach the module. NVIDIA describes camera over "
                        "Ethernet as streaming sensor data directly into GPU "
                        "memory. It is Ethernet, but it is not a network hop in the "
                        "sense this twin counts: nothing on it leaves the robot."
                    ),
                    novice=(
                        "This is a socket on the developer kit, of a type called "
                        "QSFP28. According to NVIDIA it carries four Ethernet lanes of "
                        "25 gigabits per second each. It is a wired connection inside "
                        "the robot, with somewhere between a few centimetres and a "
                        "metre of cable from each camera. It is how cameras that use "
                        "Holoscan Sensor Bridge, NVIDIA's camera link over Ethernet, "
                        "reach the module. NVIDIA describes this as streaming sensor "
                        "data straight into the graphics processor's memory. It is "
                        "Ethernet, the same technology used for networks. But it does "
                        "not count as a trip across a network in the sense this twin "
                        "counts them, because nothing on it leaves the robot."
                    ),
                    expert=(
                        "The kit's QSFP28 cage: four 25 GbE lanes (NVIDIA). A wired "
                        "in-robot link, centimetres to a metre per camera, carrying HSB "
                        "cameras; NVIDIA describes it as streaming directly into GPU "
                        "memory. Ethernet, but not a network hop as this twin counts "
                        "them: nothing leaves the robot."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="can", kind="fieldbus", label="CAN bus", tile="carrier",
            x=22, y=18, w=16, h=26,
            description=(
                L(
                    standard=(
                        "CAN (Controller Area Network), the two-wire bus that cars "
                        "and robots use to talk to motor controllers. The "
                        "developer kit has two CAN headers (NVIDIA). It is drawn "
                        "spanning both the joint sensors and the joint drives "
                        "because it carries traffic both ways: joint state in at "
                        "the start of the cycle, joint targets out at the end. "
                        "Many robots use EtherCAT, an Ethernet-based fieldbus, for "
                        "the same job; the twin draws CAN because the kit has it."
                    ),
                    novice=(
                        "CAN stands for Controller Area Network. It is the two-wire "
                        "connection that cars and robots use to talk to the controllers "
                        "of their motors. The developer kit has two connectors for it, "
                        "according to NVIDIA. On the map it stretches across both the "
                        "joint sensors and the joint drives, because it carries "
                        "messages in both directions. The readings from the joints come "
                        "in at the start of the cycle, and the positions for the "
                        "joints go out at the end. Many robots use a different "
                        "connection for this job, called EtherCAT, which runs over "
                        "Ethernet cabling. The twin draws CAN because the kit has it."
                    ),
                    expert=(
                        "CAN, the two-wire bus to motor controllers; two headers on the "
                        "kit (NVIDIA). It spans joint sensors and drives because it "
                        "runs both ways: state in at the start of the cycle, targets "
                        "out at the end. Many robots use EtherCAT; the twin draws CAN "
                        "because the kit has it."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="nvme", kind="storage", label="NVMe", tile="carrier",
            x=22, y=48, w=7, h=12,
            description=(
                L(
                    standard=(
                        "A 1 TB NVMe solid-state drive in an M.2 slot, included "
                        "with the developer kit (NVIDIA). The model's weights live "
                        "here when the robot is off and are read into memory once, "
                        "at start-up. The drive is not lit in any stage of the "
                        "cycle: a control loop that touched storage would inherit "
                        "storage's worst-case latency."
                    ),
                    novice=(
                        "This is a solid-state drive of 1 terabyte, of the fast NVMe "
                        "type, in a slot called M.2. It comes with the developer kit, "
                        "according to NVIDIA. The AI model's weights, the numbers that "
                        "hold what it has learned, are kept here while the robot is "
                        "switched off. They are read into memory once, when the robot "
                        "starts up. The drive does not light up in any stage of the "
                        "control cycle. Reading from a drive is usually quick but "
                        "occasionally slow, and a control cycle that used the drive "
                        "would have to allow for its slowest case."
                    ),
                    expert=(
                        "A 1 TB NVMe SSD in an M.2 slot, included with the kit "
                        "(NVIDIA). Weights live here when off and load into memory once "
                        "at start-up. Never lit in the cycle: a loop touching storage "
                        "inherits its worst-case latency."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="fan", kind="cooling", label="Fan", tile="carrier",
            x=31, y=48, w=7, h=12,
            description=(
                L(
                    standard=(
                        "The developer kit's fan and heatsink. In this twin the "
                        "fan is lit during the two inference stages, when the "
                        "module draws over 100 W (illustrative). Heat is the "
                        "practical ceiling on the power mode a robot can run: "
                        "130 W of heat has to leave a sealed torso somehow."
                    ),
                    novice=(
                        "This is the developer kit's fan, with its heatsink, the finned "
                        "metal block that carries heat away from the chips. In this "
                        "twin the fan lights up during the two stages when the AI model "
                        "is running. In those stages the module uses more than 100 "
                        "watts, an illustrative figure. In practice, heat is what "
                        "limits the power setting a robot can use. At the top setting, "
                        "130 watts of heat has to find some way out of a robot body "
                        "that is sealed."
                    ),
                    expert=(
                        "The kit's fan and heatsink, lit during the two inference "
                        "stages when the module draws over 100 W (illustrative). Heat "
                        "is the practical ceiling on power mode: 130 W has to leave a "
                        "sealed torso."
                    ),
                )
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
                "the largest share of the cycle: 39.9 of 50 milliseconds in this twin. That 39.9 ms is NVIDIA's figure for GR00T N1.7 on Jetson AGX Thor with TensorRT optimized and mixed NVFP4 quantization in MAXN (Jetson AI Lab recipe: 13.6 ms backbone, 17.2 ms action head, 25.1 Hz). NVIDIA's Isaac-GR00T deployment guide gives the same build 35.6 ms (about 28 Hz) in a separate measurement, unquantized TensorRT 76.8 ms, and the older N1.6 92 ms; the last two would not fit this period. An independent developer's 41 ms for N1.6 with his own engine, FlashRT, was this twin's figure until December 2026 and is kept as a scenario. "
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
                L(
                    standard=(
                        "The fixed-function vision hardware: the Programmable "
                        "Vision Accelerator (PVA v3.0), an optical flow "
                        "accelerator, and video encoders and decoders (NVIDIA). "
                        "They debayer, resize and normalize camera frames into the "
                        "form the model expects without spending GPU time on it. "
                        "Fixed-function means the block does one job in a known "
                        "time, which is what a loop with a deadline wants."
                    ),
                    novice=(
                        "This is the vision hardware that is built for particular jobs. "
                        "According to NVIDIA it includes the Programmable Vision "
                        "Accelerator, version 3.0, a part that tracks how things move "
                        "between one picture and the next (optical flow), and parts "
                        "that pack and unpack video. Together they get the camera "
                        "pictures ready for the AI model. They turn the raw signal from "
                        "the camera sensor into a colour picture, which is called "
                        "debayering. They change its size. And they adjust its values "
                        "to the range the model expects. None of that uses up time on "
                        "the graphics processor. Hardware of this kind does one job and "
                        "always takes the same known time to do it. That is exactly "
                        "what a cycle with a deadline needs."
                    ),
                    expert=(
                        "Fixed-function vision hardware: PVA v3.0, an optical flow "
                        "accelerator, and video codecs (NVIDIA). They debayer, resize "
                        "and normalize frames without spending GPU time, in a known "
                        "time, which suits a loop with a deadline."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="cpu", kind="cpu", label="14 Arm cores · real-time",
            tile="module", x=56, y=26, w=18, h=8,
            description=(
                L(
                    standard=(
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
                    novice=(
                        "This is the main processor. It has fourteen cores of an Arm "
                        "design called Neoverse-V3AE, running at up to 2.6 GHz, "
                        "according to NVIDIA. The letters AE mark Arm's range of "
                        "designs enhanced for use in cars. JetPack 7, the module's "
                        "software, offers a real-time version of the operating system's "
                        "core. It puts a limit on how late a task that is due to run "
                        "can start. In this twin the cores start each cycle when a "
                        "timer goes off. They read the CAN bus, which brings the "
                        "readings from the joints. They check what the AI model "
                        "produced against the limits of each joint. And they send out "
                        "the commands. The cores do the parts of the cycle that have to "
                        "be predictable. The graphics processor does the part that is "
                        "large. The DellPowerEdgeXR8720t twin shows another machine at "
                        "the edge of a network that is ruled by a clock."
                    ),
                    expert=(
                        "Fourteen Neoverse-V3AE cores to 2.6 GHz (NVIDIA; AE is Arm's "
                        "automotive-enhanced line). JetPack 7's preemptible real-time "
                        "kernel bounds start latency. Here the cores start the cycle on "
                        "a timer, read CAN, check the output against joint limits and "
                        "write the commands: the predictable parts, where the GPU does "
                        "the large part. See the DellPowerEdgeXR8720t twin for another "
                        "clock-ruled edge machine."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="lpddr5x", kind="memory", label="128 GB LPDDR5X · shared",
            tile="module", x=42, y=36, w=32, h=8,
            description=(
                L(
                    standard=(
                        "128 GB of LPDDR5X memory with 273 GB/s of bandwidth "
                        "(NVIDIA), shared by the CPU and the GPU. It is drawn "
                        "spanning both because there is one pool: a camera frame "
                        "placed in memory by the vision engines is read by the GPU "
                        "where it lies, with no copy across a bus. The capacity is "
                        "what lets a multi-billion-parameter model, its camera "
                        "buffers and a second model stay resident together."
                    ),
                    novice=(
                        "This is the memory: 128 gigabytes of a low-power type called "
                        "LPDDR5X, which can move 273 gigabytes of data per second, "
                        "according to NVIDIA. The main processor and the graphics "
                        "processor share it. On the map it stretches across both of "
                        "them because there is only one pool of memory. When the vision "
                        "hardware puts a camera picture into memory, the graphics "
                        "processor reads it right where it is. Nothing has to be copied "
                        "from one part of the machine to another. The large amount of "
                        "memory is what allows an AI model with billions of parameters "
                        "(the numbers that hold what it has learned), its stored camera "
                        "pictures, and a second model all to stay loaded at once."
                    ),
                    expert=(
                        "128 GB LPDDR5X at 273 GB/s (NVIDIA), one pool shared by CPU "
                        "and GPU: a frame placed by the vision engines is read by the "
                        "GPU in place. The capacity keeps a multi-billion-parameter "
                        "model, its camera buffers and a second model resident "
                        "together."
                    ),
                )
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
                L(
                    standard=(
                        "The developer kit's Wi-Fi 6E and Bluetooth card in an M.2 "
                        "Key E slot (NVIDIA). A robot uses it for instructions, "
                        "logs, software updates and fleet management, all of which "
                        "can wait. It is drawn as the last thing before the gap, "
                        "and no stage of the control cycle lights it. Managing a "
                        "fleet of machines like this one over that link is the "
                        "subject of the DellNativeEdge twin."
                    ),
                    novice=(
                        "This is the developer kit's card for Wi-Fi 6E and Bluetooth, "
                        "fitted in a slot called M.2 Key E, according to NVIDIA. A "
                        "robot uses it to receive instructions, to send back records of "
                        "what it did, to take software updates, and to be managed as "
                        "one of a group of robots. All of those can wait. It is drawn "
                        "as the last thing before the gap on the map, and no stage of "
                        "the control cycle lights it up. Managing a whole group of "
                        "machines like this one over such a connection is the subject "
                        "of the DellNativeEdge twin."
                    ),
                    expert=(
                        "The kit's Wi-Fi 6E and Bluetooth card in an M.2 Key E slot "
                        "(NVIDIA): instructions, logs, updates and fleet management, "
                        "all of which can wait. The last thing before the gap; no cycle "
                        "stage lights it. Fleet management over that link is the "
                        "DellNativeEdge twin's subject."
                    ),
                )
            ),
        ),
        # --- off the robot -----------------------------------------------
        BoardRegion(
            id="round-trip", kind="network", label="Wireless round trip",
            tile="offboard", x=88, y=4, w=10, h=18,
            description=(
                L(
                    standard=(
                        "The path a request would take to a computer that is not "
                        "on the robot: radio, access point, switch, server, and "
                        "back. The twin's counterfactual uses a 30 ms round trip, "
                        "an illustrative figure for a good wireless link, plus 4 ms "
                        "to compress and decompress the images. Real links also "
                        "vary from one packet to the next and sometimes drop out; "
                        "the counterfactual is generous and uses a fixed figure. "
                        "This region is never lit by the real trace."
                    ),
                    novice=(
                        "This is the route a request would follow to reach a computer "
                        "that is not on the robot: across the radio, through a wireless "
                        "access point, through a network switch, to a server, and all "
                        "the way back. The twin's what-if comparison allows 30 "
                        "milliseconds for the round trip, an illustrative figure for a "
                        "good wireless connection. It adds 4 milliseconds for "
                        "compressing the camera pictures and unpacking them again. Real "
                        "connections also vary from one moment to the next, and "
                        "sometimes they drop out altogether. The comparison is "
                        "generous, because it uses one fixed figure. The real trace "
                        "never lights this region."
                    ),
                    expert=(
                        "The off-robot path: radio, access point, switch, server and "
                        "back. The counterfactual uses an illustrative 30 ms round trip "
                        "plus 4 ms of codec. Real links jitter and drop; the "
                        "counterfactual is generous with a fixed figure. Never lit by "
                        "the real trace."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="remote-gpu", kind="offboard", label="Remote GPU server",
            tile="offboard", x=88, y=26, w=10, h=18,
            description=(
                "A GPU server somewhere else. It is faster than the module: NVIDIA's Isaac-GR00T deployment guide gives GR00T N1.7 24.7 ms on an RTX PRO 6000 Blackwell Server Edition with TensorRT (about 40 Hz), and the twin's counterfactual gives the remote GPU that 24.7 ms where the module takes 39.9. NVIDIA publishes no mixed NVFP4 figure for the server, and its older N1.6 table has a wider gap: 31 ms on an RTX 5090, 92 ms on Thor. The counterfactual still misses the "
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
        Stat(label="Loop in this twin (period illustrative)", value="20 Hz: 50,000 µs period, 39,900 µs of inference"),
        Stat(label="Inference time used (NVIDIA)", value="GR00T N1.7: 39.9 ms on Thor, TensorRT optimized + mixed NVFP4, MAXN, JetPack 7.2, 1 camera"),
        Stat(label="NVIDIA's other VLA timings on Thor", value="N1.7: 35.6 ms (mixed NVFP4, 2 cameras) · about 44 ms (FP8) · 76.8 to 81 ms (TensorRT) · N1.6: 92 ms (TensorRT)"),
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
            label="NVIDIA Isaac-GR00T repository, main branch deployment guide: N1.7 benchmark table (AGX Thor in MAXN: 76.8 ms TensorRT, 35.6 ms TensorRT with mixed NVFP4; RTX PRO 6000 Blackwell Server Edition: 24.7 ms TensorRT). Read as raw Markdown, November 27 and December 5, 2026.",
            url="https://github.com/NVIDIA/Isaac-GR00T/blob/main/scripts/deployment/README.md",
        ),
        SourceLink(
            label="NVIDIA Jetson AI Lab: GR00T N1.7 on Thor (TensorRT optimized with mixed NVFP4 in MAXN on JetPack 7.2: backbone 13.6 ms, action head 17.2 ms, 39.9 ms end to end, 25.1 Hz; FP8 about 44 ms; unquantized TensorRT about 81 ms). Read as raw page text, December 5, 2026.",
            url="https://www.jetson-ai-lab.com/tutorials/groot_n17_on_thor/",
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
        "the AI model ran on a faster computer somewhere else. That version finishes late. The time the AI model takes is NVIDIA's own published figure for its newest robot model in its fastest setup. With NVIDIA's slower setups the trip would not finish in time, and the scenario picker shows one of them."
    ),
    plain=(
        "Follow one cycle of a robot's control loop on the Jetson T5000 "
        "module: 50 milliseconds, twenty times a second. Sensors in, "
        "vision engines, the two parts of the vision-language-action model "
        "on the GPU, a safety check on the CPU, commands out, and the "
        "margin that is left. The stage times add up exactly to the "
        "period. Deadlines missed and network hops in the loop both read "
        "zero, and both are computed. The offloaded column runs the same "
        "cycle with the model on a faster remote GPU; it takes two hops and overruns. The model's 39.9 ms is NVIDIA's figure for GR00T N1.7 with TensorRT and mixed NVFP4 in MAXN; its slower published configurations do not fit."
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
        "round trip: two hops, and a missed deadline. The 39.9 ms of inference is NVIDIA's published figure for GR00T N1.7 on this module with TensorRT and mixed NVFP4 quantization in MAXN. It is the fastest configuration NVIDIA publishes, and the loop closes by 3,100 µs because of it: NVIDIA's unquantized TensorRT build (about 81 ms) and the older N1.6 (92 ms, the loop-overruns scenario) miss."
    ),
    technical=(
        "One 50,000 µs cycle: tick, sense, ingest, reason, act, check, "
        "actuate, slack. Integer ledger, sums to the period exactly. "
        "deadlinesMissed and networkHopsInLoop computed, both 0. "
        "Counterfactual: 24.7 ms remote inference + 4 ms codec + 30 ms round trip, 2 hops, overruns by 15.7 ms. Other stage times and watts illustrative; the 39.9 ms of inference is NVIDIA's GR00T N1.7 figure (TensorRT, mixed NVFP4, MAXN)."
    ),
    expert=(
        "50 ms VLA cycle, exact µs ledger; 0 misses, 0 hops. Offloaded "
        "counterfactual: 2 hops, +15.7 ms over."
    ),
)
