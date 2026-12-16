"""Component catalog for the NVIDIA IGX twin: backend data, not frontend
code, exactly like the other twins. Categories map onto the anatomy's regions
via ``region_ids`` so the UI can light up where an option lives. Copy is
written for a technically skilled reader new to the product: NVIDIA and
functional-safety vocabulary (FSI, sMCU, BMC, CCPLEX, Holoscan, RDMA, SIL,
safe torque off) is spelled out on first use. Figures are NVIDIA's, from the
sources in anatomy.py; anything else is labelled illustrative or as the
integrator's design."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_SOC = ["ccplex", "gpu", "memory"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform and form factor",
        blurb=L(
            standard=(
                "The same Thor system-on-chip sold as a module, a board, and "
                "two developer kits. They differ in what surrounds the chip, "
                "including which safety and management parts are fitted."
            ),
            novice=(
                "NVIDIA sells the same Thor chip in four forms: a bare "
                "module, a complete board, and two kits for developers. "
                "What differs is what surrounds the chip. That includes "
                "which of the safety parts and remote-management parts are "
                "fitted."
            ),
            expert=(
                "One Thor SoC as a module, a board and two developer kits, "
                "differing in surrounding parts, safety and management "
                "included."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The complete board, and the one this twin draws. "
                        "It measures 243.84 by 198.98 mm. It carries the "
                        "Thor module, a ConnectX-7 network card with two "
                        "sockets at 200 gigabits a second and two at 1 "
                        "gigabit, and a separate RTX PRO 6000 Blackwell "
                        "Max-Q graphics card. NVIDIA lists three safety "
                        "and management parts for it: a board management "
                        "controller for looking after it from a distance, "
                        "the Functional Safety Island built into the chip, "
                        "and a safety microcontroller on the board. With "
                        "the separate graphics card, NVIDIA quotes a top "
                        "calculating speed of 5,581 FP4 TFLOPS. Its page "
                        "for developers prints 5,511. NVIDIA does not sell "
                        "this board to end users directly. It is sold "
                        "through partner companies, who build it into a "
                        "finished product."
                    ),
                    expert=(
                        "A 243.84 x 198.98 mm board: Thor module, "
                        "ConnectX-7 with two 200 GbE QSFP112 and two 1 GbE "
                        "ports, and an RTX PRO 6000 Blackwell Max-Q. "
                        "NVIDIA lists a BMC, the on-chip FSI and a "
                        "carrier-board sMCU. Up to 5,581 FP4 TFLOPS with "
                        "the discrete GPU (the developer page prints "
                        "5,511). Sold through OEM partners."
                    ),
                ),
            ),
            CatalogOption(
                id="igx-t5000",
                name="IGX T5000 module",
                summary=(
                    "The system-on-module alone: the Thor chip and memory "
                    "on a 100 x 87 mm card, for a carrier board of your own."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "The bare module, for companies that design their "
                        "own board around it. It has four fast network "
                        "connections of up to 25 gigabits a second and 128 "
                        "GB of memory. NVIDIA prices it at $5,499 each "
                        "when a thousand are bought. The Functional Safety "
                        "Island comes with it, because the island is part "
                        "of the chip. The safety microcontroller and the "
                        "board management controller do not come with it. "
                        "Those are parts of the surrounding board, so a "
                        "designer who uses the bare module has to decide "
                        "whether to add them. NVIDIA's listing shows a "
                        "connection on the module, of a type called CAN, "
                        "meant for a safety microcontroller."
                    ),
                    expert=(
                        "The module: four multi-gigabit Ethernet "
                        "interfaces to 25 Gb/s, 128 GB, $5,499 at "
                        "thousand-unit quantities. The FSI comes with it, "
                        "being on the chip. The sMCU and BMC are "
                        "carrier-board parts and the designer's decision; "
                        "an sMCU CAN connection is listed for the purpose."
                    ),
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
                details=L(
                    standard=(
                        "A 243 x 112 x 57 mm box with one 5 GbE port, one "
                        "QSFP28 port split into four 25 GbE links, and Wi-Fi "
                        "6E, with no discrete GPU. NVIDIA's user guide says "
                        "its safety microcontroller is from Renesas. NVIDIA's "
                        "comparison lists no BMC for it, which is a useful "
                        "reminder that the BMC is not part of the safety chain: "
                        "this kit has the chain and not the controller."
                    ),
                    novice=(
                        "The smaller of the two kits for developers. It is "
                        "a box of 243 by 112 by 57 mm. It has one network "
                        "socket at 5 gigabits a second, one that divides "
                        "into four connections of 25 gigabits each, and "
                        "Wi-Fi. It has no separate graphics card. NVIDIA's "
                        "user guide says its safety microcontroller is "
                        "made by Renesas. NVIDIA's comparison table lists "
                        "no board management controller for it. That is a "
                        "useful reminder that the management controller is "
                        "not one of the safety parts. This kit has the "
                        "chain of safety parts and does not have the "
                        "controller."
                    ),
                    expert=(
                        "A 243 x 112 x 57 mm box: one 5 GbE port, one "
                        "QSFP28 split into four 25 GbE links, Wi-Fi 6E, no "
                        "discrete GPU. Renesas sMCU per the user guide. No "
                        "BMC listed, a reminder that the BMC is not in the "
                        "safety chain: this kit has the chain without the "
                        "controller."
                    ),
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
        blurb=L(
            standard=(
                "One chip carries the CPU complex and the GPU that run the "
                "application, and shares its die with the safety island."
            ),
            novice=(
                "A single chip holds the main processor part and the "
                "graphics processor, which together run the application. "
                "The safety island is on the same piece of silicon."
            ),
            expert=(
                "One chip carries the CCPLEX and GPU and shares its die "
                "with the safety island."
            ),
        ),
        limits="14 CPU cores, 2,560 GPU cores, 128 GB LPDDR5X at 273 GB/s; 40 to 130 W (NVIDIA)",
        region_ids=_SOC,
        options=[
            CatalogOption(
                id="thor-ccplex",
                name="CPU complex (CCPLEX)",
                summary="Fourteen Arm Neoverse-V3AE cores running the operating system and the application.",
                details=L(
                    standard=(
                        "The AE suffix marks Arm's automotive-enhanced cores, "
                        "designed with fault-detection features for "
                        "safety-related use. That makes the CPU complex a "
                        "better-behaved place to run software; it does not "
                        "make a large Linux application a safety function. In "
                        "the trace this complex is what hangs."
                    ),
                    novice=(
                        "The processor cores here are a design from Arm "
                        "whose name ends in AE. That stands for "
                        "automotive-enhanced, and it means the cores were "
                        "designed with built-in ways of detecting faults, "
                        "for uses where safety matters. This makes the "
                        "main processor part a more dependable place to "
                        "run software. It does not turn a large "
                        "application running on Linux into something that "
                        "can be trusted as a safety function. In the "
                        "twin's story, this part is what freezes."
                    ),
                    expert=(
                        "AE marks Arm's automotive-enhanced cores, with "
                        "fault-detection features for safety-related use. "
                        "A better-behaved place to run software; it does "
                        "not make a large Linux application a safety "
                        "function. In the trace this complex hangs."
                    ),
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
        blurb=L(
            standard=(
                "Processors on the same die as the AI processors, in a "
                "separate domain with their own power, clocks and pins."
            ),
            novice=(
                "Processors that sit on the same piece of silicon as the "
                "processors that do the artificial intelligence work. They "
                "form a separate group, with their own power, their own "
                "clock signals and their own connections to the outside."
            ),
            expert=(
                "On-die safety processors in a separate domain with their "
                "own power, clocks and pins."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA's announcement of its Halos safety system "
                        "describes the island as having its own "
                        "connections, power and clock signals, and as "
                        "physically separated from the main computing part "
                        "of the chip. Safety standards grade equipment by "
                        "how far it can be trusted. The general standard, "
                        "IEC 61508, has four grades called safety "
                        "integrity levels, SIL 1 to SIL 4. Capable of SIL "
                        "3 is a statement about how the island is "
                        "designed, and NVIDIA says the chip as a whole is "
                        "compatible up to SIL 2. NVIDIA's safety brief "
                        "keeps apart two things that are easy to mix up. "
                        "The first is mistakes built in during design, "
                        "which the standards call systematic failures. On "
                        "that, the way the chip and the safety software "
                        "were developed complies with the car industry's "
                        "standard, ISO 26262, up to its top grade, ASIL D, "
                        "and is compatible with IEC 61508 up to SIL 3. The "
                        "second is hardware faults that happen at random. "
                        "On that, the chip meets the lower grade ASIL B "
                        "and is compatible up to SIL 2, with SIL 3 for the "
                        "island. So the D describes how carefully it was "
                        "engineered, and the B describes how much its "
                        "hardware catches. In NVIDIA's Halos software a "
                        "program called the Safety Decision Maker runs on "
                        "the island. It follows a fixed set of rules, "
                        "sends the signals for a safe stop and adjusts a "
                        "robot's speed. In this twin it is the part that "
                        "times the heartbeat. One thing should be said "
                        "plainly. Being on the same piece of silicon is "
                        "not the same as being a separate chip. The island "
                        "shares its package with the thing it watches. "
                        "That is one reason a second safety part, the "
                        "safety microcontroller, exists."
                    ),
                    expert=(
                        "Per NVIDIA's Halos post: own I/O, power and "
                        "clocks, physically isolated from the main compute "
                        "domain. Capable of SIL 3 is a statement about the "
                        "island's design; the SoC as a whole is compatible "
                        "up to SIL 2. The brief separates systematic "
                        "failures (development process compliant with ISO "
                        "26262 up to ASIL D and compatible up to IEC 61508 "
                        "SIL 3) from random hardware failures (ASIL B, "
                        "compatible up to SIL 2, SIL 3 for the island). "
                        "Halos' Safety Decision Maker runs here; in this "
                        "twin it times the heartbeat. Same die is not "
                        "separate chip, which is one reason the sMCU "
                        "exists."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="safety-mcu",
        name="Safety microcontroller",
        blurb=L(
            standard=(
                "A separate chip on the carrier board with its own firmware: "
                "the last active part before the stop leaves the board."
            ),
            novice=(
                "A small, simple computer on a chip of its own, mounted on "
                "the board that the Thor module plugs into, and running "
                "its own program. It is the last working part before the "
                "stop signal leaves the board."
            ),
            expert=(
                "A separate carrier-board chip with its own firmware, the "
                "last active part before the stop leaves the board."
            ),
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
                details=L(
                    standard=(
                        "A designer building a carrier for the T5000 module "
                        "takes on the safety MCU as part of the design. A "
                        "thread on NVIDIA's developer forum asks for a design "
                        "guide for exactly this. The reaction this twin draws "
                        "would then be that designer's to specify and assess."
                    ),
                    novice=(
                        "A designer who builds their own board for the "
                        "bare T5000 module has to include a safety "
                        "microcontroller as part of that design. A "
                        "discussion on NVIDIA's developer forum asks for a "
                        "design guide for exactly this. The stop reaction "
                        "this twin draws would then be for that designer "
                        "to define, and to have assessed."
                    ),
                    expert=(
                        "A custom T5000 carrier makes the sMCU the "
                        "designer's responsibility; an NVIDIA forum thread "
                        "asks for a design guide for it. The reaction "
                        "drawn here would be that designer's to specify "
                        "and assess."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Board management controller",
        blurb=L(
            standard=(
                "Remote management of the board. It can reach the safety MCU "
                "and the chip; nothing in a stop waits for it."
            ),
            novice=(
                "Looking after the board from a distance. The part that "
                "does this can reach the safety microcontroller and the "
                "main chip. No step of stopping the machine waits for it."
            ),
            expert=(
                "Remote management: it can reach the sMCU and the SoC, and "
                "nothing in a stop waits for it."
            ),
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
                details=L(
                    standard=(
                        "Without a BMC, recovery of a hung system needs "
                        "physical access or the safety MCU's own console over "
                        "the debug port. The safety chain is unaffected, "
                        "which is the point of drawing the BMC to one side."
                    ),
                    novice=(
                        "A board with no management controller. If the "
                        "system freezes, getting it going again needs "
                        "someone to go to it, or to use the safety "
                        "microcontroller's own text connection through a "
                        "socket meant for engineers. The chain of safety "
                        "parts is not affected at all. That is the reason "
                        "the map draws the management controller off to "
                        "one side."
                    ),
                    expert=(
                        "With no BMC, recovering a hung system needs "
                        "physical access or the sMCU's console over the "
                        "debug port. The safety chain is unaffected, which "
                        "is why the BMC is drawn to one side."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sensor-io",
        name="Sensor input and networking",
        blurb=L(
            standard=(
                "How a frame gets from a sensor into memory the GPU reads, "
                "with as few copies as possible."
            ),
            novice=(
                "How a picture gets from a camera into the memory that the "
                "graphics processor reads, being copied as few times as "
                "possible on the way."
            ),
            expert=(
                "Sensor to GPU-readable memory with minimal copies."
            ),
        ),
        limits="T7000: 2x 200 GbE QSFP112 plus 2x 1 GbE; NVIDIA quotes twice IGX Orin's networking bandwidth",
        region_ids=["camera", "sensor-bridge", "connectx"],
        options=[
            CatalogOption(
                id="holoscan-sensor-bridge",
                name="Holoscan Sensor Bridge",
                summary="An FPGA board beside the sensor that sends its output as Ethernet packets.",
                details=L(
                    standard=(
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
                    novice=(
                        "The bridge does the job a capture card used to "
                        "do. The camera's data reaches the computer's "
                        "network card already divided into network "
                        "messages. NVIDIA's announcement of Halos "
                        "describes a safety method for the bridge that "
                        "works from one end of the connection to the "
                        "other, designed to grade SIL 2 of the standard "
                        "IEC 61508. It is meant for sensors whose data a "
                        "safety function depends on. There is one outside "
                        "measurement. A company called RidgeRun measured "
                        "about 36 to 42 milliseconds from camera lens to "
                        "screen through the bridge. That was on a Jetson "
                        "AGX Orin, which is a different and smaller "
                        "computer than the one in this twin."
                    ),
                    expert=(
                        "The bridge replaces a capture card: sensor data "
                        "arrives at the NIC already packetized. NVIDIA "
                        "describes an end-to-end safety protocol for it "
                        "designed to IEC 61508 SIL 2. RidgeRun measured "
                        "about 36 to 42 ms glass to glass through it on a "
                        "Jetson AGX Orin, a different and smaller "
                        "platform."
                    ),
                ),
            ),
            CatalogOption(
                id="connectx-7",
                name="ConnectX-7 with RDMA",
                summary="The network adapter that writes incoming frames directly into GPU-readable memory.",
                details=L(
                    standard=(
                        "RDMA (remote direct memory access) lets the adapter "
                        "deliver packet payloads to a memory region without "
                        "the operating system copying them. NVIDIA's 2022 "
                        "Holoscan post describes this path, with its Rivermax "
                        "software, as bypassing the CPU, and credits it for a "
                        "claimed 10 ms end to end on a 4K 240 Hz stream. That "
                        "figure is NVIDIA's, on unspecified hardware."
                    ),
                    novice=(
                        "RDMA stands for remote direct memory access. It "
                        "lets the network card put incoming data straight "
                        "into a chosen area of memory, without the "
                        "operating system having to copy it. A post NVIDIA "
                        "published about Holoscan in 2022 describes this "
                        "route, used with NVIDIA software called Rivermax, "
                        "as bypassing the main processor. The post claims "
                        "10 milliseconds from start to finish for a 4K "
                        "video stream at 240 pictures a second, and gives "
                        "this route the credit. That figure is NVIDIA's "
                        "own, and NVIDIA did not say what hardware it was "
                        "measured on."
                    ),
                    expert=(
                        "RDMA delivers payloads to a memory region with no "
                        "OS copy. NVIDIA's 2022 Holoscan post describes "
                        "this path, with Rivermax, as bypassing the CPU "
                        "and credits it for a claimed 10 ms end to end on "
                        "4K 240 Hz. NVIDIA's figure, unspecified hardware."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="discrete-gpu",
        name="Discrete GPU and display output",
        blurb=L(
            standard=(
                "A workstation graphics card beside the SoC, for rendering, "
                "more inference capacity, and driving displays."
            ),
            novice=(
                "A graphics card of the kind used in professional "
                "workstations, fitted alongside the main chip. It is there "
                "for drawing pictures, for running more artificial "
                "intelligence work, and for sending pictures to screens."
            ),
            expert=(
                "A workstation GPU beside the SoC for rendering, extra "
                "inference and display output."
            ),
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
        blurb=L(
            standard=(
                "The framework the frame pipeline is written in, and the "
                "long-support operating system under it."
            ),
            novice=(
                "The software toolkit that the chain of steps for each "
                "picture is written with, and beneath it an operating "
                "system that is supported for many years."
            ),
            expert=(
                "The pipeline framework and the long-support OS beneath "
                "it."
            ),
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
        blurb=L(
            standard=(
                "What runs on the island and the safety MCU, and what carries "
                "errors to them."
            ),
            novice=(
                "The programs that run on the safety island and the safety "
                "microcontroller, and the software that brings reports of "
                "errors to them."
            ),
            expert=(
                "What runs on the FSI and sMCU, and what carries errors to "
                "them."
            ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This option needs careful reading. It has two "
                        "halves. The half that sees, called the Safety AI "
                        "Monitor, is an artificial intelligence model and "
                        "runs on the graphics processor. The half that "
                        "decides, called the Safety Decision Maker, runs "
                        "on the safety island. So a safety function that "
                        "relies on spotting a person does rely on the "
                        "seeing half working. The design deals with that "
                        "in three ways. Every report from the seeing half "
                        "carries the time it was made. Reports that are "
                        "too old are thrown away. And if the seeing half "
                        "gets worse, the system falls back to a safe "
                        "state. None of this is covered by this twin's "
                        "count. The count covers the two reactions that "
                        "need no seeing at all."
                    ),
                    expert=(
                        "Handle with care. Perception (the Safety AI "
                        "Monitor) is AI on the GPU; decision (the Safety "
                        "Decision Maker) runs on the island. A function "
                        "that depends on seeing a person depends on "
                        "perception, and the design answers with "
                        "timestamps, stale-event rejection and a "
                        "safe-state fallback. Outside this twin's counter, "
                        "which covers the two perception-free reactions."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="stop-circuit",
        name="Stop circuit and the machine",
        blurb=L(
            standard=(
                "Where the stop goes after it leaves the board. This is the "
                "integrator's design, not an NVIDIA product."
            ),
            novice=(
                "Where the stop signal goes once it has left the board. "
                "The company that builds the finished machine designs this "
                "part. It is not something NVIDIA sells."
            ),
            expert=(
                "The stop's path off the board: the integrator's design, "
                "not an NVIDIA product."
            ),
        ),
        limits="Illustrative; NVIDIA publishes no stop circuit for IGX Thor",
        region_ids=["safe-stop", "machine"],
        options=[
            CatalogOption(
                id="stop-to-drive",
                name="Into a drive's safe-torque-off input",
                summary="The stop output removes a motor drive's ability to produce torque.",
                details=L(
                    standard=(
                        "Safe torque off (STO) is "
                        + term(
                            "safe torque off",
                            "a standard input on industrial motor drives: "
                            "when its signal is removed, the drive cannot "
                            "energize the motor",
                        )
                        + ". It is the wiring the trace assumes, with an "
                        "illustrative 10 ms for the drive to act. The "
                        "signal is normally built so that its absence "
                        "means stop, which is why a loss of board power "
                        "also takes the torque off. It does not brake."
                    ),
                    novice=(
                        "A drive is the unit that feeds and controls an "
                        "electric motor. Industrial drives have a standard "
                        "safety input called safe torque off, or STO. "
                        "While a signal is present on that input, the "
                        "drive works normally. When the signal is taken "
                        "away, the drive is unable to power the motor. The "
                        "twin's story assumes this wiring, and counts an "
                        "illustrative 10 milliseconds for the drive to "
                        "act. The signal is normally arranged so that its "
                        "absence means stop. That is why losing power to "
                        "the board also takes the force off the motor. It does "
                        "not brake it."
                    ),
                    expert=(
                        "STO is a standard drive input: with its signal "
                        "removed the drive cannot energize the motor. The "
                        "trace assumes this wiring with an illustrative 10 "
                        "ms for the drive to act. Absence means stop, so "
                        "loss of board power also removes torque, without braking."
                    ),
                ),
            ),
            CatalogOption(
                id="stop-to-safety-plc",
                name="Into a safety PLC",
                summary="The board reports to a certified safety controller that owns the machine's stop.",
                details=L(
                    standard=(
                        "In a factory cell a safety PLC (programmable logic "
                        "controller) usually owns the emergency stops, light "
                        "curtains and door switches already. The IGX board "
                        "then becomes one more input to it. This arrangement "
                        "keeps the certified stop logic where it already is "
                        "and treats the AI computer as a sensor that can ask "
                        "for a stop."
                    ),
                    novice=(
                        "A PLC, or programmable logic controller, is a "
                        "rugged computer that runs industrial machinery, "
                        "and a safety PLC is one certified for safety "
                        "work. In a factory work area there is usually one "
                        "already. It is in charge of the emergency stop "
                        "buttons, the light beams that detect a person "
                        "stepping in, and the switches on the doors. In "
                        "this arrangement the IGX board becomes one more "
                        "thing connected to it. The certified logic for "
                        "stopping stays where it already is. The "
                        "artificial intelligence computer is treated as a "
                        "sensor that is allowed to ask for a stop."
                    ),
                    expert=(
                        "In a factory cell a safety PLC usually already "
                        "owns the e-stops, light curtains and door "
                        "switches; the IGX board becomes one more input. "
                        "The certified stop logic stays put, and the AI "
                        "computer is a sensor that can request a stop."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lifecycle",
        name="Lifecycle and certification support",
        blurb=L(
            standard=(
                "How long the part can be bought, and what NVIDIA offers "
                "toward the customer's own certification."
            ),
            novice=(
                "How many years the part will stay on sale, and what "
                "NVIDIA provides to help a customer get their own finished "
                "product certified."
            ),
            expert=(
                "Availability horizon, and NVIDIA's contribution to the "
                "customer's certification."
            ),
        ),
        limits="10-year lifecycle; IGX Orin offered until 2033; T5000 and T7000 through April 2036",
        region_ids=["power"],
        options=[
            CatalogOption(
                id="ten-year-lifecycle",
                name="Ten-year availability and support",
                summary="Hardware availability, security updates and software maintenance for a decade from market availability.",
                details=L(
                    standard=(
                        "A surgical system can take years to clear regulators "
                        "and then stays in hospitals for many more. A part "
                        "that is withdrawn after three years forces a "
                        "redesign and a recertification. The ten-year "
                        "commitment, and industrial-grade parts with extended "
                        "operating temperatures, are much of what separates "
                        "IGX from NVIDIA's Jetson line built on the same chip."
                    ),
                    novice=(
                        "A surgical system can take years to be approved "
                        "by regulators, and then it stays in use in "
                        "hospitals for many more years. If a part inside "
                        "it is taken off sale after three years, the maker "
                        "has to redesign the product and have it approved "
                        "all over again. NVIDIA commits to keeping IGX "
                        "available for ten years, and builds it from "
                        "industrial-grade parts that work across a wider "
                        "range of temperatures. Those two things are much "
                        "of the difference between IGX and NVIDIA's Jetson "
                        "products, which are built on the same chip."
                    ),
                    expert=(
                        "A surgical system takes years to clear regulators "
                        "and stays fielded for many more; a part withdrawn "
                        "after three forces redesign and recertification. "
                        "The ten-year commitment and industrial-grade, "
                        "extended-temperature parts are much of what "
                        "separates IGX from Jetson on the same chip."
                    ),
                ),
            ),
            CatalogOption(
                id="halos-inspection-lab",
                name="Halos AI Systems Inspection Lab",
                summary="An accredited inspection body whose reports a customer takes to a certification agency.",
                details=L(
                    standard=(
                        "NVIDIA describes the lab as accredited by the ANSI "
                        "National Accreditation Board to ISO/IEC 17020. It "
                        "inspects elements such as the IGX module and issues "
                        "a certificate; the manufacturer still takes the "
                        "whole product to a certification body. The board "
                        "arrives with evidence, not with the machine's "
                        "certificate."
                    ),
                    novice=(
                        "NVIDIA runs an inspection laboratory as part of "
                        "its Halos safety programme. NVIDIA describes it "
                        "as accredited by the ANSI National Accreditation "
                        "Board under the standard for inspection "
                        "organisations, ISO/IEC 17020. The laboratory "
                        "inspects individual pieces such as the IGX module "
                        "and issues a certificate for them. The company "
                        "that makes the finished product still has to take "
                        "that whole product to a certification body. So "
                        "the board comes with evidence. It does not come "
                        "with a certificate for the machine."
                    ),
                    expert=(
                        "NVIDIA describes the lab as ANAB-accredited to "
                        "ISO/IEC 17020. It inspects elements such as the "
                        "IGX module and issues a certificate; the "
                        "manufacturer still takes the whole product to a "
                        "certification body. Evidence, not the machine's "
                        "certificate."
                    ),
                ),
            ),
        ],
    ),
]
