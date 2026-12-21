"""Pure expansion engine for the PowerScale F910 twin.

``simulate()`` returns the deterministic trace of a running cluster gaining a
denser kind of node; ``simulate_single_node()`` is the counterfactual in which
only one arrives. No FastAPI, no IO, no clock, no randomness: the frontend
owns playback, and each ``ExpandState`` is plain data.

The idea: **a cluster grows one node pool at a time, and only compatible
nodes join a pool.** A cluster of four F600 nodes is one node pool. Three
F910 nodes join the cluster. They do not join the F600 pool, because Dell
names only the F900 as the F910's pool-compatible platform; three like nodes
are the minimum for a pool, so they form a second one. A file pool policy
then names that pool for one directory, the SmartPools job moves the
directory's data there with every file open, and the namespace is the same
one file system before and after.

Every number a state carries is computed here from the constants below and
the placements; nothing is typed twice. Which constants come from a Dell page
and which are this twin's own choices is written beside each one and again in
the README.

What the model does not capture: inline data reduction, the space metadata
mirrors and the virtual hot spare take, the extra raw space a file occupies
while it is being moved, the transfer limit that stops a policy filling its
target, and client writes during the trace (file data is held at 150 TB so
the ledger can be read).
"""

from __future__ import annotations

from .leveling import L
from .models import (
    ExpandState,
    NodeCountRow,
    Placement,
    PolicyMove,
    PoolState,
)

# --- constants ---------------------------------------------------------------

#: Dell: "A minimum of 3 nodes is required to create a new node pool for the
#: F210, F710, and F910." (PowerScale All-Flash F210, F710 & F910, InfoHub.)
MIN_NODES_PER_POOL = 3

#: The widest pool this twin draws a +2d:1n stripe for. Up to here the stripe
#: widens by two units a node (4+2 at three nodes, 6+2 at four); at nine it is
#: 16+2, the widest OneFS lays out, and it stops. From a search summary of
#: the OneFS 7.2.1 administration guide's overhead table: the page itself did
#: not load, so this is an assumption to check, not a sourced figure. Beyond
#: it the twin states no stripe and no gain from a further node.
MAX_WIDENING_NODES = 9

#: Parity units in one +2d:1n stripe. That this is the level these pools run
#: is an assumption: it is the default, but Dell's best-practices article
#: (https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices)
#: says hybrid schemes suit dense all-flash nodes such as the F910, and no page
#: read says what OneFS suggests for a pool of 24 x 15.36 TB nodes.
STRIPE_PARITY_UNITS = 2

#: The node counts the use-case table compares.
TABLE_NODE_COUNTS = range(3, 7)

#: Dell: "NVMe SSD drives" = "24" for the F910 (same article, spec table).
F910_DRIVES = 24
#: One of the four sizes Dell lists (3.84, 7.68, 15.36 QLC, 30.72 QLC TB).
#: Which size this cluster bought is this twin's choice.
F910_DRIVE_TB = 15.36

#: Illustrative. No Dell page read for this build states the F600's bay count
#: or the drives this cluster holds; the parent twin's map is F600-based.
F600_DRIVES = 8
F600_DRIVE_TB = 7.68

#: Compatibility classes. Dell: "The F910 is node pool compatible with the
#: F900." The F600 is not named, so the two models here are different classes.
CLASS_OF = {"F600": "F600", "F910": "F900/F910", "F900": "F900/F910"}

F600_NODES = [f"f600-{i}" for i in range(1, 5)]
F910_NODES = [f"f910-{i}" for i in range(1, 4)]
BAYS = [f"bay-{i}" for i in range(1, F910_DRIVES + 1)]

POOL_F600 = "pool-f600"
POOL_F910 = "pool-f910"

#: The directory tree, in whole TB of file data. Illustrative.
TREE = {
    "/ifs/ai/training": 90,
    "/ifs/projects": 25,
    "/ifs/home": 20,
    "/ifs/archive": 15,
}
PATHS = list(TREE)
HOT_PATH = "/ifs/ai/training"
POLICY_NAME = "training-to-f910"

#: Regions of the opened F910 drawn in the lower half of the map.
F910_INSIDE = ["chassis", *BAYS, "cpu", "memory", "journal", "psu", "nic-front", "nic-back"]


# --- arithmetic --------------------------------------------------------------


def node_raw_tb(drives: int, drive_tb: float) -> float:
    """Raw capacity of one node: bays times drive size."""
    return round(drives * drive_tb, 2)


def usable_fraction(nodes: int) -> float:
    """Share of raw space left for file data at +2d:1n, as an upper bound.

    Dell states the default: "These disk pools are protected by default at
    +2d:1n", which survives two drives or one node. Two parity units per
    stripe and the loss of one node tolerated means a stripe may put at most
    two units on a node, so its width is at most 2N units, two of them
    parity: (2N - 2) / 2N = (N - 1) / N. The derivation is this twin's, not a
    figure from a Dell page, and it ignores metadata and reserve space.
    """
    return (nodes - 1) / nodes


def stripe_units(nodes: int) -> tuple[int, int] | None:
    """Data and parity units of one +2d:1n stripe on a pool of ``nodes``:
    the same derivation as ``usable_fraction``, two units on every node, two
    of them parity. ``None`` outside the range the derivation is drawn for.
    """
    if not MIN_NODES_PER_POOL <= nodes <= MAX_WIDENING_NODES:
        return None
    return 2 * nodes - STRIPE_PARITY_UNITS, STRIPE_PARITY_UNITS


def pool_usable_tb(nodes: int, drives: int, drive_tb: float) -> float:
    """Usable capacity of a provisioned pool of like nodes, upper bound."""
    raw = round(nodes * node_raw_tb(drives, drive_tb), 2)
    return round(raw * usable_fraction(nodes), 2)


def next_node_usable_tb(nodes: int, drives: int, drive_tb: float) -> float | None:
    """What one more node would add to a provisioned pool's usable space.
    ``None`` when either pool size falls outside ``stripe_units``."""
    if stripe_units(nodes) is None or stripe_units(nodes + 1) is None:
        return None
    return round(
        pool_usable_tb(nodes + 1, drives, drive_tb)
        - pool_usable_tb(nodes, drives, drive_tb),
        2,
    )


def heal_line_tb(raw_tb: float, nodes: int) -> float:
    """Usable space left after one node is lost, at the twin's +2d:1n bound.

    A pool of N like nodes with raw space R keeps R (N - 1) / N of it when a
    node is lost, and ``usable_fraction`` of N - 1 nodes is (N - 2) / (N - 1),
    so what is left for file data is R (N - 2) / N. The pool can re-protect
    the lost node's data on the survivors only while its file data is at or
    under that line. 0 when the pool has fewer than three nodes: it was never
    a pool.

    This is the twin's derivation, as ``usable_fraction`` is, and a best
    case: it ignores metadata, reserve space and the layout OneFS really
    chooses. For N = 3 the survivors are two nodes, under Dell's three-node
    minimum for a pool, and no page read says what OneFS lays out there (see
    ``app/heal.py``).
    """
    if nodes < MIN_NODES_PER_POOL:
        return 0.0
    return round(raw_tb * (nodes - 2) / nodes, 2)


def node_count_table() -> list[NodeCountRow]:
    """Raw, usable and raw per usable TB for an F910 pool of three to six."""
    rows = []
    for n in TABLE_NODE_COUNTS:
        raw = round(n * node_raw_tb(F910_DRIVES, F910_DRIVE_TB), 2)
        usable = pool_usable_tb(n, F910_DRIVES, F910_DRIVE_TB)
        rows.append(NodeCountRow(
            nodes=n, raw_tb=raw, usable_tb=usable,
            raw_per_usable=round(raw / usable, 2),
        ))
    return rows


def _pool(pool_id: str, model: str, node_ids: list[str], drives: int,
          drive_tb: float, used_tb: int, hold: bool = False) -> PoolState:
    # ``hold`` is the instant between admission and provisioning, which the
    # trace draws as its own step; below the minimum the pool never forms.
    provisioned = len(node_ids) >= MIN_NODES_PER_POOL and not hold
    raw = round(len(node_ids) * node_raw_tb(drives, drive_tb), 2)
    usable = pool_usable_tb(len(node_ids), drives, drive_tb) if provisioned else 0.0
    data, parity = (stripe_units(len(node_ids)) if provisioned else None) or (0, 0)
    return PoolState(
        id=pool_id,
        model=model,
        compatibility_class=CLASS_OF[model],
        node_ids=list(node_ids),
        provisioned=provisioned,
        drives_per_node=drives,
        drive_tb=drive_tb,
        raw_tb=raw,
        usable_tb=usable,
        used_tb=used_tb,
        used_percent=round(100 * used_tb / usable, 1) if provisioned else 0.0,
        stripe_data_units=data,
        stripe_parity_units=parity,
        next_node_usable_tb=(
            next_node_usable_tb(len(node_ids), drives, drive_tb)
            if provisioned else None
        ),
    )


def _placements(moved_tb: int) -> list[Placement]:
    """Where each directory's data sits once ``moved_tb`` of the hot
    directory has landed on the F910 pool."""
    out: list[Placement] = []
    for path, tb in TREE.items():
        if path == HOT_PATH:
            if tb - moved_tb > 0:
                out.append(Placement(path=path, pool_id=POOL_F600, tb=tb - moved_tb))
            if moved_tb > 0:
                out.append(Placement(path=path, pool_id=POOL_F910, tb=moved_tb))
        else:
            out.append(Placement(path=path, pool_id=POOL_F600, tb=tb))
    return out


def _state(
    *,
    step: int,
    phase: str,
    label: str,
    description: str,
    active_regions: list[str],
    elapsed_seconds: int,
    cycle_cost: int = 1,
    joined_f910: list[str],
    moved_tb: int = 0,
    policy: bool = False,
    moving: bool = False,
    hold: bool = False,
) -> ExpandState:
    """Derive every count and capacity of one step from who has joined and
    how much has moved."""
    placements = _placements(moved_tb)
    used = {POOL_F600: 0, POOL_F910: 0}
    for p in placements:
        used[p.pool_id] += p.tb
    pools = [_pool(POOL_F600, "F600", F600_NODES, F600_DRIVES, F600_DRIVE_TB, used[POOL_F600])]
    if joined_f910:
        pools.append(
            _pool(POOL_F910, "F910", joined_f910, F910_DRIVES, F910_DRIVE_TB,
                  used[POOL_F910], hold)
        )
    live = [p for p in pools if p.provisioned]
    unprovisioned = [n for p in pools if not p.provisioned for n in p.node_ids]
    usable = round(sum(p.usable_tb for p in live), 2)
    total = sum(used.values())
    return ExpandState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active_regions,
        elapsed_seconds=elapsed_seconds,
        cycle_cost=cycle_cost,
        cluster_nodes=sum(len(p.node_ids) for p in pools),
        provisioned_nodes=sum(len(p.node_ids) for p in live),
        unprovisioned_nodes=len(unprovisioned),
        unprovisioned=unprovisioned,
        pools=len(live),
        namespaces=1,
        paths_changed=0,
        raw_tb=round(sum(p.raw_tb for p in live), 2),
        usable_tb=usable,
        used_tb=total,
        used_f600_tb=used[POOL_F600],
        used_f910_tb=used[POOL_F910],
        used_percent=round(100 * total / usable, 1),
        moving=moving,
        node_pools=pools,
        paths=list(PATHS),
        placements=placements,
        moves=(
            [PolicyMove(
                policy=POLICY_NAME, path=HOT_PATH, source_pool=POOL_F600,
                target_pool=POOL_F910, selected_tb=TREE[HOT_PATH], moved_tb=moved_tb,
            )]
            if policy else []
        ),
    )


_CLUSTER_FACE = ["namespace", "clients"]
_F600_SIDE = [POOL_F600, *F600_NODES]
_F910_SIDE = [POOL_F910, *F910_NODES]


def _running(step: int = 0) -> ExpandState:
    return _state(
        step=step,
        phase="running",
        label="Four F600 nodes, one node pool, 81% full",
        description=L(
            novice=(
                "This is a storage cluster that is already in use. A cluster is a "
                "group of storage computers, called nodes, that work together as "
                "one shared drive. This one has four nodes of a model called the "
                "F600. Its software, OneFS, presents everything as a single file "
                "system: one tree of folders that starts at /ifs. Inside the "
                "cluster the four nodes form one node pool. A node pool is a group "
                "of nodes alike enough that OneFS can spread each file across "
                "them. The pool holds 150 terabytes of files and has room for "
                "about 184, so it is 81% full. Most of the data, 90 terabytes, is "
                "a training set for artificial intelligence work, and it is still "
                "growing. Something has to be added. The capacities here are "
                "illustrative."
            ),
            standard=(
                "A running PowerScale cluster: four F600 nodes, one OneFS file "
                "system rooted at /ifs, and one node pool. A node pool is the "
                "group of like nodes a file is striped and protected across. "
                "The pool's four nodes give 245.76 TB raw and about 184 TB "
                "usable at the default protection, and they hold 150 TB of file "
                "data, 81% of usable. Ninety of those terabytes are an AI "
                "training set under /ifs/ai/training. Capacities and the "
                "directory sizes are illustrative."
            ),
            expert=(
                "Four F600 nodes, one node pool, one namespace at /ifs. 245.76 "
                "TB raw, 184.32 TB usable at +2d:1n, 150 TB used (81.4%). 90 TB "
                "is /ifs/ai/training. Illustrative sizes."
            ),
        ),
        active_regions=[*_CLUSTER_FACE, *_F600_SIDE, "backend"],
        elapsed_seconds=0,
        joined_f910=[],
    )


def _rack(step: int, label: str, description: str) -> ExpandState:
    return _state(
        step=step,
        phase="rack",
        label=label,
        description=description,
        # The new nodes are metal in a rack, not cluster members: the trace
        # lights the opened F910 and the cluster that keeps serving.
        active_regions=[*_CLUSTER_FACE, *_F600_SIDE, "backend", *F910_INSIDE],
        elapsed_seconds=1800,
        cycle_cost=2,
        joined_f910=[],
    )


def simulate() -> list[ExpandState]:
    """Three F910 nodes join a four-node F600 cluster, form their own pool,
    and take one directory's data by policy. One namespace throughout."""
    three = F910_NODES
    return [
        _running(),
        _rack(
            1,
            "Three F910 nodes racked and cabled",
            L(
                novice=(
                    "Three new nodes are bolted into the rack. They are a newer, "
                    "denser model, the F910. Each one is two rack units tall, "
                    "which is about nine centimetres, and is built on the same "
                    "chassis as Dell's PowerEdge R760 server. Across its front are "
                    "24 slots, called bays, and each bay holds a solid-state drive "
                    "of a fast kind called NVMe. With drives of 15.36 terabytes in "
                    "every bay, one node holds about 369 terabytes before any "
                    "space is set aside for protection. Two cables per node go to "
                    "the private network the nodes use to talk to each other. The "
                    "cluster must be running OneFS version 9.8 or later before it "
                    "will accept this model. Nothing has joined yet, and the four "
                    "old nodes carry on serving files."
                ),
                standard=(
                    "Three F910 nodes go into the rack. Each is a 2U chassis based "
                    "on the PowerEdge R760 with 24 NVMe solid-state drives across "
                    "the front, two Intel Xeon 6442Y processors and 512 GB of "
                    "memory. With 15.36 TB drives, one of the four sizes Dell "
                    "lists, a node is 368.64 TB raw. Their two 100 GbE back-end "
                    "ports are cabled to the network the nodes share. The F910 "
                    "needs OneFS 9.8 or later. Nothing has joined yet; the F600 "
                    "pool keeps serving."
                ),
                expert=(
                    "Three F910s racked: 2U, R760-based, 24 NVMe, 2x Xeon 6442Y, "
                    "512 GB. 368.64 TB raw each at 15.36 TB. Back end cabled at "
                    "2x 100 GbE. Requires OneFS 9.8+. Not yet members."
                ),
            ),
        ),
        _state(
            step=2,
            phase="join",
            label="The three join the cluster, not the F600 pool",
            description=L(
                novice=(
                    "The three new nodes are added to the cluster. They are now "
                    "members: the cluster knows them and they run the same "
                    "software. But joining the cluster is not the same as "
                    "joining a pool. OneFS only puts nodes in the same pool when "
                    "they are alike in the ways that matter, such as the family "
                    "they belong to, the size of the chassis and the amount of "
                    "memory. It does this so that no node in a pool does far "
                    "more work than its neighbours. Dell says the F910 can share "
                    "a pool with one older model, the F900. It does not name the "
                    "F600. So the new nodes cannot be added to the pool that is "
                    "nearly full, and for this moment they belong to no pool at "
                    "all. A node in that state is called unprovisioned, and "
                    "nothing can be written to it."
                ),
                standard=(
                    "The three F910s are added to the cluster. Membership is not "
                    "pool membership. OneFS provisions like nodes into node "
                    "pools by their physical attributes, and to share a pool "
                    "nodes must have a set of core attributes in common, among "
                    "them family, chassis size, generation and memory. Dell "
                    "names the F900 as the platform the F910 is pool-compatible "
                    "with; the F600 is not named. So the new nodes do not widen "
                    "the F600 pool. For this step they are unprovisioned: in "
                    "the cluster, in no pool, and not writable."
                ),
                expert=(
                    "Three F910s admitted. Equivalence class differs from the "
                    "F600's (Dell names only the F900 as compatible), so they "
                    "do not extend the existing pool. Unprovisioned: members, "
                    "unpooled, not writable."
                ),
            ),
            active_regions=[*_CLUSTER_FACE, *_F600_SIDE, *F910_NODES, "backend"],
            elapsed_seconds=2100,
            joined_f910=three,
            hold=True,
        ),
        _state(
            step=3,
            phase="pool",
            label="Three like nodes form a second node pool",
            description=L(
                novice=(
                    "Three is the smallest number of nodes that can make a pool. "
                    "Because three F910 nodes of the same kind are now in the "
                    "cluster, OneFS groups them into a new pool of their own, "
                    "beside the old one. The cluster now has two pools and "
                    "seven nodes. Its usable space jumps from about 184 "
                    "terabytes to about 922, so the same 150 terabytes of files "
                    "now fill 16% of it and not 81%. Look at what did not "
                    "change. There is still one file system, and every folder "
                    "is where it was. No file has moved yet: all of the data is "
                    "still on the four old nodes. The cluster grew by a whole "
                    "pool, and the new pool starts empty."
                ),
                standard=(
                    "Three like nodes meet the minimum for a node pool, and "
                    "OneFS provisions them as one: a second pool beside the "
                    "first. The cluster is seven nodes in two pools. The F910 "
                    "pool adds 1,105.92 TB raw and about 737 TB usable, so "
                    "usable capacity goes from 184.32 TB to 921.6 TB and the "
                    "same 150 TB is now 16% of it. The namespace is still one "
                    "and no path has changed. No data has moved either: the new "
                    "pool is empty and every file is still on the F600 nodes."
                ),
                expert=(
                    "Minimum of three like nodes met: F910 pool provisioned. "
                    "Two pools, seven nodes. +1,105.92 TB raw, +737.28 TB "
                    "usable; 150 TB is now 16.3% of 921.6 TB. One namespace, "
                    "paths unchanged, new pool empty."
                ),
            ),
            active_regions=[*_CLUSTER_FACE, *_F600_SIDE, *_F910_SIDE, "backend"],
            elapsed_seconds=2160,
            joined_f910=three,
        ),
        _state(
            step=4,
            phase="policy",
            label="A file pool policy names the F910 pool for /ifs/ai/training",
            description=L(
                novice=(
                    "An empty pool does nothing until something tells files to "
                    "go there. That something is a file pool policy: a rule, "
                    "written by the administrator, that says which files belong "
                    "on which pool. The feature that provides it is called "
                    "SmartPools. The rule written here is short. Everything "
                    "under the folder /ifs/ai/training belongs on the F910 "
                    "pool. From this moment, a new file saved in that folder is "
                    "written straight to the new nodes. The 90 terabytes that "
                    "were already in the folder stay where they are for now. A "
                    "background job will move them, and the next step shows it. "
                    "The folder keeps its name and its place in the tree."
                ),
                standard=(
                    "A new pool is empty until a policy names it. The "
                    "administrator writes one SmartPools file pool policy: "
                    "anything under /ifs/ai/training goes to the F910 pool. A "
                    "path-based policy takes effect for new files at once, "
                    "with no job run: a file created in that directory is "
                    "written to the pool the policy names. The 90 TB already "
                    "there is selected for a move and has not moved yet. "
                    "Nothing in the tree is renamed."
                ),
                expert=(
                    "File pool policy: /ifs/ai/training to the F910 pool. "
                    "Path-based, so new writes land there immediately; 90 TB "
                    "of existing data selected, 0 moved. Paths unchanged."
                ),
            ),
            active_regions=["namespace", "smartpools", POOL_F910, POOL_F600],
            elapsed_seconds=2400,
            joined_f910=three,
            policy=True,
        ),
        _state(
            step=5,
            phase="move",
            label="The SmartPools job moves the data, with every file open",
            description=L(
                novice=(
                    "Now the background job runs. By default OneFS starts it "
                    "every night at ten o'clock. It reads the rule and moves "
                    "the training data from the old pool to the new one, using "
                    "several nodes at once to go faster. This is the longest "
                    "stage of the whole story, because 90 terabytes is a lot "
                    "to copy. At this point 40 terabytes have landed on the "
                    "F910 nodes and 50 are still waiting on the F600 nodes. "
                    "Add the two pools together and you still get exactly 150 "
                    "terabytes: nothing is lost and nothing is counted twice. "
                    "People and programs keep opening the same files in the "
                    "same folder the whole time. Nobody outside the cluster "
                    "can tell which pool a file is on."
                ),
                standard=(
                    "The SmartPools job runs, by default daily at 10 p.m., "
                    "and applies the policy. Dell's wording is that while a "
                    "job is in progress all data is available to users and "
                    "applications, and that the move involves no stubs. This "
                    "is the longest stage. Partway through, 40 TB of the "
                    "training set is on the F910 pool and 50 TB is still on "
                    "the F600 pool; the two pools sum to 150 TB, as they do "
                    "on every step. A file normally sits whole within one "
                    "pool, so the directory is split between pools during "
                    "the move, not its files. The durations are illustrative."
                ),
                expert=(
                    "SmartPools job applying the policy, online, no stubs. "
                    "40 of 90 TB landed; F600 110 TB + F910 40 TB = 150 TB. "
                    "Files are whole within a pool; the directory spans two "
                    "mid-move. Longest stage."
                ),
            ),
            active_regions=[
                *_CLUSTER_FACE, "smartpools", *_F600_SIDE, *_F910_SIDE, "backend",
            ],
            elapsed_seconds=9600,
            cycle_cost=6,
            joined_f910=three,
            moved_tb=40,
            policy=True,
            moving=True,
        ),
        _state(
            step=6,
            phase="tiered",
            label="One namespace over two pools",
            description=L(
                novice=(
                    "The move is finished. All 90 terabytes of training data "
                    "are on the three F910 nodes, which are 12% full and have "
                    "plenty of room for the data set to grow. The other 60 "
                    "terabytes, the project, home and archive folders, are "
                    "still on the four F600 nodes, which have dropped from 81% "
                    "full to 33%. Underneath, the cluster now has two tiers "
                    "of storage. On top, nothing looks different. There is "
                    "one file system. The four folders have the same names "
                    "they started with. No program had to be pointed at a new "
                    "address. The Dell PowerScale twin in this collection "
                    "says that growing is adding a node. This twin adds the "
                    "detail it leaves out: a different kind of node arrives "
                    "as a pool, at least three at a time."
                ),
                standard=(
                    "Settled. The F910 pool holds the 90 TB training set at "
                    "12% of its usable space; the F600 pool holds the other "
                    "60 TB and has fallen from 81% to 33%. Two pools sit "
                    "under one namespace: the same four directories, the same "
                    "paths, no client remounted. The DellPowerScale twin says "
                    "growing is adding a node. The qualification this twin "
                    "adds is that a different kind of node arrives as a pool, "
                    "three at a minimum, and data reaches it by policy."
                ),
                expert=(
                    "Policy satisfied: F910 pool 90 TB (12.2%), F600 pool 60 "
                    "TB (32.6%). One namespace, four unchanged paths, two "
                    "pools. A dissimilar node arrives as a pool of three or "
                    "more; placement is by policy."
                ),
            ),
            active_regions=[*_CLUSTER_FACE, *_F600_SIDE, *_F910_SIDE, "backend"],
            elapsed_seconds=16800,
            joined_f910=three,
            moved_tb=TREE[HOT_PATH],
            policy=True,
        ),
    ]


def simulate_single_node() -> list[ExpandState]:
    """The counterfactual: one F910 is bought. It joins the cluster, cannot
    join the F600 pool and cannot form a pool alone, so it adds nothing."""
    one = F910_NODES[:1]
    return [
        _running(),
        _rack(
            1,
            "One F910 node racked and cabled",
            L(
                novice=(
                    "This time only one new node is bought, to save money. It "
                    "is the same F910 as before: two rack units tall, 24 drive "
                    "bays across the front, about 369 terabytes of raw space "
                    "with the drives chosen here. It is bolted into the rack "
                    "and its two cables are plugged into the private network "
                    "the nodes share. On paper that one node holds twice as "
                    "much as the whole existing cluster. The four old nodes "
                    "carry on serving files at 81% full."
                ),
                standard=(
                    "The same expansion with one node bought and not three. A "
                    "single F910 goes into the rack: 2U, 24 NVMe drives, "
                    "368.64 TB raw with 15.36 TB drives, more raw capacity "
                    "than the whole F600 pool. Its back-end ports are cabled. "
                    "The F600 pool keeps serving at 81%."
                ),
                expert=(
                    "Counterfactual: one F910 racked, 368.64 TB raw, back end "
                    "cabled. F600 pool at 81.4%."
                ),
            ),
        ),
        _state(
            step=2,
            phase="join",
            label="The node joins the cluster, not the F600 pool",
            description=L(
                novice=(
                    "The node is added to the cluster and becomes a member. As "
                    "before, it cannot be placed in the F600 pool, because "
                    "OneFS only pools nodes that are alike and Dell names the "
                    "F900, not the F600, as the model an F910 can share a pool "
                    "with. So it needs a pool of its own kind. That is where "
                    "the trouble starts, because it is the only one of its "
                    "kind here."
                ),
                standard=(
                    "The F910 is admitted to the cluster. Its class is not the "
                    "F600's, so it does not extend the existing pool, exactly "
                    "as in the three-node case. It needs a pool of like "
                    "nodes, and it is the only one."
                ),
                expert=(
                    "One F910 admitted. Not F600-compatible, so no extension "
                    "of the existing pool; no like nodes present."
                ),
            ),
            active_regions=[*_CLUSTER_FACE, *_F600_SIDE, "f910-1", "backend"],
            elapsed_seconds=2100,
            joined_f910=one,
        ),
        _state(
            step=3,
            phase="stranded",
            label="One node cannot form a pool, so it stays unprovisioned",
            description=L(
                novice=(
                    "A pool needs at least three nodes of a kind, and there is "
                    "one. OneFS therefore leaves it unprovisioned: it is in "
                    "the cluster, powered on and healthy, but it belongs to no "
                    "pool and nothing can be written to it. The reason for the "
                    "rule is protection. OneFS keeps each file safe by "
                    "spreading its pieces over several nodes in a pool, so "
                    "that losing one node loses nothing. One node alone has "
                    "nobody to share with. The cluster's usable space is "
                    "still about 184 terabytes and it is still 81% full. A "
                    "policy cannot send the training data to a pool that does "
                    "not exist. The fix is two more F910 nodes, at which point "
                    "the story continues as in the main trace."
                ),
                standard=(
                    "Three like nodes are the minimum for a node pool and "
                    "there is one. Dell's description of that state: a node "
                    "remains unprovisioned until the minimum node pool "
                    "membership for like nodes is met, and unprovisioned nodes "
                    "are not writable. Usable capacity is unchanged at 184.32 "
                    "TB and the cluster is still 81% full. No file pool policy "
                    "can target a pool that does not exist. Two more F910s "
                    "would complete the pool."
                ),
                expert=(
                    "Below the three-node minimum: the F910 stays "
                    "unprovisioned and not writable. Usable 184.32 TB, used "
                    "81.4%, pools 1. No policy target. Needs two more like "
                    "nodes."
                ),
            ),
            active_regions=[*_CLUSTER_FACE, *_F600_SIDE, "f910-1", "backend"],
            elapsed_seconds=2160,
            cycle_cost=3,
            joined_f910=one,
        ),
    ]
