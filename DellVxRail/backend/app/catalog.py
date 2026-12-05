"""The components-and-options menu for a VxRail cluster.

Like the cluster anatomy, the catalog is data, not code. ``region_ids`` tie
each category to the floorplan regions it slots into (all four nodes, since
a VxRail cluster is built from identical nodes), so the UI can light up
"where it lives". ``details`` are written for a technically skilled reader
new to HCI — Dell and VMware jargon is spelled out on first use. Figures
follow Dell's VxRail spec sheet; treat them as product-literature numbers,
not benchmarks.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

# Every per-node category lights all four nodes on the floorplan.
_COMPUTE = ["compute-n1", "compute-n2", "compute-n3", "compute-n4"]
_MEMORY = ["memory-n1", "memory-n2", "memory-n3", "memory-n4"]
_STORAGE = ["storage-n1", "storage-n2", "storage-n3", "storage-n4"]
_BOOT = ["boot-n1", "boot-n2", "boot-n3", "boot-n4"]
_NETWORK = ["network-n1", "network-n2", "network-n3", "network-n4"]
_MGMT = ["mgmt-n1", "mgmt-n2", "mgmt-n3", "mgmt-n4"]
_POWER = ["power-n1", "power-n2", "power-n3", "power-n4"]
_FABRIC = ["tor-a", "tor-b"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Node platform",
        blurb=L(
            standard=(
                "Every VxRail cluster is built from one node type, repeated. The "
                "platform sets the chassis, the processor family, and how much "
                "compute, memory, storage, and GPU each node can hold. Names "
                "encode role: VE = compute-dense 1U, VP = performance 2U, VS = "
                "storage-dense, VD = ruggedized/edge. All run the same VxRail HCI "
                "System Software. These are the 16th-generation PowerEdge "
                "platforms; Dell's 2025 spec sheet also lists the newer ESA-only "
                "VE-670 and VP-770 on Intel Xeon 6."
            ),
            novice=(
                "A VxRail cluster is made of one kind of server, repeated. "
                "Each server is called a node. The model of node you "
                "choose fixes the size of the case, the make of processor, "
                "and how much computing power, memory, storage and how "
                "many graphics cards each node can hold. The letters in a "
                "model's name say what it is for. VE is a slim node, one "
                "rack unit tall, that packs in computing power. VP is a "
                "taller node, two rack units, built for performance. VS is "
                "built to hold a lot of storage. VD is toughened for use "
                "outside a data centre. All of them run the same VxRail "
                "software. These models are built on the 16th generation "
                "of Dell's PowerEdge servers. Dell's 2025 specification "
                "sheet also lists two newer models, the VE-670 and VP-770, "
                "which use Intel Xeon 6 processors and support only the "
                "newer storage design, ESA."
            ),
            expert=(
                "One node type, repeated. The platform fixes chassis, CPU "
                "family and per-node compute, memory, storage and GPU. VE "
                "is compute-dense 1U, VP performance 2U, VS storage-dense, "
                "VD ruggedized edge; all run the same VxRail HCI System "
                "Software. These are 16G PowerEdge platforms; the 2025 "
                "spec sheet adds the ESA-only VE-670 and VP-770 on Xeon 6."
            ),
        ),
        limits="Keep nodes in a cluster matched; figures per Dell's VxRail spec sheet (H16763)",
        region_ids=_COMPUTE,
        options=[
            CatalogOption(
                id="plat-ve660",
                name="VxRail VE-660",
                summary="Compact 1U Intel node — the mainstream general-purpose building block.",
                details=L(
                    standard=(
                        "A 1U node on the PowerEdge R660 chassis with single or "
                        "dual Intel Xeon Scalable processors. The volume choice "
                        "for consolidating virtual machines where rack density "
                        "and core count matter more than bulk capacity. Ten 2.5-inch "
                        "bays, and room for up to three single-wide GPUs (NVIDIA "
                        "L4). Its 1U height limits drive slots and add-in cards, which "
                        "is the trade for fitting twice as many nodes per rack "
                        "unit as a 2U platform."
                    ),
                    novice=(
                        "A slim node, one rack unit tall, built on Dell's "
                        "PowerEdge R660 server, with one or two Intel Xeon "
                        "Scalable processors. It is the usual choice for "
                        "moving many virtual machines onto fewer servers, "
                        "when what matters is fitting a lot of processor "
                        "cores into the rack and not storing huge amounts "
                        "of data. It has ten bays for 2.5-inch drives. It "
                        "has room for up to three small graphics cards of "
                        "the NVIDIA L4 type. Being so slim limits how many "
                        "drives and add-in cards it can take. In return, "
                        "twice as many of these nodes fit in the same rack "
                        "space as a node two units tall."
                    ),
                    expert=(
                        "1U on the R660 chassis, single or dual Xeon "
                        "Scalable. The volume choice for VM consolidation "
                        "where density and cores beat bulk capacity. Ten "
                        "2.5-inch bays, up to three single-wide GPUs "
                        "(NVIDIA L4). 1U limits drive slots and cards, the "
                        "trade for twice the nodes per rack unit."
                    ),
                ),
            ),
            CatalogOption(
                id="plat-vp760",
                name="VxRail VP-760",
                summary="Performance 2U Intel node with room for two double-wide or up to six small GPUs.",
                details=L(
                    standard=(
                        "A 2U node on the R760 chassis (the same server the R760 "
                        "twin models) with dual Intel Xeon Scalable CPUs, the most "
                        "memory and NVMe per node (up to 8 TB and 24 drive bays on "
                        "the spec sheet), and space for two double-wide GPUs such "
                        "as the NVIDIA H100 NVL or L40S, four L4s, or six A2s. "
                        "The platform for demanding workloads: virtual desktops "
                        "(VDI), AI/ML inference, and databases that want both "
                        "cores and capacity in one node."
                    ),
                    novice=(
                        "A node two rack units tall, built on Dell's R760 "
                        "server, the same server the R760 twin in this "
                        "repo models. It has two Intel Xeon Scalable "
                        "processors. Of all the models it holds the most "
                        "memory and the most fast storage in one node: up "
                        "to 8 TB of memory and 24 drive bays, according to "
                        "the specification sheet. It also has room for "
                        "graphics cards: two large ones such as the NVIDIA "
                        "H100 NVL or L40S, or four L4 cards, or six A2 "
                        "cards. It is the model for demanding work. "
                        "Examples are virtual desktops, where each "
                        "person's desktop computer runs in the data "
                        "centre, running trained artificial intelligence "
                        "models, and databases that need both many cores "
                        "and a lot of storage in one node."
                    ),
                    expert=(
                        "2U on the R760 chassis (see the R760 twin), dual "
                        "Xeon Scalable, the most memory and NVMe per node "
                        "(up to 8 TB and 24 bays on the spec sheet), and "
                        "two double-wide GPUs such as H100 NVL or L40S, "
                        "four L4s or six A2s. For VDI, AI/ML inference and "
                        "databases wanting cores and capacity together."
                    ),
                ),
            ),
            CatalogOption(
                id="plat-vs760",
                name="VxRail VS-760",
                summary="Storage-dense 2U hybrid node for capacity-led clusters.",
                details=L(
                    standard=(
                        "A 2U node with twelve 3.5-inch bays for spinning disks "
                        "behind a flash cache — up to 144 TB of SAS hard drives "
                        "per node. It is a hybrid vSAN OSA platform only; it does "
                        "not run the all-NVMe ESA. Built "
                        "for clusters where the sizing constraint is terabytes "
                        "rather than cores or GPUs — file services, backup "
                        "targets, and content repositories. Fewer, larger clusters "
                        "of these hold a lot of vSAN capacity behind modest "
                        "compute."
                    ),
                    novice=(
                        "A node two rack units tall with twelve bays for "
                        "large 3.5-inch hard drives, the kind with "
                        "spinning disks. It can hold up to 144 TB of them. "
                        "Fast solid-state storage sits in front of the "
                        "hard drives as a temporary holding area to speed "
                        "things up. This model works only with the older "
                        "storage design, OSA, in its mixed form. It cannot "
                        "run the newer design, ESA, which needs all "
                        "solid-state drives. It is built for clusters "
                        "where the thing you are short of is storage "
                        "space, not processor cores or graphics cards. "
                        "Examples are shared file storage, places to send "
                        "backups, and stores of documents and media. A few "
                        "large clusters of these hold a lot of storage "
                        "with a modest amount of computing power."
                    ),
                    expert=(
                        "2U with twelve 3.5-inch bays of spinning disk "
                        "behind a flash cache, up to 144 TB of SAS HDD per "
                        "node. Hybrid vSAN OSA only; no ESA. For "
                        "capacity-bound clusters: file services, backup "
                        "targets, content repositories."
                    ),
                ),
            ),
            CatalogOption(
                id="plat-vd4000",
                name="VxRail VD-4000",
                summary="Ruggedized short-depth node for the edge and harsh sites.",
                details=L(
                    standard=(
                        "A compact, short-depth, ruggedized node (available in "
                        "rackable and stackable chassis holding 1U or 2U sleds) "
                        "built for edge locations — "
                        "factory floors, vehicles, telco cabinets — where depth, "
                        "temperature, shock, and dust rule out a normal rack "
                        "server. The chassis can carry its own embedded vSAN "
                        "witness card, so a two-node cluster needs no witness "
                        "elsewhere. Small VD clusters put full VxRail lifecycle automation where no "
                        "IT staff sit."
                    ),
                    novice=(
                        "A small, toughened node that is much shorter from "
                        "front to back than a normal server. It comes in "
                        "cases that can be mounted in a rack or stacked, "
                        "holding units one or two rack units tall. It is "
                        "built for places outside a data centre, such as "
                        "factory floors, vehicles and roadside "
                        "telephone-network cabinets. In those places the "
                        "lack of depth, the temperature, the knocks and "
                        "the dust rule out a normal server. A cluster of "
                        "only two nodes needs a third party, called a "
                        "witness, to settle which node carries on if they "
                        "lose contact. This case can hold its own witness "
                        "on a built-in card, so none is needed anywhere "
                        "else. A small cluster of these brings VxRail's "
                        "automatic updating to sites where no IT staff "
                        "work."
                    ),
                    expert=(
                        "Compact, short-depth, ruggedized, in rackable or "
                        "stackable chassis holding 1U or 2U sleds, for "
                        "factory floors, vehicles and telco cabinets. The "
                        "chassis can carry an embedded vSAN witness card, "
                        "so a two-node cluster needs no external witness. "
                        "Full VxRail lifecycle automation where no IT "
                        "staff sit."
                    ),
                ),
            ),
            CatalogOption(
                id="plat-vp7625",
                name="VxRail VP-7625 (AMD)",
                summary="AMD EPYC 2U performance node — highest core counts per socket.",
                details=(
                    "A 2U node built on AMD EPYC processors, offering very "
                    "high core counts and memory bandwidth per socket with up "
                    "to hundreds of terabytes of NVMe per node. Chosen where "
                    "per-node consolidation ratio (VMs per node) or "
                    "memory-bandwidth-bound analytics favor EPYC over Xeon."
                ),
            ),
            CatalogOption(
                id="plat-ve6615",
                name="VxRail VE-6615 (AMD)",
                summary="Compact 1U AMD EPYC node for dense general-purpose clusters.",
                details=(
                    "The 1U AMD counterpart to the VE-660: single-socket EPYC "
                    "with high core density in minimal rack space. A "
                    "cost-per-core play for large fleets of general-purpose "
                    "VMs where the workload scales with cores rather than "
                    "GPUs or capacity."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            standard=(
                "Each node runs its virtual machines and the vSAN storage stack "
                "on the same CPUs. Because storage steals cores, VxRail sets a "
                "minimum core count per node — vSAN ESA in particular is designed "
                "to spread work across many cores."
            ),
            novice=(
                "Each node uses the same processors for two jobs: running "
                "its virtual machines and running vSAN, the software that "
                "manages the shared storage. Because the storage software "
                "takes some of the processor's cores for itself, VxRail "
                "sets a minimum number of cores for each node. The newer "
                "storage design, ESA, in particular is built to spread its "
                "work over many cores."
            ),
            expert=(
                "VMs and vSAN share the same CPUs. Storage takes cores, so "
                "VxRail sets a per-node minimum; ESA especially spreads "
                "across many cores."
            ),
        ),
        limits="Minimum 16 cores + 128 GB memory per node for vSAN ESA",
        region_ids=_COMPUTE,
        options=[
            CatalogOption(
                id="cpu-xeon-4g",
                name="Intel Xeon Scalable (4th Gen)",
                summary="Sapphire Rapids — broad core range with built-in accelerators.",
                details=(
                    "The 4th-generation Intel Xeon Scalable family used across "
                    "the 16G VxRail Intel platforms, up to the mid-60s in core "
                    "count per socket. On-die accelerators and AVX-512 help "
                    "both mixed VM workloads and the data-reduction math vSAN "
                    "runs inline."
                ),
            ),
            CatalogOption(
                id="cpu-xeon-5g",
                name="Intel Xeon Scalable (5th Gen)",
                summary="Emerald Rapids — more cache and clocks on the same platform.",
                details=(
                    "A drop-in generational step with more L3 cache and higher "
                    "clocks, lifting per-core throughput for latency-sensitive "
                    "databases and denser VM consolidation without changing "
                    "the node platform."
                ),
            ),
            CatalogOption(
                id="cpu-epyc-4g",
                name="AMD EPYC (4th Gen)",
                summary="Genoa — up to 96 cores and eight memory channels per socket.",
                details=(
                    "The AMD option on VP-7625 / VE-6615 nodes: very high core "
                    "counts and memory bandwidth from a single socket, which "
                    "can raise VMs-per-node and suit bandwidth-bound analytics. "
                    "A single EPYC socket often replaces a dual-Xeon node for "
                    "core-scaled workloads, saving licensing that is counted "
                    "per core."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            standard=(
                "DDR5 DIMMs per node. In HCI, memory runs the guest VMs and backs "
                "the vSAN data path, so VxRail nodes carry more memory than a "
                "compute-only server of the same class."
            ),
            novice=(
                "The memory in each node, of a type called DDR5. In a "
                "system where the same servers do both computing and "
                "storage, memory has two jobs. It runs the virtual "
                "machines and it supports the storage software. So a "
                "VxRail node carries more memory than a server of the same "
                "kind that only does computing."
            ),
            expert=(
                "DDR5 per node. It runs guest VMs and backs the vSAN data "
                "path, so nodes carry more than a compute-only server of "
                "the same class."
            ),
        ),
        limits="Up to 8 TB per node on VE-660 / VP-760, 4 TB on VS-760, 3 TB on the AMD nodes",
        region_ids=_MEMORY,
        options=[
            CatalogOption(
                id="mem-256",
                name="256 GB per node",
                summary="Entry point for edge and light general-purpose clusters.",
                details=(
                    "Enough for a modest VM count per node plus the vSAN "
                    "overhead. Common on VD edge clusters and small VE "
                    "clusters where the workload is bounded and predictable. "
                    "All nodes in a cluster should be memory-matched so vSphere "
                    "HA can restart any node's VMs anywhere."
                ),
            ),
            CatalogOption(
                id="mem-1024",
                name="1 TB per node",
                summary="The mainstream consolidation sweet spot.",
                details=(
                    "A terabyte per node comfortably runs dozens of "
                    "general-purpose VMs with headroom for vSAN and for a "
                    "failed node's VMs to restart on survivors. The usual "
                    "default for VE-660 / VP-760 consolidation clusters."
                ),
            ),
            CatalogOption(
                id="mem-2048",
                name="2 TB per node",
                summary="For memory-hungry workloads — VDI, in-memory databases.",
                details=(
                    "Virtual desktops and in-memory databases are gated by "
                    "RAM long before cores. Two terabytes per node keeps the "
                    "cluster VM-dense without memory becoming the bottleneck; "
                    "typically paired with the VP performance platform."
                ),
            ),
            CatalogOption(
                id="mem-4096",
                name="4 TB per node",
                summary="Very large memory for the largest VMs and densest hosts.",
                details=(
                    "For monster VMs or the highest consolidation ratios. It "
                    "is not the ceiling — Dell's spec sheet lists up to 8 TB "
                    "on the VE-660 and VP-760 — but it is beyond the AMD "
                    "nodes, which top out at 3 TB. Populating every "
                    "channel also maximizes memory bandwidth, which vSAN ESA "
                    "and analytics both reward."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage-arch",
        name="vSAN storage architecture",
        blurb=L(
            standard=(
                "vSAN is "
                + term(
                    "vSAN",
                    "VMware's software that pools every node's local "
                    "drives into one shared datastore",
                )
                + " — it is what makes the cluster hyperconverged. The "
                "architecture you pick decides how those drives are "
                "organized."
            ),
            novice=(
                "vSAN is software from VMware. It takes the drives inside "
                "every node and presents them together as one shared store "
                "for the whole cluster. This is what makes the cluster "
                "hyperconverged, a word that means "
                + term(
                    "hyperconverged",
                    "the computing and the storage live in the same boxes",
                )
                + ". There are two designs for how the drives are organised, "
                "and you choose one."
            ),
            expert=(
                "vSAN pools every node's local drives into one shared "
                "datastore, which is what makes the cluster "
                "hyperconverged. The architecture decides how the drives "
                "are organized."
            ),
        ),
        limits="ESA is all-NVMe single-tier; OSA supports hybrid/legacy layouts",
        region_ids=_STORAGE,
        options=[
            CatalogOption(
                id="arch-esa",
                name="vSAN ESA (Express Storage Architecture)",
                summary="Single tier of all-NVMe drives — every drive is both cache and capacity.",
                details=L(
                    standard=(
                        "The current architecture: one pool of NVMe TLC drives per "
                        "node with no separate cache tier. Every drive serves "
                        "cache and capacity, writes are logged and mirrored across "
                        "nodes, and ESA delivers RAID-6 space efficiency at RAID-1 "
                        "performance — you stop trading resilience against "
                        "capacity. It needs NVMe drives, at least 16 cores and "
                        "128 GB per node, and at least 10 GbE — Dell recommends "
                        "100 GbE, and RoCE is an optional extra. It is the default "
                        "on new all-NVMe VxRail clusters."
                    ),
                    novice=(
                        "The current design, called the Express Storage "
                        "Architecture. Each node has a single pool of fast "
                        "NVMe drives. No drives are set aside as a "
                        "temporary holding area, and every drive does "
                        "every job. Each write is recorded in a log and "
                        "copied to other nodes. Normally there is a trade "
                        "to make when protecting data. Keeping full copies "
                        "is fast but uses a lot of space. A more "
                        "economical scheme called RAID-6 uses much less "
                        "space but is slower. ESA gives the space saving "
                        "of the economical scheme at the speed of full "
                        "copies, so you no longer have to choose. It has "
                        "requirements: NVMe drives, at least 16 cores and "
                        "128 GB of memory in each node, and a network of "
                        "at least 10 gigabits a second. Dell recommends "
                        "100, and the faster RoCE method is an optional "
                        "extra. New VxRail clusters with all NVMe drives "
                        "use this design by default."
                    ),
                    expert=(
                        "The current architecture: one NVMe TLC pool per "
                        "node, no cache tier, writes logged and mirrored "
                        "across nodes, RAID-6 space efficiency at RAID-1 "
                        "performance. Requires NVMe, 16 cores and 128 GB "
                        "per node, and at least 10 GbE (Dell recommends "
                        "100 GbE; RoCE optional). Default on new all-NVMe "
                        "clusters."
                    ),
                ),
            ),
            CatalogOption(
                id="arch-osa",
                name="vSAN OSA (Original Storage Architecture)",
                summary="Classic disk groups: a dedicated cache tier in front of capacity.",
                details=L(
                    standard=(
                        "The older model, still supported: drives are organized "
                        "into disk groups, each a fast cache device fronting "
                        "several capacity devices, and it can be all-flash or "
                        "hybrid (flash cache over spinning capacity). Chosen for "
                        "capacity-led builds, existing OSA estates, or where "
                        "spinning disks are still required for cost."
                    ),
                    novice=(
                        "The older design, called the Original Storage "
                        "Architecture, which is still supported. Here the "
                        "drives are arranged in groups. Each group has one "
                        "fast drive that acts as a temporary holding area, "
                        "in front of several drives that provide the "
                        "space. The drives that provide the space can be "
                        "solid-state, or they can be hard drives with "
                        "spinning disks, which cost less. This design is "
                        "chosen when the main need is a lot of space, when "
                        "an organisation already runs clusters built this "
                        "way, or when hard drives are still needed to keep "
                        "the cost down."
                    ),
                    expert=(
                        "The older model, still supported: disk groups of "
                        "one cache device fronting several capacity "
                        "devices, all-flash or hybrid. For capacity-led "
                        "builds, existing OSA estates, or where spinning "
                        "disk is needed for cost."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Capacity drives",
        blurb=L(
            standard=(
                "The NVMe drives in each node's front bay. Their total across all "
                "nodes, minus the resilience overhead vSAN reserves, is the "
                "cluster's usable datastore. Drives are added per node so nodes "
                "stay matched."
            ),
            novice=(
                "The fast solid-state drives at the front of each node. "
                "Add up the space on all of them across every node, take "
                "away the part the storage software holds back to protect "
                "against failures, and what is left is the space the "
                "cluster can actually use. Drives are added to every node "
                "alike, so that the nodes stay the same as each other."
            ),
            expert=(
                "The NVMe drives in each node's front bay. Their cluster "
                "total minus vSAN's resilience overhead is the usable "
                "datastore. Added per node so nodes stay matched."
            ),
        ),
        limits="All-NVMe TLC for ESA; keep drive counts matched across nodes",
        region_ids=_STORAGE,
        options=[
            CatalogOption(
                id="drive-3_84",
                name="3.84 TB NVMe TLC",
                summary="Balanced capacity point for general-purpose clusters.",
                details=(
                    "Triple-level-cell (TLC) NAND — the mainstream enterprise "
                    "flash grade. A good default: enough capacity per drive to "
                    "grow into, small enough that more drives per node means "
                    "more parallelism for vSAN. Populate the same count in "
                    "every node."
                ),
            ),
            CatalogOption(
                id="drive-7_68",
                name="7.68 TB NVMe TLC",
                summary="Capacity-per-slot sweet spot for consolidation.",
                details=(
                    "Doubles capacity per drive; a handful per node across "
                    "four nodes builds a datastore in the hundreds of "
                    "terabytes. The common pick when consolidating storage "
                    "for many VMs onto one cluster."
                ),
            ),
            CatalogOption(
                id="drive-15_36",
                name="15.36 TB NVMe TLC",
                summary="Maximum NVMe density per slot.",
                details=(
                    "The densest option: twenty-four of these is the VP-760's "
                    "368.64 TB spec-sheet ceiling for ESA. (The storage-dense "
                    "VS-760 is a hard-drive platform and does not take them.) Fewer, larger drives "
                    "mean less parallelism per node, so these suit "
                    "capacity-heavy, throughput-moderate workloads like file "
                    "shares and backup landing zones."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot",
        name="Boot device (BOSS-N1)",
        blurb=L(
            standard=(
                "Where each node's ESXi hypervisor lives — deliberately separate "
                "from the vSAN data drives, so the OS and the data never compete "
                "and a boot failure never risks cluster data."
            ),
            novice=(
                "Where each node keeps ESXi, the base software that lets "
                "it run virtual machines. It is deliberately kept apart "
                "from the drives that hold the cluster's data. That way "
                "the two never compete for the same drive, and a fault in "
                "the start-up device cannot put the cluster's data at "
                "risk."
            ),
            expert=(
                "Where ESXi lives, deliberately off the vSAN data drives, "
                "so OS and data never compete and a boot failure never "
                "risks cluster data."
            ),
        ),
        limits="One BOSS-N1 per node; mirrored M.2 pair",
        region_ids=_BOOT,
        options=[
            CatalogOption(
                id="boot-bossn1",
                name="BOSS-N1 mirrored M.2",
                summary="A hardware-mirrored pair of M.2 NVMe SSDs dedicated to ESXi.",
                details=L(
                    standard=(
                        "BOSS (Boot Optimized Storage Solution) is a small "
                        "RAID-1 pair of M.2 SSDs on its own controller, used only "
                        "for the hypervisor and VxRail image. It is the device "
                        "ESXi boots from during first run. Because it is mirrored "
                        "and isolated from the NVMe capacity drives, a boot SSD "
                        "can fail and be replaced with the node — and the cluster "
                        "— fully online."
                    ),
                    novice=(
                        "BOSS stands for Boot Optimized Storage Solution. "
                        "It is a pair of small solid-state drives with "
                        "their own controller. The two drives hold "
                        "identical copies of everything, an arrangement "
                        "known as RAID-1. They are used only for ESXi and "
                        "the VxRail software image, and this is the device "
                        "the node starts from during the cluster's first "
                        "set-up. Because the two drives are copies of each "
                        "other, and are separate from the data drives, one "
                        "of them can fail and be replaced while the node, "
                        "and the whole cluster, carry on working."
                    ),
                    expert=(
                        "BOSS is a RAID-1 M.2 pair on its own controller, "
                        "holding only the hypervisor and VxRail image; "
                        "ESXi boots from it during first run. Mirrored and "
                        "isolated from the capacity drives, so a boot SSD "
                        "can fail and be replaced with node and cluster "
                        "online."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Node networking (NIC)",
        blurb=L(
            standard=(
                "Each node's NIC carries three networks over the same ports: VM "
                "traffic, vMotion (live migration), and the vSAN storage traffic "
                "that mirrors writes between nodes. On ESA this network is on the "
                "critical path for storage latency."
            ),
            novice=(
                "Each node's network card carries three separate kinds of "
                "traffic through the same sockets. One is the traffic of "
                "the virtual machines. One is vMotion, which moves a "
                "running virtual machine from one node to another. One is "
                "the storage traffic that copies every write to other "
                "nodes. With the newer storage design, ESA, how fast this "
                "network is directly affects how fast the storage "
                "responds."
            ),
            expert=(
                "Three networks on the same ports: VM traffic, vMotion and "
                "vSAN replication. On ESA the network is on the storage "
                "latency critical path."
            ),
        ),
        limits="Ports per node must match the top-of-rack fabric speed",
        region_ids=_NETWORK,
        options=[
            CatalogOption(
                id="nic-25gbe",
                name="25 GbE (OCP / NDC)",
                summary="The mainstream cluster interconnect for general-purpose builds.",
                details=(
                    "Dual or quad 25 GbE ports per node on an OCP 3.0 or "
                    "PowerEdge NDC (Network Daughter Card) form factor — the "
                    "same cabling plant as 10 GbE with far more bandwidth. "
                    "Ample for VE/VS consolidation clusters; each node "
                    "connects to both top-of-rack switches for redundancy."
                ),
            ),
            CatalogOption(
                id="nic-100gbe",
                name="100 GbE with RoCE",
                summary="Low-latency storage fabric for vSAN ESA performance clusters.",
                details=L(
                    standard=(
                        "100 GbE ports supporting RoCE (RDMA over "
                        "Converged Ethernet), which "
                        + "lets one node write into another node's "
                            "memory with minimal CPU involvement"
                        + ". vSAN does not require it: RDMA is switched on "
                        "after the first build, and only where NICs and "
                        "switches form a lossless network. The right "
                        "choice for VP performance clusters, VDI, and "
                        "databases, and it needs a switch pair configured "
                        "to match."
                    ),
                    novice=(
                        "Network sockets that run at 100 gigabits a second "
                        "and support RoCE. RoCE is a way for one node to "
                        "write data straight into the memory of another "
                        "node while hardly involving either node's "
                        "processor, which makes it fast. The storage "
                        "software does not need it. It is switched on "
                        "after the cluster is first built, and only where "
                        "both the network cards and the switches are set "
                        "up so that they never drop data. This is the "
                        "right choice for clusters built for performance "
                        "on the VP models, for virtual desktops and for "
                        "databases. It needs a pair of switches set up to "
                        "match."
                    ),
                    expert=(
                        "100 GbE with RoCE, which lets one node write into "
                        "another's memory with minimal CPU involvement. "
                        "Not required by vSAN: RDMA is enabled after first "
                        "build, only where NICs and switches form a "
                        "lossless network. For VP performance clusters, "
                        "VDI and databases, with a matching switch pair."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric",
        name="Top-of-rack fabric",
        blurb=L(
            standard=(
                "The redundant switch pair every node plugs into. It is not "
                "optional plumbing: vSAN mirrors writes across nodes over this "
                "fabric, so its redundancy is part of the cluster's data "
                "resilience."
            ),
            novice=(
                "The pair of network switches that every node is cabled "
                "to. Do not think of them as mere plumbing. The storage "
                "software copies every write to other nodes across these "
                "switches. So having two of them is part of what keeps the "
                "cluster's data safe."
            ),
            expert=(
                "The redundant switch pair. vSAN mirrors writes across it, "
                "so its redundancy is part of the cluster's data "
                "resilience."
            ),
        ),
        limits="Redundant pair required; VxRail 8.0 and later no longer configure the switches for you",
        region_ids=_FABRIC,
        options=[
            CatalogOption(
                id="fab-smartfabric",
                name="Dell PowerSwitch + SmartFabric Services",
                summary="Dell switches whose fabric configures itself — though no longer driven by VxRail.",
                details=L(
                    standard=(
                        "SmartFabric Services automates a Dell PowerSwitch "
                        "leaf/spine fabric. In VxRail 4.7 and 7.0 the first run "
                        "could drive it, creating the cluster's VLANs on the "
                        "switches automatically. Dell removed that automated "
                        "switch configuration in VxRail 8.0, because it blocked "
                        "stretched clusters and VMware Cloud Foundation; on "
                        "current releases the VxRail networks are defined on the "
                        "fabric before first run, through SmartFabric's own tools."
                    ),
                    novice=(
                        "SmartFabric Services is a Dell feature that "
                        "automatically sets up a network built from Dell "
                        "PowerSwitch switches. In VxRail versions 4.7 and "
                        "7.0, the first set-up of a cluster could control "
                        "it, and it created the separate networks the "
                        "cluster needs on the switches for you. Dell "
                        "removed that in VxRail 8.0. The reason was that "
                        "it got in the way of two things: clusters spread "
                        "across two sites, and VMware Cloud Foundation, "
                        "VMware's larger private cloud software. On "
                        "current versions, the networks VxRail needs are "
                        "set up on the switches before the first set-up "
                        "begins, using SmartFabric's own tools."
                    ),
                    expert=(
                        "SmartFabric Services automates a PowerSwitch "
                        "leaf/spine fabric. First run could drive it in "
                        "VxRail 4.7 and 7.0, creating the VLANs; 8.0 "
                        "removed that because it blocked stretched "
                        "clusters and VCF. Now the networks are defined on "
                        "the fabric before first run with SmartFabric's "
                        "own tools."
                    ),
                ),
            ),
            CatalogOption(
                id="fab-customer",
                name="Customer-managed switches",
                summary="Bring your own switches to a documented configuration.",
                details=(
                    "VxRail also runs on existing customer-managed switches, "
                    "configured by hand to Dell's network guide (VLANs, MTU, "
                    "multicast/unicast, and — for ESA — RoCE lossless "
                    "settings). More flexible for standardized data-center "
                    "fabrics, at the cost of doing the network setup yourself."
                ),
            ),
            CatalogOption(
                id="fab-dynamic-nodes",
                name="Dedicated storage and external-storage networking",
                summary="Separate the cluster network from external/storage traffic.",
                details=(
                    "Advanced topologies let VxRail split the networks it "
                    "carries — for example, dedicating ports to vSAN so "
                    "storage traffic never contends with VMs, or attaching "
                    "external storage. Useful for large clusters and for "
                    "Dynamic Nodes ("
                    + term(
                        "Dynamic Node",
                        "compute-only nodes that use external storage "
                        "instead of vSAN",
                    )
                    + ")."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="GPU acceleration",
        blurb=L(
            standard=(
                "Optional accelerators in the 2U performance nodes, for workloads "
                "the CPU cannot serve alone — graphics for virtual desktops and "
                "matrix math for AI. GPUs live in the compute node; the 1U nodes "
                "take a few small cards, so a GPU-heavy cluster is a VP cluster."
            ),
            novice=(
                "Graphics cards, also called GPUs, are optional. They go "
                "in the taller performance nodes and are for work the main "
                "processor cannot do well alone. Two examples are drawing "
                "the screen for virtual desktops and the heavy arithmetic "
                "of artificial intelligence. The cards sit inside the node "
                "that does the computing. The slim nodes take only a few "
                "small cards, so a cluster that needs many graphics cards "
                "is built from the VP models."
            ),
            expert=(
                "Optional accelerators in the 2U performance nodes for "
                "graphics and AI. The 1U nodes take a few small cards, so "
                "a GPU-heavy cluster is a VP cluster."
            ),
        ),
        limits="VP-760: 2 double-wide, 4 L4 or 6 A2 per node; 1U VE-660: up to 3 L4",
        region_ids=_COMPUTE,
        options=[
            CatalogOption(
                id="gpu-none",
                name="No GPU (CPU-only)",
                summary="Most clusters — general-purpose VMs need no accelerator.",
                details=(
                    "The default. General server consolidation, databases, "
                    "and file services run entirely on CPU; adding GPUs would "
                    "spend power and slots for nothing. Leaves the node's "
                    "slots for more NVMe or networking."
                ),
            ),
            CatalogOption(
                id="gpu-vdi",
                name="GPUs for VDI (graphics)",
                summary="Shared GPUs so many virtual desktops get hardware graphics.",
                details=L(
                    standard=(
                        "Data-center GPUs partitioned across many virtual "
                        "desktops (vGPU), so each user gets smooth graphics — CAD, "
                        "video, modern OS compositing — from a VM. Sized by users "
                        "per GPU and paired with high memory per node; the classic "
                        "VP-760 VDI build."
                    ),
                    novice=(
                        "A virtual desktop is a person's desktop computer "
                        "running as software in the data centre and shown "
                        "on a screen somewhere else. With this option, "
                        "each graphics card in a node is divided up and "
                        "shared among many virtual desktops, a technique "
                        "called vGPU. Each user then gets smooth graphics "
                        "for design software, for video and for the visual "
                        "effects of a modern operating system. The number "
                        "of cards is worked out from how many users can "
                        "share one card, and the nodes are also given a "
                        "lot of memory. This is the classic way to build a "
                        "VP-760 cluster for virtual desktops."
                    ),
                    expert=(
                        "Data-center GPUs partitioned across many virtual "
                        "desktops (vGPU) for CAD, video and OS "
                        "compositing. Sized by users per GPU and paired "
                        "with high memory per node: the classic VP-760 VDI "
                        "build."
                    ),
                ),
            ),
            CatalogOption(
                id="gpu-ai",
                name="GPUs for AI / ML inference",
                summary="Accelerators for inference and light training at the data's location.",
                details=(
                    "Higher-end GPUs for running AI inference (and modest "
                    "fine-tuning) next to the data already living on the "
                    "cluster, avoiding a separate AI silo. Two double-wide "
                    "cards (H100 NVL, L40S) or four L4s per VP-760 node; capacity and networking are sized to keep "
                    "the accelerators fed."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="Cluster topology",
        blurb=L(
            standard=(
                "How the nodes are arranged. VxRail is not only 'a rack of "
                "identical nodes' — the same software supports tiny two-node edge "
                "clusters and site-spanning stretched clusters."
            ),
            novice=(
                "How the nodes are arranged. A VxRail cluster does not "
                "have to be a rack of identical servers in one room. The "
                "same software also runs very small clusters of two nodes "
                "at remote sites, and clusters that are split between two "
                "separate sites."
            ),
            expert=(
                "Node arrangement. The same software runs standard racks, "
                "two-node edge clusters and site-spanning stretched "
                "clusters."
            ),
        ),
        limits="2–64 nodes; 2-node and stretched clusters need a witness",
        region_ids=_FABRIC,
        options=[
            CatalogOption(
                id="topo-standard",
                name="Standard cluster (3–64 nodes)",
                summary="The common shape: three or more nodes in one rack/site.",
                details=L(
                    standard=(
                        "Three nodes is the smallest fully self-protecting "
                        "cluster (data has somewhere to rebuild after a node "
                        "loss); it grows one node at a time to sixty-four. This is "
                        "the topology the first-run trace on the home page builds."
                    ),
                    novice=(
                        "The ordinary arrangement. Three nodes is the "
                        "smallest cluster that can fully protect itself. "
                        "With three, if one node is lost, there is still "
                        "somewhere for its data to be rebuilt. The cluster "
                        "can grow one node at a time, up to sixty-four. "
                        "This is the arrangement that the first set-up "
                        "shown on this twin's home page builds."
                    ),
                    expert=(
                        "Three nodes is the smallest fully self-protecting "
                        "cluster, with somewhere to rebuild after a node "
                        "loss; it grows one node at a time to sixty-four. "
                        "The first-run trace builds this topology."
                    ),
                ),
            ),
            CatalogOption(
                id="topo-2node",
                name="2-node ROBO cluster + witness",
                summary="The minimum cluster for edge/remote-office sites.",
                details=L(
                    standard=(
                        "Two nodes back each other up, with a lightweight witness "
                        "appliance (often a VM at a central site) casting the "
                        "tie-breaking vote so the survivor knows it is the "
                        "survivor. The economical way to put a self-managing, "
                        "fully-redundant cluster in a remote office or branch "
                        "office (ROBO) with no local IT."
                    ),
                    novice=(
                        "A cluster of only two nodes, each holding a copy "
                        "of the other's data. Two nodes alone have a "
                        "problem. If they lose contact, neither can tell "
                        "whether the other has failed or only the "
                        "connection between them. So there is a third "
                        "party, called a witness. It is a small piece of "
                        "software, often running as a virtual machine at a "
                        "central site, and it has the deciding vote, so "
                        "the node that is still working knows to carry on. "
                        "This is the economical way to put a cluster that "
                        "looks after itself and survives a failure into a "
                        "small remote office or branch with no IT staff of "
                        "its own."
                    ),
                    expert=(
                        "Two nodes mirror each other, with a lightweight "
                        "witness appliance (often a VM at a central site) "
                        "casting the tie-breaking vote. The economical "
                        "self-managing, fully redundant cluster for ROBO "
                        "sites with no local IT."
                    ),
                ),
            ),
            CatalogOption(
                id="topo-stretched",
                name="Stretched cluster across two sites",
                summary="One cluster split across two rooms/sites for zero-RPO availability.",
                details=L(
                    standard=(
                        "Half the nodes sit in each of two sites with synchronous "
                        "vSAN mirroring between them and a witness at a third "
                        "location. A whole site can fail and VMs restart on the "
                        "other with no data loss (zero RPO — recovery point "
                        "objective). Needs low-latency links between sites."
                    ),
                    novice=(
                        "One cluster split between two sites, with half "
                        "the nodes at each. Every write is copied to the "
                        "other site before it counts as done, and a "
                        "witness at a third place has the deciding vote if "
                        "the sites lose contact. A whole site can fail, "
                        "and its virtual machines start again at the other "
                        "site with no data lost. The industry term for "
                        "losing no data is a recovery point objective, or "
                        "RPO, of zero. Because every write waits for the "
                        "other site, the connection between the two sites "
                        "has to have very little delay."
                    ),
                    expert=(
                        "Half the nodes in each of two sites, synchronous "
                        "vSAN mirroring between them, a witness at a "
                        "third. A whole site can fail and VMs restart on "
                        "the other with zero RPO. Needs low-latency "
                        "inter-site links."
                    ),
                ),
            ),
            CatalogOption(
                id="topo-dynamic",
                name="Dynamic Nodes (compute-only)",
                summary="Nodes with no local storage that use an external array instead.",
                details=L(
                    standard=(
                        "Dynamic Nodes run VxRail's lifecycle automation but keep "
                        "no vSAN datastore of their own — they consume storage "
                        "from external Dell storage (PowerStore, PowerMax, Unity "
                        "XT, PowerFlex) over the fabric. The way to scale compute independent "
                        "of storage while keeping one VxRail management model."
                    ),
                    novice=(
                        "Dynamic Nodes are nodes that do the computing "
                        "only. They get VxRail's automatic updating like "
                        "any other node, but they have no shared store of "
                        "their own. They use storage from separate Dell "
                        "storage systems, reached over the network: "
                        "PowerStore, PowerMax, Unity XT or PowerFlex. This "
                        "is the way to add computing power without adding "
                        "storage at the same time, while still managing "
                        "everything the VxRail way."
                    ),
                    expert=(
                        "Dynamic Nodes run VxRail lifecycle automation "
                        "with no vSAN datastore, consuming external Dell "
                        "storage (PowerStore, PowerMax, Unity XT, "
                        "PowerFlex) over the fabric. Compute scales "
                        "independently of storage under one management "
                        "model."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="vxrail-software",
        name="VxRail HCI System Software",
        blurb=L(
            standard=(
                "The layer that makes this a VxRail and not just servers running "
                "vSphere. It is what Dell adds on top of VMware: automation, "
                "lifecycle management, and support integration."
            ),
            novice=(
                "The software that makes this a VxRail, and not simply a "
                "set of servers running VMware's vSphere. It is what Dell "
                "adds on top of VMware's software. It automates the "
                "set-up, keeps every layer of software up to date, and "
                "ties the system into Dell's support."
            ),
            expert=(
                "What makes it a VxRail and not just servers running "
                "vSphere: Dell's automation, lifecycle management and "
                "support integration on top of VMware."
            ),
        ),
        limits="Included with every VxRail; not sold separately",
        region_ids=[],
        options=[
            CatalogOption(
                id="sw-manager",
                name="VxRail Manager",
                summary="The single pane of glass that builds the cluster and runs its life cycle.",
                details=L(
                    standard=(
                        "The appliance elected onto the primary node during first "
                        "run. It automates the initial build and, day-to-day, "
                        "presents cluster health and drives the defining VxRail "
                        "feature: one-click full-stack lifecycle management. It "
                        "upgrades firmware, ESXi, and vSAN together as a tested, "
                        "Dell-validated bundle — the thing customers buy VxRail "
                        "for instead of assembling their own vSAN cluster."
                    ),
                    novice=(
                        "VxRail Manager is a program that the cluster "
                        "installs on one of its nodes, the one chosen as "
                        "the primary, during the first set-up. It carries "
                        "out that first set-up automatically. After that, "
                        "day to day, it shows the health of the cluster "
                        "and runs the feature VxRail is known for: "
                        "updating everything with one click. It updates "
                        "the firmware built into the hardware, the ESXi "
                        "software and the vSAN storage software together, "
                        "as one package that Dell has tested as a set. "
                        "This is the reason customers buy VxRail when they "
                        "could assemble a cluster with shared storage "
                        "themselves."
                    ),
                    expert=(
                        "The appliance elected onto the primary node "
                        "during first run. It automates the initial build, "
                        "presents cluster health and drives one-click "
                        "full-stack lifecycle management: firmware, ESXi "
                        "and vSAN upgraded together as a Dell-validated "
                        "bundle. The reason to buy VxRail over a "
                        "self-assembled vSAN cluster."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-lcm",
                name="Continuously validated states (LCM)",
                summary="Upgrades are pre-tested combinations, not a matrix you validate yourself.",
                details=L(
                    standard=(
                        "Dell tests each combination of firmware, hypervisor, and "
                        "vSAN as a 'continuously validated state' and ships it as "
                        "one bundle. Lifecycle management (LCM) applies it "
                        "node-by-node with VMs migrating out of the way, so the "
                        "cluster upgrades without downtime and without the "
                        "operator hand-checking a compatibility matrix."
                    ),
                    novice=(
                        "Dell tests each combination of hardware firmware, "
                        "ESXi and vSAN, and calls a combination that "
                        "passes a 'continuously validated state'. It sends "
                        "it out as a single package. Lifecycle management, "
                        "shortened to LCM, means keeping all of this up to "
                        "date. It installs the package on one node at a "
                        "time. Before a node is updated, its virtual "
                        "machines are moved to other nodes while still "
                        "running. So the cluster is updated without being "
                        "switched off, and nobody has to check by hand a "
                        "table of which versions work with which."
                    ),
                    expert=(
                        "Dell tests each firmware, hypervisor and vSAN "
                        "combination as a 'continuously validated state' "
                        "and ships it as one bundle. LCM applies it node "
                        "by node with VMs migrating away: no downtime and "
                        "no hand-checked compatibility matrix."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-support",
                name="SolVe / Secure Connect Gateway support integration",
                summary="Phone-home telemetry and guided, hardware-aware support.",
                details=(
                    "VxRail integrates hardware and software support into one "
                    "channel: the cluster phones home health and logs, and a "
                    "single Dell case covers a failed drive and a hypervisor "
                    "bug alike. It is the operational payoff of a "
                    "single-vendor, jointly-engineered stack."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="vmware-software",
        name="VMware software & licensing",
        blurb=L(
            standard=(
                "VxRail runs VMware's stack — the hypervisor, the storage, and "
                "the management plane. The edition you license sets which "
                "features are available and whether the cluster is part of a "
                "private cloud."
            ),
            novice=(
                "VxRail runs VMware's software. That covers the "
                "hypervisor, which is the layer that lets one server run "
                "many virtual machines, the storage software, and the "
                "tools for managing it all. The edition you pay for "
                "decides which features you get, and whether the cluster "
                "is part of a private cloud."
            ),
            expert=(
                "VMware's stack: hypervisor, storage, management plane. "
                "The licensed edition sets the features and whether the "
                "cluster is part of a private cloud."
            ),
        ),
        limits="vSphere + vSAN required; VCF for full private cloud",
        region_ids=[],
        options=[
            CatalogOption(
                id="vmw-vsphere",
                name="vSphere + vSAN",
                summary="The baseline: ESXi hypervisor, vCenter management, and vSAN storage.",
                details=L(
                    standard=(
                        "Every VxRail needs vSphere (ESXi on each node plus "
                        "vCenter Server to manage them) and vSAN (the software "
                        "that pools local drives). This is the minimum stack — a "
                        "self-contained virtualization cluster with shared "
                        "storage, managed from vCenter, with no external SAN. "
                        "Broadcom now sells these as subscription bundles "
                        "(vSphere Foundation or VCF) rather than separate licenses."
                    ),
                    novice=(
                        "Every VxRail needs two things from VMware. The "
                        "first is vSphere. That is ESXi on every node, the "
                        "base software that runs the virtual machines, "
                        "plus vCenter Server, the program used to manage "
                        "all the nodes from one place. The second is vSAN, "
                        "the software that joins the nodes' own drives "
                        "into a shared store. Together they are the least "
                        "you can run: a cluster for virtual machines, "
                        "complete in itself, with shared storage and no "
                        "separate storage machine. Broadcom, which now "
                        "sells VMware's software, no longer sells these as "
                        "separate licences. It sells them as packages paid "
                        "for by subscription, called vSphere Foundation "
                        "and VCF."
                    ),
                    expert=(
                        "The minimum stack: vSphere (ESXi per node plus "
                        "vCenter Server) and vSAN, a self-contained "
                        "virtualization cluster with shared storage and no "
                        "external SAN. Broadcom now sells these as "
                        "subscription bundles (vSphere Foundation or VCF)."
                    ),
                ),
            ),
            CatalogOption(
                id="vmw-vcf",
                name="VMware Cloud Foundation (VCF)",
                summary="Full private cloud: adds automated networking, and lifecycle across clusters.",
                details=L(
                    standard=(
                        "VCF layers a full software-defined data center on top — "
                        "software-defined networking, and fleet-wide lifecycle via "
                        "SDDC Manager. Dell describes VxRail as the first "
                        "hyperconverged system fully integrated with SDDC "
                        "Manager, so SDDC Manager and VxRail Manager coordinate "
                        "upgrades; that carries into VCF 9.1 on VxRail 9.1 (June "
                        "2026), where VxRail lifecycle management stays "
                        "integrated. The choice when the goal is a "
                        "private cloud with self-service and Kubernetes, not just "
                        "a virtualization cluster."
                    ),
                    novice=(
                        "VMware Cloud Foundation, or VCF, adds much more "
                        "on top. It adds networking that is set up in "
                        "software and not by rewiring. It adds a tool "
                        "called SDDC Manager that keeps many clusters up "
                        "to date at once. Dell describes VxRail as the "
                        "first system of its kind to be fully joined up "
                        "with SDDC Manager. The result is that SDDC "
                        "Manager and VxRail Manager work together when it "
                        "is time to update. Dell says this carries on into "
                        "VCF 9.1 running on VxRail 9.1, from June 2026. "
                        "This is the choice when the aim is a private "
                        "cloud, where teams can help themselves to "
                        "computing resources and run containers with "
                        "Kubernetes, and not just a cluster for virtual "
                        "machines."
                    ),
                    expert=(
                        "VCF adds software-defined networking and fleet "
                        "lifecycle via SDDC Manager. Dell describes VxRail "
                        "as the first HCI system fully integrated with "
                        "SDDC Manager, so the two coordinate upgrades, "
                        "carried into VCF 9.1 on VxRail 9.1 (June 2026). "
                        "For a private cloud with self-service and "
                        "Kubernetes."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management & monitoring",
        blurb=L(
            standard=(
                "Beyond VxRail Manager and vCenter, the per-node service "
                "processors and Dell's cloud service give hardware-level and "
                "fleet-level visibility."
            ),
            novice=(
                "Two more tools sit alongside VxRail Manager and vCenter. "
                "The small always-on management computer in each node "
                "shows what is happening at the level of the hardware. "
                "Dell's online service shows the picture across every "
                "system an organisation owns."
            ),
            expert=(
                "Beyond VxRail Manager and vCenter: per-node iDRACs for "
                "hardware visibility and Dell's cloud service for the "
                "fleet."
            ),
        ),
        limits="iDRAC per node; Dell AIOps (formerly CloudIQ) is cloud-hosted",
        region_ids=_MGMT,
        options=[
            CatalogOption(
                id="mgmt-idrac",
                name="iDRAC (per node)",
                summary="The always-on service processor in every node, as in the R760/iDRAC twins.",
                details=(
                    "Each node's integrated Dell Remote Access Controller "
                    "gives out-of-band hardware health, remote console, and "
                    "power control independent of ESXi. VxRail Manager reads "
                    "the iDRACs for hardware status, so a failing part is "
                    "flagged in the same UI that manages the VMs."
                ),
            ),
            CatalogOption(
                id="mgmt-cloudiq",
                name="Dell AIOps (formerly CloudIQ)",
                summary="Dell's cloud monitoring: fleet health, capacity forecasting, anomaly alerts.",
                details=L(
                    standard=(
                        "The cluster streams telemetry to Dell's cloud service, "
                        "which trends capacity, forecasts exhaustion, scores "
                        "health, and flags anomalies across every VxRail (and "
                        "other Dell systems) you own. For VxRail it is not only a "
                        "viewer: with vCenter-based access control enabled it can "
                        "run update pre-checks, stage bundles, and start cluster "
                        "updates across many clusters, while VxRail Manager on "
                        "each cluster still carries out the work."
                    ),
                    novice=(
                        "The cluster sends a steady stream of measurements "
                        "to Dell's online service. The service tracks how "
                        "much storage is being used over time, predicts "
                        "when it will run out, gives each system a health "
                        "score and points out anything unusual. It does "
                        "this across every VxRail, and every other Dell "
                        "system, that an organisation owns. For VxRail it "
                        "does more than display information. If an "
                        "access-control feature tied to vCenter is "
                        "switched on, the service can check whether "
                        "clusters are ready for an update, send the update "
                        "package to them and start the update on many "
                        "clusters. The work on each cluster is still done "
                        "by that cluster's own VxRail Manager."
                    ),
                    expert=(
                        "Telemetry streams to Dell's cloud service, which "
                        "trends capacity, forecasts exhaustion, scores "
                        "health and flags anomalies across the fleet. With "
                        "vCenter-based access control enabled it can also "
                        "run update pre-checks, stage bundles and start "
                        "cluster updates across many clusters; VxRail "
                        "Manager on each cluster still does the work."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=L(
            standard=(
                "Redundant hot-swap PSUs per node. Because vSAN keeps copies of "
                "data on other nodes, cluster resilience is layered: redundant "
                "supplies protect a node, and the cluster protects against losing "
                "the whole node."
            ),
            novice=(
                "Each node has two power supplies, and either can be "
                "replaced while the node is running. Protection comes in "
                "two layers. The spare power supply protects a single "
                "node. And because the storage software keeps copies of "
                "data on other nodes, the cluster as a whole is protected "
                "even if an entire node is lost."
            ),
            expert=(
                "Redundant hot-swap PSUs per node. Resilience is layered: "
                "supplies protect a node, and vSAN's copies protect "
                "against losing the node."
            ),
        ),
        limits="Redundant PSUs per node; feed from separate rails",
        region_ids=_POWER,
        options=[
            CatalogOption(
                id="psu-redundant",
                name="Redundant hot-swap PSUs (per node)",
                summary="Two supplies per node, either one able to carry it, hot-swappable.",
                details=(
                    "Standard PowerEdge redundant supplies: fed from separate "
                    "rails, a node survives a circuit outage, and a failed "
                    "supply swaps with the node online. Titanium-class "
                    "efficiency options reduce draw across a cluster of many "
                    "nodes, where power and cooling are a real running cost."
                ),
            ),
        ],
    ),
]
