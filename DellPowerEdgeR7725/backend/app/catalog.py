"""The PowerEdge R7725 as a menu: what you choose, what limits the choice,
and why.

The R7725 is built to order. This catalog follows the question the twin
asks: where does memory go once the DIMM slots are full? Categories map to
anatomy regions via ``region_ids``; ``tests/test_catalog.py`` checks every
id resolves. Figures are from Dell's spec sheet, technical guide and CXL
card user's guide unless a line says otherwise.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb=L(
            standard=(
                "Dell's 17th-generation AMD rack servers come in one- and "
                "two-socket forms. The socket count sets how many memory "
                "channels, and so how many DIMM slots, the machine has."
            ),
            novice=(
                "Dell's 17th-generation AMD rack servers come with one "
                "processor socket or two. Each processor has a fixed number of "
                "memory channels, the paths it uses to talk to memory, and "
                "each channel serves one DIMM slot, the socket a memory module "
                "plugs into. So the number of processor sockets decides how "
                "many memory slots the machine has."
            ),
            expert=(
                "17th-generation AMD rack servers, one or two sockets; socket "
                "count fixes memory channels and so DIMM slots."
            ),
        ),
        limits="Dell supports its CXL memory card on the R7725 and the R7715 only.",
        region_ids=["epyc-cpu1", "epyc-cpu2"],
        options=[
            CatalogOption(
                id="r7725",
                name="PowerEdge R7725",
                summary="2U, two sockets, 24 DIMM slots, up to 6 TB in DIMMs.",
                details=(
                    "The subject of this twin. Two EPYC 9005 processors with "
                    "twelve memory channels each and one slot per channel. "
                    "Dell's technical guide lists two CXL builds for it, of "
                    "3,072 GB and 8,192 GB in total."
                ),
            ),
            CatalogOption(
                id="r7715",
                name="PowerEdge R7715",
                summary="The 2U single-socket sibling, also supported with the CXL card.",
                details=(
                    "One EPYC 9005 processor in the same 2U format. Half the "
                    "memory channels, so the slot ceiling arrives sooner; "
                    "Dell's CXL card guide lists it beside the R7725. Its "
                    "exact CXL builds are in that guide and are not "
                    "reproduced here."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processors",
        blurb=L(
            standard=(
                "AMD EPYC 9005: up to 192 cores a socket. Core count rises "
                "faster than memory channels do, which is where the memory "
                "question comes from."
            ),
            novice=(
                "The processors are AMD's EPYC 9005 family, with up to 192 "
                "cores in each socket. A core is one independent processing "
                "unit, and each one needs memory to work with. The number of "
                "cores rises faster than the number of memory channels does. "
                "That gap is why this server needs somewhere other than its "
                "slots to put memory."
            ),
            expert=(
                "EPYC 9005, up to 192 cores a socket. Cores outgrow memory "
                "channels; hence the memory question."
            ),
        ),
        limits="Up to 500 W per processor; some models require direct liquid cooling.",
        region_ids=["epyc-cpu1", "epyc-cpu2"],
        options=[
            CatalogOption(
                id="epyc-dense",
                name="EPYC 9005, dense-core models",
                summary="Up to 192 cores per socket for throughput and consolidation.",
                details=L(
                    standard=(
                        "The highest core counts in the family, built from "
                        "compact cores. Two of them give 384 cores sharing 24 "
                        "DIMM slots: 16 GB per core even with every slot at "
                        "256 GB. Virtualization and in-memory analytics at this "
                        "density are the workloads that ask for memory beyond "
                        "the slots."
                    ),
                    novice=(
                        "These models have the most cores in the family, because they "
                        "are built from compact cores. Two of them give 384 cores, and "
                        "those cores share 24 DIMM slots. Even with the largest "
                        "module, 256 GB, in every slot, that works out to 16 GB of "
                        "memory for each core. Running many virtual machines, or "
                        "analysing data held entirely in memory, at this density are "
                        "the kinds of work that ask for more memory than the slots can "
                        "hold."
                    ),
                    expert=(
                        "Top core counts, compact cores. 2 x 192 = 384 cores on 24 "
                        "slots: 16 GB per core at 24 x 256 GB. Dense virtualization "
                        "and in-memory analytics are what ask for memory beyond the "
                        "slots."
                    ),
                ),
            ),
            CatalogOption(
                id="epyc-frequency",
                name="EPYC 9005, fewer faster cores",
                summary="Lower core counts with more memory per core by default.",
                details=L(
                    standard=(
                        "With fewer cores the same 24 slots go further per "
                        "core, and the case for CXL memory rests on total "
                        "capacity rather than on the ratio. The maximum DIMM "
                        "speed depends on the processor model and how the slots "
                        "are populated (Dell's note)."
                    ),
                    novice=(
                        "With fewer cores, the same 24 slots give each core more "
                        "memory. The reason to add CXL memory (memory on expansion "
                        "cards) is then the total amount the server can hold, and not "
                        "the amount per core. Dell notes that the top speed the DIMMs "
                        "run at depends on which processor model is fitted and how the "
                        "slots are filled."
                    ),
                    expert=(
                        "Fewer cores, so more GB per core from the same 24 slots; CXL "
                        "is then a total-capacity case, not a ratio case. Maximum DIMM "
                        "speed depends on processor model and slot population (Dell's "
                        "note)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="dimms",
        name="DIMM memory",
        blurb=L(
            standard=(
                "Registered DDR5 DIMMs on the processors' own memory channels: "
                "the fast tier, and the one that runs out of slots."
            ),
            novice=(
                "Ordinary server memory: DDR5 modules of the registered kind "
                "(RDIMMs), plugged into slots wired straight to the "
                "processors' own memory channels. This is the fastest memory "
                "in the machine. It is also the kind that runs out of slots."
            ),
            expert=(
                "DDR5 RDIMMs on native channels: the fast tier, slot-limited."
            ),
        ),
        limits="24 slots, one per channel; RDIMM only; 6 TB maximum. CXL requires all 24 populated.",
        region_ids=["dimms-cpu1", "dimms-cpu2", "numa-node-0", "numa-node-1"],
        options=[
            CatalogOption(
                id="rdimm-256",
                name="24 x 256 GB RDIMM",
                summary="6,144 GB: the slot ceiling, and the base of the larger CXL build.",
                details=L(
                    standard=(
                        "The largest module in Dell's table. Every channel is "
                        "in use, so there is nothing left to add on the board. "
                        "Large modules cost more per gigabyte than mid-sized "
                        "ones, which is part of why memory elsewhere is "
                        "interesting at all."
                    ),
                    novice=(
                        "256 GB is the largest module in Dell's table. With one in "
                        "each of the 24 slots, every memory channel is in use and "
                        "nothing more can be added on the board. Large modules also "
                        "cost more for each gigabyte than mid-sized ones. That is part "
                        "of the reason memory placed somewhere other than the slots is "
                        "worth considering at all."
                    ),
                    expert=(
                        "Largest module Dell lists; all channels used, nothing left to "
                        "add on the board. Large modules cost more per GB, part of the "
                        "case for memory elsewhere."
                    ),
                ),
            ),
            CatalogOption(
                id="rdimm-96",
                name="24 x 96 GB RDIMM",
                summary="2,304 GB: the base of Dell's smaller CXL build.",
                details=L(
                    standard=(
                        "Dell's first supported CXL build pairs this with two "
                        "cards of four 96 GB modules, 3,072 GB in total. Here "
                        "the cards do not pass the platform's DIMM ceiling; "
                        "they add capacity without moving to larger, costlier "
                        "modules. Whether that is cheaper is a pricing "
                        "question this twin does not answer."
                    ),
                    novice=(
                        "Dell's first supported CXL build starts from these: 96 GB "
                        "modules in all 24 slots, plus two expansion cards that each "
                        "carry four more 96 GB modules, for 3,072 GB in total. That "
                        "total is below the most the DIMM slots could hold on their "
                        "own. So here the cards are not a way past the slot limit. "
                        "They are a way to add capacity without buying larger, "
                        "costlier modules. Whether that works out cheaper depends on "
                        "prices, and this twin does not answer it."
                    ),
                    expert=(
                        "Base of the smaller CXL build: plus two cards of 4 x 96 GB, "
                        "3,072 GB total. Below the DIMM ceiling, so the cards add "
                        "capacity without larger modules. Whether cheaper is a pricing "
                        "question the twin does not answer."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cxl",
        name="CXL memory expansion",
        blurb=L(
            standard=(
                "Memory outside the 24 slots: Dell's CXL Memory Expansion "
                "Add-In Card, a Type 3 device carrying four RDIMMs in a PCIe "
                "riser slot."
            ),
            novice=(
                "Memory that is not in the 24 slots. CXL, Compute Express "
                "Link, is a standard that lets a processor use memory on an "
                "expansion card as its own. Dell's CXL Memory Expansion Add-In "
                "Card carries four memory modules and plugs into a PCIe riser "
                "slot, the kind of slot a network card would use. The standard "
                "calls a device like this, one that offers memory and nothing "
                "else, Type 3."
            ),
            expert=(
                "Dell CXL Memory Expansion Add-In Card: Type 3, four RDIMMs, "
                "in a PCIe riser slot."
            ),
        ),
        limits=(
            "Type 3 only; at most two cards per processor; four DIMMs per "
            "card, no fewer; only Dell's listed builds; 256 GB modules not "
            "supported on the card."
        ),
        region_ids=["cxl-cards", "cxl-link", "numa-node-2"],
        options=[
            CatalogOption(
                id="cxl-4x128",
                name="Four cards, 4 x 128 GB each",
                summary="2,048 GB of CXL memory; 8,192 GB with 24 x 256 GB DIMMs.",
                details=L(
                    standard=(
                        "The build this twin draws, from Dell's technical guide "
                        "(Rev. A05). Two cards per processor, each on an "
                        "eight-lane port. It is the only listed build that "
                        "exceeds the 6 TB DIMM maximum. Dell's CXL card user's "
                        "guide, last updated earlier, shows only the smaller "
                        "build; the two documents differ and the newer one is "
                        "followed here."
                    ),
                    novice=(
                        "This is the build the twin draws, taken from Dell's technical "
                        "guide (Rev. A05). There are two cards for each processor. "
                        "Each card connects through a port of eight PCIe lanes. Of the "
                        "builds Dell lists, it is the only one that holds more than "
                        "the 6 TB the DIMM slots allow. Dell's two documents do not "
                        "agree here. The CXL card user's guide was last updated "
                        "earlier and shows only the smaller build. This twin follows "
                        "the newer document."
                    ),
                    expert=(
                        "The drawn build, per Dell's technical guide (Rev. A05): two "
                        "cards per processor, x8 each. The only listed build above the "
                        "6 TB DIMM maximum. The older CXL card user's guide shows only "
                        "the smaller build; the newer document is followed."
                    ),
                ),
            ),
            CatalogOption(
                id="cxl-2x96",
                name="Two cards, 4 x 96 GB each",
                summary="768 GB of CXL memory; 3,072 GB with 24 x 96 GB DIMMs.",
                details=(
                    "One card per processor, each on a sixteen-lane port. "
                    "Listed in both Dell documents. The card's DIMMs run at "
                    "4,400 MT/s in either build."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="presentation",
        name="How the memory is presented",
        blurb=L(
            standard=(
                "Firmware can hand CXL memory to the operating system in two "
                "ways, and the choice decides whether tiering is possible."
            ),
            novice=(
                "The server's firmware, the built-in software that starts the "
                "machine, has to tell the operating system about the CXL "
                "memory. It can do that in two ways. The choice decides "
                "whether the operating system can practise tiering, which "
                "means "
                + term("tiering (memory)", "keeping busy data in fast memory and quiet data in slower memory")
                + "."
            ),
            expert=(
                "Two firmware presentations of CXL memory; only one permits "
                "tiering."
            ),
        ),
        limits="A firmware setting; Dell's guide describes both modes.",
        region_ids=["numa-node-2", "cxl-cards"],
        options=[
            CatalogOption(
                id="special-purpose",
                name="Separate (special-purpose) memory",
                summary="The OS sees the CXL memory as its own range and its own NUMA node.",
                details=L(
                    standard=(
                        "Firmware marks the range as special-purpose memory. "
                        "Linux can then bring it online as ordinary system "
                        "memory on a node with no processors, know that it is "
                        "slower, and tier against it. This is the mode the "
                        "trace follows."
                    ),
                    novice=(
                        "In this mode the firmware labels the CXL memory as "
                        "special-purpose, a range kept apart from the rest. Linux can "
                        "then bring it into use as ordinary memory, placed on a NUMA "
                        "node of its own that has no processors. A NUMA node is the "
                        "operating system's name for a group of memory and the "
                        "processors nearest to it. Because the range is separate, "
                        "Linux knows it is slower, and can move data between it and "
                        "the fast memory on purpose. The trace follows this mode."
                    ),
                    expert=(
                        "Marked special-purpose by firmware; Linux onlines it as "
                        "system RAM on a CPU-less node, knows it is slower, and tiers "
                        "against it. The mode the trace follows."
                    ),
                ),
            ),
            CatalogOption(
                id="conventional",
                name="Merged with DDR memory",
                summary="CXL and DIMM memory appear as one resource.",
                details=L(
                    standard=(
                        "Simplest for an operating system that knows nothing "
                        "about CXL: there is just more memory. The cost is "
                        "that the OS cannot tell fast pages from slow ones, so "
                        "it cannot keep hot data off the link on purpose."
                    ),
                    novice=(
                        "In this mode the operating system is shown one pool of "
                        "memory, with the card's memory mixed in with the DIMMs. That "
                        "is the simplest arrangement for an operating system that "
                        "knows nothing about CXL. It sees more memory and nothing else "
                        "changes. The drawback is that it cannot tell which pages (the "
                        "blocks memory is handed out in) are on fast memory and which "
                        "are on slow. So it has no way to keep its busiest data off "
                        "the slower link deliberately."
                    ),
                    expert=(
                        "One merged pool: simplest for a CXL-unaware OS, but fast and "
                        "slow pages are indistinguishable, so hot data cannot be kept "
                        "off the link on purpose."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tiering",
        name="Operating-system tiering",
        blurb=L(
            standard=(
                "What turns a slower pool into a useful one: the kernel moving "
                "cold pages out and hot pages back. Linux's mechanisms, not "
                "Dell's."
            ),
            novice=(
                "A pool of slower memory is only useful if the right data is "
                "kept in it. The kernel, the core of the operating system, "
                "does this by moving pages that are rarely used (cold) out to "
                "the slow pool and pages in constant use (hot) back to fast "
                "memory. These are features of Linux. Dell does not supply "
                "them."
            ),
            expert=(
                "Kernel demotion of cold pages and promotion of hot ones. "
                "Linux mechanisms, not Dell's."
            ),
        ),
        limits=(
            "Kernel features and their defaults vary by distribution; Dell "
            "lists CXL features with partial support in Ubuntu 24.04."
        ),
        region_ids=["numa-node-0", "numa-node-1", "numa-node-2"],
        options=[
            CatalogOption(
                id="demote-promote",
                name="Demotion and promotion",
                summary="Cold pages are demoted on reclaim; hot pages are promoted by NUMA balancing.",
                details=L(
                    standard=(
                        "Two switches. With demotion enabled "
                        "(/sys/kernel/mm/numa/demotion_enabled), a full fast "
                        "node migrates cold pages to a slower node instead of "
                        "swapping them. With NUMA balancing in memory-tiering "
                        "mode (kernel.numa_balancing = 2), the kernel samples "
                        "accesses and moves hot pages to fast memory, up to a "
                        "rate limit. The trace assumes both."
                    ),
                    novice=(
                        "Linux has two switches for this. The first is demotion "
                        "(/sys/kernel/mm/numa/demotion_enabled). With it on, when the "
                        "fast memory fills up, the kernel moves pages that have not "
                        "been used lately to a slower node. Without it, those pages "
                        "would be swapped, that is, written out to a drive. The second "
                        "switch puts NUMA balancing into memory-tiering mode "
                        "(kernel.numa_balancing = 2). The kernel then samples which "
                        "pages are being used and moves the busy ones to fast memory, "
                        "up to a limit on how fast it may move them. The trace assumes "
                        "both switches are on."
                    ),
                    expert=(
                        "Demotion (/sys/kernel/mm/numa/demotion_enabled): a full fast "
                        "node migrates cold pages down instead of swapping. Promotion: "
                        "NUMA balancing in tiering mode (kernel.numa_balancing = 2) "
                        "samples accesses and moves hot pages up, rate-limited. The "
                        "trace assumes both."
                    ),
                ),
            ),
            CatalogOption(
                id="no-tiering",
                name="No tiering",
                summary="Pages stay where they first landed.",
                details=L(
                    standard=(
                        "The workload still fits and still runs. Whatever "
                        "spilled into CXL memory stays there, hot or not, which "
                        "is the trace's spill step made permanent: in the "
                        "twin's model, about 133 ns mean access instead of "
                        "about 105 ns."
                    ),
                    novice=(
                        "Without tiering the work still fits in memory and still runs. "
                        "But whatever overflowed onto the CXL cards stays there, "
                        "whether it is used constantly or hardly at all. This is the "
                        "spill step of the trace made permanent. In the twin's model "
                        "the average time to reach a piece of data is then about 133 "
                        "nanoseconds, where it would otherwise be about 105."
                    ),
                    expert=(
                        "Fits and runs, but spilled pages stay on CXL regardless of "
                        "heat: the trace's spill step made permanent, about 133 ns "
                        "mean access against about 105 ns in the twin's model."
                    ),
                ),
            ),
            CatalogOption(
                id="explicit-policy",
                name="Explicit placement by the administrator",
                summary="Bind or interleave a process across nodes with NUMA policy tools.",
                details=L(
                    standard=(
                        "An administrator can pin a process to DIMM nodes, or "
                        "interleave it across all three, without touching the "
                        "application's code. Useful when the kernel's view of "
                        "what is hot is wrong for the workload."
                    ),
                    novice=(
                        "An administrator can also decide by hand. NUMA policy tools "
                        "can pin a program to the nodes that hold DIMMs, or spread its "
                        "memory in turn across all three nodes, which is called "
                        "interleaving. Neither needs any change to the application's "
                        "own code. This is useful when the kernel's idea of which data "
                        "is busy does not match what the work really does."
                    ),
                    expert=(
                        "Bind a process to the DIMM nodes or interleave it across all "
                        "three, with no code change. For workloads where the kernel's "
                        "view of what is hot is wrong."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="PCIe slots",
        blurb=(
            "Up to eight PCIe Gen5 slots on risers. CXL cards take the "
            "same slots network cards and accelerators want."
        ),
        limits="Eight slots; riser configuration decides widths. CXL builds need specific risers.",
        region_ids=["pcie-slots", "cxl-cards"],
        options=[
            CatalogOption(
                id="slots-for-memory",
                name="Slots given to CXL cards",
                summary="Two or four slots become memory.",
                details=L(
                    standard=(
                        "Each card is a full-height, half-length, single-width "
                        "board. Four of them leave four slots for everything "
                        "else, and Dell ties the CXL builds to particular riser "
                        "configurations."
                    ),
                    novice=(
                        "Each CXL card is a full-height, half-length board one slot "
                        "wide. Four of them use four of the server's eight slots, "
                        "which leaves four for everything else. Dell also ties the CXL "
                        "builds to particular riser configurations, the riser being "
                        "the part that carries the slots."
                    ),
                    expert=(
                        "Full-height, half-length, single-width. Four cards leave four "
                        "slots; CXL builds need particular risers."
                    ),
                ),
            ),
            CatalogOption(
                id="slots-for-io",
                name="Slots for I/O and accelerators",
                summary="Network cards, storage controllers, or up to two double-wide GPUs.",
                details=(
                    "Dell lists up to two 450 W double-wide or six 75 W "
                    "single-wide GPUs. Whether a given mix of GPUs and CXL "
                    "cards is supported is a question for Dell's "
                    "configurator; the documents read for this twin do "
                    "not say."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and boot",
        blurb="Front bays for data, a separate module for the operating system.",
        limits="Up to 40 E3.S NVMe at the front; other backplanes for 2.5-inch and 3.5-inch drives.",
        region_ids=["e3s-nvme", "boss"],
        options=[
            CatalogOption(
                id="e3s-40",
                name="40 x E3.S Gen5 NVMe",
                summary="The densest front bay option.",
                details=L(
                    standard=(
                        "EDSFF E3.S is "
                        + "the drive shape that replaces 2.5-inch U.2 in dense servers"
                        + ". CXL memory modules in this shape "
                        "exist from memory vendors, but Dell's R7725 documents "
                        "describe these bays as NVMe only."
                    ),
                    novice=(
                        "E3.S is a drive shape from the EDSFF family. In densely "
                        "packed servers it replaces the older 2.5-inch U.2 drive. "
                        "Memory vendors do make CXL memory modules in this same shape. "
                        "Dell's documents for the R7725, however, describe these bays "
                        "as taking NVMe drives only."
                    ),
                    expert=(
                        "EDSFF E3.S, the successor to 2.5-inch U.2 in dense servers. "
                        "E3.S CXL memory modules exist, but Dell documents these bays "
                        "as NVMe only."
                    ),
                ),
            ),
            CatalogOption(
                id="boss-boot",
                name="BOSS boot module",
                summary="Two mirrored M.2 drives for the operating system.",
                details=(
                    "Keeps the OS off the data drives. Swap space would "
                    "normally live on a drive too; in the trace none is "
                    "used."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb="OCP NIC 3.0 cards at the rear, plus whatever goes in the PCIe slots.",
        limits="Two OCP NIC 3.0 positions.",
        region_ids=["ocp-nic"],
        options=[
            CatalogOption(
                id="ocp-nic-3",
                name="OCP NIC 3.0 card",
                summary="A rear-serviceable network card that does not use a riser slot.",
                details=(
                    "Because it has its own position, the network card does "
                    "not compete with CXL cards for riser slots, which "
                    "matters once four of eight are memory."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-cooling",
        name="Power and cooling",
        blurb=(
            "Two 500 W processors, 24 large DIMMs and four memory cards "
            "are a lot of heat for 2U."
        ),
        limits="Supplies from 800 W to 3,200 W; up to six fans; liquid cooling required for some configurations.",
        region_ids=["psus", "fans"],
        options=[
            CatalogOption(
                id="psu-2400",
                name="2,400 W Titanium supplies",
                summary="The pair the trace assumes.",
                details=(
                    "One of several ratings Dell lists. The trace's "
                    "wattages are illustrative and stay under one supply, "
                    "so the pair remains redundant."
                ),
            ),
            CatalogOption(
                id="air-cooling",
                name="Air cooling",
                summary="Up to six hot-plug fans.",
                details=(
                    "Airflow is the stated reason the CXL card stops at "
                    "128 GB modules: Dell says 256 GB modules on the card "
                    "cannot be thermally supported."
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling",
                summary="Cold plates on the processors, for the hottest models.",
                details=L(
                    standard=(
                        "Optional, and required by Dell for certain processor "
                        "models and configurations. It cools the processors; "
                        "the DIMMs and cards are still air-cooled."
                    ),
                    novice=(
                        "Direct liquid cooling puts cold plates, through which coolant "
                        "flows, on the processors. It is optional, and Dell requires "
                        "it for certain processor models and configurations. It cools "
                        "only the processors. The DIMMs and the CXL cards still rely "
                        "on air."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="iDRAC10 inventories the cards and their DIMMs like any other hardware.",
        limits="Dell advises against customers installing or removing CXL cards or their DIMMs themselves.",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac10",
                name="iDRAC10",
                summary="The always-on management controller.",
                details=L(
                    standard=(
                        "Boots on standby power before the host. A CXL build "
                        "is a factory configuration: Dell's memory page says "
                        "customers should not add or remove the cards or the "
                        "modules on them."
                    ),
                    novice=(
                        "iDRAC10 is the server's management controller. It runs on "
                        "standby power, so it starts before the main system does. For "
                        "the owner the point to know is that a CXL build is a factory "
                        "configuration. Dell's memory page says customers should not "
                        "add or remove the cards or the modules on them."
                    ),
                ),
            ),
        ],
    ),
]
