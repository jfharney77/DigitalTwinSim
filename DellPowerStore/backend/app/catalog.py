"""The components-and-options menu for a PowerStore appliance.

Like the chassis anatomy, the catalog is data, not code. ``region_ids`` tie
each category to the floorplan regions it slots into, so the UI can light
up "where it lives". ``details`` are written for a technically skilled
reader who is new to storage arrays — Dell jargon is spelled out on first
use. Figures follow Dell's PowerStore Gen 2 spec sheet and the
"Introduction to the Platform" white paper (H18149), both linked from the
anatomy sources; treat them as product-literature numbers, not benchmarks.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="models",
        name="Appliance model",
        blurb=(
            "Every PowerStore T model is the same 2U dual-node chassis; the "
            "tiers differ in the CPUs, DRAM, and NVRAM inside each node — "
            "i.e., in how much data-service work the appliance can push. "
            "All are unified: block and file from the same box."
        ),
        limits="One model per appliance; nodes always come in matched pairs",
        region_ids=["cpu-a", "cpu-b"],
        options=[
            CatalogOption(
                id="model-500t",
                name="PowerStore 500T",
                summary="Entry model for smaller sites and edge deployments.",
                details=L(
                    standard=(
                        "The smallest tier: one Xeon per node instead of two (24 "
                        "cores and 192 GB per appliance on Dell's spec sheet), "
                        "and no NVMe NVRAM drives at all, so all 25 front slots "
                        "take data drives. Same PowerStoreOS, same always-on data reduction, same "
                        "dual-node availability — the ceiling is performance "
                        "and capacity, not features. A common choice where the "
                        "workload is real but modest: a branch site, a small "
                        "vSphere cluster, a lab that still needs array-class "
                        "resilience."
                    ),
                    novice=(
                        "This is the smallest model. Each of its two controller nodes "
                        "has one Xeon processor where the larger models have two. "
                        "Dell's spec sheet gives it 24 processor cores and 192 GB of "
                        "memory for the whole appliance. It has none of the special "
                        "NVRAM drives that the larger models use as a safe holding "
                        "place for new writes, so all 25 slots at the front can take "
                        "ordinary data drives. It runs the same PowerStoreOS software, "
                        "squeezes data down in the same always-on way, and has the same "
                        "pair of nodes so that one can cover for the other. What it "
                        "gives up is speed and capacity, not features. It is a common "
                        "choice where the work is real but modest: a branch office, a "
                        "small group of servers running virtual machines, or a lab that "
                        "still needs storage that survives a failure."
                    ),
                    expert=(
                        "One Xeon per node (24 cores, 192 GB per appliance on the spec "
                        "sheet), no NVMe NVRAM, so all 25 slots take data drives. Same "
                        "PowerStoreOS, inline reduction and dual-node availability; the "
                        "ceiling is performance and capacity. Branch sites, small "
                        "vSphere clusters, labs."
                    ),
                ),
            ),
            CatalogOption(
                id="model-1200t",
                name="PowerStore 1200T",
                summary="Mainstream tier for general-purpose mixed workloads.",
                details=L(
                    standard=(
                        "The volume model: a comfortable fit for consolidated "
                        "virtualization, file serving, and departmental "
                        "databases. Steps up to two Xeons per node (40 cores and "
                        "384 GB per appliance) and adds a mirrored pair of NVRAM "
                        "write-cache drives over the 500T, which raises both IOPS headroom and how much "
                        "inline deduplication/compression the nodes can do "
                        "without breaking a sweat."
                    ),
                    novice=(
                        "This is the model sold in the largest numbers. It suits a "
                        "company that wants to put its virtual machines, its shared "
                        "files and the databases of a few departments on one storage "
                        "system. Compared with the 500T it has two Xeon processors in "
                        "each node, which makes 40 cores and 384 GB of memory for the "
                        "appliance. It also adds a mirrored pair of NVRAM drives, fast "
                        "drives that hold each new write safely until it is stored for "
                        "good. Together these mean it can handle more reads and writes "
                        "every second, and can do more work finding duplicate data and "
                        "compressing it as the data arrives, without slowing down."
                    ),
                    expert=(
                        "The volume model for consolidated virtualization, file and "
                        "departmental databases. Two Xeons per node (40 cores, 384 GB "
                        "per appliance) and a mirrored NVRAM pair over the 500T: more "
                        "IOPS headroom and more inline dedupe/compression capacity."
                    ),
                ),
            ),
            CatalogOption(
                id="model-3200t",
                name="PowerStore 3200T",
                summary="Mid-range tier: more cores and twice the memory of the 1200T.",
                details=(
                    "64 cores and 768 GB per appliance on Dell's spec sheet, "
                    "with the same two NVMe NVRAM write-cache drives as the "
                    "1200T. Also sold as the 3200Q, which takes lower-cost "
                    "QLC flash instead of TLC. Suits heavier virtualization estates and "
                    "OLTP databases where sustained write latency matters "
                    "as much as peak reads."
                ),
            ),
            CatalogOption(
                id="model-5200t",
                name="PowerStore 5200T",
                summary="Performance tier for consolidation at scale.",
                details=L(
                    standard=(
                        "96 cores and 1,152 GB per appliance, and the first tier "
                        "with four NVMe NVRAM write-cache drives rather than "
                        "two. High core counts and large DRAM make this the "
                        "usual answer for consolidating many mixed workloads "
                        "onto one appliance — hundreds of VMs, multiple "
                        "databases, and file shares at once, with data "
                        "reduction still inline. A frequent building block for "
                        "multi-appliance clusters."
                    ),
                    novice=(
                        "This model has 96 processor cores and 1,152 GB of memory for "
                        "the appliance. It is the first model with four NVRAM drives, "
                        "the fast drives that hold new writes safely, where the smaller "
                        "models have two. Many cores and a lot of memory make it the "
                        "usual choice when a company wants to move many different jobs "
                        "onto one storage system: hundreds of virtual machines, several "
                        "databases and shared file storage, all at once. It still "
                        "squeezes the data down as it arrives. It is also often used as "
                        "one of several appliances joined together in a cluster."
                    ),
                    expert=(
                        "96 cores, 1,152 GB per appliance; first tier with four NVMe "
                        "NVRAM drives. The usual consolidation answer (hundreds of VMs, "
                        "multiple databases, file) with reduction still inline, and a "
                        "frequent cluster building block."
                    ),
                ),
            ),
            CatalogOption(
                id="model-9200t",
                name="PowerStore 9200T",
                summary="Top tier: maximum IOPS, bandwidth, and capacity per appliance.",
                details=(
                    "The flagship of this generation: 112 cores and 2,560 GB "
                    "per appliance, with four NVRAM drives. Where sub-millisecond latency "
                    "under heavy concurrent load is the requirement — "
                    "large OLTP estates, analytics staging, or serving as "
                    "the anchor appliance of a four-appliance cluster."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Capacity drives",
        blurb=(
            "All 25 front slots speak PCIe — there are no spinning disks or "
            "SAS SSDs anywhere in the data path. Capacity SSDs populate up "
            "to 21 slots in the base enclosure (slots 21 through 24 are "
            "reserved for NVRAM on every model but the 500T), and drives can "
            "be added one at a time."
        ),
        limits="Minimum 6 drives; up to 21 capacity SSDs in the base enclosure",
        region_ids=["drive-bay"],
        options=[
            CatalogOption(
                id="drive-1_92tb",
                name="1.92 TB NVMe TLC SSD",
                summary="Smallest capacity point; most drives per terabyte.",
                details=L(
                    standard=(
                        "Triple-level-cell (TLC) NAND — the mainstream "
                        "enterprise flash grade, balancing endurance and cost. "
                        "Smaller drives mean more spindles-worth of controllers "
                        "per terabyte, which can actually help small-block "
                        "performance, at the price of more slots consumed."
                    ),
                    novice=(
                        "TLC stands for triple-level cell. It is the ordinary grade of "
                        "flash memory used in business storage, a balance between how "
                        "long it lasts and what it costs. Every solid-state drive has "
                        "its own small controller chip that does the work of reading "
                        "and writing. Choosing smaller drives means more drives, and so "
                        "more of those controllers, for each terabyte stored. That can "
                        "make the system faster at handling many small reads and "
                        "writes. The price is that the same amount of storage fills "
                        "more of the slots."
                    ),
                    expert=(
                        "TLC NAND, the mainstream enterprise grade. Smaller drives mean "
                        "more drive controllers per terabyte, which can help "
                        "small-block performance at the cost of slots."
                    ),
                ),
            ),
            CatalogOption(
                id="drive-3_84tb",
                name="3.84 TB NVMe TLC SSD",
                summary="Common starting point for balanced builds.",
                details=(
                    "The usual default for general-purpose builds: enough "
                    "capacity per slot to leave growth room in the "
                    "enclosure, small enough that a single-drive rebuild "
                    "(spread across all drives by the resiliency engine) "
                    "completes quickly."
                ),
            ),
            CatalogOption(
                id="drive-7_68tb",
                name="7.68 TB NVMe TLC SSD",
                summary="Capacity-per-slot sweet spot for consolidation.",
                details=(
                    "Doubles the capacity per slot; at the 5:1 reduction "
                    "Dell guarantees on reducible data, less the share that "
                    "drive-failure protection takes, a dozen of these can "
                    "present around 370 TB effective (illustrative; real "
                    "ratios depend on the data). The typical choice when consolidating "
                    "many workloads onto one appliance."
                ),
            ),
            CatalogOption(
                id="drive-15_36tb",
                name="15.36 TB NVMe TLC SSD",
                summary="Maximum capacity per slot.",
                details=(
                    "The densest option — a base enclosure of these "
                    "approaches a third of a petabyte raw before data "
                    "reduction. Chosen when rack space and capacity "
                    "dominate; per-terabyte performance is lower simply "
                    "because fewer drive controllers share the work."
                ),
            ),
            CatalogOption(
                id="drive-sed",
                name="FIPS-validated self-encrypting drives",
                summary="Every drive self-encrypts; FIPS 140 validated drives are the option.",
                details=L(
                    standard=(
                        "Every PowerStore drive is a self-encrypting drive "
                        "(SED): it encrypts every block in hardware and the "
                        "array, or an external KMIP key manager, holds the keys "
                        "(Data at Rest Encryption). Performance is unchanged — "
                        "the crypto is in the drive controller — and a "
                        "decommissioned drive is unreadable the moment its key "
                        "is destroyed. What you choose at order time is whether "
                        "the drives are FIPS 140-2 or 140-3 Level 2 validated, "
                        "which regulated buyers may need."
                    ),
                    novice=(
                        "Every PowerStore drive is a self-encrypting drive, or SED. The "
                        "drive scrambles everything written to it, using a chip inside "
                        "the drive, so the data cannot be read without a key. The keys "
                        "are kept by the storage system itself or by a separate "
                        "key-management server that speaks a standard called KMIP. Dell "
                        "calls this Data at Rest Encryption. It does not slow the "
                        "system down, because the drive's own controller does the "
                        "scrambling. When a drive is retired, destroying its key makes "
                        "everything on it unreadable at once. What a buyer chooses when "
                        "ordering is whether the drives have been tested and approved "
                        "under FIPS 140-2 or 140-3 Level 2, a United States government "
                        "security standard that buyers in regulated industries may be "
                        "required to meet."
                    ),
                    expert=(
                        "All drives are SEDs: hardware encryption with keys held by the "
                        "array or an external KMIP manager (D@RE), no performance cost, "
                        "crypto-erase on key destruction. The order-time choice is FIPS "
                        "140-2 or 140-3 Level 2 validated drives."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drive-tolerance",
        name="Drive failure tolerance",
        blurb=L(
            standard=(
                "How many drives the appliance can lose at once without losing "
                "data. It is a setting, not a part, and it is chosen when the "
                "appliance is initialized."
            ),
            novice=(
                "A setting that decides how many broken drives the array can "
                "cope with at the same moment. It is picked once, when the "
                "array is first set up."
            ),
            expert="Single or double parity, fixed at initialization.",
        ),
        limits="One choice per appliance, made at initialization",
        region_ids=["drive-bay"],
        options=[
            CatalogOption(
                id="tolerance-single",
                name="Single drive failure",
                summary="One parity slice in each stripe.",
                details=L(
                    standard=(
                        "Stripes of 4+1 below ten drives and 8+1 from ten. The "
                        "pool survives one drive failure at a time in a "
                        "resiliency set; the planner below shows the capacity "
                        "it keeps."
                    ),
                    novice=(
                        "The array keeps one extra piece of recovery "
                        "information for every few pieces of data. If one drive "
                        "breaks, nothing is lost. A second drive breaking before "
                        "the repair finishes can lose data."
                    ),
                    expert="4+1, 8+1 from 10 drives; one concurrent failure per set.",
                ),
            ),
            CatalogOption(
                id="tolerance-double",
                name="Double drive failure",
                summary="Two parity slices in each stripe.",
                details=L(
                    standard=(
                        "Stripes of 4+2, 8+2 or 16+2 by drive count. The pool "
                        "survives two drive failures at once in a resiliency "
                        "set, and at 19 drives or more it costs no usable "
                        "capacity over single tolerance."
                    ),
                    novice=(
                        "The array keeps two extra pieces of recovery "
                        "information, so two drives can break at the same time "
                        "without losing data. On a small array this leaves less "
                        "room; from 19 drives it costs no room at all."
                    ),
                    expert="4+2, 8+2, 16+2; free against 8+1 from 19 drives.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nvram",
        name="NVRAM write cache",
        blurb=(
            "The last front slots (21 through 24) hold dedicated NVMe NVRAM "
            "drives — the non-volatile write cache. Keeping write cache on its own "
            "devices, rather than in battery-backed DRAM alone, is what "
            "lets a tiny battery protect every acknowledged write."
        ),
        limits="None on 500T; 2 NVRAM drives on 1200T/3200T; 4 on 5200T/9200T",
        region_ids=["nvram"],
        options=[
            CatalogOption(
                id="nvram-dual",
                name="2× NVMe NVRAM (1200T · 3200T)",
                summary="Mirrored pair of write-cache drives on the mid tiers.",
                details=L(
                    standard=(
                        "Writes are acknowledged once they land in NVRAM with "
                        "both nodes able to reach them — mirrored, so a single "
                        "NVRAM device failure loses nothing. NVRAM devices are "
                        "small but built for constant write traffic; capacity "
                        "SSDs see only the calmer, already-reduced destage "
                        "stream."
                    ),
                    novice=(
                        "NVRAM is memory that keeps its contents when the power goes "
                        "off. When a server sends data to be stored, the array first "
                        "places it on the NVRAM drives, in a spot both controller nodes "
                        "can reach, and only then tells the server the write is safe. "
                        "The data is written to both drives of the pair, so if one "
                        "NVRAM drive fails nothing is lost. These drives are small, but "
                        "they are built to be written to constantly. The large data "
                        "drives have an easier life. They only receive the data later, "
                        "in a steadier flow, after duplicates have been removed and it "
                        "has been compressed."
                    ),
                    expert=(
                        "Writes are acknowledged once in NVRAM and reachable by both "
                        "nodes, mirrored so a single device failure loses nothing. "
                        "Small, write-optimised devices; capacity SSDs see only the "
                        "reduced destage stream."
                    ),
                ),
            ),
            CatalogOption(
                id="nvram-quad",
                name="4× NVMe NVRAM (5200T · 9200T)",
                summary="Doubled write-cache lanes for the performance tiers.",
                details=L(
                    standard=(
                        "Four NVRAM devices double the cache bandwidth and let "
                        "heavy write bursts — database checkpoints, VM storms "
                        "— drain without queuing at the cache. This is a fixed "
                        "attribute of the model tier, not a field upgrade. The "
                        "entry 500T has no NVRAM drives; Dell's platform white "
                        "paper says its internal M.2 device holds the vaulted "
                        "cache data instead."
                    ),
                    novice=(
                        "Four NVRAM drives can take in twice as much new data at once "
                        "as two. Sudden floods of writes, such as a database saving its "
                        "state or many virtual machines starting together, pass through "
                        "without having to queue. The number of NVRAM drives is fixed "
                        "by the model. It cannot be changed after the appliance is "
                        "installed. The smallest model, the 500T, has no NVRAM drives. "
                        "Dell's white paper on the platform says a small internal M.2 "
                        "drive holds its saved write data instead."
                    ),
                    expert=(
                        "Four devices double cache bandwidth so checkpoints and VM "
                        "storms drain without queuing. Fixed by model tier, not a field "
                        "upgrade. The 500T has none; per Dell's white paper its "
                        "internal M.2 holds the vaulted cache."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Expansion enclosures (scale-up)",
        blurb=(
            "When 21 capacity slots aren't enough, expansion shelves add "
            "drives to the same appliance — 'scale-up': "
            + term("scale-up", "more capacity behind the same pair of controllers")
            + "."
        ),
        limits="Up to 3 expansion enclosures per appliance",
        region_ids=["drive-bay"],
        options=[
            CatalogOption(
                id="exp-ens24",
                name="ENS24 NVMe expansion enclosure",
                summary="24 more NVMe slots, cabled to both nodes.",
                details=L(
                    standard=(
                        "A 2U shelf with 24 NVMe slots, attached over dedicated "
                        "100 GbE back-end links to both nodes so the dual-path rule "
                        "holds for every drive in the system. Three shelves "
                        "take one appliance past 90 drives. Scale-up adds "
                        "capacity but not compute — when the controllers "
                        "themselves are the ceiling, you scale out instead "
                        "(see Clustering)."
                    ),
                    novice=(
                        "This is an extra shelf of drives, two rack units (2U) tall, "
                        "with 24 slots for NVMe drives. It connects to both controller "
                        "nodes over fast 100-gigabit Ethernet links used for nothing "
                        "else. So every drive in the shelf can be reached by two "
                        "separate routes, like every drive in the main box. With three "
                        "shelves, one appliance holds more than 90 drives. Adding "
                        "shelves is called scale-up. It adds room for data, but it does "
                        "not add processing power. When the two controllers themselves "
                        "cannot keep up, the answer is to add another whole appliance "
                        "instead. That is called scale-out, and the Clustering section "
                        "covers it."
                    ),
                    expert=(
                        "2U, 24 NVMe slots, dedicated 100 GbE back-end links to both "
                        "nodes so dual-pathing holds. Three shelves pass 90 drives. "
                        "Scale-up adds capacity, not compute; when controllers are the "
                        "ceiling, scale out."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="clustering",
        name="Clustering (scale-out)",
        blurb=(
            "Up to four appliances join one cluster: one management plane, "
            "one pool of names, and volumes that migrate between "
            "appliances without hosts noticing — 'scale-out': "
            + term("scale-out", "more controllers, not just more drives")
            + "."
        ),
        limits="Up to 4 appliances per cluster",
        region_ids=["interconnect", "embedded-a", "embedded-b"],
        options=[
            CatalogOption(
                id="cluster-single",
                name="Single appliance",
                summary="One appliance, still fully redundant inside.",
                details=L(
                    standard=(
                        "The starting point for most deployments. The dual-node "
                        "design already covers hardware failure; clustering "
                        "adds headroom, not basic availability. Every cluster "
                        "feature is present from day one, so growing later is "
                        "an addition, not a migration."
                    ),
                    novice=(
                        "Most installations begin with one appliance. It already "
                        "contains two controller nodes, so a hardware failure is "
                        "covered without a second appliance. Joining appliances into a "
                        "cluster adds room to grow. It is not needed just to stay "
                        "running. Every feature a cluster uses is already in place from "
                        "the first day. Growing later means adding an appliance, and "
                        "nothing has to be moved off the first one to do it."
                    ),
                    expert=(
                        "The usual start. Dual nodes already cover hardware failure; "
                        "clustering adds headroom, not availability. Cluster features "
                        "are present from day one, so growth is an addition, not a "
                        "migration."
                    ),
                ),
            ),
            CatalogOption(
                id="cluster-multi",
                name="Multi-appliance cluster (2–4)",
                summary="Scale out compute and capacity under one management plane.",
                details=L(
                    standard=(
                        "Additional appliances join over the mezzanine-port "
                        "cluster network. PowerStore Manager shows one system; "
                        "its resource balancer recommends placements and can "
                        "move volumes between appliances live. This is how you "
                        "grow past what one pair of controllers can do — and "
                        "how mixed generations coexist, since new appliances "
                        "can join an existing cluster."
                    ),
                    novice=(
                        "More appliances join through the network ports built into each "
                        "node, over a network that links the members of the cluster. "
                        "PowerStore Manager, the management screen, then shows all of "
                        "them as one system. It suggests which appliance each piece of "
                        "storage should live on, and it can move storage from one "
                        "appliance to another while the storage is in use. This is the "
                        "way to grow beyond what one pair of controllers can do. It is "
                        "also how old and new hardware work side by side, because a new "
                        "appliance can join a cluster that already exists."
                    ),
                    expert=(
                        "Appliances join over the mezzanine-port cluster network. "
                        "PowerStore Manager presents one system; the resource balancer "
                        "recommends placement and migrates volumes live. Growth past "
                        "one controller pair, and mixed generations in one cluster."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="io-modules",
        name="I/O modules",
        blurb=(
            "The hot-swap cards in each node's two rear slots set the "
            "array's front-end personality — which fabrics hosts connect "
            "over. The orange handles mark them field-serviceable with the "
            "array online."
        ),
        limits="2 slots per node · always installed in matching pairs across nodes",
        region_ids=["iomod-a1", "iomod-a2", "iomod-b1", "iomod-b2"],
        options=[
            CatalogOption(
                id="iomod-25gbe",
                name="4-port 25 GbE optical",
                summary="The Ethernet workhorse: iSCSI, NVMe-TCP, and file.",
                details=L(
                    standard=(
                        "Four SFP28 ports per module for iSCSI and NVMe-TCP "
                        "block traffic and NFS/SMB file traffic. 25 GbE is the "
                        "current datacenter default — the same cabling plant as "
                        "10 GbE with 2.5× the bandwidth. Modules are installed "
                        "in matching pairs across nodes so every host path "
                        "exists on both — that symmetry is what makes failover "
                        "invisible to hosts."
                    ),
                    novice=(
                        "Each module has four ports that take small plug-in optical "
                        "connectors of a type called SFP28. The ports run at 25 "
                        "gigabits per second. They carry two kinds of traffic. Block "
                        "traffic gives a server what looks like a raw disk, using the "
                        "iSCSI or NVMe-TCP methods. File traffic gives people shared "
                        "folders, using NFS or SMB. Today 25-gigabit Ethernet is the "
                        "normal choice in a data centre. It uses the same kind of "
                        "cabling as the older 10-gigabit kind and carries two and a "
                        "half times as much. Modules are always fitted as a matching "
                        "pair, one in each node, so every route a server can use exists "
                        "on both nodes. That is why a server does not notice when one "
                        "node hands over to the other."
                    ),
                    expert=(
                        "Four SFP28 ports for iSCSI, NVMe-TCP and NFS/SMB. Same cabling "
                        "plant as 10 GbE at 2.5x the bandwidth. Installed in matching "
                        "pairs across nodes so every host path exists on both, which "
                        "makes failover transparent."
                    ),
                ),
            ),
            CatalogOption(
                id="iomod-10gbaset",
                name="4-port 10GBASE-T",
                summary="Ethernet over copper RJ45 for existing cable plants.",
                details=(
                    "The same protocols over ordinary Cat6A copper. Chosen "
                    "where the switch layer is already 10GBASE-T or optics "
                    "budgets are tight; latency is marginally higher than "
                    "optical but rarely decisive."
                ),
            ),
            CatalogOption(
                id="iomod-100gbe",
                name="2-port 100 GbE QSFP",
                summary="Maximum Ethernet bandwidth per slot — the orange-handled module in Dell's photos.",
                details=(
                    "Two QSFP ports per module for NVMe-TCP and iSCSI at "
                    "100 Gb/s — the option for bandwidth-hungry analytics "
                    "or dense virtualization behind a modern spine-leaf "
                    "network. One of these is the module shown mid-service "
                    "in Dell's close-up photography."
                ),
            ),
            CatalogOption(
                id="iomod-32gfc",
                name="4-port 32 Gb Fibre Channel",
                summary="The classic SAN fabric: FC-SCSI and FC-NVMe.",
                details=L(
                    standard=(
                        "Four ports of 32 Gb Fibre Channel (also runs at 16 Gb), "
                        "the fastest FC option on this generation — 64 Gb FC "
                        "arrives with the later PowerStore Elite. It speaks both "
                        "traditional SCSI-over-FC and NVMe-over-FC on the same "
                        "port. The default in shops with an existing FC SAN — "
                        "dedicated fabric, lossless by design, and mature "
                        "multipathing on every OS."
                    ),
                    novice=(
                        "Fibre Channel is a kind of network built only for storage. "
                        "This module has four Fibre Channel ports that run at 32 "
                        "gigabits per second and can also run at 16. It is the fastest "
                        "Fibre Channel choice for this generation. The 64 gigabit speed "
                        "arrives with the later PowerStore Elite. Each port can carry "
                        "the older SCSI storage commands and the newer NVMe commands at "
                        "the same time. Companies that already have a Fibre Channel "
                        "storage network usually choose this module. That kind of "
                        "network is separate from everything else, is designed never to "
                        "drop data, and every operating system has well-proven support "
                        "for using several routes across it at once."
                    ),
                    expert=(
                        "Four 32 Gb FC ports (16 Gb capable), the fastest FC on this "
                        "generation; 64 Gb arrives with PowerStore Elite. FC-SCSI and "
                        "FC-NVMe on the same port. The default where an FC SAN exists: "
                        "dedicated, lossless, mature multipathing."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="mezzanine",
        name="Embedded module (mezzanine ports)",
        blurb=(
            "Each node's built-in 4-port card — connectivity that doesn't "
            "spend an I/O module slot. It carries host traffic and, in "
            "clusters, the intra-cluster network."
        ),
        limits="One embedded module per node, configured at ordering time",
        region_ids=["embedded-a", "embedded-b"],
        options=[
            CatalogOption(
                id="mezz-25gbe",
                name="4-port 25 GbE mezzanine",
                summary="Optical/DAC ports for host I/O and the cluster network.",
                details=L(
                    standard=(
                        "SFP28 ports usable for iSCSI, NVMe-TCP, NFS/SMB, and "
                        "— on multi-appliance systems — the cluster "
                        "interconnect between appliances. Keeping the cluster "
                        "network on the mezzanine leaves both I/O module slots "
                        "free for host-facing fabrics."
                    ),
                    novice=(
                        "These are the four network ports built into each node. They "
                        "take SFP28 connectors, which can be optical or a short direct "
                        "copper cable. They can carry storage traffic to servers, using "
                        "the iSCSI and NVMe-TCP methods, and shared folders, using NFS "
                        "and SMB. When several appliances are joined in a cluster, "
                        "these ports also carry the network that links them. Putting "
                        "that link on the built-in ports leaves both of the node's "
                        "plug-in module slots free for connections to servers."
                    ),
                    expert=(
                        "SFP28 for iSCSI, NVMe-TCP, NFS/SMB and, on multi-appliance "
                        "systems, the cluster interconnect, leaving both I/O module "
                        "slots for host-facing fabrics."
                    ),
                ),
            ),
            CatalogOption(
                id="mezz-10gbaset",
                name="4-port 10GBASE-T mezzanine",
                summary="The same embedded connectivity over RJ45 copper.",
                details=(
                    "Identical role over Cat6A. Common at edge sites where "
                    "the top-of-rack switching is copper and simplicity "
                    "beats raw bandwidth."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=(
            "Two hot-swap PSUs, one per node canister. Feed them from "
            "separate rails: the appliance rides through a full circuit "
            "outage on the surviving supply."
        ),
        limits="2 PSUs per appliance (one per node) · hot-swap",
        region_ids=["psu-a", "psu-b"],
        options=[
            CatalogOption(
                id="psu-platinum",
                name="Hot-swap PSU pair (1800 W or 2100 W)",
                summary="Redundant supplies sized for a fully loaded enclosure.",
                details=L(
                    standard=(
                        "Two redundant supplies, 1800 W or 2100 W each depending "
                        "on model (the 9200T takes only the 2100 W part, and the "
                        "1800 W part needs 200–240 V power). Dell's spec sheet "
                        "puts a fully populated 5200T at about 1.4 kW in typical "
                        "conditions, so the pair has headroom to spare. Replacing "
                        "one is an online operation — slide out, slide in — "
                        "with the array serving I/O throughout. There is no "
                        "PSU sizing exercise as on a server: the pair ships "
                        "matched to the chassis."
                    ),
                    novice=(
                        "The appliance has two power supplies, and either one can run "
                        "it alone. Each is rated at 1800 W or 2100 W, depending on the "
                        "model. The 9200T takes only the 2100 W supply, and the 1800 W "
                        "supply needs mains power at 200 to 240 volts. Dell's spec "
                        "sheet says a 5200T with every slot filled draws about 1.4 kW "
                        "in typical conditions, so the pair has power to spare. A "
                        "supply can be replaced while the system is running. One slides "
                        "out and the new one slides in, and the array keeps serving "
                        "data the whole time. A server buyer has to work out what size "
                        "of power supply to order. Here there is nothing to work out, "
                        "because the pair comes matched to the box."
                    ),
                    expert=(
                        "Redundant pair, 1800 W or 2100 W by model (9200T: 2100 W only; "
                        "1800 W needs 200-240 V). A fully populated 5200T draws about "
                        "1.4 kW typical per the spec sheet. Online replacement; no "
                        "sizing exercise, the pair ships matched."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="PowerStoreOS software & data services",
        blurb=(
            "Licensing is all-inclusive: every data service ships with the "
            "array, enabled by policy rather than purchase order. These "
            "are the ones that shape designs."
        ),
        limits="All-inclusive with the appliance; no per-feature licenses",
        region_ids=[],
        options=[
            CatalogOption(
                id="sw-data-reduction",
                name="Inline deduplication & compression",
                summary="Always-on data reduction, 5:1 guaranteed under Dell's program.",
                details=L(
                    standard=(
                        "Every write is deduplicated (identical blocks stored "
                        "once) and compressed before it reaches flash — "
                        "inline, not as a later cleanup pass, and with no off "
                        "switch. Dell's Future-Proof Program guarantees 5:1 "
                        "reduction on reducible data for this generation, and "
                        "the spec sheet's effective-capacity figures assume the "
                        "same 5:1 average. Already-compressed or encrypted data "
                        "will not reduce, guarantee or no."
                    ),
                    novice=(
                        "Every piece of data written to the array is squeezed down "
                        "before it reaches the flash drives, in two ways. Deduplication "
                        "notices when a block of data is identical to one already "
                        "stored and keeps only one copy. Compression packs what is left "
                        "into less space. Both happen as the data arrives, not in a "
                        "tidy-up later, and they cannot be turned off. Dell's "
                        "Future-Proof Program guarantees that data which can be reduced "
                        "will shrink to a fifth of its size, written as 5:1, on this "
                        "generation. The usable capacity figures on the spec sheet "
                        "assume that same average. Data that is already compressed or "
                        "encrypted will not shrink, whatever the guarantee says."
                    ),
                    expert=(
                        "Inline dedupe and compression on every write, no off switch. "
                        "Future-Proof guarantees 5:1 on reducible data for this "
                        "generation, and spec-sheet effective capacities assume it. "
                        "Compressed or encrypted data will not reduce."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-snapshots",
                name="Snapshots & thin clones",
                summary="Instant point-in-time copies that consume only changed blocks.",
                details=L(
                    standard=(
                        "Snapshots capture a volume at an instant by freezing "
                        "metadata pointers — creation is effectively free and "
                        "space grows only with change. Thin clones make a "
                        "snapshot writable: a full-size, independent-looking "
                        "copy of a production database for dev/test, in "
                        "seconds, at near-zero capacity."
                    ),
                    novice=(
                        "A snapshot is a record of exactly what a storage volume held "
                        "at one moment. The array makes one by freezing its internal "
                        "list of where each piece of data lives, without copying the "
                        "data. So a snapshot is made in an instant, and it uses extra "
                        "space only as the live data changes afterwards. A thin clone "
                        "turns a snapshot into something that can be written to. It "
                        "looks like a complete, separate copy of a production database "
                        "that developers and testers can use. It is ready in seconds, "
                        "and to begin with it takes up almost no space."
                    ),
                    expert=(
                        "Snapshots freeze metadata pointers: effectively free to "
                        "create, space grows only with change. Thin clones make a "
                        "snapshot writable: a full-size dev/test copy in seconds at "
                        "near-zero capacity."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-async-repl",
                name="Asynchronous replication",
                summary="Scheduled replication to another PowerStore for DR.",
                details=L(
                    standard=(
                        "Ships periodic deltas of a volume (or volume group) "
                        "to a partner array, typically at another site — RPOs "
                        "(recovery point objectives: how much data you can "
                        "afford to lose) of minutes. The replica can be tested "
                        "without breaking replication, which is how DR drills "
                        "should work."
                    ),
                    novice=(
                        "Replication keeps a second copy of the data on another "
                        "PowerStore, usually in a different building or city, in case "
                        "the first site is lost. Asynchronous means the copy is brought "
                        "up to date at intervals. Every so often, the array sends only "
                        "what has changed since the last time. How far behind the copy "
                        "is allowed to be is called the RPO, or recovery point "
                        "objective. It is the amount of recent data the business could "
                        "bear to lose, and here it is measured in minutes. The copy can "
                        "be tested without stopping replication, so a company can "
                        "rehearse a disaster without dropping its protection while it "
                        "does so."
                    ),
                    expert=(
                        "Periodic deltas of a volume or volume group to a partner "
                        "array, RPOs of minutes. The replica can be tested without "
                        "breaking replication."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-metro",
                name="Metro Volume (synchronous, active/active)",
                summary="The same volume live on two arrays at once — zero RPO.",
                details=L(
                    standard=(
                        "A Metro Volume exists on two PowerStore arrays "
                        "simultaneously; hosts see one volume with paths to "
                        "both sites and writes commit to both before "
                        "acknowledgement. An entire array — or site — can fail "
                        "with zero data loss and no host-side failover script. "
                        "Distance is bounded by latency (metro range, hence "
                        "the name)."
                    ),
                    novice=(
                        "A Metro Volume is one storage volume that lives on two "
                        "PowerStore arrays at the same time. The servers see a single "
                        "volume, with routes to both sites. Every write is stored on "
                        "both arrays before the server is told it is safe. That is what "
                        "synchronous means. Because both copies are always identical, "
                        "an entire array, or an entire site, can fail and no data is "
                        "lost. In the terms used for replication, the RPO (the amount "
                        "of recent data that may be lost) is zero. The servers carry on "
                        "using the other site without any special script being run. The "
                        "two sites cannot be too far apart, because waiting for a "
                        "distant array would slow every write. In practice they are "
                        "within one metropolitan area, which is where the name comes "
                        "from."
                    ),
                    expert=(
                        "One volume live on two arrays; hosts see paths to both and "
                        "writes commit to both before acknowledgement. An array or site "
                        "can fail with zero RPO and no host-side failover script. "
                        "Distance is bounded by latency."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-vvols",
                name="vVols 2.0 (VMware Virtual Volumes)",
                summary="Per-VM storage objects instead of shared datastore LUNs.",
                details=L(
                    standard=(
                        "With vVols, each virtual machine's disks are "
                        "individual objects on the array rather than files in "
                        "a shared datastore LUN. Array features — snapshots, "
                        "replication, QoS — then apply per VM, driven from "
                        "vCenter through policy. PowerStore's vVols "
                        "implementation is among the most complete, a legacy "
                        "of its tight VMware integration (the discontinued "
                        "X-models could even run ESXi and VMs directly on the "
                        "array, a mode called AppsON)."
                    ),
                    novice=(
                        "VMware is widely used software for running virtual machines. "
                        "The traditional way to store them is to give VMware one big "
                        "storage volume, called a LUN, and let it keep every virtual "
                        "machine's disks inside as files. With vVols (Virtual Volumes), "
                        "each virtual machine's disks are separate objects that the "
                        "array itself knows about. The array's features, such as "
                        "snapshots, replication and limits on how much storage speed "
                        "each one may use, can then be applied to one virtual machine "
                        "at a time. They are set by rules in vCenter, VMware's "
                        "management tool. PowerStore's support for vVols is among the "
                        "most complete, because it was built to work closely with "
                        "VMware. An earlier line, the X models, is no longer sold. It "
                        "could even run VMware's ESXi software and virtual machines on "
                        "the array itself, in a mode called AppsON."
                    ),
                    expert=(
                        "Per-VM objects on the array in place of files in a shared "
                        "datastore LUN, so snapshots, replication and QoS apply per VM "
                        "from vCenter policy. Among the most complete implementations; "
                        "the discontinued X models ran ESXi on the array (AppsON)."
                    ),
                ),
            ),
            CatalogOption(
                id="sw-security",
                name="Secure snapshots & ransomware detection",
                summary="Snapshots an attacker cannot delete, plus Dell Cyber Detect to find the clean one.",
                details=L(
                    standard=(
                        "PowerStoreOS includes immutable, secure snapshots: once "
                        "taken they cannot be changed or deleted before their "
                        "retention expires, so a known-good restore point "
                        "survives an attack. Detection is a separate product, "
                        "Dell Cyber Detect, which reads snapshot content to "
                        "find ransomware corruption; Dell announced it for "
                        "PowerStore in 2026 and states 99.99% accuracy, a "
                        "vendor figure. Not a substitute for host security — a "
                        "last line inside the storage layer."
                    ),
                    novice=(
                        "PowerStoreOS can take secure snapshots. A secure snapshot is a "
                        "saved copy of the data at one moment that nobody can change or "
                        "delete until a set period has passed. "
                        "If attackers get in, a clean copy to restore "
                        "from is still there. Finding out which copy is clean is the "
                        "job of a separate product, Dell Cyber Detect. It reads what is "
                        "inside the snapshots and looks for the damage that ransomware "
                        "leaves behind. Ransomware is malicious software that scrambles "
                        "data and demands payment to unscramble it. Dell announced "
                        "Cyber Detect for PowerStore in 2026 and states that it is "
                        "99.99% accurate, which is Dell's own figure. None of this "
                        "replaces security on the servers themselves. It is a last line "
                        "of defence inside the storage."
                    ),
                    expert=(
                        "Immutable secure snapshots cannot be changed or deleted before "
                        "retention expires. Detection is the separate Dell Cyber "
                        "Detect, announced for PowerStore in 2026, which reads snapshot "
                        "content for ransomware corruption (99.99% accuracy, vendor "
                        "figure). A last line, not a substitute for host security."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management & monitoring",
        blurb=(
            "The array is driven from PowerStore Manager on the dedicated "
            "management ports; everything it can do is also automatable "
            "over REST."
        ),
        limits="Cluster IP floats across both nodes' management ports",
        region_ids=["mgmt-a", "mgmt-b"],
        options=[
            CatalogOption(
                id="mgmt-manager",
                name="PowerStore Manager + REST API",
                summary="The built-in web UI and its API — no management server to install.",
                details=L(
                    standard=(
                        "Served from the appliance itself at the cluster IP: "
                        "provisioning, monitoring, upgrades, and support "
                        "tooling in one place, with every operation available "
                        "over REST. Day-2 work — grow a volume, take a "
                        "snapshot, add a host — is minutes in the UI or one "
                        "API call."
                    ),
                    novice=(
                        "PowerStore Manager is the web page used to run the array. The "
                        "appliance serves the page itself, at one network address "
                        "shared by the whole cluster, so there is no separate "
                        "management server to install. Creating storage, watching how "
                        "the system is doing, installing upgrades and getting support "
                        "are all done there. Everything the page can do can also be "
                        "done by a program, through an interface called a REST API. The "
                        "everyday jobs that come after the first setup take a few "
                        "minutes on the web page or one request from a program. "
                        "Examples are making a volume bigger, taking a snapshot and "
                        "adding a server."
                    ),
                    expert=(
                        "Served from the appliance at the cluster IP: provisioning, "
                        "monitoring, upgrades and support tooling, all available over "
                        "REST. Day-2 work is minutes in the UI or one API call."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-cloudiq",
                name="CloudIQ (now Dell AIOps)",
                summary="Dell's cloud monitoring: fleet health, capacity forecasting, anomaly alerts.",
                details=L(
                    standard=(
                        "The array phones telemetry home to Dell's cloud "
                        "service, which trends capacity, forecasts when you'll "
                        "run out, scores health, and alerts on anomalies "
                        "across your whole fleet. Read-only by design — "
                        "control stays on-prem."
                    ),
                    novice=(
                        "The array regularly sends measurements about itself to a "
                        "service that Dell runs in the cloud. The service tracks how "
                        "full the storage is getting and predicts when it will run out. "
                        "It gives the system a health score, and it raises an alert "
                        "when something looks unusual. It does this across every system "
                        "a company owns. By design, the service can only read. It "
                        "cannot change anything on the array, so control stays inside "
                        "the company's own buildings."
                    ),
                    expert=(
                        "Telemetry to Dell's cloud service: capacity trending and "
                        "forecasting, health scoring, anomaly alerts fleet-wide. "
                        "Read-only by design; control stays on-prem."
                    ),
                ),
            ),
            CatalogOption(
                id="mgmt-automation",
                name="Ansible / Terraform integration",
                summary="Supported modules and providers for infrastructure-as-code.",
                details=L(
                    standard=(
                        "Dell maintains Ansible collections and a Terraform "
                        "provider for PowerStore, so volumes, hosts, and "
                        "protection policies can live in the same pipelines "
                        "as the compute they serve — storage tickets become "
                        "pull requests."
                    ),
                    novice=(
                        "Ansible and Terraform are two widely used tools that set up "
                        "computer systems from written instructions kept in files, so "
                        "nobody has to click through screens. This approach is called "
                        "infrastructure as code. Dell maintains add-ons for both tools "
                        "that work with PowerStore. Storage volumes, the list of "
                        "servers and the rules for protecting data can then be "
                        "described in the same files, and pass through the same review "
                        "steps, as the servers they belong to. A request for storage "
                        "stops being a ticket sent to an administrator and becomes a "
                        "proposed change to a file."
                    ),
                    expert=(
                        "Dell-maintained Ansible collections and a Terraform provider "
                        "put volumes, hosts and protection policies in the same "
                        "pipelines as compute. Storage tickets become pull requests."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protection",
        name="Power-loss & node protection",
        blurb=(
            "The hardware that backs the array's core promise: an "
            "acknowledged write is never lost — not to a power cut, not "
            "to a dead controller."
        ),
        limits="1 BBU per node · vault is automatic and self-testing",
        region_ids=["bbu-a", "bbu-b"],
        options=[
            CatalogOption(
                id="prot-bbu",
                name="Battery backup units (vault power)",
                summary="Brief hold-up so the write cache can save itself on AC loss — not a UPS.",
                details=L(
                    standard=(
                        "Each node's BBU exists for one scenario: AC "
                        "disappears with dirty data in cache. The battery "
                        "powers the NVRAM drive slots and the node's management "
                        "controller just long enough for the NVRAM drives to "
                        "'vault' — copy their volatile contents into flash "
                        "inside the same drive — then the system powers off. "
                        "Dell says each BBU holds enough charge for several "
                        "back-to-back power failures. On power return the array "
                        "replays the vault and no acknowledged write is "
                        "missing. The power-on trace here shows a battery check "
                        "as the first gate; that sequencing is illustrative."
                    ),
                    novice=(
                        "Each node has a battery backup unit, or BBU, and it exists for "
                        "one situation: the mains power fails while there are new "
                        "writes that have not yet been stored for good. The battery "
                        "does not keep the array running. It powers the slots that hold "
                        "the NVRAM drives, and the node's small management computer, "
                        "for just long enough for the NVRAM drives to 'vault'. Vaulting "
                        "means each NVRAM drive copies what it holds in fast working "
                        "memory into permanent flash memory inside the same drive. Then "
                        "the system switches off. Dell says each battery holds enough "
                        "charge for several power failures one after another. When "
                        "power returns, the array reads the saved data back, and no "
                        "write that a server was told was safe is missing. The power-on "
                        "trace in this twin checks the battery as its very first step. "
                        "That order is an illustration."
                    ),
                    expert=(
                        "For AC loss with dirty cache: the BBU powers the NVRAM slots "
                        "and the node's management controller long enough for the NVRAM "
                        "drives to vault to their own flash, then the system powers "
                        "off. Charge for several back-to-back failures (Dell). The "
                        "vault replays on return. The trace's battery-first gate is "
                        "illustrative."
                    ),
                ),
            ),
            CatalogOption(
                id="prot-dual-node",
                name="Dual-node redundancy semantics",
                summary="A node reboot — planned or not — is not downtime.",
                details=L(
                    standard=(
                        "Because both nodes are active and every drive is "
                        "dual-ported, one node can fail, reboot, or be "
                        "replaced while its partner carries all host paths. "
                        "Software upgrades use this deliberately: one node "
                        "updates and reboots, hands back, then the other — "
                        "the array never stops serving. Hosts need correctly "
                        "configured multipathing to ride through, which is "
                        "the one thing the array can't do for you."
                    ),
                    novice=(
                        "Both controller nodes are working all the time, and every "
                        "drive has two connections, one to each node. So one node can "
                        "fail, restart or be replaced while the other carries all the "
                        "traffic from the servers. Software upgrades use this on "
                        "purpose. One node is updated and restarted. When it is back, "
                        "it takes its share of the work again, and then the other node "
                        "is updated. The array never stops serving data. There is one "
                        "thing the array cannot do for you. Each server has to be set "
                        "up correctly to use more than one route to the storage, a "
                        "feature called multipathing. Without it, the server cannot "
                        "switch to the route that is still working."
                    ),
                    expert=(
                        "Active/active nodes and dual-ported drives: a node can fail, "
                        "reboot or be replaced while its partner carries all host "
                        "paths. Upgrades roll node by node with I/O flowing. Correct "
                        "host multipathing is the one requirement the array cannot meet "
                        "for you."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack",
        name="Rack hardware",
        blurb="The unglamorous parts that make the 2U box a rack citizen.",
        limits="Per-appliance; expansion shelves rail separately",
        region_ids=[],
        options=[
            CatalogOption(
                id="rack-rails",
                name="Sliding rails",
                summary="Tool-less rails; nodes and PSUs service from the rear without unracking.",
                details=(
                    "Standard 19-inch rails. Note the service model: "
                    "drives swap from the front, and nodes, I/O modules, "
                    "and PSUs all swap from the rear — routine service "
                    "never requires pulling the enclosure out of the "
                    "rack."
                ),
            ),
            CatalogOption(
                id="rack-bezel",
                name="Front bezel",
                summary="The honeycomb face with status lighting; locks the drive bay.",
                details=(
                    "PowerStore's hexagon-pattern bezel covers the 25 "
                    "drive slots, carries the status LED bar, and locks — "
                    "casual physical access to hot-swap drives is a real "
                    "consideration in shared datacenter cages."
                ),
            ),
        ],
    ),
]
