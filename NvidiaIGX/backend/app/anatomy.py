"""Board-anatomy data: an NVIDIA IGX Thor system (the IGX T7000 board kit),
drawn as a block map with a camera on one side and a machine on the other.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. It is a logical
block map, not a board photograph; favor a correct mental model over exact
millimetres (project scope guardrail).

The map has two bands. The top band is the frame's path, left to right, from
the first piece of glass to the second: camera, Holoscan Sensor Bridge,
ConnectX-7, the Thor SoC's compute domain (CPU complex, GPU, memory), the
discrete RTX card, the display. The bottom band is the safety path, also left
to right: the Functional Safety Island, the safety microcontroller, the
safe-stop output, the machine. The board management controller sits off to
one side of both.

The geometry lessons, all pinned by tests: every safety part lies strictly
below every part a frame passes through; the safety island is inside the
SoC's footprint but below that line (same die, different domain); the safety
parts are smaller than the processors they outlive; the management
controller is beside the safety chain, not in it. The anatomy also carries
the dependency graph (``links``) and the safety reactions
(``safety_actions``) from which the engine computes its hero counter.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    BoardAnatomy,
    BoardRegion,
    Link,
    Photo,
    SafetyAction,
    SourceLink,
    Stat,
)

# The only shipped visual is a self-contained schematic drawn for this
# project, not an NVIDIA product image, with an honest credit line.
BOARD_ILLO = Photo(
    url="/igx-two-paths.svg",
    caption=(
        "Two paths on one board, schematically: the frame's path through "
        "the AI stack, and the stop's path beneath it."
    ),
    credit="Schematic illustration by this project, not an NVIDIA product image",
)

ANATOMY = BoardAnatomy(
    id="igx-thor",
    name="NVIDIA IGX Thor · industrial and medical edge computer with a separate safety path",
    vendor="NVIDIA",
    form_factor="IGX T7000 board kit (243.84 x 198.98 x 31.05 mm), drawn as a block map",
    generation="IGX Thor (current); IGX Orin is the previous generation, not recommended for new designs",
    year=2026,
    width=100,
    height=58,
    overview=L(
        novice=(
            "NVIDIA IGX is a computer built to sit inside a machine that can "
            "hurt someone if it goes wrong: a surgical robot, a factory "
            "cell, a vehicle in a warehouse. Its main job is artificial "
            "intelligence on live video. A camera sends pictures in, a "
            "program finds things in each picture, and the result goes to a "
            "screen or steers the machine. That part of the computer is "
            "large, fast and complicated, and complicated things sometimes "
            "freeze. So the board also carries a second, much smaller "
            "system whose only job is safety. Part of it is a walled-off "
            "corner of the main chip with its own power and its own clock, "
            "which NVIDIA calls the Functional Safety Island. Part of it is "
            "a separate small chip on the board, the safety "
            "microcontroller. They do not run the AI and they do not wait "
            "for it. This simulation follows one picture through the AI "
            "side from camera to screen and adds up the time each stage "
            "takes. Then the AI side freezes, and you watch the small "
            "system notice and stop the machine on its own. The current "
            "generation is called IGX Thor; the earlier one, IGX Orin, is "
            "still sold but NVIDIA no longer recommends it for new designs."
        ),
        plain=(
            "NVIDIA IGX is an edge computer for machines that work near "
            "people: surgical systems, robots, factory cells. The current "
            "generation is IGX Thor; IGX Orin is the earlier one. Most of "
            "the board is an AI computer. Video arrives over Ethernet, a "
            "pipeline of processing steps written with NVIDIA's Holoscan "
            "software runs a model on each frame, and the result is drawn "
            "on a display. Beside that sits a separate safety path. The "
            "Functional Safety Island is a small set of processors on the "
            "same chip as the AI processors but with its own power, clocks "
            "and pins. A safety microcontroller on the carrier board sits "
            "next to it. Neither depends on the AI software. The trace "
            "follows one frame from camera to display on a latency ledger, "
            "then hangs the AI path and shows the safety path stopping the "
            "machine anyway. A board management controller is also "
            "present; it is for remote management, not for safety."
        ),
        standard=(
            "NVIDIA IGX is the industrial and medical edge platform, and "
            "IGX Thor is its current generation (developer kits on sale, "
            "the T5000 module and T7000 board kit through OEM partners; "
            "IGX Orin is marked not recommended for new designs and "
            "offered until 2033). The T7000 drawn here pairs the Thor "
            "system-on-chip (a 14-core Arm Neoverse-V3AE CPU complex, an "
            "integrated Blackwell GPU and 128 GB of LPDDR5X) with "
            "ConnectX-7 networking and an RTX PRO 6000 Blackwell card. "
            "Holoscan, NVIDIA's sensor-processing framework, runs the "
            "frame pipeline on it. The idea this twin is built around is "
            "that the safety function does not run on the AI stack. The "
            "Functional Safety Island (FSI) is on the same die as the CPU "
            "complex and the GPU but, by NVIDIA's description, has its own "
            "I/O, power and clocks and is physically isolated from the "
            "main compute domain. A safety microcontroller (sMCU) sits on "
            "the carrier board, and a board management controller (BMC) "
            "beside both handles remote management. The trace follows one "
            "frame from glass to glass on a ledger that sums exactly, then "
            "hangs the AI path and follows the stop instead. The drawing "
            "says the same thing in space: every safety part lies below "
            "the frame's path, and the island sits inside the chip's "
            "footprint but on the other side of that line."
        ),
        technical=(
            "IGX T7000 board kit: Thor SoC (14-core Neoverse-V3AE CCPLEX, "
            "2,560-core Blackwell iGPU, 128 GB LPDDR5X at 273 GB/s), "
            "ConnectX-7 with 2x QSFP112 at 200 GbE, RTX PRO 6000 Blackwell "
            "Max-Q, reference BMC, FSI on the SoC and an sMCU on the "
            "carrier. FSI per NVIDIA: IEC 61508 SIL 3 capable, own I/O, "
            "power and clocks. Asserted: frame stages sum to glassToGlassMs "
            "exactly; stop stages sum to stopLatencyMs exactly; "
            "safetyActionsDependingOnAiStack is 0 on every step and is "
            "computed from the anatomy's requires graph (2 under the "
            "counterfactual graph); safeStopAsserted is derived from the "
            "graph and the hung set; the heartbeat window holds max dwell. "
            "Geometry pinned: safety kinds strictly below frame-path kinds, "
            "FSI inside the SoC's x-extent, BMC outside the chain. The "
            "stop chain's wiring and all milliseconds are illustrative; "
            "NVIDIA publishes the parts, not this sequence."
        ),
        expert=(
            "IGX Thor T7000: Thor SoC + CX-7 + RTX PRO, FSI on-die in its "
            "own domain, sMCU on carrier, BMC beside. Frame ledger and "
            "stop ledger close exactly; 0 safety actions depend on the "
            "CCPLEX/GPU."
        ),
    ),
    regions=[
        BoardRegion(
            id="camera", kind="sensor", label="Camera",
            x=0, y=6, w=10, h=16,
            description=(
                "The sensor: an endoscope camera in an operating room, or a "
                "machine-vision camera over a factory cell. It is outside "
                "the IGX board. Its lens is the first of the two pieces of "
                "glass in the phrase glass-to-glass latency, which means "
                "the time from light entering the camera to the matching "
                "picture leaving the display. The camera exposes the "
                "sensor, reads the pixels out row by row and hands them "
                "on. That takes a fixed share of the frame's time budget "
                "before any computer has seen the frame. The 8 ms this "
                "twin charges for it is illustrative."
            ),
        ),
        BoardRegion(
            id="sensor-bridge", kind="ingest", label="Sensor Bridge",
            x=13, y=6, w=10, h=16,
            description=(
                "NVIDIA's Holoscan Sensor Bridge: a small FPGA "
                "(field-programmable gate array) board that sits next to "
                "the sensor, takes its raw output and sends it as Ethernet "
                "packets. NVIDIA's IGX Thor post names it as the way "
                "sensors use the T7000's high-bandwidth networking. It "
                "matters to the latency ledger because it replaces a "
                "capture card and a driver stack with a wire: the frame "
                "leaves the sensor already addressed to the computer's "
                "network card. NVIDIA also describes a safety protocol for "
                "the bridge designed to IEC 61508 SIL 2; this twin does "
                "not model it."
            ),
        ),
        BoardRegion(
            id="connectx", kind="network", label="ConnectX-7",
            x=26, y=6, w=9, h=16,
            description=(
                "The ConnectX-7 network adapter on the T7000: two QSFP112 "
                "ports at 200 Gb Ethernet each, beside two ordinary 1 GbE "
                "ports. It is how frames arrive. The property that matters "
                "here is RDMA (remote direct memory access): the adapter "
                "can place incoming packet payloads straight into memory "
                "the GPU reads, so the frame does not have to be copied "
                "through the operating system on its way in. NVIDIA "
                "describes the same arrangement for Holoscan on earlier "
                "hardware as bypassing the CPU. The CPU complex still "
                "schedules the work; it does not carry the pixels."
            ),
        ),
        BoardRegion(
            id="ccplex", kind="cpu", label="CPU complex",
            x=38, y=4, w=16, h=9,
            description=(
                "The Thor system-on-chip's CPU complex, which NVIDIA "
                "abbreviates CCPLEX: 14 Arm Neoverse-V3AE cores. This is "
                "where the operating system and the Holoscan application "
                "run. A Holoscan application is a graph of operators "
                "(capture, format conversion, inference, visualization), "
                "and the scheduler that moves each frame from one operator "
                "to the next runs here. So does everything else that can "
                "go wrong in a large software stack. In this twin's trace "
                "the application on these cores is what hangs. The safety "
                "island watches for a heartbeat from this complex; it does "
                "not run on it."
            ),
        ),
        BoardRegion(
            id="gpu", kind="gpu", label="Blackwell GPU",
            x=38, y=14, w=16, h=10,
            description=(
                "The integrated GPU on the Thor SoC: 2,560 cores of "
                "NVIDIA's Blackwell generation with fifth-generation "
                "Tensor Cores, by NVIDIA's figures. In the trace it does "
                "the per-frame arithmetic: converting the sensor's raw "
                "format, resizing, and running the model. NVIDIA quotes up "
                "to 2,070 FP4 TFLOPS for the SoC alone (FP4 is a 4-bit "
                "floating-point format; the figure is a ceiling for that "
                "format, not a rate this pipeline reaches). It shares the "
                "die with the CPU complex and with the Functional Safety "
                "Island, and it is in the same domain as the first and "
                "not the second."
            ),
        ),
        BoardRegion(
            id="memory", kind="memory", label="128 GB memory",
            x=56, y=4, w=8, h=20,
            description=(
                "128 GB of LPDDR5X memory, which NVIDIA rates at 273 GB/s. "
                "The CPU complex and the integrated GPU share it, which is "
                "why a frame the network adapter has written can be read "
                "by the GPU without a copy between two memories. The "
                "frame, the model's weights and the application all live "
                "here. NVIDIA lists error-correcting DRAM among the "
                "platform's safety features. The memory is part of the AI "
                "stack: if the application that owns it hangs, what is in "
                "it stops changing."
            ),
        ),
        BoardRegion(
            id="dgpu", kind="dgpu", label="RTX PRO 6000",
            x=67, y=4, w=12, h=20,
            description=(
                "The discrete graphics card on the T7000: an NVIDIA RTX "
                "PRO 6000 Blackwell Max-Q Workstation Edition with 96 GB "
                "of GDDR7 memory, by NVIDIA's listing. In this twin it "
                "draws the result: Holoviz, Holoscan's visualization "
                "operator, composites the model's overlay onto the video "
                "frame, and the card scans the finished picture out to the "
                "display. That division of work between the two GPUs is "
                "this twin's illustrative choice; an integrator can place "
                "inference on either. The card is part of the AI stack. "
                "When the application stops feeding it, it keeps showing "
                "the last picture it was given."
            ),
        ),
        BoardRegion(
            id="display", kind="display", label="Display",
            x=88, y=4, w=12, h=20,
            description=(
                "The monitor a surgeon or an operator watches: the second "
                "piece of glass. It is outside the board. A display adds "
                "its own delay, because it shows a frame only on its next "
                "refresh and its panel takes time to change; at 60 "
                "refreshes a second one refresh is 16.7 ms. The 14 ms "
                "charged here is illustrative. If the AI path hangs, the "
                "display does not go dark. It holds the last frame, which "
                "is the dangerous case: the picture looks live and is not."
            ),
        ),
        BoardRegion(
            id="fsi", kind="fsi", label="Safety Island",
            x=40, y=31, w=12, h=8,
            description=(
                "The Functional Safety Island (FSI): a small set of "
                "processors on the Thor SoC that NVIDIA's product brief "
                "calls independent and redundant. It is on the same piece "
                "of silicon as the CPU complex and the GPU. NVIDIA "
                "describes it as having its own I/O, power and clocks, "
                "physically isolated from the main compute domain, and as "
                "capable of IEC 61508 SIL 3 (safety integrity level 3 of "
                "the general functional-safety standard). The brief adds "
                "that it has onboard memory and its own power rail, and "
                "that for random hardware failures the chip as a whole is "
                "compatible up to SIL 2, with SIL 3 for the island. It "
                "does not say how many processors the island has. It runs a "
                "real-time operating system of its own. In NVIDIA's Halos "
                "safety software the Safety Decision Maker, a finite state "
                "machine that issues safe-stop signals, runs here. In the "
                "trace it is the part that notices the heartbeat from the "
                "CPU complex has stopped. The drawing puts it inside the "
                "chip's footprint and below the line the frame's path "
                "stays above."
            ),
        ),
        BoardRegion(
            id="smcu", kind="smcu", label="Safety MCU",
            x=58, y=31, w=10, h=8,
            description=(
                "The safety microcontroller (sMCU): a separate chip on the "
                "carrier board, with its own real-time firmware. NVIDIA's "
                "datasheet lists it for the T7000, and the IGX Thor user "
                "guide says the Developer Kit Mini's is from Renesas (its "
                "firmware is named for the RH850 family). The IGX Orin "
                "generation used an Infineon AURIX part, which NVIDIA's "
                "Orin documentation says directly controls the SoC's "
                "power and recovery pins and the power supply's enable "
                "pins, and is always on. NVIDIA's safety software "
                "dispatches hardware errors to both the FSI and the sMCU, "
                "and its brief describes heartbeats at several layers and "
                "says the sMCU works with the SoC to monitor faults and "
                "trigger safety responses. The one heartbeat NVIDIA has "
                "documented in detail is in the IGX Orin reference "
                "firmware, and there the sMCU does the watching itself: "
                "it polls a client on the CPU complex every 3 seconds. In "
                "this twin the sMCU is the last active part before the wire: it "
                "drives the safe-stop output. Which pin does that on a "
                "real T7000 is not something the sources this twin read "
                "state, so the wiring shown is illustrative."
            ),
        ),
        BoardRegion(
            id="safe-stop", kind="safetyio", label="Stop output",
            x=72, y=31, w=10, h=8,
            description=(
                "The output that tells the machine to stop. On a real "
                "installation this is the integrator's design, not "
                "NVIDIA's: a pair of signals into a safety relay, a safety "
                "PLC (programmable logic controller) or a motor drive's "
                "safe-torque-off input. NVIDIA's public pages list an sMCU "
                "CAN header on the IGX Thor boards and describe safe-stop "
                "signals from the Safety Decision Maker; they do not "
                "publish a stop circuit. The brief names Edge Safety Link "
                "as the interface between IGX and safety-related sensors "
                "and actuators, on which protocols such as FSoE, PROFIsafe "
                "or CIP Safety can be implemented, so on a real machine "
                "the stop may leave as a safety-protocol message and not "
                "on a dedicated pin. On the IGX Orin Developer Kit the "
                "reference firmware sent STOP, PAUSE and RESUME commands "
                "to a customer's FPGA and had two emergency-stop inputs "
                "that powered the kit off. This twin draws one output so the "
                "stop has somewhere to leave the board. It is driven by "
                "the safety MCU and by nothing in the AI stack."
            ),
        ),
        BoardRegion(
            id="machine", kind="actuator", label="Machine",
            x=88, y=29, w=12, h=14,
            description=(
                "The thing being stopped: a robot arm's drive, a surgical "
                "instrument's motor, a conveyor. It is outside the board. "
                "A stop is not instant once it has been commanded. A "
                "contactor has to open or a drive has to remove torque, "
                "and that takes time the computer cannot shorten. The "
                "10 ms this twin charges is illustrative. Whether the "
                "whole installation meets a safety integrity level is a "
                "question about this machine and its stop circuit as well "
                "as the board: a thread on NVIDIA's developer forum notes "
                "that a rating for the end system needs the customer's "
                "own system-level assessment."
            ),
        ),
        BoardRegion(
            id="bmc", kind="bmc", label="BMC",
            x=4, y=46, w=10, h=8,
            description=(
                "The board management controller (BMC): a small computer "
                "for remote management, the same idea as a server's BMC. "
                "NVIDIA lists a reference BMC on the T7000 and the IGX "
                "Thor Developer Kit and none on the Developer Kit Mini. On "
                "IGX Orin it ran OpenBMC-based Linux and, by NVIDIA's "
                "documentation, could reset and re-flash the safety MCU "
                "and open consoles to it and to the SoC. It is drawn "
                "apart from the safety chain on purpose. It lets an "
                "engineer reach a hung system from somewhere else. It is "
                "not what stops the machine, and nothing in the stop waits "
                "for it. DellIDRAC in this repo covers a server's version "
                "of the same part, and DellPowerEdgeR770 shows one acting "
                "before its host starts; DellSafeBIOS makes the matching "
                "argument for integrity, that a machine should not be the "
                "only judge of itself."
            ),
        ),
        BoardRegion(
            id="power", kind="power", label="Power",
            x=20, y=46, w=14, h=8,
            description=(
                "The board's power input and the regulators that turn it "
                "into the rails each part needs. NVIDIA lists the Thor "
                "module at 40 to 130 W and up to a further 300 W for the "
                "discrete GPU. Everything on the map needs power, the "
                "safety parts included, so a loss of power is a failure "
                "the safety chain cannot report; a stop circuit is "
                "therefore normally built so that losing its signal means "
                "stop. NVIDIA's brief says the safety island has its own "
                "power rail and clocks. This twin draws one power block and "
                "does not model the separate rails."
            ),
        ),
    ],
    links=[
        # The frame's path, glass to glass.
        Link(source="camera", target="sensor-bridge", kind="frame", label="raw sensor data"),
        Link(source="sensor-bridge", target="connectx", kind="frame", label="Ethernet"),
        Link(source="connectx", target="gpu", kind="frame", label="RDMA into GPU-readable memory"),
        Link(source="gpu", target="dgpu", kind="frame", label="frame and overlay"),
        Link(source="dgpu", target="display", kind="frame", label="scan-out"),
        # What each part needs healthy in order to do its job.
        Link(source="sensor-bridge", target="camera", kind="requires"),
        Link(source="connectx", target="sensor-bridge", kind="requires"),
        Link(source="ccplex", target="memory", kind="requires"),
        Link(source="ccplex", target="power", kind="requires"),
        Link(source="gpu", target="ccplex", kind="requires", label="operators are scheduled on the CPU complex"),
        Link(source="gpu", target="memory", kind="requires"),
        Link(source="gpu", target="connectx", kind="requires"),
        Link(source="dgpu", target="gpu", kind="requires"),
        Link(source="dgpu", target="ccplex", kind="requires"),
        Link(source="display", target="dgpu", kind="requires"),
        Link(source="fsi", target="power", kind="requires"),
        Link(source="smcu", target="power", kind="requires"),
        Link(source="safe-stop", target="smcu", kind="requires"),
        Link(source="bmc", target="power", kind="requires"),
        # Watching: the watcher acts when the watched part goes quiet, so
        # these are deliberately not requirements.
        Link(source="fsi", target="ccplex", kind="monitors", label="heartbeat"),
        Link(source="smcu", target="fsi", kind="monitors", label="heartbeat"),
        Link(source="smcu", target="power", kind="monitors", label="rail voltages"),
        # Management: nothing waits on it.
        Link(source="bmc", target="smcu", kind="manages", label="reset, flash, console"),
        Link(source="bmc", target="ccplex", kind="manages", label="console, power control"),
    ],
    safety_actions=[
        SafetyAction(
            id="heartbeat-stop",
            label="Stop when the AI stack goes quiet",
            trigger="The heartbeat from the CPU complex is missed for a whole window",
            path=["fsi", "smcu", "safe-stop"],
            description=(
                "The safety island expects a regular heartbeat from the "
                "software on the CPU complex. When a full window passes "
                "without one, it decides to stop and tells the safety MCU, "
                "which drives the safe-stop output. The reaction is "
                "triggered by an absence, so a dead sender causes it; it "
                "needs nothing from the AI stack. NVIDIA's brief lists a "
                "heartbeat mechanism at various layers; this particular "
                "chain is the twin's reading of that design for IGX Thor. "
                "The documented precedent is the IGX Orin reference "
                "firmware, which differs in who watches and how fast: "
                "the safety MCU polls the CPU complex every 3 seconds, "
                "sends PAUSE when the reply stops, and sends STOP if the "
                "application has not recovered within 3 minutes. That "
                "path does not pass through the AI stack either."
            ),
        ),
        SafetyAction(
            id="fault-stop",
            label="Stop on a reported hardware fault",
            trigger="A hardware error is dispatched to the safety MCU, or a rail leaves its range",
            path=["smcu", "safe-stop"],
            description=(
                "NVIDIA's Safety Extension Package collects hardware "
                "errors and dispatches them to the safety island and the "
                "safety MCU, and on IGX Orin the safety MCU also monitored "
                "the SoC's voltages. On a fault the safety MCU drives the "
                "safe-stop output itself. The trace does not exercise this "
                "reaction; it is here because the counter covers both."
            ),
        ),
    ],
    stats=[
        Stat(label="Generation", value="IGX Thor (current); IGX Orin not recommended for new designs, offered until 2033"),
        Stat(label="System-on-chip", value="NVIDIA Thor: 14-core Arm Neoverse-V3AE CPU complex, 2,560-core Blackwell GPU"),
        Stat(label="Memory", value="128 GB LPDDR5X, 273 GB/s (NVIDIA)"),
        Stat(label="Networking (T7000)", value="2x QSFP112 at 200 GbE and 2x 1 GbE RJ45, ConnectX-7"),
        Stat(label="Discrete GPU (T7000)", value="RTX PRO 6000 Blackwell Max-Q Workstation Edition, 96 GB GDDR7"),
        Stat(label="AI performance", value="Up to 2,070 FP4 TFLOPS on the SoC; up to 5,581 with the discrete GPU (NVIDIA's datasheet and post; its developer page prints 5,511)"),
        Stat(label="Safety island", value="On the SoC, own I/O, power rail and clocks; IEC 61508 SIL 3 capable (NVIDIA), against SIL 2 for the rest of the chip"),
        Stat(label="Safety MCU", value="On the carrier board; Renesas on the Developer Kit Mini, part for the T7000 not stated in the sources read"),
        Stat(label="Management", value="Reference BMC on the T7000 and Developer Kit; none on the Developer Kit Mini"),
        Stat(label="Power", value="40 to 130 W for the module; up to 300 W more for the discrete GPU (NVIDIA)"),
        Stat(label="Lifecycle", value="10 years; T5000 and T7000 listed as available through April 2036"),
        Stat(label="Frame latency in this twin", value="46 ms glass to glass, illustrative; NVIDIA publishes no IGX Thor figure"),
    ],
    photo=BOARD_ILLO,
    sources=[
        SourceLink(
            label="NVIDIA developer blog, March 23, 2026: IGX Thor powers industrial, medical and robotics edge AI (SKUs, SoC, memory, networking, safety features)",
            url="https://developer.nvidia.com/blog/nvidia-igx-thor-powers-industrial-medical-and-robotics-edge-ai-applications/",
        ),
        SourceLink(
            label="NVIDIA developer: IGX page (product list, IGX Orin not recommended for new designs, lifecycle, prices)",
            url="https://developer.nvidia.com/igx",
        ),
        SourceLink(
            label="NVIDIA: IGX product page (comparison of the Thor kits and boards, BMC and safety MCU rows, power and size)",
            url="https://www.nvidia.com/en-au/edge-computing/products/igx/",
        ),
        SourceLink(
            label="NVIDIA developer blog, June 22, 2026: Inside NVIDIA Halos for Robotics (safety island, Safety Extension Package, Safety Decision Maker, assessments)",
            url="https://developer.nvidia.com/blog/inside-nvidia-halos-for-robotics-a-full-stack-functional-safety-system-for-physical-ai/",
        ),
        SourceLink(
            label="NVIDIA: IGX safety product brief, February 2026 (PDF, read in full November 25, 2026: island and safety MCU definitions, heartbeat at various layers, Edge Safety Link, ASIL and SIL summary)",
            url="https://developer.download.nvidia.com/assets/igx/robotics-product-brief-igx-thor-safety-4473375.pdf",
        ),
        SourceLink(
            label="NVIDIA: IGX safety product brief, June 2026 revision (PDF; same ASIL and SIL summary, Halos Core naming)",
            url="https://dam-cdn.nvd.orangelogic.com/AssetLink/h8671i44v6kmax0s36jr0p0178duhvw7.pdf",
        ),
        SourceLink(
            label="NVIDIA docs: IGX Orin Safety Extension Package developer guide, safety features (Internet Archive copy of June 2024; the live page is gone): 3-second heartbeat, PAUSE and STOP to an FPGA, emergency-stop pins",
            url="https://web.archive.org/web/20240622061623/https://docs.nvidia.com/igx-orin/sep-developer-guide/latest/safety-features.html",
        ),
        SourceLink(
            label="NVIDIA docs: IGX Orin Safety Extension Package developer guide, software safety components (Internet Archive copy of June 2024): island to safety MCU signalling, Infineon safety MCU, BMC role",
            url="https://web.archive.org/web/20240625125513/https://docs.nvidia.com/igx-orin/sep-developer-guide/latest/software-safety-components.html",
        ),
        SourceLink(
            label="NVIDIA docs: IGX Orin product specification, safety MCU (Internet Archive copy of June 2023): power, recovery and supply-enable pins, always on",
            url="https://web.archive.org/web/20230607184250/https://docs.nvidia.com/igx-orin/product-specification/latest/safety-mcu.html",
        ),
        SourceLink(
            label="NVIDIA docs: IGX BMC user guide 1.1.1 (IGX Orin): OpenBMC, power control, safety MCU firmware update",
            url="https://docs.nvidia.com/igx/bmc/1.1.1/introduction.html",
        ),
        SourceLink(
            label="Sinha, Dwivedi and Azizian (NVIDIA), 2024: Towards Deterministic End-to-end Latency for Medical AI Systems in NVIDIA Holoscan (arXiv 2402.04466)",
            url="https://arxiv.org/abs/2402.04466",
        ),
        SourceLink(
            label="NVIDIA docs: IGX Thor Developer Kit Mini, safety microcontroller page (Renesas sMCU, console commands)",
            url="https://docs.nvidia.com/igx/user-guide/2.0/SMCU/smcu.html",
        ),
        SourceLink(
            label="NVIDIA docs: IGX Orin system overview (BMC module and safety MCU on the previous generation)",
            url="https://docs.nvidia.com/igx/user-guide/2.0/OV/orin/system-overview.html",
        ),
        SourceLink(
            label="NVIDIA developer blog, September 21, 2022: ultra-high-speed frame rates with Clara Holoscan (the 10 ms, 220 ms and under-50 ms latency claims)",
            url="https://developer.nvidia.com/blog/powering-ultra-high-speed-frame-rates-in-ai-medical-devices-with-clara-holoscan-sdk",
        ),
        SourceLink(
            label="All About Circuits, July 6, 2026: NVIDIA's full-stack safety system for physical AI (isolation of the safety island, Agility as first adopter)",
            url="https://www.allaboutcircuits.com/news/nvidia-first-to-roll-out-full-stack-safety-system-for-physical-ai-in-robotics/",
        ),
        SourceLink(
            label="NVIDIA: IGX Thor module and board kit datasheet, February 2026 (PDF, read in full November 25, 2026: SoC, memory, networking, power, size, BMC and safety rows)",
            url="https://developer.download.nvidia.com/assets/igx/robotics-datasheet-igx-thor-module-board-kit-nvidia-us-4845700-web.pdf",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
FRAME_INTRO_TITLE = L(
    novice="What happens to one picture inside this computer, and what happens when the computer freezes",
    plain="One frame from camera to display, then the AI path hangs",
    standard="A frame's path through IGX, and the stop that does not wait for it",
    technical="IGX Thor: glass-to-glass frame ledger, AI-path hang, heartbeat-window stop",
    expert="IGX frame and stop trace",
)

FRAME_INTRO = L(
    novice=(
        "This computer sits inside a machine and watches through a camera. "
        "Each picture travels along the top of the drawing: out of the "
        "camera, across a network cable, through a program that finds "
        "things in it, and onto a screen. Every stage takes a little time, "
        "and the counters add those times up. Then the program freezes. "
        "The screen keeps showing its last picture, and the machine is "
        "still moving. Watch the bottom row of the drawing. A small, "
        "separate safety system notices the silence and stops the machine "
        "without any help from the frozen part. Play the timeline and "
        "watch which blocks light up."
    ),
    plain=(
        "IGX is an AI computer with a separate safety path. The trace "
        "first follows one video frame across the top of the map, from "
        "camera to display, adding up the time each stage takes. On the "
        "next frame the AI software hangs. The trace then follows the "
        "bottom of the map: the safety island misses its heartbeat, "
        "decides to stop, and the safety microcontroller drives the stop "
        "output. Play it and watch each stage light the part it runs on."
    ),
    standard=(
        "The trace follows one frame from the camera's glass to the "
        "display's glass through a Holoscan pipeline: capture, ingest "
        "over Ethernet, preprocessing, inference, rendering and scan-out, "
        "on a latency ledger whose stages sum exactly. On the next frame "
        "the application on the CPU complex hangs. The Functional Safety "
        "Island stops receiving its heartbeat, waits out its window, and "
        "decides; the safety microcontroller drives the safe-stop output; "
        "the machine stops with the AI stack still hung. Play the trace "
        "and watch each stage light the hardware it runs on. Every "
        "millisecond is illustrative."
    ),
    technical=(
        "Frame ledger: capture 8, ingest 3, preprocess 3, infer 14, render "
        "4, display 14 = 46 ms glass to glass. Stop ledger from the hang: "
        "heartbeat window 30, FSI decision 1, sMCU output 1, actuator 10 = "
        "42 ms. safeStopAsserted is computed from the requires graph and "
        "the hung set; safetyActionsDependingOnAiStack is 0 throughout. "
        "The window holds max dwell. All milliseconds illustrative; the "
        "stop chain is the twin's reading of NVIDIA's published parts."
    ),
    expert=(
        "46 ms frame ledger, CCPLEX hang, 30 ms heartbeat window, FSI to "
        "sMCU to safe stop in 42 ms. 0 safety actions on the AI stack."
    ),
)
