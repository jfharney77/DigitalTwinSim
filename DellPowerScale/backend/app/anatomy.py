"""Cluster anatomy data: a PowerScale cluster, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over rack accuracy (project scope
guardrail).

The drawing is organized to make a refusal visible. A band of six
identical nodes runs across the middle, each with its own drives; the
multi-protocol access layer sits above; the back-end interconnect and
management sit below. And between the protocols and the nodes, drawn as
one continuous shape spanning every node, is the namespace — the single
file system. It is deliberately the only region in the map whose extent
crosses all the node boundaries, and ``tests/test_anatomy.py`` pins it
that way: everything else belongs to a node or sits in a band, and the
namespace is the one thing that refuses to be partitioned.

Six nodes are drawn; the trace lights four at first and all six after the
expansion. A real cluster runs from three nodes to 252, and the namespace
is one file system at every size in between.
"""

from __future__ import annotations

from twinkit.glossary import term
from .leveling import L
from .models import ClusterAnatomy, ClusterRegion, SourceLink, Stat, Photo

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_POWERSCALE_F600_NODES = Photo(
    url="/photos/powerscale-f600-nodes-1600.webp",
    caption="Three Dell PowerScale F600 all-flash nodes racked as one cluster. Each 1U node holds its own NVMe drives behind the bezel; the twin draws six such nodes.",
    credit="Btrs · CC BY-SA 4.0 · Wikimedia Commons",
)

_NODE_DESC = (
    L(
        standard=(
            "A PowerScale node: an ordinary-looking box carrying compute, memory, "
            "networking, and drives, running OneFS — the operating system that "
            "joins every node into one cluster presenting one file system. Every "
            "node in the band is identical in role: it holds stripes of every "
            "file, answers clients over every protocol, and takes part in every "
            "repair. None is a controller, none is a head, and none is a spare. "
            "Adding one grows the single namespace and adds performance at the "
            "same time, which is why the cluster's shape can change while it is "
            "running. Nodes five and six are drawn dark at first — the trace "
            "lights them when they join."
        ),
        novice=(
            "This is a PowerScale node. It looks like an ordinary server, "
            "with processors, memory, network connections and drives. It "
            "runs OneFS, the operating system that joins every node into "
            "one cluster with one file system. Every node in this row does "
            "the same job. It holds pieces of every file. It answers the "
            "computers that use the storage, over every protocol. And it "
            "takes part in every repair. None of them is a controller in "
            "charge of the others. None is a front-end machine (a head). "
            "None is a spare waiting to be used. Adding a node makes the "
            "single file system bigger and makes the cluster faster at the "
            "same time. That is why the cluster can change shape while it "
            "is running. Nodes five and six are drawn dark to begin with, "
            "and the trace lights them when they join."
        ),
        expert=(
            "A PowerScale node: compute, memory, networking and drives "
            "running OneFS. Roles are identical: each holds stripes of "
            "every file, serves every protocol and joins every repair. No "
            "controller, head or spare. Adding one grows namespace and "
            "performance together, online. Nodes five and six start dark "
            "and light when they join."
        ),
    )
)

_MEDIA_DESC = (
    L(
        standard=(
            (
                "The drives inside one node — all-flash, hybrid, or "
                "high-density archive disk depending on the node tier. What "
                "they are *not* is a RAID group: protection in OneFS is "
                "applied per file, across nodes, with erasure coding — "
                + term("erasure coding", "mathematical parity from which a lost stripe can be recomputed")
                + " — so these drives hold fragments of every file in the "
                "cluster rather than whole files of their own. A drive "
                "failure here is repaired by the whole cluster, not by a "
                "partner disk."
            )
        ),
        novice=(
            "These are the drives inside one node. Depending on the kind of "
            "node they are all flash, a mixture of disk and flash, or hard "
            "disks packed in for archive use. What they are not is a RAID "
            "group, the usual arrangement in which a set of disks in one "
            "box protect one another. In OneFS, protection is applied to "
            "each file, across nodes. It uses erasure coding, which stores "
            "extra calculated data (parity) from which a lost piece can be "
            "worked out again. So these drives do not hold whole files of "
            "their own. They hold fragments of every file in the cluster. "
            "When a drive here fails, the whole cluster repairs the loss. "
            "It is not left to a partner disk."
        ),
        expert=(
            "One node's drives: all-flash, hybrid or archive disk by tier. "
            "Not a RAID group: OneFS protects per file, across nodes, with "
            "erasure coding, so these hold fragments of every file. A drive "
            "failure is repaired by the whole cluster."
        ),
    )
)

_NODE_X = [2.0, 18.0, 34.0, 50.0, 66.0, 82.0]


def _node(idx: int, x0: float) -> ClusterRegion:
    return ClusterRegion(
        id=f"node-{idx}", photo=PHOTO_POWERSCALE_F600_NODES, kind="node", label=f"Node {idx}",
        x=x0, y=22, w=13, h=16, description=_NODE_DESC,
    )


def _media(idx: int, x0: float) -> ClusterRegion:
    return ClusterRegion(
        id=f"media-{idx}", kind="media", label=f"Drives {idx}",
        x=x0, y=40, w=13, h=6, description=_MEDIA_DESC,
    )


ANATOMY = ClusterAnatomy(
    id="powerscale",
    name="Dell PowerScale — scale-out NAS cluster",
    vendor="Dell Technologies",
    form_factor="Scale-out network-attached storage over an internal fabric",
    generation="PowerScale OneFS — one file system, one volume, one namespace",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a group of storage machines, called nodes, that "
            "together present a single enormous shared folder to the "
            "network. Most storage systems make you divide space up front "
            "into fixed containers called volumes — you guess how big each "
            "one should be, and when a guess turns out wrong, someone has "
            "to move data between containers, which means planned downtime "
            "and a lot of coordination. This system never divides the "
            "space at all. The software on every node, called OneFS, "
            "spreads every file in small pieces across all the machines, "
            "and everyone sees one shared space no matter which machine "
            "they connect to or what kind of computer they use — Linux, "
            "Windows, web tools, and analytics platforms all reach the "
            "same files. When the space starts to fill up, you plug in "
            "another node, and the shared space simply gets bigger while "
            "everyone keeps working. The wide bar in the picture that "
            "stretches across every machine is that shared space. It is "
            "drawn as one unbroken shape on purpose: it is the only thing "
            "here that cannot be split up, and that is the whole idea."
        ),
        plain=(
            "PowerScale is scale-out network-attached storage: a cluster "
            "of nodes, each with its own compute, network, and drives, "
            "presenting one file system to everything that connects. Most "
            "NAS makes you carve capacity into fixed volumes before you "
            "know what you will need, and then pays for the wrong guesses "
            "with migrations and maintenance windows. OneFS, the operating "
            "system every node runs, refuses to carve: every file is "
            "striped across all the nodes with parity-based protection, "
            "and clients on NFS, SMB, S3, or HDFS all see the same single "
            "namespace through any node. When capacity runs short you add "
            "a node; the one file system becomes larger and the cluster "
            "redistributes data onto the new hardware while clients keep "
            "reading. The continuous bar spanning every node in this "
            "diagram is the namespace, and it is deliberately the only "
            "region drawn across all the node boundaries — the one thing "
            "in the picture that refuses to be partitioned."
        ),
        standard=(
            "PowerScale is Dell's scale-out network-attached storage: a "
            "cluster of nodes — each contributing compute, memory, "
            "networking, and drives — joined by OneFS, the operating "
            "system that presents them as one file system, one volume, "
            "one namespace. Conventional NAS partitions capacity into "
            "volumes sized against a guess, then spends its life paying "
            "for the guesses: one container 95% full while another sits "
            "empty, and every correction a migration with a maintenance "
            "window. OneFS declines to partition. Files are striped "
            "across every node with erasure coding, clients reach the "
            "same data over NFS, SMB, S3, and HDFS through any node, and "
            "growth is a node joining the cluster — the single namespace "
            "becomes larger and AutoBalance redistributes data onto the "
            "new hardware while clients keep reading. The map makes the "
            "refusal visible: the namespace is the continuous bar "
            "spanning all six nodes, and it is pinned by the tests as the "
            "only region whose extent crosses every node boundary. Its "
            "sibling twin in this repo is DellPowerFlex — that one "
            "removed the controller from block storage; this one removed "
            "the volume from file storage. Six nodes are drawn; the "
            "layout is a stylized mental model."
        ),
        technical=(
            "Scale-out NAS: OneFS joins 3–252 nodes into a single file "
            "system and namespace, striping every file across the cluster "
            "with per-file erasure coding rather than device-level RAID. "
            "Multi-protocol access — NFS, SMB, S3, HDFS — to the same "
            "data through any node; no protocol heads. Expansion is "
            "node-join: capacity and performance scale together, the "
            "namespace grows in place, and AutoBalance restripes onto new "
            "hardware under live load. No volume layer exists, so the "
            "migration and reprovisioning costs of conventional NAS have "
            "no object to attach to. The namespace bar spans every node "
            "in the diagram and is the only region that does — the "
            "geometry states the invariant. Sibling refusal: PowerFlex "
            "deletes the controller, OneFS deletes the volume."
        ),
        expert=(
            "OneFS scale-out NAS, 3–252 nodes: one namespace, per-file "
            "erasure coding, symmetric multi-protocol access (NFS/SMB/S3/"
            "HDFS) via any node. Node-join expansion; AutoBalance "
            "restripes live. No volume layer, hence no migration surface. "
            "Namespace drawn as the sole region spanning all nodes. "
            "PowerFlex deletes the controller; this deletes the volume."
        ),
    ),
    regions=[
        ClusterRegion(
            id="proto-nfs", kind="protocol", label="NFS",
            x=2, y=2, w=22, h=6,
            description=(
                L(
                    standard=(
                        (
                            "The Network File System — "
                            + term("NFS", "the file protocol Unix and Linux clients mount")
                            + ". On PowerScale it is served by every node at once: a client "
                            "can mount the namespace through any node and see the same "
                            "single file system, and a cluster-wide address pool spreads "
                            "client connections across the nodes automatically. There is "
                            "no NFS head to size, upgrade, or fail over — the whole "
                            "cluster is the NFS server."
                        )
                    ),
                    novice=(
                        "NFS, the Network File System, is the way Unix and Linux "
                        "computers attach shared folders over a network. On PowerScale, "
                        "every node serves it at the same time. A computer can attach "
                        "the file system through any node and it sees the same single "
                        "file system. A pool of network addresses shared by the whole "
                        "cluster spreads the connecting computers across the nodes "
                        "automatically. Ordinary file storage has one machine at the "
                        "front, called a head, that serves NFS, and it has to be sized, "
                        "upgraded and backed up by a second in case it fails. Here "
                        "there is none. The whole cluster is the NFS server."
                    ),
                    expert=(
                        "NFS, served by every node at once: mount through any node, see "
                        "the same file system, with a cluster-wide address pool "
                        "spreading connections. No NFS head to size, upgrade or fail "
                        "over."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="proto-smb", kind="protocol", label="SMB",
            x=26, y=2, w=22, h=6,
            description=(
                L(
                    standard=(
                        (
                            "Server Message Block — "
                            + term("SMB", "the Windows file-sharing protocol")
                            + ". The same files an NFS client sees are shares to a Windows "
                            "desktop, with permissions mapped between the two worlds, and "
                            "every node serves them. Instruments and desktops write over "
                            "SMB, pipelines read the same bytes over NFS, and nothing is "
                            "copied in between — multi-protocol access to one namespace "
                            "is what makes mixed estates workable."
                        )
                    ),
                    novice=(
                        "SMB, Server Message Block, is the way Windows computers share "
                        "files. The same files that a Linux computer sees over NFS "
                        "appear as shared folders on a Windows desktop. The system "
                        "translates the permissions, the rules about who may open what, "
                        "between the two, and every node serves them. So laboratory "
                        "instruments and desktop computers write using SMB, processing "
                        "jobs read the very same data using NFS, and nothing is copied "
                        "in between. Letting several protocols reach one file system is "
                        "what makes a mixture of Windows and Linux machines workable."
                    ),
                    expert=(
                        "SMB. The files NFS clients see are shares to Windows, with "
                        "permissions mapped, served by every node. Instruments write "
                        "over SMB, pipelines read the same bytes over NFS, nothing "
                        "copied."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="proto-s3", kind="protocol", label="S3",
            x=50, y=2, w=22, h=6,
            description=(
                L(
                    standard=(
                        "The S3 object protocol — HTTP-based access in the style "
                        "of cloud object storage, where applications read and "
                        "write objects in buckets rather than files in folders. "
                        "On PowerScale a bucket is a view onto the same "
                        "namespace: a file written over SMB can be published as "
                        "an object without being copied. For the sharper version "
                        "of this trade, see the DellObjectScale twin in this repo "
                        "— object storage gave up the directory tree entirely, "
                        "where OneFS kept the tree and gave up the volume."
                    ),
                    novice=(
                        "S3 is a protocol for object storage. It works over HTTP, the "
                        "protocol of the web, in the style of cloud storage. With it, "
                        "programs read and write items called objects, kept in "
                        "containers called buckets, where a file system has files in "
                        "folders. On PowerScale a bucket is another way of looking at "
                        "the same file system. A file that was written over SMB, the "
                        "Windows protocol, can be offered as an object without being "
                        "copied. The DellObjectScale twin in this collection shows a "
                        "sharper form of this trade. Object storage there gave up the "
                        "folder tree completely. OneFS kept the tree and gave up the "
                        "fixed-size volume."
                    ),
                    expert=(
                        "S3: objects in buckets over HTTP. Here a bucket is a view onto "
                        "the namespace, so an SMB-written file publishes as an object "
                        "with no copy. See DellObjectScale for the sharper trade: "
                        "object gave up the tree, OneFS kept the tree and gave up the "
                        "volume."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="proto-hdfs", kind="protocol", label="HDFS",
            x=76, y=2, w=22, h=6,
            description=(
                L(
                    standard=(
                        "The Hadoop Distributed File System interface, spoken by "
                        "analytics and big-data platforms. Instead of copying "
                        "data into a dedicated analytics cluster, the compute "
                        "farm reads the namespace in place, from every node at "
                        "once. It is the same lesson as the other three protocol "
                        "blocks: the data does not move to meet the access "
                        "method, the access method comes to the data."
                    ),
                    novice=(
                        "HDFS is the interface of the Hadoop Distributed File System, "
                        "which data analysis and big-data platforms use to reach their "
                        "data. The usual approach is to copy the data into a separate "
                        "cluster built for analysis. Here the analysis machines read "
                        "the file system where it is, from every node at once. The "
                        "lesson is the same as for the other three protocol blocks. The "
                        "data does not move to suit the way it is being reached. The "
                        "way of reaching it comes to the data."
                    ),
                    expert=(
                        "HDFS, for analytics platforms. The compute farm reads the "
                        "namespace in place from every node, with no copy into an "
                        "analytics cluster. As with the other protocol blocks, the "
                        "access method comes to the data."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="namespace", kind="namespace", label="One namespace — /ifs",
            x=2, y=11, w=96, h=7,
            description=(
                L(
                    standard=(
                        "The single file system, traditionally rooted at /ifs, "
                        "and the reason this twin exists. It is drawn as one "
                        "continuous shape spanning every node because that is "
                        "what it is: there are no volumes underneath it, no "
                        "containers to size, and no boundaries inside it for data "
                        "to be migrated across. Every file is striped across the "
                        "cluster with erasure coding; every node serves every "
                        "part of it; and when a node joins, this shape simply "
                        "gets larger. It is deliberately the only region in the "
                        "map that crosses all the node boundaries — everything "
                        "else belongs to a node or sits in a band, and the "
                        "namespace is the one thing that refuses to be "
                        "partitioned."
                    ),
                    novice=(
                        "This is the single file system, and it is the reason this twin "
                        "exists. By tradition its top folder is called /ifs. It is "
                        "drawn as one unbroken shape that stretches across every node, "
                        "because that is what it is. There are no fixed-size volumes "
                        "underneath it. There are no containers whose size has to be "
                        "chosen. And there are no boundaries inside it that data would "
                        "have to be moved across. Every file is cut into pieces spread "
                        "across the cluster, and protected by erasure coding, extra "
                        "calculated data from which lost pieces can be rebuilt. Every "
                        "node serves every part of it. When a node joins, this shape "
                        "simply gets bigger. It is the only region on the map that "
                        "crosses all the lines between nodes, and that is deliberate. "
                        "Everything else belongs to one node or sits in a band. The "
                        "file system is the one thing that refuses to be divided."
                    ),
                    expert=(
                        "The single file system, rooted at /ifs. One continuous shape "
                        "across every node: no volumes, no containers to size, no "
                        "internal boundaries to migrate across. Every file is striped "
                        "with erasure coding, every node serves all of it, and a "
                        "joining node makes it larger. Deliberately the only region "
                        "crossing all node boundaries."
                    ),
                )
            ),
        ),
        *[_node(i + 1, x) for i, x in enumerate(_NODE_X)],
        *[_media(i + 1, x) for i, x in enumerate(_NODE_X)],
        ClusterRegion(
            id="interconnect", kind="interconnect", label="Back-end interconnect",
            x=2, y=49, w=70, h=7,
            description=(
                L(
                    standard=(
                        "The private network reserved for traffic between nodes — "
                        "historically InfiniBand, now typically Ethernet. Every "
                        "stripe written, every parity block computed, and every "
                        "rebalance after an expansion crosses this fabric, which "
                        "is what lets the cluster behave as one machine: a client "
                        "talks to one node, and that node assembles the file from "
                        "all of them. Clients never see this network; it is the "
                        "cluster's spinal cord, not its face."
                    ),
                    novice=(
                        "This is the private network used only for traffic between the "
                        "nodes. It used to be InfiniBand, a kind of network from "
                        "supercomputing, and today it is usually Ethernet. Every piece "
                        "of a file that is written, every block of protective data that "
                        "is calculated, and every spreading-out of data after new "
                        "nodes are added crosses this network. It is what lets the "
                        "cluster behave as one machine. A computer talks to one node, "
                        "and that node puts the file together from all of the others. "
                        "Computers using the storage never see this network. Think of "
                        "it as the cluster's spinal cord, not its face."
                    ),
                    expert=(
                        "The private node-to-node network, historically InfiniBand and "
                        "now typically Ethernet. Every stripe, parity block and "
                        "post-expansion rebalance crosses it; it is what lets one node "
                        "assemble a file from all. Clients never see it."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="mgmt", kind="management", label="Cluster management",
            x=75, y=49, w=23, h=7,
            description=(
                L(
                    standard=(
                        "One cluster, one management surface — adding a node is "
                        "minutes of work here, not a provisioning project. This "
                        "is also where the background jobs that keep the "
                        "namespace healthy are scheduled: AutoBalance spreading "
                        "data onto new nodes, per-node-pool tiering policies, "
                        "snapshots and replication. Telemetry feeds this repo's "
                        "CloudIQ twin, which is where a slowly failing drive in "
                        "one node of many actually gets noticed."
                    ),
                    novice=(
                        "There is one cluster, and one place to manage it. Adding a "
                        "node here takes minutes. It is not a project of setting up new "
                        "storage. This is also where the background jobs that keep the "
                        "file system healthy are scheduled. One is AutoBalance, which "
                        "spreads data onto new nodes. Others are the rules that move "
                        "files between groups of nodes of different kinds, the saved "
                        "point-in-time copies called snapshots, and the copying of data "
                        "to another cluster. The cluster's measurements go to the "
                        "CloudIQ twin in this collection. That is where a drive that is "
                        "slowly failing in one node among many actually gets noticed."
                    ),
                    expert=(
                        "One cluster, one management surface; adding a node is minutes. "
                        "Background jobs are scheduled here: AutoBalance, "
                        "per-node-pool tiering, snapshots and replication. Telemetry "
                        "feeds the CloudIQ twin, where a slowly failing drive gets "
                        "noticed."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="Architecture", value="Scale-out; every node is identical in role"),
        Stat(label="Namespace", value="One file system, at every cluster size"),
        Stat(label="Scale", value="3 to 252 nodes in one cluster"),
        Stat(label="Protocols", value="NFS, SMB, S3, HDFS — all via any node"),
        Stat(label="Protection", value="Per-file erasure coding across nodes"),
        Stat(label="Expansion", value="Add a node; the namespace becomes larger"),
        Stat(label="Migrations required to grow", value="Zero"),
        Stat(label="Operating system", value="OneFS on every node"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell PowerScale — scale-out NAS",
            url="https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/powerscale",
        ),
        SourceLink(
            label="Dell PowerScale OneFS product overview (white paper)",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8202-wp-powerscale-onefs-product-overview.pdf",
        ),
        SourceLink(
            label="OneFS scalability (Dell Info Hub)",
            url="https://infohub.delltechnologies.com/en-us/l/dell-powerscale-onefs-operating-system/scalability-96/",
        ),
        SourceLink(
            label="OneFS architectural overview (Dell Info Hub)",
            url="https://infohub.delltechnologies.com/en-us/l/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas/onefs-architectural-overview-1/",
        ),
        SourceLink(
            label="Dell PowerScale OneFS technical overview (white paper, April 2026) — 252-node limit, three-node and four-node-chassis minimums, protocols, +4n protection",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10719-wp-powerscale-onefs-technical-overview.pdf",
        ),
        SourceLink(
            label="Dell PowerScale with pNFS (Dell blog, November 2025)",
            url="https://www.dell.com/en-us/blog/dell-powerscale-with-pnfs-parallel-performance-for-ai/",
        ),
        SourceLink(
            label="Dell Lightning File System — positioned as Tier 0 beside PowerScale, not on OneFS",
            url="https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/lightning-file-system",
        ),
        SourceLink(
            label="Dell's AI story electrified by Lightning (Blocks & Files, March 2026)",
            url="https://www.blocksandfiles.com/ai-ml/2026/03/16/dells-ai-story-electrified-by-lightning/5209387",
        ),
    ],
)
