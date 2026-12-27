"""Server-anatomy data: the Dell PowerEdge R6715, drawn as a block map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical top view, not a photograph of the board: favour a correct mental
model over millimetres.

Read it from the top (the rear of the chassis) to the bottom (the front).
Across the rear run the two power supplies, one at each end, with the PCIe
risers, the OCP network card, the BOSS boot device and iDRAC between them.
The middle row is the lesson: the processor in the centre and the 24 DIMM
slots either side of it, drawn as twelve pairs. A pair is one memory
channel: its white-tab slot (kind ``dimm``) and its black-tab slot (kind
``mem``). Below them are the fan modules and, at the front, the drive bays.

Geometry lessons, all pinned by tests: there are exactly twelve pairs; the
two slots of a pair are the two slots Dell's channel table puts on one
channel; pairs are closer together than channels are; every slot is the
same size (the second slot is not a lesser one); and the slots flank the
one processor with nothing between a bank and it.

What the map does not reproduce: the physical order of the slots along the
board. Dell's manual has a figure for it that could not be read for this
twin, so channels A to F are drawn on the left and G to L on the right.
"""

from __future__ import annotations

from .engine import (
    CHANNEL_COUNT,
    CHANNEL_SLOTS,
    CHANNELS,
    LARGEST_GB,
    MAX_CAPACITY_GB,
    ONE_DPC_MTS,
    RDIMMS,
    SLOTS_TOTAL,
    TRACE_DIMM_GB,
    slot_id,
)
from .leveling import L
from .models import ChannelSlots, ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = [
    "ANATOMY", "POPULATE_INTRO", "POPULATE_INTRO_TITLE", "SLOT_W", "PAIR_GAP",
    "CHANNEL_GAP", "channel_of",
]

WIDTH = 112.0
HEIGHT = 60.0

# --- The DIMM field -------------------------------------------------------
SLOT_W = 3.0
PAIR_GAP = 0.2       # between the two slots of one channel
CHANNEL_GAP = 1.0    # between one channel and the next
SLOT_Y = 15.0
SLOT_H = 26.0
LEFT_X = 2.0
RIGHT_X = 67.8
_PITCH = 2 * SLOT_W + PAIR_GAP + CHANNEL_GAP


def channel_of(slot: int) -> str:
    """The channel Dell's table puts slot A<slot> on."""
    return next(ch for ch, pair in CHANNEL_SLOTS.items() if slot in pair)


def _slot_region(slot: int) -> ServerRegion:
    channel = channel_of(slot)
    index = CHANNELS.index(channel)
    first, second = CHANNEL_SLOTS[channel]
    is_first = slot == first
    bank_x = LEFT_X if index < CHANNEL_COUNT // 2 else RIGHT_X
    x = bank_x + (index % (CHANNEL_COUNT // 2)) * _PITCH + (0 if is_first else SLOT_W + PAIR_GAP)
    other = second if is_first else first
    if is_first:
        description = L(
            novice=(
                f"Memory slot A{slot}, with a white latch. It is the first "
                f"of the two slots on channel {channel}, one of the "
                f"processor's twelve paths to memory. Dell says to fill the "
                f"white-latch slots first, so that every stick gets a path "
                f"of its own. Its partner on the same channel is slot "
                f"A{other}."
            ),
            standard=(
                f"DIMM slot A{slot}, white release tabs: the first slot on "
                f"memory channel {channel}. Dell's manual fills the "
                f"white-tab slots first. A DIMM alone on its channel runs "
                f"at {ONE_DPC_MTS:,} MT/s. The channel's second slot is "
                f"A{other}."
            ),
            expert=f"A{slot}: channel {channel}, first slot (white tabs). Pair: A{other}.",
        )
    else:
        description = L(
            novice=(
                f"Memory slot A{slot}, with a black latch. It is the second "
                f"slot on channel {channel}, sharing that path with slot "
                f"A{other}. Filling it doubles the memory on the channel, "
                f"and the two sticks then have to share one path, so the "
                f"path runs slower. It is the same size and takes the same "
                f"stick as its partner."
            ),
            standard=(
                f"DIMM slot A{slot}, black release tabs: the second slot on "
                f"memory channel {channel}, beside A{other}. A DIMM here "
                f"makes the channel two DIMMs per channel, and Dell's "
                f"supported memory matrix then gives 4,400 MT/s for "
                f"single-rank 16 GB modules and 4,000 MT/s for every "
                f"larger one."
            ),
            expert=f"A{slot}: channel {channel}, second slot (black tabs). 2DPC with A{other}.",
        )
    return ServerRegion(
        id=slot_id(slot),
        kind="dimm" if is_first else "mem",
        label=f"A{slot}",
        x=round(x, 2),
        y=SLOT_Y,
        w=SLOT_W,
        h=SLOT_H,
        description=description,
    )


_SLOT_REGIONS = [
    _slot_region(slot)
    for channel in CHANNELS
    for slot in CHANNEL_SLOTS[channel]
]

_SIZES = ", ".join(str(gb) for gb in sorted(RDIMMS))

ANATOMY = ServerAnatomy(
    id="poweredge-r6715",
    name="Dell PowerEdge R6715 · 1U one-socket server",
    vendor="Dell Technologies + AMD",
    form_factor="1U rack server, one socket",
    generation="17th-generation PowerEdge, AMD EPYC 9005",
    year=2024,
    width=WIDTH,
    height=HEIGHT,
    channels=[
        ChannelSlots(channel=ch, slot_ids=[slot_id(s) for s in CHANNEL_SLOTS[ch]])
        for ch in CHANNELS
    ],
    processor_region_id="cpu",
    overview=L(
        novice=(
            "This is a server: a computer built to live in a rack in a data "
            "center. It is one rack unit tall, about 4.3 centimetres, and "
            "holds one large processor with up to 160 cores, the parts that "
            "do the computing. Memory comes as sticks called DIMMs that plug "
            "into slots beside the processor. The processor has twelve "
            "separate paths to memory, called channels. This board puts two "
            "slots on every channel, so it has 24 slots. That gives a "
            "choice. Put one stick on each channel and all twelve paths run "
            "at their best speed. Put a second stick on a channel and the "
            "channel holds twice as much, but two sticks now share one path "
            "and it has to run slower. So the second stick buys more memory "
            "and pays for it in speed. A job that needs a great deal of "
            "memory takes that trade gladly, and a job that fits in twelve "
            "sticks is faster without the other twelve. The map shows the "
            "24 slots in twelve pairs, one pair for each channel, so you "
            "can see which sticks share a path."
        ),
        standard=(
            "The Dell PowerEdge R6715 is a 1U one-socket server on AMD EPYC "
            "9005: one processor with up to 160 cores, twelve DDR5 memory "
            "channels, and two DIMM slots on each channel, 24 slots and a "
            "6 TB RDIMM maximum. The one idea here is the second DIMM on a "
            "channel. Dell's supported memory matrix runs every listed "
            "RDIMM at 5,200 MT/s with one DIMM per channel. With two per "
            "channel it gives 4,400 MT/s for single-rank 16 GB modules and "
            "4,000 MT/s for dual-rank and 256 GB modules. So filling the "
            "second slots doubles capacity and lowers the bandwidth "
            "ceiling, channels x MT/s x 8 bytes, by 15% or 23%. Dell's "
            "population rules allow 1, 2, 4, 6, 8, 10 or 12 DIMMs at one "
            "per channel and 16, 20 or 24 at two, and say unbalanced "
            "configurations lose performance. Honest limits: the bandwidth "
            "figures are arithmetic ceilings, not measurements; the "
            "reading of the 16 and 20 DIMM builds as eight and ten doubled "
            "channels, and the single bus speed applied to the 13-DIMM "
            "step, are this twin's; and Dell's technical guide and spec "
            "sheet could not be opened, so nothing here rests on them."
        ),
        expert=(
            "R6715: 1U, 1S EPYC 9005 (to 160 cores), 12 channels x 2 slots, "
            "6 TB. Dell's matrix: 5,200 MT/s at 1DPC; 2DPC 4,400 (1R 16 GB) "
            "or 4,000 (2R, 8R). 2DPC doubles capacity for 15% or 23% less "
            "bandwidth ceiling. Allowed counts 1, 2, 4, 6, 8, 10, 12, 16, "
            "20, 24."
        ),
    ),
    regions=[
        ServerRegion(
            id="psu-1", kind="power", label="PSU 1",
            x=2, y=2, w=14, h=10,
            description=L(
                novice=(
                    "One of the two power supplies. They sit at opposite "
                    "ends of the back of the server and each can carry it "
                    "alone, so the server keeps running if one fails. A "
                    "supply can be pulled out and replaced while the "
                    "server is on."
                ),
                standard=(
                    "Power supply 1, at one end of the rear; PSU 2 is at "
                    "the other end. Dell lists 800 W and 1,100 W Platinum, "
                    "800 W, 1,100 W, 1,500 W and 1,800 W Titanium, a "
                    "1,500 W 277 Vac and HVDC unit, and a 1,400 W -48 Vdc "
                    "unit."
                ),
                expert="PSU 1 of 2. 800 W to 1,800 W options, Platinum or Titanium; -48 Vdc 1,400 W.",
            ),
        ),
        ServerRegion(
            id="pcie-risers", kind="riser", label="PCIe Gen5 risers",
            x=18, y=2, w=30, h=10,
            description=L(
                novice=(
                    "Places for plug-in cards at the back of the server, "
                    "such as extra network cards or small graphics cards. "
                    "There can be up to three. Dell also offers a build "
                    "with two more drives here in place of cards."
                ),
                standard=(
                    "Up to three PCIe Gen5 x16 slots on risers (slots 1, 2 "
                    "and 4; slot 2 can be an OCP position), and up to "
                    "three 75 W single-wide accelerators. Dell also lists "
                    "a rear bay option of two E3.S drives. Dell's product "
                    "page and manual list RDIMM as the only memory type: "
                    "no memory expansion card is offered for these slots."
                ),
                expert="Up to 3x PCIe Gen5 x16; up to 3x 75 W SW accelerators; rear 2x E3.S option.",
            ),
        ),
        ServerRegion(
            id="ocp-nic", kind="network", label="OCP NIC 3.0",
            x=50, y=2, w=16, h=10,
            description=L(
                novice=(
                    "The network card: the server's connection to "
                    "everything else. It is a small card in a standard "
                    "size called OCP 3.0 that slides in from the back."
                ),
                standard=(
                    "The OCP NIC 3.0 position at the rear. Dell's rear "
                    "view shows OCP NIC ports; one riser slot can be "
                    "configured as a second x16 OCP 3.0 position."
                ),
                expert="OCP NIC 3.0, rear; slot 2 optionally a second OCP position.",
            ),
        ),
        ServerRegion(
            id="boss", kind="boot", label="BOSS-N1",
            x=68, y=2, w=14, h=10,
            description=L(
                novice=(
                    "A small holder for the drives the server starts up "
                    "from. Keeping the operating system here leaves all "
                    "the front drive bays free for data."
                ),
                standard=(
                    "BOSS-N1 DC-MHS, the Boot Optimized Storage Solution: "
                    "the boot device, reached from the rear, on its own "
                    "PCIe Gen3 x4 slot."
                ),
                expert="BOSS-N1 DC-MHS on slot 3 (Gen3 x4).",
            ),
        ),
        ServerRegion(
            id="idrac", kind="management", label="iDRAC10",
            x=84, y=2, w=10, h=10,
            description=L(
                novice=(
                    "A small separate computer inside the server that "
                    "lets someone far away check on it and switch it on, "
                    "even when the main processor is off. It has its own "
                    "network socket at the back."
                ),
                standard=(
                    "iDRAC10, the baseboard management controller. Dell's "
                    "rear view shows its dedicated BMC Ethernet port."
                ),
                expert="iDRAC10 BMC, dedicated rear port.",
            ),
        ),
        ServerRegion(
            id="psu-2", kind="power", label="PSU 2",
            x=96, y=2, w=14, h=10,
            description=L(
                novice=(
                    "The second power supply, at the other end of the back "
                    "from the first. Either one can run the server alone."
                ),
                standard=(
                    "Power supply 2, at the far end of the rear from "
                    "PSU 1. The pair is redundant and hot-plug."
                ),
                expert="PSU 2 of 2, redundant, hot-plug.",
            ),
        ),
        *_SLOT_REGIONS[: SLOTS_TOTAL // 2],
        ServerRegion(
            id="cpu", kind="cpu", label="EPYC 9005",
            x=47, y=17, w=19, h=22,
            description=L(
                novice=(
                    "The processor: the part that does the computing. "
                    "This server has only one, with up to 160 cores. It "
                    "has twelve channels to memory, six drawn on each "
                    "side of it. How fast it can pull data from memory "
                    "depends on how many of those channels have a stick "
                    "on them and how fast each one runs."
                ),
                standard=(
                    "One 5th Generation AMD EPYC 9005 processor, up to "
                    "160 cores; the largest in Dell's thermal matrix is "
                    "the 160-core 9845, and the highest power figure "
                    "there is 400 W. It has twelve DDR5 memory channels, "
                    "A to L. With one socket there is no second "
                    "processor's memory to reach across to."
                ),
                expert="1x EPYC 9005, to 160 cores (9845), to 400 W; 12 DDR5 channels.",
            ),
        ),
        *_SLOT_REGIONS[SLOTS_TOTAL // 2:],
        ServerRegion(
            id="fans", kind="cooling", label="Four dual-fan modules",
            x=2, y=44, w=108, h=6,
            description=L(
                novice=(
                    "A row of fans that pull air through the server from "
                    "front to back. There are up to four units with two "
                    "fans in each, and one can be swapped while the "
                    "server runs. Bigger memory sticks give off more "
                    "heat, and Dell asks for its stronger fans with them."
                ),
                standard=(
                    "Up to four hot-swap dual-fan modules, in standard "
                    "and high-performance silver (HPR Silver) grades; "
                    "direct liquid cooling of the processor is an option. "
                    "Dell's thermal restriction matrix lists the HPR "
                    "Silver fan for 96 GB, 128 GB and 256 GB RDIMMs in "
                    "every configuration."
                ),
                expert="Up to 4 hot-swap dual-fan modules, STD or HPR Silver; DLC option. HPR for 96 GB and up.",
            ),
        ),
        ServerRegion(
            id="drive-bays", kind="storage", label="Front drive bays · up to 16 E3.S NVMe",
            x=2, y=52, w=108, h=6,
            description=L(
                novice=(
                    "The drive bays at the front, where data is stored. "
                    "Drives slide in and out without opening the server. "
                    "Dell sells several layouts, from four large drives "
                    "to twenty small fast ones."
                ),
                standard=(
                    "Front bays. Dell lists up to 4 x 3.5-inch SAS or "
                    "SATA, up to 8 x 2.5-inch universal or U.2, up to "
                    "10 x 2.5-inch, and up to 16 or 20 EDSFF E3.S NVMe "
                    "drives."
                ),
                expert="Front: 4x 3.5-inch, 8 or 10x 2.5-inch, or 16 or 20x E3.S.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="1U rack, 42.8 mm high, 482.0 mm wide, 815.14 mm deep without bezel"),
        Stat(label="Processor", value="One AMD EPYC 9005, up to 160 cores"),
        Stat(label="Memory channels", value=f"{CHANNEL_COUNT} DDR5 channels, A to L, two slots each"),
        Stat(label="DIMM slots", value=f"{SLOTS_TOTAL} DDR5 RDIMM slots; maximum {MAX_CAPACITY_GB // 1024} TB ({SLOTS_TOTAL} x {LARGEST_GB} GB)"),
        Stat(label="RDIMM sizes", value=f"{_SIZES} GB (16 GB is single-rank, 256 GB is eight-rank, the rest dual-rank)"),
        Stat(label="Speed, one DIMM per channel", value=f"{ONE_DPC_MTS:,} MT/s for every listed module (modules are rated 6,400 MT/s)"),
        Stat(label="Speed, two DIMMs per channel", value="4,400 MT/s for 16 GB single-rank; 4,000 MT/s for every larger module"),
        Stat(label="Allowed DIMM counts", value="1, 2, 4, 6, 8, 10 or 12 in slots A1 to A12; 16, 20 or 24 across A1 to A24. No mixing of sizes"),
        Stat(label="This twin's build", value=f"{TRACE_DIMM_GB} GB dual-rank RDIMMs: an illustrative choice from Dell's list. Bandwidth figures are arithmetic ceilings, not measurements"),
        Stat(label="Expansion", value="Up to three PCIe Gen5 x16 slots; OCP NIC 3.0; up to three 75 W accelerators"),
        Stat(label="Drives", value="Up to 16 or 20 E3.S NVMe, 10 x 2.5-inch or 4 x 3.5-inch at the front; 2 x E3.S at the rear"),
        Stat(label="Power", value="Two hot-plug supplies, 800 W to 1,800 W"),
        Stat(label="Cooling", value="Up to four hot-swap dual-fan modules; direct liquid cooling optional"),
        Stat(label="Management", value="iDRAC10"),
        Stat(label="Availability", value="Announced October 2024; shipping"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell: PowerEdge R6715 product page (one EPYC 9005 up to 160 cores, 24 DDR5 slots, RDIMM 6 TB max, up to 5200 MT/s, drive bays, PSUs, dimensions, PCIe slots, iDRAC10)",
            url="https://www.dell.com/en-in/shop/ipovw/poweredge-r6715",
        ),
        SourceLink(
            label="Dell: R6715 Installation and Service Manual, System memory guidelines (channel-to-slot tables, supported memory matrix with speeds at one and two DIMMs per channel)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r6715/per6715_ism_pub/system-memory-guidelines?guid=guid-be955306-a058-4a28-a34b-b69a581f60c5&lang=en-us",
        ),
        SourceLink(
            label="Dell: R6715 manual, General memory module installation guidelines (allowed DIMM counts, slot order, white tabs first, no mixing, unbalanced configurations lose performance)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r6715/per6715_ism_pub/general-memory-module-installation-guidelines?guid=guid-4958ee9f-8699-4df6-8a86-bd2cf5d99b88",
        ),
        SourceLink(
            label="Dell: R6715 manual, Thermal restriction matrix (processor list to the 160-core 9845, 400 W, fan grade by RDIMM size)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r6715/per6715_ism_pub/thermal-restriction-matrix?guid=guid-ac4824e6-d4f4-4eab-a550-c4aff949a8a4&lang=en-us",
        ),
        SourceLink(
            label="Dell: R6715 manual, Cooling fan specifications (up to four sets of hot-swap dual-fan modules, STD and HPR Silver)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r6715/per6715_ism_pub/cooling-fan-specifications?guid=guid-9debaa4d-62db-4fbd-ad3d-4085f7207150&lang=en-us",
        ),
        SourceLink(
            label="Dell: R6715 manual, PSU specifications (800 W to 1,800 W supplies)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r6715/per6715_ism_pub/psu-specifications?guid=guid-e68590a1-7af2-4e93-84fc-3b86bb2b5bd8&lang=en-us",
        ),
        SourceLink(
            label="Dell: R6715 manual, rear view (PSU 1 and PSU 2 at either end, riser slots, OCP NIC ports, BOSS-N1 DC-MHS, dedicated BMC port)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r6715/per6715_ism_pub/system-configurations-rear-view-for-poweredge-r6715-system?guid=guid-9f6edf33-acd1-40c5-8b0b-809ff31f306e&lang=en-us",
        ),
        SourceLink(
            label="Dell: PowerEdge R6715 Technical Guide (not opened: the server returned 403; nothing in this twin rests on it)",
            url="https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-r6715-technical-guide.pdf",
        ),
        SourceLink(
            label="Dell: PowerEdge R6715 spec sheet (not opened: the server returned 403; nothing in this twin rests on it)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r6715-spec-sheet.pdf",
        ),
        SourceLink(
            label="ServeTheHome: Dell PowerEdge R6715 review, first page (power supplies on both sides of the chassis; about 815 mm deep)",
            url="https://www.servethehome.com/dell-poweredge-r6715-liquid-cooled-1u-amd-epyc-review/",
        ),
        SourceLink(
            label="Dell: press release of October 2024 on PowerEdge servers with 5th Generation AMD EPYC (search excerpt: R6715 announced, available from November 2024)",
            url="https://investors.delltechnologies.com/node/16861",
        ),
        SourceLink(
            label="Lenovo Press: balanced memory configurations with 5th Gen AMD EPYC (search excerpt: populated channels per socket should be 1, 2, 4, 6, 8, 10 or 12, all configured alike)",
            url="https://lenovopress.lenovo.com/lp2283-balanced-memory-configurations-with-5th-generation-amd-epyc-processors",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
POPULATE_INTRO_TITLE = L(
    novice="What a second memory stick on the same path costs",
    standard="The second DIMM per channel: twice the capacity, a slower bus",
    expert="R6715 population trace: 1DPC to 2DPC",
)

POPULATE_INTRO = L(
    novice=(
        "This server has one processor with twelve paths to memory, and two "
        "slots on each path. Follow it as the slots are filled. While every "
        "new stick gets a path of its own, the amount of memory and the "
        "amount that can move each second grow together. At twelve sticks "
        "every path is in use. From there, more memory means putting a "
        "second stick on a path, and a shared path runs slower. Watch two "
        "numbers go in opposite directions: capacity keeps rising, and the "
        "most that can move each second falls. The last step shows another "
        "way to get the same memory without the loss."
    ),
    standard=(
        "One EPYC 9005, twelve DDR5 channels, two slots per channel. The "
        "trace fills the slots with 64 GB RDIMMs in the order Dell's manual "
        "gives. Up to twelve DIMMs, each lands on its own channel at "
        "5,200 MT/s, and capacity and the bandwidth ceiling rise together "
        "to 768 GB and 499.2 GB/s. A thirteenth is not a build Dell allows "
        "and is flagged unbalanced. Dell's 16, 20 and 24 DIMM builds put "
        "two on a channel at 4,000 MT/s: 24 DIMMs hold 1,536 GB with a "
        "384.0 GB/s ceiling. The last step reaches the same 1,536 GB with "
        "twelve 128 GB DIMMs at full speed. Bandwidth is channels x MT/s x "
        "8 bytes, an arithmetic ceiling and not a measurement."
    ),
    expert=(
        "Fill 0 to 12 at 1DPC (5,200 MT/s, 499.2 GB/s at 768 GB), an "
        "unsupported 13, then 16, 20, 24 at 2DPC (4,000 MT/s, 384.0 GB/s "
        "at 1,536 GB), then 12 x 128 GB at 1DPC."
    ),
)
