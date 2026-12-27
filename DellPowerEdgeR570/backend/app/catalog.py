"""The R570's options, as data: what a buyer chooses, and which of those
choices the packing engine takes as an input.

Every number here is from Dell's Installation and Service Manual (Rev. A02)
or from Dell's US configurator as read on 2026-12-05; the README lists which.
Prices are not shown: the one price read, the US store's starting price, is
for a build none of these scenarios use.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "One socket, so one choice, and it sets two of the server's four "
            "limits at once: how many cores it has and how much memory it can "
            "hold. Intel Xeon 6 comes in two core types. The R770 twin's "
            "catalog explains the difference between them; here the point is "
            "what each does to sizing."
        ),
        limits=(
            "One processor. E-core: up to 144 cores, memory ceiling 1 TB. "
            "P-core: up to 86 cores, memory ceiling 4 TB. Dell's pages say "
            "\"with R1S option\" on the P-core line and do not define it."
        ),
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="e-core-144", name="Xeon 6 6780E, 144 E-cores",
                summary="The most cores the R570 takes: 144, one thread each.",
                details=(
                    "Dell's configurator lists two 144-core E-core parts, the "
                    "6766E and the 6780E. E-cores do not run two threads per "
                    "core, so 144 cores is 144 threads. With this processor "
                    "Dell's manual lists 32 GB and 64 GB memory modules only, "
                    "which caps the server at 1 TB. That is about 7 GB of "
                    "memory per core at most, so a fleet that wants more "
                    "memory than that per vCPU fills the memory first and "
                    "leaves cores idle. This is the engine's default."
                ),
            ),
            CatalogOption(
                id="e-core-96", name="Xeon 6 6740E, 96 E-cores",
                summary="A mid E-core part: 96 cores under the same 1 TB ceiling.",
                details=(
                    "Dell lists 96-core E-core parts (the 6731E and 6740E). "
                    "The memory ceiling is the E-core ceiling, 1 TB, whatever "
                    "the core count. Run the memory-heavy fleet on this part "
                    "and on the 144-core part and the server count is the "
                    "same: the extra 48 cores bought nothing, because memory "
                    "was the limit both times."
                ),
            ),
            CatalogOption(
                id="p-core-86", name="Xeon 6 6787P, 86 P-cores",
                summary="The most P-cores the R570 takes: 86 cores, 172 threads.",
                details=(
                    "The top P-core option in Dell's configurator. P-cores "
                    "run two threads each; this engine counts cores, not "
                    "threads, and says so. With a P-core processor the manual "
                    "lists memory modules up to 256 GB, and sixteen of those "
                    "make 4 TB: about 47 GB per core. A memory-heavy fleet "
                    "runs out of cores on this part with most of the memory "
                    "ceiling unused."
                ),
            ),
            CatalogOption(
                id="p-core-64", name="Xeon 6 6761P, 64 P-cores",
                summary="A mid P-core part: 64 cores, 128 threads, the same 4 TB ceiling.",
                details=(
                    "Dell lists two 64-core P-core parts, the 6761P and the "
                    "6767P. The memory ceiling is unchanged from the 86-core "
                    "part, so the gap between cores and memory is wider "
                    "still, and a fleet needs more servers for the same work."
                ),
            ),
            CatalogOption(
                id="p-core-12", name="Xeon 6 6505P, 12 P-cores",
                summary="The processor in the US store's default build.",
                details=(
                    "The US store page's starting configuration used this "
                    "12-core, 24-thread, 150 W part with a single 16 GB "
                    "memory module. It is listed here because it is what the "
                    "starting price buys. No scenario in this twin uses it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=(
            "Sixteen DDR5 slots on eight channels. The same slots hold very "
            "different amounts depending on the processor, because Dell's "
            "manual lists different modules for each core type."
        ),
        limits=(
            "16 registered DDR5 slots, not hot-pluggable. Up to 6,400 MT/s "
            "with one module per channel and 5,200 MT/s with two. E-core "
            "maximum 1 TB; P-core maximum 4 TB."
        ),
        region_ids=["dimm-a", "dimm-b"],
        options=[
            CatalogOption(
                id="rdimm-64", name="64 GB RDIMM",
                summary="The largest module the manual lists for an E-core processor.",
                details=(
                    "Sixteen of these make 1 TB, the E-core ceiling. The "
                    "manual's population guide allows 64 GB modules on an "
                    "E-core processor in sets of 8 or 16. With all sixteen "
                    "slots full the server runs two modules per channel, "
                    "which the manual rates at up to 5,200 MT/s."
                ),
            ),
            CatalogOption(
                id="rdimm-256", name="256 GB RDIMM",
                summary="The module that reaches 4 TB, listed for P-core processors only.",
                details=(
                    "An eight-rank module. The manual lists it for P-core "
                    "processors, in a full set of sixteen only, which is both "
                    "its minimum and its maximum: 4 TB. It runs at up to "
                    "5,200 MT/s, since sixteen modules means two per channel."
                ),
            ),
            CatalogOption(
                id="rdimm-128", name="128 GB RDIMM",
                summary="A P-core module: 1 TB with eight, 2 TB with sixteen.",
                details=(
                    "Listed for P-core processors in sets of 8 or 16. Eight "
                    "of them reach 1 TB at one module per channel, the "
                    "faster arrangement."
                ),
            ),
            CatalogOption(
                id="rdimm-16", name="16 GB RDIMM",
                summary="The module in the US store's default build.",
                details=(
                    "A single-rank module the manual lists for P-core "
                    "processors only, up to eight of them. The starting "
                    "configuration on the US store page had one."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=(
            "Up to two supplies. How many are fitted is a purchase decision, "
            "and Dell's US store defaults to one. The rating of one supply "
            "is the power budget the engine packs against."
        ),
        limits=(
            "Up to two AC or DC supplies of the same type and rating. The "
            "system needs one for normal operation. A 1500 W AC supply "
            "delivers 1050 W on 100 to 120 V."
        ),
        region_ids=["psu-1", "psu-2", "pib"],
        options=[
            CatalogOption(
                id="single-800", name="One 800 W supply (1+0)",
                summary="Dell's US default: a single, non-redundant supply.",
                details=(
                    "The US store page listed \"Single, Non-Redundant "
                    "(1+0)\" with an 800 W mixed-mode supply as the default. "
                    "The second bay takes a blank. Any fault in the supply, "
                    "its cord or its feed is downtime for the server. Three "
                    "350 W accelerators do not fit inside 800 W, so on this "
                    "supply the inference fleet gets one card per server."
                ),
            ),
            CatalogOption(
                id="redundant-800", name="Two 800 W supplies (1+1)",
                summary="The same budget, and it survives losing a supply.",
                details=(
                    "Dell lists \"Dual, Fully Redundant (1+1)\" for the same "
                    "800 W unit. The budget is still one supply's rating, "
                    "because the server must run on either alone. The "
                    "packing is identical to the single-supply build; the "
                    "last two steps of the trace are not."
                ),
            ),
            CatalogOption(
                id="redundant-1500", name="Two 1500 W supplies (1+1)",
                summary="Enough for three 350 W accelerators, on 200 to 240 V.",
                details=(
                    "A Titanium-efficiency unit. The manual rates it at "
                    "1500 W on 200 to 240 V and 1050 W on 100 to 120 V; this "
                    "twin assumes the higher line voltage. Dell also lists "
                    "1100 W and 1800 W units, a 1400 W unit for 48 V DC and "
                    "a 1500 W unit for 277 V AC or high-voltage DC, which "
                    "the scenarios do not use."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="accelerators",
        name="Accelerators",
        blurb=(
            "Three double-wide positions at most. They are the third limit "
            "the engine packs against, and the cards that fill them are the "
            "largest draw on the power budget."
        ),
        limits=(
            "Up to three double-width cards (350 W or 400 W each) or up to "
            "four single-width NVIDIA L4 cards (72 W each). Double-wide "
            "cards need Gold fans, a 1U-height heat sink and a shroud, and "
            "the cold-aisle build with eight E3.S drives."
        ),
        region_ids=["accel-1", "accel-2", "accel-3"],
        options=[
            CatalogOption(
                id="l40s", name="NVIDIA L40S, 48 GB, 350 W",
                summary="The double-wide card the inference fleet assumes.",
                details=(
                    "Dell's manual lists up to three. Three draw 1,050 W "
                    "between them. The inference workload in this twin is "
                    "380 W: the card's 350 W plus an illustrative 30 W for "
                    "its share of the processor and memory."
                ),
            ),
            CatalogOption(
                id="h100-nvl", name="NVIDIA H100 NVL, 94 GB, 400 W",
                summary="The largest card the manual lists, with restrictions.",
                details=(
                    "Up to three. The manual excludes it from the 12-drive, "
                    "24-drive and 32-drive builds, and limits it to 35 °C "
                    "ambient, or 30 °C with a 350 W processor. No scenario "
                    "here uses it."
                ),
            ),
            CatalogOption(
                id="l4", name="NVIDIA L4, 24 GB, 72 W",
                summary="A single-width card; the manual allows four.",
                details=(
                    "The engine models double-wide positions only, so this "
                    "card is listed for completeness. Four of them draw 288 W, "
                    "which the default 800 W supply can carry."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=(
            "Air only. The fan grade follows from the build: hotter "
            "processors, more drives and any double-wide card move the "
            "server from Silver fans to Gold."
        ),
        limits=(
            "Up to six fans by the manual; the product page describes four "
            "hot-plug fans. Operating range 10 to 35 °C at ASHRAE A2."
        ),
        region_ids=[f"fan-{i}" for i in range(1, 7)],
        options=[
            CatalogOption(
                id="hpr-silver", name="High Performance Silver fans",
                summary="Five of them for the 8-drive builds, by the manual's upgrade table.",
                details=(
                    "The manual's processor upgrade table fits five Silver "
                    "fans to the builds with eight E3.S or eight 2.5-inch "
                    "drives when the processor is over 150 W."
                ),
            ),
            CatalogOption(
                id="hpr-gold", name="High Performance Gold fans",
                summary="Six for the 12-drive build, and required for any double-wide card.",
                details=(
                    "The manual states that all double-wide GPU cards "
                    "require Gold fans. It also notes that the fans turn "
                    "slowly even in standby."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and boot",
        blurb=(
            "Many front-bay options, which the packing engine does not "
            "model. They are here because the bay chosen rules accelerators "
            "in or out."
        ),
        limits=(
            "Front: 12 x 3.5-inch, or 8, 16 or 24 x 2.5-inch, or 8, 16 or "
            "32 x E3.S NVMe. Rear: 4 x E3.S with the 12-drive build."
        ),
        region_ids=["drive-bay", "boss"],
        options=[
            CatalogOption(
                id="e3s-8-cold", name="8 x E3.S NVMe, cold-aisle build",
                summary="The only drive build the manual supports double-wide cards in.",
                details=(
                    "E3.S is a drive shape made for NVMe flash. In the "
                    "cold-aisle build the ports face the front of the rack. "
                    "An inference server with three L40S cards is this build."
                ),
            ),
            CatalogOption(
                id="sata-12", name="12 x 3.5-inch SATA plus 4 x E3.S rear",
                summary="The capacity build, and the heaviest at 31 kg.",
                details=(
                    "Twelve large drives at the front and four E3.S NVMe "
                    "drives at the rear. The manual fits six Gold fans to it."
                ),
            ),
            CatalogOption(
                id="boss-n1", name="BOSS-N1 DC-MHS boot module",
                summary="Boot drives on their own card.",
                details=(
                    "Dell's Boot Optimized Storage Solution keeps the "
                    "operating system off the data drives. The manual lists "
                    "it as the internal boot option."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and network",
        blurb=(
            "The management controller is a card of its own, as in the R770. "
            "This twin does not model it; the R770 twin does."
        ),
        limits="iDRAC on a DC-SCM module. Up to two OCP NIC 3.0 cards, front or rear.",
        region_ids=["dc-scm", "ocp-nic", "hpm-rear"],
        options=[
            CatalogOption(
                id="idrac10", name="iDRAC10 on the DC-SCM",
                summary="The management controller, on a separate module.",
                details=(
                    "The US configurator's default is iDRAC10 Core. The "
                    "manual gives a minimum iDRAC, BIOS and FPGA version for "
                    "each core type, and they differ, so changing the "
                    "processor type is also a firmware step."
                ),
            ),
            CatalogOption(
                id="ocp-nic", name="OCP NIC 3.0",
                summary="The server's network ports, on a standard card.",
                details=(
                    "Up to two, by the product page. The manual says the "
                    "card can share its ports with iDRAC."
                ),
            ),
        ],
    ),
]
