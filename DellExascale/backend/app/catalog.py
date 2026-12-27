"""Component catalog: what an Exascale Storage deployment is built from.

Same pattern as the other twins: categories map onto platform regions via
``region_ids`` (ids from anatomy.py; an empty list means the item is not a
drawn part of the data path — services, validated designs). Written for a
technically skilled reader new to parallel storage; jargon (pNFS, layout,
stripe, OneFS, GPUDirect, RDMA, MDS, ...) is spelled out on first use.
Figures are product-literature numbers from Dell's 2025–26 AI Data Platform
announcements, not benchmarks; performance figures are labeled as Dell's
claims in the served text.
"""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L

_DATA_REGIONS = [f"data-ds{i}" for i in (1, 2, 3, 4)]
_MEDIA_REGIONS = [f"media-ds{i}" for i in (1, 2, 3, 4)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Storage platform",
        blurb=(
            "The rack itself. Dell's AI Data Platform puts several storage "
            "engines under one roof; how much of that you buy at once is "
            "the first decision."
        ),
        limits="Up to 6 TB/s reads per rack (Dell's claim); capacity moves between engines",
        region_ids=[],
        options=[
            CatalogOption(
                id="plat-exascale",
                name="Dell Exascale Storage (unified rack)",
                summary="File, parallel file, and object on common servers; block planned for 2027.",
                details=(
                    L(
                        standard=(
                            "Announced in March 2026, Exascale Storage runs "
                            "PowerScale (file), Lightning (parallel file), and "
                            "ObjectScale (object) as software personalities on "
                            "qualified PowerEdge servers, beginning with the "
                            "R7725xd, at up to 800 GbE per node. Dell targets "
                            "PowerFlex (block) for the first half of 2027, and "
                            "quotes up to 6 TB/s of reads per rack running the "
                            "Lightning personality. One license covers every "
                            "personality, so capacity can be moved between them. "
                            "The motivation is "
                            "spatial and operational as much as technical: an AI "
                            "corpus arrives as objects, is prepared as files, and "
                            "must be read in parallel, and doing that across three "
                            "separate products means copying petabytes between "
                            "them for every stage."
                        ),
                        novice=(
                            "Dell announced Exascale Storage in March 2026. It is one rack "
                            "of ordinary PowerEdge servers, starting with a model called "
                            "the R7725xd, and the same servers can be told by software to "
                            "behave as different kinds of storage. Dell calls each kind a "
                            "personality. PowerScale stores files in shared folders. "
                            "Lightning stores files too, but lets many computers read one "
                            "file from many servers at once. ObjectScale stores objects, "
                            "which are items fetched by name over the web-style S3 "
                            "protocol. A fourth kind, PowerFlex, which provides raw disk "
                            "volumes (block storage), is targeted for the first half of "
                            "2027. Each server can have a network connection of up to 800 "
                            "gigabits per second, and Dell quotes up to 6 terabytes per "
                            "second of reads from one rack running Lightning. One license "
                            "covers every personality, so space can be moved from one to "
                            "another. Why put them together? Data for an AI project arrives"
                            " as objects, is cleaned up as files, and is then read in "
                            "parallel. With three separate products, every stage begins by "
                            "copying petabytes from one to the next."
                        ),
                        expert=(
                            "Announced March 2026. PowerScale (file), Lightning (parallel "
                            "file) and ObjectScale (object) run as software personalities "
                            "on qualified PowerEdge servers, starting with the R7725xd, at "
                            "up to 800 GbE per node. PowerFlex (block) is targeted for 1H "
                            "2027. Dell quotes up to 6 TB/s of reads per rack on Lightning."
                            " One license spans the personalities, so capacity moves "
                            "between them and the inter-product copy at each pipeline stage"
                            " goes away."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="plat-powerscale",
                name="PowerScale cluster (file only)",
                summary="Classic scale-out NAS — turn on parallel NFS in the same OneFS.",
                details=(
                    L(
                        standard=(
                            "The conventional entry point: a PowerScale all-flash "
                            "cluster (F710/F910 class) serving NFS and SMB from one "
                            "namespace that grows node by node. OneFS 9.15 adds "
                            "parallel NFS to that same namespace, so an estate can "
                            "start here for ordinary file workloads and turn on the "
                            "parallel path when AI training arrives — without "
                            "migrating the data into a different system. The "
                            "Lightning File System is a separate, faster engine."
                        ),
                        novice=(
                            "This is the familiar way in. A PowerScale cluster is a group "
                            "of storage servers (models such as the F710 and F910, built "
                            "entirely on flash) that together present one shared set of "
                            "folders. Computers reach it with NFS and SMB, the two everyday"
                            " protocols for network file shares, and it grows by adding one"
                            " server at a time. Its operating system is called OneFS. "
                            "Version 9.15 of OneFS adds parallel NFS, a way for one "
                            "computer to read a file from several servers at once, to those"
                            " same folders. So a company can start here with ordinary file "
                            "sharing and switch on the parallel path when AI training "
                            "arrives, and the data never has to be moved into a different "
                            "system. The Lightning File System is a separate engine, and a "
                            "faster one."
                        ),
                        expert=(
                            "A PowerScale all-flash cluster (F710/F910 class) serving NFS "
                            "and SMB from one scale-out namespace. OneFS 9.15 adds pNFS to "
                            "the same namespace, so the parallel path is enabled in place "
                            "with no migration. Lightning is a separate, faster engine."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="parallel",
        name="Parallel file systems",
        blurb=(
            L(
                standard=(
                    "The parallel paths — and the reason this twin exists. The "
                    "defining move is architectural: get metadata out of the data "
                    "path."
                ),
                novice=(
                    "These are the ways of reading one file from many servers at "
                    "the same time, and they are the reason this twin exists. The "
                    "key idea is about how the system is laid out. The bookkeeping "
                    "about where files live, called metadata, is kept off the route"
                    " that the data itself travels."
                ),
                expert=(
                    "The parallel paths. The defining move: metadata out of the "
                    "data path."
                ),
            )
        ),
        limits="Lightning FS from April 2026; PowerScale pNFS in OneFS 9.15",
        region_ids=["metadata", "fanout"],
        options=[
            CatalogOption(
                id="par-lightning",
                name="Lightning File System",
                summary="Dell's own parallel file system: up to 150 GB/s per rack unit, by Dell's claim.",
                details=(
                    L(
                        standard=(
                            "The Lightning File System grew out of Project "
                            "Lightning and became available in April 2026. It is "
                            "a separate file system, not OneFS: Dell describes "
                            "clients that turn file requests into direct reads and "
                            "writes against NVMe, metadata distributed across the "
                            "system, and its own client software. Dell calls it "
                            "the world's fastest parallel file system, on its own "
                            "internal analysis, and quotes up to 150 GB/s per rack "
                            "unit, which is where the 6 TB/s per rack comes from. "
                            "Dell aims it at short-lived, high-speed training and "
                            "inference data, beside PowerScale and ObjectScale "
                            "rather than in place of them. The per-unit and "
                            "per-rack figures are for reads or unspecified; the "
                            "write rate on the Data path page is an estimate."
                        ),
                        novice=(
                            "The Lightning File System began as a Dell effort called "
                            "Project Lightning and became available in April 2026. It is "
                            "its own file system, not a feature of OneFS, the software that"
                            " runs PowerScale. Dell describes three things about it. The "
                            "computers using it turn each request for a file into direct "
                            "reads and writes against the flash drives (NVMe drives, the "
                            "fastest common kind). The bookkeeping about where each file "
                            "lives, called metadata, is spread across the system instead of"
                            " kept in one place. And it needs Dell's own client software on"
                            " each computer. Dell calls it the world's fastest parallel "
                            "file system, based on its own internal analysis. Dell quotes "
                            "up to 150 gigabytes per second for each rack unit, which is "
                            "the slot a single server takes in a rack, and that is where "
                            "the figure of 6 terabytes per second for a whole rack comes "
                            "from. Dell aims it at fast, short-lived data for training and "
                            "running AI models. It sits beside PowerScale and ObjectScale "
                            "and does not replace them. We found no Dell figure "
                            "for how fast it saves data, so the saving speed on the "
                            "Data path page is our own estimate."
                        ),
                        expert=(
                            "Productized from Project Lightning; available April 2026. A "
                            "separate file system from OneFS: clients issue direct NVMe "
                            "reads and writes, metadata is distributed, and it uses its own"
                            " client. Dell's claims, on internal analysis: world's fastest "
                            "parallel file system, up to 150 GB/s per rack unit, hence 6 "
                            "TB/s per rack. Positioned for short-lived, high-speed training"
                            " and inference data alongside PowerScale and ObjectScale."
                            " No Dell write figure found; the trace's write rate is an estimate."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="par-pnfs",
                name="PowerScale parallel NFS (pNFS)",
                summary="The open-standard parallel path, inside OneFS.",
                details=(
                    L(
                        standard=(
                            (
                                "The other result of Project Lightning: OneFS 9.15 adds pNFS "
                                "— parallel NFS, "
                                + term("pNFS", "the standard extension that lets one client stream from many servers at once")
                                + " — with a metadata server handing out Flex Files layouts. "
                                "Dell claims up to 6× faster large-file performance than "
                                "NFSv3. This is the path the twin's trace narrates, because "
                                "the protocol is public and names its parts."
                            )
                        ),
                        novice=(
                            "Project Lightning produced a second thing as well. OneFS 9.15,"
                            " the PowerScale operating system, adds pNFS. That stands for "
                            "parallel NFS, a published extension to the everyday NFS "
                            "file-sharing protocol that lets one computer read a file from "
                            "many servers at the same time. One part of the system, the "
                            "metadata server, keeps the map of where each piece of a file "
                            "is stored. It hands the computer a copy of the relevant part "
                            "of that map, called a layout, in a format named Flex Files. "
                            "Dell claims large files move up to six times faster this way "
                            "than with the older NFS version 3. The step-by-step trace in "
                            "this twin follows this path, because the protocol is public "
                            "and gives every part a name."
                        ),
                        expert=(
                            "OneFS 9.15 adds pNFS, with a metadata server issuing Flex "
                            "Files layouts. Dell claims up to 6× NFSv3 on large files. The "
                            "twin's trace narrates this path because the protocol is "
                            "public."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="par-mds",
                name="Metadata server + Flex Files layouts",
                summary="Answers 'where are the stripes?' once, then leaves the path.",
                details=(
                    L(
                        standard=(
                            "In pNFS, the metadata server (MDS) holds the namespace and the "
                            "layout map. A client asks once, receives a layout "
                            "describing which data servers hold which stripes, and "
                            "then transfers data directly — the MDS is not "
                            "consulted again for that transfer and could be "
                            "restarted without interrupting it. That separation is "
                            "why metadata never becomes the bottleneck as GPU "
                            "counts rise, and it is the invariant this twin's "
                            "engine tests enforce. In OneFS any node can take the "
                            "metadata role; Lightning spreads metadata across the "
                            "system instead."
                        ),
                        novice=(
                            "In parallel NFS, one component is the metadata server, often "
                            "shortened to MDS. It keeps the list of every file and folder, "
                            "and a map of which storage server holds which piece of each "
                            "file. A computer that wants a file asks the metadata server "
                            "once. It gets back a layout, which is the part of the map for "
                            "that file, and from then on it fetches the pieces directly "
                            "from the storage servers. The metadata server is not asked "
                            "again during that transfer. It could even be restarted and the"
                            " transfer would carry on. Because the metadata server stays "
                            "out of the heavy traffic, it does not become the place where "
                            "everything queues as more GPUs are added. The tests on this "
                            "twin's engine enforce exactly that rule. In OneFS any server "
                            "in the cluster can play the metadata role. The Lightning File "
                            "System instead spreads the metadata across the whole system."
                        ),
                        expert=(
                            "The MDS holds the namespace and layout map. A client fetches a"
                            " layout once and then does direct I/O to the data servers; the"
                            " MDS is off the path for that transfer and can restart without"
                            " interrupting it. This is the invariant the engine tests "
                            "enforce. In OneFS any node can take the role; Lightning "
                            "distributes metadata."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="dataservers",
        name="Data servers",
        blurb=(
            L(
                standard=(
                    "Where the bytes actually live and stream from. Throughput is "
                    "the sum of these, which is why capacity planning here is "
                    "really bandwidth planning."
                ),
                novice=(
                    "These servers are where the data is actually stored and where "
                    "it is sent from. The speed of the whole rack is the speeds of "
                    "these servers added together. So deciding how many to buy is "
                    "really a decision about how fast the rack must be, more than "
                    "how much it must hold."
                ),
                expert=(
                    "Where the bytes live. Throughput is the sum of these, so "
                    "capacity planning is bandwidth planning."
                ),
            )
        ),
        limits="Scale out for bandwidth; each adds throughput, not just space",
        region_ids=_DATA_REGIONS,
        options=[
            CatalogOption(
                id="ds-node",
                name="Exascale data server node",
                summary="PowerEdge-based node serving stripes directly to clients.",
                details=(
                    L(
                        standard=(
                            "Each data server holds a subset of every striped "
                            "file's segments and serves them straight to clients "
                            "that hold a layout. The scaling property is the "
                            "important one: adding a node adds bandwidth as well as "
                            "capacity, because clients simply widen their fan-out "
                            "to include it. Compare the block twins in this repo, "
                            "where adding drives adds capacity but the controllers "
                            "still set the ceiling."
                        ),
                        novice=(
                            "A large file is cut into pieces called stripes, and the pieces"
                            " are spread across the data servers, so each server holds some"
                            " of every big file. A computer that has been given the layout,"
                            " the map of which server holds which piece, fetches its pieces"
                            " straight from each server. The important consequence is what "
                            "happens when you add a server. You get more space, and you "
                            "also get more speed, because computers simply read from one "
                            "more server at once. Compare the block storage twins in this "
                            "collection. There, adding drives gives more space, but "
                            "everything still passes through the controllers, so the "
                            "controllers set the top speed."
                        ),
                        expert=(
                            "Each data server holds a subset of every file's stripes and "
                            "serves them directly to layout-holding clients. A new node "
                            "adds bandwidth as well as capacity because the fan-out widens."
                            " In the block twins, controllers still cap throughput."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="media",
        name="Media",
        blurb=(
            "Flash chosen for concurrency rather than raw capacity — an AI "
            "read pattern is thousands of GPUs pulling different stripes at "
            "once."
        ),
        limits="All-NVMe; sized for parallel mixed IO",
        region_ids=_MEDIA_REGIONS,
        options=[
            CatalogOption(
                id="media-nvme",
                name="All-NVMe flash",
                summary="Dense TLC NVMe striped so no device becomes a hot spot.",
                details=(
                    L(
                        standard=(
                            "The media tier is all-NVMe and deliberately striped "
                            "wide: a training job's access pattern is highly "
                            "concurrent and only semi-predictable, so the design "
                            "goal is that no single device or server ever becomes "
                            "the queue everyone waits in. Capacity per rack "
                            "matters, but sustained concurrent bandwidth is what "
                            "the GPUs actually experience."
                        ),
                        novice=(
                            "The drives in this rack are all NVMe flash, the fastest common"
                            " kind of solid-state drive, and each file is deliberately "
                            "spread across many of them. The reason is the way a training "
                            "job reads. Many readers ask for different pieces at the same "
                            "moment, and the order is only partly predictable. If one drive"
                            " or one server held too much of what everyone wants, it would "
                            "become the queue that everyone waits in. Spreading the data "
                            "wide avoids that. How much a rack can hold matters, but what "
                            "the GPUs actually feel is how much data it can deliver to many"
                            " readers at once, hour after hour."
                        ),
                        expert=(
                            "All-NVMe, striped wide. Training I/O is highly concurrent and "
                            "semi-predictable, so the goal is that no device or server "
                            "becomes the shared queue. Sustained concurrent bandwidth "
                            "matters more than capacity per rack."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="object",
        name="Object tier",
        blurb=(
            "Where the corpus arrives and the archive tail lives. Keeping "
            "it in the same rack removes the copy that starts every "
            "pipeline."
        ),
        limits="Multi-petabyte; S3 with RDMA acceleration",
        region_ids=["protocol-object"],
        options=[
            CatalogOption(
                id="obj-objectscale",
                name="Dell ObjectScale",
                summary="Software-defined S3 at multi-petabyte scale, with S3 over RDMA.",
                details=(
                    L(
                        standard=(
                            "ObjectScale serves the S3 object protocol on dense "
                            "PowerEdge nodes and scales to multi-petabyte data "
                            "lakes. S3 over RDMA pairs object storage with the "
                            "low-latency network protocol so object data can feed "
                            "preprocessing and training directly rather than being "
                            "staged to file first — which, at corpus scale, is the "
                            "difference between hours and days before a job can "
                            "start."
                        ),
                        novice=(
                            "ObjectScale is Dell's object storage. An object store keeps "
                            "each item under a name and hands it over when asked, using a "
                            "web-style protocol called S3, and it has no folders to walk "
                            "through. ObjectScale runs on PowerEdge servers packed with "
                            "drives and grows to data lakes of many petabytes. It can also "
                            "carry S3 over RDMA, a network technique that moves data "
                            "between machines with very little delay and little work for "
                            "their processors. That lets data in the object store feed the "
                            "preparation and training steps directly. Without it, the data "
                            "would first be copied into a file system. For a collection "
                            "this large, that copy is the difference between waiting hours "
                            "and waiting days before a job can start."
                        ),
                        expert=(
                            "S3 on dense PowerEdge nodes, scaling to multi-petabyte data "
                            "lakes. S3 over RDMA lets object data feed preprocessing and "
                            "training directly with no staging to file, which at corpus "
                            "scale is hours versus days to job start."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="block",
        name="Block tier",
        blurb=(
            "The engine that would let an AI storage rack also be ordinary "
            "enterprise infrastructure. Planned, not yet shipping in Exascale."
        ),
        limits="Targeted by Dell for 1H 2027 as an Exascale personality",
        region_ids=["protocol-block"],
        options=[
            CatalogOption(
                id="blk-powerflex",
                name="Dell PowerFlex",
                summary="Software-defined block storage, planned as the fourth personality.",
                details=(
                    L(
                        standard=(
                            "PowerFlex pools server-local media into software-"
                            "defined block volumes with independent compute and "
                            "capacity scaling. It is a shipping product on its "
                            "own; as an Exascale personality Dell targets the "
                            "first half of 2027. Its inclusion is what would make "
                            "Exascale useful beyond AI: the demanding conventional "
                            "databases next to the training job get first-class "
                            "block storage from the same footprint, instead of a "
                            "separate array."
                        ),
                        novice=(
                            "PowerFlex is Dell's software for block storage. Block storage "
                            "gives a computer what looks like a raw disk, which is what "
                            "databases usually want. PowerFlex builds those disks, called "
                            "volumes, in software out of the drives inside many servers, "
                            "and lets the processing power and the storage space grow "
                            "separately. It is a product you can buy today on its own. As a"
                            " personality inside Exascale it is not here yet: Dell targets "
                            "the first half of 2027. It matters because it is the piece "
                            "that would make the rack useful for more than AI. The busy, "
                            "conventional databases sitting next to the training job could "
                            "get proper block storage from the same rack and would not need"
                            " a separate storage array."
                        ),
                        expert=(
                            "Software-defined block volumes pooled from server-local media,"
                            " with compute and capacity scaling independently. Shipping "
                            "standalone; as an Exascale personality Dell targets 1H 2027. "
                            "It would extend the rack to conventional database workloads "
                            "with no separate array."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="client",
        name="Client access paths",
        blurb=(
            "How the GPUs actually reach the data — and how little of the "
            "host CPU gets involved."
        ),
        limits="Lightning client, pNFS, NFS/SMB, S3; RDMA and GPUDirect where supported",
        region_ids=["clients", "fabric"],
        options=[
            CatalogOption(
                id="cli-gpudirect",
                name="GPUDirect Storage",
                summary="Data lands in GPU memory without a host-CPU bounce.",
                details=(
                    L(
                        standard=(
                            "GPUDirect Storage gives the network adapter a direct "
                            "path into GPU memory, skipping the usual copy into "
                            "host memory and back. At AI-factory bandwidth the "
                            "saved copies are not a micro-optimization: host memory "
                            "bandwidth and CPU cycles become a real ceiling long "
                            "before the storage does, and removing the bounce is "
                            "what lets a rack's claimed 6 TB/s actually reach the "
                            "accelerators."
                        ),
                        novice=(
                            "Normally, data arriving from the network is first copied into "
                            "the computer's main memory and then copied again into the "
                            "GPU's memory. GPUDirect Storage removes that detour. The "
                            "network adapter is given a direct path into GPU memory. This "
                            "is not a small tuning trick at the speeds an AI factory needs."
                            " Copying everything through main memory uses up the "
                            "processor's time and the memory's ability to move data, and "
                            "those run out well before the storage does. Skipping the extra"
                            " copies is what allows the 6 terabytes per second that Dell "
                            "claims for a rack to actually arrive at the GPUs."
                        ),
                        expert=(
                            "A direct path from the network adapter into GPU memory, with "
                            "no bounce through host memory. At this bandwidth host memory "
                            "bandwidth and CPU cycles cap throughput before storage does, "
                            "so removing the copy is what lets the claimed 6 TB/s reach the"
                            " accelerators."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cli-pnfs",
                name="pNFS client (standards-based)",
                summary="Parallel access using the in-tree NFS client — no proprietary driver.",
                details=(
                    L(
                        standard=(
                            "Because PowerScale's parallel path is pNFS rather "
                            "than a proprietary protocol, standard Linux clients "
                            "mount it with the in-tree NFS client and get parallel "
                            "access; Dell says no special software or custom "
                            "driver is needed. The Lightning File System is the "
                            "other trade: more speed, with Dell's own client "
                            "software. The standard client is an underrated "
                            "operational property: "
                            "competing parallel file systems often require a "
                            "kernel module matched to the OS version, which turns "
                            "every client upgrade into a storage project."
                        ),
                        novice=(
                            "PowerScale's parallel path uses pNFS, a public standard, and "
                            "not a protocol that only Dell speaks. That means an ordinary "
                            "Linux computer can connect with the NFS software that already "
                            "ships inside Linux and still read in parallel. Dell says no "
                            "special software or custom driver is needed. The Lightning "
                            "File System makes the opposite trade: it is faster, but it "
                            "needs Dell's own client software. Using the standard client is"
                            " worth more than it sounds. Competing parallel file systems "
                            "often need a driver built into the operating system's core (a "
                            "kernel module) that must match the exact operating system "
                            "version. Then every operating system upgrade on a client "
                            "computer turns into a storage project."
                        ),
                        expert=(
                            "The PowerScale path is standard pNFS, so Linux clients mount "
                            "it with the in-tree NFS client; Dell says no special software "
                            "or driver is needed. Lightning trades that for speed with its "
                            "own client. No kernel module pinned to an OS version means "
                            "client upgrades are not storage projects."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fabric",
        name="Storage fabric",
        blurb=(
            L(
                standard=(
                    "A parallel file system generates many-to-one traffic by "
                    "design, so the network's congestion behavior is part of the "
                    "storage design."
                ),
                novice=(
                    "A parallel file system makes many servers send to one computer"
                    " at the same moment, and it does this on purpose. That traffic"
                    " can pile up inside the network. So how the network copes when"
                    " it is crowded has to be considered as part of designing the "
                    "storage."
                ),
                expert=(
                    "Parallel file systems are many-to-one by design, so fabric "
                    "congestion behavior is part of the storage design."
                ),
            )
        ),
        limits="400–800 Gb/s class per client; Ethernet or InfiniBand",
        region_ids=["fabric", "fanout"],
        options=[
            CatalogOption(
                id="fab-spectrumx",
                name="Spectrum-X Ethernet (PowerSwitch SN-series)",
                summary="AI-tuned Ethernet — the subject of this repo's SN6000 twin.",
                details=(
                    L(
                        standard=(
                            "Fan-out reads are incast by construction: many data "
                            "servers answering one client at once, all arriving at "
                            "the same switch port. Spectrum-X's adaptive routing "
                            "and telemetry-driven congestion control exist for "
                            "exactly this, which is why the storage and network "
                            "designs are made together rather than in sequence."
                        ),
                        novice=(
                            "When one computer reads from many storage servers at once, all"
                            " their answers arrive together at the single switch port that "
                            "leads to that computer. Network engineers call this "
                            "many-to-one pile-up incast, and a parallel file system causes "
                            "it on purpose. Spectrum-X is an Ethernet design that deals "
                            "with it in two ways: it steers traffic across different paths "
                            "as conditions change, and it uses live measurements from the "
                            "switches to slow senders down before a port overflows. This is"
                            " why the storage and the network for such a system are "
                            "designed together and not one after the other."
                        ),
                        expert=(
                            "Fan-out reads are incast by construction: many data servers "
                            "answering one client port. Spectrum-X's adaptive routing and "
                            "telemetry-driven congestion control target this, so storage "
                            "and fabric are designed together."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="fab-infiniband",
                name="Quantum InfiniBand",
                summary="The HPC-heritage alternative: lossless, lowest jitter.",
                details=(
                    L(
                        standard=(
                            "Sites with HPC heritage often already run InfiniBand "
                            "for the compute fabric and extend it to storage. "
                            "Lossless delivery and low jitter suit checkpoint "
                            "bursts, where thousands of clients write "
                            "simultaneously and the slowest stream sets the "
                            "duration of the whole pause."
                        ),
                        novice=(
                            "InfiniBand is a kind of network used in supercomputers. Sites "
                            "that come from that world often already use it to connect "
                            "their computing machines, and they extend it to reach the "
                            "storage as well. It does not lose data in transit and its "
                            "delays are steady, which suits checkpoints. A checkpoint is "
                            "the moment a long job saves its progress, and thousands of "
                            "machines write at once. The pause lasts until the slowest of "
                            "those writes finishes, so one slow stream holds everyone up."
                        ),
                        expert=(
                            "HPC sites often extend their existing InfiniBand compute "
                            "fabric to storage. Lossless delivery and low jitter suit "
                            "checkpoint bursts, where the slowest of thousands of "
                            "simultaneous writers sets the pause."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management & observability",
        blurb=(
            "One control plane over every engine — and the place the "
            "question 'is storage why the GPUs are idle?' gets answered."
        ),
        limits="Unified provisioning + AIOps telemetry",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="mgmt-unified",
                name="Unified Exascale management",
                summary="Provision file, parallel file, and object from one place.",
                details=(
                    L(
                        standard=(
                            "Consolidation's operational payoff: one console for "
                            "capacity, performance, and provisioning across "
                            "every engine. Without it, a unified rack would just be "
                            "three products sharing a floor tile — the "
                            "single control plane is what makes it one system."
                        ),
                        novice=(
                            "This is what the people running the rack gain from putting "
                            "everything together. There is one screen for seeing how much "
                            "space is left, how fast things are running, and for setting up"
                            " new storage, and it covers every engine in the rack. Without "
                            "that, a combined rack would only be three products that happen"
                            " to stand on the same patch of floor. The single point of "
                            "control is what makes it one system."
                        ),
                        expert=(
                            "One console for capacity, performance and provisioning across "
                            "every engine. The single control plane is what makes the rack "
                            "one system and not three products on one floor tile."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mgmt-aiops",
                name="CloudIQ / Dell AIOps",
                summary="Capacity forecasting and anomaly detection across the fleet.",
                details=(
                    L(
                        standard=(
                            "The storage fleet reports into Dell's AIOps platform "
                            "(this repo's CloudIQ twin): capacity forecasting says "
                            "when the corpus outgrows the rack, and performance "
                            "anomaly detection catches the noisy-neighbor job that "
                            "is quietly starving a training run of bandwidth."
                        ),
                        novice=(
                            "The storage reports its measurements to Dell's AIOps platform,"
                            " a service that watches equipment and looks for trouble "
                            "automatically (the CloudIQ twin in this collection shows how)."
                            " Two of its jobs matter here. Capacity forecasting predicts "
                            "when the data will outgrow the rack. Performance anomaly "
                            "detection spots unusual behaviour, such as one job quietly "
                            "using so much of the rack's speed that a training run next to "
                            "it goes hungry. Engineers call that job a noisy neighbour."
                        ),
                        expert=(
                            "Telemetry feeds Dell's AIOps platform (the CloudIQ twin): "
                            "capacity forecasting for when the corpus outgrows the rack, "
                            "and performance anomaly detection for the noisy neighbor "
                            "starving a training run."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="services",
        name="Validated designs & services",
        blurb=(
            "Storage for an AI factory is sized against GPU count and "
            "checkpoint policy, not against terabytes — which is a "
            "different skill."
        ),
        limits="Sized per AI Factory design; residencies available",
        region_ids=[],
        options=[
            CatalogOption(
                id="svc-aidataplatform",
                name="Dell AI Data Platform validated designs",
                summary="Storage sized and tested against the compute it feeds.",
                details=(
                    L(
                        standard=(
                            "Dell's AI Data Platform designs size the storage tier "
                            "against a specific GPU fleet and checkpoint cadence, "
                            "with the compute, fabric, and storage integration "
                            "tested before delivery. The sizing question is "
                            "unfamiliar to most storage teams: not 'how many "
                            "petabytes' but 'how many GB/s per GPU, and how long "
                            "may a checkpoint pause the fleet?'"
                        ),
                        novice=(
                            "Dell's AI Data Platform designs are worked-out plans. They "
                            "choose the amount of storage to match a particular set of GPUs"
                            " and how often the job saves its progress (its checkpoints), "
                            "and the computing, network and storage are tested together "
                            "before delivery. The question being answered is one most "
                            "storage teams have not met before. They are used to asking how"
                            " many petabytes are needed. Here the question is how many "
                            "gigabytes per second each GPU needs, and how long a checkpoint"
                            " is allowed to pause the whole fleet."
                        ),
                        expert=(
                            "Validated designs that size storage against a specific GPU "
                            "fleet and checkpoint cadence, with compute, fabric and storage"
                            " integration tested before delivery. The sizing unit is GB/s "
                            "per GPU and allowable checkpoint pause, not petabytes."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="svc-residency",
                name="Data engineering residency",
                summary="Help getting the corpus into shape before the GPUs wait on it.",
                details=(
                    L(
                        standard=(
                            "Most AI projects lose more time to data preparation "
                            "than to training. Residency services cover the "
                            "pipeline work — ingest, curation, format conversion, "
                            "tiering policy — so the expensive compute arrives to "
                            "find data that is actually ready to be read at speed."
                        ),
                        novice=(
                            "Most AI projects lose more time getting their data ready than "
                            "they spend on training. Residency services are Dell "
                            "specialists who work alongside the team on that preparation: "
                            "bringing the data in (ingest), sorting out what is worth "
                            "keeping (curation), converting it to the formats the job "
                            "reads, and setting the rules for which data sits on fast "
                            "storage and which on slower storage (tiering policy). The aim "
                            "is that when the expensive GPUs arrive, the data is already in"
                            " a state where it can be read at full speed."
                        ),
                        expert=(
                            "Most AI projects lose more time to data preparation than to "
                            "training. Residencies cover ingest, curation, format "
                            "conversion and tiering policy so the data is ready when the "
                            "compute lands."
                        ),
                    )
                ),
            ),
        ],
    ),
]
