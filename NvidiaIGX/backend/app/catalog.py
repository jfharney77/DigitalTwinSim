"""Component catalog for the NVIDIA IGX twin: backend data, not frontend
code, exactly like the other twins. Categories map onto the anatomy's regions
via ``region_ids`` so the UI can light up where an option lives. Copy is
written for a technically skilled reader new to the product: NVIDIA and
functional-safety vocabulary (FSI, sMCU, BMC, CCPLEX, Holoscan, RDMA, SIL,
safe torque off) is spelled out on first use. Figures are NVIDIA's, from the
sources in anatomy.py; anything else is labelled illustrative or as the
integrator's design."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_SOC = ["ccplex", "gpu", "memory"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform and form factor",
        blurb=(
            "The same Thor system-on-chip sold as a module, a board, and "
            "two developer kits. They differ in what surrounds the chip, "
            "including which safety and management parts are fitted."
        ),
        limits="Developer kits from distributors; the T5000 and T7000 through OEM partners; listed as available through April 2036",
        region_ids=[*_SOC, "smcu", "bmc"],
        options=[
            CatalogOption(
                id="igx-t7000",
                name="IGX T7000 board kit",
                summary=(
                    "The board this twin draws: Thor module, ConnectX-7, a "
                    "discrete RTX card, a BMC and the safety parts."
                ),
                details=(
                    "A 243.84 x 198.98 mm board carrying the Thor module "
                    "with two 200 GbE QSFP112 ports and two 1 GbE ports on "
                    "a ConnectX-7 adapter, and an RTX PRO 6000 Blackwell "
                    "Max-Q card. NVIDIA lists a board management controller "
                    "for it, the Functional Safety Island on the chip, and "
                    "a safety microcontroller on the carrier board. NVIDIA "
                    "quotes up to 5,581 FP4 TFLOPS with the discrete GPU "
                    "(its developer page prints 5,511). It is sold through "
                    "OEM partners who build it into a finished product."
                ),
            ),
            CatalogOption(
                id="igx-t5000",
                name="IGX T5000 module",
                summary=(
                    "The system-on-module alone: the Thor chip and memory "
                    "on a 100 x 87 mm card, for a carrier board of your own."
                ),
                details=(
                    "The module has four multi-gigabit Ethernet interfaces "
                    "at up to 25 Gb/s and 128 GB of memory, and NVIDIA "
                    "prices it at $5,499 in thousand-unit quantities. The "
                    "Functional Safety Island comes with it, because the "
                    "island is on the chip. A safety microcontroller and a "
                    "BMC do not: they are carrier-board parts, so a "
                    "designer using the bare module decides whether to add "
                    "them. NVIDIA's listing shows an sMCU CAN connection "
                    "for the purpose."
                ),
            ),
            CatalogOption(
                id="igx-thor-devkit",
                name="IGX Thor Developer Kit",
                summary=(
                    "The T7000-class hardware in an enclosure, for "
                    "development; $18,000 list."
                ),
                details=(
                    "A 382.7 x 262.7 x 151.2 mm system with the RTX PRO "
                    "6000 Blackwell card, ConnectX-7 with two 200 GbE "
                    "ports, a BMC, the safety island and a safety MCU on "
                    "the carrier. It is what a team buys to write and "
                    "measure a pipeline before an OEM board exists. NVIDIA "
                    "says it is available from distributors worldwide."
                ),
            ),
            CatalogOption(
                id="igx-thor-devkit-mini",
                name="IGX Thor Developer Kit Mini",
                summary=(
                    "A small enclosed kit built on the T5000 module with a "
                    "safety MCU and no BMC; $7,000 list."
                ),
                details=(
                    "A 243 x 112 x 57 mm box with one 5 GbE port, one "
                    "QSFP28 port split into four 25 GbE links, and Wi-Fi "
                    "6E, with no discrete GPU. NVIDIA's user guide says "
                    "its safety microcontroller is from Renesas. NVIDIA's "
                    "comparison lists no BMC for it, which is a useful "
                    "reminder that the BMC is not part of the safety chain: "
                    "this kit has the chain and not the controller."
                ),
            ),
            CatalogOption(
                id="igx-orin-700",
                name="IGX Orin 700 (previous generation)",
                summary=(
                    "The earlier IGX board on the Orin system-on-chip, "
                    "still supplied but not recommended for new designs."
                ),
                details=(
                    "IGX Orin paired the Orin chip (Arm Cortex-A78AE cores "
                    "and an Ampere-generation GPU) with 64 GB of memory, a "
                    "ConnectX-7 with two 100 GbE ports, a BMC module and "
                    "an Infineon safety microcontroller. NVIDIA marks it "
                    "not recommended for new designs and says the lineup "
                    "will be offered until 2033. The published safety "
                    "documentation is more detailed for Orin than for "
                    "Thor, so several of this twin's descriptions of how "
                    "the BMC and safety MCU relate are sourced from the "
                    "Orin documents and say so."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="soc",
        name="Thor system-on-chip: the AI stack's processors",
        blurb=(
            "One chip carries the CPU complex and the GPU that run the "
            "application, and shares its die with the safety island."
        ),
        limits="14 CPU cores, 2,560 GPU cores, 128 GB LPDDR5X at 273 GB/s; 40 to 130 W (NVIDIA)",
        region_ids=_SOC,
        options=[
            CatalogOption(
                id="thor-ccplex",
                name="CPU complex (CCPLEX)",
                summary="Fourteen Arm Neoverse-V3AE cores running the operating system and the application.",
                details=(
                    "The AE suffix marks Arm's automotive-enhanced cores, "
                    "designed with fault-detection features for "
                    "safety-related use. That makes the CPU complex a "
                    "better-behaved place to run software; it does not "
                    "make a large Linux application a safety function. In "
                    "the trace this complex is what hangs."
                ),
            ),
            CatalogOption(
                id="thor-igpu",
                name="Integrated Blackwell GPU",
                summary="A 2,560-core GPU with fifth-generation Tensor Cores; up to 2,070 FP4 TFLOPS by NVIDIA's figure.",
                details=(
                    "NVIDIA describes IGX Thor as up to eight times the "
                    "integrated-GPU AI compute of IGX Orin. In the trace "
                    "it converts, resizes and runs inference on each "
                    "frame. It reads the frame from the same memory the "
                    "network adapter wrote it to."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="safety-island",
        name="Functional Safety Island",
        blurb=(
            "Processors on the same die as the AI processors, in a "
            "separate domain with their own power, clocks and pins."
        ),
        limits="IEC 61508 SIL 3 capable, by NVIDIA's description; a rating for a finished machine needs the integrator's own assessment",
        region_ids=["fsi"],
        options=[
            CatalogOption(
                id="fsi-on-soc",
                name="FSI on the Thor SoC",
                summary=(
                    "An independent, redundant set of processors with its "
                    "own real-time operating system."
                ),
                details=(
                    "NVIDIA's Halos post describes the island as having "
                    "its own I/O, power and clocks and being physically "
                    "isolated from the main compute domain. The safety "
                    "integrity level (SIL) scale of IEC 61508 runs from 1 "
                    "to 4; capable of SIL 3 is a statement about the "
                    "island's design, and NVIDIA says the SoC as a whole "
                    "is compatible up to SIL 2. NVIDIA's safety brief "
                    "separates two things that are easy to run together. "
                    "For systematic failures, the development process of "
                    "the chip and of the safety software is compliant "
                    "with ISO 26262 up to ASIL D and compatible up to IEC "
                    "61508 SIL 3. For random hardware failures, the chip "
                    "meets ASIL B and is compatible up to SIL 2, with SIL "
                    "3 for the island. So the D is about how it was "
                    "engineered and the B is about what its hardware "
                    "catches. In NVIDIA's Halos "
                    "software the Safety Decision Maker, a finite state "
                    "machine that issues safe-stop signals and adjusts a "
                    "robot's speed, runs here. In this twin it is the part "
                    "that times the heartbeat. It is honest to say that "
                    "same die is not the same as separate chip: the "
                    "island shares a package with what it watches, which "
                    "is one reason a second part, the safety MCU, exists."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="safety-mcu",
        name="Safety microcontroller",
        blurb=(
            "A separate chip on the carrier board with its own firmware: "
            "the last active part before the stop leaves the board."
        ),
        limits="Fitted on the T7000 and both developer kits; a carrier-board decision with the bare T5000 module",
        region_ids=["smcu", "safe-stop"],
        options=[
            CatalogOption(
                id="smcu-on-carrier",
                name="Safety MCU on the carrier board",
                summary=(
                    "A microcontroller with real-time firmware that "
                    "receives hardware errors and can act on the board's "
                    "power and outputs."
                ),
                details=(
                    "NVIDIA's Thor documentation names Renesas for the "
                    "Developer Kit Mini and lists console commands for "
                    "power, reset, pin state and thermal monitoring. On "
                    "IGX Orin the part was an Infineon AURIX and, by "
                    "NVIDIA's description, directly controlled the chip's "
                    "power and recovery pins. NVIDIA's Safety Extension "
                    "Package dispatches hardware errors to it and to the "
                    "island. The Orin reference firmware is the one place "
                    "NVIDIA documents a heartbeat and a stop in detail: "
                    "the safety MCU polled the CPU complex every 3 "
                    "seconds, sent PAUSE to a customer's FPGA when the "
                    "reply stopped and STOP if it had not come back in 3 "
                    "minutes, and sent STOP when the island raised its "
                    "safe-state signal for a critical hardware fault. "
                    "Those are a developer kit's defaults in seconds and "
                    "minutes, far slower than this twin's illustrative "
                    "milliseconds, and NVIDIA has published no equivalent "
                    "for IGX Thor. "
                    "The part number on the T7000 is not stated in the "
                    "sources this twin read, and neither is the pin that "
                    "would drive a stop."
                ),
            ),
            CatalogOption(
                id="smcu-custom-carrier",
                name="Your own safety MCU on a custom carrier",
                summary=(
                    "With the bare module, the designer chooses and "
                    "programs the safety microcontroller."
                ),
                details=(
                    "A designer building a carrier for the T5000 module "
                    "takes on the safety MCU as part of the design. A "
                    "thread on NVIDIA's developer forum asks for a design "
                    "guide for exactly this. The reaction this twin draws "
                    "would then be that designer's to specify and assess."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Board management controller",
        blurb=(
            "Remote management of the board. It can reach the safety MCU "
            "and the chip; nothing in a stop waits for it."
        ),
        limits="Reference BMC on the T7000 and the Developer Kit; none on the Developer Kit Mini",
        region_ids=["bmc"],
        options=[
            CatalogOption(
                id="bmc-reference",
                name="Reference BMC",
                summary=(
                    "A small management computer for consoles, power "
                    "control and firmware updates from elsewhere."
                ),
                details=(
                    "On IGX Orin the BMC ran Linux built with Yocto on an "
                    "OpenBMC base and, by NVIDIA's BMC guide, provided the "
                    "channel for safety-MCU firmware updates and consoles "
                    "to the MCU and the chip. NVIDIA calls the IGX Thor "
                    "part a reference BMC without publishing the same "
                    "detail. It is the edge counterpart of the controller "
                    "in the DellIDRAC twin, and DellNativeEdge covers "
                    "managing a whole estate of such machines."
                ),
            ),
            CatalogOption(
                id="bmc-none",
                name="No BMC",
                summary="The Developer Kit Mini and bare-module designs manage the board some other way.",
                details=(
                    "Without a BMC, recovery of a hung system needs "
                    "physical access or the safety MCU's own console over "
                    "the debug port. The safety chain is unaffected, "
                    "which is the point of drawing the BMC to one side."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sensor-io",
        name="Sensor input and networking",
        blurb=(
            "How a frame gets from a sensor into memory the GPU reads, "
            "with as few copies as possible."
        ),
        limits="T7000: 2x 200 GbE QSFP112 plus 2x 1 GbE; NVIDIA quotes twice IGX Orin's networking bandwidth",
        region_ids=["camera", "sensor-bridge", "connectx"],
        options=[
            CatalogOption(
                id="holoscan-sensor-bridge",
                name="Holoscan Sensor Bridge",
                summary="An FPGA board beside the sensor that sends its output as Ethernet packets.",
                details=(
                    "The bridge replaces a capture card: sensor data "
                    "arrives at the computer's network adapter already "
                    "packetized. NVIDIA's Halos post describes an "
                    "end-to-end safety protocol for it designed to IEC "
                    "61508 SIL 2, meant for sensors whose data a safety "
                    "function relies on. A third-party measurement by "
                    "RidgeRun on a Jetson AGX Orin, a different and "
                    "smaller platform, found about 36 to 42 ms glass to "
                    "glass through the bridge."
                ),
            ),
            CatalogOption(
                id="connectx-7",
                name="ConnectX-7 with RDMA",
                summary="The network adapter that writes incoming frames directly into GPU-readable memory.",
                details=(
                    "RDMA (remote direct memory access) lets the adapter "
                    "deliver packet payloads to a memory region without "
                    "the operating system copying them. NVIDIA's 2022 "
                    "Holoscan post describes this path, with its Rivermax "
                    "software, as bypassing the CPU, and credits it for a "
                    "claimed 10 ms end to end on a 4K 240 Hz stream. That "
                    "figure is NVIDIA's, on unspecified hardware."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="discrete-gpu",
        name="Discrete GPU and display output",
        blurb=(
            "A workstation graphics card beside the SoC, for rendering, "
            "more inference capacity, and driving displays."
        ),
        limits="Up to 300 W for the discrete GPU, on top of the module's 40 to 130 W (NVIDIA)",
        region_ids=["dgpu", "display"],
        options=[
            CatalogOption(
                id="rtx-pro-6000",
                name="RTX PRO 6000 Blackwell Max-Q",
                summary="The card on the T7000 and the Developer Kit: 24,064 cores and 96 GB of GDDR7.",
                details=(
                    "NVIDIA's post says this card adds 3,511 (it prints "
                    "the unit as FP4 TOPS), the difference between the "
                    "datasheet's 2,070 and 5,581 FP4 TFLOPS. "
                    "This twin uses it to composite the overlay and scan "
                    "out to the display, which is one reasonable division "
                    "of work and not the only one."
                ),
            ),
            CatalogOption(
                id="rtx-pro-5000",
                name="RTX PRO 5000 Blackwell",
                summary="A smaller card NVIDIA lists for a T5000-based board kit: 14,080 cores and 48 GB.",
                details=(
                    "NVIDIA's comparison table lists this card with 48 GB "
                    "of GDDR7 for a board built on the T5000. The table's "
                    "columns were ambiguous in the form this twin could "
                    "read, so treat the pairing as probable, not "
                    "confirmed."
                ),
            ),
            CatalogOption(
                id="igpu-only",
                name="Integrated GPU only",
                summary="No discrete card: the SoC's GPU renders and drives the display itself.",
                details=(
                    "The Developer Kit Mini and bare-module designs run "
                    "this way, inside the module's 40 to 130 W. The frame "
                    "ledger would lose nothing in principle; the pipeline "
                    "has less GPU to share between inference and drawing."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sensor-software",
        name="Sensor-processing software",
        blurb=(
            "The framework the frame pipeline is written in, and the "
            "long-support operating system under it."
        ),
        limits="NVIDIA AI Enterprise - IGX: a 10-year long-term-support branch (NVIDIA)",
        region_ids=["ccplex", "gpu"],
        options=[
            CatalogOption(
                id="holoscan-sdk",
                name="Holoscan SDK",
                summary="A framework in which an application is a graph of operators that pass frames along.",
                details=(
                    "Operators cover capture, format conversion, "
                    "inference and visualization (Holoviz), and a "
                    "scheduler on the CPU complex runs them. NVIDIA "
                    "publishes a flow-benchmarking tool that measures a "
                    "pipeline's end-to-end latency per frame, which is "
                    "the right way to replace this twin's illustrative "
                    "ledger with measured lines. A 2024 paper from NVIDIA "
                    "authors studies how to make that latency more "
                    "predictable when several applications share a GPU. "
                    "Its design puts compute and graphics on separate "
                    "GPUs, the same division this twin draws, and reports "
                    "a maximum latency 21 to 30% lower than one shared "
                    "GPU for up to five endoscopy applications, measured "
                    "on an x86 workstation and not on IGX."
                ),
            ),
            CatalogOption(
                id="ai-enterprise-igx",
                name="NVIDIA AI Enterprise - IGX",
                summary="The supported software stack, with frameworks held at fixed versions for ten years.",
                details=(
                    "A medical device or a production line is certified "
                    "with particular software versions and cannot follow "
                    "a fast release train. NVIDIA offers a long-term "
                    "branch with version-locked frameworks and two "
                    "support levels for that reason. Canonical's Ubuntu "
                    "and Red Hat's software are named by NVIDIA as "
                    "operating-system partners."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="safety-software",
        name="Safety software",
        blurb=(
            "What runs on the island and the safety MCU, and what carries "
            "errors to them."
        ),
        limits="Halos Core is in early access (NVIDIA, June 2026)",
        region_ids=["fsi", "smcu"],
        options=[
            CatalogOption(
                id="safety-extension-package",
                name="Safety Extension Package (SEP)",
                summary="Software that collects hardware errors and dispatches them to the island and the safety MCU.",
                details=(
                    "NVIDIA describes SEP as a collection and dispatch "
                    "mechanism for hardware errors to the FSI and the "
                    "safety MCU. Its product brief lists diagnostic "
                    "monitoring, monitoring of the safe state, and a "
                    "heartbeat mechanism at various layers. The second "
                    "safety action in this twin's map, a stop on a "
                    "reported fault, stands for this path."
                ),
            ),
            CatalogOption(
                id="halos-core",
                name="Halos Core and Halos OS",
                summary="NVIDIA's safety software for IGX Thor, in a Linux form and a Linux-with-QNX form.",
                details=(
                    "Halos Core includes real-time firmware for the "
                    "island and the safety MCU and a safety communication "
                    "protocol NVIDIA calls Edge Safety Link. In the form "
                    "with QNX, a hypervisor divides the CPU complex into "
                    "isolated virtual machines so that safety-related "
                    "software and general AI workloads cannot interfere. "
                    "NVIDIA says TÜV SÜD and TÜV Rheinland have assessed "
                    "the platform against IEC 61508 and ISO 13849, and "
                    "that Halos Core is in early access."
                ),
            ),
            CatalogOption(
                id="outside-in-agent",
                name="Halos outside-in safety AI agent",
                summary="A reference design in which fixed cameras watch a work area and a state machine on the island slows or stops the robot.",
                details=(
                    "This one deserves care. Its perception, the Safety "
                    "AI Monitor, is AI and runs on the GPU. Its decision, "
                    "the Safety Decision Maker, runs on the island. So a "
                    "safety function that depends on seeing a person does "
                    "depend on perception working, and the design answers "
                    "that with timestamps, stale-event rejection and a "
                    "fallback to a safe state when perception degrades. "
                    "It is outside this twin's counter, which covers the "
                    "two reactions that need no perception at all."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="stop-circuit",
        name="Stop circuit and the machine",
        blurb=(
            "Where the stop goes after it leaves the board. This is the "
            "integrator's design, not an NVIDIA product."
        ),
        limits="Illustrative; NVIDIA publishes no stop circuit for IGX Thor",
        region_ids=["safe-stop", "machine"],
        options=[
            CatalogOption(
                id="stop-to-drive",
                name="Into a drive's safe-torque-off input",
                summary="The stop output removes a motor drive's ability to produce torque.",
                details=(
                    "Safe torque off (STO) is a standard input on "
                    "industrial motor drives: when its signal is removed, "
                    "the drive cannot energize the motor. It is the "
                    "wiring the trace assumes, with an illustrative 10 ms "
                    "for the drive to act. The signal is normally built "
                    "so that its absence means stop, which is why a loss "
                    "of board power also stops the machine."
                ),
            ),
            CatalogOption(
                id="stop-to-safety-plc",
                name="Into a safety PLC",
                summary="The board reports to a certified safety controller that owns the machine's stop.",
                details=(
                    "In a factory cell a safety PLC (programmable logic "
                    "controller) usually owns the emergency stops, light "
                    "curtains and door switches already. The IGX board "
                    "then becomes one more input to it. This arrangement "
                    "keeps the certified stop logic where it already is "
                    "and treats the AI computer as a sensor that can ask "
                    "for a stop."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Lifecycle and certification support",
        blurb=(
            "How long the part can be bought, and what NVIDIA offers "
            "toward the customer's own certification."
        ),
        limits="10-year lifecycle; IGX Orin offered until 2033; T5000 and T7000 through April 2036",
        region_ids=["power"],
        options=[
            CatalogOption(
                id="ten-year-lifecycle",
                name="Ten-year availability and support",
                summary="Hardware availability, security updates and software maintenance for a decade from market availability.",
                details=(
                    "A surgical system can take years to clear regulators "
                    "and then stays in hospitals for many more. A part "
                    "that is withdrawn after three years forces a "
                    "redesign and a recertification. The ten-year "
                    "commitment, and industrial-grade parts with extended "
                    "operating temperatures, are much of what separates "
                    "IGX from NVIDIA's Jetson line built on the same chip."
                ),
            ),
            CatalogOption(
                id="halos-inspection-lab",
                name="Halos AI Systems Inspection Lab",
                summary="An accredited inspection body whose reports a customer takes to a certification agency.",
                details=(
                    "NVIDIA describes the lab as accredited by the ANSI "
                    "National Accreditation Board to ISO/IEC 17020. It "
                    "inspects elements such as the IGX module and issues "
                    "a certificate; the manufacturer still takes the "
                    "whole product to a certification body. The board "
                    "arrives with evidence, not with the machine's "
                    "certificate."
                ),
            ),
        ],
    ),
]
