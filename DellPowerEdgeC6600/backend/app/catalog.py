"""Component catalog for the PowerEdge C6600 twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
multi-node servers: Dell vocabulary (sled, 2U4N, iDRAC, BOSS, OCP, PERC,
E3.S, DLC, EIPT) is spelled out on first use. Counts and ratings are Dell's
where the sources in anatomy.py give them, or StorageReview's where noted;
anything else is illustrative and says so.

The categories are ordered to make the twin's argument: what the enclosure
shares comes first and is short, and what each sled owns comes after and is
long."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_CPU = [f"cpu-s{i}" for i in range(1, 5)]
_IDRAC = [f"idrac-s{i}" for i in range(1, 5)]
_NIC = [f"nic-s{i}" for i in range(1, 5)]
_DRIVES = [f"drives-s{i}" for i in range(1, 5)]
_FANS = [f"fan-{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="enclosure",
        name="Enclosure",
        blurb=(
            "The 2U box itself: sheet metal, two midplanes, a power "
            "distribution board, a chassis management board, and the front "
            "bays. It is chosen by its drive backplane."
        ),
        limits="Four sled slots; every slot holds a sled or a blank",
        region_ids=["power-dist", "cm-board"],
        options=[
            CatalogOption(
                id="c6600-16sff",
                name="C6600 with sixteen 2.5-inch bays",
                summary=(
                    "Sixteen front bays, four cabled to each sled, for "
                    "SAS/SATA, NVMe, or a universal backplane that takes both."
                ),
                details=(
                    "The enclosure the map draws. Dell's guide lists three "
                    "2.5-inch backplanes: SAS/SATA, NVMe, and a universal "
                    "backplane that accepts either drive type in a bay. In "
                    "each, the bays are split evenly between the sleds and "
                    "cabled straight to them, as StorageReview's review "
                    "describes. A sled sees its own bays and no others. Dell "
                    "notes that a universal-backplane system must be ordered "
                    "with at least one SAS/SATA drive and one NVMe drive for "
                    "full factory validation."
                ),
            ),
            CatalogOption(
                id="c6600-e3s",
                name="C6600 with eight E3.S bays",
                summary=(
                    "Eight E3.S NVMe bays, two per sled, with more of the "
                    "front left open to air."
                ),
                details=(
                    "E3.S is a newer solid-state drive shape from the EDSFF "
                    "(Enterprise and Datacenter Standard Form Factor) family, "
                    "slimmer than a 2.5-inch drive and built for NVMe. This "
                    "enclosure gives each sled two bays. StorageReview tested "
                    "this version with PCIe Gen5 drives. Fewer bays leave "
                    "more open area at the front, and Dell's thermal tables "
                    "allow hotter processors in the E3.S and no-backplane "
                    "enclosures than in the 2.5-inch ones."
                ),
            ),
            CatalogOption(
                id="c6600-diskless",
                name="C6600 with no backplane",
                summary=(
                    "No front bays: each sled boots from its own internal "
                    "drives or the network."
                ),
                details=(
                    "Dell's guide shows a diskless front. With no backplane "
                    "the enclosure shares even less than the map draws: the "
                    "sleds boot from their own BOSS-N1 modules or over the "
                    "network, and the whole front is intake. It is the "
                    "configuration with the most thermal headroom in Dell's "
                    "tables, and a common choice for compute clusters whose "
                    "data lives elsewhere."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=(
            "Two hot-swap supplies feed all four sleds. With cooling, this "
            "is one of the two things the sleds share."
        ),
        limits="Two supplies, matched; redundant only while the enclosure's draw fits within one",
        region_ids=["psu-1", "psu-2", "power-dist"],
        options=[
            CatalogOption(
                id="psu-2400",
                name="2,400 W Platinum",
                summary=(
                    "The supply the trace assumes: 100 to 240 V AC, or 240 V DC."
                ),
                details=(
                    "Dell lists a 2,400 W supply rated 80 PLUS Platinum that "
                    "accepts 100 to 240 V AC. The trace's four sleds peak "
                    "near 1,030 W at the wall (illustrative), so one supply "
                    "carries the enclosure and the second is a true spare. "
                    "That is the meaning of 1+1 redundancy: either supply can "
                    "fail or be swapped with the sleds running."
                ),
            ),
            CatalogOption(
                id="psu-1800",
                name="1,800 W Titanium",
                summary="The smallest listed supply, 200 to 240 V AC only.",
                details=(
                    "Titanium is the highest 80 PLUS efficiency grade. An "
                    "1,800 W pair suits four modest sleds. With four heavily "
                    "specified sleds the enclosure can ask for more than "
                    "1,800 W, and then the pair still powers the box but is "
                    "no longer redundant. This is why Dell's guide warns, in "
                    "capitals, that customers must size supplies with its "
                    "Enterprise Infrastructure Planning Tool (EIPT) before "
                    "ordering."
                ),
            ),
            CatalogOption(
                id="psu-2800-3200",
                name="2,800 W Titanium or 3,200 W",
                summary=(
                    "The large supplies, for four dual-socket sleds at high "
                    "processor wattage."
                ),
                details=(
                    "Dell lists a 2,800 W Titanium supply (200 to 240 V AC, "
                    "or 240 V DC) and a 3,200 W supply for 277 V AC or "
                    "336 V DC, the latter sold only in North America by "
                    "Dell's note. Four C6620 sleds with two 350 W processors "
                    "each are the case these exist for. Dell's table gives "
                    "heat dissipation of up to 12,000 BTU per hour for the "
                    "3,200 W unit, calculated from the rating."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=(
            "Four shared fans move air through all four sleds. The sleds "
            "have none of their own for their processors."
        ),
        limits="Four hot-swap fans; every sled, drive, supply and boot slot filled or blanked",
        region_ids=[*_FANS, "cm-board"],
        options=[
            CatalogOption(
                id="air",
                name="Air cooling",
                summary=(
                    "Shared fans and a heatsink and air shroud on each sled."
                ),
                details=(
                    "Dell's guide lists up to four hot-swap fans and shows "
                    "80 mm fan cages inside the chassis. Each sled carries "
                    "heatsinks and an air shroud and relies on the enclosure "
                    "for moving air. The rated range is 10 to 35 °C inlet, "
                    "with long tables of restrictions by processor wattage "
                    "and backplane. Shared fans are the one way a sled is "
                    "felt by its neighbours: the fans run for the hottest "
                    "sled (the twin's reading; Dell does not publish the "
                    "arbitration), and a reseller notes that a sled that "
                    "does not match the others drives the fans to full speed."
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling (C6620)",
                summary=(
                    "Cold plates on both processors of each Intel sled, with "
                    "leak sensors; the fans stay for everything else."
                ),
                details=(
                    "DLC (direct liquid cooling) replaces the processor "
                    "heatsinks on a C6620 sled with cold plates fed by "
                    "rubber tubes that leave through the rear of the sled. "
                    "Dell's drawings label each plate with a leak sensor. It "
                    "is how the enclosure carries processors at the top of "
                    "the range, including Intel's Xeon Max. Liquid takes the "
                    "processor heat only: memory, drives and network cards "
                    "still need the shared fans. The trace in this twin is "
                    "air cooled. The IR7000 and PhysicsCDU apps in this repo "
                    "cover the loop such plates connect to."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sled",
        name="Sled type",
        blurb=(
            "The server itself. From here down, everything in the catalog "
            "is bought four times and shared by nobody."
        ),
        limits="Four sleds of one type per enclosure; AMD and Intel sleds are not mixed",
        region_ids=_CPU,
        options=[
            CatalogOption(
                id="c6615",
                name="C6615: one AMD EPYC 8004",
                summary=(
                    "Single-socket sled with up to 64 cores and six DDR5 "
                    "DIMMs; the sled the map draws."
                ),
                details=(
                    "The C6615 carries one AMD EPYC 8004 processor (the "
                    "family AMD code-named Siena, built for performance per "
                    "watt and not peak speed) with up to 64 cores, and six "
                    "DDR5 memory slots running at up to 4,800 MT/s. "
                    "StorageReview tested four sleds with the 64-core EPYC "
                    "8534P and 576 GB each (six 96 GB modules). One socket "
                    "and six memory channels keep a sled's draw low, which "
                    "is what lets four of them sit behind two supplies with "
                    "room to spare."
                ),
            ),
            CatalogOption(
                id="c6620",
                name="C6620: two Intel Xeon Scalable",
                summary=(
                    "Dual-socket sled with sixteen DDR5 DIMMs, air or liquid "
                    "cooled."
                ),
                details=(
                    "The C6620 carries two 4th or 5th generation Intel Xeon "
                    "Scalable processors, up to 64 cores each and up to "
                    "350 W each by Dell's guide, with eight DDR5 slots per "
                    "processor at up to 5,600 MT/s. It also accepts Intel's "
                    "Xeon Max, the variant with high-bandwidth memory inside "
                    "the processor package. Four such sleds are eight "
                    "sockets in 2U, and the supply and cooling choices above "
                    "become real constraints."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="DDR5 registered DIMMs, per sled. No sled can lend memory to another.",
        limits="6 slots per C6615; 16 per C6620, one DIMM per channel",
        region_ids=_CPU,
        options=[
            CatalogOption(
                id="ddr5-c6615",
                name="Six DDR5 RDIMMs (C6615)",
                summary="One DIMM per memory channel, up to 4,800 MT/s.",
                details=(
                    "The EPYC 8004 has six memory channels, and the C6615 "
                    "gives each one slot. StorageReview lists a 576 GB "
                    "maximum, six 96 GB RDIMMs (registered DIMMs, the "
                    "buffered memory modules servers use). Empty slots take "
                    "blanks, which Dell's guide requires so that shared "
                    "airflow goes over the modules that are there."
                ),
            ),
            CatalogOption(
                id="ddr5-c6620",
                name="Sixteen DDR5 RDIMMs (C6620)",
                summary="Eight channels per socket, up to 5,600 MT/s.",
                details=(
                    "Dell's guide lists 5,600 MT/s RDIMMs up to 128 GB and "
                    "4,800 MT/s RDIMMs up to 256 GB. The largest modules "
                    "are excluded from the hot-aisle (ASHRAE A3/A4) "
                    "configurations in Dell's thermal tables."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives and controllers",
        blurb=(
            "Each sled's boot drives ride on the sled; its data drives sit "
            "in the front bays cabled to it."
        ),
        limits="Bays are split evenly between sleds and are not reassignable",
        region_ids=[*_DRIVES, *_CPU],
        options=[
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 boot module",
                summary=(
                    "Two mirrored M.2 NVMe sticks on the sled, for the "
                    "operating system."
                ),
                details=(
                    "BOSS stands for Boot Optimized Storage Solution: a "
                    "small card with two M.2 drives in a hardware mirror "
                    "(RAID 1). It keeps the operating system off the front "
                    "bays and on the sled, so a sled that is moved to "
                    "another enclosure takes its boot volume with it."
                ),
            ),
            CatalogOption(
                id="front-nvme",
                name="Front NVMe bays, direct",
                summary="NVMe drives cabled to the sled with no RAID card between.",
                details=(
                    "NVMe drives connect over PCIe from the sled through "
                    "the backplane. StorageReview describes the drives as "
                    "cabled directly to each node and split evenly. Software "
                    "on the sled, or Dell's S160 software RAID, handles "
                    "protection. If a sled is pulled its bays go dark; the "
                    "drives are intact but no neighbour can reach them. "
                    "This is the opposite of a PowerFlex or VxRail node, "
                    "whose drives are part of a pool."
                ),
            ),
            CatalogOption(
                id="perc",
                name="PERC or HBA for SAS/SATA bays",
                summary="A RAID controller or pass-through adapter, one per sled.",
                details=(
                    "PERC is the PowerEdge RAID Controller family. "
                    "StorageReview lists the H755N and H355 RAID "
                    "controllers and the HBA355i pass-through adapter for "
                    "the C6615. Each sled that wants one carries its own; "
                    "there is no enclosure-level RAID."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb=(
            "Every sled has its own ports and its own cables. The enclosure "
            "contains no switch and no shared uplink."
        ),
        limits="Per sled: one OCP 3.0 slot and up to two low-profile PCIe slots",
        region_ids=_NIC,
        options=[
            CatalogOption(
                id="ocp3",
                name="OCP 3.0 network card",
                summary=(
                    "The sled's main network adapter, in the Open Compute "
                    "Project's standard card slot."
                ),
                details=(
                    "OCP 3.0 is a standard small card shape for network "
                    "adapters that slides in from the rear. Dell's guide "
                    "lists 25 GbE cards among others, and StorageReview's "
                    "sleds each carried a four-port 25 GbE card. Sixteen "
                    "ports for four sleds means sixteen cables to the "
                    "top-of-rack switch: the price of independence is paid "
                    "in cabling."
                ),
            ),
            CatalogOption(
                id="pcie-riser",
                name="PCIe Gen5 riser slots",
                summary="Up to two low-profile x16 slots for faster or different networks.",
                details=(
                    "Each sled has up to two low-profile PCIe Gen5 x16 "
                    "slots on risers. High-performance computing sites fit "
                    "InfiniBand or 100 GbE and faster adapters here. If the "
                    "four sleds are clustered, this is where the cluster's "
                    "network lives, and it runs through the rack's switch, "
                    "not through the enclosure."
                ),
            ),
            CatalogOption(
                id="lom",
                name="Embedded 1 GbE port",
                summary="One onboard port per sled, which can also carry iDRAC traffic.",
                details=(
                    "Each sled has one embedded 1 GbE port. Dell's shared "
                    "LOM (LAN on motherboard) feature lets the iDRAC use "
                    "this port in place of its dedicated one, at the cost "
                    "of mixing management and host traffic on one cable. "
                    "Note what 'shared' means there: shared between a sled "
                    "and its own iDRAC, never between sleds."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=(
            "One iDRAC9 per sled. There is no chassis console, so four "
            "sleds are managed as four servers."
        ),
        limits="Four controllers, four addresses, four logs",
        region_ids=[*_IDRAC, "cm-board"],
        options=[
            CatalogOption(
                id="idrac9",
                name="iDRAC9, one per sled",
                summary=(
                    "Each sled's own baseboard management controller, with "
                    "its own rear port."
                ),
                details=(
                    "The iDRAC9 gives each sled remote power control, a "
                    "remote console, sensor readings, firmware updates and "
                    "an event log, over a web page, a command line, or the "
                    "Redfish API (an industry-standard management "
                    "interface). Dell's guide lists iDRAC Direct, a USB "
                    "port for a laptop at the rack, on each sled. "
                    "StorageReview notes the chassis has no dedicated "
                    "management of its own. The DellIDRAC twin in this repo "
                    "follows one controller's bring-up."
                ),
            ),
            CatalogOption(
                id="openmanage",
                name="OpenManage Enterprise",
                summary=(
                    "Dell's fleet console, which groups the four iDRACs "
                    "back into one view."
                ),
                details=(
                    "Because the enclosure offers no single point of "
                    "management, fleet software provides one. OpenManage "
                    "Enterprise discovers each iDRAC and applies firmware "
                    "baselines and configuration templates across them. "
                    "The grouping is a convenience in software: the four "
                    "controllers remain independent, and a sled moved to "
                    "another enclosure is the same server it was."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="What makes four sleds a system",
        blurb=(
            "Nothing in the enclosure. If the sleds are to cooperate, "
            "software on them does it over the rack's network."
        ),
        limits="The enclosure neither helps nor hinders",
        region_ids=[],
        options=[
            CatalogOption(
                id="standalone",
                name="Four standalone servers",
                summary="Four operating systems, four owners, one box.",
                details=(
                    "The plainest use, and the one the trace shows. Each "
                    "sled is a separate server that happens to share a "
                    "case. A hosting provider can rent the four to four "
                    "customers, because no customer's sled can see "
                    "another's drives, memory or management controller. "
                    "What they share, power and air, carries no data."
                ),
            ),
            CatalogOption(
                id="hpc-cluster",
                name="A compute cluster (HPC)",
                summary=(
                    "A scheduler treats every sled as a node; the enclosure "
                    "is only where the nodes live."
                ),
                details=(
                    "High-performance computing (HPC) is the workload Dell "
                    "names first for this platform. A job scheduler hands "
                    "work to sleds, and the sleds talk over InfiniBand or "
                    "Ethernet adapters in their own slots. A sled that "
                    "fails takes its running jobs with it, and the "
                    "scheduler reruns them elsewhere. The enclosure's "
                    "isolation is what makes that failure small."
                ),
            ),
            CatalogOption(
                id="scale-out-software",
                name="Scale-out or hyperconverged software",
                summary=(
                    "Software such as a distributed store pools the sleds' "
                    "drives over the network."
                ),
                details=(
                    "Software-defined storage or a hyperconverged stack can "
                    "run on four sleds and pool their drives. The pooling "
                    "then happens in software, over each sled's network "
                    "ports. One caution follows from the anatomy: four "
                    "sleds in one enclosure share two power supplies, so "
                    "software that spreads copies across nodes should treat "
                    "the enclosure as one failure domain for power. The "
                    "PowerFlex twin's fault sets are the mechanism for "
                    "saying so."
                ),
            ),
        ],
    ),
]
