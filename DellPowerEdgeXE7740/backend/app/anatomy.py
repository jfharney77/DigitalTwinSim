"""Server-anatomy data: a PowerEdge XE7740 chassis, annotated.

The layout is data, not code: regions placed in a normalized coordinate space
the frontend renders as SVG. The geometry is stylized from the part lists in
Dell's Installation and Service Manual ("Inside the system", "Rear view of the
system"); it is not to scale and no position is measured.

The chassis is two zones stacked, a 1U CPU zone over a 3U GPU zone, so one
top-down view cannot show both. The map draws them side by side as two
top-down panels, each with the front of the server at the top:

    left    the CPU zone: E3.S bay, mid-tray fans, two processors between
            their DIMM banks, the DC-SCM board, supplies 1 and 2
    right   the GPU zone: BOSS-N1 and twelve front fans, the sixteen-slot
            cage, the rear PCIe and OCP slots, supplies 3 to 8

The GPU cage is drawn from a ``Population``: eight regions two slot pitches
wide, or sixteen regions one pitch wide. ``anatomy_for(population)`` returns
the map with that cage, and the frontend makes the same swap from the
``populations`` list the endpoint serves. A double-wide card's region carries
the id of the odd-numbered slot it plugs into, so the eight-card ids are a
subset of the sixteen-card ids, and the sixteen-card map resolves every
region id the trace or the tour ever lights.
"""

from __future__ import annotations

from .engine import (
    GRID_A,
    BASEBOARD_WATTS,
    CPU_TDP_WATTS,
    DW_CAP_WATTS,
    GPU_FAN_WATTS,
    GPU_SLOTS,
    MAX_INLET_C,
    NIC_WATTS,
    POPULATIONS,
    PSU_HIGH_LINE_WATTS,
    PSU_LOW_LINE_WATTS,
    SLOT_WATTS,
    SW_CAP_WATTS,
)
from .leveling import L
from .models import (
    JobPlacement,
    Population,
    PopulationWiring,
    ServerAnatomy,
    ServerRegion,
    SourceLink,
    Stat,
    Wiring,
    ZoneBox,
)
from .topology import JOB_SIZES, dell_order, pair_counts, place_job, processor_of

WIDTH = 100.0
HEIGHT = 64.0

# The cage: sixteen slot pitches across the GPU-zone panel.
_CAGE_X = 34.0
_CAGE_Y = 12.5
_CAGE_H = 27.0
_PITCH = 4.125
_SLOT_W = 3.6

_MANUAL = "https://www.dell.com/support/manuals/en-us/poweredge-xe7740/pexe7740_ism_pub"

SOURCES = [
    SourceLink(
        label="Dell PowerEdge XE7740 product page (Dell USA)",
        url="https://www.dell.com/en-us/shop/ipovw/poweredge-xe7740",
    ),
    SourceLink(
        label="Installation and Service Manual: system configurations and features",
        url=f"{_MANUAL}/poweredge-xe7740-system-configurations-and-features?guid=guid-9431d838-c54f-4d26-9be8-e4e77eb8d202&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: inside the system",
        url=f"{_MANUAL}/inside-the-system?guid=guid-1e9a92c5-bcbb-4fa9-83ea-56406c7cdec0&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: rear view of the system",
        url=f"{_MANUAL}/rear-view-of-the-system?guid=guid-8f0e4879-d763-4c78-bf43-d12718e09ccd&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: PSU specifications",
        url=f"{_MANUAL}/psu-specifications?guid=guid-e6635576-818c-48f8-acb3-887d40c597b2&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: PSU-GPU configuration matrix",
        url=f"{_MANUAL}/psu-gpu-configuration-matrix?guid=guid-59cff945-f21f-4c2a-a451-63976c4f962d&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: GPU specifications",
        url=f"{_MANUAL}/gpu-specifications?guid=guid-ee7c7e1b-a8e7-47a1-becb-1e31a22655d2&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: expansion card specifications",
        url=f"{_MANUAL}/expansion-card-specifications?guid=guid-c549e62c-c535-4657-b8f5-f7973e77d88f&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: expansion card installation guidelines",
        url=f"{_MANUAL}/expansion-card-installation-guidelines?guid=guid-cbef0684-7461-45cf-8e97-39f1624202b0&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: cooling fan specifications",
        url=f"{_MANUAL}/cooling-fan-specifications?guid=guid-374ec40d-dd05-4286-b1ae-de7a23c0d592&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: thermal restriction matrix",
        url=f"{_MANUAL}/thermal-restriction-matrix?guid=guid-2487ea7f-a065-4227-a006-4178561058f1&lang=en-us",
    ),
    SourceLink(
        label="Installation and Service Manual: memory specifications",
        url=f"{_MANUAL}/memory-specifications?guid=guid-32305ff9-a4bd-4cb1-bf88-be5650663d32&lang=en-us",
    ),
]

# --- the cage, per population -------------------------------------------------

_DW_DESC = L(
    standard=(
        "A double-wide, full-height, full-length accelerator card. It plugs "
        "into an odd-numbered slot and covers the even-numbered slot beside "
        f"it. Dell's limit for a card in this arrangement is {DW_CAP_WATTS} W. "
        f"The slot itself supplies {SLOT_WATTS} W, so the rest reaches the card "
        "outside the slot. Slots 21 to 28 connect to processor 0 and slots 29 "
        "to 36 to processor 1. The trace fits NVIDIA H200 NVL cards; Dell's "
        "manual also lists the H100 NVL, L40S, RTX Pro 6000 and Intel Gaudi 3 "
        "as double-wide cards for this server."
    ),
    novice=(
        "This is one accelerator card, the part that does the arithmetic for "
        "AI work. It is the thick kind, called double-wide, because it is as "
        "thick as two slots. It plugs into an odd-numbered slot and its body "
        "covers the even-numbered slot next to it, so that slot cannot be "
        f"used. Dell allows a card fitted this way to use up to {DW_CAP_WATTS} "
        f"watts of power. The slot it plugs into can supply only {SLOT_WATTS} "
        "watts, so most of the card's power has to arrive some other way. The "
        "first eight slot positions are wired to one of the server's two "
        "processors and the other eight to the second. In the playback the "
        "cards are NVIDIA H200 NVL cards. Dell's manual lists four other "
        "thick cards for this server as well."
    ),
    expert=(
        f"DW-FHFL card in an odd slot, covering the even neighbour. Cap "
        f"{DW_CAP_WATTS} W, {SLOT_WATTS} W of it through the slot. Slots 21 to "
        "28 on processor 0, 29 to 36 on processor 1. Trace card: H200 NVL."
    ),
)

_SW_DESC = L(
    standard=(
        "One of the sixteen GPU slots, numbered 21 to 36, each PCIe Gen5 x16, "
        "full height and full length. In the sixteen-card population every "
        "slot holds one single-wide card, and Dell's limit for such a card is "
        f"{SW_CAP_WATTS} W, which is exactly what the slot supplies. The "
        "odd-numbered slots can take a double-wide card instead; the "
        "even-numbered ones are single-wide only. Slots 21 to 28 connect to "
        "processor 0 and slots 29 to 36 to processor 1. The trace fits NVIDIA "
        "L4 cards, the single-wide card Dell's manual lists."
    ),
    novice=(
        "This is one of the sixteen card slots in the bottom layer of the "
        "server. They are numbered 21 to 36. When the server is built for "
        "thin cards, called single-wide, every slot holds one card. Dell "
        f"allows a thin card to use up to {SW_CAP_WATTS} watts, and that is "
        "exactly the power the slot itself can supply, so the card needs "
        "nothing else. The odd-numbered slots could take a thick card "
        "instead. The even-numbered slots only ever take thin ones. The first "
        "eight slots are wired to one of the server's two processors and the "
        "other eight to the second. In the playback the cards are NVIDIA L4 "
        "cards."
    ),
    expert=(
        f"GPU slot (21 to 36), Gen5 x16 FHFL. SW population: one card per "
        f"slot, cap {SW_CAP_WATTS} W, all of it from the slot. Odd slots are "
        "DW/SW, even slots SW only. Trace card: L4."
    ),
)


def _slot_x(number: int) -> float:
    return _CAGE_X + (number - GPU_SLOTS[0]) * _PITCH


def _cage(population: str) -> list[ServerRegion]:
    """The cage's regions for a population: one per card, as wide as the
    slot positions the card covers."""
    spec = POPULATIONS[population]
    width = _SLOT_W + (spec.slots_per_card - 1) * _PITCH
    desc = _DW_DESC if spec.slots_per_card == 2 else _SW_DESC
    return [
        ServerRegion(
            id=f"slot-{n}", kind="gpu", label=f"Slot {n}",
            x=_slot_x(n), y=_CAGE_Y, w=width, h=_CAGE_H,
            description=desc, processor=processor_of(n),
        )
        for n in spec.slots
    ]


POPULATION_LIST = [
    Population(
        id="dw",
        name="Eight double-wide cards",
        card_count=POPULATIONS["dw"].cards,
        slots_per_card=POPULATIONS["dw"].slots_per_card,
        card_cap_watts=POPULATIONS["dw"].cap_watts,
        example_card=POPULATIONS["dw"].example_card,
        max_inlet_c=MAX_INLET_C["dw"],
        regions=_cage("dw"),
    ),
    Population(
        id="sw",
        name="Sixteen single-wide cards",
        card_count=POPULATIONS["sw"].cards,
        slots_per_card=POPULATIONS["sw"].slots_per_card,
        card_cap_watts=POPULATIONS["sw"].cap_watts,
        example_card=POPULATIONS["sw"].example_card,
        max_inlet_c=MAX_INLET_C["sw"],
        regions=_cage("sw"),
    ),
]

# --- everything that does not change with the population --------------------

_DIMM_DESC = L(
    standard=(
        "Sixteen of the server's 32 DDR5 DIMM slots, the bank that belongs to "
        "this processor. Dell supports registered DIMMs only, in 32, 64, 96 "
        "and 128 GB sizes rated 6400 MT/s, for up to 4 TB in the system. The "
        "bus runs at 6400 MT/s with one DIMM per channel and 5200 MT/s with "
        "two. DIMM slots are not hot pluggable. Dell publishes no power "
        "figure for the memory, so the twin's CPU-zone ledger leaves it out."
    ),
    novice=(
        "These are sixteen slots for memory modules, the half of the server's "
        "32 that belongs to the processor beside them. The modules are of a "
        "kind called registered DIMMs, which carry a small extra chip that "
        "lets a server hold many of them. Dell offers four sizes, from 32 to "
        "128 gigabytes each, and the server can hold up to 4 terabytes in "
        "all. Memory runs at its top speed only when each memory channel has "
        "one module; with two it runs slower. The modules cannot be changed "
        "while the server is on. Dell does not publish how much power the "
        "memory uses, so this twin does not count it."
    ),
    expert=(
        "16 of 32 DDR5 RDIMM slots for this socket. 32 to 128 GB, 6400 MT/s "
        "rated; 6400 at 1DPC, 5200 at 2DPC; 4 TB system maximum. Not hot "
        "pluggable. No published power figure."
    ),
)

_CPU_DESC = L(
    standard=(
        "One of two Intel Xeon 6 processors, up to 86 cores each. Dell's "
        f"thermal table lists the 86-core Xeon 6787P at {CPU_TDP_WATTS} W of "
        "thermal design power, and that is the one CPU-zone figure the twin's "
        "ledger counts. Each processor serves eight of the sixteen GPU slots "
        "and four of the eight rear PCIe slots. The processors sit in the 1U "
        "zone on top of the chassis, cooled by the mid-tray fans, and are "
        "powered from supplies 1 and 2."
    ),
    novice=(
        "This is one of the server's two main processors, Intel Xeon 6 chips "
        "with up to 86 cores each. A core is one independent worker inside "
        "the chip. The processors do not do the AI arithmetic themselves. "
        "They run the operating system and hand work to the accelerator "
        "cards in the layer below. Each processor is wired to eight of the "
        "sixteen card slots. Dell lists the largest processor at "
        f"{CPU_TDP_WATTS} watts of thermal design power, which is the heat "
        "its cooling must be able to remove. That is the only power figure "
        "Dell publishes for this top layer, so it is the only one the twin "
        "counts here."
    ),
    expert=(
        f"One of two Xeon 6 sockets, up to 86 cores; 6787P at {CPU_TDP_WATTS} W "
        "TDP per Dell's thermal table. Each socket serves GPU slots 21 to 28 "
        "or 29 to 36 and four rear PCIe slots. Fed from PSU 1 and 2."
    ),
)

_CPU_PSU_DESC = L(
    standard=(
        "One of the two power supplies of the CPU zone. Dell's manual puts "
        "PSU 1 and PSU 2 in the 1U CPU zone and requires at least one live "
        "supply in each zone for the management controller and standby "
        "power. Full redundancy here is 1+1. Dell warns that removing every "
        "CPU-zone supply while the system is on shuts it down at once. The "
        f"3200 W Titanium supply delivers {PSU_HIGH_LINE_WATTS:,} W on 220.1 "
        f"to 240 V AC and {PSU_LOW_LINE_WATTS:,} W on 200 to 220 V AC."
    ),
    novice=(
        "This is one of two power supplies that feed the top layer of the "
        "server, the layer with the processors and memory. A power supply "
        "turns the building's electricity into the form the server uses. Two "
        "are fitted so that one can fail and the other carries on. Dell says "
        "the server needs at least one working supply for each layer before "
        "it will even start, and that pulling out both of these while the "
        "server is running switches it off at once. How much a supply can "
        "deliver depends on the building's voltage: "
        f"{PSU_HIGH_LINE_WATTS:,} watts above 220 volts, and "
        f"{PSU_LOW_LINE_WATTS:,} watts from 200 to 220 volts."
    ),
    expert=(
        "CPU-zone supply (PSU 1 or 2), 1+1. One live supply per zone is "
        "required for standby. "
        f"{PSU_HIGH_LINE_WATTS:,} W at 220.1 to 240 V AC, "
        f"{PSU_LOW_LINE_WATTS:,} W at 200 to 220 V AC."
    ),
)

_GPU_PSU_DESC = L(
    standard=(
        "One of the six power supplies of the GPU zone, PSU 3 to 8. Full "
        "redundancy for this zone is 3+3: three supplies on each of two "
        "grids, so either grid can be lost. What three supplies deliver is "
        f"therefore the zone's guaranteed power: {3 * PSU_HIGH_LINE_WATTS:,} W "
        f"on 220.1 to 240 V AC and {3 * PSU_LOW_LINE_WATTS:,} W on 200 to "
        "220 V AC. With no live supply in the GPU zone the system stays on "
        "hold. Dell gives the three-and-three split but not which bays share "
        "a grid; the twin's assignment is illustrative."
    ),
    novice=(
        "This is one of six power supplies that feed the bottom layer of the "
        "server, where the accelerator cards are. The six are meant to be "
        "split across two separate power feeds from the building, three on "
        "each. If one whole feed goes dark, three supplies are still "
        "running. So the number to watch is what three supplies can deliver: "
        f"{3 * PSU_HIGH_LINE_WATTS:,} watts when the building voltage is "
        f"above 220 volts, and {3 * PSU_LOW_LINE_WATTS:,} watts from 200 to "
        "220 volts. If none of these six is working, the server waits and "
        "does not start. Dell says three go on each feed but not which "
        "three, so the twin's choice of which is on which feed is only an "
        "illustration."
    ),
    expert=(
        "GPU-zone supply (PSU 3 to 8), 3+3 across two grids. Guaranteed "
        f"{3 * PSU_HIGH_LINE_WATTS:,} W high line, "
        f"{3 * PSU_LOW_LINE_WATTS:,} W low line. No live GPU-zone supply "
        "holds the system. Grid membership per bay is illustrative."
    ),
)

_PCIE_DESC = L(
    standard=(
        "Four of the eight rear PCIe Gen5 x16 slots on the PCIe base board, "
        "full height, full length, single-wide, 75 W each. They take network "
        "cards and DPUs: Dell's slot tables list up to eight network cards "
        "here, and the manual budgets "
        f"{NIC_WATTS:,} W for eight of them in the GPU zone. Slots 1 to 4 "
        "connect to processor 1 and slots 6 to 9 to processor 0."
    ),
    novice=(
        "These are four of the eight ordinary card slots at the back of the "
        "bottom layer. They are for network cards, the parts that connect the "
        "server to other machines, and for a smarter kind of network card "
        "called a DPU. Dell's manual allows up to eight network cards across "
        f"these slots and sets aside {NIC_WATTS:,} watts for eight of them in "
        "the bottom layer's power budget. Four of the slots are wired to one "
        "processor and four to the other."
    ),
    expert=(
        "Four of eight rear Gen5 x16 FHFL SW slots on the PBB, 75 W each: "
        f"NICs and DPUs. Dell budgets {NIC_WATTS:,} W for eight NICs. Slots 1 "
        "to 4 on processor 1, 6 to 9 on processor 0."
    ),
)

_SHARED = [
    ServerRegion(
        id="e3s-bay", kind="storage", label="8 × E3.S NVMe",
        x=0, y=4, w=30, h=7,
        description=L(
            standard=(
                "The front drive bay: up to eight EDSFF E3.S Gen5 NVMe drives, "
                "attached directly with no RAID controller, 122.88 TB at "
                "most. Dell publishes no power figure for the drives, so the "
                "twin's CPU-zone ledger leaves them out."
            ),
            novice=(
                "This is the drive bay at the front of the server. It holds "
                "up to eight solid-state drives in a slim shape called E3.S. "
                "The drives are the fast NVMe kind and connect straight to "
                "the server with no separate controller card in between. "
                "Fully loaded, the bay holds 122.88 terabytes. Dell does not "
                "publish how much power the drives use, so this twin does not "
                "count them."
            ),
            expert=(
                "Up to 8 x EDSFF E3.S Gen5 NVMe, direct attach, 122.88 TB "
                "maximum. No published power figure."
            ),
        ),
    ),
    ServerRegion(
        id="mid-fans", kind="cooling", label="Mid-tray fans · 4 dual modules",
        x=0, y=12.5, w=30, h=6,
        description=L(
            standard=(
                "Four sets of high-performance platinum-grade fans, each a "
                "dual fan module, in the mid tray of the CPU zone. They cool "
                "the processors and memory. Dell's manual calls them the mid "
                "compute fans and publishes no power figure for them."
            ),
            novice=(
                "These are four pairs of fans in the top layer of the server. "
                "They blow air over the two processors and the memory, and "
                "have nothing to do with cooling the accelerator cards in the "
                "layer below. Dell does not publish how much power these fans "
                "use, so this twin does not count them."
            ),
            expert=(
                "4 x HPR platinum dual-fan modules, mid tray, CPU zone. No "
                "published power figure."
            ),
        ),
    ),
    ServerRegion(
        id="dimms-0", kind="memory", label="16 DIMMs",
        x=0, y=20, w=7, h=20, description=_DIMM_DESC,
    ),
    ServerRegion(
        id="cpu-0", kind="compute", label="CPU 0", processor=0,
        x=8, y=20, w=6.5, h=20, description=_CPU_DESC,
    ),
    ServerRegion(
        id="cpu-1", kind="compute", label="CPU 1", processor=1,
        x=15.5, y=20, w=6.5, h=20, description=_CPU_DESC,
    ),
    ServerRegion(
        id="dimms-1", kind="memory", label="16 DIMMs",
        x=23, y=20, w=7, h=20, description=_DIMM_DESC,
    ),
    ServerRegion(
        id="dc-scm", kind="management", label="DC-SCM · iDRAC10",
        x=0, y=41.5, w=30, h=9,
        description=L(
            standard=(
                "The Datacenter-Secure Control Module, a separate board that "
                "carries the iDRAC10 management controller and its dedicated "
                "Ethernet port at the rear. It runs on standby power, which "
                "is why Dell requires a live supply in each zone before "
                "anything else starts. Under the PSU Redundant policy it is "
                "iDRAC that works out the power requirement when a supply "
                "drops."
            ),
            novice=(
                "This is a small separate board that holds the server's "
                "management controller, called iDRAC10. The controller is a "
                "little computer that is on whenever the server has power, "
                "even when the server itself is switched off. It watches the "
                "hardware and lets an administrator reach the server over "
                "its own network port at the back. Because it must always be "
                "on, Dell requires a working power supply for each layer "
                "before anything else starts. It is also the part that "
                "recalculates the power budget when a supply fails."
            ),
            expert=(
                "DC-SCM board: iDRAC10 and its dedicated port, on standby "
                "power. Recomputes the power requirement on a PSU drop under "
                "the PSU Redundant policy."
            ),
        ),
    ),
    ServerRegion(
        id="psu-1", kind="power", label="PSU 1", grid="A",
        x=0, y=52, w=14.5, h=12, description=_CPU_PSU_DESC,
    ),
    ServerRegion(
        id="psu-2", kind="power", label="PSU 2", grid="B",
        x=15.5, y=52, w=14.5, h=12, description=_CPU_PSU_DESC,
    ),
    ServerRegion(
        id="boss-n1", kind="storage", label="BOSS-N1", processor=processor_of(41),
        x=34, y=4, w=10, h=7,
        description=L(
            standard=(
                "The Boot Optimized Storage Solution, BOSS-N1 DC-MHS: two "
                "M.2 NVMe drives in hardware RAID 1 that hold the operating "
                "system, so no E3.S bay is spent on booting. Dell's manual "
                "lists it in slot 41 on processor 0. Its position on this "
                "map is stylized."
            ),
            novice=(
                "This small module holds the two drives the server starts up "
                "from. The two drives keep identical copies of the operating "
                "system, so if one fails the server still boots. Because the "
                "start-up drives live here, all eight bays at the front stay "
                "free for data. Where it is drawn on this map is only "
                "approximate."
            ),
            expert=(
                "BOSS-N1 DC-MHS: 2 x M.2 NVMe, hardware RAID 1, slot 41 on "
                "processor 0. Position stylized."
            ),
        ),
    ),
    ServerRegion(
        id="gpu-fans", kind="cooling", label="12 front GPU fans",
        x=45, y=4, w=55, h=7,
        description=L(
            standard=(
                "Twelve high-performance platinum-grade fans across the front "
                "of the GPU zone, on an upper and a lower fan board. They are "
                "the only cooling the accelerator cards have: this server has "
                f"no liquid loop. Dell's manual budgets {GPU_FAN_WATTS:,} W "
                "for the twelve, and gives that one figure whatever is in the "
                "cage, so the twin holds it for both populations. With the "
                f"cage full, Dell caps the inlet air at {MAX_INLET_C['dw']} C "
                f"for H200 NVL cards and {MAX_INLET_C['sw']} C for L4 cards."
            ),
            novice=(
                "These are twelve powerful fans across the front of the "
                "bottom layer. They push room air through the cage of "
                "accelerator cards, and that moving air is the only thing "
                "that cools the cards. There are no water pipes in this "
                f"server. Dell sets aside {GPU_FAN_WATTS:,} watts for these "
                "twelve fans. It gives that one number for every kind of "
                "card, so the twin uses it for both. Dell also limits how "
                "warm the incoming air may be: "
                f"{MAX_INLET_C['dw']} degrees Celsius with eight H200 NVL "
                f"cards fitted, and {MAX_INLET_C['sw']} degrees with sixteen "
                "L4 cards."
            ),
            expert=(
                f"12 x HPR platinum front GPU fans, {GPU_FAN_WATTS:,} W "
                "budgeted for either population. Air only. Inlet limit "
                f"{MAX_INLET_C['dw']} C (8 x H200 NVL), "
                f"{MAX_INLET_C['sw']} C (16 x L4)."
            ),
        ),
    ),
    ServerRegion(
        id="pcie-6-9", kind="network", label="PCIe slots 9 · 8 · 7 · 6", processor=processor_of(9),
        x=34, y=41.5, w=26, h=9, description=_PCIE_DESC,
    ),
    ServerRegion(
        id="ocp", kind="network", label="OCP 3.0", processor=processor_of(5),
        x=61, y=41.5, w=12, h=9,
        description=L(
            standard=(
                "One optional OCP NIC 3.0 card, slot 5, on processor 0. It "
                "gives the host its own network ports without spending one "
                "of the eight PCIe slots."
            ),
            novice=(
                "This is a slot for one optional network card of a standard "
                "small shape called OCP 3.0. It gives the server its everyday "
                "network connection, so none of the eight larger slots beside "
                "it has to be used for that."
            ),
            expert="Optional OCP NIC 3.0, slot 5, x8, processor 0.",
        ),
    ),
    ServerRegion(
        id="pcie-1-4", kind="network", label="PCIe slots 4 · 3 · 2 · 1", processor=processor_of(4),
        x=74, y=41.5, w=26, h=9, description=_PCIE_DESC,
    ),
    *[
        ServerRegion(
            id=f"psu-{n}", kind="power", label=f"PSU {n}",
            grid="A" if f"psu-{n}" in GRID_A else "B",
            x=34 + (n - 3) * 11.2, y=52, w=10, h=12, description=_GPU_PSU_DESC,
        )
        for n in range(3, 9)
    ],
]

ZONES = [
    ZoneBox(id="cpu-zone", label="CPU zone · 1U, top", x=0, y=4, w=30, h=60),
    ZoneBox(id="gpu-zone", label="GPU zone · 3U, bottom", x=34, y=4, w=66, h=60),
]

OVERVIEW = L(
    novice=(
        "This is a Dell server for AI work that takes ordinary plug-in "
        "accelerator cards. It is four rack units tall and cooled only by "
        "fans. Inside it is built as two layers. The thin top layer holds two "
        "Intel processors and the memory. The thick bottom layer is a cage "
        "with sixteen card slots. A buyer chooses how to fill that cage: "
        f"eight thick cards allowed up to {DW_CAP_WATTS} watts each, or "
        f"sixteen thin cards allowed up to {SW_CAP_WATTS} watts each. That is "
        "twice as many cards using a quarter of the power. The box, the "
        "twelve fans and the eight power supplies are the same either way, so "
        "the choice of cards decides how much spare power the server has, how "
        "it copes when a power supply fails, and how warm the room may be. "
        "The map shows the two layers side by side, each seen from above with "
        "the front at the top."
    ),
    standard=(
        "The PowerEdge XE7740 is Dell's air-cooled 4U server for PCIe "
        "accelerator cards: two Intel Xeon 6 processors and 32 DIMM slots in "
        "a 1U zone on top, and a 3U zone below with sixteen GPU slots. Dell "
        f"sells it with eight double-wide cards of up to {DW_CAP_WATTS} W or "
        f"sixteen single-wide cards of up to {SW_CAP_WATTS} W, a four to one "
        "range of accelerator power in one chassis. Eight power supplies are "
        "split between the zones, two and six, and twelve front fans are all "
        "the cooling the cards get. The twin's one idea follows from that: "
        "the slot choice sets the supply headroom, what a failed supply "
        "costs, and the inlet-air limit. The map draws the two zones side by "
        "side, each from above with the front at the top; the geometry is "
        "stylized."
    ),
    expert=(
        "Air-cooled 4U, 2 x Xeon 6, 32 DIMMs. 16 GPU slots: 8 x DW-FHFL at "
        f"{DW_CAP_WATTS} W or 16 x SW-FHFL at {SW_CAP_WATTS} W. 8 PSUs zoned "
        "2 + 6, N+N per zone. 12 front GPU fans, 4 mid-tray dual-fan "
        "modules. Map: two top-down panels, stylized."
    ),
)


# --- wiring: which cards are neighbours ---------------------------------------

_WIRING_CAPTION = L(
    standard=(
        "Each slot is wired to one of the two processors: GPU slots 21 to 28 "
        "and rear slots 6 to 9 to processor 0, GPU slots 29 to 36 and rear "
        "slots 1 to 4 to processor 1. A pair of cards counted as crossing is "
        "attached to different processors, so what one sends the other goes "
        "over the link between the two. The counts say where cards are "
        "attached; they are not measured paths."
    ),
    novice=(
        "The server has two processors, and every card slot is wired to just "
        "one of them. Two cards on the same processor are neighbours. Two "
        "cards attached to different processors have to reach each other "
        "through the link that joins the processors, which is a longer way "
        "round. That matters when one AI model is split across several cards, "
        "because the cards then talk to each other all the time. The map "
        "shows where each card is wired. It does not measure how fast any "
        "route is."
    ),
    expert=(
        "Slots 21 to 28 and 6 to 9 on processor 0; 29 to 36 and 1 to 4 on "
        "processor 1. A crossing pair is attached to different processors. "
        "Counts of attachment, not measured paths."
    ),
)

_WIRING_UNKNOWN = L(
    standard=(
        "Not drawn: PCIe switches and NVLink bridges. Dell's manual shows "
        "cable connectors for four PCIe switches, but the twin has read no "
        "Dell table saying which slot sits behind which, so two cards on one "
        "processor may or may not be able to talk without it. The manual "
        "lists four-way and two-way bridges for some cards; how bridged "
        "cards communicate is not modelled."
    ),
    novice=(
        "Two things are left off the map on purpose. First, Dell's manual "
        "shows that the server contains four PCIe switches, parts that can "
        "pass data between cards, but the twin has not found Dell saying "
        "which card slot connects to which switch. Second, some cards can be "
        "joined directly to each other by a small connector called an NVLink "
        "bridge. The twin draws neither, because it would have to guess."
    ),
    expert=(
        "No switch or bridge topology drawn. Four PCIe switches appear in the "
        "manual's connector figure; no Dell slot-to-switch map read. Bridge "
        "data paths not modelled."
    ),
)


def _population_wiring(population: str) -> PopulationWiring:
    same, cross = pair_counts(POPULATIONS[population].slots)
    jobs = []
    for cards in JOB_SIZES:
        placed, ordered = place_job(population, cards), dell_order(population, cards)
        jobs.append(
            JobPlacement(
                cards=cards,
                slots=list(placed),
                same_pairs=pair_counts(placed)[0],
                cross_pairs=pair_counts(placed)[1],
                dell_slots=list(ordered),
                dell_same_pairs=pair_counts(ordered)[0],
                dell_cross_pairs=pair_counts(ordered)[1],
            )
        )
    return PopulationWiring(
        population=population, same_pairs=same, cross_pairs=cross, jobs=jobs
    )


WIRING = Wiring(
    caption=_WIRING_CAPTION,
    unknown=_WIRING_UNKNOWN,
    populations=[_population_wiring(p) for p in ("dw", "sw")],
)


def _regions(population: str) -> list[ServerRegion]:
    return [*_SHARED, *_cage(population)]


ANATOMY = ServerAnatomy(
    id="xe7740",
    name="PowerEdge XE7740 · PCIe accelerator server",
    vendor="Dell Technologies",
    form_factor="4U air-cooled rack server",
    generation="Intel Xeon 6, iDRAC10",
    year=2025,
    width=WIDTH,
    height=HEIGHT,
    overview=OVERVIEW,
    regions=_regions("dw"),
    zones=ZONES,
    populations=POPULATION_LIST,
    wiring=WIRING,
    stats=[
        Stat(label="Form factor", value="4U rack server, air cooled"),
        Stat(label="Processors", value="2 × Intel Xeon 6, up to 86 cores each"),
        Stat(label="Memory", value="32 DDR5 RDIMM slots, up to 4 TB, up to 6400 MT/s"),
        Stat(label="GPU slots", value="16 × PCIe Gen5 x16 (slots 21 to 36)"),
        Stat(label="Double-wide", value=f"8 cards, up to {DW_CAP_WATTS} W each"),
        Stat(label="Single-wide", value=f"16 cards, up to {SW_CAP_WATTS} W each"),
        Stat(label="Other PCIe", value="8 × Gen5 x16 slots and 1 × OCP NIC 3.0"),
        Stat(label="Drives", value="8 × E3.S Gen5 NVMe, 122.88 TB at most"),
        Stat(label="Boot", value="BOSS-N1 DC-MHS, 2 × M.2 NVMe, RAID 1"),
        Stat(
            label="Power supplies",
            value=(
                f"8 × 3200 W Titanium: {PSU_HIGH_LINE_WATTS:,} W at 220.1 to 240 V, "
                f"{PSU_LOW_LINE_WATTS:,} W at 200 to 220 V"
            ),
        ),
        Stat(label="Supply zones", value="CPU zone 1+1, GPU zone 3+3"),
        Stat(label="Fans", value="12 front GPU fans, 4 mid-tray dual-fan modules"),
        Stat(
            label="GPU-zone budget besides cards",
            value=f"{GPU_FAN_WATTS + BASEBOARD_WATTS + NIC_WATTS:,} W (fans, baseboard, 8 NICs)",
        ),
        Stat(label="Size", value="174.3 × 482.0 × 899.56 mm with bezel"),
        Stat(label="Weight", value="71.35 kg"),
    ],
    sources=SOURCES,
)


def anatomy_for(population: str) -> ServerAnatomy:
    """The map with the given population in the cage. Everything else is the
    same object data: the swap is the only difference."""
    return ANATOMY.model_copy(update={"regions": _regions(population)})


#: The sixteen-card map. Its region ids are a superset of the eight-card
#: map's, so it resolves every id a trace step or a tour beat names.
ANATOMY_FULL = anatomy_for("sw")

POWERON_INTRO_TITLE = "One box, two ways to fill it"

POWERON_INTRO = L(
    novice=(
        "This page walks one server through the same three events twice. "
        "First its sixteen card slots are filled with eight thick accelerator "
        "cards. The server is switched on and put to work, then the "
        "building's voltage drops, then a power supply fails. Then the eight "
        "cards come out, sixteen thin ones go in, and all three things happen "
        "again. Watch the spare power in the panel on the right. Every figure "
        "is a budget, meaning power that must be available at full load, "
        "taken from Dell's manual or added up from its numbers. Nothing here "
        "is a measurement."
    ),
    standard=(
        "The XE7740's sixteen GPU slots take eight double-wide cards of up to "
        f"{DW_CAP_WATTS} W or sixteen single-wide cards of up to "
        f"{SW_CAP_WATTS} W. This trace fills the cage the first way, powers "
        "and loads the server, drops the line voltage from 230 V to 208 V, "
        "and fails one supply. Then it refits the cage the second way and "
        "repeats the same three steps. Every watt shown is a budget at "
        "nameplate from Dell's Installation and Service Manual, or arithmetic "
        "on those figures. Play the trace and watch the GPU zone's headroom."
    ),
    expert=(
        "Budget walk at nameplate: 8 x DW at 600 W, power on, full load, "
        "230 V to 208 V, one GPU-zone PSU lost; then 16 x SW at 75 W and the "
        "same three events. Dell's figures and sums of them only."
    ),
)
