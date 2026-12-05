"""Configuration catalog for the Jetson AGX Thor twin — backend data, not
frontend code. Categories map onto the robot-and-module map via
``region_ids`` so the UI can light up where an option lives. Copy is written
for a technically skilled reader new to robot computers; vocabulary (VLA,
action chunk, Holoscan Sensor Bridge, CAN, real-time kernel, power mode,
Multi-Instance GPU) is spelled out on first use. Figures are NVIDIA's where
cited; everything else is illustrative."""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="module",
        name="Module",
        blurb=(
            "The computer itself. The developer kit carries the Jetson "
            "T5000; the Jetson T4000 is the smaller module with the same "
            "form factor and pinout."
        ),
        limits="One module per carrier board; T5000 and T4000 are pin-compatible (NVIDIA)",
        region_ids=["gpu", "cpu", "lpddr5x", "pva"],
        options=[
            CatalogOption(
                id="t5000",
                name="Jetson T5000",
                summary="2,560-core Blackwell GPU, 14 Arm cores, 128 GB, 40–130 W. The module in the developer kit.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's figures: a 2,560-core Blackwell GPU with 96 "
                            "tensor cores rated at up to 2,070 TFLOPS in sparse "
                            "FP4, 14 Arm Neoverse-V3AE cores at up to 2.6 GHz, "
                            "128 GB of LPDDR5X at 273 GB/s, and a configurable "
                            "module power range of 40 to 130 W. NVIDIA quotes up "
                            "to 7.5 times the AI compute of Jetson AGX Orin, its "
                            "predecessor. The twin's trace is drawn on this "
                            "module."
                        ),
                        novice=(
                            "This is the module the twin's trace is drawn on. A module is a "
                            "small board that holds the whole computer: processor, "
                            "graphics processor and memory. These are NVIDIA's figures for "
                            "it. The graphics processor (GPU) has 2,560 cores of NVIDIA's "
                            "Blackwell design and 96 tensor cores, which are made for AI "
                            "arithmetic. NVIDIA rates it at up to 2,070 TFLOPS, a measure "
                            "of calculations per second, in a compact number format called "
                            "sparse FP4. The main processor has 14 cores of an Arm design "
                            "called Neoverse-V3AE, running at up to 2.6 GHz. There are 128 "
                            "gigabytes of LPDDR5X memory, which can move 273 gigabytes of "
                            "data per second. The module can be set to draw anywhere from "
                            "40 to 130 watts. NVIDIA quotes up to 7.5 times the AI "
                            "computing power of the Jetson AGX Orin, the module that came "
                            "before it."
                        ),
                        expert=(
                            "NVIDIA's figures: 2,560-core Blackwell GPU with 96 tensor "
                            "cores, up to 2,070 sparse FP4 TFLOPS; 14 Neoverse-V3AE cores "
                            "to 2.6 GHz; 128 GB LPDDR5X at 273 GB/s; 40 to 130 W. Up to 7.5 "
                            "times Jetson AGX Orin's AI compute, per NVIDIA. The trace is "
                            "drawn on this module."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="t4000",
                name="Jetson T4000",
                summary="1,536-core GPU, 12 cores, 64 GB, 40–70 W. Available since January 2026.",
                details=(
                    L(
                        standard=(
                            "The smaller sibling, announced as available on "
                            "January 5, 2026, at CES, with JetPack 7.1: up to "
                            "1,200 sparse FP4 TFLOPS, 64 GB of memory, and a 40 to "
                            "70 W range (NVIDIA). Its stock power modes are MAXN "
                            "and 70W, the default. Less compute "
                            "means a longer inference stage, so the same model "
                            "holds a lower loop rate; the twin does not publish a "
                            "T4000 ledger because it has no measured inference "
                            "time for one."
                        ),
                        novice=(
                            "This is the smaller module in the same family. NVIDIA "
                            "announced it as available on January 5, 2026, at the CES trade "
                            "show, together with version 7.1 of JetPack, the module's "
                            "software. NVIDIA's figures are up to 1,200 TFLOPS in the "
                            "sparse FP4 format, 64 gigabytes of memory, and a power range "
                            "of 40 to 70 watts. It comes with two power settings, called "
                            "MAXN and 70W, and 70W is the one it starts in. With less "
                            "computing power, the stage where the AI model runs takes "
                            "longer. So the same model can only repeat its control cycle "
                            "fewer times a second. The twin does not publish a timing "
                            "ledger for the T4000, because it has no measured time for a "
                            "model running on one."
                        ),
                        expert=(
                            "The smaller sibling, available January 5, 2026 (CES) with "
                            "JetPack 7.1: up to 1,200 sparse FP4 TFLOPS, 64 GB, 40 to 70 W "
                            "(NVIDIA). Stock modes MAXN and 70W (default). Longer inference "
                            "means a lower loop rate; no T4000 ledger is published because "
                            "the twin has no measured inference time for one."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="t3000-t2000",
                name="Jetson T3000 and T2000 (announced)",
                summary="Announced July 2026 for the first quarter of 2027. Not shipping.",
                details=(
                    "NVIDIA announced two further Thor modules on July 15, "
                    "2026: the T3000 (865 FP4 teraflops, an eight-core Arm "
                    "CPU, 32 GB) and the T2000 (400 FP4 teraflops, 16 GB), "
                    "both scheduled for the first quarter of 2027. NVIDIA "
                    "says developers can emulate them on the Jetson AGX "
                    "Thor developer kit in the meantime: the July "
                    "announcement promised T3000 emulation with JetPack "
                    "7.2.1 that month and T2000 emulation in a later "
                    "release. No prices were "
                    "given. They are listed here so the family is "
                    "complete; nothing in the trace depends on them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="policy-model",
        name="The model in the loop",
        blurb=(
            "A vision-language-action model (VLA) takes camera images, an "
            "instruction and the joint state, and produces joint targets. "
            "Its inference time is the largest line in the ledger."
        ),
        limits="Must fit the GPU's time inside one period and the 128 GB of shared memory",
        region_ids=["gpu", "lpddr5x"],
        options=[
            CatalogOption(
                id="gr00t-vla",
                name="Isaac GR00T N-series (two-part VLA)",
                summary="NVIDIA's open humanoid model: a vision-language backbone and an action head.",
                details=(
                    "NVIDIA's Isaac GR00T models pair a vision-language "
                    "backbone (System 2 in the GR00T N1 paper) with a "
                    "diffusion-transformer action head (System 1) that "
                    "emits a chunk of 16 future actions per inference in "
                    "four denoising steps (GR00T N1 paper; N1.6 keeps the "
                    "horizon of 16, and the current N1.7 raises it to 40). "
                    "The twin's 41 ms is not NVIDIA's figure. An "
                    "independent developer posted GR00T N1.6 at 41 to "
                    "45 ms per inference on Jetson AGX Thor on NVIDIA's "
                    "developer forum, measured with FlashRT, his own "
                    "engine of hand-written CUDA kernels, which publishes "
                    "the split the trace uses: about 15 ms of backbone and "
                    "26 ms of action head. NVIDIA's own Isaac-GR00T "
                    "repository reports 92 ms (10.9 Hz) for N1.6 on Thor "
                    "with TensorRT, too slow for the twin's 20 Hz loop, "
                    "and for N1.7 76.8 ms with TensorRT or 35.6 ms (about "
                    "28 Hz) with TensorRT and mixed NVFP4 quantization, "
                    "both in MAXN. NVIDIA's launch blog lists GR00T N1.5 "
                    "at 2.74 times its Jetson AGX Orin throughput."
                ),
            ),
            CatalogOption(
                id="action-chunking",
                name="Action chunking",
                summary="Each inference produces several future targets, so a late inference is not an immediate fall.",
                details=(
                    L(
                        standard=(
                            "Because each inference yields a short run of future "
                            "joint targets, the joint drives always hold targets "
                            "slightly ahead of the present. If one cycle runs "
                            "late, the robot keeps following the previous chunk. "
                            "That softens a single missed deadline; it does not "
                            "help when a link is down for longer than a chunk "
                            "lasts. How a given robot blends overlapping chunks is "
                            "its builder's choice and is not modelled here."
                        ),
                        novice=(
                            "Each time the AI model runs, it does not produce one command. "
                            "It produces a short run of future positions for the robot's "
                            "joints, called a chunk. So the motor controllers at the joints "
                            "always hold instructions that reach a little way into the "
                            "future. If one cycle finishes late, the robot carries on "
                            "following the previous chunk. That softens the effect of a "
                            "single missed deadline. It does not help if a connection is "
                            "down for longer than one chunk lasts. Where two chunks "
                            "overlap, how a particular robot blends them is up to the "
                            "people who build it, and this twin does not model it."
                        ),
                        expert=(
                            "Each inference yields a chunk of future joint targets, so the "
                            "drives hold targets slightly ahead. A late cycle falls back on "
                            "the previous chunk, which softens one missed deadline but not "
                            "an outage longer than a chunk. Chunk blending is the "
                            "builder's choice and is not modelled."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="second-model",
                name="A second model beside the policy",
                summary="A slower language or vision model sharing the GPU, isolated from the control loop.",
                details=(
                    L(
                        standard=(
                            "The 128 GB of memory leaves room for a second, larger "
                            "model that plans in words or watches for people, "
                            "running at a few hertz or less. NVIDIA's launch "
                            "material stresses running several generative models "
                            "at once. The risk is that the second model steals GPU "
                            "time from the first; see GPU isolation below."
                        ),
                        novice=(
                            "With 128 gigabytes of memory, there is room for a second and "
                            "larger AI model alongside the one that controls the robot. It "
                            "might plan in words, or watch for people nearby, and it would "
                            "run a few times a second or less. NVIDIA's launch material "
                            "stresses running several generative AI models at once. The "
                            "risk is that the second model takes time on the graphics "
                            "processor away from the first. See the entry on GPU isolation "
                            "below."
                        ),
                        expert=(
                            "128 GB leaves room for a second, larger model planning in "
                            "words or watching for people at a few hertz or less; NVIDIA's "
                            "launch material stresses concurrent generative models. The "
                            "risk is GPU contention with the policy; see GPU isolation "
                            "below."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sensor-inputs",
        name="Sensor inputs",
        blurb=(
            "How camera frames reach the module. Both paths are wires "
            "inside the robot; neither is a network hop in the sense the "
            "twin counts."
        ),
        limits="Up to 20 cameras over Holoscan Sensor Bridge, or 6 over 16-lane MIPI CSI-2 (NVIDIA)",
        region_ids=["cameras", "sensor-bridge", "pva"],
        options=[
            CatalogOption(
                id="hsb-ethernet",
                name="Holoscan Sensor Bridge over QSFP28",
                summary="Cameras over 25-gigabit Ethernet lanes, delivered into GPU memory.",
                details=(
                    L(
                        standard=(
                            "Holoscan Sensor Bridge (HSB) carries sensor data over "
                            "Ethernet. The developer kit's QSFP28 cage provides "
                            "four 25 GbE lanes, and NVIDIA describes camera over "
                            "Ethernet as streaming sensor data directly into GPU "
                            "memory. Ethernet cable runs are longer and more "
                            "robust than camera ribbon cables, which suits a robot "
                            "with a camera in its head and a computer in its "
                            "chest."
                        ),
                        novice=(
                            "Holoscan Sensor Bridge, or HSB, is NVIDIA's way of carrying "
                            "data from sensors such as cameras over Ethernet, the ordinary "
                            "network cabling. The developer kit has a socket of a type "
                            "called QSFP28, which provides four Ethernet lanes of 25 "
                            "gigabits per second each. NVIDIA describes this as streaming "
                            "the sensor data straight into the graphics processor's memory. "
                            "Ethernet cables can be longer and tougher than the flat "
                            "ribbon cables normally used for cameras. That suits a robot "
                            "whose camera is in its head and whose computer is in its "
                            "chest."
                        ),
                        expert=(
                            "HSB carries sensor data over Ethernet; the kit's QSFP28 cage "
                            "gives four 25 GbE lanes, and NVIDIA describes it as streaming "
                            "directly into GPU memory. Longer, more robust runs than camera "
                            "ribbon cables: a camera in the head, a computer in the chest."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mipi-csi",
                name="MIPI CSI-2",
                summary="The direct camera interface: 16 lanes, up to 6 cameras, more with virtual channels.",
                details=(
                    L(
                        standard=(
                            (
                                "MIPI CSI-2 is "
                                + term("MIPI CSI-2", "the short-reach camera interface used in phones")
                                + ". NVIDIA lists 16 lanes, up to 6 cameras, and up to 32 using "
                                "virtual channels. It needs no bridge hardware, and its "
                                "cable length is limited, so it suits cameras mounted close "
                                "to the module."
                            )
                        ),
                        novice=(
                            "MIPI CSI-2 is the connection that phones use between their "
                            "cameras and their main chip. It only works over short "
                            "distances. NVIDIA lists 16 lanes for it on this module, enough "
                            "for up to 6 cameras, or up to 32 by using a feature called "
                            "virtual channels that lets cameras share lanes. It needs no "
                            "extra hardware in between. Because its cables have to be "
                            "short, it suits cameras that are mounted close to the module."
                        ),
                        expert=(
                            "The short-reach phone camera interface: 16 lanes, up to 6 "
                            "cameras, up to 32 with virtual channels (NVIDIA). No bridge "
                            "hardware, limited cable length, so for cameras near the "
                            "module."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="control-io",
        name="Control I/O",
        blurb=(
            "How joint state comes in and joint targets go out. The module "
            "sends targets; each joint drive runs its own faster inner "
            "loop."
        ),
        limits="Two CAN headers on the developer kit (NVIDIA); other fieldbuses need carrier-board or add-in hardware",
        region_ids=["can", "proprio", "actuators"],
        options=[
            CatalogOption(
                id="can-bus",
                name="CAN",
                summary="The two-wire bus to the motor controllers. Two headers on the kit.",
                details=(
                    L(
                        standard=(
                            (
                                "Controller Area Network: "
                                + term("CAN", "a robust two-wire bus from the car industry")
                                + ", used here for joint state in and joint targets out. The "
                                "developer kit exposes two CAN headers (NVIDIA). The twin "
                                "charges 1,000 µs for the write at the end of the cycle, an "
                                "illustrative figure."
                            )
                        ),
                        novice=(
                            "CAN stands for Controller Area Network. It is a sturdy way for "
                            "electronic parts to talk to each other over two wires, and it "
                            "comes from the car industry. Here it carries the readings "
                            "from the robot's joints into the module, and the commands for "
                            "the joints back out. The developer kit has two connectors for "
                            "CAN, according to NVIDIA. The twin allows 1,000 microseconds "
                            "for sending the commands at the end of each cycle. That figure "
                            "is illustrative."
                        ),
                        expert=(
                            "A robust two-wire automotive bus, here carrying joint state in "
                            "and joint targets out. Two CAN headers on the kit (NVIDIA). "
                            "The twin charges 1,000 µs for the end-of-cycle write "
                            "(illustrative)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ethercat",
                name="EtherCAT on the 5 GbE port",
                summary="An Ethernet-based fieldbus many humanoids use for their joints. Representative.",
                details=(
                    (
                        "EtherCAT is "
                        + term("EtherCAT", "an industrial fieldbus that runs over Ethernet cabling with tight timing")
                        + ". Many robots use it instead of CAN. NVIDIA does not list "
                        "EtherCAT as a developer-kit feature; it would be a software "
                        "stack on an Ethernet port or a carrier-board addition, and "
                        "it is listed here as a representative alternative."
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="real-time",
        name="Real-time software",
        blurb=(
            "A loop with a deadline needs a bound on how late anything can "
            "start, and a part of the system whose timing is boring."
        ),
        limits="JetPack 7: Linux 6.8, Ubuntu 24.04, preemptible real-time kernel (NVIDIA)",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="rt-kernel",
                name="Preemptible real-time kernel",
                summary="Bounds the delay between a timer firing and the control task running.",
                details=(
                    L(
                        standard=(
                            "JetPack 7 offers a preemptible real-time Linux "
                            "kernel (NVIDIA). An ordinary kernel may delay a task "
                            "by an unpredictable amount while it finishes "
                            "something else; a real-time kernel can be interrupted "
                            "almost anywhere, so the worst-case delay is small and "
                            "known. The twin charges 500 µs for the wake at the "
                            "top of the cycle (illustrative)."
                        ),
                        novice=(
                            "JetPack 7, the module's software, offers a special version of "
                            "the Linux kernel, the core of the operating system. An "
                            "ordinary kernel may make a task wait for an unpredictable "
                            "length of time while it finishes something else. This version "
                            "is called a preemptible real-time kernel. It can be "
                            "interrupted almost anywhere in its own work, so the longest a "
                            "task can be kept waiting is short and known in advance. That "
                            "matters for a control cycle that must start on time, every "
                            "time. The twin allows 500 microseconds for waking up at the "
                            "start of each cycle. That figure is illustrative."
                        ),
                        expert=(
                            "JetPack 7's preemptible real-time kernel (NVIDIA) bounds "
                            "worst-case scheduling delay to something small and known. The "
                            "twin charges 500 µs for the wake at the top of the cycle "
                            "(illustrative)."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="safety-check",
                name="Deterministic check on the CPU",
                summary="Hand-written limit and collision checks between the model and the motors.",
                details=(
                    L(
                        standard=(
                            "Conventional code on the CPU cores clamps the "
                            "model's output to joint limits and hands it to the "
                            "balance controller. It is the twin's reading of "
                            "common robotics practice, not an NVIDIA "
                            "specification. For certified functional safety "
                            "NVIDIA sells a separate line, IGX; the July 2026 "
                            "announcement describes an IGX T3000 with integrated "
                            "functional safety."
                        ),
                        novice=(
                            "After the AI model has produced its commands, ordinary program "
                            "code running on the main processor checks them. It keeps "
                            "every command within the range each joint can safely move "
                            "through, and then hands the result to the part of the software "
                            "that keeps the robot balanced. This is the twin's reading of "
                            "common practice in robotics. It is not an NVIDIA "
                            "specification. For safety that has been formally certified, "
                            "NVIDIA sells a separate product line called IGX. Its July 2026 "
                            "announcement describes an IGX T3000 with functional safety "
                            "built in."
                        ),
                        expert=(
                            "Conventional CPU code clamps the model's output to joint "
                            "limits and hands it to the balance controller: the twin's "
                            "reading of common practice, not an NVIDIA specification. "
                            "Certified functional safety is NVIDIA's separate IGX line; the "
                            "July 2026 announcement describes an IGX T3000."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-isolation",
        name="GPU isolation",
        blurb=(
            "Keeping a second workload from disturbing the control "
            "model's timing on a shared GPU."
        ),
        limits="Multi-Instance GPU on the T5000 (NVIDIA); slice sizes are not modelled here",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="mig",
                name="Multi-Instance GPU",
                summary="Splits the GPU into isolated instances with their own share of compute.",
                details=(
                    L(
                        standard=(
                            "NVIDIA lists Multi-Instance GPU (MIG) on the T5000. "
                            "It partitions the GPU into isolated instances, so a "
                            "large language model running in one instance cannot "
                            "take compute from the control policy in another. A "
                            "slice of the GPU is slower than the whole GPU, so "
                            "isolation trades peak speed for predictable timing. "
                            "The twin's ledger gives the policy the whole GPU."
                        ),
                        novice=(
                            "NVIDIA lists a feature called Multi-Instance GPU, or MIG, on "
                            "the T5000. It divides the graphics processor into separate "
                            "parts that cannot interfere with each other. So a large "
                            "language model running in one part cannot take computing power "
                            "away from the model that controls the robot, running in "
                            "another. A part of the graphics processor is slower than the "
                            "whole of it. So this separation gives up some top speed in "
                            "exchange for timing you can rely on. In the twin's ledger, the "
                            "control model has the whole graphics processor to itself."
                        ),
                        expert=(
                            "MIG (listed by NVIDIA on the T5000) partitions the GPU into "
                            "isolated instances, so an LLM in one cannot take compute from "
                            "the policy in another. A slice is slower than the whole: peak "
                            "speed traded for predictable timing. The twin's ledger gives "
                            "the policy the whole GPU."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="whole-gpu",
                name="Whole GPU to the policy",
                summary="The simplest arrangement, and the one the trace assumes.",
                details=(
                    "One model, one GPU. The 41 ms of inference in the "
                    "trace (a third-party engine's figure) assumes nothing "
                    "else is competing for the GPU "
                    "during the reason and act stages."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-mode",
        name="Power mode",
        blurb=(
            "The module's power cap. A lower cap spares the battery and "
            "the cooling, and lengthens inference, which lowers the rate "
            "the loop can hold."
        ),
        limits="40–130 W configurable on the T5000 (NVIDIA)",
        region_ids=["power-tree", "battery", "fan"],
        options=[
            CatalogOption(
                id="maxn",
                name="MAXN",
                summary="Unconstrained: no power budget. The mode the trace assumes, and not the default.",
                details=(
                    "Jetson Linux selects power modes with the nvpmodel "
                    "tool. MAXN (mode 0) is unconstrained: every core "
                    "online and the highest clocks, with no power budget. "
                    "NVIDIA's developer guide calls it an experimental "
                    "mode, says it is not the maximum performance mode "
                    "because hardware throttling starts when module power "
                    "passes the thermal design budget, and advises "
                    "against heavy workloads for prolonged periods in it. "
                    "NVIDIA's own benchmark tables for the module were "
                    "nonetheless run in MAXN. In the twin's "
                    "ledger the module peaks at 118 W and averages about "
                    "103 W over the cycle, both illustrative, and the "
                    "20 Hz loop fits with 2,000 µs to spare."
                ),
            ),
            CatalogOption(
                id="mode-120w",
                name="120W",
                summary="The T5000's default mode. The twin's cap model shows no change; NVIDIA's clock table says there would be one.",
                details=(
                    "NVIDIA's developer guide lists 120W (mode 1) as the "
                    "T5000's default, with all 14 CPU cores online and the "
                    "GPU held to 1,386 MHz against 1,575 MHz in MAXN. The "
                    "twin's illustrative peak of 118 W is under 120 W, so "
                    "its cap model leaves this mode's ledger unchanged. "
                    "NVIDIA's table contradicts that: with a GPU clock "
                    "about 12 percent lower, GPU-bound inference would "
                    "take longer in this mode, and the trace has only "
                    "2,000 µs of slack. The source of the 41 ms does not "
                    "say which mode it was measured in."
                ),
            ),
            CatalogOption(
                id="custom-cap",
                name="A lower mode or a custom cap",
                summary="90W, 70W, or a custom cap down to 40 W. The loop slows: about 13.5 Hz at 70 W in the twin's model.",
                details=(
                    "NVIDIA states a 40 to 130 W range. Since JetPack 7.1 "
                    "Jetson Linux ships 90W and 70W modes for the T5000, "
                    "which run 12 CPU cores and 6 of the GPU's 10 "
                    "processing clusters (70W also lowers the CPU clock), "
                    "and custom nvpmodel configurations can go lower. The "
                    "twin does not model clocks or cores. It models a cap "
                    "crudely: a stage that would draw "
                    "more than the cap takes proportionally longer, "
                    "spending the same energy. On that model the work per "
                    "cycle grows from 48,000 µs to 73,886 µs at 70 W and "
                    "126,963 µs at 40 W, so the highest loop rate falls "
                    "from 20 Hz to about 13.5 Hz and about 7.9 Hz. Those "
                    "figures are arithmetic on illustrative inputs, not "
                    "measurements, and not NVIDIA's."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-memory",
        name="Storage and memory",
        blurb=(
            "Where the model lives at rest and where it lives while "
            "running. Only the second is in the loop."
        ),
        limits="128 GB LPDDR5X on the module; M.2 Key M NVMe on the kit (NVIDIA)",
        region_ids=["lpddr5x", "nvme"],
        options=[
            CatalogOption(
                id="unified-128",
                name="128 GB shared memory",
                summary="One pool for the CPU and GPU, so frames and weights are read where they lie.",
                details=(
                    L(
                        standard=(
                            "The CPU and the GPU address the same 128 GB of "
                            "LPDDR5X (273 GB/s, per NVIDIA). A frame the vision "
                            "engines place in memory is read by the GPU without a "
                            "copy across a bus, and the model's weights are loaded "
                            "once and stay resident."
                        ),
                        novice=(
                            "The main processor (CPU) and the graphics processor (GPU) use "
                            "the same 128 gigabytes of memory, a low-power type called "
                            "LPDDR5X that moves 273 gigabytes per second according to "
                            "NVIDIA. In many computers the GPU has its own separate memory, "
                            "and data has to be copied across to it. Here, when the vision "
                            "hardware puts a camera picture into memory, the GPU reads it "
                            "from the same place with no copy. The AI model's weights, the "
                            "numbers that hold what it has learned, are loaded once and "
                            "stay in memory."
                        ),
                        expert=(
                            "CPU and GPU share one 128 GB LPDDR5X pool (273 GB/s, per "
                            "NVIDIA). Frames from the vision engines are read by the GPU "
                            "with no copy across a bus, and weights load once and stay "
                            "resident."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nvme-1tb",
                name="1 TB NVMe",
                summary="Included with the kit. Holds weights and logs; never touched inside a cycle.",
                details=(
                    L(
                        standard=(
                            "An M.2 Key M slot with a 1 TB NVMe drive ships with "
                            "the developer kit (NVIDIA). The trace never lights it "
                            "and a test asserts that, because storage latency has "
                            "a long tail and does not belong in a control loop."
                        ),
                        novice=(
                            "The developer kit comes with a solid-state drive of 1 "
                            "terabyte, of the fast NVMe type, fitted in a slot of a kind "
                            "called M.2 Key M, according to NVIDIA. The trace never lights "
                            "it up, and one of the twin's tests checks that it never does. "
                            "The reason is that reading from a drive is usually quick but "
                            "now and then takes much longer. A delay that cannot be "
                            "predicted has no place in a control cycle that must finish on "
                            "time."
                        ),
                        expert=(
                            "A 1 TB NVMe drive in the kit's M.2 Key M slot (NVIDIA). Never "
                            "lit in the trace, and a test asserts it: storage latency has a "
                            "long tail and does not belong in a control loop."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Connectivity beyond the loop",
        blurb=(
            "The radio and the things on the other end of it. Useful for "
            "everything that can wait, and absent from the control cycle."
        ),
        limits="Wi-Fi 6E and Bluetooth on M.2 Key E; 5 GbE RJ45 (NVIDIA)",
        region_ids=["wifi", "round-trip", "remote-gpu"],
        options=[
            CatalogOption(
                id="wifi-6e",
                name="Wi-Fi 6E for instructions, logs and updates",
                summary="The robot's link to the fleet. No stage of the cycle uses it.",
                details=(
                    "The developer kit includes a Wi-Fi 6E and Bluetooth "
                    "card (NVIDIA). A robot receives its task, uploads "
                    "logs and takes software and model updates over it. "
                    "All of that tolerates delay and dropouts."
                ),
            ),
            CatalogOption(
                id="offloaded-inference",
                name="Offloaded inference (the counterfactual)",
                summary="A faster remote GPU, reached over the radio. Two hops, and late.",
                details=(
                    L(
                        standard=(
                            "The alternative the twin computes beside the real "
                            "ledger: compress the images (3,000 µs), cross a "
                            "30,000 µs wireless round trip, run the model on a "
                            "remote GPU in 13,000 µs, and unpack the reply "
                            "(1,000 µs). The total is 54,000 µs against a "
                            "50,000 µs period. It fits only when the round trip "
                            "is 26,000 µs or less. The 13 ms is rounded from an "
                            "independent developer's figures for a desktop RTX "
                            "5090 (12.53 and 13.08 ms, his own engine); "
                            "the link and codec figures are illustrative."
                        ),
                        novice=(
                            "This is the alternative that the twin works out next to the "
                            "real timing ledger: running the AI model on a computer "
                            "somewhere else. The camera pictures are compressed, which "
                            "takes 3,000 microseconds. They cross a wireless link and the "
                            "answer comes back, a round trip of 30,000 microseconds. The "
                            "model runs on the distant graphics processor in 13,000 "
                            "microseconds. And the reply is unpacked in 1,000 microseconds. "
                            "The total is 54,000 microseconds, and the cycle only has "
                            "50,000. It fits only if the round trip takes 26,000 "
                            "microseconds or less. The 13 milliseconds for the distant "
                            "graphics processor is rounded from an independent developer's "
                            "figures for a desktop RTX 5090 card, 12.53 and 13.08 "
                            "milliseconds, measured with his own software. The figures for "
                            "the wireless link and for compressing and unpacking are "
                            "illustrative."
                        ),
                        expert=(
                            "The counterfactual: compress (3,000 µs), 30,000 µs wireless "
                            "round trip, 13,000 µs on a remote GPU, unpack (1,000 µs). "
                            "54,000 µs against a 50,000 µs period; it fits only at a round "
                            "trip of 26,000 µs or less. The 13 ms is rounded from an "
                            "independent developer's RTX 5090 figures (12.53 and 13.08 ms, "
                            "his own engine); link and codec figures are illustrative."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software-stack",
        name="Software stack",
        blurb=(
            "What NVIDIA supplies above the kernel for building the loop."
        ),
        limits="JetPack 7 on Jetson Thor; versions move, check NVIDIA's release notes",
        region_ids=["gpu", "cpu", "pva"],
        options=[
            CatalogOption(
                id="isaac",
                name="Isaac and Isaac GR00T",
                summary="NVIDIA's robotics libraries and humanoid foundation models.",
                details=(
                    L(
                        standard=(
                            "Isaac is NVIDIA's robotics software family: "
                            "simulation, perception and manipulation libraries, "
                            "and the GR00T foundation models that the trace's two "
                            "inference stages are modelled on. Models are "
                            "typically trained and tested in simulation on "
                            "workstation or data-centre GPUs, then deployed to the "
                            "module."
                        ),
                        novice=(
                            "Isaac is NVIDIA's family of software for robotics. It includes "
                            "tools for simulating robots in a virtual world, libraries for "
                            "seeing and for handling objects, and the GR00T models. Those "
                            "are large, general-purpose AI models for robots, and the two "
                            "stages in the trace where the model runs are based on them. "
                            "Models like these are usually trained and tested in "
                            "simulation, on the graphics processors in workstations or data "
                            "centres. Then they are installed on the module in the robot."
                        ),
                        expert=(
                            "NVIDIA's robotics family: simulation, perception and "
                            "manipulation libraries, and the GR00T foundation models behind "
                            "the trace's two inference stages. Models are typically "
                            "trained and tested in simulation on workstation or data-centre "
                            "GPUs, then deployed to the module."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="holoscan",
                name="Holoscan",
                summary="NVIDIA's real-time sensor processing framework, with Sensor Bridge.",
                details=(
                    "Holoscan is NVIDIA's framework for low-latency sensor "
                    "pipelines; Holoscan Sensor Bridge is its "
                    "sensor-over-Ethernet component, used in the trace's "
                    "sense stage."
                ),
            ),
            CatalogOption(
                id="tensorrt",
                name="TensorRT",
                summary="NVIDIA's inference compiler. Its launch benchmarks ran the VLA models on it.",
                details=(
                    L(
                        standard=(
                            "TensorRT compiles a trained model into an optimized "
                            "engine for a specific GPU. NVIDIA's launch benchmark "
                            "table states that its VLA results ran on TensorRT in "
                            "MAXN mode. Quantizing to FP8 or FP4, the low-"
                            "precision number formats the Blackwell GPU supports "
                            "natively, is the main lever on inference time: in "
                            "NVIDIA's own GR00T N1.7 table, mixed NVFP4 takes a "
                            "policy call on Thor from 76.8 ms to 35.6 ms."
                        ),
                        novice=(
                            "TensorRT is NVIDIA's tool for taking an AI model that has been "
                            "trained and turning it into a form tuned to run fast on one "
                            "particular graphics processor. NVIDIA's table of speed tests "
                            "from the module's launch says its results for robot models "
                            "were run with TensorRT in the MAXN power setting. The biggest "
                            "single way to cut the time a model takes is quantizing, which "
                            "means storing its numbers in a more compact, less precise "
                            "format. FP8 and FP4 are two such formats that the Blackwell "
                            "graphics processor handles directly. NVIDIA's own table for "
                            "the GR00T N1.7 model shows the effect. Using a mixture of "
                            "formats that includes NVFP4, one run of the model on Thor "
                            "drops from 76.8 milliseconds to 35.6 milliseconds."
                        ),
                        expert=(
                            "Compiles a trained model into an engine for a specific GPU; "
                            "NVIDIA's launch VLA results ran on TensorRT in MAXN. "
                            "Quantizing to FP8 or FP4, native on Blackwell, is the main "
                            "lever: in NVIDIA's GR00T N1.7 table, mixed NVFP4 takes a Thor "
                            "policy call from 76.8 ms to 35.6 ms."
                        ),
                    )
                ),
            ),
        ],
    ),
]
