"""Cluster-anatomy data: a four-node VxRail cluster, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over exact rack units (project scope
guardrail).

The view is a front-of-rack elevation with four identical HCI nodes stacked
top to bottom, joined by a redundant top-of-rack switch pair across the top.
Within each node the front (the NVMe drive bay) is at x=0 and the rear (NIC
and power) is at x=100 — the same front-to-rear convention the chassis twins
use. Every node is the same building block; the cluster's power comes from
having several of them, not from any one being special. (During first run
exactly one node is temporarily special — it wins the primary election and
runs VxRail Manager — but that is a role, not different hardware.)
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ClusterAnatomy, ClusterRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell product image — with an honest credit line.
CLUSTER_ILLO = Photo(
    url="/vxrail-cluster.svg",
    caption=(
        "A four-node VxRail cluster: identical PowerEdge-based HCI nodes "
        "joined by a redundant top-of-rack switch pair. Each node's local "
        "NVMe drives are pooled into one shared vSAN datastore, and one node "
        "runs the VxRail Manager VM (the blue house)."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)


# --- Per-node region descriptions (shared across all four nodes) -------------

_STORAGE_DESC = L(
    standard=(
        "The node's front NVMe drive bay. These are the capacity drives, and "
        "they are the raw material of storage: VxRail pools every node's local "
        "NVMe into one cluster-wide vSAN datastore rather than attaching an "
        "external array. On the Express Storage Architecture (ESA) they are all "
        "NVMe TLC and every drive serves both cache and capacity — there is no "
        "separate cache tier as there was on the older Original Storage "
        "Architecture (OSA)."
    ),
    novice=(
        "The row of drives at the front of the server. They are NVMe "
        "drives, a fast kind of solid-state storage with no moving parts, "
        "and they are where the cluster's data is kept. A VxRail cluster "
        "does not have a separate storage machine. A piece of software "
        "called vSAN takes the drives inside every server and presents "
        "them all together as one shared store that the whole cluster "
        "uses. VxRail offers two designs for this. In the current one, the "
        "Express Storage Architecture or ESA, every drive is the same type "
        "and does every job. The older design, the Original Storage "
        "Architecture or OSA, set aside special fast drives as a temporary "
        "holding area, called a cache. ESA has no such separate set."
    ),
    expert=(
        "Front NVMe bay: the capacity drives that vSAN pools into one "
        "cluster-wide datastore, with no external array. On ESA all are "
        "NVMe TLC serving both cache and capacity; there is no separate "
        "cache tier as on OSA."
    ),
)

_BOOT_DESC = L(
    standard=(
        "The node's BOSS-N1 boot device (Boot Optimized Storage Solution): a "
        "small mirrored pair of M.2 SSDs that holds only the ESXi hypervisor and "
        "the VxRail factory image. Keeping the OS here, off the data drives, "
        "means every NVMe capacity drive is free for vSAN and a boot-device "
        "failure never touches cluster data."
    ),
    novice=(
        "The small device the server starts up from. Dell calls it "
        "BOSS-N1, short for Boot Optimized Storage Solution. It is two "
        "small solid-state drives that hold identical copies of the same "
        "contents, so the server can still start if one fails. It holds "
        "only two things: ESXi, the base software that lets one server run "
        "many virtual machines, and the VxRail software image put on at "
        "the factory. Keeping these here, away from the big data drives, "
        "has two benefits. Every data drive is free for the shared store. "
        "And if this start-up device fails, the cluster's data is not "
        "affected."
    ),
    expert=(
        "BOSS-N1: a mirrored M.2 pair holding only ESXi and the VxRail "
        "factory image. Keeping the OS off the data drives frees every "
        "NVMe drive for vSAN, and a boot-device failure never touches "
        "cluster data."
    ),
)

_MEMORY_DESC = L(
    standard=(
        "The node's DDR5 DIMM banks. Memory does double duty in HCI: it runs the "
        "guest virtual machines and it backs the vSAN data path, so VxRail nodes "
        "are configured with more memory than a compute-only server of the same "
        "size — a common build is hundreds of gigabytes to multiple terabytes "
        "per node, and the Intel platforms' spec-sheet ceiling is 8 TB."
    ),
    novice=(
        "The server's memory, the fast working space programs use while "
        "they run. It is a type called DDR5. In a system like this, where "
        "one set of servers does both the computing and the storage, "
        "memory has two jobs. It runs the virtual machines, which are "
        "complete computers that exist only as software. It also supports "
        "the software that manages the shared storage. So a VxRail server "
        "is given more memory than a server of the same size that only "
        "does computing. A common amount is from hundreds of gigabytes up "
        "to several terabytes in each server. On the models with Intel "
        "processors, the most the specification sheet allows is 8 TB."
    ),
    expert=(
        "DDR5 DIMM banks. In HCI memory runs the guest VMs and backs the "
        "vSAN data path, so nodes carry more than a compute-only server: "
        "commonly hundreds of gigabytes to multiple terabytes, with an 8 "
        "TB spec-sheet ceiling on the Intel platforms."
    ),
)

_COMPUTE_DESC = L(
    standard=(
        "The node's CPU socket(s) — Intel Xeon Scalable or AMD EPYC. In a "
        "hyperconverged node the processor runs both the virtual machines and "
        "the storage stack (vSAN) at the same time; ESA is deliberately designed "
        "to spread its work across many cores, which is why VxRail requires a "
        "minimum of 16 cores and 128 GB of memory per node before a node may "
        "join a vSAN ESA cluster."
    ),
    novice=(
        "The server's processor or processors, from either Intel (the Xeon "
        "Scalable family) or AMD (the EPYC family). In a system like this, "
        "the same processor does two jobs at once. It runs the virtual "
        "machines, and it runs vSAN, the software that manages the shared "
        "storage. The current storage design, ESA, was built on purpose to "
        "spread its work over many processor cores. That is why VxRail "
        "will not let a server join a cluster using ESA unless it has at "
        "least 16 cores and 128 GB of memory."
    ),
    expert=(
        "The CPU sockets, Xeon Scalable or EPYC, running VMs and vSAN "
        "together. ESA deliberately spreads across many cores, hence the "
        "16-core, 128 GB per-node minimum to join an ESA cluster."
    ),
)

_NETWORK_DESC = L(
    standard=(
        "The node's network adapter — OCP/NDC ports, typically 25 or 100 GbE. "
        "This is the cluster's nervous system: it carries VM traffic, vMotion "
        "(live migration of running VMs between nodes), and the vSAN storage "
        "traffic that mirrors every write across nodes. vSAN ESA needs at "
        "least 10 GbE, and Dell recommends 100 GbE for performance; RoCE (RDMA "
        "over Converged Ethernet) is an optional step further, enabled after the "
        "first build on NICs and switches that support it — which is why the "
        "switch pair and NICs are chosen together."
    ),
    novice=(
        "The server's network card, with its sockets for cables. The usual "
        "speeds are 25 or 100 gigabits a second. Everything the servers in "
        "the cluster say to each other goes through it. That includes the "
        "traffic of the virtual machines, and vMotion, which moves a "
        "running virtual machine from one server to another without "
        "stopping it. It also includes the storage traffic, in which every "
        "piece of data written on one server is copied to others. The "
        "current storage design, ESA, needs at least 10 gigabits a second, "
        "and Dell recommends 100 for good performance. There is an "
        "optional further step, a faster way of moving data called RoCE. "
        "It is switched on after the cluster is first built, and only "
        "works if both the network cards and the switches support it. That "
        "is why the cards and the switches are chosen together."
    ),
    expert=(
        "The node's NIC: OCP/NDC ports, typically 25 or 100 GbE, carrying "
        "VM traffic, vMotion and vSAN replication. ESA needs at least 10 "
        "GbE and Dell recommends 100 GbE; RoCE is optional, enabled after "
        "first build on supporting NICs and switches, which is why the two "
        "are chosen together."
    ),
)

_MGMT_DESC = L(
    standard=(
        "The node's iDRAC — the integrated Dell Remote Access Controller, the "
        "always-on service processor (see the iDRAC twin). It powers up on "
        "standby before the host does, and VxRail uses it for hardware health, "
        "remote console, and lifecycle operations. During first run the nodes "
        "reach one another over the management network the iDRAC and OS share."
    ),
    novice=(
        "The server's iDRAC, short for integrated Dell Remote Access "
        "Controller. It is a small computer built into the server that is "
        "always on, even when the server itself is off. The iDRAC twin in "
        "this repo is all about it. It starts on a trickle of standby "
        "power before the main server does. VxRail uses it to check the "
        "health of the hardware, to let staff see the server's screen from "
        "somewhere else, and to help with updates. During the first set-up "
        "of the cluster, the servers find and talk to one another over the "
        "management network, which the iDRAC and the server's main "
        "software share."
    ),
    expert=(
        "The iDRAC, the always-on service processor (see the iDRAC twin). "
        "Up on standby before the host; used by VxRail for hardware "
        "health, remote console and lifecycle operations. During first run "
        "the nodes reach each other over the management network it shares "
        "with the OS."
    ),
)

_POWER_DESC = L(
    standard=(
        "The node's redundant hot-swap power supplies. Each node powers itself; "
        "fed from separate rails, a node rides through a circuit outage. Because "
        "the cluster keeps a copy of data on other nodes, losing a whole node — "
        "power and all — degrades capacity but never loses committed writes."
    ),
    novice=(
        "The server's power supplies. There are two, so that one can fail "
        "without the server going off, and either can be replaced while "
        "the server is running. Each server powers itself. If the two "
        "supplies are plugged into separate electrical circuits, the "
        "server keeps running when one circuit loses power. There is a "
        "second layer of protection above this one. The cluster keeps a "
        "copy of all data on other servers. So even if a whole server is "
        "lost, power and all, the cluster has less space to work with but "
        "loses nothing that was already safely written."
    ),
    expert=(
        "Redundant hot-swap PSUs. On separate rails a node rides through a "
        "circuit outage; because data is copied on other nodes, losing a "
        "whole node degrades capacity but never loses committed writes."
    ),
)


def _node(idx: int, y0: float) -> list[ClusterRegion]:
    """One HCI node as a horizontal slice; front (drives) left, rear right."""
    s = f"n{idx}"
    tag = f"Node {idx}"
    h = 12.0
    return [
        ClusterRegion(
            id=f"storage-{s}", kind="storage", label="NVMe",
            x=0, y=y0, w=11, h=h, description=_STORAGE_DESC,
        ),
        ClusterRegion(
            id=f"boot-{s}", kind="boot", label="BOSS",
            x=12, y=y0, w=10, h=5.5, description=_BOOT_DESC,
        ),
        ClusterRegion(
            id=f"mgmt-{s}", kind="management", label="iDRAC",
            x=12, y=y0 + 6.5, w=10, h=5.5, description=_MGMT_DESC,
        ),
        ClusterRegion(
            id=f"memory-{s}", kind="memory", label="DIMMs",
            x=23, y=y0, w=14, h=h, description=_MEMORY_DESC,
        ),
        ClusterRegion(
            id=f"compute-{s}", kind="compute", label=f"CPU · {tag}",
            x=38, y=y0, w=18, h=h, description=_COMPUTE_DESC,
        ),
        ClusterRegion(
            id=f"network-{s}", kind="network", label="NIC",
            x=57, y=y0, w=18, h=h, description=_NETWORK_DESC,
        ),
        ClusterRegion(
            id=f"power-{s}", kind="power", label=f"PSU · {tag}",
            x=76, y=y0, w=22, h=h, description=_POWER_DESC,
        ),
    ]


ANATOMY = ClusterAnatomy(
    id="vxrail",
    name="VxRail four-node cluster",
    vendor="Dell Technologies + VMware",
    form_factor="4× 1U/2U HCI nodes + redundant top-of-rack fabric",
    generation="VxRail (16G PowerEdge · vSAN ESA)",
    year=2024,
    width=100,
    height=64,
    overview=L(
        novice=(
            "Most of the other digital twins here model a single machine. This one "
            "is a group of four identical servers that behave as one. Each "
            "server brings its own processors and its own drives, and software "
            "pools all those separate drives into a single shared pool that any "
            "of them can use. Watch two moments in the startup. First, the four "
            "servers come up in step with each other — whenever one lights up, "
            "all four do, because they are meant to be interchangeable. Then, "
            "at one specific moment, that symmetry breaks: the cluster holds an "
            "election and exactly one server is chosen to run the management "
            "software. It is the only step where the four are not identical, "
            "and it is worth pausing on."
        ),
        plain=(
            "VxRail is hyperconverged infrastructure: identical servers whose "
            "local NVMe is pooled by vSAN into one shared datastore, managed "
            "for life by VxRail Manager. The subject here is a cluster rather "
            "than a box, so the map is four nodes plus a redundant top-of-rack "
            "switch pair, and the trace is the cluster's first run. Two moments "
            "matter: the nodes boot in lockstep, all four lighting together, "
            "and then the primary election lights exactly one — the only step "
            "that breaks the symmetry. The VxRail Manager cluster build is the "
            "longest stage."
        ),
        standard=(
            "VxRail is Dell's hyperconverged infrastructure (HCI) system, "
            "jointly engineered with VMware. Instead of separate servers and a "
            "storage array, it is built from identical nodes — each a Dell "
            "PowerEdge server running VMware ESXi — whose local NVMe drives are "
            "pooled by VMware vSAN into one shared datastore that spans the "
            "cluster. VxRail Manager, unique to VxRail, automates the whole life "
            "cycle: it builds the cluster on first run and keeps hardware, "
            "hypervisor, and vSAN upgrades in lockstep afterward. A cluster "
            "starts at two nodes and grows one node at a time to sixty-four, "
            "adding compute, memory, and storage together each time. This "
            "floorplan shows four nodes joined by a redundant switch pair; the "
            "layout is a stylized mental model, not a rack-accurate drawing."
        ),
        technical=(
            "HCI cluster first run: four identical PowerEdge-based nodes, local "
            "NVMe pooled by vSAN into a single datastore, lifecycle owned by "
            "VxRail Manager. Phase order is power → ESXi → discovery → primary "
            "→ cluster → vSAN → online. Nodes light in lockstep across power, "
            "ESXi, and discovery — asserted on the `-n1..-n4` suffix — and the "
            "primary election lights exactly `{n1}`, the one step that breaks "
            "symmetry. Cluster build holds max dwell. `progressPercent` mirrors "
            "the Manager build bar."
        ),
        expert=(
            "HCI first run over four nodes; vSAN pools local NVMe into one "
            "datastore. Lockstep asserted on `-n1..-n4` through "
            "power/ESXi/discovery; primary election lights exactly `{n1}` — the "
            "only symmetry break. Manager cluster build holds max dwell."
        ),
    ),
    regions=[
        ClusterRegion(
            id="tor-a", kind="fabric", label="Top-of-rack switch A",
            x=6, y=1, w=43, h=6,
            description=L(
                standard=(
                    "One of a redundant pair of top-of-rack switches — the "
                    "cluster network. Every node connects to both "
                    "switches, so a switch failure never partitions the "
                    "cluster. This fabric carries three logical networks "
                    "over the same wires: VM traffic, vMotion ("
                    + term("vMotion", "live VM migration")
                    + "), and vSAN storage replication. Clusters that turn "
                    "on RoCE (RDMA over Converged Ethernet) for vSAN also "
                    "need this pair configured as a lossless network; RoCE "
                    "is optional, not required."
                ),
                novice=(
                    "One of a pair of network switches at the top of the "
                    "rack. A switch is the box that passes data between "
                    "the servers, and this pair is the cluster's network. "
                    "Every server is cabled to both switches, so if one "
                    "switch fails, no server is cut off from the others. "
                    "The same cables carry three separate kinds of "
                    "traffic. One is the traffic of the virtual machines. "
                    "One is vMotion, which moves a running virtual machine "
                    "from one server to another. One is the storage "
                    "traffic, in which data written on one server is "
                    "copied to others. Some clusters turn on RoCE, an "
                    "optional faster way of moving storage data. Those "
                    "clusters also need this pair of switches set up so "
                    "that they never drop data. RoCE is a choice and not a "
                    "requirement."
                ),
                expert=(
                    "One of a redundant ToR pair. Every node connects to "
                    "both, so a switch failure never partitions the "
                    "cluster. Three logical networks share the wires: VM "
                    "traffic, vMotion and vSAN replication. Clusters that "
                    "enable RoCE for vSAN need the pair configured "
                    "lossless; RoCE is optional."
                ),
            ),
        ),
        ClusterRegion(
            id="tor-b", kind="fabric", label="Top-of-rack switch B",
            x=51, y=1, w=43, h=6,
            description=L(
                standard=(
                    "The second top-of-rack switch. The pair can be Dell "
                    "PowerSwitch hardware — optionally running SmartFabric "
                    "Services, which automates the switch fabric itself — or "
                    "customer-managed switches. (VxRail 4.7 and 7.0 could program "
                    "SmartFabric switches during first run; Dell removed that "
                    "automation in VxRail 8.0, so the VLANs are now set up ahead "
                    "of time.) Either way the redundant pair is "
                    "what lets vSAN safely mirror writes between nodes: lose one "
                    "switch and every node still has a path to every other."
                ),
                novice=(
                    "The second switch of the pair. The two switches can "
                    "be Dell's own PowerSwitch models, or switches the "
                    "customer already has and looks after. Dell's switches "
                    "can run an optional feature called SmartFabric "
                    "Services, which sets up the network of switches "
                    "automatically. There is some history here. In VxRail "
                    "versions 4.7 and 7.0, the first set-up of the cluster "
                    "could program SmartFabric switches for you. Dell took "
                    "that out in VxRail 8.0, so now the separate networks "
                    "the cluster needs are set up on the switches "
                    "beforehand. Whichever switches are used, having two "
                    "matters for the data. The storage software keeps "
                    "copies of every piece of data on more than one "
                    "server. With two switches, losing one still leaves "
                    "every server a route to every other."
                ),
                expert=(
                    "The second ToR switch. The pair can be Dell "
                    "PowerSwitch, optionally with SmartFabric Services, or "
                    "customer-managed. VxRail 4.7 and 7.0 could program "
                    "SmartFabric switches during first run; 8.0 removed "
                    "that, so VLANs are set up ahead of time. The "
                    "redundant pair is what lets vSAN mirror safely: lose "
                    "one switch and every node still reaches every other."
                ),
            ),
        ),
        *_node(1, 9),
        *_node(2, 23),
        *_node(3, 37),
        *_node(4, 51),
    ],
    stats=[
        Stat(label="Nodes per cluster", value="2–64 (grow one at a time)"),
        Stat(label="Node platform", value="Dell PowerEdge (Intel Xeon / AMD EPYC)"),
        Stat(label="Hypervisor", value="VMware ESXi on every node"),
        Stat(label="Storage", value="VMware vSAN — ESA all-NVMe or OSA"),
        Stat(label="Management", value="VxRail Manager + vCenter Server"),
        Stat(label="Cluster network", value="10 / 25 / 100 GbE redundant top-of-rack pair"),
        Stat(label="vSAN ESA minimum", value="16 cores · 128 GB · 10 GbE per node"),
        Stat(label="Minimum cluster", value="2 nodes + a witness (ROBO/edge)"),
    ],
    photo=CLUSTER_ILLO,
    sources=[
        SourceLink(
            label="Dell VxRail product page",
            url="https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/vxrail-hci",
        ),
        SourceLink(
            label="Dell VxRail spec sheet (H16763)",
            url="https://www.delltechnologies.com/asset/en-us/products/converged-infrastructure/technical-support/h16763-vxrail-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell VxRail with vSAN ESA (Info Hub)",
            url="https://infohub.delltechnologies.com/p/vxrail-with-vsan-express-storage-architecture-esa/",
        ),
        SourceLink(
            label="What's happening with SmartFabric Services and VxRail 8.0 (Dell Info Hub)",
            url="https://infohub.delltechnologies.com/en-us/p/what-s-happening-with-smartfabric-services-and-vxrail-8-0/",
        ),
        SourceLink(
            label="VxRail Network Planning Guide — first-run initialization (Dell docs)",
            url="https://www.dell.com/support/manuals/en-us/vxrail-appliance-series/vxrail_planning_guide/perform-initialization-to-create-a-vxrail-cluster?guid=guid-32e87dc8-b130-4164-b57e-9669cced6c95&lang=en-us",
        ),
        SourceLink(
            label="VxRail Architecture Overview (Dell docs)",
            url="https://www.dell.com/support/manuals/en-us/vxrail-d-series-nodes/vxrail_architecture_guide/features",
        ),
    ],
)


# --- The day-2 map: the same cluster with a fifth node racked beneath it.
#
# Additive on purpose. ``ANATOMY`` above is untouched — the first-run page,
# the anatomy page, the catalog's regionIds and the tour all keep the
# four-node map — and the node-add scenario (app/nodeadd.py) is drawn on this
# taller copy. Node 5 comes from the same ``_node`` builder, so it is the same
# building block by construction: the refusal in that trace is about the
# software image on the node, never about the hardware.
NODE_ADD_ANATOMY = ANATOMY.model_copy(
    update={
        "id": "vxrail-node-add",
        "name": "VxRail cluster with a fifth node being added",
        "form_factor": "5× 1U/2U HCI nodes + redundant top-of-rack fabric",
        "height": 78,
        "regions": [*ANATOMY.regions, *_node(5, 65)],
    }
)

# --- The six-host map for the maintenance-six-hosts scenario (DCI-129):
# the same additive copy, two more identical nodes. Six is where vSAN ESA's
# RAID-5 layout changes from 2+1 to 4+1, which that trace is about.
SIX_HOST_ANATOMY = ANATOMY.model_copy(
    update={
        "id": "vxrail-six-hosts",
        "name": "VxRail six-node cluster",
        "form_factor": "6× 1U/2U HCI nodes + redundant top-of-rack fabric",
        "height": 92,
        "regions": [*ANATOMY.regions, *_node(5, 65), *_node(6, 79)],
    }
)

# --- The two-node map for the two-node scenarios (TI-072): the first two nodes
# of the same map, named A and B, and the witness at another site below them.
_WITNESS_SITE = [
    ClusterRegion(
        id="wan-link", kind="fabric", label="WAN link to the witness",
        x=30, y=37, w=40, h=4.5,
        description=L(
            standard=(
                "The routed connection from the site to wherever the witness "
                "runs. It carries no virtual machine data, and in a two-node "
                "cluster it can decide whether virtual machines run."
            ),
            novice=(
                "The long network line from this small site to head office, "
                "where the third voter lives. None of the data of the virtual "
                "machines travels over it, yet on a bad day it can decide "
                "whether they run at all."
            ),
            expert=(
                "Witness traffic path: no VM data, but a quorum dependency."
            ),
        ),
    ),
    ClusterRegion(
        id="witness", kind="management", label="Witness · another site",
        x=26, y=43, w=48, h=8,
        description=L(
            standard=(
                "The witness host: a small appliance, usually a virtual "
                "machine at a central site, holding a witness component for "
                "each object. It stores no copy of the data; it casts the "
                "vote that breaks a tie between the two nodes."
            ),
            novice=(
                "A small program, usually running as a virtual machine at "
                "head office, that keeps no copy of the data. Its only job is "
                "to vote, so that when the two servers cannot agree, one side "
                "has a majority."
            ),
            expert=(
                "Witness host holding witness components: votes, no data."
            ),
        ),
    ),
]

TWO_NODE_ANATOMY = ANATOMY.model_copy(
    update={
        "id": "vxrail-two-node",
        "name": "VxRail two-node cluster with a remote witness",
        "form_factor": "2× HCI nodes + redundant switch pair + witness host",
        "height": 52,
        "regions": [
            *[r for r in ANATOMY.regions if r.kind == "fabric"],
            *[
                r.model_copy(update={"label": r.label.replace("Node 1", "Node A")})
                for r in _node(1, 9)
            ],
            *[
                r.model_copy(update={"label": r.label.replace("Node 2", "Node B")})
                for r in _node(2, 23)
            ],
            *_WITNESS_SITE,
        ],
    }
)

ANATOMIES = {
    "two-node": TWO_NODE_ANATOMY,
    "two-node-node-first": TWO_NODE_ANATOMY,
    "first-run": ANATOMY,
    "node-add-mismatch": NODE_ADD_ANATOMY,
    # The four-host maintenance traces happen on the first-run map.
    "maintenance": ANATOMY,
    "too-full": ANATOMY,
    "maintenance-six-hosts": SIX_HOST_ANATOMY,
}
