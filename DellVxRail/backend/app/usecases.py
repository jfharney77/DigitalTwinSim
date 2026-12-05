"""Worked use cases: what a VxRail cluster actually gets deployed for.

Each use case is a narrative plus a bill of materials whose category/option
ids must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to HCI. Quantities are per
cluster; qty on a per-node category means "this option, in each of N nodes".
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="vdi",
        title="Virtual desktop infrastructure (VDI)",
        summary=L(
            standard=(
                "A GPU-accelerated VP-760 cluster serving hundreds of virtual "
                "desktops — high memory per node, all-NVMe vSAN ESA, and a "
                "100 GbE RoCE fabric so login storms and boot storms stay smooth."
            ),
            novice=(
                "A cluster of VP-760 nodes with graphics cards, providing "
                "virtual desktops to hundreds of people. A virtual desktop "
                "is a person's desktop computer running in the data centre "
                "and shown on their screen. Each node has a lot of memory, "
                "all its storage is on fast solid-state drives, and the "
                "network runs at 100 gigabits a second with the fast RoCE "
                "method. Together these keep things smooth at the worst "
                "moments, when everyone logs in or every desktop starts up "
                "at once."
            ),
            expert=(
                "A GPU-accelerated VP-760 cluster for hundreds of virtual "
                "desktops: high memory per node, all-NVMe vSAN ESA and a "
                "100 GbE RoCE fabric to absorb login and boot storms."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The workload: replace aging desktop PCs with virtual "
                    "desktops (VDI) for a few hundred office and engineering "
                    "users. Each user expects a responsive machine with hardware "
                    "graphics; IT wants them all running in the data center, "
                    "centrally patched and backed up. VDI is notorious for "
                    "'storms' — everyone logging in at 9am, or a mass reboot "
                    "after patching — that hammer storage and memory at once."
                ),
                novice=(
                    "The job to be done: replace ageing desktop PCs with "
                    "virtual desktops for a few hundred office workers and "
                    "engineers. A virtual desktop, often shortened to VDI, "
                    "is a desktop computer that runs as software in the "
                    "data centre. The user sees and controls it from a "
                    "simple device on their desk. Each user expects it to "
                    "respond quickly and to handle graphics properly. The "
                    "IT department wants all of them in the data centre, "
                    "where they can be updated and backed up in one place. "
                    "Virtual desktops are known for 'storms'. Everyone "
                    "logs in at 9am, or every desktop restarts after an "
                    "update. Either one puts a sudden heavy load on "
                    "storage and memory at the same moment."
                ),
                expert=(
                    "The workload: VDI for a few hundred office and "
                    "engineering users, with hardware graphics, centrally "
                    "patched and backed up. The known hazard is storms, a "
                    "9am login or a mass reboot after patching, hitting "
                    "storage and memory at once."
                ),
            ),
            L(
                standard=(
                    "Why VxRail fits: VDI is gated by memory and graphics, not by "
                    "raw cores, so the design is VP-760 nodes with 2 TB of memory "
                    "and data-center GPUs partitioned across many desktops "
                    "(vGPU). vSAN ESA on all-NVMe drives absorbs boot and login "
                    "storms because every drive serves both cache and capacity "
                    "and writes are logged efficiently; the 100 GbE RoCE fabric "
                    "keeps the storage that vSAN mirrors between nodes off the "
                    "latency path. Crucially for a desktop estate that only grows, "
                    "the cluster scales one node at a time — add users, add a "
                    "node, and its CPU, memory, GPU, and NVMe all join the running "
                    "cluster."
                ),
                novice=(
                    "Why VxRail suits this. What limits virtual desktops "
                    "is memory and graphics, not the raw number of "
                    "processor cores. So the design uses VP-760 nodes with "
                    "2 TB of memory each, and graphics cards divided up "
                    "and shared among many desktops. The storage is the "
                    "newer design, ESA, on fast solid-state drives. It "
                    "copes with the storms because every drive does every "
                    "job and writes are recorded efficiently. The storage "
                    "software copies data between nodes, and the network "
                    "of 100 gigabits a second with RoCE moves those copies "
                    "fast enough that they do not slow the desktops down. "
                    "The number of desktops in an organisation only ever "
                    "goes up, and here the cluster grows one node at a "
                    "time. Add users, add a node, and its processors, "
                    "memory, graphics cards and drives all join the "
                    "running cluster."
                ),
                expert=(
                    "Why VxRail fits: VDI is gated by memory and graphics, "
                    "so VP-760 nodes with 2 TB and vGPU-partitioned "
                    "data-center GPUs. All-NVMe ESA absorbs boot and login "
                    "storms; the 100 GbE RoCE fabric keeps vSAN mirroring "
                    "off the latency path. The cluster scales one node at "
                    "a time, with CPU, memory, GPU and NVMe joining live."
                ),
            ),
            L(
                standard=(
                    "Day to day: VxRail Manager keeps the whole stack — firmware, "
                    "ESXi, vSAN — on a Dell-validated bundle and upgrades it "
                    "node-by-node with desktops migrating out of the way, so "
                    "patching never means a maintenance window for users. "
                    "Identical guest images compress and deduplicate well — on "
                    "ESA, global deduplication arrives with vSAN 9 (generally "
                    "available in VCF 9.1) — so effective capacity can run well "
                    "above the raw drive count, and "
                    "Dell AIOps (formerly CloudIQ) forecasts when the next node is needed before users "
                    "feel it."
                ),
                novice=(
                    "From day to day, VxRail Manager keeps every layer of "
                    "software, the hardware firmware, ESXi and vSAN, on a "
                    "package that Dell has tested as a set. It updates one "
                    "node at a time, and moves the desktops off each node "
                    "first while they are still running. So updates never "
                    "mean telling users the system is unavailable. The "
                    "desktops are all built from the same starting image, "
                    "so much of what they store is identical, and "
                    "identical data can be stored once and squeezed "
                    "smaller. On ESA, the feature that removes duplicates "
                    "across the whole cluster arrives with vSAN 9, which "
                    "is generally available in VCF 9.1. As a result the "
                    "cluster can hold a good deal more than the size of "
                    "its drives suggests. Dell AIOps, the online service "
                    "that used to be called CloudIQ, predicts when another "
                    "node will be needed before users notice any slowdown."
                ),
                expert=(
                    "Day to day: VxRail Manager keeps firmware, ESXi and "
                    "vSAN on a validated bundle, upgraded node by node "
                    "with desktops migrating away, so no user maintenance "
                    "window. Identical guest images compress and "
                    "deduplicate well (ESA global deduplication arrives "
                    "with vSAN 9, generally available in VCF 9.1), and "
                    "Dell AIOps (formerly CloudIQ) forecasts the next "
                    "node."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-vp760", qty=4,
                rationale=(
                    "The 2U performance platform is the only one with room "
                    "for GPUs and 2 TB of memory — the two things VDI needs."
                ),
            ),
            UseCaseItem(
                category_id="processor", option_id="cpu-xeon-5g", qty=4,
                rationale=(
                    "5th-gen Xeon's extra cache and clocks help desktop "
                    "responsiveness; VDI is not core-bound, so no need for EPYC."
                ),
            ),
            UseCaseItem(
                category_id="memory", option_id="mem-2048", qty=4,
                rationale="Desktops are memory-hungry; 2 TB/node keeps density high.",
            ),
            UseCaseItem(
                category_id="gpu", option_id="gpu-vdi", qty=4,
                rationale="Shared vGPU gives every desktop hardware graphics.",
            ),
            UseCaseItem(
                category_id="storage-arch", option_id="arch-esa", qty=1,
                rationale="All-NVMe single tier absorbs login/boot storms.",
            ),
            UseCaseItem(
                category_id="drives", option_id="drive-7_68", qty=24,
                rationale=(
                    "Six 7.68 TB drives per node; identical desktop images "
                    "reduce well, so effective capacity runs higher (illustrative)."
                ),
            ),
            UseCaseItem(
                category_id="network", option_id="nic-100gbe", qty=4,
                rationale="100 GbE RoCE keeps vSAN mirroring off the latency path.",
            ),
            UseCaseItem(
                category_id="vxrail-software", option_id="sw-manager", qty=1,
                rationale="One-click lifecycle so patching never disrupts users.",
            ),
        ],
        outcomes=[
            Stat(label="Nodes", value="4× VP-760 (grows a node at a time)"),
            Stat(label="Memory", value="8 TB total (2 TB/node)"),
            Stat(label="Graphics", value="vGPU — hardware-accelerated desktops"),
            Stat(label="Storage fabric", value="100 GbE RoCE · vSAN ESA"),
        ],
    ),
    UseCase(
        id="edge-robo",
        title="Edge / remote-office cluster (ROBO)",
        summary=L(
            standard=(
                "A rugged two-node VD-4000 cluster plus a witness at a site with "
                "no IT staff — full VxRail lifecycle automation and cloud "
                "monitoring in a short-depth, harsh-environment box."
            ),
            novice=(
                "A toughened cluster of two VD-4000 nodes, plus a witness "
                "that settles disputes between them, at a site with no IT "
                "staff. It gets all of VxRail's automatic updating and "
                "Dell's online monitoring, in a box that is short from "
                "front to back and built for harsh surroundings."
            ),
            expert=(
                "A rugged two-node VD-4000 cluster plus witness at an "
                "unstaffed site: full lifecycle automation and cloud "
                "monitoring in a short-depth, harsh-environment box."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a retail branch, a factory floor, or a telco "
                    "cabinet needs to run a dozen local VMs — point-of-sale, "
                    "cameras, a line-of-business app — close to where the work "
                    "happens, for latency and for surviving a WAN outage. There "
                    "is no rack room and no on-site IT; whatever is installed must "
                    "run itself and tolerate heat, dust, and vibration."
                ),
                novice=(
                    "The job to be done: a shop, a factory floor or a "
                    "roadside telephone-network cabinet needs to run about "
                    "a dozen virtual machines on the spot. They might run "
                    "the tills, the cameras and a program the business "
                    "depends on. They need to be close to where the work "
                    "happens, so that they respond quickly and keep going "
                    "if the connection to head office fails. There is no "
                    "server room and nobody from IT on site. Whatever is "
                    "installed has to look after itself and put up with "
                    "heat, dust and vibration."
                ),
                expert=(
                    "The workload: a retail branch, factory floor or telco "
                    "cabinet running a dozen local VMs (point-of-sale, "
                    "cameras, a line-of-business app) for latency and "
                    "WAN-outage survival. No rack room, no on-site IT; it "
                    "must run itself through heat, dust and vibration."
                ),
            ),
            L(
                standard=(
                    "Why VxRail fits: the VD-4000 is a ruggedized, short-depth "
                    "node built for exactly these places, and a two-node cluster "
                    "is the smallest VxRail — the two nodes mirror each other's "
                    "data, and a lightweight witness (a VM back at headquarters) "
                    "casts the tie-breaking vote so the survivor knows to keep "
                    "running if the partner or the link drops. The VD-4000 "
                    "chassis can also carry an embedded witness card, for sites "
                    "where even that link cannot be relied on. It is the same VxRail "
                    "software as the big clusters, so the branch is managed like "
                    "everything else."
                ),
                novice=(
                    "Why VxRail suits this. The VD-4000 is a toughened "
                    "node, short from front to back, built for exactly "
                    "these places. Two nodes is the smallest VxRail "
                    "cluster there is. Each node keeps a copy of the "
                    "other's data. A small piece of software called a "
                    "witness, running as a virtual machine back at head "
                    "office, has the deciding vote. If one node fails, or "
                    "the two lose contact, the witness lets the node that "
                    "is still working know that it should carry on. The "
                    "VD-4000's case can also hold a witness on a built-in "
                    "card, for sites where even the connection to head "
                    "office cannot be counted on. The software is the same "
                    "VxRail software the big clusters use, so the branch "
                    "is managed like everything else."
                ),
                expert=(
                    "Why VxRail fits: the VD-4000 is ruggedized and "
                    "short-depth, and two nodes is the smallest VxRail. "
                    "The nodes mirror each other and a lightweight witness "
                    "VM at headquarters breaks ties; the chassis can carry "
                    "an embedded witness card where that link is "
                    "unreliable. Same VxRail software, so the branch is "
                    "managed like everything else."
                ),
            ),
            L(
                standard=(
                    "Day to day: nobody local touches it. VxRail's lifecycle "
                    "management applies validated firmware/ESXi/vSAN bundles "
                    "remotely, node-by-node, with VMs migrating across the pair, "
                    "and Dell AIOps (formerly CloudIQ) watches health and capacity so "
                    "the central team sees a failing drive before the branch "
                    "does and Dell dispatches the part. The only on-site skill "
                    "required is swapping a hot-plug component matched to a "
                    "picture."
                ),
                novice=(
                    "From day to day, nobody on site touches it. VxRail "
                    "installs tested packages of firmware, ESXi and vSAN "
                    "from a distance, one node at a time, and moves the "
                    "virtual machines over to the other node while it does "
                    "so. Dell AIOps, the online service that used to be "
                    "called CloudIQ, watches the system's health and how "
                    "full it is. So the central team knows about a failing "
                    "drive before anyone at the branch does, and Dell "
                    "sends the replacement part. The only skill needed on "
                    "site is swapping a part that can be pulled out while "
                    "the system is running, by matching it to a picture."
                ),
                expert=(
                    "Day to day: nobody local touches it. LCM applies "
                    "validated firmware/ESXi/vSAN bundles remotely, node "
                    "by node, with VMs migrating across the pair; Dell "
                    "AIOps (formerly CloudIQ) surfaces a failing drive to "
                    "the central team and Dell dispatches the part. "
                    "On-site skill: a hot-plug swap matched to a picture."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-vd4000", qty=2,
                rationale=(
                    "Ruggedized short-depth nodes for a site with no proper "
                    "rack or climate control."
                ),
            ),
            UseCaseItem(
                category_id="memory", option_id="mem-256", qty=2,
                rationale="A dozen branch VMs fit comfortably in 256 GB/node.",
            ),
            UseCaseItem(
                category_id="storage-arch", option_id="arch-esa", qty=1,
                rationale="All-NVMe ESA keeps the tiny cluster simple and fast.",
            ),
            UseCaseItem(
                category_id="drives", option_id="drive-3_84", qty=8,
                rationale="Four 3.84 TB drives per node — matched, modest, mirrored.",
            ),
            UseCaseItem(
                category_id="network", option_id="nic-25gbe", qty=2,
                rationale="25 GbE is ample for two nodes; no RoCE fabric needed.",
            ),
            UseCaseItem(
                category_id="fabric", option_id="fab-smartfabric", qty=2,
                rationale="SmartFabric automates the small switch pair; its VLANs are set up once, before first run.",
            ),
            UseCaseItem(
                category_id="topology", option_id="topo-2node", qty=1,
                rationale="Two nodes + a central witness is the minimum resilient cluster.",
            ),
            UseCaseItem(
                category_id="vxrail-software", option_id="sw-lcm", qty=1,
                rationale="Remote, validated, node-by-node upgrades with no site visit.",
            ),
            UseCaseItem(
                category_id="management", option_id="mgmt-cloudiq", qty=1,
                rationale="Cloud health/capacity monitoring for an unstaffed site.",
            ),
        ],
        outcomes=[
            Stat(label="Nodes on site", value="2× VD-4000 + remote witness"),
            Stat(label="Environment", value="Short-depth · ruggedized"),
            Stat(label="On-site IT", value="None required"),
            Stat(label="Upgrades", value="Remote, node-by-node, no downtime"),
        ],
    ),
    UseCase(
        id="vcf-private-cloud",
        title="VMware Cloud Foundation private cloud",
        summary=L(
            standard=(
                "A VP-760 cluster under VMware Cloud Foundation, stretched across "
                "two sites for zero-RPO availability — the full software-defined "
                "data center with VxRail and SDDC Manager coordinating upgrades."
            ),
            novice=(
                "A cluster of VP-760 nodes running VMware Cloud "
                "Foundation, VMware's private cloud software. The cluster "
                "is split between two sites, so that losing a whole site "
                "loses no data. It is the complete data centre run by "
                "software, with VxRail and VMware's SDDC Manager working "
                "together on updates."
            ),
            expert=(
                "A VP-760 cluster under VCF, stretched across two sites "
                "for zero-RPO availability, with VxRail and SDDC Manager "
                "coordinating upgrades."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "The workload: consolidate a mixed estate — business "
                    "applications, databases, and container platforms — onto one "
                    "private cloud with self-service provisioning, "
                    "software-defined networking, and an availability bar high "
                    "enough for tier-1 services. Losing a whole data-center room "
                    "must not lose data or take applications down."
                ),
                novice=(
                    "The job to be done: bring a mixture of business "
                    "programs, databases and container platforms together "
                    "onto one private cloud. A private cloud is a set of "
                    "computers an organisation owns and offers to its own "
                    "teams the way a public cloud company would. Teams "
                    "should be able to get the resources they need for "
                    "themselves. The networking should be set up in "
                    "software. And the system has to be reliable enough "
                    "for the organisation's most important services. "
                    "Losing an entire data centre room must not lose any "
                    "data or stop any program."
                ),
                expert=(
                    "The workload: consolidate business applications, "
                    "databases and container platforms onto one private "
                    "cloud with self-service provisioning, "
                    "software-defined networking and tier-1 availability. "
                    "Losing a whole room must lose no data and no "
                    "applications."
                ),
            ),
            L(
                standard=(
                    "Why VxRail fits: VMware Cloud Foundation (VCF) turns the "
                    "cluster into a full software-defined data center — automated "
                    "networking, and fleet lifecycle through SDDC Manager — and "
                    "Dell describes VxRail as the first HCI system fully integrated with it, so "
                    "VxRail Manager and SDDC Manager coordinate rather than fight "
                    "over upgrades. A stretched cluster puts half the nodes in "
                    "each of two sites with synchronous vSAN mirroring and a "
                    "third-site witness, so an entire room can fail and VMs "
                    "restart across the link with zero RPO (no committed data "
                    "lost). All-NVMe ESA with 4 TB per node and 100 GbE RoCE "
                    "gives the performance headroom a tier-1 cloud demands."
                ),
                novice=(
                    "Why VxRail suits this. VMware Cloud Foundation, or "
                    "VCF, turns the cluster into a complete data centre "
                    "run by software. It automates the networking, and its "
                    "SDDC Manager tool keeps many clusters up to date. "
                    "Dell describes VxRail as the first system of its kind "
                    "to be fully joined up with it, so VxRail Manager and "
                    "SDDC Manager work together on updates and do not get "
                    "in each other's way. The cluster is stretched: half "
                    "the nodes are at each of two sites, every write is "
                    "copied to the other site before it counts as done, "
                    "and a witness at a third site has the deciding vote. "
                    "An entire room can fail, and its virtual machines "
                    "start again at the other site with nothing already "
                    "saved being lost. The nodes use the newer storage "
                    "design on fast solid-state drives, with 4 TB of "
                    "memory each and a network of 100 gigabits a second "
                    "with RoCE. That gives the spare performance a cloud "
                    "for the most important services needs."
                ),
                expert=(
                    "Why VxRail fits: VCF makes the cluster a full SDDC "
                    "with automated networking and fleet lifecycle through "
                    "SDDC Manager, and Dell describes VxRail as the first "
                    "HCI system fully integrated with it. A stretched "
                    "cluster with synchronous vSAN mirroring and a "
                    "third-site witness survives a room failure at zero "
                    "RPO. All-NVMe ESA, 4 TB per node and 100 GbE RoCE "
                    "supply tier-1 headroom."
                ),
            ),
            L(
                standard=(
                    "Day to day: application teams self-serve capacity through "
                    "VCF while the platform team lets VxRail keep the full stack "
                    "on validated states, upgraded without downtime because the "
                    "stretched cluster always has a live copy elsewhere. Growth "
                    "is per node and per site, and the same model extends to new "
                    "clusters under one SDDC Manager."
                ),
                novice=(
                    "From day to day, the teams that write and run "
                    "programs get the computing resources they need for "
                    "themselves through VCF. The team that runs the "
                    "platform lets VxRail keep every layer of software on "
                    "tested versions. Updates happen without switching "
                    "anything off, because a stretched cluster always has "
                    "a working copy at the other site. The cluster grows "
                    "by adding a node at a time at each site. New clusters "
                    "can be added in the same way, all under one SDDC "
                    "Manager."
                ),
                expert=(
                    "Day to day: application teams self-serve through VCF "
                    "while VxRail keeps the stack on validated states, "
                    "upgraded without downtime because the stretched "
                    "cluster always has a live copy elsewhere. Growth is "
                    "per node and per site, extending to new clusters "
                    "under one SDDC Manager."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="plat-vp760", qty=4,
                rationale="Performance 2U nodes for a tier-1 private cloud.",
            ),
            UseCaseItem(
                category_id="processor", option_id="cpu-xeon-5g", qty=4,
                rationale=(
                    "The VP-760 is an Intel platform, and only the Intel "
                    "nodes reach 4 TB — the AMD VP-7625 tops out at 3 TB."
                ),
            ),
            UseCaseItem(
                category_id="memory", option_id="mem-4096", qty=4,
                rationale="Very large memory for the densest, largest mixed workloads.",
            ),
            UseCaseItem(
                category_id="storage-arch", option_id="arch-esa", qty=1,
                rationale="ESA gives RAID-6 efficiency at RAID-1 performance for tier-1.",
            ),
            UseCaseItem(
                category_id="drives", option_id="drive-7_68", qty=32,
                rationale="Eight 7.68 TB drives per node for a large shared datastore.",
            ),
            UseCaseItem(
                category_id="network", option_id="nic-100gbe", qty=4,
                rationale="100 GbE RoCE, and the bandwidth a stretched cluster's mirroring needs.",
            ),
            UseCaseItem(
                category_id="topology", option_id="topo-stretched", qty=1,
                rationale="Split across two sites + witness for zero-RPO site failure.",
            ),
            UseCaseItem(
                category_id="vmware-software", option_id="vmw-vcf", qty=1,
                rationale="VCF is the private-cloud platform; VxRail integrates with SDDC Manager.",
            ),
            UseCaseItem(
                category_id="vxrail-software", option_id="sw-manager", qty=1,
                rationale="Coordinated full-stack lifecycle alongside SDDC Manager.",
            ),
        ],
        outcomes=[
            Stat(label="Platform", value="4× VP-760 · VMware Cloud Foundation"),
            Stat(label="Availability", value="Stretched cluster · zero RPO"),
            Stat(label="Memory", value="16 TB total (4 TB/node)"),
            Stat(label="Lifecycle", value="VxRail + SDDC Manager coordinated"),
        ],
    ),
]
