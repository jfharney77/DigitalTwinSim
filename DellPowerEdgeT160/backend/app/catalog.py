"""Component catalog for the PowerEdge T160 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the anatomy's
regions via ``region_ids`` so the UI can light up where an option physically
lives. Copy is written for a technically skilled reader new to the product:
Dell vocabulary (PERC, BOSS, LOM, iDRAC, UDIMM) is spelled out on first use.
Counts, ratings and limits are from Dell's PowerEdge T160 Technical Guide,
its Installation and Service Manual and its shop page (see anatomy.py). The
first category is not a Dell part: it is what the owner has arranged for the
day a part fails, which for a server with one of everything is the choice
that moves the downtime ledger most. Its hours are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

_DIMMS = ["dimm-1", "dimm-2", "dimm-3", "dimm-4"]
_BAYS = ["drive-1", "drive-2", "drive-3"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="repair-plan",
        name="When a part fails",
        blurb=L(
            standard=(
                "The first decision is not a part. It is how long the office "
                "waits for one, because nothing inside the box takes over "
                "when the supply stops."
            ),
            novice=(
                "The first thing to decide is not which parts go in the "
                "server. It is what happens on the day one of them breaks. "
                "This server has no second power supply to take over, so the "
                "office is without it until someone brings a new one and "
                "fits it. How long that takes is something you choose in "
                "advance."
            ),
            expert="No failover inside the box: the repair time is the outage.",
        ),
        limits="One cabled supply, no redundant option; replacement is a shutdown (Dell). Hours are illustrative.",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="next-business-day",
                name="Part by next business day",
                summary="A service level Dell names; the trace takes it as a 23-hour wait and an hour of fitting.",
                details=(
                    "Dell's guide lists on-site response service levels of "
                    "four hours or next business day. The trace follows the "
                    "slower one: the supply fails mid-afternoon, a "
                    "replacement arrives the next afternoon, and fitting a "
                    "cabled supply takes an hour, for 24 hours of outage. "
                    "The hours are this twin's and are illustrative; a fault "
                    "on a Friday evening would cost more."
                ),
            ),
            CatalogOption(
                id="four-hour-onsite",
                name="Four-hour on-site service",
                summary="The faster service level Dell names; 5 hours of outage in the comparison table.",
                details=(
                    "The same fault with the four-hour response level: a "
                    "4-hour wait and an hour of fitting. It shortens every "
                    "fault of every part, which a spare on the shelf does "
                    "not. Whether it is offered at a given address is a "
                    "question for Dell; the twin takes the name of the "
                    "service level as the wait."
                ),
            ),
            CatalogOption(
                id="spare-psu-on-shelf",
                name="A spare supply on the shelf",
                summary="A second supply bought with the server and kept in a cupboard: the outage is the hour it takes to fit.",
                details=(
                    "The supply is the one part that cannot have a spare "
                    "inside the chassis, so the nearest thing is a spare "
                    "next to it. With one in a cupboard the wait is zero and "
                    "the outage is the fitting: shut down, cover off, cables "
                    "off the board, screws out, slide and lift, and the same "
                    "in reverse. Somebody on site has to be willing to do "
                    "that, or to let in someone who is. It covers the supply "
                    "and nothing else."
                ),
            ),
            CatalogOption(
                id="second-t160",
                name="A second T160 standing by",
                summary="A whole spare server: every fault costs a two-hour move, and the electricity is for two.",
                details=(
                    "Two servers cover the supply, the processor and the "
                    "board at once, which no spare part does. The cost is in "
                    "the other ledgers: the standby box idles all year, so "
                    "the comparison table shows about 1,377 kWh against 737, "
                    "and somebody has to move the drives across or restore "
                    "last night's copy. The twin books two hours for that "
                    "(illustrative). It does not model a cluster that fails "
                    "over by itself."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supply",
        name="Power supply",
        blurb=L(
            standard=(
                "One cabled supply, chosen at order time from two. The "
                "larger one is also the more efficient class, and at a small "
                "server's loads the saving is smaller than the label "
                "suggests."
            ),
            novice=(
                "The server has one power supply, and you pick which of two "
                "when you buy it. The bigger one wastes less electricity. "
                "But a small server uses so little that the saving is a few "
                "dollars a year, and Dell does not publish how efficient "
                "the bigger one is when it is barely loaded."
            ),
            expert="One cabled PSU, two ratings; Platinum's edge is unpublished below 20% load.",
        ),
        limits="One AC cabled PSU, 100-240 V, C13; 300 W Bronze or 500 W Platinum; no redundant option listed",
        region_ids=["psu", "wall-outlet"],
        options=[
            CatalogOption(
                id="psu-300-bronze",
                name="300 W Bronze",
                summary="Dell's default: 82%, 85% and 82% efficient at 20%, 50% and 100% load.",
                details=(
                    "The supply the shop page selects by default, and the one "
                    "in all three of Dell's acoustic test builds. Maximum "
                    "input current 4.6 A at low line, heat dissipation up to "
                    "1,250 BTU/hr. A 60 W idle load is exactly 20% of its "
                    "rating, its first published efficiency point, so the "
                    "twin's 73 W at the wall rests on Dell's figure. A build "
                    "with a 95 W processor, three drives and a card has less "
                    "room under 300 W; Dell points buyers to its power "
                    "calculator for that."
                ),
            ),
            CatalogOption(
                id="psu-500-platinum",
                name="500 W Platinum",
                summary="90%, 92% and 89% at the same three loads, and headroom for the larger builds.",
                details=(
                    "Eight points better than the Bronze unit at 20% load "
                    "and seven at 50% and 100%. Maximum input current 7.0 A "
                    "at low line, heat dissipation up to 1,920 BTU/hr. The "
                    "catch for a lightly loaded server is that 60 W is 12% "
                    "of 500 W, and Dell's table is blank below 20%. Holding "
                    "the 20% figure gives 67 W at the wall and about 59 kWh "
                    "a year saved, and that is a best case. Buy it for the "
                    "headroom; the saving is real but small and not fully "
                    "published."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ambient",
        name="Ambient class",
        blurb=L(
            standard=(
                "Where the box may sit is an order-time option. The standard "
                "build is rated to 35 °C; the 40 °C and 45 °C options give "
                "up some parts to get there."
            ),
            novice=(
                "How hot a room the server may run in is something you "
                "choose when you buy it. The standard version is built for "
                "air up to 35 °C. Dell sells versions for 40 °C and 45 °C, "
                "for places like a closet with no air conditioning, and "
                "those versions cannot have certain extras."
            ),
            expert="A2 standard; A3/A4 are order options that exclude BOSS-N1 and cards above 25 W.",
        ),
        limits="A2 10-35 °C; A3 5-40 °C; A4 5-45 °C; at or below 900 m, no direct sunlight",
        region_ids=["room-intake", "room-exhaust"],
        options=[
            CatalogOption(
                id="a2-standard",
                name="ASHRAE A2, 35 °C (standard)",
                summary="10 to 35 °C continuous. Right for an office; 3 °C short on the trace's closet afternoon.",
                details=(
                    "The class Dell's thermal design section describes as "
                    "the normal range, 10 to 35 °C. Every option is "
                    "available in it. Above 900 m the limit falls by 1 °C "
                    "for every 300 m. In the trace the closet reaches 38 °C "
                    "and this build is out of specification for that step. "
                    "Dell does not publish what happens above the limit, "
                    "and the twin does not guess."
                ),
            ),
            CatalogOption(
                id="a3-40c",
                name="ASHRAE A3, 40 °C",
                summary="5 to 40 °C. In specification in the closet by 2 °C.",
                details=(
                    "A shop-page option. Dell's restrictions for an A3 or A4 "
                    "environment: BOSS-N1 is not supported, and neither are "
                    "peripheral cards above 25 W or cards Dell has not "
                    "qualified. Above 900 m the limit falls by 1 °C for "
                    "every 175 m."
                ),
            ),
            CatalogOption(
                id="a4-45c",
                name="ASHRAE A4, 45 °C",
                summary="5 to 45 °C. In specification in the closet by 7 °C; no BOSS-N1.",
                details=(
                    "The widest class the shop page offers. Same "
                    "restrictions as A3: no BOSS-N1, no card above 25 W. So "
                    "the build that tolerates the closet boots from its data "
                    "drives or from a drive of its own, and cannot have the "
                    "mirrored boot module. Above 900 m the limit falls by "
                    "1 °C for every 125 m. Dell's manual also tabulates a "
                    "Rugged range to 55 °C; the shop page read for this twin "
                    "did not offer it, and it is not modelled."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fans",
        name="Fans",
        blurb=(
            "One standard fan, and a second that is required with certain "
            "parts. The second cools those parts; it does not back up the "
            "first."
        ),
        limits="One standard (STD) fan; one optional High Performance (HPR) PCIe fan; all fans cabled",
        region_ids=["fan-std", "fan-pcie"],
        options=[
            CatalogOption(
                id="std-fan-only",
                name="Standard fan only",
                summary="Enough for every processor Dell lists, as long as no card, BOSS or 2.5-inch drive is fitted.",
                details=(
                    "Dell's thermal matrix gives a standard fan for every "
                    "processor from 35 W to 95 W, with the High Performance "
                    "heat sink on the 95 W parts. Dell's economy acoustic "
                    "build, with this fan alone, is declared at 4.0 bels "
                    "idle and operating at 25 °C, and the guide calls the "
                    "server appropriate for a quiet office."
                ),
            ),
            CatalogOption(
                id="pcie-fan",
                name="High Performance PCIe fan",
                summary="Required whenever a BOSS module, a PCIe card or a 2.5-inch drive in the 2.5-inch bay is fitted.",
                details=(
                    "The note under Dell's thermal matrix is unconditional: "
                    "with any of those three parts, the HPR PCIe fan is "
                    "needed in all configurations. So the options that add a "
                    "spare (BOSS-N1, a PERC card) also add a fan. Dell's two "
                    "acoustic builds with a PERC card reach 6.3 bels at "
                    "maximum load in 35 °C air, against 5.2 for the economy "
                    "build."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb="One socket. Every choice here is how much work the box does, never whether it has a spare.",
        limits="One processor, 35 W to 95 W; up to eight cores",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="pentium-g7400",
                name="Pentium G7400 or G7400T",
                summary="Two cores, 46 W or 35 W: the least the server can be bought with.",
                details=(
                    "Two cores and four threads, without turbo. Enough for a "
                    "file share and a print queue. Dell lists both under the "
                    "standard fan and heat sink."
                ),
            ),
            CatalogOption(
                id="xeon-e-2400-55-65w",
                name="Xeon E-2400, 55 W or 65 W",
                summary="Four to eight cores: E-2414, E-2434, E-2436, E-2468. The traced build uses the E-2434.",
                details=(
                    "The middle of the range, all on the standard fan and "
                    "heat sink. The E-2434 in the trace has four cores and "
                    "eight threads at 55 W. Dell's guide notes that E-2400 "
                    "processors in turbo mode cannot reach their maximum "
                    "frequency in this chassis because of thermal limits."
                ),
            ),
            CatalogOption(
                id="xeon-e-2400-80-95w",
                name="Xeon E-2400, 80 W or 95 W",
                summary="E-2456, E-2478, E-2486, E-2488: the 95 W parts need the High Performance heat sink.",
                details=(
                    "The top of the E-2400 list. Dell's matrix moves the 95 W "
                    "processors to the HPR heat sink. With three drives and "
                    "a card, a 95 W build is where the 500 W supply stops "
                    "being a luxury."
                ),
            ),
            CatalogOption(
                id="xeon-6300p",
                name="Xeon 6300 series",
                summary="Listed by the manual and sold on the shop page (6325P, 6333P, 6353P); newer than the technical guide read here.",
                details=(
                    "Dell's installation manual lists the Xeon 6300 series "
                    "beside the E-2400, and the shop page sells four, six "
                    "and eight-core parts at 55 W and 65 W. The technical "
                    "guide this twin read (Rev. A03) predates them, so the "
                    "twin has no thermal matrix row for them and says "
                    "nothing about their cooling. The manual notes they do "
                    "not support Windows Server 2019."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Four sockets of unregistered ECC DDR5. Dell's two documents disagree about the speed.",
        limits="Four DDR5 ECC UDIMM sockets; 16 GB or 32 GB modules; 128 GB maximum; not hot-pluggable",
        region_ids=_DIMMS,
        options=[
            CatalogOption(
                id="udimm-16",
                name="16 GB UDIMM",
                summary="Single rank, 64 GB with all four sockets filled. The traced build fits two.",
                details=(
                    "UDIMM means unbuffered: the module has no register chip, "
                    "which is the kind entry processors use. ECC (error "
                    "correcting code) means it detects and corrects single-bit "
                    "errors. The modules are rated 5,600 MT/s. Dell's "
                    "technical guide says they operate at 4,400 MT/s with "
                    "one module per channel and 4,000 with two; the "
                    "installation manual says up to 6,400 MT/s. The twin "
                    "reports both and models neither."
                ),
            ),
            CatalogOption(
                id="udimm-32",
                name="32 GB UDIMM",
                summary="Dual rank, 128 GB with all four sockets filled.",
                details=(
                    "The larger module. The technical guide gives 4,400 MT/s "
                    "with one per channel and 3,600 MT/s with two."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives",
        blurb=L(
            standard=(
                "Every drive is cabled inside the chassis. How many there "
                "are matters less to the first ledger than whether any two "
                "of them hold the same data."
            ),
            novice=(
                "The disk drives are fixed inside the case with cables, so "
                "changing one means switching the server off. What matters "
                "most is not how many drives you buy. It is whether two of "
                "them keep copies of the same data, so that one can fail "
                "without the office losing anything."
            ),
            expert="Cabled, no hot-swap trays. Exposure depends on redundancy, not count.",
        ),
        limits="Up to 3 x 3.5-inch cabled; optionally 2 x 2.5-inch cabled or 2 x 2.5-inch direct-attach NVMe",
        region_ids=[*_BAYS, "cage-25"],
        options=[
            CatalogOption(
                id="sata-35-cabled",
                name="3.5-inch SATA on the chipset",
                summary="Up to three drives on the board's own controller. The traced build has two, mirrored.",
                details=(
                    "The default arrangement: SATA drives cabled to the "
                    "chipset controller, 48 TB at most across three bays by "
                    "Dell's table. Dell's removal procedure starts with a "
                    "shutdown, which is why the trace books half an hour of "
                    "planned downtime to change one."
                ),
            ),
            CatalogOption(
                id="sas-35-on-perc",
                name="3.5-inch SAS or SATA on a PERC",
                summary="The same bays cabled to a RAID adapter in a PCIe slot.",
                details=(
                    "With a PERC (PowerEdge RAID Controller) adapter the bays "
                    "take SAS drives as well as SATA. The card occupies a "
                    "slot and brings the PCIe fan with it."
                ),
            ),
            CatalogOption(
                id="sff-cage",
                name="2 x 2.5-inch cabled drives",
                summary="Two more drives in the lower cage; needs the PCIe fan.",
                details=(
                    "SATA on the chipset, or SAS and SATA on a PERC. A single "
                    "drive here used to boot from is one more part with no "
                    "spare, and the engine counts it."
                ),
            ),
            CatalogOption(
                id="nvme-direct",
                name="2 x 2.5-inch NVMe, direct attach",
                summary="Two NVMe drives in the cage with no controller card.",
                details=(
                    "Dell's manual carries a warning for this combination: "
                    "Windows Server 2025 installation may fail when NVMe "
                    "drives are present with S160 SATA software RAID, and "
                    "Dell recommends fitting the NVMe drives after the "
                    "factory-installed operating system is deployed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-controller",
        name="Storage controller",
        blurb="What decides whether a failed drive is an outage.",
        limits="No controller by default; S160 software RAID; PERC H355 or H755; HBA355i; HBA355e external",
        region_ids=["sata-s160", "pcie-2"],
        options=[
            CatalogOption(
                id="no-raid",
                name="No RAID",
                summary="Each drive on its own. Every drive is a single point of failure.",
                details=(
                    "The cheapest build, and the one the comparison table "
                    "calls 'One drive, no RAID'. Its count of single points "
                    "is three, and its drive failure is an outage: wait for "
                    "a drive, fit it, restore from backup, about 29.5 hours "
                    "in the table (illustrative)."
                ),
            ),
            CatalogOption(
                id="s160-mirror",
                name="S160 software RAID 1",
                summary="Two SATA drives mirrored by Dell's software RAID on the chipset controller. The traced build.",
                details=(
                    "S160 is the entry level of Dell's controller table: "
                    "software RAID on SATA, with no card. Its user's guide "
                    "gives RAID 1 a maximum of two physical disks. In the "
                    "trace it turns a drive failure from an outage into a "
                    "degraded array and a planned half hour, and raises the "
                    "count of single points from two to three until the "
                    "rebuild is done."
                ),
            ),
            CatalogOption(
                id="perc-h355",
                name="PERC H355 adapter",
                summary="The entry hardware RAID card; replaces the older H345.",
                details=(
                    "A hardware RAID adapter in a PCIe slot, the 'value' "
                    "level of Dell's table. It is itself one more single "
                    "part, which the twin's count does not include because "
                    "the traced build has none. It requires the PCIe fan."
                ),
            ),
            CatalogOption(
                id="perc-h755",
                name="PERC H755 adapter",
                summary="The performance hardware RAID card.",
                details=(
                    "The top of the three levels in Dell's controller table "
                    "for this server. Same slot and fan requirements as the "
                    "H355."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Boot device",
        blurb="Where the operating system lives, and whether that place has a spare.",
        limits="BOSS-N1: hardware RAID of 2 x M.2 SSDs; needs the PCIe fan; not supported in A3 or A4",
        region_ids=["boss", *_BAYS],
        options=[
            CatalogOption(
                id="boot-from-data-drives",
                name="Boot from the data drives",
                summary="The operating system shares the mirrored pair. The traced build.",
                details=(
                    "Nothing extra to buy, and the boot device inherits "
                    "whatever redundancy the data has: a mirror in the "
                    "traced build, none in the one-drive build."
                ),
            ),
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1",
                summary="Two M.2 SSDs in a hardware mirror, for the operating system alone.",
                details=(
                    "BOSS (Boot Optimized Storage Solution) gives the boot "
                    "device its own spare and leaves the bays for data. Two "
                    "conditions: Dell requires the PCIe fan with it, and "
                    "does not support it in an A3 or A4 environment. The "
                    "'everything that can be doubled' row of the comparison "
                    "table has it, and still reads two."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Remote management",
        blurb=(
            "For an office with nobody on site, iDRAC9 is the administrator's "
            "eyes. It runs from the same one supply as everything else."
        ),
        limits="iDRAC9 with a dedicated Ethernet port; Basic, Express, Enterprise or Datacenter licence",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac9-basic",
                name="iDRAC9 Basic",
                summary="The shop page's default licence.",
                details=(
                    "iDRAC9 (integrated Dell Remote Access Controller) is on "
                    "the board in every build, with its own network port and "
                    "a front USB port for direct access. The shop page lists "
                    "Basic as the default and Express above it. What each "
                    "licence adds is Dell's licensing detail and is not "
                    "restated here."
                ),
            ),
            CatalogOption(
                id="idrac9-enterprise",
                name="iDRAC9 Enterprise or Datacenter",
                summary="The upper licences; Dell ties power monitoring and System Lockdown to them.",
                details=(
                    "Dell's guide says iDRAC Enterprise and Datacenter "
                    "monitor, report and control power consumption at the "
                    "processor, memory and system level, and that System "
                    "Lockdown requires one of them. Neither changes the fact "
                    "the trace turns on: when the one supply fails, iDRAC "
                    "has no power either."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Network",
        blurb="Two ports on the board, and two slots for more.",
        limits="2 x 1 GbE LOM (Broadcom BCM5720); two PCIe Gen4 slots, half height, half length",
        region_ids=["lom", "pcie-1", "pcie-2"],
        options=[
            CatalogOption(
                id="lom-1gbe",
                name="The two 1 GbE ports on the board",
                summary="LOM (LAN on motherboard): enough for a branch office, and two of them.",
                details=(
                    "No card, no extra fan. With both ports cabled, a failed "
                    "cable or switch port does not cut the server off."
                ),
            ),
            CatalogOption(
                id="nic-10gbe",
                name="A 10 GbE adapter",
                summary="The shop page lists a Broadcom 57416 dual-port 10GBASE-T low-profile card.",
                details=(
                    "A card in a slot brings the PCIe fan with it by Dell's "
                    "thermal matrix, and in an A3 or A4 environment it must "
                    "be Dell-qualified and no more than 25 W."
                ),
            ),
        ],
    ),
]
