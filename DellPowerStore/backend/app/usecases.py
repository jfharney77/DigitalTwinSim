"""Worked use cases: what a PowerStore actually gets deployed for.

Each use case is a narrative plus a bill of materials whose category/option
ids must resolve against catalog.py (enforced in tests/test_catalog.py).
Written for a technically skilled reader new to storage arrays.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="vmware-consolidation",
        title="VMware storage consolidation",
        summary=(
            "One appliance as the storage backend for a vSphere cluster — "
            "per-VM storage via vVols, sub-millisecond NVMe latency, and "
            "optional zero-RPO stretching across two sites."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a vSphere cluster of a dozen ESXi hosts "
                    "running a few hundred mixed VMs — application servers, "
                    "middleware, a scatter of departmental databases — whose "
                    "storage today is spread across aging arrays and local "
                    "disks. The goal is one storage target with predictable "
                    "latency, per-VM manageability, and enough headroom that "
                    "nobody re-architects next year."
                ),
                novice=(
                    "The job is to provide storage for a group of a dozen servers "
                    "running VMware's vSphere software. Between them they run a few "
                    "hundred virtual machines of many kinds: application servers, "
                    "the software that connects applications to each other, and a "
                    "scattering of databases belonging to different departments. "
                    "Today their storage is spread over several ageing storage "
                    "systems and over disks inside the servers. The aim is one "
                    "place to keep all of it. It should respond at a steady, "
                    "predictable speed, it should be manageable one virtual machine "
                    "at a time, and it should have enough spare room that nobody "
                    "has to redesign it next year."
                ),
                expert=(
                    "A dozen ESXi hosts, a few hundred mixed VMs, storage spread "
                    "across aging arrays and local disks. Goal: one target with "
                    "predictable latency, per-VM manageability and headroom."
                ),
            ),
            L(
                standard=(
                    "Why PowerStore fits: the dual active/active nodes mean "
                    "an ESXi host always has two live paths to every "
                    "datastore, so a controller failure or an array software "
                    "upgrade is invisible to VMs. vVols 2.0 (VMware Virtual "
                    "Volumes) replaces shared datastore LUNs with per-VM "
                    "objects, so snapshots and replication apply to a single "
                    "VM from vCenter policy rather than to whole datastores. "
                    "Always-on inline deduplication and compression thrive on "
                    "VM images — hundreds of near-identical guest OS disks "
                    "routinely reduce well beyond the guaranteed 5:1 — and "
                    "the all-NVMe pool keeps latency flat as the estate "
                    "grows. If the cluster later outgrows one appliance, "
                    "scale-out clustering adds a second under the same "
                    "management plane and migrates volumes live."
                ),
                novice=(
                    "PowerStore fits for several reasons. Its two controller nodes "
                    "are both working all the time, so each server always has two "
                    "live routes to its storage. If a controller fails, or the "
                    "array's software is upgraded, the virtual machines do not "
                    "notice. A VMware feature called vVols (Virtual Volumes) lets "
                    "the array store each virtual machine as a separate object. The "
                    "older way is one big shared volume that holds all of them. "
                    "With vVols, a snapshot or a remote copy can be made of a "
                    "single virtual machine, set by a rule in VMware's management "
                    "tool, vCenter. The array always removes duplicate data and "
                    "compresses what is left as it arrives. That works very well "
                    "here, because hundreds of virtual machines hold nearly "
                    "identical copies of the same operating system. They often "
                    "shrink by much more than the five-to-one that Dell guarantees. "
                    "Every drive is fast NVMe flash, so response times stay steady "
                    "as more virtual machines are added. If the servers later "
                    "outgrow one appliance, a second can join it. The two are run "
                    "from one management screen, and storage can be moved between "
                    "them while it is in use."
                ),
                expert=(
                    "Active/active nodes give every ESXi host two live paths, so "
                    "controller failure and NDU are invisible to VMs. vVols 2.0 "
                    "makes snapshots and replication per-VM from vCenter policy. "
                    "Inline reduction thrives on near-identical guest OS disks, "
                    "often beyond the guaranteed 5:1; all-NVMe keeps latency flat. "
                    "Scale-out adds a second appliance under one management plane "
                    "with live migration."
                ),
            ),
            L(
                standard=(
                    "Day to day: provisioning happens from vCenter (through "
                    "the vVols policy engine) or PowerStore Manager, and "
                    "capacity forecasting comes from CloudIQ, which trends "
                    "the fleet and warns months ahead of exhaustion. Where "
                    "the business demands zero data loss, a Metro Volume "
                    "pairs this appliance with a twin at a second site — "
                    "both arrays serve the same volumes live, and losing an "
                    "entire room moves nothing but path traffic. OS upgrades "
                    "roll node by node with I/O flowing throughout; the "
                    "operational cost of ownership is one web UI and the "
                    "occasional firmware click."
                ),
                novice=(
                    "Day to day there is little to do. New storage is created from "
                    "vCenter, VMware's management tool, through its vVols rules, or "
                    "from PowerStore Manager. Dell's cloud service CloudIQ watches "
                    "how full all the company's systems are getting and warns "
                    "months before the space runs out. Where the business cannot "
                    "accept losing any data at all, a Metro Volume pairs this "
                    "appliance with an identical one at a second site. Both arrays "
                    "serve the same volumes at the same time. If an entire room is "
                    "lost, nothing has to move. The servers simply send their "
                    "traffic down the routes to the other site. Upgrades to the "
                    "array's software are applied to one node and then the other, "
                    "and data keeps flowing throughout. The cost of running it is "
                    "one web page and the occasional click to install new firmware."
                ),
                expert=(
                    "Provisioning from vCenter (vVols policy) or PowerStore "
                    "Manager; CloudIQ forecasts capacity months ahead. For zero RPO "
                    "a Metro Volume pairs the appliance with a twin at a second "
                    "site, both live. Upgrades roll node by node with I/O flowing."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="models",
                option_id="model-5200t",
                qty=1,
                rationale=(
                    "Consolidating a few hundred VMs wants the performance "
                    "tier: high core counts keep inline data reduction "
                    "free even at peak IOPS."
                ),
            ),
            UseCaseItem(
                category_id="drives",
                option_id="drive-7_68tb",
                qty=12,
                rationale=(
                    "~92 TB raw → roughly 370 TB effective: about four times "
                    "raw, the ratio Dell's spec sheet implies once 5:1 "
                    "reduction is offset by drive-failure protection "
                    "(illustrative); "
                    "nine empty slots left for growth before any shelf is "
                    "needed."
                ),
            ),
            UseCaseItem(
                category_id="io-modules",
                option_id="iomod-32gfc",
                qty=4,
                rationale=(
                    "The shop runs an existing FC SAN; matching 32 Gb FC "
                    "modules in both nodes give every host four redundant "
                    "fabric paths (FC-NVMe capable for later)."
                ),
            ),
            UseCaseItem(
                category_id="mezzanine",
                option_id="mezz-25gbe",
                qty=2,
                rationale=(
                    "Embedded 25 GbE carries NAS/file odds-and-ends and "
                    "stands ready as the cluster network if a second "
                    "appliance arrives."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-vvols",
                qty=1,
                rationale=(
                    "Per-VM storage policy from vCenter is the point of "
                    "the design; included in the all-inclusive license."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-metro",
                qty=1,
                rationale=(
                    "Optional second phase: stretch the critical volume "
                    "group across the two machine rooms for zero RPO."
                ),
            ),
            UseCaseItem(
                category_id="management",
                option_id="mgmt-cloudiq",
                qty=1,
                rationale=(
                    "Capacity forecasting and fleet health without "
                    "standing up any monitoring infrastructure."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Effective capacity", value="~370 TB from 12 drives (illustrative)"),
            Stat(label="Host paths per volume", value="4 (2 per node)"),
            Stat(label="Controller failover", value="Seconds · invisible to VMs"),
            Stat(label="RPO with Metro", value="Zero"),
        ],
    ),
    UseCase(
        id="sql-databases",
        title="Database consolidation (OLTP + dev/test)",
        summary=(
            "The flagship tier serving production SQL over NVMe-oF, with "
            "thin clones turning full-size dev/test refreshes into "
            "seconds-long, near-zero-capacity operations."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a portfolio of SQL Server and PostgreSQL "
                    "instances — a handful of latency-critical OLTP databases "
                    "and a long tail of dev, test, and staging copies that "
                    "developers refresh from production weekly. The pain is "
                    "classic: production wants consistent sub-millisecond "
                    "writes; the copies consume five times production's "
                    "capacity and a weekend of DBA time per refresh."
                ),
                novice=(
                    "The job is to store a collection of databases running on SQL "
                    "Server and PostgreSQL. A few of them record live business "
                    "transactions and must answer without delay. This kind of work "
                    "is called OLTP, online transaction processing. Around them is "
                    "a long tail of copies used for development, testing and final "
                    "checks before release, and the developers replace these copies "
                    "with fresh ones from the live databases every week. The "
                    "trouble is a familiar one. The live databases need every write "
                    "to finish in under a thousandth of a second, every time. The "
                    "copies take up five times as much space as the live data, and "
                    "each refresh costs a database administrator a weekend."
                ),
                expert=(
                    "SQL Server and PostgreSQL: a few latency-critical OLTP "
                    "databases and a long tail of dev, test and staging copies "
                    "refreshed weekly. Production wants consistent sub-millisecond "
                    "writes; the copies consume 5x production's capacity and a DBA "
                    "weekend per refresh."
                ),
            ),
            L(
                standard=(
                    "Why PowerStore fits: the 9200T's NVRAM-fronted write "
                    "path acknowledges transaction-log writes from mirrored "
                    "NVMe NVRAM — the flat write latency OLTP lives on — and "
                    "NVMe-oF (NVMe-over-Fabrics, here NVMe over TCP on 100 "
                    "GbE) carries that latency to the hosts without SCSI "
                    "translation overhead. The copy problem collapses into "
                    "thin clones: a clone of a multi-terabyte production "
                    "volume is created from a snapshot in seconds and "
                    "consumes only the blocks dev/test actually changes. "
                    "Inline data reduction then deduplicates whatever the "
                    "clones share anyway."
                ),
                novice=(
                    "PowerStore fits because of how the top model, the 9200T, "
                    "handles a write. A database first records each change in a "
                    "log. The array confirms each log write as soon as it is on a "
                    "mirrored pair of NVRAM drives, fast drives that do not lose "
                    "their contents if the power fails. That gives the steady, "
                    "quick writes that live transaction databases depend on. The "
                    "servers connect using NVMe-oF (NVMe over Fabrics), which here "
                    "means NVMe storage commands sent over a 100-gigabit Ethernet "
                    "network. That carries the speed all the way to the servers, "
                    "without the cost of translating to and from the older SCSI "
                    "commands. The problem of the copies is solved by thin clones. "
                    "A clone of a live volume holding several terabytes is made "
                    "from a snapshot in seconds. It takes up only as much space as "
                    "the developers and testers actually change. On top of that, "
                    "the array stores only once whatever data the clones still have "
                    "in common."
                ),
                expert=(
                    "The 9200T acknowledges transaction-log writes from mirrored "
                    "NVMe NVRAM, the flat write latency OLTP needs, and NVMe/TCP on "
                    "100 GbE carries it to hosts without SCSI translation. Thin "
                    "clones of multi-terabyte volumes take seconds and consume only "
                    "changed blocks; inline reduction deduplicates the rest."
                ),
            ),
            L(
                standard=(
                    "Day to day: refreshes become an Ansible job — snapshot "
                    "production, re-clone the dev volumes, rescan the hosts "
                    "— minutes, no DBA weekend. Asynchronous replication "
                    "ships the production volume group to a DR-site "
                    "PowerStore on a 15-minute RPO, and DR tests run against "
                    "a clone of the replica without ever pausing "
                    "replication. Secure snapshots in PowerStoreOS cannot be "
                    "deleted before their retention expires, which leaves "
                    "restore points of last resort; Dell Cyber Detect, "
                    "announced for PowerStore in 2026, is the separate product "
                    "that scans them for ransomware corruption."
                ),
                novice=(
                    "Day to day, refreshing the copies becomes a job run by the "
                    "automation tool Ansible. It takes a snapshot of the live data, "
                    "makes new clones for the developers, and tells the servers to "
                    "look again at their storage. That takes minutes, and no "
                    "administrator gives up a weekend. Asynchronous replication "
                    "sends the live volumes to a PowerStore at a disaster-recovery "
                    "site, so that the copy there is never more than 15 minutes "
                    "behind. A disaster test runs against a clone of that remote "
                    "copy, so replication never has to pause. PowerStoreOS can take "
                    "secure snapshots, which cannot be deleted until a set period "
                    "has passed. They are a last resort to restore from. Dell Cyber "
                    "Detect, announced for PowerStore in 2026, is the separate "
                    "product that checks those snapshots for damage done by "
                    "ransomware."
                ),
                expert=(
                    "Refresh is an Ansible job: snapshot, re-clone, rescan, in "
                    "minutes. Async replication ships the production volume group "
                    "to DR on a 15-minute RPO, and DR tests run on a clone of the "
                    "replica. Secure snapshots are undeletable until retention "
                    "expires; Dell Cyber Detect (2026) is the separate scanner."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="models",
                option_id="model-9200t",
                qty=1,
                rationale=(
                    "OLTP consolidation is exactly what the top tier's "
                    "cores, DRAM, and quad NVRAM are for."
                ),
            ),
            UseCaseItem(
                category_id="drives",
                option_id="drive-3_84tb",
                qty=18,
                rationale=(
                    "Many mid-size drives over few large ones: rebuilds "
                    "spread wider and per-TB performance stays high for "
                    "small-block database I/O."
                ),
            ),
            UseCaseItem(
                category_id="io-modules",
                option_id="iomod-100gbe",
                qty=4,
                rationale=(
                    "NVMe-TCP at 100 GbE in matching pairs across nodes — "
                    "fabric bandwidth stops being the variable in query "
                    "latency."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-snapshots",
                qty=1,
                rationale=(
                    "Thin clones are the dev/test refresh mechanism — the "
                    "capacity and time win that pays for the array."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-async-repl",
                qty=1,
                rationale="15-minute-RPO replication of production to the DR site.",
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-security",
                qty=1,
                rationale=(
                    "Databases are the ransomware target; secure "
                    "snapshots give a restore point the attacker can't "
                    "encrypt."
                ),
            ),
            UseCaseItem(
                category_id="management",
                option_id="mgmt-automation",
                qty=1,
                rationale=(
                    "The snapshot→clone→rescan refresh pipeline lives in "
                    "Ansible next to the app code."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Log-write latency", value="Sub-ms via mirrored NVRAM"),
            Stat(label="Dev/test refresh", value="Weekend → minutes"),
            Stat(label="Copy capacity", value="Near-zero (thin clones)"),
            Stat(label="DR posture", value="15-min RPO · testable replicas"),
        ],
    ),
    UseCase(
        id="edge-file",
        title="Edge site: block + file from one box",
        summary=(
            "A unified 1200T at a branch site serving iSCSI to the local "
            "hypervisors and SMB/NFS to users — one appliance instead of "
            "an array plus a filer — replicating back to the core."
        ),
        narrative=[
            L(
                standard=(
                    "The workload: a manufacturing site with a small "
                    "virtualization cluster (a dozen production VMs), a CAD "
                    "file share for engineering, and a compliance requirement "
                    "that site data lands back at headquarters nightly. "
                    "There is no storage administrator on site — whatever "
                    "gets racked must run itself."
                ),
                novice=(
                    "The job is storage for a factory site. The site has a small "
                    "group of servers running about a dozen virtual machines that "
                    "the factory depends on. Its engineers have a shared folder of "
                    "design files from their CAD (computer-aided design) software. "
                    "A compliance rule also says the site's data must be copied "
                    "back to head office every night. Nobody at the site looks "
                    "after storage. Whatever is installed in the rack has to run "
                    "itself."
                ),
                expert=(
                    "A manufacturing site: a dozen production VMs, an engineering "
                    "CAD share and a compliance requirement for nightly copies to "
                    "headquarters. No storage administrator on site."
                ),
            ),
            L(
                standard=(
                    "Why PowerStore fits: the T-series is unified, so the "
                    "same two nodes serve iSCSI block volumes to the "
                    "hypervisors and SMB/NFS shares to users — no separate "
                    "NAS filer to buy, power, or patch. The 1200T tier "
                    "matches the modest load while keeping every availability "
                    "property of the bigger tiers: dual active/active nodes, "
                    "vaulted write cache, online upgrades. Data reduction is "
                    "the same always-on engine, and CAD data — many "
                    "revisions of similar files — deduplicates well."
                ),
                novice=(
                    "PowerStore fits because the T-series models are unified, which "
                    "means one box provides both kinds of storage. The same two "
                    "controller nodes give the servers block storage, which looks "
                    "to a server like a raw disk, using the iSCSI method. They also "
                    "give people shared folders, using the SMB and NFS methods. "
                    "There is no separate file server, often called a NAS filer, to "
                    "buy, power and keep updated. The 1200T model is the right size "
                    "for the modest amount of work. It still has everything that "
                    "keeps the larger models running through a failure: two nodes "
                    "that are both always working, a write store that saves itself "
                    "if the power fails, and software upgrades without downtime. It "
                    "squeezes data down in the same always-on way. CAD data shrinks "
                    "well, because it holds many versions of very similar files."
                ),
                expert=(
                    "Unified T-series: the same two nodes serve iSCSI to the "
                    "hypervisors and SMB/NFS to users, with no separate filer. The "
                    "1200T matches the load and keeps active/active nodes, vaulted "
                    "write cache and online upgrades. CAD revisions deduplicate "
                    "well."
                ),
            ),
            L(
                standard=(
                    "Day to day: there isn't much, which is the point. "
                    "Asynchronous replication ships both the VM volumes and "
                    "the file systems to the headquarters cluster overnight; "
                    "CloudIQ watches health and capacity from the cloud, so "
                    "the central team sees a failing drive before anyone on "
                    "site does, and Dell dispatches the part. Drives, PSUs, "
                    "I/O modules, and even whole nodes swap in the field "
                    "with the array online — the only local skill required "
                    "is matching an orange handle to a picture."
                ),
                novice=(
                    "Day to day there is very little to do, and that is the point. "
                    "Overnight, replication sends both the virtual machines' "
                    "storage and the shared folders to the cluster at head office. "
                    "Dell's cloud service CloudIQ watches the system's health and "
                    "how full it is. The central team sees a failing drive before "
                    "anyone at the site does, and Dell sends out the replacement "
                    "part. Drives, power supplies, plug-in network modules and even "
                    "whole controller nodes can be replaced on site while the array "
                    "keeps running. The only skill needed locally is to match an "
                    "orange handle to the one in a picture."
                ),
                expert=(
                    "Async replication ships VM volumes and file systems to "
                    "headquarters overnight; CloudIQ surfaces a failing drive to "
                    "the central team and Dell dispatches the part. Drives, PSUs, "
                    "I/O modules and nodes are field-replaceable online."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="models",
                option_id="model-1200t",
                qty=1,
                rationale=(
                    "The mainstream tier fits a branch: full availability "
                    "story, sized for a dozen VMs plus file."
                ),
            ),
            UseCaseItem(
                category_id="drives",
                option_id="drive-3_84tb",
                qty=8,
                rationale=(
                    "~31 TB raw, roughly 120 TB effective at about four "
                    "times raw (illustrative), covers VMs "
                    "plus the CAD share with 13 slots of growth room."
                ),
            ),
            UseCaseItem(
                category_id="mezzanine",
                option_id="mezz-10gbaset",
                qty=2,
                rationale=(
                    "The site's switching is copper; embedded 10GBASE-T "
                    "carries iSCSI and SMB/NFS without optics."
                ),
            ),
            UseCaseItem(
                category_id="io-modules",
                option_id="iomod-25gbe",
                qty=2,
                rationale=(
                    "One matching pair of 25 GbE modules as the dedicated "
                    "replication path back to the core (second slot per "
                    "node left empty for growth)."
                ),
            ),
            UseCaseItem(
                category_id="software",
                option_id="sw-async-repl",
                qty=1,
                rationale="The nightly compliance copy to headquarters.",
            ),
            UseCaseItem(
                category_id="management",
                option_id="mgmt-cloudiq",
                qty=1,
                rationale=(
                    "Remote health and capacity monitoring for a site "
                    "with no storage admin."
                ),
            ),
            UseCaseItem(
                category_id="rack",
                option_id="rack-bezel",
                qty=1,
                rationale=(
                    "The rack sits in a shared site closet — the locking "
                    "bezel keeps hot-swap drives honest."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Boxes on site", value="1 (block + file unified)"),
            Stat(label="Effective capacity", value="~120 TB from 8 drives (illustrative)"),
            Stat(label="On-site storage admin", value="None required"),
            Stat(label="Compliance copy", value="Nightly async to core"),
        ],
    ),
]
