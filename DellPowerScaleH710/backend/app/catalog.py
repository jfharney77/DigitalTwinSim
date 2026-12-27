"""Component catalog: what you choose when you buy an H710 or A310 chassis.

Every option is a row of Dell's two product pages (read 2026-12-05). The two
pages offer the same drives, the same cache SSDs, the same network ports and
the same software, so the catalog has one category where the products differ
(the node) and five where they do not. That lopsidedness is the lesson, and
``tests/test_catalog.py`` holds the drive arithmetic to the engine.

Categories map to the cluster regions in ``anatomy.py`` via ``region_ids``.
"""

from __future__ import annotations

from .engine import HDD_SIZES_TB, chassis_raw_tb, pool_spec
from .leveling import L
from .models import CatalogCategory, CatalogOption

_H = pool_spec("h710")
_A = pool_spec("a310")
_HDD_POOLS = ("h710", "a310")


def _capacity(tb: float) -> str:
    return f"{tb / 1000:g} PB" if tb >= 1000 else f"{tb:g} TB"


def _hdd_option(size: int) -> CatalogOption:
    raw = chassis_raw_tb(size)
    return CatalogOption(
        id=f"hdd-{size}tb",
        name=f"{size} TB hard drives",
        summary=f"Sixty {size} TB drives make a chassis of {_capacity(raw)} raw.",
        details=L(
            novice=(
                f"A chassis always holds sixty hard disks, fifteen for each of its "
                f"four nodes. With {size} terabyte disks that is 60 times {size}, "
                f"which is {raw:,.0f} terabytes of raw space ({_capacity(raw)}). "
                "Raw means before the cluster sets some aside to protect files "
                "against a failed disk or node. The H710 and the A310 are offered "
                "with this size, and the sum is the same for both."
            ),
            standard=(
                f"Sixty {size} TB drives, fifteen per node: 60 x {size} = "
                f"{raw:,.0f} TB raw per chassis, before protection overhead. Dell "
                "lists this size for both the H710 and the A310."
            ),
            expert=f"60 x {size} TB = {raw:,.0f} TB raw per chassis; both products.",
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="node-platform",
        name="Node platform",
        blurb=(
            "The one row where the two products differ: the computer in each "
            "node. Everything behind it is the same chassis."
        ),
        limits="4 nodes per chassis; 1 to 63 chassis and 4 to 252 nodes per cluster",
        region_ids=["pool-h710", "cpu-h710", "pool-a310", "cpu-a310"],
        options=[
            CatalogOption(
                id="h710",
                name="PowerScale H710 (hybrid)",
                summary=(
                    f"{_H['cores_per_node']} cores and {_H['memory_gb']} GB in front "
                    "of fifteen hard drives per node."
                ),
                details=L(
                    novice=(
                        "The H710 is the node Dell calls hybrid. Each node has one "
                        f"processor with {_H['cores_per_node']} cores (Dell lists an "
                        f"Intel 5416S) and {_H['memory_gb']} gigabytes of memory, in "
                        "front of fifteen hard disks. That is twice the cores and "
                        "twice the memory of the A310 on the same disks. More "
                        "computer per disk means the node can keep up with its "
                        "disks when files are read back often, so this is the pool "
                        "for data that is no longer new but is still in use."
                    ),
                    standard=(
                        "Dell's hybrid node. Per node: \"Singe Socket Intel 5416S "
                        f"(2GHz / 16C) 150W TDP\" [sic] and {_H['memory_gb']} GB, in "
                        "front of fifteen 3.5-inch drives. Twice the cores and "
                        "memory of the A310 on an identical chassis. In this twin's "
                        "model that is enough processor for the disks to be the "
                        "binding ceiling."
                    ),
                    expert=(
                        f"Intel 5416S, {_H['cores_per_node']} cores, "
                        f"{_H['memory_gb']} GB per node. Same chassis as the A310, "
                        "twice the compute per spindle."
                    ),
                ),
            ),
            CatalogOption(
                id="a310",
                name="PowerScale A310 (archive)",
                summary=(
                    f"{_A['cores_per_node']} cores and {_A['memory_gb']} GB in front "
                    "of the same fifteen hard drives per node."
                ),
                details=L(
                    novice=(
                        "The A310 is the node Dell calls archive. Each node has one "
                        f"processor with {_A['cores_per_node']} cores (Dell lists an "
                        f"Intel 3408U) and {_A['memory_gb']} gigabytes of memory, in "
                        "front of the same fifteen hard disks as an H710 node. It "
                        "holds exactly as much as an H710 chassis. It has half the "
                        "computer, so it costs less to build and reads back more "
                        "slowly when many disks are streaming at once. That suits "
                        "files that are kept for years and seldom opened."
                    ),
                    standard=(
                        "Dell's archive node. Per node: \"Single Socket Intel 3408U "
                        f"(1.8GHz, 8C)\" and {_A['memory_gb']} GB, in front of the "
                        "same fifteen drives. Capacity rows are identical to the "
                        "H710's. In this twin's model the processor, not the disks, "
                        "is the binding ceiling."
                    ),
                    expert=(
                        f"Intel 3408U, {_A['cores_per_node']} cores, "
                        f"{_A['memory_gb']} GB per node. Same capacity as the H710, "
                        "half the compute per spindle."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hdd-size",
        name="Hard drive size",
        blurb=(
            "Sixty 3.5-inch drives per chassis in either product. The size you "
            "pick sets the chassis capacity, and the list is the same for both."
        ),
        limits="60 drives per chassis, 15 per node; 120 TB to 1.4 PB raw per chassis",
        region_ids=[f"media-{p}" for p in _HDD_POOLS],
        options=[_hdd_option(size) for size in HDD_SIZES_TB],
    ),
    CatalogCategory(
        id="cache-ssd",
        name="Cache SSDs",
        blurb=(
            "One or two solid-state drives per node. Dell sets the count from "
            "the hard drive size and count, and offers the same four sizes on "
            "both products."
        ),
        limits="1 or 2 per node, determined by HDD size and count",
        region_ids=[f"cache-{p}" for p in _HDD_POOLS],
        options=[
            CatalogOption(
                id=f"cache-{slug}",
                name=f"{name} cache SSD",
                summary=f"A {name} solid-state drive in each node, beside its fifteen hard drives.",
                details=L(
                    novice=(
                        f"A {name} solid-state drive that sits in the node next to "
                        "its hard disks. Dell's page calls it a cache SSD and does "
                        "not say what it caches. Dell's SmartPools paper says OneFS "
                        "uses the SSDs of a new node pool as a read cache, called "
                        "L3 cache, unless an administrator chooses otherwise. A "
                        "read cache keeps recently used data on fast storage so "
                        "the hard disks are asked less often."
                    ),
                    standard=(
                        f"{name} per SSD. The product page states size and count "
                        "only. Per Dell's SmartPools paper, L3 cache is enabled by "
                        "default on a new node pool containing SSDs and then uses "
                        "all of that pool's SSDs."
                    ),
                    expert=f"{name}; use unstated on the page, L3 cache by OneFS default.",
                ),
            )
            for slug, name in (
                ("800gb", "800 GB"), ("1-6tb", "1.6 TB"), ("3-2tb", "3.2 TB"), ("7-68tb", "7.68 TB"),
            )
        ],
    ),
    CatalogCategory(
        id="front-end",
        name="Front-end network",
        blurb="The ports clients connect to. Two per node, the same choice on both products.",
        limits="2 ports per node",
        region_ids=[f"ceil-{p}" for p in _HDD_POOLS],
        options=[
            CatalogOption(
                id="fe-100gbe",
                name="2 x 100 GbE (QSFP28)",
                summary="Two 100-gigabit Ethernet ports per node for clients.",
                details=L(
                    novice=(
                        "Two network ports on each node, each able to carry 100 "
                        "gigabits a second, which is 12,500 megabytes a second. "
                        "Computers that use the storage connect here. This is what "
                        "the cluster in this twin uses. Fifteen hard disks cannot "
                        "fill ports this large, so the network is never the limit "
                        "on the two hard-disk pools."
                    ),
                    standard=(
                        "Dell: \"2 x 100 GbE (QSFP28)\" per node. 200 Gb/s is "
                        "25,000 MB/s a node, far above fifteen hard drives, so the "
                        "network ceiling never binds on these pools in the model."
                    ),
                    expert="2 x 100 GbE per node: 25,000 MB/s, never the binding ceiling here.",
                ),
            ),
            CatalogOption(
                id="fe-25gbe",
                name="2 x 25 GbE (SFP28)",
                summary="Two 25-gigabit Ethernet ports per node for clients.",
                details=L(
                    novice=(
                        "Two network ports on each node, each able to carry 25 "
                        "gigabits a second. Together that is 6,250 megabytes a "
                        "second for a node. It is the cheaper choice, and it is "
                        "still more than fifteen hard disks can stream in this "
                        "twin's model, so it would not slow the hard-disk pools."
                    ),
                    standard=(
                        "Dell: \"2 x 25GbE (SFP28)\" per node. 50 Gb/s is 6,250 "
                        "MB/s a node, still above the model's 3,000 MB/s of "
                        "fifteen hard drives."
                    ),
                    expert="2 x 25 GbE per node: 6,250 MB/s, still above the disk ceiling.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="back-end",
        name="Back-end network",
        blurb="The private network between nodes, which carries a file when it changes pool.",
        limits="2 links per node",
        region_ids=["interconnect"],
        options=[
            CatalogOption(
                id=slug,
                name=name,
                summary=f"{name} between the nodes of the cluster.",
                details=L(
                    novice=(
                        f"{name} on each node, used only for traffic between the "
                        "nodes of the cluster. When SmartPools moves a file to "
                        "another pool, the file's pieces cross this network. Dell "
                        "offers the same choice on the H710 and the A310. "
                        f"{extra}"
                    ),
                    standard=(
                        f"{name} per node, one of three back-end options Dell lists "
                        "identically for both products. A SmartPools restripe "
                        f"travels here. {extra}"
                    ),
                    expert=f"{name} per node; carries inter-pool restripes.",
                ),
            )
            for slug, name, extra in (
                ("be-infiniband", "2 x InfiniBand QDR", "InfiniBand is the older back-end technology for these clusters; Ethernet is the newer."),
                ("be-100gbe", "2 x 100 GbE (QSFP28)", "This is the larger of the two Ethernet choices."),
                ("be-25gbe", "2 x 25 GbE (SFP28)", "This is the smaller of the two Ethernet choices."),
            )
        ],
    ),
    CatalogCategory(
        id="software",
        name="OneFS and tiering",
        blurb=(
            "The same software on both products. The tiering feature is what "
            "makes two kinds of node one system."
        ),
        limits="OneFS 9.11.0.0 or later",
        region_ids=["namespace", "policy"],
        options=[
            CatalogOption(
                id="onefs",
                name="OneFS 9.11.0.0 or later",
                summary="The operating system on every node, forming one file system.",
                details=L(
                    novice=(
                        "OneFS is the software that runs on every PowerScale node "
                        "and joins the nodes into one cluster with one file "
                        "system. Both the H710 and the A310 need version 9.11.0.0 "
                        "or later, and Dell says upgrades do not interrupt "
                        "service. Because both kinds of node run the same OneFS "
                        "in the same cluster, a file on an A310 node is in the "
                        "same tree of folders as a file on an H710 node."
                    ),
                    standard=(
                        "Dell, on both pages: \"OneFS 9.11.0.0 or later. Upgrades "
                        "are non-disruptive.\" One file system over every node of "
                        "every pool is what lets a file change pool without "
                        "changing path."
                    ),
                    expert="OneFS 9.11.0.0 or later on both; one file system across pools.",
                ),
            ),
            CatalogOption(
                id="smartpools",
                name="SmartPools",
                summary="Policy-based tiering between node pools inside one cluster.",
                details=L(
                    novice=(
                        "SmartPools is the OneFS feature that moves files between "
                        "node pools by rule. An administrator writes rules such as "
                        "\"files not opened for six months go to the archive "
                        "pool\". A job, run every night by default, checks files "
                        "against the rules and moves the ones that match. The "
                        "file's address does not change and no pointer is left "
                        "behind, because the file never leaves the file system. "
                        "This is the feature the trace in this twin follows."
                    ),
                    standard=(
                        "Dell lists \"Policy-based automated tiering options "
                        "including SmartPools and CloudPools software\" on both "
                        "pages. File pool policies match on path, name, size and "
                        "timestamps, the job defaults to daily at 10 p.m., and the "
                        "move is a restripe with no stub (Dell's SmartPools "
                        "paper). The trace is one such policy acting on one file."
                    ),
                    expert="File pool policies between node pools; nightly job; restripe, no stub.",
                ),
            ),
            CatalogOption(
                id="access-time",
                name="Access time tracking",
                summary="A cluster setting, off by default, that records when each file was last read.",
                details=L(
                    novice=(
                        "A setting that makes the cluster write down when each file "
                        "was last read. A rule such as \"not opened for six "
                        "months\" depends on it, and OneFS arrives with it off. "
                        "An administrator turns it on and chooses how precise it "
                        "is. The usual precision is one day, meaning the record is "
                        "updated at most about once a day. It is not automatic "
                        "because it has a cost: reading a file then also means "
                        "writing to the file's records, and Dell warns that it may "
                        "affect performance. It records only reads made after it "
                        "is turned on."
                    ),
                    standard=(
                        "OneFS access time tracking, off by default. Set in File "
                        "System Settings, or with the efs.bam.atime_enabled and "
                        "efs.bam.atime_grace_period system controls; the precision "
                        "defaults to one day. The cost is extra metadata writes on "
                        "reads, which is why it is not automatic, and Dell's "
                        "guide notes it may affect cluster performance. It applies "
                        "going forward only. The trace's access-time rule needs it."
                    ),
                    expert=(
                        "atime tracking: off by default; efs.bam.atime_enabled, "
                        "grace period 1 day by default; extra metadata writes; not "
                        "retroactive."
                    ),
                ),
            ),
            CatalogOption(
                id="cloudpools",
                name="CloudPools",
                summary="Policy-based tiering from the cluster to cloud object storage.",
                details=L(
                    novice=(
                        "CloudPools is the other tiering option Dell lists for "
                        "both products. Where SmartPools moves a file between "
                        "pools inside the cluster, CloudPools sends a file's "
                        "contents out to a cloud storage service. This twin does "
                        "not model it. It is listed because Dell names it on the "
                        "product pages."
                    ),
                    standard=(
                        "Named with SmartPools on both product pages. It tiers "
                        "file data out of the cluster to cloud object storage. Not "
                        "modelled in this twin's trace."
                    ),
                    expert="Tiering to cloud object storage; listed by Dell, not modelled here.",
                ),
            ),
            CatalogOption(
                id="smartdedupe",
                name="SmartDedupe",
                summary="Optional data deduplication, listed on both product pages.",
                details=L(
                    novice=(
                        "SmartDedupe is an option that finds identical blocks of "
                        "data and stores them once. Dell's pages say it can cut "
                        "storage needs by up to 35 percent. How much it saves "
                        "depends on the data, and this twin does not model it."
                    ),
                    standard=(
                        "Dell, on both pages: SmartDedupe \"can reduce storage "
                        "requirements by up to 35 percent\". A vendor claim that "
                        "depends on the data; not modelled here."
                    ),
                    expert="Deduplication option; Dell claims up to 35 percent. Not modelled.",
                ),
            ),
        ],
    ),
]
