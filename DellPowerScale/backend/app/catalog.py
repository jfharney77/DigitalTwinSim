"""Component catalog: what you actually choose when you build a PowerScale
cluster, as backend data.

Written for a technically skilled reader new to scale-out NAS: OneFS, the
protocols (NFS, SMB, S3, HDFS), erasure coding, and node pools are spelled
out on first use. Categories map to the cluster regions in ``anatomy.py``
via ``region_ids``, and ``tests/test_catalog.py`` enforces that every id
resolves.

The ordering says something. There is no "volumes" category, because there
are no volumes — the first decision is which *nodes* to buy, and every
later decision is a policy applied to the one namespace those nodes form.
"""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L

_ALL_NODE_IDS = [f"node-{i}" for i in range(1, 7)]
_ALL_MEDIA_IDS = [f"media-{i}" for i in range(1, 7)]
_PROTO_IDS = ["proto-nfs", "proto-smb", "proto-s3", "proto-hdfs"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="node-tiers",
        name="Node tiers",
        blurb=(
            "The one hardware decision: which class of node to add. "
            "Everything a node brings — flash, disk, compute — joins the "
            "same single namespace."
        ),
        limits="All-flash, hybrid, and archive tiers; mixable in one cluster",
        region_ids=[*_ALL_NODE_IDS, *_ALL_MEDIA_IDS],
        options=[
            CatalogOption(
                id="all-flash",
                name="All-flash nodes (F-series)",
                summary=(
                    "NVMe flash nodes for the performance tier of the "
                    "namespace."
                ),
                details=(
                    L(
                        standard=(
                            "All-flash nodes carry NVMe drives and the strongest "
                            "compute, and form the tier where hot data lives — "
                            "active projects, scratch space, training data being "
                            "read right now. The important mental adjustment for "
                            "someone arriving from conventional NAS is that "
                            "buying these does not create a new share or a new "
                            "mount point. They join the same file system as every "
                            "other node, and placement onto them is policy, not "
                            "partitioning."
                        ),
                        novice=(
                            "A node is one of the storage machines that make up a "
                            "PowerScale cluster. All-flash nodes hold NVMe drives, the "
                            "fastest common kind of solid-state drive, and have the most "
                            "processing power. They are where busy data is kept: projects "
                            "people are working on now, temporary working space, and "
                            "training data that is being read at this moment. Someone used "
                            "to ordinary network file storage (NAS) needs to adjust one "
                            "idea. Buying these nodes does not create a new shared folder "
                            "or a new place for computers to connect. They join the same "
                            "file system as every other node. Which files end up on them is "
                            "decided by rules you set, called policy. It is not decided by "
                            "dividing the storage into separate parts."
                        ),
                        expert=(
                            "NVMe drives and the strongest compute: the hot tier. They "
                            "create no new share or mount point; they join the one file "
                            "system, and placement is policy, not partitioning."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hybrid",
                name="Hybrid nodes (H-series)",
                summary=(
                    "Flash-cached disk nodes balancing capacity against "
                    "throughput."
                ),
                details=(
                    L(
                        standard=(
                            "Hybrid nodes pair spinning disk capacity with flash "
                            "caching, for workloads that stream large files "
                            "rather than hammering small ones — media assets, "
                            "instrument output, backup targets. In a mixed "
                            "cluster they form the middle tier, and files age "
                            "onto them from the flash tier by policy without "
                            "changing path or protocol."
                        ),
                        novice=(
                            "Hybrid nodes combine spinning hard disks, which hold a lot for "
                            "the money, with a smaller amount of flash that keeps recently "
                            "used data close at hand (a cache). They suit work that reads "
                            "or writes large files from start to finish, where many small "
                            "files are not being hit over and over. Examples are video and "
                            "image files, the output of scientific instruments, and places "
                            "that backups are written to. In a cluster with several kinds "
                            "of node they are the middle level. Files move onto them from "
                            "the flash level as they get older, by rules you set, and "
                            "neither the file's location in the folders nor the way "
                            "computers reach it changes."
                        ),
                        expert=(
                            "Disk capacity with flash caching, for large-file streaming: "
                            "media assets, instrument output, backup targets. The middle "
                            "tier of a mixed cluster; files age onto it by policy with path "
                            "and protocol unchanged."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="archive",
                name="Archive nodes (A-series)",
                summary=(
                    "High-density disk nodes for the cold end of the "
                    "namespace."
                ),
                details=(
                    L(
                        standard=(
                            "Archive nodes maximize terabytes per rack unit and "
                            "watt, for data that must remain online and reachable "
                            "but is rarely touched. Because they join the same "
                            "namespace as the flash tier, an archived file is "
                            "still at the same path it was written to years "
                            "earlier — cold storage without the retrieval "
                            "ceremony that a separate archive system imposes."
                        ),
                        novice=(
                            "Archive nodes are built to hold as much as possible for the "
                            "rack space and the electricity they use. They are for data "
                            "that has to stay available and reachable but is rarely opened. "
                            "They join the same file system as the flash nodes. So an "
                            "archived file is still at the same place in the folders where "
                            "it was first saved years earlier. This is cold storage without "
                            "the fuss of getting data back out that a separate archive "
                            "system makes you go through."
                        ),
                        expert=(
                            "Maximum terabytes per rack unit and watt for online, rarely "
                            "touched data. Same namespace as the flash tier, so an archived "
                            "file keeps its original path and needs no retrieval step."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="onefs",
        name="OneFS operating system",
        blurb=(
            "The software that joins the nodes into one cluster and "
            "presents one file system — the product, really; the nodes "
            "are its hardware."
        ),
        limits="One file system, one volume, one namespace — at any scale",
        region_ids=["namespace", *_ALL_NODE_IDS],
        options=[
            CatalogOption(
                id="onefs-os",
                name="OneFS",
                summary=(
                    "Every node runs the same operating system; the "
                    "cluster is the machine."
                ),
                details=(
                    L(
                        standard=(
                            "OneFS is the distributed operating system every "
                            "PowerScale node runs. It combines the roles that "
                            "conventional storage splits across RAID controllers, "
                            "volume managers, and file servers into one layer "
                            "that spans the cluster: it stripes every file across "
                            "the nodes, protects each with erasure coding, and "
                            "serves the result over every protocol from every "
                            "node. There is no controller node and no metadata "
                            "master — the cluster is symmetric, which is what "
                            "lets it grow by simple addition."
                        ),
                        novice=(
                            "OneFS is the operating system that runs on every PowerScale "
                            "node, and it works across all of them together. In ordinary "
                            "storage, three separate things do three jobs: RAID controllers "
                            "protect against drive failures, volume managers divide up the "
                            "space, and file servers hand files to computers. OneFS does "
                            "all three as one layer that covers the whole cluster. It cuts "
                            "every file into pieces, called stripes, and spreads them "
                            "across the nodes. It protects each file with erasure coding, "
                            "extra calculated data from which lost pieces can be rebuilt. "
                            "And it serves the files over every protocol from every node. "
                            "No node is in charge as a controller, and no node is the "
                            "single keeper of the records about where files are (the "
                            "metadata). Every node plays the same part. That sameness is "
                            "what lets the cluster grow just by adding nodes."
                        ),
                        expert=(
                            "The distributed OS on every node. It folds RAID controller, "
                            "volume manager and file server into one cluster-wide layer: "
                            "striping every file across nodes, protecting it with erasure "
                            "coding, and serving every protocol from every node. No "
                            "controller node and no metadata master; the cluster is "
                            "symmetric, so it grows by addition."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="single-namespace",
                name="The single namespace",
                summary=(
                    "One file system rooted at /ifs, with no volume layer "
                    "beneath it."
                ),
                details=(
                    L(
                        standard=(
                            "The design decision the rest of the system follows "
                            "from. There is exactly one file system, and capacity "
                            "is never carved into fixed containers, so the "
                            "administrative work that containers generate — "
                            "sizing them, watching them fill unevenly, migrating "
                            "data between them — has nothing to attach to. "
                            "Directory quotas exist for governance, but a quota "
                            "is a policy on the one namespace, adjustable in "
                            "seconds, not a container with a fixed size. This "
                            "twin's trace is the argument played out: the "
                            "namespace count is one on every step."
                        ),
                        novice=(
                            "This is the design choice that everything else in the system "
                            "follows from. There is exactly one file system. The space is "
                            "never divided into containers of a fixed size, which ordinary "
                            "storage calls volumes. Containers create work for "
                            "administrators: deciding how big each should be, watching some "
                            "fill faster than others, and moving data from one to another. "
                            "Here there is nothing for that work to apply to. Limits on "
                            "how much a folder may hold, called directory quotas, do exist, "
                            "so that usage can be governed. But a quota is a rule applied "
                            "to the one file system, and it can be changed in seconds. It "
                            "is not a container with a fixed size. The trace in this twin "
                            "plays the argument out step by step: the count of file systems "
                            "is one on every step."
                        ),
                        expert=(
                            "The founding decision: one file system, never carved into "
                            "fixed containers, so sizing, uneven fill and inter-container "
                            "migration have nothing to attach to. Directory quotas are "
                            "policy on the one namespace, adjustable in seconds. The "
                            "trace's namespace count is one on every step."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocols",
        name="Protocols",
        blurb=(
            "How clients reach the one namespace: every protocol, on "
            "every node, to the same files."
        ),
        limits="NFS, SMB, S3, and HDFS — served cluster-wide, no protocol heads",
        region_ids=_PROTO_IDS,
        options=[
            CatalogOption(
                id="file-protocols",
                name="NFS and SMB",
                summary=(
                    "The two classic file protocols, served by every node "
                    "at once."
                ),
                details=(
                    L(
                        standard=(
                            "NFS (the Network File System, mounted by Unix and "
                            "Linux clients) and SMB (Server Message Block, the "
                            "Windows file-sharing protocol) both reach the same "
                            "files with permissions mapped between the two "
                            "worlds. Neither has a dedicated head: any node "
                            "serves either protocol, and a cluster-wide address "
                            "pool spreads client connections across all of them. "
                            "A failed node's clients reconnect to a survivor and "
                            "find the same namespace there, because every node "
                            "has all of it."
                        ),
                        novice=(
                            "NFS, the Network File System, is how Unix and Linux computers "
                            "attach shared folders. SMB, Server Message Block, is how "
                            "Windows computers do it. Both reach the same files, and the "
                            "system translates permissions, the rules about who may open "
                            "what, between the two. Neither protocol has a dedicated "
                            "machine at the front, which storage people call a head. Any "
                            "node can serve either one, and a shared pool of network "
                            "addresses for the whole cluster spreads the connecting "
                            "computers across all the nodes. If a node fails, the computers "
                            "that were connected to it reconnect to one that is still "
                            "running. They find the same files there, because every node "
                            "has access to all of them."
                        ),
                        expert=(
                            "NFS and SMB reach the same files with permissions mapped "
                            "between them. No dedicated head: any node serves either, and a "
                            "cluster-wide address pool spreads connections. A failed "
                            "node's clients reconnect to a survivor and find the same "
                            "namespace."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="object-analytics",
                name="S3 and HDFS",
                summary=(
                    "Object and analytics access to the same data — "
                    "nothing is copied to be shared."
                ),
                details=(
                    L(
                        standard=(
                            "S3 is the HTTP-based object protocol in the style of "
                            "cloud storage; HDFS is the Hadoop Distributed File "
                            "System interface analytics platforms speak. On "
                            "PowerScale both are views onto the namespace rather "
                            "than separate silos: a file an instrument wrote over "
                            "SMB can be read by a pipeline over NFS, crunched by "
                            "an analytics farm over HDFS, and published to a "
                            "partner over S3 — one copy, four doors. For the full "
                            "object-native version of the trade, this repo's "
                            "DellObjectScale twin is the counterpart: it gave up "
                            "the directory tree, where OneFS kept the tree and "
                            "gave up the volume."
                        ),
                        novice=(
                            "S3 is a way of storing and fetching items, called objects, "
                            "over the web's HTTP protocol, in the style of cloud storage. "
                            "HDFS, the Hadoop Distributed File System interface, is what "
                            "data analysis platforms use. On PowerScale both are simply "
                            "other ways of looking at the same file system. They are not "
                            "separate stores. So a file that a laboratory instrument saved "
                            "over SMB can be read by a processing job over NFS, analysed by "
                            "a group of analysis machines over HDFS, and published to a "
                            "partner over S3. There is one copy and there are four doors to "
                            "it. This collection also has a twin for storage that is built "
                            "around objects from the start, DellObjectScale. It made the "
                            "opposite trade. It gave up folders altogether, where OneFS "
                            "kept the folders and gave up the fixed-size volume."
                        ),
                        expert=(
                            "S3 and HDFS are views onto the namespace, not silos: a file "
                            "written over SMB can be read over NFS, processed over HDFS and "
                            "published over S3. One copy, four doors. DellObjectScale is "
                            "the object-native counterpart: it gave up the tree, where "
                            "OneFS kept the tree and gave up the volume."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protection",
        name="Data protection",
        blurb=(
            "How the cluster survives losing drives and nodes — per file, "
            "across nodes, with no RAID groups anywhere."
        ),
        limits="Erasure coding up to quadruple failure tolerance; per-file policy",
        region_ids=["namespace", "interconnect"],
        options=[
            CatalogOption(
                id="erasure-coding",
                name="Per-file erasure coding",
                summary=(
                    "Every file carries its own parity, striped across "
                    "nodes."
                ),
                details=(
                    L(
                        standard=(
                            "Erasure coding stores mathematical parity alongside "
                            "data, from which lost stripes can be recomputed — "
                            "the generalization of RAID parity, applied per file "
                            "across nodes rather than per disk group inside one "
                            "box. Because protection is a property of the file, "
                            "different directories in the same namespace can "
                            "carry different protection levels, and a rebuild "
                            "reconstructs only actual data, spread across the "
                            "whole cluster's drives rather than hammering one "
                            "spare."
                        ),
                        novice=(
                            "Erasure coding is a way of protecting data against lost "
                            "drives. Along with the data, the system stores extra "
                            "calculated information, called parity. If some pieces of a "
                            "file are lost, they can be worked out again from the pieces "
                            "that remain plus the parity. It is the same idea as RAID, the "
                            "usual method of protecting a group of disks, taken further. "
                            "RAID protects a group of disks inside one box. Here the "
                            "protection is applied to each file, across many nodes. Because "
                            "protection belongs to the file, different folders in the same "
                            "file system can have different levels of it. And when "
                            "something fails, the repair rebuilds only real data, using "
                            "drives all over the cluster. It does not pound on one spare "
                            "drive."
                        ),
                        expert=(
                            "Parity from which lost stripes are recomputed: RAID parity "
                            "generalized, per file across nodes and not per disk group in a "
                            "box. Protection is a file property, so directories can "
                            "differ, and a rebuild reconstructs only actual data across the "
                            "whole cluster's drives."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="protection-levels",
                name="Configurable protection levels",
                summary=(
                    "From single-failure to quadruple-failure tolerance, "
                    "chosen by policy."
                ),
                details=(
                    L(
                        standard=(
                            "OneFS expresses protection as how many simultaneous "
                            "failures — of drives or of whole nodes — a file must "
                            "survive. Raising it is a policy change on the "
                            "namespace, not a rebuild of a RAID group: the "
                            "cluster restripes affected files in the background. "
                            "Larger clusters can afford higher protection at "
                            "lower overhead, because parity is spread across more "
                            "nodes — one of several ways this architecture gets "
                            "better, not worse, as it grows."
                        ),
                        novice=(
                            "OneFS describes protection as a simple count: how many "
                            "failures at the same time, of drives or of whole nodes, a file "
                            "has to survive. Raising that count is a change to a rule on "
                            "the file system. It is not a rebuild of a group of disks. The "
                            "cluster rearranges the affected files in the background while "
                            "work goes on. Bigger clusters can have higher protection for a "
                            "smaller share of their space, because the extra protective "
                            "data (parity) is spread over more nodes. It is one of several "
                            "ways in which this design gets better as it grows, where many "
                            "get worse."
                        ),
                        expert=(
                            "Protection is stated as simultaneous drive or node failures "
                            "survived. Raising it is a namespace policy change; affected "
                            "files restripe in the background. Larger clusters get higher "
                            "protection at lower overhead because parity spreads across "
                            "more nodes."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tiering",
        name="Tiering and placement",
        blurb=(
            "Policy-driven placement across node tiers — files move "
            "between hardware classes without changing path."
        ),
        limits="Policy-based tiering across pools; optional cloud tier",
        region_ids=["namespace", "mgmt"],
        options=[
            CatalogOption(
                id="smartpools",
                name="Policy-driven tiering (SmartPools)",
                summary=(
                    "Files age from flash to disk to archive by rule, "
                    "invisibly."
                ),
                details=(
                    L(
                        standard=(
                            "SmartPools watches file age, size, and access "
                            "pattern and moves files between node pools — the "
                            "flash tier, the hybrid tier, the archive tier — "
                            "according to policy. The move is invisible to "
                            "clients because the path never changes; only the "
                            "hardware underneath the file does. This is what "
                            "replaces the conventional practice of provisioning "
                            "separate 'fast' and 'cheap' volumes and making users "
                            "know which is which."
                        ),
                        novice=(
                            "SmartPools is the feature that moves files to the right kind "
                            "of hardware. It looks at how old a file is, how big it is and "
                            "how it is being used. Following rules you set, it moves files "
                            "between groups of nodes: the flash level, the hybrid level and "
                            "the archive level. Computers using the files do not notice "
                            "the move, because the file's place in the folders never "
                            "changes. Only the hardware underneath it does. The usual "
                            "practice elsewhere is to set up separate fast and cheap "
                            "storage areas and expect users to know which is which. This "
                            "replaces that."
                        ),
                        expert=(
                            "Moves files between node pools (flash, hybrid, archive) by "
                            "policy on age, size and access pattern. The path never "
                            "changes, so it is invisible to clients. It replaces separate "
                            "fast and cheap volumes."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cloudpools",
                name="Cloud tier (CloudPools)",
                summary=(
                    "The coldest data spills to object storage, still at "
                    "the same path."
                ),
                details=(
                    L(
                        standard=(
                            "CloudPools extends the tiering ladder past the "
                            "cluster: files matching policy are stubbed out to "
                            "object storage — a public cloud or an on-premises "
                            "object store — while remaining visible at their "
                            "original path in the namespace. Reads recall them "
                            "transparently. The namespace stays one thing even "
                            "when its coldest bytes are no longer in the room."
                        ),
                        novice=(
                            "CloudPools carries the same idea beyond the cluster itself. "
                            "Files that match the rules you set are moved out to object "
                            "storage, which can be a public cloud or an object store in "
                            "your own building. A small placeholder, called a stub, stays "
                            "behind, so each file still appears at its original place in "
                            "the folders. When someone opens such a file, it is fetched "
                            "back without their having to do anything. The file system "
                            "stays one thing, even when its least-used data is no longer in "
                            "the room."
                        ),
                        expert=(
                            "Tiering past the cluster: files matching policy are stubbed to "
                            "object storage, public or on-premises, and stay visible at "
                            "their original path. Reads recall them transparently."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Cluster networking",
        blurb=(
            "Two networks with two jobs: a front end clients see, and a "
            "back-end interconnect the cluster stripes over."
        ),
        limits="Ethernet front end; dedicated back-end fabric between nodes",
        region_ids=["interconnect"],
        options=[
            CatalogOption(
                id="backend-fabric",
                name="Back-end interconnect",
                summary=(
                    "The private fabric every stripe, parity block, and "
                    "rebalance crosses."
                ),
                details=(
                    L(
                        standard=(
                            "The back-end interconnect is a private network "
                            "reserved for node-to-node traffic — historically "
                            "InfiniBand, now typically high-speed Ethernet. It is "
                            "what lets a client talk to one node and receive a "
                            "file striped across all of them, and it is the path "
                            "every post-expansion rebalance runs over. Clients "
                            "never see it; sizing it is sizing how fast the "
                            "cluster can be one machine."
                        ),
                        novice=(
                            "The back-end interconnect is a private network used only for "
                            "traffic between the nodes. It used to be InfiniBand, a kind of "
                            "network from supercomputing, and is now usually fast "
                            "Ethernet. It is what allows a computer to talk to a single "
                            "node and still receive a file whose pieces are spread across "
                            "all of them. It is also the route used for rebalancing, the "
                            "spreading out of data after new nodes are added. Computers "
                            "using the storage never see this network. Deciding how fast it "
                            "should be is deciding how well the cluster can act as one "
                            "machine."
                        ),
                        expert=(
                            "A private node-to-node network, historically InfiniBand and "
                            "now typically high-speed Ethernet. It lets one node return a "
                            "file striped across all, and carries every post-expansion "
                            "rebalance. Clients never see it; its size bounds how fast the "
                            "cluster acts as one machine."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="frontend-pools",
                name="Front-end address pools",
                summary=(
                    "Cluster-wide addressing that spreads clients across "
                    "every node."
                ),
                details=(
                    L(
                        standard=(
                            "Client connections land on the cluster through "
                            "pooled addresses that distribute load across all "
                            "nodes and shift automatically when a node leaves or "
                            "joins. The effect is that the cluster has one "
                            "front door with many receptionists: no client is "
                            "configured against a particular box, so growing or "
                            "shrinking the cluster never means touching client "
                            "mount configuration."
                        ),
                        novice=(
                            "Computers connect to the cluster through a shared pool of "
                            "network addresses. The pool spreads the load across all the "
                            "nodes and adjusts itself when a node leaves or joins. You can "
                            "picture the cluster as having one front door with many "
                            "receptionists. No computer is set up to talk to one particular "
                            "box. So making the cluster bigger or smaller never means "
                            "going round and changing the settings on the computers that "
                            "use it."
                        ),
                        expert=(
                            "Pooled addresses distribute client connections across all "
                            "nodes and shift when membership changes. No client is bound to "
                            "a box, so resizing the cluster never touches client mount "
                            "configuration."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale",
        name="Scale and node pools",
        blurb=(
            "How far one namespace stretches, and how unlike hardware "
            "coexists inside it."
        ),
        limits="3 to 252 nodes; multiple node pools in one namespace",
        region_ids=[*_ALL_NODE_IDS, "namespace"],
        options=[
            CatalogOption(
                id="cluster-scale",
                name="Three nodes to 252",
                summary=(
                    "The namespace is one file system at every size in "
                    "that range."
                ),
                details=(
                    L(
                        standard=(
                            "A cluster starts at three all-flash nodes, or one "
                            "four-node chassis of hybrid or archive nodes, and "
                            "grows to 252 — all-flash a node at a time, "
                            "chassis-based nodes a pair at a time — with "
                            "capacity and performance "
                            "scaling together because every node brings compute "
                            "and network alongside its drives. The number that "
                            "does not change across that entire range is the "
                            "namespace count: growth never adds a second file "
                            "system, so the administrative model at 252 nodes is "
                            "the same as at three."
                        ),
                        novice=(
                            "The smallest cluster is three all-flash nodes, or one chassis "
                            "holding four hybrid or archive nodes. It can grow to 252 "
                            "nodes. All-flash nodes are added one at a time, and the nodes "
                            "that come in a chassis are added in pairs. Space and speed "
                            "grow together, because every node brings its own processing "
                            "power and network connections along with its drives. One "
                            "number stays the same across that whole range: the count of "
                            "file systems. Growing never adds a second one. So the way the "
                            "system is administered at 252 nodes is the same as at three."
                        ),
                        expert=(
                            "From three all-flash nodes, or one four-node hybrid or archive "
                            "chassis, to 252: all-flash singly, chassis-based nodes in "
                            "pairs. Capacity and performance scale together. The namespace "
                            "count never changes, so the administrative model at 252 is the "
                            "one at three."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="node-pools",
                name="Node pools",
                summary=(
                    "Groups of like nodes, managed as tiers of the one "
                    "namespace."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "A node pool is "
                                + term("node pool (OneFS)", "a group of identical nodes")
                                + " — the unit OneFS stripes within, so parity math runs over "
                                "matching hardware. A cluster with flash, hybrid, and archive "
                                "nodes has three pools, but still one namespace: pools are "
                                "how tiering policy names its targets, not partitions a user "
                                "can see. This is the difference between structure and "
                                "fragmentation — the hardware is organized, the namespace is "
                                "not divided."
                            )
                        ),
                        novice=(
                            "A node pool is a group of nodes that are all the same model. "
                            "OneFS spreads each file's pieces within one pool, so that the "
                            "calculations that protect the file run across matching "
                            "hardware. A cluster with flash, hybrid and archive nodes has "
                            "three pools, but it still has one file system. Pools are the "
                            "names that the rules about moving files use for their "
                            "destinations. They are not divisions a user can see. That is "
                            "the difference between being organised and being broken up. "
                            "The hardware is organised. The file system is not divided."
                        ),
                        expert=(
                            "A group of identical nodes, the unit OneFS stripes within so "
                            "parity runs over matching hardware. Three node types mean "
                            "three pools and still one namespace: pools are tiering "
                            "targets, not user-visible partitions."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="replication",
        name="Snapshots and replication",
        blurb=(
            "Point-in-time copies within the namespace, and copies of it "
            "elsewhere."
        ),
        limits="Directory-level snapshots; async replication between clusters",
        region_ids=["namespace", "mgmt"],
        options=[
            CatalogOption(
                id="snapshots",
                name="Snapshots (SnapshotIQ)",
                summary=(
                    "Per-directory point-in-time copies — no volume to "
                    "snapshot, so the granularity is yours."
                ),
                details=(
                    L(
                        standard=(
                            "Because there is no volume layer, snapshots apply to "
                            "directories: any subtree of the namespace can have "
                            "its own schedule and retention. Conventional NAS "
                            "snapshots the container, which forces everything "
                            "sharing a volume to share a snapshot policy; here "
                            "the policy boundary is wherever you point it."
                        ),
                        novice=(
                            "A snapshot is a saved picture of files as they were at a "
                            "moment in time. Because this system has no fixed-size volumes, "
                            "snapshots are taken of folders. Any branch of the folder tree "
                            "can have its own timetable for taking them and its own rule "
                            "for how long they are kept. Ordinary network storage takes a "
                            "snapshot of a whole volume, which forces everything in that "
                            "volume to follow the same snapshot rules. Here the rule covers "
                            "whatever folder you point it at."
                        ),
                        expert=(
                            "With no volume layer, snapshots apply to directories: any "
                            "subtree gets its own schedule and retention, where "
                            "volume-based NAS forces one policy per container."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="synciq",
                name="Replication (SyncIQ)",
                summary=(
                    "Asynchronous replication of any subtree to another "
                    "cluster."
                ),
                details=(
                    L(
                        standard=(
                            "SyncIQ replicates directories to a second cluster, "
                            "typically at another site, with every node on both "
                            "sides participating in the transfer — replication is "
                            "parallel for the same reason everything else here "
                            "is. Pair it with this repo's PowerProtect twin for "
                            "the distinction that matters: replication protects "
                            "against a site being destroyed, and an immutable "
                            "vault protects against a site being corrupted. "
                            "Replication faithfully copies ransomware to your "
                            "second site, which is why it is not a backup."
                        ),
                        novice=(
                            "SyncIQ copies folders to a second cluster, usually at a "
                            "different site, and keeps the copy up to date. Every node on "
                            "both sides takes part in the transfer, so the copying runs in "
                            "parallel, as everything else here does. The PowerProtect twin "
                            "in this collection makes a distinction that matters, and the "
                            "two are worth reading together. Copying to a second site "
                            "protects you if a site is destroyed. A vault whose contents "
                            "cannot be changed protects you if a site's data is damaged. If "
                            "ransomware scrambles your files, replication will faithfully "
                            "copy the scrambled files to your second site. That is why "
                            "replication is not a backup."
                        ),
                        expert=(
                            "Replicates directories to a second cluster, with every node on "
                            "both sides in the transfer. Read with the PowerProtect twin: "
                            "replication covers site loss, an immutable vault covers "
                            "corruption. Replication copies ransomware faithfully, so it is "
                            "not a backup."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security",
        name="Security and immutability",
        blurb=(
            "Locking parts of the one namespace against change — "
            "compliance retention without a separate compliance silo."
        ),
        limits="Directory-level WORM; encryption at rest; ransomware defense",
        region_ids=["namespace", "mgmt"],
        options=[
            CatalogOption(
                id="smartlock",
                name="Immutability (SmartLock)",
                summary=(
                    "WORM retention applied per directory, inside the "
                    "same namespace."
                ),
                details=(
                    L(
                        standard=(
                            "SmartLock makes directories write-once-read-many "
                            "(WORM): files committed there cannot be modified or "
                            "deleted until their retention clock expires, up to a "
                            "compliance mode aimed at regulated records. As with "
                            "snapshots, the policy attaches to a subtree rather "
                            "than a volume, so immutable and ordinary data live "
                            "in one namespace instead of forcing a separate "
                            "compliance system."
                        ),
                        novice=(
                            "SmartLock turns folders into places where a file can be "
                            "written once and then only read. This is known as WORM, for "
                            "write once, read many. A file committed there cannot be "
                            "changed or deleted until its retention period has run out. The "
                            "strictest setting, compliance mode, is meant for records that "
                            "regulations require to be kept. As with snapshots, the rule "
                            "is attached to a branch of the folder tree and not to a "
                            "volume. So locked data and ordinary data live in one file "
                            "system, and no separate system is needed for compliance."
                        ),
                        expert=(
                            "WORM directories: committed files cannot be modified or "
                            "deleted until retention expires, up to a compliance mode for "
                            "regulated records. Policy attaches to a subtree, so immutable "
                            "and ordinary data share one namespace."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="encryption",
                name="Encryption and hardening",
                summary=(
                    "Self-encrypting drives and audited, hardened access "
                    "paths."
                ),
                details=(
                    L(
                        standard=(
                            "Data at rest is protected by self-encrypting drives; "
                            "access is auditable per protocol; and API-driven "
                            "detection can watch for the write patterns "
                            "ransomware produces. For the deeper questions this "
                            "repo splits across twins: DellCyberDetect asks "
                            "whether a copy is intact, DellPowerProtect asks "
                            "whether a copy survives, and DellFortZero asks who "
                            "may reach the data at all."
                        ),
                        novice=(
                            "Stored data is protected by drives that encrypt everything "
                            "written to them. Access to files can be recorded and reviewed, "
                            "protocol by protocol. And software working through the "
                            "system's programming interface (its API) can watch for the "
                            "patterns of writing that ransomware produces. This collection "
                            "spreads the deeper questions across several twins. "
                            "DellCyberDetect asks whether a copy of the data is undamaged. "
                            "DellPowerProtect asks whether a copy survives an attack. "
                            "DellFortZero asks who is allowed to reach the data in the "
                            "first place."
                        ),
                        expert=(
                            "Self-encrypting drives at rest, per-protocol audit, and "
                            "API-driven detection of ransomware write patterns. Elsewhere "
                            "in the repo: DellCyberDetect (is a copy intact), "
                            "DellPowerProtect (does a copy survive), DellFortZero (who may "
                            "reach the data)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and AIOps",
        blurb=(
            "One cluster, one management surface — and fleet-scale "
            "telemetry for the parts nobody watches by hand."
        ),
        limits="Single-pane cluster management; cloud-based fleet observability",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="cluster-mgmt",
                name="Cluster management",
                summary=(
                    "Administering one namespace, however many nodes hold "
                    "it."
                ),
                details=(
                    L(
                        standard=(
                            "The management surface matches the architecture: one "
                            "cluster, one file system, one place to run the jobs "
                            "— tiering, snapshots, replication, rebalance — that "
                            "keep it healthy. Adding a node is minutes of guided "
                            "work rather than a provisioning project, because "
                            "there is nothing to provision: the node joins, the "
                            "namespace grows, and AutoBalance handles the rest in "
                            "the background."
                        ),
                        novice=(
                            "The way the cluster is managed matches the way it is built. "
                            "There is one cluster, one file system, and one place from "
                            "which to run the jobs that keep it healthy: moving files "
                            "between levels of hardware, taking snapshots, copying to "
                            "another site, and spreading data evenly (rebalancing). Adding "
                            "a node takes minutes and the system walks you through it. It "
                            "is not a project of setting up new storage, because there is "
                            "nothing to set up. The node joins, the file system gets "
                            "bigger, and a background job called AutoBalance does the rest."
                        ),
                        expert=(
                            "One cluster, one file system, one place to run tiering, "
                            "snapshots, replication and rebalance. Adding a node is minutes "
                            "of guided work: it joins, the namespace grows, and "
                            "AutoBalance runs in the background."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="aiops",
                name="Fleet observability (Dell AIOps, formerly CloudIQ)",
                summary=(
                    "Cloud-based analytics across every cluster you run."
                ),
                details=(
                    L(
                        standard=(
                            "Telemetry from the cluster feeds Dell's cloud-based "
                            "observability — twinned separately in this repo as "
                            "DellCloudIQ — which watches capacity trajectories, "
                            "performance anomalies, and component health across a "
                            "fleet. In a system built from interchangeable nodes, "
                            "no single component's decline is dramatic enough to "
                            "notice by hand; a slowly failing drive in one node "
                            "of many is a statistical anomaly, which is exactly "
                            "the shape of problem AIOps exists to catch."
                        ),
                        novice=(
                            "The cluster sends measurements about itself to Dell's "
                            "monitoring service in the cloud, which has its own twin in "
                            "this collection, DellCloudIQ. The service watches how fast "
                            "space is being used up, spots unusual changes in speed, and "
                            "tracks the health of parts across a whole fleet of systems. A "
                            "system built from many interchangeable nodes hides its "
                            "problems. No one part's decline is dramatic enough for a "
                            "person to notice. A drive that is slowly failing in one node "
                            "among many shows up only as an oddity in the numbers. Catching "
                            "that kind of problem is exactly what this sort of automated "
                            "monitoring, called AIOps, is for."
                        ),
                        expert=(
                            "Telemetry feeds Dell's cloud observability (the DellCloudIQ "
                            "twin): capacity trajectories, performance anomalies and "
                            "component health across a fleet. In a system of "
                            "interchangeable nodes a slowly failing drive is a statistical "
                            "anomaly, the shape of problem AIOps catches."
                        ),
                    )
                ),
            ),
        ],
    ),
]
