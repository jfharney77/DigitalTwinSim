"""Cluster anatomy data: one OneFS cluster drawn as three node pools.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized.

The drawing is organized to make one comparison unavoidable. Three columns
are three node pools: a flash pool, the H710 pool and the A310 pool. Each
column stacks the same rows: the pool, its processors, its drives, its cache
SSDs (hard-disk pools only) and its three read ceilings. The H710 and A310
columns are identical in every row but one, the processor, and
``tests/test_anatomy.py`` pins that: same geometry, same drive count, half
the cores. Across the top, one namespace spans all three columns, the only
region that does.

Every hardware count on the map comes from ``engine.pools()``, which carries
what Dell's product pages state. The ceilings come from the engine's model
and are illustrative.
"""

from __future__ import annotations

from .engine import CONSTANTS, FILE_PATH, POLICY, pools
from .leveling import L
from .models import ClusterAnatomy, ClusterRegion, Pool, SourceLink, Stat

POOLS: list[Pool] = pools()
_BY_ID = {p.id: p for p in POOLS}

_COLUMN_X = {"flash": 2.0, "h710": 35.0, "a310": 68.0}
_COLUMN_W = 30.0

URL_H710 = "https://www.dell.com/en-us/shop/ipovw/powerscale-h710"
URL_A310 = "https://www.dell.com/en-us/shop/ipovw/powerscale-a310"
URL_F910 = "https://www.dell.com/en-us/shop/ipovw/powerscale-f910"
URL_SMARTPOOLS = "https://www.dell.com/en-us/infohub/articles/storage-tiering-with-dell-powerscale-smartpools"
URL_PLATFORM_UPDATE = "https://www.dell.com/en-us/infohub/articles/powerscale-platform-update"
URL_BLOG = "https://www.dell.com/en-us/blog/the-smarter-data-strategy-is-a-tiered-data-strategy/"
URL_SS_HYBRID = "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h16071-ss-powerscale-hybrid-nodes.pdf"
URL_SS_ARCHIVE = "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h16072-ss-powerscale-archive-nodes.pdf"


def _n(value: float) -> str:
    return f"{value:,.0f}"


def _pool_desc(p: Pool) -> str:
    if p.id == "flash":
        return L(
            novice=(
                "A node pool is a group of storage computers (nodes) of the same "
                "hardware type inside one cluster. This is the flash pool: "
                f"{p.nodes} PowerScale F910 nodes, each holding {p.drives_per_node} "
                "fast solid-state drives. New files land here. The pool is in the "
                "picture so the file has somewhere fast to start. This twin is "
                "about the two hard-disk pools beside it. A pool is not a folder: "
                "moving a file into or out of this pool does not change where the "
                "file appears in the directory tree."
            ),
            standard=(
                f"The flash pool: {p.nodes} PowerScale F910 nodes, {p.drives_per_node} "
                "NVMe drives each. A node pool is OneFS's grouping of nodes of one "
                "hardware class; file pool policies place files on pools. New files "
                "land here. It is drawn so the file has a fast place to start; the "
                "twin's subject is the two hard-disk pools to its right. A pool is "
                "a set of nodes, not a directory."
            ),
            expert=(
                f"Flash node pool: {p.nodes} F910 nodes, {p.drives_per_node} NVMe "
                "each. Ingest target. A pool is a node set, not a directory."
            ),
        )
    other = "A310" if p.id == "h710" else "H710"
    role = "hybrid" if p.id == "h710" else "archive"
    return L(
        novice=(
            f"This is the {p.name}: one chassis (a box that fits in a rack) "
            f"holding {p.nodes} PowerScale {p.id.upper()} nodes, the smallest "
            f"number OneFS accepts for this kind of hardware. Dell sells the "
            f"{p.id.upper()} as its {role} node. The {p.nodes} nodes share "
            f"{p.drives} hard disks, {p.drives_per_node} each. Now compare it "
            f"with the {other} pool next to it. The box and the disks are the "
            "same. Only the computer inside each node differs. A pool is not a "
            "folder, so a file that moves here keeps its address."
        ),
        standard=(
            f"The {p.name}: one chassis of {p.nodes} PowerScale {p.id.upper()} "
            f"nodes, Dell's {role} platform, sharing {p.drives} hard drives at "
            f"{p.drives_per_node} per node. Four nodes, one chassis, is the "
            "minimum node pool for chassis-based hardware. Read it against the "
            f"{other} pool beside it: Dell's pages give the two the same chassis "
            "and the same drive table, and a different node. A pool is a set of "
            "nodes, not a directory."
        ),
        expert=(
            f"{p.name}: one chassis, {p.nodes} {p.id.upper()} ({role}) nodes, "
            f"{p.drives} HDDs. Same chassis and drive table as the {other}; "
            "different node."
        ),
    )


def _cpu_desc(p: Pool) -> str:
    cpu_rate = _n(p.cpu_ceiling_mbps)
    per_core = _n(CONSTANTS["mbps_per_core"].value)
    if p.id == "flash":
        return L(
            novice=(
                f"The processors of the flash nodes. Dell's page lists two "
                f"24-core processors in each F910 node, so {p.cores_per_node} "
                "cores a node. Every byte a node reads has to be checked, put "
                "back in order and sent to whoever asked, and that is processor "
                f"work. In this twin's model the pool's processors can carry "
                f"{cpu_rate} megabytes a second. That number is illustrative."
            ),
            standard=(
                f"Processors of the flash pool: Dell's F910 page lists \"{p.cpu_label}\", "
                f"{p.cores_per_node} cores a node, with {p.memory_gb} GB of memory. "
                f"At the model's {per_core} MB/s per core (illustrative) the pool's "
                f"processor ceiling is {cpu_rate} MB/s."
            ),
            expert=(
                f"F910: {p.cores_per_node} cores, {p.memory_gb} GB a node. Cpu "
                f"ceiling {cpu_rate} MB/s (illustrative)."
            ),
        )
    other = _BY_ID["a310" if p.id == "h710" else "h710"]
    relation = "twice" if p.id == "h710" else "half"
    return L(
        novice=(
            f"The processor in each {p.id.upper()} node. Dell's page lists one "
            f"processor with {p.cores_per_node} cores, and {p.memory_gb} gigabytes "
            f"of memory. That is {relation} the cores and {relation} the memory of "
            f"an {other.id.upper()} node, which has {other.cores_per_node} cores "
            f"and {other.memory_gb} gigabytes. This row is the only place the two "
            "hard-disk pools differ. Reading a file is processor work as well as "
            "disk work: every piece is checked, put in order and sent out. In "
            f"this twin's model these processors can carry {cpu_rate} megabytes a "
            "second across the pool. That number is illustrative."
        ),
        standard=(
            f"The processor of each {p.id.upper()} node. Dell's page: "
            f"\"{p.cpu_label}\", with {p.memory_gb} GB of memory. That is "
            f"{relation} the cores and {relation} the memory of the "
            f"{other.id.upper()} ({other.cores_per_node} cores, {other.memory_gb} "
            f"GB). It is the one row in which the two hard-disk pools differ. At "
            f"the model's {per_core} MB/s per core (illustrative, the same for "
            f"both) the pool's processor ceiling is {cpu_rate} MB/s."
        ),
        expert=(
            f"{p.id.upper()}: {p.cores_per_node} cores, {p.memory_gb} GB a node; "
            f"{relation} the {other.id.upper()}. Cpu ceiling {cpu_rate} MB/s "
            "(illustrative)."
        ),
    )


def _media_desc(p: Pool) -> str:
    disk_rate = _n(p.disk_ceiling_mbps)
    if p.id == "flash":
        return L(
            novice=(
                f"The drives of the flash pool: {p.drives_per_node} solid-state "
                f"drives in each of {p.nodes} nodes, {p.drives} in all. They have "
                "no moving parts and are far faster than hard disks, and they "
                "cost more for each terabyte. In this cluster they are "
                f"{p.drive_tb:g} terabytes each, so the pool holds {_n(p.raw_tb)} "
                "terabytes before protection."
            ),
            standard=(
                f"Drives of the flash pool: {p.drives_per_node} NVMe SSDs in each "
                f"of {p.nodes} F910 nodes. At {p.drive_tb:g} TB (one of the sizes "
                f"Dell lists) the pool is {_n(p.raw_tb)} TB raw. Their combined "
                f"sequential ceiling in the model is {disk_rate} MB/s "
                "(illustrative), far above what the processors can carry."
            ),
            expert=(
                f"{p.drives} NVMe SSDs, {p.drive_tb:g} TB each: {_n(p.raw_tb)} TB "
                f"raw. Disk ceiling {disk_rate} MB/s (illustrative)."
            ),
        )
    other = "A310" if p.id == "h710" else "H710"
    return L(
        novice=(
            f"The hard disks of the {p.name}. Dell's page says sixty 3.5-inch "
            f"hard disks in each chassis, {p.drives_per_node} for each of the "
            f"{p.nodes} nodes. A hard disk stores data on spinning platters. It "
            "is slower than a solid-state drive and much cheaper for each "
            "terabyte, which is why old files end up here. Count the marks: "
            f"there are {p.drives}, exactly as many as in the {other} pool. In "
            f"this cluster each disk is {p.drive_tb:g} terabytes, so the pool "
            f"holds {_n(p.raw_tb)} terabytes before protection. Streaming "
            f"together they could deliver about {disk_rate} megabytes a second, "
            "an illustrative figure."
        ),
        standard=(
            f"The drives of the {p.name}: Dell's {p.id.upper()} page gives "
            f"\"60 HDD drives (3.5 in.) per chassis\" and {p.drives_per_node} per "
            f"node, in sizes from 2 to 24 TB. The {other} page gives the same "
            f"rows. Here they are {p.drive_tb:g} TB drives, {_n(p.raw_tb)} TB raw. "
            f"At an illustrative 200 MB/s per drive the pool's disk ceiling is "
            f"{disk_rate} MB/s, the same number as the {other} pool's, because "
            "the disks are the same."
        ),
        expert=(
            f"{p.drives} x {p.drive_tb:g} TB 3.5-inch HDDs, {_n(p.raw_tb)} TB raw; "
            f"identical to the {other} pool. Disk ceiling {disk_rate} MB/s "
            "(illustrative)."
        ),
    )


def _cache_desc(p: Pool) -> str:
    return L(
        novice=(
            f"Each {p.id.upper()} node also carries one or two solid-state "
            "drives, which Dell's page calls cache SSDs. Dell offers them in "
            "four sizes and says how many a node gets depends on the size and "
            "number of its hard disks. The product page does not say what they "
            "cache. Dell's SmartPools paper says OneFS turns on a read cache "
            "called L3 cache by default for any new node pool that has SSDs. A "
            "read cache keeps copies of recently used data on fast storage so "
            "the slow disks are asked less often. This twin's read-rate model "
            "leaves the cache out, so the numbers are for a file that is not in "
            "it."
        ),
        standard=(
            f"Cache SSDs of the {p.id.upper()} nodes. Dell's page: 800 GB, 1.6 TB, "
            "3.2 TB or 7.68 TB, one or two per node, the count set by HDD size "
            "and count. The page does not state their use. Dell's SmartPools "
            "paper says L3 cache (SmartFlash read caching) is enabled by default "
            "on any new node pool containing SSDs and then consumes all of the "
            "pool's SSDs. The read-rate model here does not include a cache hit."
        ),
        expert=(
            f"{p.id.upper()} cache SSDs: 800 GB to 7.68 TB, 1 or 2 a node. Use "
            "unstated on the product page; L3 cache is the OneFS default for a "
            "new pool with SSDs. Not modelled in the ceilings."
        ),
    )


def _ceil_desc(p: Pool) -> str:
    d, c, n = _n(p.disk_ceiling_mbps), _n(p.cpu_ceiling_mbps), _n(p.network_ceiling_mbps)
    name = {"disk": "the disks", "cpu": "the processors", "network": "the network ports"}[p.read_limiter]
    return L(
        novice=(
            f"Three limits on how fast a file on the {p.name} can be read from "
            "start to finish. The drives can deliver only so much. The "
            "processors can handle only so much. The network ports can carry "
            f"only so much. Here the three limits are {d}, {c} and {n} megabytes "
            "a second. The file can go no faster than the lowest of them, and "
            f"on this pool that is {name}. The bar for that limit is the "
            "highlighted one. All three numbers are illustrative: Dell publishes "
            "no speed for these products."
        ),
        standard=(
            f"The {p.name}'s three ceilings on a sequential read striped across "
            f"its {p.nodes} nodes: disk {d} MB/s, processor {c} MB/s, network "
            f"{n} MB/s. The read rate is the least of the three, so {name} bind "
            f"at {_n(p.read_mbps)} MB/s. The rates are illustrative constants; "
            "neither Dell page gives a throughput figure."
        ),
        expert=(
            f"{p.name} ceilings: disk {d}, cpu {c}, network {n} MB/s. Binds on "
            f"{p.read_limiter} at {_n(p.read_mbps)} MB/s. Illustrative."
        ),
    )


def _column(p: Pool) -> list[ClusterRegion]:
    x = _COLUMN_X[p.id]
    drives = (
        f"{p.drives} NVMe SSDs" if p.id == "flash" else f"{p.drives} hard disks, {p.drives_per_node} per node"
    )
    out = [
        ClusterRegion(
            id=f"pool-{p.id}", kind="pool", label=f"{p.name}: {p.nodes} nodes",
            x=x, y=10, w=_COLUMN_W, h=5, description=_pool_desc(p),
        ),
        ClusterRegion(
            id=f"cpu-{p.id}", kind="cpu", label=f"{p.cores_per_node} cores per node",
            x=x, y=16.5, w=_COLUMN_W, h=6, description=_cpu_desc(p),
        ),
        ClusterRegion(
            id=f"media-{p.id}", kind="media", label=drives,
            x=x, y=24, w=_COLUMN_W, h=11, description=_media_desc(p),
        ),
    ]
    if p.id != "flash":
        out.append(
            ClusterRegion(
                id=f"cache-{p.id}", kind="cache", label="Cache SSDs, 1 or 2 per node",
                x=x, y=36.5, w=_COLUMN_W, h=4, description=_cache_desc(p),
            )
        )
    out.append(
        ClusterRegion(
            id=f"ceil-{p.id}", kind="metrics", label="Read ceilings",
            x=x, y=42, w=_COLUMN_W, h=8.5, description=_ceil_desc(p),
        )
    )
    return out


_RULES = "; ".join(f"{r.matches} goes to the {_BY_ID[r.target].name}" for r in POLICY)

ANATOMY = ClusterAnatomy(
    id="powerscale-h710-a310",
    name="Dell PowerScale H710 and A310",
    vendor="Dell Technologies",
    form_factor="4U chassis of four nodes, sixty 3.5-inch hard drives",
    generation="H710 hybrid node and A310 archive node",
    year=2025,
    width=100,
    height=60,
    pools=POOLS,
    overview=L(
        novice=(
            "The PowerScale H710 and A310 are Dell's two current storage nodes "
            "built on spinning hard disks. A node is one storage computer; "
            "several of them run Dell's OneFS software together as one cluster "
            "with one shared file system. Dell calls the H710 a hybrid node and "
            "the A310 an archive node. Put the two product pages side by side "
            "and the storage is the same: a chassis of four nodes and sixty "
            "hard disks, fifteen per node, from 120 terabytes to 1.4 petabytes. "
            "What differs is the computer in each node. The H710 has a 16-core "
            "processor and 192 gigabytes of memory. The A310 has an 8-core "
            "processor and 96 gigabytes. So choosing between them is choosing "
            "how much computer stands in front of each disk. The map shows one "
            "cluster with three groups of nodes, called node pools: a flash "
            "pool, an H710 pool and an A310 pool. One file moves between them "
            "as it gets older. Its address never changes, and its reading speed "
            "does. Every speed shown is illustrative."
        ),
        standard=(
            "The PowerScale H710 (hybrid) and A310 (archive) are Dell's current "
            "hard-disk platforms for OneFS clusters. Their product pages give "
            "them the same chassis: four nodes, sixty 3.5-inch drives at fifteen "
            "per node, 120 TB to 1.4 PB raw, in clusters of 4 to 252 nodes. The "
            "node differs: a 16-core Xeon 5416S and 192 GB in the H710, an "
            "8-core Xeon 3408U and 96 GB in the A310. A buyer choosing between "
            "them is choosing processor and memory per spindle, not terabytes. "
            "The map draws one cluster as three node pools under one namespace. "
            "A SmartPools file pool policy moves one file from flash to the H710 "
            "pool to the A310 pool; its path never changes, and its read "
            "ceiling falls at each move for a reason the map names. Every rate "
            "is an illustrative constant: Dell publishes no throughput for "
            "either product."
        ),
        expert=(
            "H710 (hybrid) and A310 (archive): same 4-node, 60-HDD chassis, "
            "120 TB to 1.4 PB; 16 cores and 192 GB against 8 cores and 96 GB "
            "per node. One cluster, three node pools, one namespace. A file "
            "pool policy moves a file flash to H710 to A310; path constant, "
            "read ceiling falls, binding ceiling named. Rates illustrative."
        ),
    ),
    regions=[
        ClusterRegion(
            id="namespace", kind="namespace", label="One namespace: /ifs",
            x=2, y=2, w=96, h=6,
            description=L(
                novice=(
                    "The namespace is the single tree of folders and files that "
                    "everyone using the cluster sees. On OneFS it starts at "
                    "/ifs. It is drawn as one band across all three node pools "
                    "because it belongs to none of them. A file's address, "
                    f"called its path, such as {FILE_PATH}, says where the file "
                    "is in this tree. It does not say which pool's disks hold "
                    "it. That is why a file can change pool and keep its path. "
                    "There is no pointer left behind and nothing to fetch back."
                ),
                standard=(
                    "The one OneFS file system, rooted at /ifs, spanning every "
                    "node of every pool. A path names a place in this tree, not "
                    "a node pool, so moving a file's blocks between pools "
                    "leaves the path alone. Dell's SmartPools paper: file pool "
                    "tiering does \"not involve file stubbing or other file "
                    "system modifications\". It is the only region on the map "
                    "that spans all three pools."
                ),
                expert=(
                    "One file system at /ifs over all pools. Paths name tree "
                    "positions, not pools; tiering is a restripe with no stub."
                ),
            ),
        ),
        *[r for p in POOLS for r in _column(p)],
        ClusterRegion(
            id="interconnect", kind="interconnect", label="Back-end network between nodes",
            x=2, y=52.5, w=60, h=5.5,
            description=L(
                novice=(
                    "A private network that only the nodes use to talk to each "
                    "other. When a file moves from one pool to another, its "
                    "pieces travel over this network. Dell's pages list the "
                    "same choices for both the H710 and the A310: two "
                    "InfiniBand links, two 100-gigabit Ethernet ports, or two "
                    "25-gigabit Ethernet ports on each node. The computers "
                    "that use the storage never see this network. They connect "
                    "through separate front-end ports."
                ),
                standard=(
                    "The back-end network between nodes. A SmartPools move "
                    "restripes a file's blocks across it. Dell lists the same "
                    "back-end options per node for both products: 2 InfiniBand "
                    "QDR, 2 x 100 GbE or 2 x 25 GbE. Clients use the separate "
                    "front end (2 x 100 GbE or 2 x 25 GbE per node), which is "
                    "what the network ceiling counts."
                ),
                expert=(
                    "Back end per node: 2 x InfiniBand QDR, 2 x 100 GbE or "
                    "2 x 25 GbE, identical on both products. Carries restripes."
                ),
            ),
        ),
        ClusterRegion(
            id="policy", kind="policy", label="SmartPools job",
            x=65, y=52.5, w=33, h=5.5,
            description=L(
                novice=(
                    "SmartPools is the OneFS feature that decides which node "
                    "pool each file belongs on. An administrator writes rules, "
                    "called file pool policies, and a housekeeping job checks "
                    "files against them. Dell's paper says the job's default "
                    "schedule is every day at 10 p.m. The rules are tried in "
                    "order and the first one that fits wins. This twin's "
                    f"cluster has three rules: {_RULES}. The rules are this "
                    "twin's own, written to show a move in each direction."
                ),
                standard=(
                    "SmartPools file pool policies and the job that applies "
                    "them. Dell's SmartPools paper: policies can match on "
                    "path, name, size and created, modified or accessed time; "
                    "the job defaults to daily at 10 p.m.; a file takes the "
                    f"first rule it fits. This cluster's rules, in order: "
                    f"{_RULES}. They are this twin's stated policy, not a Dell "
                    "default."
                ),
                expert=(
                    f"File pool policy, first match wins: {_RULES}. Job default "
                    "daily 22:00. The rules are this twin's."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Chassis (both)", value="4 nodes, 60 x 3.5-inch HDD, 15 per node"),
        Stat(label="HDD sizes (both)", value="2, 4, 8, 12, 16, 20, 24 TB"),
        Stat(label="Chassis raw (both)", value="120 TB to 1.4 PB"),
        Stat(label="Cluster (both)", value="1 to 63 chassis, 4 to 252 nodes, 120 TB to 75 PB"),
        Stat(label="H710 node", value="Intel 5416S, 16 cores, 192 GB"),
        Stat(label="A310 node", value="Intel 3408U, 8 cores, 96 GB"),
        Stat(label="Cache SSDs (both)", value="800 GB, 1.6, 3.2 or 7.68 TB; 1 or 2 per node"),
        Stat(label="Front end per node (both)", value="2 x 100 GbE or 2 x 25 GbE"),
        Stat(label="Back end per node (both)", value="2 x InfiniBand QDR, 2 x 100 GbE or 2 x 25 GbE"),
        Stat(label="Chassis height (both)", value="17.8 cm / 7 in, which is 4 rack units"),
        Stat(label="Power supply", value="H710: 1800 W unit; A310: 1100 W unit; count unpublished"),
        Stat(label="Software (both)", value="OneFS 9.11.0.0 or later; SmartPools and CloudPools tiering"),
        Stat(label="Throughput", value="Unpublished; every rate in this twin is illustrative"),
    ],
    photo=None,
    sources=[
        SourceLink(label="Dell PowerScale H710 product page (read 2026-12-05)", url=URL_H710),
        SourceLink(label="Dell PowerScale A310 product page (read 2026-12-05)", url=URL_A310),
        SourceLink(
            label="Dell PowerScale F910 product page: the flash pool's node (read 2026-12-05)",
            url=URL_F910,
        ),
        SourceLink(
            label="Storage Tiering with Dell PowerScale SmartPools, H8321.29, November 2026: node pools, file pool policies, no stubbing, job schedule, L3 cache default",
            url=URL_SMARTPOOLS,
        ),
        SourceLink(
            label="PowerScale platform update (Dell Info Hub): the previous H700 and A300 generation, SSDs for L3 cache",
            url=URL_PLATFORM_UPDATE,
        ),
        SourceLink(
            label="The Smarter Data Strategy is a Tiered Data Strategy (Dell blog, 25 June 2025): H710, H7100, A310 and A3100 announced",
            url=URL_BLOG,
        ),
        SourceLink(
            label="PowerScale hybrid nodes spec sheet h16071 (not opened: HTTP 403 on 2026-12-05)",
            url=URL_SS_HYBRID,
        ),
        SourceLink(
            label="PowerScale archive nodes spec sheet h16072 (not opened: HTTP 403 on 2026-12-05)",
            url=URL_SS_ARCHIVE,
        ),
    ],
)
