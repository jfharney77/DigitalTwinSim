"""Configuration catalog for the Jetson AGX Thor twin — backend data, not
frontend code. Categories map onto the robot-and-module map via
``region_ids`` so the UI can light up where an option lives. Copy is written
for a technically skilled reader new to robot computers; vocabulary (VLA,
action chunk, Holoscan Sensor Bridge, CAN, real-time kernel, power mode,
Multi-Instance GPU) is spelled out on first use. Figures are NVIDIA's where
cited; everything else is illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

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
                    "NVIDIA's figures: a 2,560-core Blackwell GPU with 96 "
                    "tensor cores rated at up to 2,070 TFLOPS in sparse "
                    "FP4, 14 Arm Neoverse-V3AE cores at up to 2.6 GHz, "
                    "128 GB of LPDDR5X at 273 GB/s, and a configurable "
                    "module power range of 40 to 130 W. NVIDIA quotes up "
                    "to 7.5 times the AI compute of Jetson AGX Orin, its "
                    "predecessor. The twin's trace is drawn on this "
                    "module."
                ),
            ),
            CatalogOption(
                id="t4000",
                name="Jetson T4000",
                summary="1,536-core GPU, 12 cores, 64 GB, 40–70 W. Available since January 2026.",
                details=(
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
                    "Because each inference yields a short run of future "
                    "joint targets, the joint drives always hold targets "
                    "slightly ahead of the present. If one cycle runs "
                    "late, the robot keeps following the previous chunk. "
                    "That softens a single missed deadline; it does not "
                    "help when a link is down for longer than a chunk "
                    "lasts. How a given robot blends overlapping chunks is "
                    "its builder's choice and is not modelled here."
                ),
            ),
            CatalogOption(
                id="second-model",
                name="A second model beside the policy",
                summary="A slower language or vision model sharing the GPU, isolated from the control loop.",
                details=(
                    "The 128 GB of memory leaves room for a second, larger "
                    "model that plans in words or watches for people, "
                    "running at a few hertz or less. NVIDIA's launch "
                    "material stresses running several generative models "
                    "at once. The risk is that the second model steals GPU "
                    "time from the first; see GPU isolation below."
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
                    "Holoscan Sensor Bridge (HSB) carries sensor data over "
                    "Ethernet. The developer kit's QSFP28 cage provides "
                    "four 25 GbE lanes, and NVIDIA describes camera over "
                    "Ethernet as streaming sensor data directly into GPU "
                    "memory. Ethernet cable runs are longer and more "
                    "robust than camera ribbon cables, which suits a robot "
                    "with a camera in its head and a computer in its "
                    "chest."
                ),
            ),
            CatalogOption(
                id="mipi-csi",
                name="MIPI CSI-2",
                summary="The direct camera interface: 16 lanes, up to 6 cameras, more with virtual channels.",
                details=(
                    "MIPI CSI-2 is the short-reach camera interface used "
                    "in phones. NVIDIA lists 16 lanes, up to 6 cameras, "
                    "and up to 32 using virtual channels. It needs no "
                    "bridge hardware, and its cable length is limited, so "
                    "it suits cameras mounted close to the module."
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
                    "Controller Area Network: a robust two-wire bus from "
                    "the car industry, used here for joint state in and "
                    "joint targets out. The developer kit exposes two CAN "
                    "headers (NVIDIA). The twin charges 1,000 µs for the "
                    "write at the end of the cycle, an illustrative "
                    "figure."
                ),
            ),
            CatalogOption(
                id="ethercat",
                name="EtherCAT on the 5 GbE port",
                summary="An Ethernet-based fieldbus many humanoids use for their joints. Representative.",
                details=(
                    "EtherCAT is an industrial fieldbus that runs over "
                    "Ethernet cabling with tight timing. Many robots use "
                    "it instead of CAN. NVIDIA does not list EtherCAT as a "
                    "developer-kit feature; it would be a software stack "
                    "on an Ethernet port or a carrier-board addition, and "
                    "it is listed here as a representative alternative."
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
                    "JetPack 7 offers a preemptible real-time Linux "
                    "kernel (NVIDIA). An ordinary kernel may delay a task "
                    "by an unpredictable amount while it finishes "
                    "something else; a real-time kernel can be interrupted "
                    "almost anywhere, so the worst-case delay is small and "
                    "known. The twin charges 500 µs for the wake at the "
                    "top of the cycle (illustrative)."
                ),
            ),
            CatalogOption(
                id="safety-check",
                name="Deterministic check on the CPU",
                summary="Hand-written limit and collision checks between the model and the motors.",
                details=(
                    "Conventional code on the CPU cores clamps the "
                    "model's output to joint limits and hands it to the "
                    "balance controller. It is the twin's reading of "
                    "common robotics practice, not an NVIDIA "
                    "specification. For certified functional safety "
                    "NVIDIA sells a separate line, IGX; the July 2026 "
                    "announcement describes an IGX T3000 with integrated "
                    "functional safety."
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
                    "NVIDIA lists Multi-Instance GPU (MIG) on the T5000. "
                    "It partitions the GPU into isolated instances, so a "
                    "large language model running in one instance cannot "
                    "take compute from the control policy in another. A "
                    "slice of the GPU is slower than the whole GPU, so "
                    "isolation trades peak speed for predictable timing. "
                    "The twin's ledger gives the policy the whole GPU."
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
                    "The CPU and the GPU address the same 128 GB of "
                    "LPDDR5X (273 GB/s, per NVIDIA). A frame the vision "
                    "engines place in memory is read by the GPU without a "
                    "copy across a bus, and the model's weights are loaded "
                    "once and stay resident."
                ),
            ),
            CatalogOption(
                id="nvme-1tb",
                name="1 TB NVMe",
                summary="Included with the kit. Holds weights and logs; never touched inside a cycle.",
                details=(
                    "An M.2 Key M slot with a 1 TB NVMe drive ships with "
                    "the developer kit (NVIDIA). The trace never lights it "
                    "and a test asserts that, because storage latency has "
                    "a long tail and does not belong in a control loop."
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
                    "Isaac is NVIDIA's robotics software family: "
                    "simulation, perception and manipulation libraries, "
                    "and the GR00T foundation models that the trace's two "
                    "inference stages are modelled on. Models are "
                    "typically trained and tested in simulation on "
                    "workstation or data-centre GPUs, then deployed to the "
                    "module."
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
                    "TensorRT compiles a trained model into an optimized "
                    "engine for a specific GPU. NVIDIA's launch benchmark "
                    "table states that its VLA results ran on TensorRT in "
                    "MAXN mode. Quantizing to FP8 or FP4, the low-"
                    "precision number formats the Blackwell GPU supports "
                    "natively, is the main lever on inference time: in "
                    "NVIDIA's own GR00T N1.7 table, mixed NVFP4 takes a "
                    "policy call on Thor from 76.8 ms to 35.6 ms."
                ),
            ),
        ],
    ),
]
