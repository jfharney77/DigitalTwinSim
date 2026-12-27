"""Pure engine for the Dell PowerScale for Microsoft Azure twin.

``simulate()`` returns the deterministic trace of an on-premises file system
being extended into Azure: cloud nodes deployed, a cluster formed, the same
protocols brought up, a SyncIQ policy created, a dataset replicated across a
WAN link, and cloud compute mounting the result. Same purity rule as every
other twin in this repo: no FastAPI, no IO, no timers — the frontend owns the
playback clock, and each ``ExtendState`` is plain data the renderer consumes.

The idea this twin exists to teach: **the same file system with the hardware
deleted.**

OneFS, the operating system of a PowerScale cluster, runs here on Azure
virtual machines with managed disks attached. It does not know it is in a
cloud. So the trace deliberately *lacks* the steps a move to cloud storage
usually needs: there is no "convert the files to objects" step, no "rewrite
the paths" step, no "re-create the permissions" step, and no "change the
application's storage client" step. The counters ``format_conversions``,
``application_changes`` and ``dell_hardware_in_azure`` are zero on every
step, and ``namespaces`` is one from the moment the cloud cluster forms.

What the trace does contain is the bill. Replication is real work at a rate
the WAN link sets, and the arithmetic is done here, in pure functions the
tests pin directly:

    terabytes per minute = gigabits per second / 8 * 60 / 1000
    full sync minutes    = dataset terabytes / terabytes per minute

With the illustrative dataset (108 TB) and effective rate (8 Gb/s of a 10
Gb/s circuit) the first sync takes 30 hours, and a 2% daily change takes 36
minutes. ``transferred_tb`` on every step is recomputed by the tests from
``link_gbps`` and ``transfer_minutes``. All of these figures are
illustrative; the product limits (4 to 18 nodes, 5,760 TiB raw) are Dell's.
"""

from __future__ import annotations

from .leveling import L
from .models import Arithmetic, ExtendState

# --- product limits (Dell's deployment guide; Microsoft cites 18 / 5.6 PiB) --
MIN_CLOUD_NODES = 4
MAX_CLOUD_NODES = 18
MAX_RAW_TIB = 5760
ON_PREM_MAX_NODES = 252

# --- the illustrative build ---------------------------------------------------
CLOUD_NODES = 4
DISKS_PER_NODE = 20
DISK_TIB = 4  # a P50-class premium SSD managed disk
RAW_CAPACITY_TIB = CLOUD_NODES * DISKS_PER_NODE * DISK_TIB  # 320

# --- the illustrative dataset and link ----------------------------------------
DATASET_TB = 108.0
DAILY_CHANGE_PERCENT = 2.0
LINK_GBPS = 10.0       # the circuit
EFFECTIVE_GBPS = 8.0   # what replication actually gets of it

# One directory tree, one path — the same on both clusters.
SOURCE_PATH = "/ifs/research/corpus"
TARGET_PATH = "/ifs/research/corpus"
PROTOCOLS = ["NFS", "SMB", "S3"]

# --- region groups ------------------------------------------------------------
ONPREM_NODES = [f"node-{i}" for i in range(1, 5)]
ONPREM_DRIVES = [f"drives-{i}" for i in range(1, 5)]
CLOUD_VMS = [f"vm-{i}" for i in range(1, 5)]
CLOUD_DISKS = [f"disks-{i}" for i in range(1, 5)]

# The on-premises estate, serving. Lit on every step: nothing in this trace
# cuts it over, pauses it, or asks it to change.
ONPREM_SERVING = [
    "apps-onprem", "proto-onprem", "ns-onprem",
    *ONPREM_NODES, *ONPREM_DRIVES, "datacenter",
]
CLOUD_INFRA = [*CLOUD_VMS, *CLOUD_DISKS, "azure-platform"]

# Phases in which the link carries replication.
TRANSFER_PHASES = {"replicate", "incremental", "steady"}


def tb_per_minute(gbps: float) -> float:
    """Terabytes a link moves per minute at ``gbps`` (decimal units)."""
    return gbps / 8.0 * 60.0 / 1000.0


def transfer_minutes(terabytes: float, gbps: float) -> int:
    """Whole minutes to move ``terabytes`` at ``gbps``."""
    return round(terabytes / tb_per_minute(gbps))


def usable_fraction_plus_2n(nodes: int) -> float:
    """Illustrative usable share at OneFS +2n: two protection units per
    stripe, and a stripe no wider than the node count (capped at 16 data)."""
    data = max(1, min(nodes - 2, 16))
    return data / (data + 2)


FULL_SYNC_MINUTES = transfer_minutes(DATASET_TB, EFFECTIVE_GBPS)  # 1800
DAILY_CHANGE_TB = DATASET_TB * DAILY_CHANGE_PERCENT / 100.0       # 2.16
INCREMENTAL_MINUTES = transfer_minutes(DAILY_CHANGE_TB, EFFECTIVE_GBPS)  # 36

ARITHMETIC = Arithmetic(
    dataset_tb=DATASET_TB,
    daily_change_percent=DAILY_CHANGE_PERCENT,
    link_gbps=LINK_GBPS,
    effective_gbps=EFFECTIVE_GBPS,
    full_sync_hours=FULL_SYNC_MINUTES / 60.0,
    incremental_minutes=INCREMENTAL_MINUTES,
    source_path=SOURCE_PATH,
    target_path=TARGET_PATH,
    protocols=list(PROTOCOLS),
    cloud_nodes=CLOUD_NODES,
    disks_per_node=DISKS_PER_NODE,
    disk_tib=DISK_TIB,
    raw_capacity_tib=RAW_CAPACITY_TIB,
    min_cloud_nodes=MIN_CLOUD_NODES,
    max_cloud_nodes=MAX_CLOUD_NODES,
    max_raw_tib=MAX_RAW_TIB,
    on_prem_max_nodes=ON_PREM_MAX_NODES,
)

_DAY = 24 * 60
_HALF_SYNC = FULL_SYNC_MINUTES // 2  # 900
_HALF_TB = _HALF_SYNC * tb_per_minute(EFFECTIVE_GBPS)  # 54.0

# Clock, in minutes. Deployment timings are illustrative.
_T_DEPLOY = 20
_T_FORM = 45
_T_SERVE = 60
_T_PAIR = 75
_T_HALF = _T_PAIR + _HALF_SYNC
_T_FULL = _T_HALF + _HALF_SYNC
_T_INCR = _T_FULL + _DAY
_T_ATTACH = _T_INCR + 15
_T_STEADY = _T_INCR + _DAY


def _zeroes() -> dict:
    return dict(format_conversions=0, application_changes=0, dell_hardware_in_azure=0)


def simulate() -> list[ExtendState]:
    """An on-premises file system extended into Azure — the same file system
    at both ends, and nothing converted in between."""
    return [
        ExtendState(
            step=0,
            phase="onprem",
            label="A cluster in the data centre, and nothing in Azure yet",
            description=L(
                novice=(
                    "Start with what already exists. A company has a "
                    "PowerScale cluster in its own building: four storage "
                    "computers, called nodes, that together offer one large "
                    "shared folder. One part of that folder, at the path "
                    f"{SOURCE_PATH}, holds 108 terabytes of research data — "
                    "roughly what twenty thousand full-length films would "
                    "take. The programs that use it run in the same "
                    "building. The company now wants to run some work on "
                    "graphics processors (GPUs) rented from Microsoft's "
                    "cloud, Azure, and those processors need the data close "
                    "to them. The usual way to do that means changing the "
                    "data into a different form and changing the programs "
                    "to match. Watch for those steps in what follows. They "
                    "never come. The right side of the picture is dark "
                    "because nothing has been rented yet."
                ),
                plain=(
                    "The starting point is an on-premises PowerScale "
                    "cluster: four nodes presenting one file system, serving "
                    "applications over NFS and SMB. One directory, "
                    f"{SOURCE_PATH}, holds a 108 TB dataset. The organisation "
                    "wants to run GPU work in Azure against that data. "
                    "Usually that means copying it into a cloud storage "
                    "service with a different format, different paths and "
                    "different permissions, then changing the application "
                    "to match. This trace does none of that. The Azure side "
                    "of the map is dark for now: nothing has been deployed."
                ),
                standard=(
                    "An on-premises PowerScale cluster, four nodes, one "
                    "OneFS file system rooted at /ifs, serving applications "
                    f"over NFS and SMB. One directory tree, {SOURCE_PATH}, "
                    "holds a 108 TB dataset (illustrative). The organisation "
                    "wants to train against it on GPUs rented in Azure. The "
                    "conventional route copies the data into a cloud-native "
                    "service — usually an object store — which means a new "
                    "format, new paths, a new permissions model, and an "
                    "application changed to speak to it. Note that this "
                    "trace has no such steps: the three counters for format "
                    "conversions, application changes and Dell hardware in "
                    "Azure read zero here and on every later step. The "
                    "right-hand column is dark because nothing is deployed."
                ),
                technical=(
                    "Baseline: a four-node on-premises OneFS cluster "
                    f"serving NFS and SMB; source tree {SOURCE_PATH}, 108 TB "
                    "(illustrative). Goal: GPU compute in Azure against the "
                    "same data. The usual object-store route implies format "
                    "conversion, path and ACL remapping, and a changed "
                    "storage client; none of those steps exists in this "
                    "trace. Zero counters hold from here to the end. No "
                    "Azure resources yet."
                ),
                expert=(
                    f"Four-node on-premises OneFS; {SOURCE_PATH}, 108 TB "
                    "(illustrative). No Azure resources. Conversion, "
                    "application-change and hardware counters: 0, invariant."
                ),
            ),
            active_regions=list(ONPREM_SERVING),
            elapsed_minutes=0,
            cloud_nodes=0,
            namespaces=0,
            raw_capacity_tib=0,
            replicated_percent=0,
            transferred_tb=0.0,
            link_gbps=0.0,
            transfer_minutes=0,
            **_zeroes(),
        ),
        ExtendState(
            step=1,
            phase="deploy",
            label="Four virtual machines and their managed disks are created",
            description=L(
                novice=(
                    "Nobody orders a box, and no lorry arrives. An "
                    "administrator runs a script — written for a tool called "
                    "Terraform, which builds cloud resources from a "
                    "description — and Azure creates four virtual machines. "
                    "A virtual machine is a computer you rent by the hour "
                    "that exists as a share of a much larger computer in "
                    "Microsoft's building. Each one gets twenty rented "
                    "disks, called managed disks, of four tebibytes each, "
                    "which comes to 320 tebibytes in all (a tebibyte is a "
                    "little larger than a terabyte). The script also sets "
                    "up a private network for them, which Azure calls a "
                    "virtual network, and asks Azure to place the four "
                    "machines on separate racks so that one rack failing "
                    "does not stop all of them. Four is the smallest "
                    "cluster this product allows, and eighteen is the "
                    "largest. The counter for Dell hardware in Azure reads "
                    "zero, and it will stay there."
                ),
                plain=(
                    "Deployment is a Terraform run, not a delivery. It "
                    "creates four Azure virtual machines, attaches twenty "
                    "4 TiB managed disks to each (320 TiB raw in total), "
                    "and builds the network around them: a virtual network "
                    "with separate subnets for cluster traffic and client "
                    "access, and an availability set that spreads the "
                    "machines across racks. Four nodes is the product's "
                    "minimum and eighteen its maximum. Every node must be "
                    "the same virtual machine size with the same disks. "
                    "No Dell hardware is involved, which is what the third "
                    "zero counter records."
                ),
                standard=(
                    "A Terraform module creates the cluster's "
                    "infrastructure in the customer's own subscription: "
                    "four virtual machines of one size, twenty 4 TiB "
                    "premium SSD managed disks on each (320 TiB raw; the "
                    "disk count and size are illustrative), a virtual "
                    "network with an internal subnet for back-end traffic "
                    "and an external subnet for clients, network security "
                    "groups, and an availability set tied to a proximity "
                    "placement group so the nodes sit on separate racks "
                    "but close together. Four nodes is the minimum Dell "
                    "supports and eighteen the maximum, with every node "
                    "identical. Two things are already true that are not "
                    "true on-premises. Nothing was manufactured or shipped, "
                    "so dellHardwareInAzure is 0. And each managed disk is "
                    "already stored redundantly by Azure before OneFS has "
                    "written a byte — the protection OneFS adds next is "
                    "layered on top of that, and paid for on top of that."
                ),
                technical=(
                    "Terraform provisions, in the customer subscription: "
                    "four same-size VMs (Ddv5/Ddsv5/Edv5/Edsv5 series are "
                    "the supported families), 20 × 4 TiB premium SSD "
                    "managed disks per node for 320 TiB raw (illustrative "
                    "build), a VNet with internal and external subnets and "
                    "NSGs, and an availability set bound to a proximity "
                    "placement group. Limits: 4–18 nodes, 10–5,760 TiB raw, "
                    "uniform nodes. The managed disks are locally redundant "
                    "beneath OneFS, so cluster protection is a second "
                    "layer. No Dell hardware: counter 0."
                ),
                expert=(
                    "Terraform: 4 uniform VMs, 20 × 4 TiB premium SSD "
                    "each, 320 TiB raw (illustrative); VNet, two subnets, "
                    "availability set plus proximity placement group. "
                    "Limits 4–18 nodes, ≤5,760 TiB. Disks already "
                    "redundant beneath OneFS."
                ),
            ),
            active_regions=[*ONPREM_SERVING, *CLOUD_INFRA],
            elapsed_minutes=_T_DEPLOY,
            cloud_nodes=CLOUD_NODES,
            namespaces=0,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=0,
            transferred_tb=0.0,
            link_gbps=0.0,
            transfer_minutes=0,
            **_zeroes(),
        ),
        ExtendState(
            step=2,
            phase="form",
            label="OneFS boots on the virtual machines and forms one cluster",
            description=L(
                novice=(
                    "Each rented machine starts up running OneFS, the same "
                    "software the boxes in the data centre run. OneFS looks "
                    "for other nodes on its private network, finds three, "
                    "and joins them into one team, called a cluster. It "
                    "treats the rented disks as its drives. From the "
                    "inside, OneFS cannot tell that its computer is a share "
                    "of someone else's or that its drives are rented: it "
                    "sees processors, memory, a network and disks, which is "
                    "all it ever sees. The cluster now offers one shared "
                    "folder, starting at /ifs, just like the cluster at "
                    "home. The counter called namespaces, which means "
                    "shared file systems, changes from zero to one here. "
                    "It will not go higher. OneFS also spreads every file "
                    "across the four machines with enough spare "
                    "information that any two could fail without losing "
                    "data, even though Azure is already keeping extra "
                    "copies of every disk underneath."
                ),
                plain=(
                    "The four virtual machines boot OneFS — the same "
                    "operating system as the appliances — discover each "
                    "other on the internal subnet, and form a cluster. "
                    "OneFS treats the managed disks as its drives and lays "
                    "out one file system across all four nodes, rooted at "
                    "/ifs. The namespaces counter goes from 0 to 1 and "
                    "stays there. OneFS has no idea it is virtual: it sees "
                    "processors, memory, network interfaces and block "
                    "devices. It applies its default +2n protection, which "
                    "tolerates two node failures, on top of disks Azure "
                    "already keeps redundant. On four nodes that costs "
                    "about half the raw capacity."
                ),
                standard=(
                    "The four virtual machines boot OneFS, find each other "
                    "over the internal subnet, and form a cluster — the "
                    "same join an appliance cluster performs, because it is "
                    "the same code. OneFS takes the managed disks as its "
                    "drives and lays one file system across every node, "
                    "rooted at /ifs. The namespaces counter moves from 0 to "
                    "1 here and never moves again: the cloud cluster "
                    "inherits OneFS's refusal to carve volumes, which is "
                    "the DellPowerScale twin's whole subject. Nothing in "
                    "OneFS knows the hardware is gone. It sees CPUs, "
                    "memory, interfaces and block devices. It also applies "
                    "its own protection — +2n by default, tolerating two "
                    "failed nodes — and here is the first honest cost: on "
                    "four nodes that leaves roughly half of the 320 TiB "
                    "usable (an illustrative figure), and it sits above "
                    "disks Azure has already made redundant. The two "
                    "layers answer different failures, a lost node versus "
                    "a lost device, but the capacity is bought twice."
                ),
                technical=(
                    "OneFS boots on each VM, the nodes join over the "
                    "internal subnet, and /ifs is laid out across all four "
                    "with managed disks as the drive layer. Namespace count "
                    "0 → 1, invariant thereafter. Protection defaults to "
                    "+2n (+2d:1n is supported with capacity restrictions); "
                    "at four nodes that is a 2+2 layout, about 50% of 320 "
                    "TiB usable (illustrative), stacked on locally "
                    "redundant managed disks. Node-level and device-level "
                    "redundancy cover different faults; the overhead "
                    "compounds."
                ),
                expert=(
                    "OneFS forms a four-node cluster on VMs; /ifs over "
                    "managed disks. Namespaces 0 → 1. +2n at four nodes ≈ "
                    "50% usable (illustrative), above already-redundant "
                    "disks."
                ),
            ),
            active_regions=[*ONPREM_SERVING, *CLOUD_INFRA, "ns-azure"],
            elapsed_minutes=_T_FORM,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=0,
            transferred_tb=0.0,
            link_gbps=0.0,
            transfer_minutes=0,
            **_zeroes(),
        ),
        ExtendState(
            step=3,
            phase="serve",
            label="The same protocols come up in Azure, over an empty /ifs",
            description=L(
                novice=(
                    "A computer asks a storage system for files using an "
                    "agreed language, called a protocol. The cluster at "
                    "home speaks three that matter here: NFS, which Linux "
                    "computers use; SMB, which Windows uses; and S3, which "
                    "web-style programs use. The cloud cluster now starts "
                    "speaking the same three, from all four of its "
                    "machines. Nothing was installed to make that happen. "
                    "The protocols are part of OneFS, so they came with it. "
                    "The same is true of the rules about who may open "
                    "which file, and of the tools an administrator uses to "
                    "run the cluster. The only difference from home, at "
                    "this moment, is that the shared folder in the cloud is "
                    "empty. The two blocks in the second row of the picture "
                    "are now both lit, and they are drawn the same on "
                    "purpose."
                ),
                plain=(
                    "The cloud cluster brings up NFS, SMB and S3 on every "
                    "node — the same protocol stack the on-premises cluster "
                    "runs, because it ships inside OneFS. The same goes for "
                    "the permissions model, the identity mapping between "
                    "Windows and Unix users, and the administration "
                    "interface. A client inside the virtual network could "
                    "mount /ifs now and would find an ordinary, empty "
                    "PowerScale file system. The two protocol blocks on the "
                    "map are identical in size and kind, and both are lit."
                ),
                standard=(
                    "NFS, SMB and S3 come up on every cloud node, reachable "
                    "from the external subnet. This is not a gateway "
                    "translating to some other store: it is OneFS's own "
                    "protocol stack, the one the appliances run, along with "
                    "the same permissions model (POSIX mode bits and "
                    "Windows access control lists on the same files), the "
                    "same identity mapping, and the same administrative "
                    "interface. A client in the virtual network could mount "
                    "/ifs now and find an ordinary PowerScale file system "
                    "with nothing in it. On the map the two protocol blocks "
                    "are the same size and the same kind; so are the two "
                    "namespaces. On-premises OneFS also offers HDFS, which "
                    "Dell and Microsoft do not list for the Azure offering, "
                    "so it is not drawn."
                ),
                technical=(
                    "NFS, SMB and S3 listen on every cloud node via the "
                    "external subnet. Native OneFS protocol heads, not a "
                    "gateway: same mixed POSIX/ACL permission model, same "
                    "identity mapping, same management plane. /ifs is "
                    "mountable and empty. HDFS is not among the protocols "
                    "Dell and Microsoft list for Azure and is omitted from "
                    "the map."
                ),
                expert=(
                    "Native NFS/SMB/S3 up on all cloud nodes; same ACL and "
                    "identity model as on-premises. /ifs mountable, empty. "
                    "HDFS not listed for Azure."
                ),
            ),
            active_regions=[*ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure"],
            elapsed_minutes=_T_SERVE,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=0,
            transferred_tb=0.0,
            link_gbps=0.0,
            transfer_minutes=0,
            **_zeroes(),
        ),
        ExtendState(
            step=4,
            phase="pair",
            label="A SyncIQ policy joins the source path to the same path in Azure",
            description=L(
                novice=(
                    "Now the two clusters are introduced to each other. "
                    "OneFS includes a copying service called SyncIQ. The "
                    "administrator writes one rule, called a policy, on the "
                    "cluster at home. The rule says: take the folder at "
                    f"{SOURCE_PATH} and keep a copy of it on the cloud "
                    f"cluster at {TARGET_PATH}. Read those two paths again: "
                    "they are the same. That is a choice, and it is the one "
                    "that lets programs in the cloud find the data where "
                    "they expect it. Because both ends run OneFS, the "
                    "policy does not need to describe how to repackage "
                    "anything. It copies files as files, with their names, "
                    "folders, owners and permissions. No data has moved "
                    "yet, so the line between the two sides is still dark. "
                    "One rule to remember: while this policy is in force, "
                    "the copy in the cloud can be read but not changed."
                ),
                plain=(
                    "The administrator creates a SyncIQ policy on the "
                    "on-premises cluster. SyncIQ is OneFS's built-in "
                    "replication: a policy names a source directory, a "
                    "target cluster and a target directory, and runs on a "
                    f"schedule. Here the source is {SOURCE_PATH} and the "
                    "target is the same path on the Azure cluster. Since "
                    "both ends are OneFS, files travel as files, with their "
                    "directory structure, ownership and permissions. There "
                    "is nothing to convert. No data has crossed yet, so the "
                    "link is dark. While the policy is active the target "
                    "directory is read-only."
                ),
                standard=(
                    "A SyncIQ policy is created on the source cluster. "
                    "SyncIQ is OneFS's asynchronous replication: a policy "
                    "names a source directory, a target cluster and a "
                    "target directory, and runs on a schedule. The source "
                    f"is {SOURCE_PATH}; the target is {TARGET_PATH} on the "
                    "Azure cluster — the same path, by choice, so that "
                    "anything written to expect the tree finds it. Because "
                    "the far end is also OneFS, the policy has nothing to "
                    "say about format: files replicate as files, with "
                    "directory structure, ownership, mode bits and access "
                    "control lists intact, and formatConversions has no "
                    "step in which it could become non-zero. No data has "
                    "moved, so the link is dark and its rate is 0. One "
                    "property to carry forward: the target directory is "
                    "read-only for as long as the policy is in force, and "
                    "making it writable is a deliberate failover."
                ),
                technical=(
                    f"SyncIQ policy created: source {SOURCE_PATH}, target "
                    f"{TARGET_PATH} on the Azure cluster, scheduled. "
                    "OneFS-to-OneFS replication carries file data, "
                    "directory structure, ownership, mode bits and ACLs "
                    "natively; no format mapping is expressed or needed. "
                    "Link idle, rate 0, nothing transferred. Target "
                    "directory is read-only while the policy is active; "
                    "allow-writes is the failover action."
                ),
                expert=(
                    f"SyncIQ policy {SOURCE_PATH} → same path on Azure. "
                    "Native OneFS replication: data, structure, ACLs. "
                    "Target read-only. Link idle."
                ),
            ),
            active_regions=[
                *ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure", "synciq",
            ],
            elapsed_minutes=_T_PAIR,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=0,
            transferred_tb=0.0,
            link_gbps=0.0,
            transfer_minutes=0,
            **_zeroes(),
        ),
        ExtendState(
            step=5,
            phase="replicate",
            label="The first sync: every file crosses the link, at the link's speed",
            description=L(
                novice=(
                    "The first run of the policy has to copy everything, "
                    "and this is where the real cost of the whole idea "
                    "shows up. The two sites are joined by one network "
                    "line. In this example it can carry ten gigabits each "
                    "second, and the copying gets eight of those, which "
                    "works out to about 3.6 terabytes an hour. The folder "
                    "holds 108 terabytes, so the first copy takes 108 "
                    "divided by 3.6, which is 30 hours. This picture is "
                    "taken halfway, 15 hours in, with 54 terabytes across. "
                    "Adding more machines at either end would not help, "
                    "because the line in the middle is the narrow part; "
                    "that is why it is drawn as the thinnest block in its "
                    "row. This is the longest stage in the whole story. "
                    "Notice what is not happening during it: the programs "
                    "at home keep working, and nothing is being turned "
                    "into a different kind of data on the way."
                ),
                plain=(
                    "The policy's first run is a full copy, and it runs at "
                    "the speed of the WAN link. The example uses a 10 Gb/s "
                    "circuit with 8 Gb/s available to replication, which "
                    "is about 3.6 TB an hour. At that rate the 108 TB "
                    "dataset needs 30 hours. This step is the halfway "
                    "point: 15 hours in, 54 TB transferred, 50% present at "
                    "the target. Node counts at either end do not change "
                    "the answer, because the link is the bottleneck. This "
                    "is the trace's longest stage. On-premises "
                    "applications keep running throughout, and the data is "
                    "not transformed in transit."
                ),
                standard=(
                    "The first run of the policy is a full sync, and its "
                    "duration is set by the link, not by either cluster. "
                    "With an illustrative 10 Gb/s circuit and 8 Gb/s "
                    "available to replication, the rate is 8 ÷ 8 × 3,600 ÷ "
                    "1,000 = 3.6 TB an hour, so 108 TB takes 30 hours. This "
                    "step is the midpoint: 900 minutes of transfer, 54 TB "
                    "across, 50% at the target. It carries the trace's "
                    "largest cycle cost because it is the honest price of "
                    "the product's claim — the data moves without being "
                    "converted, but it still has to move, and a WAN is "
                    "slow. Adding nodes to either cluster would not shorten "
                    "it; the link block on the map is the narrowest in its "
                    "row for that reason. Meanwhile the on-premises "
                    "applications are still being served, since replication "
                    "reads from snapshots and is not a cutover."
                ),
                technical=(
                    "Initial full sync, link-bound: 8 Gb/s effective of a "
                    "10 Gb/s circuit (illustrative) = 3.6 TB/h, so 108 TB "
                    "= 30 h. Snapshot at the midpoint: 900 transfer "
                    "minutes, 54 TB, 50%. Unique maximum cycle cost. "
                    "Cluster size at either end does not move the bound. "
                    "SyncIQ replicates from a source snapshot, so the "
                    "on-premises workload continues uninterrupted. No "
                    "transformation in flight."
                ),
                expert=(
                    "Full sync at 8 Gb/s effective (illustrative): 3.6 "
                    "TB/h, 108 TB in 30 h. Midpoint: 54 TB, 50%. Longest "
                    "stage; link-bound, not node-bound."
                ),
            ),
            active_regions=[
                *ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure",
                "synciq", "link",
            ],
            elapsed_minutes=_T_HALF,
            cycle_cost=6,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=50,
            transferred_tb=_HALF_TB,
            link_gbps=EFFECTIVE_GBPS,
            transfer_minutes=_HALF_SYNC,
            **_zeroes(),
        ),
        ExtendState(
            step=6,
            phase="replicate",
            label="Thirty hours on, the same tree exists in Azure",
            description=L(
                novice=(
                    "Thirty hours after it began, the first copy is "
                    "complete: all 108 terabytes are in the cloud. Look at "
                    "what arrived. It is not a pile of renamed objects in "
                    "a bucket, and it is not an archive that needs "
                    "unpacking. It is the same folder, at the same path, "
                    "with the same subfolders and the same file names. "
                    "Each file has the same owner and the same rules about "
                    "who may read it. A person who can open a file at home "
                    "can open it in the cloud, and a person who cannot, "
                    "still cannot. The counter for format conversions "
                    "reads zero because there was no moment when the data "
                    "was anything other than OneFS files. The copy can be "
                    "read but not written to, which is how SyncIQ keeps it "
                    "an exact match for the original."
                ),
                plain=(
                    "The full sync finishes after 30 hours of transfer: "
                    "108 TB sent, 100% at the target. What exists in Azure "
                    f"is the same directory tree at {TARGET_PATH}, with the "
                    "same file names, ownership and permissions as the "
                    "source. It is immediately readable over NFS, SMB and "
                    "S3. No conversion job ran and none is pending. The "
                    "target stays read-only while the policy is in force, "
                    "which keeps it identical to the source as of the last "
                    "run."
                ),
                standard=(
                    "The full sync completes: 1,800 minutes of transfer, "
                    "108 TB across, 100% at the target. What arrived is the "
                    f"tree itself — {TARGET_PATH}, the same path as the "
                    "source, with the same names, the same ownership and "
                    "the same access control lists — readable at once over "
                    "NFS, SMB and S3 from inside the virtual network. "
                    "There was no interval in which the data was objects "
                    "in a bucket or blocks in an image, so "
                    "formatConversions is 0 for the reason that matters: "
                    "not that a conversion was done efficiently, but that "
                    "there was nothing to convert between. The target is "
                    "read-only while the policy is active. It is a replica "
                    "as of the last run, not a second master."
                ),
                technical=(
                    "Full sync complete: 1,800 transfer minutes, 108 TB, "
                    f"100%. Target tree at {TARGET_PATH} matches the "
                    "source in names, ownership, mode bits and ACLs, and "
                    "is served immediately over NFS, SMB and S3. No "
                    "intermediate representation existed; conversion "
                    "counter 0 by construction. Target read-only, "
                    "consistent to the last completed run."
                ),
                expert=(
                    "Full sync done: 108 TB, 100%, 30 h. Identical tree, "
                    "path and ACLs at target; served at once. Read-only "
                    "replica."
                ),
            ),
            active_regions=[
                *ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure",
                "synciq", "link",
            ],
            elapsed_minutes=_T_FULL,
            cycle_cost=3,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=100,
            transferred_tb=DATASET_TB,
            link_gbps=EFFECTIVE_GBPS,
            transfer_minutes=_HALF_SYNC,
            **_zeroes(),
        ),
        ExtendState(
            step=7,
            phase="incremental",
            label="A day later, only the changes cross: 36 minutes",
            description=L(
                novice=(
                    "A day passes. People at home have added and changed "
                    "files, about two percent of the folder, which is 2.16 "
                    "terabytes. The policy runs again on its schedule. "
                    "This time it does not copy everything. SyncIQ "
                    "compares the folder now with a saved picture of the "
                    "folder as it was at the last run, and sends only the "
                    "parts that differ. At the same line speed, 2.16 "
                    "terabytes takes 36 minutes, where the first copy took "
                    "30 hours. This is how the two sides stay close "
                    "without the line being busy all day. It also shows "
                    "the limit of the arrangement. The cloud copy is only "
                    "as fresh as the last run, which began at least a job ago, "
                    "so the most you can lose is the time between runs plus "
                    "the time one run takes. It also follows the original "
                    "faithfully: if someone deletes a file at home by "
                    "mistake, the next run deletes it in the cloud too. "
                    "Keeping a copy in step is not the same thing as "
                    "keeping a backup."
                ),
                plain=(
                    "The next scheduled run is incremental. SyncIQ "
                    "compares the current state of the source with the "
                    "snapshot from the previous run and sends only what "
                    "changed. With 2% of the dataset changed in a day, "
                    "that is 2.16 TB, which takes 36 minutes at the same "
                    "8 Gb/s. The target is now current as of this run. "
                    "Two limits follow. The Azure copy is always behind "
                    "the source by up to one schedule interval plus one "
                    "job's run. And "
                    "replication copies mistakes as faithfully as "
                    "anything else, so it is not a backup."
                ),
                standard=(
                    "A day on, the scheduled run is incremental. SyncIQ "
                    "compares the source against the snapshot it kept "
                    "from the previous run and sends only the changed "
                    "blocks. With an illustrative 2% daily change, that is "
                    "2.16 TB, and at the same 8 Gb/s it takes 36 minutes — "
                    "against 30 hours for the full sync. The link is still "
                    "the bound; it simply has fifty times less to carry. "
                    "Two consequences deserve plain statement. The target "
                    "lags the source by up to one schedule interval plus one "
                    "job's run, so its recovery point is longer than the "
                    "interval, not zero. And "
                    "replication is not a backup: a file deleted or "
                    "encrypted at the source is deleted or encrypted at "
                    "the target on the next run. The DellPowerProtect twin "
                    "in this repo covers what a protected, isolated copy "
                    "requires."
                ),
                technical=(
                    "Scheduled incremental: snapshot-differential "
                    "replication sends changed blocks only. 2% daily "
                    "change (illustrative) = 2.16 TB = 36 transfer minutes "
                    "at 8 Gb/s, versus 1,800 for the full sync. Recovery "
                    "point is the schedule interval plus the job time. Deletions and "
                    "corruption replicate; SyncIQ is a replica mechanism, "
                    "not a backup — see DellPowerProtect for isolated "
                    "copies."
                ),
                expert=(
                    "Incremental: 2.16 TB changed (2%, illustrative), 36 "
                    "min at 8 Gb/s. RPO = interval + job time. Replication "
                    "is not backup."
                ),
            ),
            active_regions=[
                *ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure",
                "synciq", "link",
            ],
            elapsed_minutes=_T_INCR,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=100,
            transferred_tb=DATASET_TB + DAILY_CHANGE_TB,
            link_gbps=EFFECTIVE_GBPS,
            transfer_minutes=INCREMENTAL_MINUTES,
            **_zeroes(),
        ),
        ExtendState(
            step=8,
            phase="attach",
            label="Cloud GPUs mount the same path, and the application does not change",
            description=L(
                novice=(
                    "Now the reason for all of this. The company starts "
                    "some GPU machines in Azure, in the same private "
                    "network as the cloud cluster. The training program "
                    "that runs on them is the one the team already uses "
                    "at home. It is told to find its data at "
                    f"{TARGET_PATH}, the same place it has always looked. "
                    "It asks for files in the same language, NFS. It "
                    "finds the same folders and the same file names, and "
                    "the same people are allowed to read them. Nobody "
                    "edited the program, swapped a storage library, or "
                    "wrote a script to translate paths. The counter for "
                    "application changes reads zero. The line between the "
                    "sites is dark, because the processors are reading "
                    "from machines a few steps away in the same network, "
                    "not across the slow line. The cloud copy is still "
                    "read-only, which suits a job that only reads its "
                    "training data."
                ),
                plain=(
                    "GPU virtual machines start in the same virtual "
                    "network and mount the Azure cluster over NFS. The "
                    "training job is the one that runs on-premises, with "
                    f"the same data path, {TARGET_PATH}, the same protocol "
                    "and the same permissions. Nothing in the application "
                    "was edited, so applicationChanges stays at 0. Reads "
                    "are local to Azure; the WAN link carries none of them "
                    "and is dark. The target is read-only, which is fine "
                    "for reading a training set. Results have to be "
                    "written somewhere else on the cluster."
                ),
                standard=(
                    "GPU virtual machines in the same virtual network "
                    "mount the Azure cluster over NFS and start the "
                    "training job — the same job that runs on-premises, "
                    f"pointed at the same path, {TARGET_PATH}, over the "
                    "same protocol, under the same permissions. "
                    "applicationChanges is 0, and this step is the one "
                    "that could have made it otherwise: with an "
                    "object-store copy the job would need a different "
                    "client library, different paths and a different "
                    "credentials model. The WAN link is dark and its rate "
                    "is 0, because every read is served inside Azure; the "
                    "slow circuit was paid for once, during the sync, and "
                    "is not in the training loop. The replica is "
                    "read-only, which suits reading a corpus. Checkpoints "
                    "and results go to a different directory on the same "
                    "cluster, outside the policy's target."
                ),
                technical=(
                    "GPU VMs in the VNet mount the cloud cluster over NFS "
                    f"at {TARGET_PATH} and run the unmodified on-premises "
                    "job: same path, protocol, identity and ACL "
                    "semantics. Application-change counter 0. Reads are "
                    "served in-region; WAN rate 0, link dark. Target tree "
                    "is read-only under the active policy; writable "
                    "output lands in a directory outside the policy "
                    "target."
                ),
                expert=(
                    f"Cloud GPUs mount {TARGET_PATH} over NFS; unmodified "
                    "job. Reads in-region, WAN idle. Replica read-only; "
                    "outputs elsewhere on the cluster."
                ),
            ),
            active_regions=[
                *ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure",
                "synciq", "gpu-azure",
            ],
            elapsed_minutes=_T_ATTACH,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=100,
            transferred_tb=DATASET_TB + DAILY_CHANGE_TB,
            link_gbps=0.0,
            transfer_minutes=0,
            **_zeroes(),
        ),
        ExtendState(
            step=9,
            phase="steady",
            label="Two clusters, the same file system, one nightly sync",
            description=L(
                novice=(
                    "This is how things stay. At home, people keep working "
                    "against the cluster of boxes. In Azure, the GPUs keep "
                    "reading from the cluster of rented machines. Once a "
                    "day the copying service sends the day's changes "
                    "across the line, which takes about 36 minutes, and "
                    "that is the moment shown here, with everything lit. "
                    "Add up what it took. No Dell hardware was shipped to "
                    "the cloud. No data was changed into another form. No "
                    "program was rewritten. The cloud cluster still offers "
                    "exactly one shared file system. And add up what it "
                    "cost, because the costs are real. The first copy "
                    "took 30 hours, and the line set that. The rented "
                    "disks were already kept safe by Azure, and OneFS "
                    "protects them again. And the cloud cluster can grow "
                    "to eighteen machines at most, where a cluster of "
                    "boxes can reach 252. When the work is finished the "
                    "rented machines can simply be deleted, which is one "
                    "thing boxes cannot do."
                ),
                plain=(
                    "Steady state. On-premises applications use the "
                    "appliance cluster, Azure GPUs read from the cloud "
                    "cluster, and a nightly incremental sync of about 36 "
                    "minutes keeps the replica current; this step shows "
                    "one in progress. Totals: no Dell hardware in Azure, "
                    "no format conversions, no application changes, and "
                    "one namespace in the cloud. Costs: the 30-hour first "
                    "sync was set by the link; OneFS protection is "
                    "layered on disks Azure already protects; and the "
                    "customer-managed cloud cluster is limited to 18 "
                    "nodes and 5,760 TiB raw, against 252 nodes "
                    "on-premises. The cloud cluster can also be deleted "
                    "when the project ends."
                ),
                standard=(
                    "Steady state, caught during a nightly sync so that "
                    "everything is lit. On-premises applications are "
                    "served by the appliance cluster as they were at step "
                    "one. Azure GPUs read the replica in-region. Each "
                    "night about 2.16 TB of changes cross the link in 36 "
                    "minutes. The four hero numbers have not moved: one "
                    "namespace in the cloud, zero format conversions, "
                    "zero application changes, zero Dell hardware in "
                    "Azure. The bill is equally plain. The first sync "
                    "took 30 hours because the link said so. Protection "
                    "is paid for twice, once by Azure under the disks and "
                    "once by OneFS across the nodes. And the ceiling is "
                    "low: 18 nodes and 5,760 TiB raw for the "
                    "customer-managed edition (Microsoft cites 8.4 PB for "
                    "the Dell-managed service), where an on-premises "
                    "cluster reaches 252 nodes. This is an extension of "
                    "an estate, sized for the data a cloud workload "
                    "needs, and unlike an appliance it can be switched "
                    "off when the workload ends."
                ),
                technical=(
                    "Steady state during a nightly incremental: 2.16 TB, "
                    "36 minutes, 8 Gb/s. On-premises service unchanged "
                    "since step 0; cloud GPUs read in-region. Invariants "
                    "held: namespaces 1, conversions 0, application "
                    "changes 0, Dell hardware in Azure 0. Costs: "
                    "link-bound 30 h seed; node-level protection over "
                    "locally redundant disks; ceilings of 18 nodes and "
                    "5,760 TiB raw customer-managed (8.4 PB Dell-managed "
                    "per Microsoft) against 252 nodes on-premises. The "
                    "cloud cluster is deletable capacity."
                ),
                expert=(
                    "Steady: nightly 2.16 TB / 36 min. Namespaces 1; "
                    "conversions, application changes, hardware 0. Costs: "
                    "30 h link-bound seed, double redundancy, 18-node / "
                    "5,760 TiB ceiling against 252 nodes."
                ),
            ),
            active_regions=[
                *ONPREM_SERVING, *CLOUD_INFRA, "ns-azure", "proto-azure",
                "synciq", "link", "gpu-azure",
            ],
            elapsed_minutes=_T_STEADY,
            cloud_nodes=CLOUD_NODES,
            namespaces=1,
            raw_capacity_tib=RAW_CAPACITY_TIB,
            replicated_percent=100,
            transferred_tb=DATASET_TB + 2 * DAILY_CHANGE_TB,
            link_gbps=EFFECTIVE_GBPS,
            transfer_minutes=INCREMENTAL_MINUTES,
            **_zeroes(),
        ),
    ]
