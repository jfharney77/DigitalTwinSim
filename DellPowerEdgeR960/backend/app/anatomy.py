"""Map data for the PowerEdge R960 twin: a four-socket 4U server, opened and
seen from above, front at the left.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over exact millimetres (project scope
guardrail). In the real chassis processors 3 and 4 sit on a processor
expansion module above the system board that carries processors 1 and 2; the
map lays the two boards out one above the other on the page so all four
sockets are visible at once.

Left to right: the front drive bay, six sets of fans, the four sockets each
between two banks of eight DIMM slots, and the rear with twelve PCIe slots,
the network card slots, the management controller, the boot module and four
power supply bays. The block between the four sockets stands for the
socket-to-socket links, and it is one block on purpose: Dell's link topology
was not on the pages read, so the map does not draw which socket connects to
which.

The geometry lessons, all pinned by tests: every socket has the same sixteen
slots in two banks and nothing else has memory; the four sockets are the same
size; the links block touches no socket and claims no topology; and the air
meets drives, fans, processors and the rear in that order.
"""

from __future__ import annotations

from .leveling import L
from .models import NodeAnatomy, NodeRegion, SourceLink, Stat

SOCKET_COUNT = 4
BANKS_PER_SOCKET = 2
SLOTS_PER_BANK = 8
CHANNELS_PER_BANK = 4
FAN_SETS = 6
PCIE_SLOTS = 12
PSU_BAYS = 4


_FAN_DESC = L(
    standard=(
        "One of six sets of standard cooling fans in a row behind the drive "
        "bay. Dell's service manual says the system supports up to six sets "
        "and points to a thermal restriction matrix for which builds need "
        "which fans; that matrix was not read, so the twin gives no fan "
        "speed, airflow or power figure. Air enters at the front, crosses "
        "the drives, and is pushed over both processor boards and out of the "
        "rear. Dell also lists direct liquid cooling modules for the "
        "processors as an option."
    ),
    novice=(
        "One of six sets of fans. They stand in a row just behind the drives "
        "and push air from the front of the server to the back, over the "
        "processors and the memory, which are the parts that get hot. Dell's "
        "manual says the server takes up to six sets of fans. Which builds "
        "need all six is in a table the twin's authors did not read, so the "
        "twin gives no fan speeds or airflow numbers. Dell also offers "
        "liquid cooling for the processors, where water carries the heat "
        "away through small pipes."
    ),
    expert=(
        "One of up to six standard fan sets (Dell ISM). Front-to-rear "
        "airflow. Thermal restriction matrix not read: no speed or airflow "
        "figure. Processor DLC modules optional."
    ),
)

_CPU_DESC = L(
    standard=(
        "One of four processor sockets. Dell lists up to four 4th Generation "
        "Intel Xeon Scalable processors with up to 60 cores each, and its "
        "service manual says the supported parts are the H-series SKUs. "
        "Intel rates the 60-core one for up to eight sockets. Intel's page for the "
        "60-core part, the Xeon Platinum 8490H, gives eight DDR5 memory "
        "channels, up to four UPI links to other sockets and 4 TB of memory "
        "per processor. Processors 1 and 2 are on the system board; 3 and 4 "
        "are on the processor expansion module above it. To the operating "
        "system each socket and its 4 TB is one NUMA node, and a thread "
        "running here reaches the other three nodes' memory only through "
        "their processors."
    ),
    novice=(
        "One of the four processors. A processor is the part that does the "
        "computing, and it is made of cores that each run one job at a time. "
        "Dell says each processor here can have up to 60 cores. They are "
        "Intel Xeon processors of a kind marked H, which Intel rates for "
        "servers with up to eight processors. Two of the four sit on "
        "the main board and two on a second board above it. Each processor "
        "has its own memory plugged in on either side, up to 4 terabytes. It "
        "reaches that memory directly. To use memory that belongs to another "
        "processor, it has to ask that processor to fetch it, which takes "
        "longer. That difference is what this twin is about."
    ),
    expert=(
        "One of four sockets: 4th Gen Xeon SP H SKU, up to 60 cores (Dell). "
        "Intel 8490H: 8 DDR5 channels, up to 4 UPI links, 4 TB. CPUs 1-2 on "
        "the system board, 3-4 on the PEM. One NUMA node with its 4 TB."
    ),
)

_BANK_DESC = L(
    standard=(
        "One of eight banks of DDR5 slots, two beside each processor. A bank "
        "holds eight slots on four memory channels, two slots per channel, "
        "drawn as pairs. Dell lists 64 RDIMM slots and 16 TB at most, which "
        "is 16 slots and 4 TB per processor and 256 GB per DIMM. Every slot "
        "is wired to the memory controller of the processor beside it and to "
        "nothing else: with that processor out, the DIMMs here are "
        "unreachable however healthy they are. Filling both slots on a "
        "channel also sets the speed. Intel rates the 60-core processor at "
        "4800 MT/s with one DIMM per channel and 4400 MT/s with two, so the "
        "full build runs at 4400. Dell's own memory table could not be "
        "opened; its technical guide gives the same two speeds in the search "
        "summary read."
    ),
    novice=(
        "One of eight banks of memory slots. There are two banks beside each "
        "processor, and each bank has eight slots, drawn here in pairs. "
        "Memory comes as modules called DIMMs that push into these slots. "
        "Dell says the server has 64 slots and holds up to 16 terabytes, "
        "which works out at 16 slots and 4 terabytes for each processor, and "
        "256 gigabytes in each module. The important thing about a slot is "
        "which processor it is wired to. Each slot connects to the processor "
        "next to it and to no other. If that processor is switched off, the "
        "memory in these slots cannot be used, even though nothing is wrong "
        "with it. Filling every slot also makes the memory run slightly "
        "slower than half-filling it would: 4400 instead of 4800 on Intel's "
        "speed scale."
    ),
    expert=(
        "One of eight banks: 8 slots, 4 channels at 2DPC. 64 RDIMM slots, "
        "16 TB (Dell): 16 slots and 4 TB per socket, 256 GB per DIMM. Owned "
        "by the adjacent socket's controller only. 4800 MT/s at 1DPC, 4400 "
        "at 2DPC (Intel; Dell's table not opened)."
    ),
)

_PCIE_DESC = L(
    standard=(
        "One of up to twelve PCIe Gen5 expansion slots at the rear, carried "
        "on four risers. Dell's page lists up to 12 Gen5 slots and up to "
        "four 400 W double-wide accelerators. It names no accelerator "
        "models, and neither does the twin. Which slot is wired to which "
        "processor is in the manual's riser table, which could not be "
        "opened, so the map draws the slots unnumbered and does not tie "
        "them to sockets. On a four-socket server that mapping matters for "
        "the same reason memory placement does: a card is local to one "
        "socket and remote to the other three."
    ),
    novice=(
        "One of up to twelve slots at the back of the server for add-in "
        "cards, such as fast network cards. The slots follow a standard "
        "called PCIe, here in its fifth generation. Dell says the server "
        "takes up to 12 of them, and up to four large accelerator cards of "
        "400 watts each. Dell's page does not say which accelerator cards, "
        "so this twin does not either. Each slot is wired to one of the "
        "four processors. The table that says which could not be opened, so "
        "the map does not show it."
    ),
    expert=(
        "One of up to 12 PCIe Gen5 slots on four risers (Dell). Up to 4 x "
        "400 W DW accelerators; models not listed. Slot-to-socket mapping "
        "not read."
    ),
)

_PSU_DESC = L(
    standard=(
        "One of four power supply bays; the service manual numbers them "
        "PSU1 to PSU4, in two pairs. Dell's manual lists mixed-mode "
        "supplies of 1100 W and 1800 W and 2800 W (Titanium) and 1400 W and "
        "2400 W (Platinum), and an 1100 W supply for -48 V DC, and notes "
        "that the 1800 W and 2800 W units need 200 to 240 V. Which "
        "redundancy modes Dell supports with four supplies was read only in "
        "a search summary, so the twin does not state one, and it states no "
        "wattage for this build: Dell publishes no power figure for a "
        "configuration on the pages read."
    ),
    novice=(
        "One of four slots for power supplies. A power supply turns the "
        "electricity from the wall into the low voltages the server's parts "
        "use. Dell's manual lists several sizes, from 1,100 watts to 2,800 "
        "watts each, and says the two largest need the higher mains voltage "
        "that data centres use. A server like this has spare supplies so "
        "that one can fail without the server stopping. The twin does not "
        "say how much power this server uses, because Dell does not publish "
        "a figure for it."
    ),
    expert=(
        "One of four PSU bays (PSU1-4). Mixed mode 1100/1800/2800 W "
        "Titanium, 1400/2400 W Platinum, 1100 W -48 V DC (Dell ISM). "
        "Redundancy mode and build wattage not stated."
    ),
)


def _fan(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"fan-{i}",
        kind="cooling",
        label=f"fan set {i}",
        x=11,
        y=4 + (i - 1) * 9.4,
        w=4,
        h=8.4,
        description=_FAN_DESC,
    )


#: Each socket's quadrant: (x of its left edge, y of its top edge). Sockets
#: 1 and 2 are the system board (lower on the page), 3 and 4 the expansion
#: module (upper).
QUADRANT = {1: (18, 38), 2: (49, 38), 3: (18, 5), 4: (49, 5)}
QUADRANT_H = 21.0
BANK_W = 8.0
CPU_W = 8.0


def _socket(i: int) -> list[NodeRegion]:
    x0, y0 = QUADRANT[i]
    board = "system board" if i <= 2 else "expansion module"

    def bank(letter: str, x: float, channels: str) -> NodeRegion:
        return NodeRegion(
            id=f"dimm-{i}{letter}",
            kind="memory",
            label=f"DIMMs {i}{channels}",
            x=x,
            y=y0,
            w=BANK_W,
            h=QUADRANT_H,
            description=_BANK_DESC,
            socket=i,
            slots=SLOTS_PER_BANK,
            channels=CHANNELS_PER_BANK,
        )

    return [
        bank("a", x0, "A"),
        NodeRegion(
            id=f"cpu-{i}",
            kind="cpu",
            label=f"CPU {i} · {board}",
            x=x0 + 9.5,
            y=y0,
            w=CPU_W,
            h=QUADRANT_H,
            description=_CPU_DESC,
            socket=i,
        ),
        bank("b", x0 + 19, "B"),
    ]


def _pcie(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"pcie-{i:02d}",
        kind="pcie",
        label="PCIe Gen5 slot",
        x=80,
        y=4 + (i - 1) * 3,
        w=10,
        h=2.4,
        description=_PCIE_DESC,
    )


def _psu(i: int) -> NodeRegion:
    return NodeRegion(
        id=f"psu-{i}",
        kind="power",
        label=f"PSU {i}",
        x=92,
        y=4 + (i - 1) * 14.2,
        w=6,
        h=13,
        description=_PSU_DESC,
    )


REGIONS: list[NodeRegion] = [
    NodeRegion(
        id="drive-bay",
        kind="storage",
        label="front drive bay",
        x=2,
        y=4,
        w=7,
        h=56,
        description=L(
            standard=(
                "The front drive bay. Dell lists seven layouts, from 8 to 32 "
                "2.5-inch SAS or SATA drives, up to 24 2.5-inch NVMe drives, "
                "or up to 16 EDSFF E3.S Gen5 NVMe drives alone or with eight "
                "2.5-inch drives; the largest capacity it quotes is 491.52 "
                "TB. For an in-memory database the drives hold what memory "
                "cannot keep through a power cut: the data files the "
                "database loads at start and the log it writes as it runs. "
                "In the trace the 12 TB load reads from here."
            ),
            novice=(
                "The drives, at the front of the server where they can be "
                "pulled out and replaced. Dell offers several layouts, with "
                "anything from 8 to 32 drives. Memory forgets everything "
                "when the power goes off, and drives do not. So a database "
                "that works in memory still keeps a copy of its data on "
                "drives, and reads it all back into memory each time it "
                "starts. In this twin that is the step where 12 terabytes "
                "are loaded."
            ),
            expert=(
                "Front bay: 8 to 32 x 2.5-inch SAS/SATA, up to 24 x "
                "2.5-inch NVMe, or up to 16 x E3.S Gen5 NVMe, max 491.52 TB "
                "(Dell). Persistence and load source for the database."
            ),
        ),
    ),
    *[_fan(i) for i in range(1, FAN_SETS + 1)],
    *[r for i in (3, 4, 1, 2) for r in _socket(i)],
    NodeRegion(
        id="socket-links",
        kind="interconnect",
        label="socket links (UPI) · topology to confirm",
        x=30,
        y=28.5,
        w=34,
        h=5.5,
        description=L(
            standard=(
                "The links that make four processors one computer: Intel's "
                "Ultra Path Interconnect (UPI). Every access to memory on "
                "another socket crosses one. Intel lists up to four UPI "
                "links on the 60-core H-series processor. How the R960 "
                "wires them, which socket each link reaches and whether "
                "every pair is directly connected, is in Dell's technical "
                "guide, which could not be opened; a search summary of it "
                "gave up to four links per processor at up to 16 GT/s and "
                "no topology. So this is drawn as one block touching no "
                "socket, and it is marked to confirm. The capacity the "
                "trace uses for a path between two sockets, 40 GB/s each "
                "way, is the twin's and illustrative."
            ),
            novice=(
                "The wiring that joins the four processors so they can act "
                "as one computer. Intel calls it UPI. When a core needs "
                "memory that belongs to another processor, the request and "
                "the data travel over these links. Intel says each "
                "processor can have up to four of them. Exactly how Dell "
                "connects them inside this server, for example whether "
                "every processor has a direct line to every other, is in a "
                "document the twin's authors could not open. So the map "
                "shows one block in the middle and says the layout is still "
                "to be confirmed. It does not draw lines it cannot back up. "
                "The speed limit the twin uses for these links is an "
                "example figure."
            ),
            expert=(
                "UPI. Up to 4 links per 8490H (Intel). R960 topology not "
                "read (technical guide returned 403; summary: up to 4 "
                "links, up to 16 GT/s). Drawn as one block, to confirm. "
                "Model path capacity 40 GB/s each way, illustrative."
            ),
        ),
    ),
    *[_pcie(i) for i in range(1, PCIE_SLOTS + 1)],
    NodeRegion(
        id="ocp-lom",
        kind="pcie",
        label="OCP / LOM",
        x=80,
        y=41,
        w=10,
        h=4,
        description=L(
            standard=(
                "The built-in network card positions: an optional 1 GbE LAN "
                "on Motherboard (LOM) card and an optional OCP 3.0 card, the "
                "Open Compute Project's small form factor for network "
                "adapters. Dell's page says either or both can be fitted. "
                "The page lists no faster built-in port; fast networking on "
                "this server goes in the OCP card or the PCIe slots."
            ),
            novice=(
                "Two places for built-in network cards, which connect the "
                "server to other computers. One takes a basic card and the "
                "other takes a card in a standard shape called OCP 3.0. "
                "Dell says a server can have either or both. Faster network "
                "cards go in the larger slots above."
            ),
            expert=(
                "Optional 1 GbE LOM card and optional OCP 3.0 card; either "
                "or both (Dell)."
            ),
        ),
    ),
    NodeRegion(
        id="idrac",
        kind="management",
        label="iDRAC9",
        x=80,
        y=47,
        w=10,
        h=4,
        description=L(
            standard=(
                "iDRAC9, the management controller: a small computer on "
                "standby power with its own dedicated Ethernet port at the "
                "rear and a direct USB port at the front. It is awake "
                "whenever the server has AC, before any processor is, and "
                "it is how an administrator powers the host on, watches "
                "memory training, and reads which DIMM or processor has "
                "faulted. On a server with 64 DIMMs behind four processors "
                "that last job is not small."
            ),
            novice=(
                "The management controller, which Dell calls iDRAC. It is a "
                "tiny separate computer inside the server with its own "
                "network socket. It is switched on whenever the server is "
                "plugged in, even when the server itself is off. Someone in "
                "another building can use it to turn the server on, watch "
                "it start, and find out which part has failed if something "
                "goes wrong."
            ),
            expert=(
                "iDRAC9 on standby power: dedicated rear Ethernet, front "
                "iDRAC Direct USB (Dell). Up before the host."
            ),
        ),
    ),
    NodeRegion(
        id="boss",
        kind="storage",
        label="BOSS-N1 boot",
        x=80,
        y=53,
        w=10,
        h=4,
        description=L(
            standard=(
                "The Boot Optimized Storage Solution (BOSS-N1): two M.2 "
                "NVMe drives behind a small hardware RAID controller, "
                "holding the operating system. Keeping the boot "
                "volume here leaves every front bay for the database's "
                "data and log. The map places it at the rear; the twin did "
                "not read where the R960 mounts it."
            ),
            novice=(
                "Two small drives that hold the operating system, the "
                "software the server starts from. They are kept as a "
                "matched pair, so if one fails the other still has "
                "everything. Dell calls the part BOSS. Putting the "
                "operating system here keeps all the big drives at the "
                "front free for data."
            ),
            expert=(
                "BOSS-N1: hardware RAID over 2 x M.2 NVMe for the OS "
                "(Dell). Position on the map is schematic."
            ),
        ),
    ),
    *[_psu(i) for i in range(1, PSU_BAYS + 1)],
]


ANATOMY = NodeAnatomy(
    id="poweredge-r960",
    name="PowerEdge R960 · four sockets, one memory",
    vendor="Dell Technologies",
    form_factor="4U rack server, four sockets, air-cooled (liquid optional)",
    generation="4th Gen Intel Xeon Scalable, H SKUs (Intel launch Q1 2023)",
    year=2023,
    width=100,
    height=64,
    regions=REGIONS,
    overview=L(
        novice=(
            "A server is a computer built to sit in a rack and run other "
            "people's programs all day. Most have one or two processors. "
            "The Dell PowerEdge R960 has four, and it exists for one job: "
            "holding a very large amount of memory in one computer. It "
            "takes 64 memory modules and up to 16 terabytes, about a "
            "thousand times a good laptop. Some programs need that. A big "
            "database that keeps all its data in memory cannot be split "
            "across several small servers without being rewritten. The map "
            "shows the server from above with the lid off and the front at "
            "the left. The four processors are in the middle, each with its "
            "own memory on both sides. That closeness is the thing to "
            "notice. Each processor reaches its own memory quickly and "
            "every other processor's memory slowly, so where a program's "
            "data is put decides how fast the program runs. The twin loads "
            "the same database twice, placed carelessly and then carefully, "
            "and counts the difference. Dell sells this server through its "
            "sales team; its page shows no price. The cost of a far read "
            "and the speed of the links between processors are examples, "
            "not measurements."
        ),
        standard=(
            "The PowerEdge R960 is Dell's four-socket 4U rack server: up to "
            "four 4th Generation Intel Xeon Scalable processors with up to "
            "60 cores each, 64 DDR5 RDIMM slots and 16 TB of memory at "
            "most. It is a scale-up machine. The reason to buy it is a "
            "single address space larger than a two-socket server can "
            "hold, for an in-memory database or any workload that cannot "
            "be sharded. The map shows it opened and from above, front at "
            "the left: drive bay, six sets of fans, four sockets each "
            "between two banks of eight DIMM slots, then the rear with "
            "twelve PCIe Gen5 slots, the management controller and four "
            "power supply bays. The price of the address space is that it "
            "is four NUMA nodes. Each processor owns 4 TB; the other 12 TB "
            "is behind another processor and a UPI link. The twin loads a "
            "12 TB database twice, interleaved and then NUMA-aware, and "
            "counts the local share of accesses, the latency and the "
            "bandwidth per socket. Socket, slot and capacity figures are "
            "Dell's; channel counts and speeds are Intel's; the latency "
            "ratio and link capacity are illustrative. Dell's page shows "
            "Contact Sales and no price, and the twin quotes none."
        ),
        expert=(
            "R960: 4U, 4S 4th Gen Xeon SP (H SKUs), up to 60 cores per "
            "socket, 64 DDR5 RDIMM slots, 16 TB. Four NUMA nodes of 4 TB "
            "over UPI; topology not read. Trace: 12 TB database, "
            "interleaved versus NUMA-aware. Dell and Intel figures "
            "sourced; latency ratio and link capacity illustrative. Sold "
            "through sales, no list price."
        ),
    ),
    stats=[
        Stat(label="Processors", value="Up to four 4th Gen Intel Xeon Scalable, H SKUs, up to 60 cores each (Dell)"),
        Stat(label="Cores in the server", value="Up to 240 (derived: 4 x 60)"),
        Stat(label="Memory", value="64 DDR5 RDIMM slots, 16 TB maximum, up to 4800 MT/s (Dell)"),
        Stat(label="Memory per processor", value="16 slots on 8 channels, 4 TB (derived; 8 channels and 4 TB per Intel)"),
        Stat(label="Speed with every slot filled", value="4400 MT/s at two DIMMs per channel (Intel; Dell's table not opened)"),
        Stat(label="Channel bus rate", value="281.6 GB/s per socket at 4400 MT/s; 307.2 at 4800 (derived)"),
        Stat(label="Socket links", value="UPI, up to four links per processor (Intel); R960 topology to confirm"),
        Stat(label="Drives", value="Up to 32 x 2.5-inch SAS/SATA, 24 x 2.5-inch NVMe or 16 x E3.S Gen5 NVMe; BOSS-N1 boot (Dell)"),
        Stat(label="Expansion", value="Up to 12 PCIe Gen5 slots; optional OCP 3.0 and 1 GbE LOM cards (Dell)"),
        Stat(label="Accelerators", value="Up to four 400 W double-wide (Dell); models not listed by Dell, none named here"),
        Stat(label="Power", value="Four supply bays; 1100 W to 2800 W units listed (Dell manual). Build wattage not published"),
        Stat(label="Cooling", value="Up to six sets of standard fans; processor liquid cooling optional (Dell manual)"),
        Stat(label="Size", value="4U, 174.3 mm high, 482 mm wide, 883.195 mm deep with bezel, 60.2 kg at most (Dell)"),
        Stat(label="Availability", value="Listed with Contact Sales; no price on Dell's page, none quoted here"),
        Stat(label="The twin's model", value="Remote access 1.7 x local, 40 GB/s per socket pair each way, 10% shared data (illustrative)"),
    ],
    sources=[
        SourceLink(
            label="Dell: PowerEdge R960 product page, US (sockets, cores, memory, slots, drives, size; Contact Sales, no price)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-r960",
        ),
        SourceLink(
            label="Dell: PowerEdge R960 product page, Canada (the same specifications)",
            url="https://www.dell.com/en-ca/shop/ipovw/poweredge-r960",
        ),
        SourceLink(
            label="Dell R960 Installation and Service Manual: processor specifications (4th Gen Xeon Scalable H SKUs, up to four)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/processor-specifications?guid=guid-eba87302-35e9-4f80-9acc-84260f1141a2&lang=en-us",
        ),
        SourceLink(
            label="Dell R960 Installation and Service Manual: inside the system (processors 1 and 2 on the system board, 3 and 4 on the expansion module; PSU1 to PSU4; risers 1 to 4)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/inside-the-system?guid=guid-fe6ba293-c24b-474e-b3a6-e35e4d6f0a6f&lang=en-us",
        ),
        SourceLink(
            label="Dell R960 Installation and Service Manual: PSU specifications (1100 W to 2800 W units)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/psu-specifications?guid=guid-cb2e6800-d103-4b9d-aa53-df483e8db34d&lang=en-us",
        ),
        SourceLink(
            label="Dell R960 Installation and Service Manual: cooling fan specifications (up to six sets of standard fans)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/cooling-fan-specifications?guid=guid-59268eb8-2f27-40b2-bda5-94c21a02596c&lang=en-us",
        ),
        SourceLink(
            label="Dell R960 Installation and Service Manual: general memory module installation guidelines (bus speeds; eight or sixteen DIMMs per processor for Fault Resilient Memory)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/general-memory-module-installation-guidelines?guid=guid-841ca5c9-cf8d-4c22-9ea0-761296b8c5d7&lang=en-us",
        ),
        SourceLink(
            label="Dell R960 Installation and Service Manual: memory specifications (not opened: the page returned no table)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/memory-specifications?guid=guid-79fcf6c1-46cd-4224-b45a-d61276340cc6&lang=en-us",
        ),
        SourceLink(
            label="Dell PowerEdge R960 Technical Guide (not opened: returned 403; read only as a search summary giving 4800 MT/s at 1DPC, 4400 at 2DPC, up to four UPI links)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r960-technical-guide.pdf",
        ),
        SourceLink(
            label="Intel: Xeon Platinum 8490H specifications (60 cores, 8 memory channels, 4800 MT/s 1DPC and 4400 MT/s 2DPC, up to 4 UPI links, 4 TB)",
            url="https://www.intel.com/content/www/us/en/products/sku/231747/intel-xeon-platinum-8490h-processor-112-5m-cache-1-90-ghz/specifications.html",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
PLACEMENT_INTRO_TITLE = L(
    novice="Four processors share one memory, and most of it is far away",
    standard="What one 16 TB memory image costs when it is spread over four sockets",
    expert="R960 NUMA placement trace",
)

PLACEMENT_INTRO = L(
    novice=(
        "This server has four processors and 16 terabytes of memory, and "
        "any program on it can use all of that memory as one pool. That is "
        "why it exists. But each processor has only a quarter of the memory "
        "beside it. The rest belongs to the other three, and reaching it "
        "takes longer. Play the timeline. The server starts, tests its 64 "
        "memory modules, and loads a 12 terabyte database. Then it runs the "
        "same work twice: first with the data spread evenly everywhere, "
        "then with each processor's data kept beside it. Watch the counters "
        "on the right for how many reads stay close to home. At the end one "
        "processor is taken out, and a quarter of the memory goes with it."
    ),
    standard=(
        "The R960 puts four processors and up to 16 TB in one address "
        "space. The trace powers it on, trains 64 DIMMs, and loads a 12 TB "
        "in-memory database. Then it runs one query phase twice. "
        "Interleaved, a quarter of accesses are local and the average "
        "access costs 1.525 local ones. NUMA-aware, nine in ten are local "
        "and it costs 1.07. The two runs use the same sockets, the same "
        "memory and the same data; a test holds them to differing only in "
        "placement. Last, a socket goes offline and exactly a quarter of "
        "the memory goes with it. Socket, slot and capacity figures are "
        "Dell's and channel and speed figures are Intel's. The latency "
        "ratio, the link capacity and the workload are illustrative: the "
        "shape is the content."
    ),
    expert=(
        "4S, 16 TB, four NUMA nodes. 12 TB database: interleaved p_local "
        "0.25, 1.525 x; NUMA-aware p_local 0.9, 1.07 x. Socket offline "
        "removes 4 TB. Ratio 1.7 and link capacity illustrative."
    ),
)
