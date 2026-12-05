"""Pool anatomy data: a PowerFlex storage pool, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over rack accuracy (project scope
guardrail).

The drawing is organized to make an absence visible. Clients across the
top, the IP fabric beneath them, then a band of identical servers — and
that is the whole data path. There is no controller row, because there is
no controller. Every server in the band is the same as every other, holds
its share of every volume, and answers clients directly.

The metadata manager is in the diagram, but deliberately small and off in a
corner, and ``tests/test_anatomy.py`` pins it that way: it must be smaller
than any single storage node. It maps chunks to nodes and referees
failures; it does not carry data. Drawing it large would tell the reader
exactly the wrong thing about where the bytes go.

Six nodes are drawn. Dell has quoted the mirrored generations of the
product (through 4.x) at three nodes to past two thousand, which is the
scale at which the rebuild property below stops being a nicety and becomes
the reason to buy it. The erasure-coded PowerFlex 5.0 ("Ultra", announced
May 2025, available October 2025) is a separate greenfield system: its
spec sheet lists a five-node minimum (2+2) or eleven (8+2) and 128 storage
nodes per system. The trace models the classic two-copy mesh mirror.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ClusterAnatomy, ClusterRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
POOL_ILLO = Photo(
    url="/powerflex-pool.svg",
    caption=(
        "A pool with no middle. Volumes are chopped into chunks and "
        "mirrored across every server, so a client reads straight from the "
        "nodes holding its data — and when a server dies, every survivor "
        "rebuilds a sliver at the same time."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

_NODE_DESC = L(
    standard=(
        "A server contributing its local NVMe drives to the pool. Every node "
        "in the band is identical in role: it stores a share of every volume, "
        "serves reads and writes to clients directly, and takes part in any "
        "rebuild. None of them is a controller and none is a spare. That "
        "uniformity is what makes the arithmetic work — adding a server adds "
        "capacity, adds throughput, and adds one more participant to every "
        "future recovery, all at once. In a hyperconverged deployment this same "
        "server also runs the applications consuming the storage; in a "
        "two-layer deployment it does nothing else."
    ),
    novice=(
        "One of the servers that lends its own fast flash drives to the shared "
        "pool. Every server in this row does the same job. It holds a share of "
        "every volume, it answers the computers that read and write data "
        "directly, and it joins in whenever the pool has to repair itself. None "
        "of them is in charge, and none is a spare waiting to be used. Because "
        "they are all alike, the sums are simple. Adding one server adds storage "
        "space, adds speed, and adds one more helper for every future repair, all "
        "at once. In an all-in-one installation the same server also runs the "
        "applications that use the storage. In a two-layer installation it does "
        "nothing but storage."
    ),
    expert=(
        "A node contributing local NVMe. All nodes are identical in role: each "
        "stores a share of every volume, serves clients directly and takes part "
        "in every rebuild. No controller, no spare. Adding one adds capacity, "
        "throughput and a rebuild participant. Also runs applications in HCI; "
        "storage only in two-layer."
    ),
)

_NODE_X = [2, 18, 34, 50, 66, 82]


def _node(idx: int, x0: float) -> ClusterRegion:
    return ClusterRegion(
        id=f"node-{idx}", kind="node", label=f"Node {idx}",
        x=x0, y=24, w=15, h=18, description=_NODE_DESC,
    )


ANATOMY = ClusterAnatomy(
    id="powerflex",
    name="Dell PowerFlex — software-defined block storage pool",
    vendor="Dell Technologies",
    form_factor="Server-based block storage over an IP fabric",
    generation=(
        "Mesh-mirrored PowerFlex (through 4.x) is what the trace models; "
        "PowerFlex 5.0 \"Ultra\" (2025) replaces mirroring with erasure coding"
    ),
    year=2025,
    width=100,
    height=55,
    overview=L(
        novice=(
            "This turns a group of ordinary servers into one big shared pool "
            "of "
            "storage. Each server contributes the drives it already has, and "
            "software spreads every piece of data across all of them, keeping "
            "more than one copy. When a program needs a file, it goes straight "
            "to whichever servers hold the pieces. Compare that with the usual "
            "arrangement, where all the data flows through one or two special "
            "machines called controllers. Those controllers become both the "
            "speed limit and the thing you most fear losing, so enormous "
            "effort "
            "goes into making them reliable. Here there are no controllers at "
            "all — the middle was removed rather than reinforced. The payoff "
            "shows up when a server fails. Instead of one machine slowly "
            "rebuilding everything that was lost, every surviving server "
            "rebuilds a small share at the same time. So the more servers you "
            "have, the faster it recovers, which is the opposite of what "
            "people "
            "expect. Six servers are drawn here; real systems have far more."
        ),
        plain=(
            "PowerFlex turns ordinary servers into shared block storage. Each "
            "contributes its local drives; the software chops every volume "
            "into "
            "chunks, scatters them across all the servers with redundant "
            "copies, and lets clients read and write straight to whichever "
            "servers hold what they want. Dell has quoted pools from three "
            "servers to over two thousand. What matters in this diagram is what is missing: "
            "there is no controller row. PowerStore and PowerMax, twinned "
            "elsewhere here, put every byte through a controller and spend "
            "their engineering making that centre safe. This design removed "
            "the "
            "centre instead. When a server dies, every surviving one rebuilds "
            "a "
            "share simultaneously rather than one machine grinding through it "
            "alone — so recovery gets faster as the system grows."
        ),
        standard=(
            "PowerFlex turns a set of ordinary servers into shared block "
            "storage: each contributes its local NVMe, the software chops "
            "every "
            "volume into chunks and scatters them — mirrored — across all of "
            "them, and clients read and write straight to the servers holding "
            "the chunks they want. Dell has quoted this mirrored design from "
            "three nodes to more than two thousand, and up to 240 million "
            "operations per second; the newer erasure-coded 5.0 release starts "
            "at five nodes and its spec sheet lists 128 storage nodes per "
            "system. What is "
            "worth noticing in this diagram is what is not in it. There is no "
            "controller row. PowerStore and PowerMax, both twinned elsewhere "
            "in "
            "this repo, are built around controllers that every byte passes "
            "through, and most of their engineering goes into making that "
            "centrality safe. Here the centre was removed instead. The payoff "
            "arrives when a server dies: rather than one surviving controller "
            "grinding through a rebuild for hours, every remaining node "
            "reconstructs a sliver simultaneously, reading from every other "
            "node. Recovery therefore gets *faster* as the cluster grows, "
            "which "
            "is the opposite of how storage systems usually age. Six nodes are "
            "drawn; the layout is a stylized mental model."
        ),
        technical=(
            "Server-based block storage: local NVMe contributed to a shared "
            "pool, volumes chunked and scattered with redundancy across all "
            "nodes, clients addressing the holders directly. Dell-quoted scale "
            "for the mirrored generations: three to 2,000+ nodes, up to 240M "
            "IOPS (the erasure-coded 5.0 spec sheet: 5 to 128 storage nodes). "
            "The notable feature of the diagram is an "
            "absence — no controller tier. PowerStore and PowerMax, twinned "
            "here, engineer around controller centrality; this removes it. The "
            "consequence surfaces at node loss: rebuild is many-to-many, every "
            "survivor reconstructing a fraction concurrently, so recovery time "
            "falls as node count rises. Six nodes drawn, stylized."
        ),
        expert=(
            "Distributed block pool over commodity nodes; chunked, "
            "mesh-mirrored, client-addressed. No controller tier — the "
            "centrality "
            "PowerStore and PowerMax engineer around is removed rather than "
            "hardened. Rebuild is many-to-many, so MTTR is inversely "
            "proportional to node count. Dell-quoted, mirrored generations: "
            "3–2,000+ nodes, 240M IOPS; 5.0 (EC-only): 5–128 storage nodes."
        ),
    ),
    regions=[
        ClusterRegion(
            id="clients", kind="client", label="Storage data clients",
            x=2, y=2, w=96, h=9,
            description=L(
                standard=(
                    "The servers consuming storage. Each runs a lightweight "
                    "client that presents pool volumes as ordinary block "
                    "devices to whatever is above — a hypervisor, a database, "
                    "a container platform. The important thing about this "
                    "client is what it knows: it holds the map of which nodes "
                    "hold which chunks, so it issues each read and write "
                    "straight to the servers that can answer it. No request is "
                    "forwarded through an intermediary. That is the mechanical "
                    "reason there is no controller bottleneck here — not that "
                    "the controller is fast, but that the client never talks "
                    "to one."
                ),
                novice=(
                    "These are the servers that use the storage. Each one runs a "
                    "small piece of client software that makes volumes from the "
                    "pool look like ordinary disks to whatever runs above it, "
                    "whether that is a system for running virtual machines, a "
                    "database, or a platform for containers. What matters about "
                    "this client is what it knows. It holds the map of which "
                    "storage servers hold which pieces of data. So it sends every "
                    "read and write straight to the servers that can answer it. "
                    "No request is passed through anything in between. That is "
                    "the real reason nothing central slows this system down. It "
                    "is not that the controller is fast. The client simply never "
                    "talks to one."
                ),
                expert=(
                    "Consuming hosts. A lightweight client presents pool volumes "
                    "as block devices, holds the chunk map and issues each I/O "
                    "directly to the owning nodes. Nothing is forwarded: no "
                    "controller bottleneck because the client never talks to a "
                    "controller."
                ),
            ),
        ),
        ClusterRegion(
            id="fabric", kind="network", label="IP fabric",
            x=2, y=14, w=96, h=7,
            description=L(
                standard=(
                    "Ordinary IP networking, and the substitution that defines "
                    "the product category. A traditional storage array needs a "
                    "storage-area network — dedicated switches, dedicated "
                    "adapters, a separate skill set. PowerFlex runs its pool "
                    "over the same Ethernet the servers already use. The "
                    "consequence is that the network stops being plumbing and "
                    "becomes part of the storage system's performance "
                    "envelope: every read that crosses the fabric competes "
                    "with everything else on it, so the fabric design is a "
                    "storage design decision. This repo's SN6000 twin is the "
                    "same lesson from the network's side."
                ),
                novice=(
                    "This is ordinary computer networking, the same kind that "
                    "joins the servers to everything else. Using it is the choice "
                    "that defines this type of product. A traditional storage "
                    "system needs a network of its own, with its own switches, "
                    "its own adapter cards, and staff who know how to run it. "
                    "PowerFlex runs over the Ethernet the servers already have. "
                    "As a result, the network is no longer just wiring in the "
                    "background. It becomes part of what decides how fast the "
                    "storage is. Every piece of data read across it competes with "
                    "everything else on the same network, so designing the "
                    "network is part of designing the storage. This repo's SN6000 "
                    "twin teaches the same lesson from the network's side."
                ),
                expert=(
                    "Plain IP in place of a dedicated SAN with its own switches, "
                    "adapters and skills. The fabric becomes part of the storage "
                    "performance envelope, with every read contending on it, so "
                    "fabric design is storage design. See the SN6000 twin."
                ),
            ),
        ),
        *[_node(i + 1, x) for i, x in enumerate(_NODE_X)],
        ClusterRegion(
            id="mdm", kind="coordinator", label="Metadata manager",
            x=2, y=45, w=12, h=8,
            description=L(
                standard=(
                    "The referee, drawn small on purpose. The metadata manager "
                    + term(
                        "metadata manager",
                        "keeps the map of which chunks live on which nodes, hands "
                        "that map to clients, notices when a node stops answering, "
                        "and decides what the cluster does about it"
                    )
                    + ". What it never does is carry data. A read does not pass "
                    "through it, a write does not wait on it, and its throughput "
                    "is not part of anyone's performance calculation. It is "
                    "genuinely a control plane rather than a controller, and the "
                    "difference between those two words is the entire "
                    "architecture. If this block were drawn as large as a node, "
                    "the diagram would be telling you something false."
                ),
                novice=(
                    "This is the referee, and it is drawn small on purpose. It is "
                    "called the metadata manager. It keeps the map of which "
                    "pieces of data are on which servers, gives that map to the "
                    "clients, notices when a server stops answering, and decides "
                    "what the pool should do about it. What it never does is "
                    "carry data. Nothing being read passes through it. Nothing "
                    "being written waits for it. How fast it is plays no part in "
                    "how fast the storage is. It directs the system without "
                    "sitting in the path of the data, and that difference is the "
                    "whole design. If this block were drawn as large as a server, "
                    "the picture would be telling you something untrue."
                ),
                expert=(
                    "The MDM, drawn small deliberately. Keeps and distributes the "
                    "chunk map, detects unresponsive nodes and decides the "
                    "response. Never in the data path: a control plane, not a "
                    "controller."
                ),
            ),
        ),
        ClusterRegion(
            id="protection", kind="protection", label="Protection & rebuild engine",
            x=17, y=45, w=40, h=8,
            description=L(
                standard=(
                    "How the pool survives losing hardware. Every chunk exists "
                    "in more than one place — through PowerFlex 4.x as a "
                    "two-copy mesh mirror, which is what this twin models. "
                    "PowerFlex 5.0 (the Ultra release, 2025) replaces the mirror "
                    "with dual-parity erasure coding, 2+2 or 8+2, which stores "
                    "mathematical parity instead of a full second copy: Dell "
                    "states up to 80 percent usable capacity for 8+2, and the "
                    "pool survives two node failures rather than one. The "
                    "part worth watching is the rebuild. Because the lost "
                    "node's data lives in fragments spread over every other "
                    "node, the reconstruction is many-to-many: in a hundred-"
                    "node cluster, a hundred nodes each rebuild a hundredth of "
                    "the loss, in parallel, reading from each other. Compare a "
                    "controller array, where one device reads and one device "
                    "writes for hours while the system sits at reduced "
                    "protection. Fault sets let you tell the software which "
                    "nodes share a rack or a power feed, so it never places "
                    "both copies of anything in the same thing that can fail."
                ),
                novice=(
                    "This is how the pool survives the loss of hardware. Every "
                    "piece of data is kept in more than one place. Up to release "
                    "4.x, that meant two copies spread across the servers, which "
                    "is what this twin shows. PowerFlex 5.0, the Ultra release of "
                    "2025, replaces the second copy with a thriftier method "
                    "called erasure coding. It stores a smaller amount of extra "
                    "data worked out from the original, in a scheme called 2+2 or "
                    "one called 8+2. Dell states that up to 80 percent of the "
                    "space is usable with 8+2, and the pool survives two servers "
                    "failing where the older design survived one. The part to "
                    "watch is the repair. A lost server's data exists as pieces "
                    "spread over all the others, so every server helps to rebuild "
                    "it. In a pool of a hundred servers, each of the hundred "
                    "rebuilds a hundredth of what was lost, all at once, reading "
                    "from one another. Compare that with a storage system built "
                    "around a controller, where one device reads and one device "
                    "writes for hours while the data has less protection than it "
                    "should. Fault sets let you tell the software which servers "
                    "share a rack or a power supply, so that it never puts both "
                    "copies of anything where one failure could take both."
                ),
                expert=(
                    "Through 4.x a two-copy mesh mirror, which the twin models; "
                    "5.0 (Ultra, 2025) replaces it with dual-parity erasure "
                    "coding at 2+2 or 8+2, up to 80 percent usable for 8+2 per "
                    "Dell and tolerant of two node failures. Rebuild is "
                    "many-to-many: in a hundred-node cluster each node rebuilds a "
                    "hundredth in parallel, against one reader and one writer for "
                    "hours on a controller array. Fault sets keep both copies out "
                    "of one failure domain."
                ),
            ),
        ),
        ClusterRegion(
            id="mgmt", kind="management", label="Lifecycle & telemetry",
            x=60, y=45, w=38, h=8,
            description=L(
                standard=(
                    "Lifecycle management for a system whose parts are "
                    "ordinary servers. The operation this architecture is "
                    "unusually good at is replacement: add new nodes, let the "
                    "pool rebalance onto them, then remove the old ones — all "
                    "while hosts keep running, without so much as a dropped "
                    "path. A hardware refresh stops being a migration project "
                    "and becomes a background task. Telemetry feeds this "
                    "repo's CloudIQ twin, which is where a slowly failing "
                    "drive in one of two thousand nodes actually gets noticed."
                ),
                novice=(
                    "These are the tools for looking after a system whose parts "
                    "are ordinary servers. The job this design does unusually "
                    "well is replacing hardware. You add new servers, let the "
                    "pool spread its data onto them, and then remove the old "
                    "ones. All the while the computers using the storage keep "
                    "running and never lose a connection. Replacing ageing "
                    "hardware is no longer a big project of moving data. It "
                    "becomes a task that runs in the background. Readings from "
                    "the pool are sent to the service shown in this repo's "
                    "CloudIQ twin, which is where a slowly failing drive in one "
                    "server out of two thousand actually gets noticed."
                ),
                expert=(
                    "Lifecycle management. Replacement is add, rebalance, remove "
                    "with hosts running and no dropped path, so a refresh is a "
                    "background task. Telemetry feeds CloudIQ, where a slowly "
                    "failing drive in one of two thousand nodes gets noticed."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Architecture", value="Server-based; no controller tier"),
        Stat(label="Scale (Dell-quoted, mirrored generations)", value="3 to 2,000+ nodes"),
        Stat(label="Performance (Dell-quoted)", value="Up to 240 million IOPS"),
        Stat(label="PowerFlex 5.0 limits (spec sheet)", value="5 or 11 node minimum; 128 storage nodes and 2,000 hosts per system"),
        Stat(label="Transport", value="IP fabric — no dedicated storage network"),
        Stat(label="Protection", value="Mesh mirroring through 4.x; erasure coding (2+2, 8+2) in 5.0"),
        Stat(label="Rebuild", value="Many-to-many; every surviving node takes part"),
        Stat(label="Deployment", value="Two-layer or hyperconverged"),
        Stat(label="Latest architecture", value="PowerFlex 5.0 (Ultra), available October 2025 — Scalable Availability Engine; Dell claims up to 80% capacity efficiency and ten nines"),
    ],
    photo=POOL_ILLO,
    sources=[
        SourceLink(
            label="Dell PowerFlex — software-defined infrastructure",
            url="https://www.dell.com/en-us/shop/powerflex/sf/powerflex",
        ),
        SourceLink(
            label="Dell PowerFlex 4.5.x technical overview — rebuild",
            url="https://www.dell.com/support/manuals/en-us/scaleio/flex-software-to-45x/rebuild",
        ),
        SourceLink(
            label="Introducing Dell PowerFlex 5.0 Ultra (WWT)",
            url="https://www.wwt.com/blog/introducing-dell-powerflex-5-dot-0-ultra-a-new-era-in-software-defined-storage",
        ),
        SourceLink(
            label="Dell PowerFlex 5.0 specification sheet (system limits, node minimums, greenfield only)",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powerflex-5-0-specification-sheet.pdf",
        ),
        SourceLink(
            label="Dell PowerFlex 5.0.x technical overview — erasure coding (2+2, 8+2)",
            url="https://www.dell.com/support/manuals/en-us/scaleio/flex-software-to-5x/powerflex-erasure-coding?guid=guid-ef733bab-fe61-4c70-a063-41886438868a&lang=en-us",
        ),
        SourceLink(
            label="End storage tradeoffs at scale with PowerFlex (Dell blog, September 2025)",
            url="https://www.dell.com/en-us/blog/end-storage-tradeoffs-at-scale-with-powerflex/",
        ),
        SourceLink(
            label="Dell refreshes storage lines (Blocks & Files, September 2025 — October 2025 availability)",
            url="https://blocksandfiles.com/2025/09/24/dell-refreshes-power-storage/",
        ),
        SourceLink(
            label="Dell Technologies PowerFlex (Wikipedia — the 3 to 2,000+ node, 240 million IOPS figures)",
            url="https://en.wikipedia.org/wiki/Dell_Technologies_PowerFlex",
        ),
    ],
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# Client I/O on the cluster page: from the data clients, across the IP
# fabric, straight into a node, with no controller in between. One line per
# node that stays up for the whole trace. Node 6 fails part-way through and
# the trace carries one aggregate figure, not a figure per node, so no line
# is drawn to it: a line there would claim I/O the trace does not report.
# All lines share one label and one field, ``iops_thousands``; the legend
# gives the cluster's total once and no line claims a share of it. Reads and
# writes go both ways; one direction is drawn.
from twinkit.flow import FlowPath  # noqa: E402

FLOW_NODES = [f"node-{i}" for i in range(1, 6)]  # the nodes that never fail


def _flow_paths() -> list[FlowPath]:
    by_id = {r.id: r for r in ANATOMY.regions}
    clients = by_id["clients"]
    paths: list[FlowPath] = []
    for node_id in FLOW_NODES:
        node = by_id[node_id]
        x = node.x + node.w / 2
        paths.append(FlowPath(
            id=f"io-{node_id}",
            kind="data",
            label="Client I/O to the five nodes that stay up (one direction drawn)",
            points=[(x, clients.y + clients.h - 1.5), (x, node.y)],
            rate_field="iops_thousands",
            unit="thousand IOPS",
        ))
    return paths


ANATOMY = ANATOMY.model_copy(update={"flow_paths": _flow_paths()})
