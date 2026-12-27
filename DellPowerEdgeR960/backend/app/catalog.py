"""Component catalog for the PowerEdge R960 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the map's regions
via ``region_ids`` so the UI can light up where an option physically lives.
Copy is written for a technically skilled reader new to the product: Dell and
industry vocabulary (RDIMM, UPI, NUMA, E3.S, BOSS, PERC, OCP, DLC, iDRAC) is
spelled out on first use. Counts and ratings are from Dell's R960 product page
and service manual and Intel's processor page (see anatomy.py). Only options
Dell lists appear in the hardware categories; the last category describes the
placement the twin traces, and its figures are the twin's own and labelled
illustrative."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 7)]
_CPUS = [f"cpu-{i}" for i in range(1, 5)]
_BANKS = [f"dimm-{i}{b}" for i in range(1, 5) for b in "ab"]
_PCIE = [f"pcie-{i:02d}" for i in range(1, 13)]
_PSUS = [f"psu-{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb="One chassis: four sockets and 64 memory slots in 4U.",
        limits="4U, 174.3 mm high, 883.195 mm deep with bezel, 60.2 kg at most (Dell)",
        region_ids=[*_CPUS, *_BANKS],
        options=[
            CatalogOption(
                id="r960",
                name="PowerEdge R960",
                summary="Four sockets in 4U: up to 240 cores and 16 TB in one address space.",
                details=L(
                    standard=(
                        "The server the twin draws. Dell lists up to four "
                        "4th Generation Intel Xeon Scalable processors of "
                        "up to 60 cores each, 64 DDR5 slots, up to 12 PCIe "
                        "Gen5 slots and a front bay of up to 32 drives, in "
                        "a 4U chassis 174.3 mm high and up to 60.2 kg. Two "
                        "processors are on the system board and two on a "
                        "processor expansion module above it. Dell's "
                        "product page offers Contact Sales and shows no "
                        "price or configurator, so the twin quotes no "
                        "price."
                    ),
                    novice=(
                        "The server the twin draws. It is four rack units "
                        "high, about 17 centimetres, and weighs up to 60 "
                        "kilograms, so it takes two people or a lift to "
                        "rack it. Inside are places for four processors "
                        "and 64 memory modules. Two processors sit on the "
                        "main board and two on a second board above it. "
                        "Dell does not show a price for it on its website. "
                        "A buyer talks to Dell's sales team, so this twin "
                        "does not quote a price either."
                    ),
                    expert=(
                        "4U, 4S, 64 DIMM slots, up to 12 PCIe Gen5 slots, "
                        "60.2 kg at most (Dell). CPUs 3-4 on the PEM. Sold "
                        "through sales; no list price."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb="4th Generation Intel Xeon Scalable, the H-series parts built for more than two sockets.",
        limits="Up to four processors, up to 60 cores each (Dell); 8 memory channels and up to 4 UPI links each (Intel)",
        region_ids=[*_CPUS, "socket-links"],
        options=[
            CatalogOption(
                id="four-processors",
                name="Four processors",
                summary="The full build: 240 cores at most, and all 64 memory slots usable.",
                details=(
                    "Dell's service manual lists the supported parts as "
                    "4th Gen Intel Xeon Scalable H SKUs, up to four. The "
                    "product page gives up to 60 cores per processor, with "
                    "Intel QuickAssist Technology optional. Intel's page "
                    "for the 60-core H part, the Xeon Platinum 8490H, "
                    "gives eight DDR5 channels, up to four Ultra Path "
                    "Interconnect (UPI) links and 4 TB of memory per "
                    "processor. A DIMM slot works only when the processor "
                    "it is wired to is fitted, so all 64 slots need all "
                    "four processors. Dell's list of supported SKUs was "
                    "not read; the twin takes the 8490H as the 60-core "
                    "part because it is the one Intel lists with 60 cores "
                    "in the H series."
                ),
            ),
            CatalogOption(
                id="socket-links",
                name="Socket links (UPI)",
                summary="The links that carry every access to another socket's memory. Topology to confirm.",
                details=(
                    "Ultra Path Interconnect is Intel's processor-to-"
                    "processor link. Intel lists up to four on the 60-core "
                    "H part. How Dell wires them in the R960, and so how "
                    "many hops separate each pair of sockets, is in the "
                    "technical guide, which returned an access error when "
                    "the twin's authors tried to open it. The map "
                    "therefore draws no topology, and the 40 GB/s the "
                    "trace allows between a pair of sockets is "
                    "illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="DDR5 registered DIMMs, sixteen slots beside each processor.",
        limits="64 slots, RDIMM, 16 TB maximum, up to 4800 MT/s (Dell); 4400 MT/s with two DIMMs per channel (Intel)",
        region_ids=_BANKS,
        options=[
            CatalogOption(
                id="rdimm-64",
                name="64 RDIMMs, two per channel",
                summary="Every slot filled: 16 TB at 4400 MT/s.",
                details=L(
                    standard=(
                        "The build the trace uses. A registered DIMM "
                        "(RDIMM) buffers its address and command signals "
                        "so a channel can carry more and larger modules. "
                        "Dell's maximum of 16 TB over 64 slots is 256 GB "
                        "per DIMM and 4 TB per processor, which is also "
                        "Intel's maximum for the processor. Two DIMMs "
                        "share each of the eight channels, and Intel rates "
                        "that at 4400 MT/s, so a socket's channel bus rate "
                        "is 8 x 4400 x 8 bytes = 281.6 GB/s. That is an "
                        "upper bound from the bus speed, not a measured "
                        "bandwidth."
                    ),
                    novice=(
                        "The build the twin uses: every one of the 64 "
                        "slots holds a 256 gigabyte memory module, 16 "
                        "terabytes in all, 4 terabytes beside each "
                        "processor. The modules are a kind called RDIMM, "
                        "made for servers. Each processor talks to its "
                        "memory over eight separate paths called channels, "
                        "and with every slot full each channel carries two "
                        "modules. Sharing a channel makes it run a little "
                        "slower: 4400 on Intel's scale where one module "
                        "alone would run at 4800."
                    ),
                    expert=(
                        "64 x 256 GB RDIMM, 2DPC: 16 TB, 4400 MT/s "
                        "(Intel), 281.6 GB/s per socket bus rate (derived)."
                    ),
                ),
            ),
            CatalogOption(
                id="rdimm-32",
                name="32 RDIMMs, one per channel",
                summary="Half the slots filled: full speed, half the capacity ceiling.",
                details=(
                    "One DIMM on each of the 32 channels runs at 4800 "
                    "MT/s, Dell's headline speed, for a bus rate of 8 x "
                    "4800 x 8 bytes = 307.2 GB/s per socket, about 9% "
                    "more than the full build. With 256 GB DIMMs that is 8 "
                    "TB. Capacity or speed is the choice every large-"
                    "memory build makes; the twin's 12 TB database needs "
                    "the full build."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and boot",
        blurb="The front bay holds what memory cannot keep through a power cut.",
        limits="8 to 32 x 2.5-inch SAS/SATA, up to 24 x 2.5-inch NVMe, or up to 16 x E3.S Gen5 NVMe; up to 491.52 TB (Dell)",
        region_ids=["drive-bay", "boss"],
        options=[
            CatalogOption(
                id="nvme-24",
                name="24 x 2.5-inch NVMe",
                summary="Up to 368.64 TB of NVMe solid-state drives.",
                details=(
                    "NVMe drives attach over PCIe with no storage "
                    "controller between them and the processor. For an "
                    "in-memory database the bay holds the data files read "
                    "at start and the log written as transactions commit, "
                    "so its read rate sets how long a restart takes. The "
                    "twin states no load time."
                ),
            ),
            CatalogOption(
                id="e3s-16",
                name="16 x EDSFF E3.S Gen5 NVMe",
                summary="Sixteen drives in the newer E3.S shape, up to 122.88 TB, alone or with eight 2.5-inch drives.",
                details=(
                    "E3.S is one of the Enterprise and Data Center "
                    "Standard Form Factor (EDSFF) shapes that replace the "
                    "2.5-inch drive for NVMe. Dell lists up to 16 Gen5 "
                    "E3.S drives, optionally beside eight 2.5-inch SAS or "
                    "SATA drives for 245.76 TB."
                ),
            ),
            CatalogOption(
                id="sas-32",
                name="32 x 2.5-inch SAS/SATA",
                summary="The largest bay Dell lists: 32 drives, up to 491.52 TB.",
                details=(
                    "SAS and SATA drives sit behind a storage controller. "
                    "Dell lists the PERC H965i, H755 and H355 RAID "
                    "controllers and the HBA355i for internal drives, the "
                    "HBA355e for external enclosures, and S160 software "
                    "RAID."
                ),
            ),
            CatalogOption(
                id="boss",
                name="BOSS-N1 boot module",
                summary="Two M.2 NVMe drives behind hardware RAID for the operating system.",
                details=(
                    "The Boot Optimized Storage Solution keeps the "
                    "operating system on its own pair of M.2 drives, so "
                    "no front bay is spent on booting."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Expansion",
        blurb="Rear slots on four risers, and the built-in network card positions.",
        limits="Up to 12 PCIe Gen5 slots; up to four 400 W double-wide accelerators (Dell)",
        region_ids=[*_PCIE, "ocp-lom"],
        options=[
            CatalogOption(
                id="pcie-gen5",
                name="PCIe Gen5 slots",
                summary="Up to twelve, for network and storage adapters.",
                details=(
                    "Each slot is wired to one processor, so a card is "
                    "local to one NUMA node the same way a DIMM is. The "
                    "riser table that maps slots to processors could not "
                    "be opened, so the twin does not draw the mapping."
                ),
            ),
            CatalogOption(
                id="accelerators",
                name="Double-wide accelerators",
                summary="Up to four at 400 W each. Dell's page names no models, and neither does the twin.",
                details=(
                    "Dell's product page gives the count, the width and "
                    "the power per card and nothing else. Supported "
                    "models are in documents the twin's authors did not "
                    "read, so none is listed here."
                ),
            ),
            CatalogOption(
                id="ocp",
                name="OCP 3.0 and LOM cards",
                summary="An optional OCP 3.0 network card and an optional 1 GbE LOM card; either or both.",
                details=(
                    "OCP 3.0 is the Open Compute Project's form factor "
                    "for network adapters. LOM stands for LAN on "
                    "Motherboard; here it is a small card and not "
                    "soldered ports."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="Front-to-rear air over two processor boards, or liquid on the processors.",
        limits="Up to six sets of standard fans (Dell manual); no airflow or fan power figure read",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="air",
                name="Air cooling",
                summary="Six sets of standard fans behind the drive bay.",
                details=(
                    "Dell's manual lists one fan type, Standard, in up to "
                    "six sets, and refers to a thermal restriction matrix "
                    "for which configurations each fan count supports. "
                    "The matrix was not read."
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling",
                summary="Cold plates on the processors, on the system board and the expansion module.",
                details=(
                    "Direct liquid cooling (DLC) puts a coolant-fed cold "
                    "plate on each processor. Dell's manual shows liquid "
                    "cooling modules for all four processors. The memory "
                    "and everything else are still cooled by the fans."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="Four supply bays at the rear.",
        limits="1100 W to 2800 W per supply (Dell manual); redundancy mode and build wattage not stated by the twin",
        region_ids=_PSUS,
        options=[
            CatalogOption(
                id="psu-2800",
                name="2800 W Titanium",
                summary="The largest supply listed; needs 200 to 240 V AC or 240 V DC.",
                details=(
                    "Dell's manual lists it as a mixed-mode supply, "
                    "meaning it accepts AC or high-voltage DC. Titanium "
                    "is the highest 80 PLUS efficiency class."
                ),
            ),
            CatalogOption(
                id="psu-2400",
                name="2400 W Platinum",
                summary="Delivers 2400 W on high-line input and 1400 W on 100 to 120 V.",
                details=(
                    "The manual's note is specific: on low-line AC the "
                    "supply is derated to 1400 W. Dell also lists 1800 W "
                    "Titanium, 1400 W Platinum, 1100 W Titanium and an "
                    "1100 W supply for -48 V DC."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="The controller that is awake before any processor is.",
        limits="iDRAC9 with a dedicated rear Ethernet port and a front direct USB port (Dell)",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac",
                name="iDRAC9",
                summary="Out-of-band management on standby power.",
                details=(
                    "The integrated Dell Remote Access Controller runs "
                    "whenever the server has AC. It powers the host on, "
                    "reports hardware faults by slot and exposes a "
                    "Redfish API. Dell lists OpenManage Enterprise and "
                    "CloudIQ for PowerEdge as the consoles above it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="placement",
        name="Memory placement",
        blurb=(
            "Not a part you buy: a setting in the database and the "
            "operating system. It is what the trace compares."
        ),
        limits=(
            "Illustrative model: remote access 1.7 x local, 40 GB/s per "
            "socket pair each way, 10% shared data. No Dell or Intel "
            "figure was found for any of the three"
        ),
        region_ids=[*_CPUS, *_BANKS, "socket-links"],
        options=[
            CatalogOption(
                id="interleaved",
                name="Interleaved",
                summary="Pages striped over all four sockets: one access in four is local.",
                details=L(
                    standard=(
                        "The allocator hands out pages round-robin across "
                        "the nodes. Every node fills evenly and none runs "
                        "out first, which is why it is a common default "
                        "for one large process. A thread finds its page "
                        "on its own node a quarter of the time. In the "
                        "twin's illustrative model the average access "
                        "costs 0.25 + 0.75 x 1.7 = 1.525 local accesses, "
                        "and the socket links cap each socket's threads "
                        "at 160 GB/s."
                    ),
                    novice=(
                        "The data is dealt out like cards, one page to "
                        "each processor's memory in turn. It is simple "
                        "and it fills all four evenly. The cost is that a "
                        "core finds what it needs close by only one time "
                        "in four. In this twin's example the average read "
                        "then takes about one and a half times as long as "
                        "a close one."
                    ),
                    expert=(
                        "Round-robin page allocation. p_local 1/4; 1.525 "
                        "x local; 160 GB/s per socket, interconnect-bound "
                        "(illustrative)."
                    ),
                ),
            ),
            CatalogOption(
                id="numa-aware",
                name="NUMA-aware",
                summary="Each thread's data on its own socket: nine accesses in ten are local.",
                details=L(
                    standard=(
                        "The database partitions its data by node and "
                        "binds each node's threads to their partition. "
                        "Only accesses to shared data leave the node. The "
                        "twin sets the shared fraction at 10% and counts "
                        "all of it as remote, so the average access costs "
                        "0.9 + 0.1 x 1.7 = 1.07 local accesses and the "
                        "memory channels, not the links, set the "
                        "bandwidth at 281.6 GB/s per socket. It needs "
                        "software that knows the topology and a workload "
                        "that partitions."
                    ),
                    novice=(
                        "The database splits its data into four parts, "
                        "one for each processor, and keeps each group of "
                        "cores working on the part beside it. Now nine "
                        "reads in ten are close by. The tenth is for data "
                        "all four parts share. The database software has "
                        "to be built to work this way, and the data has "
                        "to split cleanly."
                    ),
                    expert=(
                        "Per-node partitions, threads bound. p_local 1 - "
                        "s = 0.9; 1.07 x local; 281.6 GB/s per socket, "
                        "channel-bound (illustrative)."
                    ),
                ),
            ),
        ],
    ),
]
