"""Anatomy data: a PowerScale cluster with two node pools, and one F910 opened.

The layout is data, in a normalized coordinate space the frontend renders as
SVG. Geometry is stylized; it is a mental model, not a rack drawing.

The upper half is the cluster. One namespace bar runs across the top and is
the only cluster region that covers both pools. Under it sit two node pools,
each a bar over its own nodes: four F600 nodes on the left, three F910 nodes
on the right, with the file pool policy drawn between them because it is the
only thing that moves data from one side to the other. ``tests/test_anatomy.py``
pins that no node sits under the wrong pool bar.

The lower half is one F910 with the lid off: the 2U chassis it inherits from
the PowerEdge R760, its 24 front NVMe bays, and what sits behind them.

Every figure in a description or a stat is one Dell states on a page listed in
``sources`` (and in ``sources.json`` with how it was read), unless the text
says it is illustrative.
"""

from __future__ import annotations

from .engine import BAYS, F600_NODES, F910_NODES
from .leveling import L
from .models import ClusterAnatomy, ClusterRegion, SourceLink, Stat, TwinLink

ARTICLE = "https://www.dell.com/en-us/infohub/articles/powerscale-all-flash-f210-f710-f910"
PRODUCT_PAGE = "https://www.dell.com/en-us/shop/povw/powerscale-f910"
SMARTPOOLS = "https://www.dell.com/en-us/infohub/articles/storage-tiering-with-dell-powerscale-smartpools"
ONEFS = "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-operating-system"

_F600_NODE_DESC = L(
    novice=(
        "One of the four nodes the cluster started with. A node is a storage "
        "computer with its own processors, memory, network ports and drives. "
        "This one is an F600, an older all-flash model. The four of them make "
        "up the first node pool, and at the start of the story they hold "
        "every file in the cluster. The number of drives and their size are "
        "illustrative here: they were chosen for this twin and are not taken "
        "from a Dell page."
    ),
    standard=(
        "One of the four F600 nodes the cluster began with. Together they are "
        "the first node pool and, until the policy runs, hold all of the "
        "cluster's data. Dell's density table puts the F600 at 245 TB per "
        "rack unit against the F910's 360 TB. This node's drive count and "
        "drive size are illustrative."
    ),
    expert=(
        "F600 node, member of the original pool. 245 TB per RU in Dell's "
        "density table. Drive configuration here is illustrative."
    ),
)

_F910_NODE_DESC = L(
    novice=(
        "One of the three new nodes. It is an F910, the densest all-flash "
        "node in Dell's PowerScale range, and the lower half of this map "
        "shows what is inside one. It is drawn taller than the old nodes "
        "because it takes up two rack units. The three F910 nodes cannot be "
        "added to the old pool, so they make a pool of their own. They are "
        "dark until the story reaches the step where they join."
    ),
    standard=(
        "One of the three F910 nodes added to the cluster, opened in the "
        "lower half of the map. Dell calls the F910 the densest all-flash "
        "PowerScale node. It is 2U, and is drawn taller than the F600s for "
        "that reason. The three do not extend the F600 pool; they form the "
        "second pool. Dark until the trace admits them."
    ),
    expert=(
        "F910 node, 2U, member of the second pool once three have joined. "
        "Not an extension of the F600 pool."
    ),
)

_BAY_DESC = L(
    novice=(
        "One of the 24 drive bays across the front of an F910. A bay is a "
        "slot that a drive slides into. Every bay takes an NVMe solid-state "
        "drive, a kind of flash storage with no moving parts that connects "
        "to the processor more directly than older drive types. Dell's "
        "product page lists drives of 3.84, 7.68, 15.36 and 30.72 terabytes. "
        "The trace fills all 24 bays with 15.36 terabyte drives, which makes "
        "368.64 terabytes in one node. That choice of size is illustrative. "
        "The drives in one node are not a protected group of their own: "
        "OneFS protects each file by spreading it over several nodes in the "
        "pool."
    ),
    standard=(
        "One of the F910's 24 front NVMe SSD bays. Dell's product page lists "
        "3.84 TB and 7.68 TB TLC drives and 15.36 TB and 30.72 TB QLC drives, "
        "and gives the node's raw capacity as 92 TB at the small end, which "
        "is 24 bays of 3.84 TB. The trace uses 15.36 TB drives, 368.64 TB a "
        "node; the size is this twin's choice. A node's drives are not a "
        "RAID group: protection is per file, across the nodes of the pool."
    ),
    expert=(
        "One of 24 front NVMe bays. Listed sizes: 3.84 and 7.68 TB TLC, "
        "15.36 and 30.72 TB QLC. Trace uses 15.36 TB (illustrative): 368.64 "
        "TB raw per node. Protection is per file across the pool."
    ),
)

_F600_X = [2.0, 13.0, 24.0, 35.0]
_F910_X = [56.0, 70.5, 85.0]

ANATOMY = ClusterAnatomy(
    id="powerscale-f910",
    name="Dell PowerScale F910 in a two-pool cluster",
    vendor="Dell Technologies",
    form_factor="2U all-flash scale-out NAS node, 24 NVMe bays",
    generation="PowerEdge R760 chassis, OneFS 9.8 or later",
    year=2024,
    width=100,
    height=60,
    overview=L(
        novice=(
            "The top half of this picture is a storage cluster: a group of "
            "storage computers, called nodes, that act as one shared drive. "
            "The long bar across the top is that one shared drive, the "
            "namespace, which is a single tree of folders starting at /ifs. "
            "Under it are two groups of nodes, called node pools. On the left "
            "are four older nodes, model F600. On the right are three new "
            "ones, model F910. A pool is a group of nodes alike enough for "
            "the cluster's software, OneFS, to spread each file across them, "
            "and a pool needs at least three nodes. The F910 cannot be put in "
            "the F600's pool, so it arrives as a pool of its own. The narrow "
            "block between the pools is the rule that decides which files "
            "live on which pool. The bottom half of the picture is one F910 "
            "with the cover off. It is two rack units tall, it is built on "
            "the chassis of a Dell server called the PowerEdge R760, and it "
            "has 24 drive bays across the front."
        ),
        standard=(
            "The upper half of the map is a PowerScale cluster with two node "
            "pools under one namespace. Four F600 nodes are the original "
            "pool; three F910 nodes are the pool that was added. A node pool "
            "is a group of like nodes that files are striped and protected "
            "across, and Dell's rule is a minimum of three nodes to create "
            "one. The F910 is node-pool compatible with the F900 and with "
            "nothing else Dell names, so in a cluster of F600s it forms its "
            "own pool, and a SmartPools file pool policy, drawn between the "
            "pools, decides what data lives there. The lower half is one "
            "F910 opened: a 2U chassis based on the PowerEdge R760, 24 NVMe "
            "bays, two Xeon 6442Y processors, 512 GB of memory, a 32 GB "
            "persistent-memory journal and 100 GbE back-end ports. The "
            "parent twin, DellPowerScale, draws six identical nodes, so "
            "pools never appear in it; this map is what it leaves out."
        ),
        expert=(
            "Upper half: one namespace over two node pools, four F600s and "
            "three F910s, with the file pool policy between them. Minimum "
            "three nodes per pool; the F910 is pool-compatible with the F900 "
            "only. Lower half: one F910, 2U on the R760 chassis, 24 NVMe "
            "bays, 2x Xeon 6442Y, 512 GB, 32 GB SDPM journal, 2x 100 GbE "
            "back end."
        ),
    ),
    regions=[
        ClusterRegion(
            id="clients", kind="client", label="Clients",
            x=35, y=1.5, w=30, h=4,
            description=L(
                novice=(
                    "The computers and programs that use the storage. They "
                    "open folders under /ifs and read and write files. They "
                    "connect to the nodes over the ordinary data-centre "
                    "network, which is called the front end. They never see "
                    "pools. A client asks for a file by its folder path, and "
                    "which pool holds the file is the cluster's business."
                ),
                standard=(
                    "The machines and applications that mount /ifs over the "
                    "front-end network. They address files by path. Which "
                    "node pool a file sits in is not visible to them, which "
                    "is why a policy can move data between pools while "
                    "clients keep working."
                ),
                expert=(
                    "Front-end clients of /ifs. They address by path; pool "
                    "placement is invisible to them."
                ),
            ),
        ),
        ClusterRegion(
            id="namespace", kind="namespace", label="One namespace: /ifs",
            x=2, y=7, w=96, h=5,
            description=L(
                novice=(
                    "The one shared file system. It is a single tree of "
                    "folders that starts at /ifs, and everything stored on "
                    "the cluster is somewhere in that tree. It is drawn as "
                    "one bar across both pools because it does cover both. "
                    "Adding a pool makes the tree's home bigger. It does not "
                    "make a second tree. In the trace there are four folders, "
                    "and their names are the same on the last step as on the "
                    "first."
                ),
                standard=(
                    "The single OneFS file system, rooted at /ifs. Dell's "
                    "wording is that each cluster operates within a single "
                    "volume and namespace with the file system distributed "
                    "across all nodes. It is the only cluster region drawn "
                    "across both pools. A second pool enlarges it; it does "
                    "not add a namespace. The trace carries the directory "
                    "list on every step, and it never changes."
                ),
                expert=(
                    "The single file system at /ifs, spanning both pools. A "
                    "new pool extends it. The path set is constant across "
                    "the trace."
                ),
            ),
        ),
        ClusterRegion(
            id="pool-f600", kind="pool", label="Node pool: F600",
            x=2, y=13.5, w=42, h=4,
            description=L(
                novice=(
                    "The first node pool: the four F600 nodes below this bar. "
                    "A node pool is a group of nodes that are alike. OneFS "
                    "cuts each file into pieces and spreads the pieces, with "
                    "some extra protective data, over the nodes of one pool. "
                    "So a pool is the group that keeps a file safe if a node "
                    "fails. At the start this pool holds everything and is "
                    "81% full. At the end it holds 60 terabytes and is 33% "
                    "full. Those amounts are illustrative."
                ),
                standard=(
                    "The original node pool, four F600 nodes. Dell defines "
                    "node pools as groups of disk pools spread across similar "
                    "storage nodes, and a file normally exists in its "
                    "entirety within one node pool. This pool holds all 150 "
                    "TB at the start of the trace, 81% of its usable space, "
                    "and 60 TB at the end. The amounts are illustrative."
                ),
                expert=(
                    "Original pool, four F600s. Files are normally whole "
                    "within one node pool. 150 TB (81.4%) at the start, 60 "
                    "TB at the end; illustrative."
                ),
            ),
        ),
        ClusterRegion(
            id="smartpools", kind="policy", label="File pool policy",
            x=46, y=13.5, w=8, h=15,
            description=L(
                novice=(
                    "The rule that sends files to a pool. It is part of a "
                    "OneFS feature called SmartPools. An administrator writes "
                    "a rule such as: everything in this folder belongs on "
                    "that pool. A new file saved in the folder then goes "
                    "straight to the right pool. Files that were already "
                    "there are moved by a background job, which by default "
                    "runs every night at ten o'clock. Dell states that all "
                    "data stays available to people and programs while the "
                    "job runs. It is drawn between the two pools because it "
                    "is the only thing here that moves data from one to the "
                    "other."
                ),
                standard=(
                    "A SmartPools file pool policy. Dell: file pools allow "
                    "data to be automatically moved from one type of storage "
                    "to another within a single cluster, with no stubs. A "
                    "path-based policy writes a new file to the pool it "
                    "names with no job run; existing data moves when the "
                    "SmartPools job runs, by default daily at 10 p.m., and "
                    "all data is available while it does. The trace's one "
                    "policy sends /ifs/ai/training to the F910 pool."
                ),
                expert=(
                    "SmartPools file pool policy. Path-based: new writes "
                    "land on the named pool; existing data moves under the "
                    "SmartPools job (default daily, 22:00), online, no "
                    "stubs. Here: /ifs/ai/training to the F910 pool."
                ),
            ),
        ),
        ClusterRegion(
            id="pool-f910", kind="pool", label="Node pool: F910",
            x=56, y=13.5, w=42, h=4,
            description=L(
                novice=(
                    "The second node pool: the three F910 nodes below this "
                    "bar. It exists because of two rules. First, nodes share "
                    "a pool only when they are alike, and Dell says the F910 "
                    "can share a pool with the F900 model. It does not say "
                    "that about the F600, so the new nodes could not join "
                    "the old pool. Second, a pool needs at least three "
                    "nodes. Three F910 nodes arrived, so a pool could form. "
                    "If only one had arrived it would sit in the cluster "
                    "doing nothing, and the one-node scenario on the main "
                    "page shows that."
                ),
                standard=(
                    "The pool the expansion creates. Dell: the F910 is node "
                    "pool compatible with the F900, and a minimum of three "
                    "nodes is required to create a new node pool for the "
                    "F210, F710 and F910. Neither rule lets an F910 extend "
                    "an F600 pool, so the three form their own. Dell also "
                    "describes the alternative: a node remains unprovisioned "
                    "until the minimum node pool membership for like nodes "
                    "is met. The one-node scenario plays that out."
                ),
                expert=(
                    "Second pool, three F910s. Compatible with F900 pools "
                    "only; minimum three nodes to create a pool. Below "
                    "that, nodes stay unprovisioned (see the one-node "
                    "scenario)."
                ),
            ),
        ),
        *[
            ClusterRegion(
                id=nid, kind="node", label=f"F600 node {i + 1}",
                x=_F600_X[i], y=18.5, w=9, h=7, description=_F600_NODE_DESC,
            )
            for i, nid in enumerate(F600_NODES)
        ],
        *[
            ClusterRegion(
                id=nid, kind="node", label=f"F910 node {i + 1}",
                x=_F910_X[i], y=18.5, w=13, h=10, description=_F910_NODE_DESC,
            )
            for i, nid in enumerate(F910_NODES)
        ],
        ClusterRegion(
            id="backend", kind="network", label="Back-end network",
            x=2, y=30.5, w=96, h=4,
            description=L(
                novice=(
                    "The private network that only the nodes use, to talk to "
                    "each other. Every node in the cluster is on it, "
                    "whichever pool it belongs to. When the background job "
                    "moves files from the old pool to the new one, the data "
                    "travels over this network. Each F910 connects to it "
                    "with two ports that run at 100 gigabits per second."
                ),
                standard=(
                    "The network reserved for node-to-node traffic. Every "
                    "node is on it regardless of pool, which is what lets "
                    "data move between pools inside the cluster. The F910's "
                    "infrastructure networking is two 100 GbE ports."
                ),
                expert=(
                    "Node-to-node network, common to both pools. F910: 2x "
                    "100 GbE. Inter-pool moves cross it."
                ),
            ),
        ),
        ClusterRegion(
            id="chassis", kind="chassis", label="One F910 node, opened: 2U",
            x=2, y=37, w=96, h=4,
            description=L(
                novice=(
                    "The metal box of one F910 node. It is two rack units "
                    "tall. A rack unit is the standard height step in a "
                    "computer rack, 44.45 millimetres, so the box is a "
                    "little under nine centimetres high. Dell did not design "
                    "a new box for it. The F910 is built on the PowerEdge "
                    "R760, a general-purpose Dell server, and the R760 has "
                    "its own twin in this collection. Dell's product page "
                    "gives the weight as 32.75 kilograms."
                ),
                standard=(
                    "The F910's enclosure. Dell: the PowerScale F910 is a 2U "
                    "chassis based on the PowerEdge R760. The product page "
                    "gives 86.8 mm high, 482 mm wide, 772.13 mm deep with "
                    "bezel, and 32.75 kg. The R760 has its own twin in this "
                    "repo, DellPowerEdgeR760; this map shows what PowerScale "
                    "puts in that chassis."
                ),
                expert=(
                    "2U chassis based on the PowerEdge R760. 86.8 x 482 x "
                    "772.13 mm with bezel, 32.75 kg. See DellPowerEdgeR760."
                ),
            ),
        ),
        *[
            ClusterRegion(
                id=bid, kind="bay", label=f"Bay {i + 1}",
                x=2 + 4 * i, y=42.5, w=3.5, h=8, description=_BAY_DESC,
            )
            for i, bid in enumerate(BAYS)
        ],
        ClusterRegion(
            id="cpu", kind="cpu", label="2 x Xeon 6442Y",
            x=2, y=52, w=18, h=6,
            description=L(
                novice=(
                    "The node's two processors. Each is an Intel Xeon 6442Y "
                    "with 24 cores that run at 2.6 gigahertz. A storage node "
                    "needs real computing power because OneFS does its "
                    "protection sums, compresses data and answers many "
                    "clients at once, all in software."
                ),
                standard=(
                    "Two Intel Xeon 6442Y processors, the Sapphire Rapids "
                    "generation, 24 cores each at 2.6 GHz. They run OneFS: "
                    "protocol service, erasure coding and inline data "
                    "reduction, which Dell says is enabled by default on "
                    "this platform."
                ),
                expert=(
                    "Dual-socket Sapphire Rapids 6442Y, 2.6 GHz, 24 cores "
                    "each."
                ),
            ),
        ),
        ClusterRegion(
            id="memory", kind="memory", label="512 GB DDR5",
            x=22, y=52, w=14, h=6,
            description=L(
                novice=(
                    "The node's working memory: 512 gigabytes, made of 16 "
                    "modules of 32 gigabytes each. Memory is one of the "
                    "things OneFS compares when it decides whether two "
                    "nodes are alike enough to share a pool."
                ),
                standard=(
                    "512 GB of DDR5 as sixteen 32 GB RDIMMs. Memory capacity "
                    "is one of the core attributes Dell lists for nodes to "
                    "reside in the same pool."
                ),
                expert=(
                    "512 GB DDR5, 16 x 32 GB RDIMM. RAM capacity is a pool "
                    "membership attribute."
                ),
            ),
        ),
        ClusterRegion(
            id="journal", kind="memory", label="Journal: 32 GB SDPM",
            x=38, y=52, w=16, h=6,
            description=L(
                novice=(
                    "A small, special piece of memory that does not forget "
                    "when the power goes off. OneFS writes a note here about "
                    "each change before the change reaches the drives, so "
                    "that nothing half-finished is lost in a power cut. It "
                    "is 32 gigabytes. Dell calls the part an SDPM, a "
                    "software-defined persistent memory module. The F910 "
                    "has two battery units behind it."
                ),
                standard=(
                    "The file system journal: one 32 GB SDPM, "
                    "software-defined persistent memory. Dell notes the F210 "
                    "and F710 have a single battery backup unit while the "
                    "F910 has dual BBUs."
                ),
                expert=(
                    "Journal on 1 x 32 GB SDPM with dual BBUs."
                ),
            ),
        ),
        ClusterRegion(
            id="psu", kind="power", label="Two PSUs",
            x=56, y=52, w=12, h=6,
            description=L(
                novice=(
                    "The two power supplies. Either one can run the node if "
                    "the other fails. Dell's product page rates them at "
                    "1,400 watts and gives the most the node draws as 877 "
                    "watts at 25 degrees Celsius. Dell places the two "
                    "supplies at opposite ends of the node to help cooling."
                ),
                standard=(
                    "Dual redundant 1,400 W power supplies. The product page "
                    "gives maximum consumption per node at 200 to 240 V as "
                    "877 W at 25 °C and 913 W at 35 °C. Dell splits the PSUs "
                    "to both ends of the node for cooling."
                ),
                expert=(
                    "Dual redundant 1,400 W. Max 877 W at 25 °C, 913 W at "
                    "35 °C, 200 to 240 V."
                ),
            ),
        ),
        ClusterRegion(
            id="nic-front", kind="nic", label="Front-end NIC",
            x=70, y=52, w=13, h=6,
            description=L(
                novice=(
                    "The network card that clients connect to. It has two "
                    "ports. Dell offers it in two speeds: 100 gigabits per "
                    "second or 25. This is the door that files come in and "
                    "go out through."
                ),
                standard=(
                    "Front-end networking: two ports, 100 GbE or 25 GbE. "
                    "Dell names the ConnectX-6 Dx dual-port 100 GbE and the "
                    "ConnectX-6 Lx dual-port 25 GbE as the options."
                ),
                expert=(
                    "Front end: 2 x 100 GbE or 25 GbE (ConnectX-6 Dx or Lx)."
                ),
            ),
        ),
        ClusterRegion(
            id="nic-back", kind="nic", label="Back-end NIC",
            x=85, y=52, w=13, h=6,
            description=L(
                novice=(
                    "The network card that connects this node to the other "
                    "nodes. It has two ports at 100 gigabits per second. "
                    "Pieces of files, the protective data stored with them, "
                    "and data being moved between pools all travel through "
                    "it."
                ),
                standard=(
                    "Infrastructure networking: two 100 GbE ports to the "
                    "back-end network. Stripes, parity and inter-pool moves "
                    "all cross it."
                ),
                expert=(
                    "Back end: 2 x 100 GbE."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Chassis", value="2U, based on the PowerEdge R760"),
        Stat(label="Drive bays", value="24 NVMe SSD"),
        Stat(label="Drive sizes listed", value="3.84, 7.68, 15.36 (QLC), 30.72 TB (QLC)"),
        Stat(label="Raw node capacity (Dell's range)", value="92 TB to 2.9 PB"),
        Stat(label="Density per rack unit", value="360 TB (F710: 307 TB, F600: 245 TB)"),
        Stat(label="Processors", value="2 x Intel Xeon 6442Y, 2.6 GHz, 24 cores"),
        Stat(label="Memory", value="512 GB DDR5 (16 x 32 GB)"),
        Stat(label="Journal", value="1 x 32 GB SDPM, dual BBUs"),
        Stat(label="Front-end networking", value="2 x 100 GbE or 25 GbE"),
        Stat(label="Back-end networking", value="2 x 100 GbE"),
        Stat(label="Power supplies", value="Dual redundant, 1,400 W"),
        Stat(label="Maximum power per node", value="877 W at 25 °C, 913 W at 35 °C"),
        Stat(label="Operating system", value="OneFS 9.8 or later"),
        Stat(label="Cluster size", value="3 to 252 nodes"),
        Stat(label="Minimum nodes to create a pool", value="3"),
        Stat(label="Node pool compatible with", value="F900"),
    ],
    photo=None,
    related=[
        TwinLink(
            directory="DellPowerEdgeR760", port=5174, hash="#anatomy",
            label="PowerEdge R760 twin",
            why="The 2U server chassis the F910 is built on.",
        ),
        TwinLink(
            directory="DellPowerScale", port=5196, hash="",
            label="PowerScale twin",
            why="One namespace over identical nodes, where pools never come up.",
        ),
    ],
    sources=[
        SourceLink(
            label="PowerScale All-Flash F210, F710 & F910 (Dell InfoHub, 20 Oct 2026): chassis, drives, processors, memory, journal, networking, OneFS 9.8, pool rules, density table",
            url=ARTICLE,
        ),
        SourceLink(
            label="PowerScale F910 product page (Dell): drive sizes, raw capacity range, power, dimensions, weight",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Storage Tiering with Dell PowerScale SmartPools (Dell white paper H8321.29, Nov 2026): node pools, provisioning, file pool policies, the SmartPools job",
            url=SMARTPOOLS,
        ),
        SourceLink(
            label="Dell PowerScale OneFS Operating System (Dell white paper H04609.29, Nov 2026): single file system, 3 to 252 nodes",
            url=ONEFS,
        ),
    ],
)
