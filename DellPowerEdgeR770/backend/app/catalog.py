"""Component catalog for the PowerEdge R770 twin: backend data, not frontend
code, exactly like the chassis twins. Categories map onto the anatomy's
regions via ``region_ids`` so the UI can light up where an option physically
lives. Copy is written for a technically skilled reader new to the product:
Dell and Open Compute vocabulary (HPM, DC-SCM, DC-SCI, M-XIO, PICPWR, OCP
NIC, BOSS, PERC, E3.S, FRU) is spelled out on first use. Counts and ratings
are from the sources in anatomy.py (StorageReview's and ITPro's reviews,
Dell's iDRAC10 support article); anything else is labelled illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 7)]
_HPM = ["hpm-stem", "cpu-1", "cpu-2", "dimm-a", "dimm-b", "dimm-c", "dimm-d"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="chassis",
        name="Chassis and I/O position",
        blurb=(
            "The same modules arranged two ways: ports at the rear, or "
            "ports at the front where the cold aisle is."
        ),
        limits="2U; rear I/O about 802 mm deep, front I/O about 815 mm (without bezel)",
        region_ids=["drive-bay", "ocp-nic", "dc-scm"],
        options=[
            CatalogOption(
                id="rear-io",
                name="Rear I/O",
                summary=(
                    "The conventional layout: drives across the whole front, "
                    "network and management ports at the back."
                ),
                details=(
                    "This is the layout the twin draws. The front face is "
                    "all drive bays, up to 40 E3.S drives, and the OCP "
                    "network cards, the risers and the DC-SCM (the card "
                    "carrying the iDRAC10 management controller) are "
                    "reached from the hot aisle behind the rack. It gives "
                    "the most drive bays and suits data halls where "
                    "technicians already work at the back."
                ),
            ),
            CatalogOption(
                id="front-io",
                name="Front (cold-aisle) I/O",
                summary=(
                    "Network cards and the management port move to the "
                    "front, so cabling and service happen in the cold aisle."
                ),
                details=(
                    "StorageReview calls the cold-aisle-accessible "
                    "configuration a first for Dell's R7x0 line. OCP cards "
                    "sit on a front riser, a DB9 serial port appears on the "
                    "front, and the chassis grows about 13 mm deeper. The "
                    "front face gives up drive bays to make room. The "
                    "reason to want it is the building: with hot-aisle "
                    "containment the back of a rack can be 40 °C or more "
                    "and awkward to work in. Offering both layouts from "
                    "one design is easier when the processor board and the "
                    "management card are separate modules joined by "
                    "standard connectors; Dell does not publish how much "
                    "the two builds share."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hpm",
        name="Host processor module",
        blurb=(
            "The board that carries the processors and memory, and no "
            "longer the management controller."
        ),
        limits="One per server; two Xeon 6 sockets and 32 DDR5 slots",
        region_ids=_HPM,
        options=[
            CatalogOption(
                id="hpm-xeon6",
                name="Two-socket Xeon 6 HPM",
                summary=(
                    "The DC-MHS name for the motherboard: sockets, memory "
                    "slots, voltage regulators and standard connectors."
                ),
                details=(
                    "HPM stands for host processor module. In the Open "
                    "Compute Project's DC-MHS (Data Center Modular "
                    "Hardware System) specifications it is the board with "
                    "the processors and memory, and the specifications fix "
                    "how everything else attaches to it: M-XIO connectors "
                    "for PCIe risers, PICPWR connectors for peripheral "
                    "power, and the DC-SCI connector for the management "
                    "card. ITPro describes the R770's board as T-shaped so "
                    "the power supplies can sit one each side. StorageReview "
                    "notes small consequences of the redesign too: jumpers "
                    "have become DIP switches. DC-MHS defines several HPM "
                    "outlines; which one Dell's board follows is not stated "
                    "in the sources this twin read. Dell supports the "
                    "server with parts it has validated, so a standard "
                    "connector is not a promise that any vendor's module "
                    "will work."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management-module",
        name="Management module",
        blurb=(
            "iDRAC10 on a card of its own: the part that wakes first and "
            "decides whether the host may start."
        ),
        limits="One DC-SCM per server, on the DC-SCI connector",
        region_ids=["dc-scm", "dc-sci"],
        options=[
            CatalogOption(
                id="dc-scm-idrac10",
                name="DC-SCM with iDRAC10",
                summary=(
                    "A separate card carrying the BMC, the root of trust "
                    "and, by Dell's account, the BIOS."
                ),
                details=(
                    "DC-SCM stands for Datacenter-ready Secure Control "
                    "Module. It takes the management controller off the "
                    "motherboard and puts it on a card about the size of "
                    "an OCP network card. Dell's iDRAC10 on it is a "
                    "Nuvoton Arbel chip with four 64-bit cores at 1 GHz "
                    "and 2 GB of DDR4, running software built on OpenBMC "
                    "with Dell's additions. Dell's support article says "
                    "the DC-SCM also holds the BIOS and control FPGA "
                    "logic, which is why the card can check the host's "
                    "firmware before the host has power. ITPro's iDRAC10 "
                    "review notes the practical gain for Dell: one "
                    "management card design across the whole 17th "
                    "generation."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="idrac-licence",
        name="iDRAC10 licence",
        blurb="The same card does more as the licence tier rises.",
        limits="One tier per server: Core, Enterprise or Datacenter",
        region_ids=["dc-scm"],
        options=[
            CatalogOption(
                id="idrac-core",
                name="Core",
                summary="The base tier: monitoring, Redfish and power control.",
                details=(
                    "Every server gets health monitoring, inventory, power "
                    "control and the Redfish API (the industry-standard "
                    "REST interface for server management). Dell's tier "
                    "table shows Core without the virtual console and "
                    "virtual media that most remote administration relies "
                    "on."
                ),
            ),
            CatalogOption(
                id="idrac-enterprise",
                name="Enterprise",
                summary="Adds the remote console, virtual media and lockdown.",
                details=(
                    "The tier most data-center servers run: a remote "
                    "screen and keyboard, the ability to mount an install "
                    "image over the network, single sign-on, and System "
                    "Lockdown, which blocks configuration and firmware "
                    "changes. Dell bundles SEKM (Secure Enterprise Key "
                    "Manager, for external drive-encryption keys) and SCV "
                    "(Secured Component Verification) at this tier and "
                    "above."
                ),
            ),
            CatalogOption(
                id="idrac-datacenter",
                name="Datacenter",
                summary="Adds telemetry streaming and advanced thermal control.",
                details=(
                    "The top tier adds high-rate telemetry streaming for "
                    "fleet analytics and finer control of the fan and "
                    "thermal policy. Dell makes it the default on its XE "
                    "AI servers; on an R770 it is a choice."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb="Two Intel Xeon 6 sockets, in either of the family's two core types.",
        limits="Two sockets; up to 350 W per processor in ITPro's review unit",
        region_ids=["cpu-1", "cpu-2"],
        options=[
            CatalogOption(
                id="xeon6-p",
                name="Xeon 6 with P-cores",
                summary="Up to 86 performance cores per processor.",
                details=(
                    "P-cores (performance cores) are the large cores: "
                    "fastest per thread, with wide vector units and the "
                    "built-in accelerators for compression and "
                    "cryptography. This is the choice for databases, "
                    "licensed-per-core software and anything that waits on "
                    "a single thread. Only P-core processors reach the "
                    "8 TB memory ceiling and Dell's CXL memory options."
                ),
            ),
            CatalogOption(
                id="xeon6-e",
                name="Xeon 6 with E-cores",
                summary="Up to 144 efficient cores per processor.",
                details=(
                    "E-cores (efficient cores) are smaller and more "
                    "numerous: 288 in a two-socket server. They suit "
                    "workloads made of many independent small jobs, such "
                    "as web serving, microservices and dense "
                    "virtualization, where the count of cores per watt "
                    "matters more than the speed of each."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Thirty-two DDR5 slots, eight channels per processor.",
        limits="32 RDIMM slots; up to 8 TB on P-core processors",
        region_ids=["dimm-a", "dimm-b", "dimm-c", "dimm-d"],
        options=[
            CatalogOption(
                id="ddr5-rdimm",
                name="DDR5 RDIMM",
                summary="Registered ECC DDR5 at up to 6,400 MT/s.",
                details=(
                    "RDIMMs are registered modules with ECC (error "
                    "correction). Speed depends on how many share a "
                    "channel: 6,400 MT/s with one per channel, 5,200 MT/s "
                    "with two. Capacity reaches 8 TB with 256 GB modules. "
                    "Every fitted module adds to memory-training time at "
                    "power-on, the longest stage in the trace."
                ),
            ),
            CatalogOption(
                id="cxl-memory",
                name="CXL memory",
                summary="Memory expansion over the PCIe wiring, for P-core builds.",
                details=(
                    "CXL (Compute Express Link) lets memory attach over "
                    "PCIe-class links, not only DIMM slots. ITPro reports "
                    "that Dell will offer CXL 2.0 memory for P-core "
                    "models. It is slower than a DIMM on a native channel "
                    "and useful for capacity. M-XIO, the DC-MHS "
                    "peripheral connector, is specified for CXL as well "
                    "as PCIe."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives",
        blurb="From 16 SAS/SATA bays to 40 E3.S NVMe drives.",
        limits="Up to 40 E3.S Gen5 NVMe in the rear-I/O chassis",
        region_ids=["drive-bay"],
        options=[
            CatalogOption(
                id="e3s-40",
                name="40 x E3.S NVMe",
                summary="The densest build: 614.4 TB of PCIe Gen5 flash (StorageReview).",
                details=(
                    "E3.S is a slim drive form factor from the EDSFF "
                    "(Enterprise and Data Center Standard Form Factor) "
                    "family, designed for NVMe and for airflow. Forty fit "
                    "across a 2U front where 24 conventional 2.5-inch "
                    "drives did. Each is attached directly to the "
                    "processors over PCIe; there is no RAID card in the "
                    "path."
                ),
            ),
            CatalogOption(
                id="e3s-partial",
                name="8, 16 or 32 x E3.S NVMe",
                summary="Smaller E3.S builds that leave room and airflow for other parts.",
                details=(
                    "Fewer drives free PCIe lanes and front space, and "
                    "ease the cooling limits on hot processors and GPUs. "
                    "StorageReview also lists a four-drive rear E3.S "
                    "option."
                ),
            ),
            CatalogOption(
                id="sas-sata-24",
                name="16 or 24 x 2.5-inch SAS/SATA",
                summary="Conventional bays behind a front PERC RAID controller.",
                details=(
                    "For workloads that want hardware RAID or cheaper "
                    "SATA capacity. The PERC (PowerEdge RAID Controller: "
                    "Dell lists the H965i, H975i and H365i front cards) "
                    "sits behind the backplane. A hybrid build pairs 16 "
                    "SAS/SATA bays with eight NVMe."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Boot storage",
        blurb="The operating system on its own mirrored module.",
        limits="One BOSS-N1 module, two M.2 NVMe drives",
        region_ids=["boss"],
        options=[
            CatalogOption(
                id="boss-n1-dcmhs",
                name="BOSS-N1 DC-MHS",
                summary="Two M.2 NVMe drives in a hardware mirror, as a plug-in card.",
                details=(
                    "BOSS is Dell's Boot Optimized Storage Solution. "
                    "Keeping the operating system on its own RAID 1 pair "
                    "leaves every front bay for data and means a data "
                    "drive failure never touches the boot volume. The "
                    "17th-generation version is a DC-MHS card that plugs "
                    "directly into the board between the rear OCP slots, "
                    "where the R760's was a cabled module."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb="OCP NIC 3.0 cards, hot-insertable from outside the chassis.",
        limits="Up to four OCP NIC 3.0 cards (StorageReview)",
        region_ids=["ocp-nic"],
        options=[
            CatalogOption(
                id="ocp-nic-25g",
                name="OCP NIC 3.0, 4 x 25 GbE",
                summary="The card both reviews tested: four 25 GbE ports.",
                details=(
                    "OCP NIC 3.0 is the Open Compute Project's network "
                    "card form factor. It slides in from the rear without "
                    "opening the lid. A four-port 25 GbE card is a common "
                    "choice for virtualization hosts: two ports for "
                    "workload traffic and two for storage or migration."
                ),
            ),
            CatalogOption(
                id="ocp-nic-100g",
                name="OCP NIC 3.0, 100 GbE to 400 GbE",
                summary="Fast cards for storage-heavy or GPU builds.",
                details=(
                    "Dell offers OCP cards from 1 GbE up to 400 GbE. A "
                    "40-drive all-flash build can read far faster than "
                    "25 GbE can carry, so the network card is sized to "
                    "the drives."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Risers and accelerators",
        blurb="PCIe slots on risers that reach the board over M-XIO.",
        limits="Up to eight PCIe Gen5 slots; up to two 350 W double-wide GPUs",
        region_ids=["riser-1", "riser-2"],
        options=[
            CatalogOption(
                id="riser-mxio",
                name="PCIe Gen5 risers",
                summary="Slot carriers connected through DC-MHS's M-XIO connector.",
                details=(
                    "A riser turns board connectors into card slots. "
                    "M-XIO is the DC-MHS standard for that connection, "
                    "carrying PCIe Gen5 or CXL. ITPro counts three rear "
                    "risers with two slots each plus two single-slot "
                    "carriers in its review unit. Which risers are fitted "
                    "decides how many slots there are and how wide."
                ),
            ),
            CatalogOption(
                id="gpu-double-wide",
                name="Double-wide GPUs",
                summary="Up to two 350 W accelerators, or six 75 W single-slot cards.",
                details=(
                    "StorageReview's spec table lists up to two "
                    "double-wide 350 W GPUs or up to six 75 W cards, and "
                    "its tests used an NVIDIA H100 and an L4. Power for "
                    "them comes over PICPWR, DC-MHS's peripheral power "
                    "connector, which carries inline power monitoring. "
                    "GPU builds need the Gold fans."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb="Two hot-swap supplies, sized to the build.",
        limits="Two bays; 800 W to 3,200 W each",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="psu-1500-titanium",
                name="1,500 W Titanium",
                summary="The size StorageReview's two-processor test system used.",
                details=(
                    "Titanium is the top 80 PLUS efficiency grade. Two "
                    "supplies give redundancy: either can carry the "
                    "server if the build's peak draw fits in one. Each "
                    "has a standby output that is live whenever AC is "
                    "present; that output is what the DC-SCM runs on "
                    "before the server is powered up."
                ),
            ),
            CatalogOption(
                id="psu-3200-titanium",
                name="2,400 W or 3,200 W Titanium",
                summary="For GPU builds and the hottest processors.",
                details=(
                    "Two 350 W processors, two 350 W GPUs and 40 drives "
                    "pass 1,500 W. The largest supplies need 200 to "
                    "240 V input; Dell also lists a 277 VAC / 336 V DC "
                    "version of the 3,200 W unit and a 1,400 W unit for "
                    "-48 V DC telecom power."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="Six fans in two grades, or liquid on the processors.",
        limits="Six hot-swap fans; liquid cooling needs rack manifolds and a CDU",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="fans-silver",
                name="High-performance Silver fans",
                summary="The standard fan set, as fitted to ITPro's review unit.",
                details=(
                    "Enough for most processor and drive builds. iDRAC10 "
                    "sets their speed from temperature sensors around the "
                    "chassis."
                ),
            ),
            CatalogOption(
                id="fans-gold",
                name="High-performance Gold fans",
                summary="More airflow for GPUs and the hottest processors.",
                details=(
                    "Required by the builds that put the most heat "
                    "behind the fan wall. They are louder and draw more "
                    "power at full speed. Knowing which fans are fitted "
                    "is one reason the management card inventories its "
                    "modules before it allows a power-on."
                ),
            ),
            CatalogOption(
                id="dlc",
                name="Direct liquid cooling",
                summary="Cold plates on the processors, plumbed to the rack.",
                details=(
                    "DLC (direct liquid cooling) carries processor heat "
                    "away in coolant. It needs a rack with manifolds and "
                    "a CDU (coolant distribution unit); the fans stay "
                    "for the memory, drives and cards. The IR7000 and "
                    "PhysicsCDU twins cover that loop."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Platform security",
        blurb="What the management card checks before, during and after boot.",
        limits="Root of trust is built in; SCV needs an Enterprise or Datacenter licence",
        region_ids=["dc-scm", "dc-sci"],
        options=[
            CatalogOption(
                id="root-of-trust",
                name="Hardware root of trust",
                summary="A key in silicon that every firmware stage is checked against.",
                details=(
                    "A root of trust is a starting point that cannot be "
                    "rewritten: a key fixed in the chip. iDRAC10 verifies "
                    "its own firmware against it and then the host's. "
                    "Dell states that iDRAC10's silicon is FIPS 140-3 "
                    "certified and that it uses SHA-384, SHA-512 and "
                    "AES-256. The twin's trace draws the consequence of "
                    "the root of trust living on a separate module: "
                    "verification finishes before the host draws a watt."
                ),
            ),
            CatalogOption(
                id="scv",
                name="Secured Component Verification",
                summary="Checks the delivered server against the parts list Dell signed at the factory.",
                details=(
                    "SCV records the server's components in a signed "
                    "certificate when it is built. On arrival the "
                    "customer can compare what is fitted against that "
                    "certificate and detect a swapped or added part. In "
                    "a server made of separately replaceable modules, "
                    "being able to prove which modules are present "
                    "matters more, not less."
                ),
            ),
        ],
    ),
]
