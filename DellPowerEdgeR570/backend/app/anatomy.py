"""Server-anatomy data: a PowerEdge R570 (2U, one Xeon 6 socket), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail).

The view is a top-down look into the 2U chassis, front at the left, on the
same 100 x 46 canvas as the R770 and R760 twins so the three can be compared.
The parts drawn are the ones Dell's Installation and Service Manual names in
its "Inside the system" figures: the drive backplane, the cooling fans, the
DIMM slots, one processor, the host processor module (HPM), the power
interposer board, two power supply bays, the DC-SCM, the OCP NIC and the
BOSS-N1 module. The three double-wide accelerator positions are drawn as
three rows at the rear; the manual says which riser slots take double-wide
cards, not where on the floor they sit, so their placement is this twin's.

The geometry lessons, pinned by tests: one processor, flanked by two banks of
eight memory slots and nothing else on the bar; exactly three accelerator
positions; two supply bays in the rear corners with everything that plugs in
between them.
"""

from __future__ import annotations

from .leveling import L
from .models import NodeAnatomy, NodeRegion, SourceLink, Stat

# Every source URL is written whole, as one string literal inside its
# SourceLink below, so scripts/gen_sources.py records the full address and
# its label. A URL split across lines or built with an f-string is cut short.

_FAN_DESC = (
    "One position in the fan wall behind the drive bay. Dell's Installation "
    "and Service Manual says the R570 supports up to six cooling fans, in "
    "two grades it calls High Performance Silver and High Performance Gold; "
    "Dell's product page describes four hot-plug fans. The two documents do "
    "not agree on the count, and this drawing follows the manual. The "
    "manual's upgrade tables fit five Silver fans to the 8-drive builds and "
    "six Gold fans to the 12-drive build, and say every double-wide "
    "accelerator needs Gold fans. Air moves front to rear across the "
    "drives, the memory, the processor and out past the power supplies."
)

_DIMM_DESC = (
    "One of two banks of eight DDR5 slots, 16 in all, on either side of the "
    "single processor. The processor has eight memory channels with two "
    "slots on each. Dell's manual rates the slots for registered DDR5 at up "
    "to 6,400 MT/s (megatransfers per second) with one module per channel "
    "and 5,200 MT/s with two. How much memory fits depends on the core "
    "type. With an E-core processor the manual lists 32 GB and 64 GB "
    "modules only, so sixteen 64 GB modules make the ceiling: 1 TB. With a "
    "P-core processor it lists modules up to 256 GB, and sixteen of those "
    "make 4 TB. The manual does not say why the E-core list stops at 64 GB, "
    "and this twin does not guess. That four-to-one gap on the same sixteen "
    "slots is what the packing trace is about."
)

_PSU_1_DESC = (
    "The first of two power supply bays. Dell's manual says the R570 takes "
    "up to two AC or DC supplies, and that the system needs one for normal "
    "operation. The configurator lists 800 W, 1100 W, 1500 W and 1800 W "
    "units for ordinary AC, plus a 1400 W unit for 48 V DC and a 1500 W "
    "unit for 277 V AC or high-voltage DC. The manual adds that a 1500 W "
    "AC unit delivers only 1050 W on 100 to 120 V. In the trace, the rating "
    "of one supply is the power budget of the whole server, and this is "
    "the supply that goes dark when feed A is lost."
)

_PSU_2_DESC = (
    "The second power supply bay. Dell's US store page configured the R570 "
    "by default with a single, non-redundant 800 W supply, the arrangement "
    "Dell writes as 1+0. In that build this bay holds a blank, which the "
    "manual says must be fitted for proper cooling. Ordered as 1+1, the bay "
    "holds a second supply of the same type and rating, and either one can "
    "carry the server. The trace ends by removing the other supply to show "
    "the difference: with a blank here, every server goes dark."
)

_ACCEL_DESC = (
    "One of three positions for a double-wide accelerator card. Dell's "
    "manual lists up to three NVIDIA L40S (48 GB, 350 W) or up to three "
    "NVIDIA H100 NVL (94 GB, 400 W) double-width cards, or up to four "
    "single-width NVIDIA L4 cards at 72 W. It also says a double-wide card "
    "needs a 1U-height processor heat sink, Gold fans and a shroud, and "
    "is supported only in the cold-aisle build with eight E3.S drives. "
    "Three 350 W cards ask for 1,050 W before the processor draws "
    "anything, which is more than the default 800 W supply is rated for. "
    "Where the three positions sit on the floor is this drawing's choice; "
    "the manual names riser slots, not places."
)

ANATOMY = NodeAnatomy(
    id="r570",
    name="PowerEdge R570 · 2U server with one Xeon 6 socket",
    vendor="Dell Technologies",
    form_factor="2U rack server, one socket, 16 DDR5 slots",
    generation="17th-generation PowerEdge (Intel Xeon 6, iDRAC10)",
    year=2025,
    width=100,
    height=46,
    overview=L(
        novice=(
            "This is a Dell PowerEdge R570, a server two rack units tall "
            "with room for one processor. Most servers this size hold two. "
            "With only one, a buyer has to decide which kind to fit, and "
            "that decision changes more than speed. Intel makes this "
            "processor family in two kinds. One has many small cores, up to "
            "144 of them, and is called E-core. The other has fewer, "
            "stronger cores, up to 86, and is called P-core. The server has "
            "sixteen slots for memory either way. Dell's manual lists "
            "memory modules of up to 64 GB for the E-core kind, which makes "
            "1 TB when all sixteen slots are full, and modules of up to "
            "256 GB for the P-core kind, which makes 4 TB. So the same box "
            "gives you either many cores and less memory, or fewer cores "
            "and four times the memory. This simulation takes a list of "
            "jobs, puts them onto as many of these servers as it needs, and "
            "shows which thing ran out first each time another server had "
            "to be added."
        ),
        standard=(
            "The PowerEdge R570 is Dell's 2U, one-socket Intel Xeon 6 "
            "server: one processor, 16 DDR5 slots, up to two power supplies "
            "and up to three double-wide accelerators. It shares the "
            "modular DC-MHS construction of the two-socket R770, whose twin "
            "tells that story. What is new at one socket is sizing. Dell "
            "sells the R570 with an E-core processor of up to 144 cores or "
            "a P-core processor of up to 86, and its manual lists a "
            "different memory ceiling for each: 1 TB with E-cores (sixteen "
            "64 GB modules, the largest it lists for them) and 4 TB with "
            "P-cores (sixteen 256 GB modules). The packing trace places a "
            "fleet of workloads onto R570s and records which resource "
            "opened each new server. A memory-heavy fleet runs out of "
            "memory on E-cores with most of the cores idle, and runs out of "
            "cores on P-cores with most of the memory empty."
        ),
        expert=(
            "R570: 2U 1S Xeon 6, 16 DDR5 RDIMM slots, up to 2 PSUs, up to "
            "3 DW GPUs. E-core to 144C with a 1 TB ceiling (16 x 64 GB); "
            "P-core to 86C with 4 TB (16 x 256 GB). The trace packs a fleet "
            "first-fit decreasing and names the binding resource per server."
        ),
    ),
    stats=[
        Stat(label="Form factor", value="2U rack, 86.8 mm high"),
        Stat(label="Processor sockets", value="One"),
        Stat(label="E-core option", value="Up to 144 cores"),
        Stat(label="P-core option", value="Up to 86 cores"),
        Stat(label="Memory slots", value="16 DDR5 RDIMM"),
        Stat(label="Memory speed", value="6,400 MT/s at one module per channel, 5,200 at two"),
        Stat(label="Memory ceiling, E-core", value="1 TB (16 x 64 GB)"),
        Stat(label="Memory ceiling, P-core", value="4 TB (16 x 256 GB)"),
        Stat(label="Double-wide accelerators", value="Up to three, 350 W or 400 W each"),
        Stat(label="Single-wide accelerators", value="Up to four NVIDIA L4, 72 W each"),
        Stat(label="Power supplies", value="Up to two, 800 W to 1800 W"),
        Stat(label="Default supply, US store", value="One 800 W, non-redundant (1+0)"),
        Stat(label="Cooling fans", value="Up to six (manual); four (product page)"),
        Stat(label="Operating temperature", value="10 to 35 °C (ASHRAE A2)"),
        Stat(label="Heaviest build", value="31 kg with twelve 3.5-inch drives"),
        Stat(label="What Dell's \"R1S option\" means", value="Not published on the pages read"),
    ],
    sources=[
        SourceLink(
            label="Dell: PowerEdge R570 Installation and Service Manual, Rev. A02, December 2025 (PDF)",
            url="https://dl.dell.com/content/manual48189498-dell-poweredge-r570-installation-and-service-manual.pdf?language=en-us",  # noqa: E501
        ),
        SourceLink(
            label="Dell manual: memory specifications (ceilings by core type; read through a summariser)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r570/r570_ism_pub/memory-specifications?guid=guid-23e47419-0ac3-48df-a913-fed0dbb0c211&lang=en-us",  # noqa: E501
        ),
        SourceLink(
            label="Dell manual: GPU specifications (read through a summariser)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r570/r570_ism_pub/gpu-specifications?guid=guid-0e6b3720-5463-4d19-9956-fae48b1c0c4f&lang=en-us",  # noqa: E501
        ),
        SourceLink(
            label="Dell manual: PSU specifications (read through a summariser)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r570/r570_ism_pub/psu-specifications?guid=guid-74349844-d0d8-4aee-b32c-4ac4278a6240&lang=en-us",  # noqa: E501
        ),
        SourceLink(
            label="Dell manual: environmental specifications (read through a summariser)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r570/r570_ism_pub/environmental-specifications?guid=guid-74e7eb85-2de5-4890-8f65-b63e06d0eade&lang=en-us",  # noqa: E501
        ),
        SourceLink(
            label="Dell Malaysia: PowerEdge R570 overview and specification table (read through a summariser)",
            url="https://www.dell.com/en-my/shop/ipovw/poweredge-r570",  # noqa: E501
        ),
        SourceLink(
            label="Dell US store: PowerEdge R570 configurator (default build and processor list; read through a summariser)",
            url="https://www.dell.com/en-us/shop/dell-poweredge-servers/new-poweredge-r570-rack-server/spd/poweredge-r570/na_promo_per570_2",  # noqa: E501
        ),
    ],
    regions=[
        NodeRegion(
            id="drive-bay", kind="storage", label="Drive bay",
            x=0, y=0, w=9, h=46,
            description=(
                "The front drive bay and its backplane. Dell's manual lists "
                "many front options, among them twelve 3.5-inch SATA drives, "
                "8, 16 or 24 2.5-inch drives, and 8, 16 or 32 E3.S NVMe "
                "drives, with four more E3.S drives at the rear in the "
                "12-drive build. The choice matters to the rest of the "
                "machine: the manual supports double-wide accelerators only "
                "in the cold-aisle build with eight E3.S drives. The packing "
                "trace does not model storage."
            ),
        ),
        *[
            NodeRegion(
                id=f"fan-{i}", kind="cooling", label=f"Fan {i}",
                x=11, y=round(0.4 + (i - 1) * 7.6, 1), w=4, h=7.2,
                description=_FAN_DESC,
            )
            for i in range(1, 7)
        ],
        NodeRegion(
            id="dimm-a", kind="memory", label="DDR5 · 8 slots",
            x=18, y=1, w=30, h=12, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="cpu", kind="cpu", label="Xeon 6 · the one socket",
            x=24, y=15, w=18, h=16,
            description=L(
                novice=(
                    "The server's only processor. Dell sells the R570 with "
                    "one of two kinds of Intel Xeon 6 chip. The E-core kind "
                    "has many small cores, up to 144, and is good at running "
                    "a great many light jobs at once. The P-core kind has "
                    "fewer and stronger cores, up to 86, and each core can "
                    "run two threads. Which kind is fitted also decides how "
                    "much memory the server can hold, because Dell lists "
                    "different memory modules for each. The R770 twin "
                    "explains the two kinds of core in more depth."
                ),
                standard=(
                    "The one Intel Xeon 6 socket. Dell's configurator offers "
                    "E-core processors from 64 to 144 cores (the 6780E and "
                    "6766E at the top) and P-core processors from 8 to 86 "
                    "cores (the 6787P at the top, 86 cores and 172 threads). "
                    "Dell's pages attach the words \"with R1S option\" to "
                    "the P-core line and do not define them. The choice of "
                    "core type also sets the memory ceiling, 1 TB or 4 TB. "
                    "The R770 twin's catalog explains P-cores and E-cores; "
                    "this twin is about what the choice does to sizing. The "
                    "manual documents a procedure for switching a system "
                    "between the two types, including a firmware minimum for "
                    "each."
                ),
                expert=(
                    "One Xeon 6 socket. E-core 64 to 144C (6780E), P-core 8 "
                    "to 86C/172T (6787P, \"with R1S option\", undefined on "
                    "Dell's pages). Core type sets the memory ceiling: 1 TB "
                    "or 4 TB."
                ),
            ),
        ),
        NodeRegion(
            id="dimm-b", kind="memory", label="DDR5 · 8 slots",
            x=18, y=33, w=30, h=12, description=_DIMM_DESC,
        ),
        NodeRegion(
            id="hpm-rear", kind="hpm", label="HPM",
            x=51, y=9, w=10, h=28,
            description=(
                "The rear part of the host processor module, the board Dell's "
                "manual says is what it used to call the system board. The "
                "processor and all sixteen memory slots are on it. The risers "
                "that carry expansion cards, the OCP network card, the BOSS "
                "boot module and the DC-SCM all connect here. The manual's "
                "slot table shows every expansion slot wired to the same "
                "processor, because there is only one. The R770 twin shows "
                "what this modular construction does at power-on."
            ),
        ),
        NodeRegion(
            id="pib", kind="distribution", label="Power interposer",
            x=51, y=38.5, w=10, h=7,
            description=(
                "The power interposer board, which Dell's manual names "
                "between the power supplies and the host processor module. "
                "Whatever the supplies deliver reaches the rest of the "
                "server through it. In the trace the server's whole draw, "
                "the processor, the memory and any accelerators, has to fit "
                "inside the rating of one supply."
            ),
        ),
        NodeRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=76, y=0, w=24, h=6.5, description=_PSU_1_DESC,
        ),
        NodeRegion(
            id="accel-1", kind="accelerator", label="Double-wide position 1",
            x=64, y=7.5, w=36, h=6, description=_ACCEL_DESC,
        ),
        NodeRegion(
            id="accel-2", kind="accelerator", label="Double-wide position 2",
            x=64, y=14.5, w=36, h=6, description=_ACCEL_DESC,
        ),
        NodeRegion(
            id="accel-3", kind="accelerator", label="Double-wide position 3",
            x=64, y=21.5, w=36, h=6, description=_ACCEL_DESC,
        ),
        NodeRegion(
            id="ocp-nic", kind="network", label="OCP NIC 3.0",
            x=64, y=28.5, w=36, h=3.6,
            description=(
                "An OCP NIC 3.0 network card. Dell's product page says the "
                "R570 takes up to two, at the front or the rear, and the "
                "manual says the card also supports sharing its ports with "
                "iDRAC. The trace does not model the network."
            ),
        ),
        NodeRegion(
            id="boss", kind="boot", label="BOSS-N1",
            x=64, y=33, w=16, h=4.6,
            description=(
                "The BOSS-N1 DC-MHS module, Dell's Boot Optimized Storage "
                "Solution: a small card for the operating system's boot "
                "drives, so the front bays are left for data. The manual "
                "lists it as the internal boot option."
            ),
        ),
        NodeRegion(
            id="dc-scm", kind="scm", label="DC-SCM · iDRAC",
            x=82, y=33, w=18, h=4.6,
            description=(
                "The Datacenter-Secure Control Module, the card that carries "
                "the iDRAC management controller. Dell's US configurator "
                "lists it as iDRAC10. It is a separate module from the board "
                "with the processor, as in the R770, and the R770 twin is "
                "where this repo shows it waking first and checking the "
                "firmware before the host gets power."
            ),
        ),
        NodeRegion(
            id="psu-2", kind="power", label="PSU 2 bay",
            x=76, y=39.5, w=24, h=6.5, description=_PSU_2_DESC,
        ),
    ],
)

PACK_INTRO_TITLE = L(
    novice="One processor, and which thing runs out first",
    standard="One socket, and the binding constraint moves",
    expert="1S: the binding constraint moves",
)

PACK_INTRO = L(
    novice=(
        "A list of jobs is placed onto PowerEdge R570 servers one at a time. "
        "Each server tile below has a bar for cores, memory, accelerator "
        "cards and power. When no open server has room for the next job, "
        "another server is added, and the tile says which bar was full. "
        "Choose a different processor and the same jobs run out of a "
        "different thing. The last step cuts one power feed, to show what a "
        "second power supply is for. The jobs and their sizes are made up "
        "for illustration; the server's limits are Dell's."
    ),
    standard=(
        "A fleet of workloads is packed onto R570s, one workload per step, "
        "by illustrative first-fit decreasing. Each server offers four "
        "limits: the processor's cores, the memory ceiling Dell's manual "
        "lists for its core type (1 TB with E-cores, 4 TB with P-cores), "
        "three double-wide accelerator positions, and the rating of one "
        "power supply. Every new server records what ran out. The trace "
        "ends by losing power feed A: a 1+0 build goes dark, a 1+1 build "
        "does not. Workload sizes and wattages are illustrative; the limits "
        "are sourced."
    ),
    expert=(
        "FFD packing onto R570s under four limits (cores, 1 TB or 4 TB "
        "memory by core type, three DW positions, one PSU rating), then "
        "loss of feed A. Workloads illustrative; limits sourced."
    ),
)
