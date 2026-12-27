"""Tower anatomy data: a PowerEdge T160 in a branch office, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized. The parts drawn are the ones Dell's manual names in its "Inside
the system" and rear-view figures; where they sit on this canvas is this
project's arrangement, not a tracing of Dell's figure.

The view is from the side with the cover off, front at the left, on a
100 x 52 canvas. Inside the chassis, front to rear: three 3.5-inch drive
bays above a 2.5-inch cage, the chipset SATA controller and the optional
PCIe fan, the board with one processor, four memory sockets and the optional
BOSS-N1 module, and a rear column with the one power supply at the top, then
the standard fan, the iDRAC9 port, the network ports and two PCIe slots.
Outside the chassis are the building: room air in front and behind, and one
wall socket.

The geometry lessons, all pinned by tests: there is exactly one region each
of kind power and cpu, and no way to light a second; every optional part the
traced build leaves out is drawn and stays dark; the wall socket is the
smallest thing on the map and one cord leaves it; and the chassis is drawn
taller in proportion than the two-socket T560's, because it is a shallower
box.
"""

from __future__ import annotations

from twinkit.flow import FlowPath

from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion


# The only shipped visual is a self-contained schematic drawn for this
# project, not a Dell product image, with an honest credit line.
TOWER_ILLO = Photo(
    url="/t160-office.svg",
    caption=(
        "The tower schematically: one wall socket, one cord, one power "
        "supply, one processor, and a mirrored pair of drives."
    ),
    credit="Schematic illustration by this project, not a Dell product image",
)

_PSU_DESC = L(
    standard=(
        "The power supply, and there is one. Dell's guide says the T160 "
        "supports one AC cabled power supply unit and lists two ratings: "
        "300 W Bronze and 500 W Platinum, both 100 to 240 V AC on a C13 cord. "
        "No redundant arrangement is listed. 'Cabled' means it is not a "
        "hot-swap module that slides out of the rear: it sits inside the "
        "chassis, held by screws, with cables to the system board, and Dell's "
        "replacement procedure starts by shutting the system down. Dell "
        "publishes efficiency targets for both units at 115 V: 82%, 85% and "
        "82% at 20%, 50% and 100% load for the Bronze unit, and 90%, 92% and "
        "89% for the Platinum. The table has no figure below 20% load, which "
        "is where a small server on the larger supply spends its idle hours. "
        "In the trace this is the part whose failure stops everything, the "
        "management controller included, since it runs on this supply's "
        "standby output."
    ),
    novice=(
        "The power supply. It turns the electricity from the wall socket "
        "into the kind the parts inside can use. There is only one. Bigger "
        "servers have two, so that one can fail without anything stopping, "
        "but Dell does not offer a second one for this server. It is also "
        "fixed inside the case with screws and cables, so replacing it means "
        "switching the server off and opening it up. Dell sells a 300-watt "
        "version and a more efficient 500-watt version. A power supply always "
        "loses some electricity as heat. Dell says how much for each one when "
        "it is working fairly hard, but not when it is doing very little, "
        "which is how a small server spends most of its time. When this part "
        "fails in the trace, everything stops, including the small management "
        "computer that would have told head office what went wrong."
    ),
    expert=(
        "One cabled AC PSU, 300 W Bronze or 500 W Platinum, 100-240 V, C13; "
        "no redundant option listed. Internal, screwed, cabled to the board; "
        "replacement is a shutdown. Dell's targets at 115 V: 82/85/82% and "
        "90/92/89% at 20/50/100% load, blank below 20%. Also feeds iDRAC "
        "standby."
    ),
)

_CPU_DESC = L(
    standard=(
        "The processor under its heat sink, and the only socket. Dell lists "
        "one Intel Xeon E-2400 series processor with up to eight cores, or a "
        "two-core Pentium G7400 or G7400T, at 35 W to 95 W of thermal design "
        "power; the installation manual and the shop page add the Xeon 6300 "
        "series. The 95 W parts need the High Performance heat sink. The "
        "traced build uses a four-core, 55 W Xeon E-2434. A two-socket server "
        "does not ride through a processor failure either, so this entry on "
        "the list of single points is the least surprising one. It is on the "
        "list because the count is of parts with no spare, and it has none."
    ),
    novice=(
        "The processor, the chip that does the computing, sitting under a "
        "metal block with fins that carries its heat away. This server has "
        "room for one. Dell sells several, from two cores up to eight. If "
        "the processor fails the server stops, and nothing you can order "
        "changes that, so it is always one of the parts counted as having no "
        "spare."
    ),
    expert=(
        "Single socket: Xeon E-2400 to 8 cores, or Pentium G7400/G7400T; "
        "35-95 W TDP; Xeon 6300 series per the manual and shop page. 95 W "
        "needs the HPR heat sink. Traced: E-2434, 4C, 55 W."
    ),
)

_DRIVE_DESC = L(
    standard=(
        "One of three 3.5-inch drive bays. The drives are cabled: each has "
        "its own power and data cable inside the chassis, and there is no "
        "hot-swap backplane. Dell's procedure for removing one begins with "
        "shutting the system down, then the air shroud comes off and the two "
        "cables are unplugged. On the chipset controller the bays take SATA "
        "drives; with a PERC adapter in a PCIe slot they take SAS or SATA. In "
        "the traced build the first two bays hold a mirrored pair under S160 "
        "software RAID, which is the one redundancy the build has."
    ),
    novice=(
        "One of three spaces for a full-size disk drive. In bigger servers a "
        "drive sits in a tray that pulls out of the front while the machine "
        "runs. Here each drive is inside the case with two cables plugged "
        "into it, so changing one means switching the server off first. In "
        "the build this page follows, two of the three spaces hold drives, "
        "and each drive keeps a full copy of what is on the other. That pair "
        "is the only place in the build where a part has a spare."
    ),
    expert=(
        "3.5-inch cabled bay, no hot-swap backplane; removal per Dell starts "
        "with a shutdown. SATA on chipset, SAS/SATA on PERC. Bays 1-2: S160 "
        "RAID 1 in the traced build."
    ),
)

_DIMM_DESC = (
    "One of four DDR5 sockets. Dell lists unregistered ECC modules (UDIMMs) "
    "of 16 GB and 32 GB, to a maximum of 128 GB. The modules are rated at "
    "5,600 MT/s (megatransfers per second), and Dell's technical guide says "
    "the processor limits them to 4,400 MT/s with one module per channel. "
    "The installation manual says up to 6,400 MT/s; the two documents "
    "disagree and this twin does not pick a winner. The traced build fits two "
    "16 GB modules and leaves two sockets empty."
)

ANATOMY = TowerAnatomy(
    id="t160",
    name="PowerEdge T160",
    vendor="Dell",
    form_factor="Single-socket 3U tower server",
    generation="16th generation PowerEdge",
    year=2024,
    width=100,
    height=52,
    overview=L(
        standard=(
            "The PowerEdge T160 is Dell's smallest tower server: a "
            "single-socket 3U box 329.5 mm tall, for a small business or a "
            "branch office. Dell's guide calls it appropriate for a quiet "
            "office environment. What sets it apart from the larger servers "
            "in this repo is how little of it comes in pairs. The guide says "
            "it supports one AC cabled power supply unit, and lists no "
            "redundant option. There is one processor socket. The drives are "
            "cabled inside the chassis, not carried in hot-swap trays. One "
            "standard fan cools it, with a second fan required only when a "
            "PCIe card, a BOSS module or a 2.5-inch drive is fitted. So the "
            "map shows a server with one of nearly everything, and the trace "
            "keeps the ledgers that follow from that: which parts have no "
            "spare, how many hours a failure costs, what the one supply "
            "draws from the wall at the light loads it runs at, and whether "
            "the room is inside the ambient class the box was ordered for. "
            "Dark regions are options the traced build did not buy."
        ),
        novice=(
            "This is a Dell PowerEdge T160, the smallest tower server Dell "
            "makes. A server is a computer that runs all day and night for a "
            "whole office, keeping its shared files and programs. This one "
            "stands on the floor like a desktop PC and is meant for small "
            "businesses and branch offices, often with nobody on site who "
            "looks after computers. Large servers have two of every "
            "important part, so that one can fail without anyone noticing. "
            "This server has one of nearly everything: one power supply, one "
            "processor, one main fan. Dell does not sell a second power "
            "supply for it. That is what keeps it small and cheap, and it "
            "changes what an owner should watch. The picture shows the parts "
            "from the side. The simulation follows one of these servers "
            "through a year and counts four things: the parts that have no "
            "spare, the hours the office spends without its server when one "
            "of them fails, the electricity used, and whether the room is "
            "cooler than the limit the server was built for. Parts shown "
            "dark are extras this particular server was bought without."
        ),
        expert=(
            "T160: 1S 3U tower, 329.5 x 132.5 x 403.8 mm. One cabled AC PSU "
            "(300 W Bronze or 500 W Platinum), no redundant option; cabled "
            "drives; one STD fan plus an HPR PCIe fan when a card, BOSS or "
            "2.5-inch drive is fitted. Ledgers: exposed single points, "
            "downtime hours, wall watts on Dell's efficiency targets, "
            "headroom under the ordered ASHRAE class. Dark regions are "
            "unbought options."
        ),
    ),
    regions=[
        TowerRegion(
            id="room-intake", kind="room", label="Room air in",
            x=0, y=2, w=9, h=48,
            description=(
                "The air of the room the tower stands in, at its front. There "
                "is no duct and no cold aisle: whatever temperature the room "
                "is, the server breathes it. Dell states the standard "
                "configuration for continuous operation at 10 to 35 °C "
                "(ASHRAE class A2) and sells options for 5 to 40 °C (A3) and "
                "5 to 45 °C (A4), all at or below 900 m and out of direct "
                "sunlight. The fourth ledger of the trace is the class limit "
                "minus this temperature."
            ),
        ),
        TowerRegion(
            id="drive-1", kind="storage", label="3.5-inch bay 1",
            x=18, y=3, w=14, h=8, description=_DRIVE_DESC,
        ),
        TowerRegion(
            id="drive-2", kind="storage", label="3.5-inch bay 2",
            x=18, y=12, w=14, h=8, description=_DRIVE_DESC,
        ),
        TowerRegion(
            id="drive-3", kind="storage", label="3.5-inch bay 3",
            x=18, y=21, w=14, h=8,
            description=(
                "The third 3.5-inch bay, empty in the traced build. A third "
                "drive outside the mirror would be a part with no spare, and "
                "the count of single points would rise by one. "
            ) + _DRIVE_DESC,
        ),
        TowerRegion(
            id="cage-25", kind="storage", label="2.5-inch cage",
            x=18, y=32, w=14, h=17,
            description=(
                "An optional cage for two 2.5-inch drives: cabled SATA or SAS, "
                "or two direct-attach NVMe drives. Dell's thermal matrix says a 2.5-inch drive in this "
                "bay requires the High Performance PCIe fan. Empty in the "
                "traced build. A single boot drive here would be one more "
                "single point of failure."
            ),
        ),
        TowerRegion(
            id="sata-s160", kind="raid", label="Chipset SATA, S160",
            x=34, y=3, w=6, h=26,
            description=(
                "The SATA controller in the chipset on the system board, and "
                "S160, Dell's software RAID that runs on it. Dell's shop page "
                "ships the server with no storage controller card by default, "
                "and the guide lists S160 as the entry option; its user's "
                "guide gives RAID 1 a maximum of two drives. A PERC H355 or "
                "H755 adapter in a PCIe slot is the hardware alternative. "
                "The mirror takes the drives off the list of single points. "
                "It does nothing for the supply the drives are powered from."
            ),
        ),
        TowerRegion(
            id="fan-pcie", kind="cooling", label="PCIe fan (optional)",
            x=34, y=32, w=6, h=17,
            description=(
                "The optional second fan, which Dell calls the High "
                "Performance (HPR) PCIe fan. Dell's thermal matrix requires "
                "it in every configuration that has a BOSS module, a PCIe "
                "card, or a 2.5-inch drive in the 2.5-inch bay. It is there "
                "to cool those parts and is not a spare for the standard fan. "
                "Not fitted in the traced build, which has none of the three."
            ),
        ),
        TowerRegion(
            id="cpu", kind="cpu", label="Processor",
            x=42, y=5, w=11, h=16, description=_CPU_DESC,
        ),
        TowerRegion(
            id="dimm-1", kind="memory", label="UDIMM",
            x=54.5, y=5, w=2.2, h=16, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="dimm-2", kind="memory", label="UDIMM",
            x=57, y=5, w=2.2, h=16, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="dimm-3", kind="memory", label="UDIMM",
            x=59.5, y=5, w=2.2, h=16, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="dimm-4", kind="memory", label="UDIMM",
            x=62, y=5, w=2.2, h=16, description=_DIMM_DESC,
        ),
        TowerRegion(
            id="boss", kind="boot", label="BOSS-N1 (optional)",
            x=42, y=32, w=14, h=9,
            description=(
                "BOSS-N1 (Boot Optimized Storage Solution): an optional "
                "module holding two M.2 SSDs in a hardware mirror, for the "
                "operating system alone. It gives the boot device a spare "
                "without spending a drive bay. Two conditions come with it in "
                "Dell's documents: it needs the PCIe fan, and it is not "
                "supported in an ASHRAE A3 or A4 environment. So the build "
                "ordered for a hot closet cannot have it. Not fitted in the "
                "traced build, which boots from its mirrored data drives."
            ),
        ),
        TowerRegion(
            id="psu", kind="power", label="Power supply",
            x=66, y=3, w=13, h=13, description=_PSU_DESC,
        ),
        TowerRegion(
            id="fan-std", kind="cooling", label="Standard fan",
            x=66, y=18, w=13, h=10,
            description=(
                "The standard (STD) cooling fan. Dell's guide says the system "
                "has one standard fan and one optional High Performance PCIe "
                "fan, and that all fans are cabled. Its speed follows the "
                "inlet air and the component temperatures. Dell does not "
                "publish what the server does if this fan fails, so the twin "
                "leaves it out of the count of single points and says so. "
                "Sound is a published figure: 4.0 bels idle and operating at "
                "25 °C for Dell's economy test build, and 5.2 bels at full "
                "load in 35 °C air."
            ),
        ),
        TowerRegion(
            id="idrac", kind="management", label="iDRAC9",
            x=66, y=30, w=13, h=5.5,
            description=(
                "iDRAC9 (integrated Dell Remote Access Controller): the "
                "management controller on the system board, with a dedicated "
                "Ethernet port at the rear. It runs whenever the supply has "
                "AC, on the supply's standby output, and it is how someone "
                "off site sees and restarts a server in an office with no IT "
                "staff. Dell's shop page offers Basic, Express, Enterprise "
                "and Datacenter licences. With one supply, a failed supply "
                "takes iDRAC with it; that is this twin's reasoning from the "
                "design, not a statement in Dell's guide."
            ),
        ),
        TowerRegion(
            id="lom", kind="network", label="2 x 1 GbE",
            x=66, y=37, w=13, h=5.5,
            description=(
                "Two 1 GbE network ports on the system board (LOM, LAN on "
                "motherboard), which Dell lists with a Broadcom BCM5720 "
                "controller. Two ports allow two paths to the office switch, "
                "the other place besides the drives where an owner can have a "
                "spare without buying a card."
            ),
        ),
        TowerRegion(
            id="pcie-1", kind="expansion", label="Slot 1",
            x=66, y=44, w=6, h=5.5,
            description=(
                "PCIe slot 1: Gen4, half height, half length, an x8 connector "
                "wired x4, connected to the processor. Empty in the traced "
                "build. Any card here requires the PCIe fan, and in an A3 or "
                "A4 environment Dell supports no card above 25 W. The slots "
                "are not hot-swappable."
            ),
        ),
        TowerRegion(
            id="pcie-2", kind="expansion", label="Slot 2",
            x=73, y=44, w=6, h=5.5,
            description=(
                "PCIe slot 2: Gen4, half height, half length, x16, connected "
                "to the processor. This is where a PERC adapter or a network "
                "card goes. Empty in the traced build."
            ),
        ),
        TowerRegion(
            id="wall-outlet", kind="outlet", label="Socket",
            x=92, y=3, w=4, h=4,
            description=(
                "One wall socket and one cord. Both supplies run on 100 to "
                "240 V AC; Dell gives a maximum input current of 4.6 A for the "
                "300 W unit and 7.0 A for the 500 W unit at low line, so any "
                "ordinary office circuit is enough. The socket is the "
                "smallest thing on the map and it is never the problem. In "
                "the supply-failure step it is the only thing still lit."
            ),
        ),
        TowerRegion(
            id="room-exhaust", kind="room", label="Room air out",
            x=91, y=12, w=9, h=38,
            description=(
                "The same room, behind the tower. Everything the server "
                "draws from the wall ends up here as heat. Dell rates the "
                "supplies' maximum heat dissipation at 1,250 BTU/hr (300 W) "
                "and 1,920 BTU/hr (500 W), calculated from the wattage "
                "rating. In an open office that is nothing. In a closed "
                "closet it is why the air is warmer than the corridor, which "
                "is the step of the trace where the ambient class starts to "
                "matter."
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="Single-socket 3U tower; 329.5 x 132.52 x 403.8 mm without feet or bezel"),
        Stat(label="Weight", value="11.64 kg fully populated; 6.31 kg without drives and supply"),
        Stat(label="Processor", value="One Intel Xeon E-2400 (up to 8 cores, 95 W) or Pentium G7400/G7400T; Xeon 6300 series per the manual"),
        Stat(label="Memory", value="Four DDR5 ECC UDIMM sockets, 16 or 32 GB modules, 128 GB maximum"),
        Stat(label="Drives", value="Up to 3 x 3.5-inch cabled, plus optionally 2 x 2.5-inch cabled or direct-attach NVMe"),
        Stat(label="Storage control", value="Chipset SATA with S160 software RAID; PERC H355 or H755; BOSS-N1 boot mirror"),
        Stat(label="Power", value="One cabled AC supply: 300 W Bronze or 500 W Platinum, 100-240 V; no redundant option listed"),
        Stat(label="Efficiency targets, 115 V", value="300 W: 82 / 85 / 82%; 500 W: 90 / 92 / 89% at 20 / 50 / 100% load; none published below 20%"),
        Stat(label="Cooling", value="One standard fan; one High Performance PCIe fan when a card, BOSS or 2.5-inch drive is fitted"),
        Stat(label="Ambient", value="A2 10-35 °C standard; A3 5-40 °C and A4 5-45 °C options (no BOSS-N1, no card above 25 W)"),
        Stat(label="Sound, economy test build", value="4.0 B idle and operating at 25 °C; 5.2 B at maximum load in 35 °C air (Dell)"),
        Stat(label="Expansion", value="Two PCIe Gen4 slots, half height, half length: x4 and x16"),
        Stat(label="Management", value="iDRAC9 with a dedicated port; two 1 GbE ports on the board"),
    ],
    photo=TOWER_ILLO,
    sources=[
        SourceLink(
            label="Dell: PowerEdge T160 Technical Guide, Rev. A03, December 2024 (one cabled supply, PSU ratings and efficiency targets, ASHRAE classes and A3/A4 restrictions, thermal matrix, acoustics, dimensions, processors, memory), mirrored copy",
            url="https://edshop.edsystem.cz/fileshare/products/datasheet/del/poweredge-t160-technical-guide%28818610%29.pdf",
        ),
        SourceLink(
            label="Dell: PowerEdge T160 Technical Guide on delltechnologies.com (returned 403 to this project's reader; read through the mirror above)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-t160-technical-guide.pdf",
        ),
        SourceLink(
            label="Dell: PowerEdge T160 Installation and Service Manual, power supply units (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/power-supply-units?guid=guid-1d05fb5e-f92b-4649-9bb5-c4e1bace37f4&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, removing the cabled PSU (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/removing-the-cabled-psu?guid=guid-bb154929-148f-4b90-971b-72c675694d51&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, before working inside your system (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/before-working-inside-your-system?guid=guid-8689e7bf-32b0-495a-9520-ad242ba4d02f&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, removing the drive from the drive cage (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/removing-the-drive-from-the-drive-cage?guid=guid-354ecaaa-4620-429d-b186-73ecdb42805d&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, cooling fan specifications (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/cooling-fan-specifications?guid=guid-4f0dbee7-a4be-44c0-a35c-a7435b244175&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, environmental specifications (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/environmental-specifications?guid=guid-c2ef14f7-8d90-466f-9867-5fcf87cca58a&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, thermal restriction matrix (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/thermal-restriction-matrix?guid=guid-2c60974a-5611-4b8e-a849-86071e1da3e3&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, expansion card slots (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/expansion-card-riser-specifications?guid=guid-7cd28ae9-6658-421e-b93d-fc98f8d22795&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, storage controllers (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/storage-controller-specifications?guid=guid-e4b8ca87-595b-48df-9500-6d2be9db9ba8&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, drives (summarised)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/drives?guid=guid-203a19a0-8c36-49e0-a327-b548de061ea4&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, memory specifications (summarised; says up to 6400 MT/s, against the technical guide's 4400)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/memory-specifications?guid=guid-3da2462a-6da1-4205-b843-150f969ba705&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, processor specifications (summarised; adds the Xeon 6300 series)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/processor-specifications?guid=guid-69945d2b-124c-488f-b3a0-08265b72a598&lang=en-us",
        ),
        SourceLink(
            label="Dell: T160 manual, inside the system (summarised; the parts this map draws)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/inside-the-system?guid=guid-10ef7018-a739-4924-9861-fd2314570708&lang=en-us",
        ),
        SourceLink(
            label="Dell: PowerEdge T160 shop page (summarised; processors, default build, A3 and A4 options, PCIe fan, iDRAC9 licences)",
            url="https://www.dell.com/en-us/shop/ipovw/poweredge-t160",
        ),
        SourceLink(
            label="Dell: PowerEdge RAID Controller S160 User's Guide, specifications (summarised; RAID 1 on two drives)",
            url="https://www.dell.com/support/manuals/en-us/poweredge-r760/perc_s160_ug1/perc-s160-specifications?guid=guid-6b31daef-ff36-4306-bea1-5f11a52ec7f3&lang=en-us",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
OFFICE_INTRO_TITLE = L(
    novice="One year in the life of a small server with no spare parts",
    standard="A year at a branch office: one of everything, so every fault is downtime",
    expert="T160 branch-office year: four ledgers",
)

OFFICE_INTRO = L(
    novice=(
        "Big servers carry two of every important part, so one can fail "
        "without anyone noticing. This small one has one power supply, one "
        "processor and one main fan, and stands in an office with nobody to "
        "look after it. Play the year and watch four numbers: how many parts "
        "have no spare, how many hours the office has spent without its "
        "server, how much electricity it draws, and how far the room is "
        "below the temperature limit it was built for. The first number "
        "never goes below two, whatever you buy."
    ),
    standard=(
        "A rack server's ledger is watts. This server's is hours. The T160 "
        "has one cabled power supply, one processor and cabled drives, and "
        "Dell lists no redundant supply for it. The trace follows one build "
        "through a year at a branch office: installed, working, shut in a "
        "hot closet for an afternoon, stopped for a day by a failed supply, "
        "and carried through a failed drive by a mirror. Four ledgers run "
        "the whole way: exposedSinglePoints, downtimeHours, wallWatts on "
        "Dell's efficiency targets, and ambientHeadroomC. The tables under "
        "the drawing run the same year on other builds. Play the trace and "
        "watch each stage light the hardware it runs on."
    ),
    expert=(
        "T160, 300 W Bronze, A2, S160 RAID 1, next-business-day part: "
        "exposed single points 2 (3 while degraded), 24.5 h down, ~737 "
        "kWh/yr, -3 °C headroom in a 38 °C closet. Loads and hours "
        "illustrative; efficiency targets and class limits are Dell's."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# The one power cord, for the moving markers on the landing page: the wall
# socket to the supply. Its rate is ``wall_watts``, so the markers stop when
# the supply fails while the socket stays lit. The cord crosses the gap
# between the supply and the socket, where no block stands.

_R = {r.id: r for r in ANATOMY.regions}


def _cord() -> FlowPath:
    outlet, supply = _R["wall-outlet"], _R["psu"]
    return FlowPath(
        id="cord", kind="power",
        label="The one cord, wall socket to power supply",
        rate_field="wall_watts", unit="W",
        points=[
            (outlet.x, outlet.y + outlet.h / 2),
            (supply.x + supply.w, supply.y + supply.h / 2),
        ],
    )


ANATOMY = ANATOMY.model_copy(update={"flow_paths": [_cord()]})
