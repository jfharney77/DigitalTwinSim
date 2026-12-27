"""The narrated tour of the PowerScale F910 twin, as pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats that
move a camera over the map, pin the expansion trace at the steps that carry
the story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``).

The storyboard follows the twin's one idea, that a cluster grows one node pool
at a time and only compatible nodes join a pool: the cluster and its one full
pool, the F910 opened, the three nodes joining the cluster without joining the
pool, the second pool forming, the policy that names it, the online move, and
two pools under one namespace. The signature beat is
``joins-the-cluster-not-the-pool``, pinned to the trace step in which three
like nodes form a second node pool. The beat before it asks the reader where
the new capacity will go. Every claim a script makes is one the engine, the
anatomy or ``tests/test_engine.py`` already makes.

Layers (region id -> layer) ride with the tour, so the anatomy model has no
layer field:

    0  the cluster as its users and its administrator see it
    1  the nodes and the network between them
    2  inside one F910
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .engine import BAYS, F600_NODES, F910_NODES
from .leveling import L
from .models import ClusterAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "joins-the-cluster-not-the-pool"

_FACE = 0
_NODES = 1
_INSIDE = 2

_INTERNALS = ["chassis", *BAYS, "cpu", "memory", "journal", "psu", "nic-front", "nic-back"]


def layer_map(anatomy: ClusterAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    by_kind = {
        "namespace": _FACE,
        "client": _FACE,
        "pool": _FACE,
        "policy": _FACE,
        "node": _NODES,
        "network": _NODES,
    }
    return {r.id: by_kind.get(r.kind, _INSIDE) for r in anatomy.regions}


#: This twin ships no photographs: none are licensed.
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {}


def _photos() -> list[TourPhoto]:
    return []


def build_tour(anatomy: ClusterAnatomy) -> Tour:
    """The F910 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-namespace-one-pool",
            title="A cluster with one pool",
            script=L(
                novice=(
                    "This is a Dell PowerScale storage cluster: a group of "
                    "storage computers, called nodes, that behave as one big "
                    "shared drive. The long bar is that shared drive. It is "
                    "called the namespace, and it is one tree of folders that "
                    "starts at a folder named /ifs. The computers that use the "
                    "storage are at the very top. Below the bar are two "
                    "groups of nodes, but only the left group is switched on "
                    "so far: four nodes of an older model, the F600. The "
                    "three on the right are a newer model, the F910, and they "
                    "have not arrived yet. The lower half of the picture is "
                    "one F910 with its cover off. We will go there shortly."
                ),
                standard=(
                    "A Dell PowerScale cluster running OneFS. The bar across "
                    "the top is its one namespace, the file system rooted at "
                    "/ifs, with the clients above it. Underneath are two node "
                    "pools, and at the start only the left one exists: four "
                    "F600 nodes. The three F910 nodes on the right have not "
                    "arrived. The lower half of the map is one F910 opened, "
                    "which the tour visits before the nodes join."
                ),
                expert=(
                    "One namespace at /ifs over a single pool of four F600s. "
                    "Three F910s pending; one is opened below."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["namespace", "clients", "pool-f600"],
            layer_reveal=_FACE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-old-pool-is-nearly-full",
            title="Four F600 nodes, 81% full",
            script=L(
                novice=(
                    "Here is the pool the cluster has lived on. A node pool "
                    "is a group of nodes that are alike. OneFS, the software "
                    "on every node, cuts each file into pieces and spreads "
                    "the pieces across the nodes of one pool, with extra "
                    "protective data so a file survives a node failing. This "
                    "pool has room for about 184 terabytes of files and "
                    "holds 150, so it is 81% full. Ninety of those terabytes "
                    "are a training set for artificial intelligence work, "
                    "and that is the part that keeps growing. These amounts "
                    "are illustrative."
                ),
                standard=(
                    "The original node pool: four F600 nodes, about 184 TB "
                    "usable at the default protection, 150 TB of file data, "
                    "81% full. A node pool is the group of like nodes a file "
                    "is striped and protected across. Ninety of the 150 TB "
                    "is an AI training set under /ifs/ai/training, and it is "
                    "still growing. Capacities are illustrative."
                ),
                expert=(
                    "F600 pool: 184.32 TB usable, 150 TB used, 81.4%. 90 TB "
                    "is /ifs/ai/training. Illustrative."
                ),
            ),
            camera=frame("namespace", "pool-f600", *F600_NODES, "backend"),
            region_ids=["pool-f600", *F600_NODES],
            layer_reveal=_NODES,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="inside-the-f910",
            title="Two rack units, 24 NVMe bays",
            script=L(
                novice=(
                    "Now the new node, opened up. An F910 is two rack units "
                    "tall, a little under nine centimetres. Dell built it on "
                    "the chassis of an ordinary server, the PowerEdge R760, "
                    "which has a twin of its own in this collection. Across "
                    "the front are 24 bays, and each bay holds a fast "
                    "solid-state drive of a kind called NVMe. Behind them "
                    "are two processors with 24 cores each, 512 gigabytes of "
                    "memory, a small battery-backed memory module called the "
                    "journal that keeps recent changes safe through a power "
                    "cut, two power supplies, and two network cards. With "
                    "15.36 terabyte drives in every bay, an illustrative "
                    "choice, one of these holds about 369 terabytes."
                ),
                standard=(
                    "One F910 opened. It is a 2U chassis based on the "
                    "PowerEdge R760, with 24 NVMe SSD bays across the front. "
                    "Behind them: two Intel Xeon 6442Y processors, 512 GB of "
                    "DDR5, a 32 GB persistent-memory journal with dual "
                    "battery backup, two 1,400 W power supplies, a front-end "
                    "card at 100 or 25 GbE and a back-end card at 100 GbE. "
                    "Dell rates the platform at 360 TB per rack unit against "
                    "245 TB for the F600. The trace fills the bays with "
                    "15.36 TB drives, 368.64 TB raw per node; that size is "
                    "illustrative."
                ),
                expert=(
                    "F910: 2U on the R760 chassis, 24 NVMe bays, 2x Xeon "
                    "6442Y, 512 GB, 32 GB SDPM journal, 2x 100 GbE back end. "
                    "360 TB per RU. Trace: 368.64 TB raw per node."
                ),
            ),
            camera=frame(*_INTERNALS),
            region_ids=list(_INTERNALS),
            layer_reveal=_INSIDE,
            trace_cursor=1,
            duration_ms=36_000,
        ),
        TourStep(
            id="in-the-cluster-in-no-pool",
            title="Members of the cluster, in no pool",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Three new F910 nodes have just been added to a "
                        "cluster whose only pool is made of F600 nodes and is "
                        "81% full. What do you think happens to the space on "
                        "the new nodes?"
                    ),
                    standard=(
                        "Three F910 nodes have joined a cluster whose only "
                        "node pool is four F600s at 81%. Where does their "
                        "capacity go?"
                    ),
                    expert=(
                        "Three F910s admitted to an F600-only cluster: where "
                        "is the capacity provisioned?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It is added to the old pool, and the files "
                            "spread out evenly over all seven nodes"
                        ),
                        standard=(
                            "Into the F600 pool, which widens to seven nodes "
                            "and rebalances"
                        ),
                        expert="The F600 pool widens to seven",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The three new nodes become a second pool of "
                            "their own, beside the old one, in the same file "
                            "system"
                        ),
                        standard=(
                            "Into a second node pool of their own, under the "
                            "same namespace"
                        ),
                        expert="A second pool, same namespace",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The new nodes become a separate file system "
                            "with its own folders, and files have to be "
                            "copied over to it"
                        ),
                        standard=(
                            "Into a second file system that data must be "
                            "migrated to"
                        ),
                        expert="A second file system",
                    )),
                ],
                explanation=L(
                    novice=(
                        "The three new nodes become a second pool. OneFS only "
                        "puts nodes in the same pool when they are alike, and "
                        "Dell says an F910 can share a pool with the F900 "
                        "model. It does not say so for the F600, so the old "
                        "pool cannot take them. But three nodes of one kind "
                        "are enough to form a pool, so they form one. It is "
                        "not a second file system: the cluster still has one "
                        "tree of folders, and no folder moves or is renamed."
                    ),
                    standard=(
                        "A second node pool. Dell names the F900 as the "
                        "platform the F910 is pool-compatible with, not the "
                        "F600, and three like nodes are the minimum to "
                        "create a pool, so the three form their own. The "
                        "namespace stays one and no path changes."
                    ),
                    expert=(
                        "Own pool: F910 is compatible with F900 pools only, "
                        "and three like nodes meet the minimum. Namespace "
                        "unchanged."
                    ),
                ),
            ),
            script=L(
                novice=(
                    "Back up to the cluster. The three F910 nodes have been "
                    "added, so they are members: the cluster knows them, and "
                    "they are on the private network the nodes share. But "
                    "being in the cluster is not the same as being in a "
                    "pool. OneFS only pools nodes that are alike in the ways "
                    "that matter, such as the family they come from, the "
                    "size of the chassis and how much memory they have. For "
                    "this one moment the new nodes belong to no pool. A node "
                    "in that state is called unprovisioned, and nothing can "
                    "be written to it yet."
                ),
                standard=(
                    "The three F910s are now cluster members, on the "
                    "back-end network with the F600s. Membership is not pool "
                    "membership. To share a pool, nodes must have core "
                    "attributes in common: family, chassis size, generation, "
                    "memory. Dell names the F900 as the F910's compatible "
                    "platform and does not name the F600. For this step the "
                    "new nodes are unprovisioned: in the cluster, in no "
                    "pool, not writable."
                ),
                expert=(
                    "Three F910s admitted, unprovisioned. Not in the F600's "
                    "equivalence class, so the existing pool does not widen."
                ),
            ),
            camera=frame("namespace", *F600_NODES, *F910_NODES, "backend"),
            region_ids=[*F910_NODES, "backend"],
            layer_reveal=_INSIDE,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A second pool beside the first",
            script=L(
                novice=(
                    "This is the idea the whole twin is about. A cluster "
                    "grows one pool at a time, and only nodes that are "
                    "compatible can share a pool. Three is the smallest "
                    "number of nodes that can make a pool, and three F910 "
                    "nodes are here, so OneFS forms a second pool beside the "
                    "first. Usable space jumps from about 184 terabytes to "
                    "about 922, and the same files now fill 16% of it. Now "
                    "look at what stayed still. The bar across the top is "
                    "still one bar: one file system, the same folders. And "
                    "no file has moved. The new pool is empty, and the old "
                    "one is exactly as full as it was. If only one F910 had "
                    "arrived, it would have stayed unprovisioned and added "
                    "nothing."
                ),
                standard=(
                    "The idea this twin exists for: a cluster grows one node "
                    "pool at a time, and only compatible nodes join a pool. "
                    "Three like nodes meet Dell's minimum, so OneFS "
                    "provisions the F910s as a second pool. Usable capacity "
                    "goes from 184.32 TB to 921.6 TB and the 150 TB of data "
                    "is now 16% of it. The namespace is still one and every "
                    "path is unchanged. No data moved: the new pool is "
                    "empty and the F600 pool is exactly as full as before. "
                    "One F910 alone would have stayed unprovisioned, which "
                    "the one-node scenario shows."
                ),
                expert=(
                    "Three like nodes: second pool provisioned. 184.32 to "
                    "921.6 TB usable, 150 TB now 16.3%. One namespace, "
                    "paths unchanged, new pool empty. A lone F910 stays "
                    "unprovisioned."
                ),
            ),
            camera=frame(
                "namespace", "pool-f600", "pool-f910", *F600_NODES, *F910_NODES,
                pad=1.5,
            ),
            region_ids=["namespace", "pool-f600", "pool-f910", *F600_NODES, *F910_NODES],
            layer_reveal=_INSIDE,
            trace_cursor=3,
            duration_ms=40_000,
        ),
        TourStep(
            id="a-policy-names-the-pool",
            title="A rule decides what lives where",
            script=L(
                novice=(
                    "An empty pool is no use until files are told to go "
                    "there. The block between the two pools is a file pool "
                    "policy, part of a OneFS feature called SmartPools. It "
                    "is a rule the administrator writes. This one says that "
                    "everything in the folder /ifs/ai/training belongs on "
                    "the F910 pool. From now on, a new file saved in that "
                    "folder is written straight to the new nodes. The 90 "
                    "terabytes already in the folder wait for a background "
                    "job. The folder keeps its name and its place."
                ),
                standard=(
                    "The block between the pools is a SmartPools file pool "
                    "policy. The administrator writes one: /ifs/ai/training "
                    "goes to the F910 pool. Because the policy is "
                    "path-based, a new file created there is written to the "
                    "named pool with no job run. The 90 TB already in the "
                    "directory is selected and has not moved. Nothing is "
                    "renamed."
                ),
                expert=(
                    "Path-based file pool policy: /ifs/ai/training to the "
                    "F910 pool. New writes land there now; 90 TB selected, "
                    "none moved."
                ),
            ),
            camera=frame("namespace", "smartpools", "pool-f600", "pool-f910", pad=1.5),
            region_ids=["namespace", "smartpools", "pool-f910", "pool-f600"],
            layer_reveal=_INSIDE,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="moved-with-every-file-open",
            title="The move, with every file open",
            script=L(
                novice=(
                    "Now the background job runs. By default it starts every "
                    "night at ten. It reads the rule and moves the training "
                    "data across the private network from the old nodes to "
                    "the new ones. This is the longest stage of the story. "
                    "Partway through, 40 terabytes have landed on the F910 "
                    "pool and 50 are still on the F600 pool. Add the two "
                    "pools and the total is still 150 terabytes, as it is "
                    "at every step. The clients at the top keep opening the "
                    "same files in the same folder throughout. They cannot "
                    "tell which pool a file is on."
                ),
                standard=(
                    "The SmartPools job applies the policy, by default daily "
                    "at 10 p.m. Dell's wording: while a job is in progress, "
                    "all data is available to users and applications, and "
                    "there are no stubs. The data crosses the back-end "
                    "network. Partway through, 40 TB is on the F910 pool "
                    "and 110 TB on the F600 pool, 150 TB in all, as on "
                    "every step. Clients keep using the same paths. This is "
                    "the longest stage; its duration is illustrative."
                ),
                expert=(
                    "SmartPools job, online, no stubs. 40 of 90 TB landed; "
                    "110 + 40 = 150 TB. Clients unaffected. Longest stage."
                ),
            ),
            camera=frame(
                "clients", "namespace", "smartpools", *F600_NODES, *F910_NODES,
                "backend", pad=1.5,
            ),
            region_ids=[
                "clients", "namespace", "smartpools", "pool-f600", "pool-f910",
                *F600_NODES, *F910_NODES, "backend",
            ],
            layer_reveal=_INSIDE,
            trace_cursor=5,
            duration_ms=34_000,
        ),
        TourStep(
            id="two-pools-one-namespace",
            title="Two pools, one namespace",
            script=L(
                novice=(
                    "The whole picture again. The move is done. The training "
                    "data, 90 terabytes, is on the three F910 nodes, which "
                    "are 12% full and have room for it to grow. The other "
                    "60 terabytes are on the four F600 nodes, which have "
                    "dropped from 81% full to 33%. There are two pools "
                    "underneath and one file system on top, with the same "
                    "four folders it started with. The PowerScale twin in "
                    "this collection says that growing a cluster is adding a "
                    "node. This twin adds the small print: a different kind "
                    "of node comes as a pool, at least three at a time, and "
                    "a rule decides which files live there."
                ),
                standard=(
                    "Reassembled. The F910 pool holds the 90 TB training set "
                    "at 12% of its usable space; the F600 pool holds 60 TB "
                    "and has fallen from 81% to 33%. Two pools, one "
                    "namespace, four unchanged paths. The DellPowerScale "
                    "twin says growing is adding a node; the qualification "
                    "here is that a dissimilar node arrives as a pool of at "
                    "least three, and a policy decides what data it holds. "
                    "The PowerEdge R760 twin shows the chassis this node "
                    "borrows."
                ),
                expert=(
                    "F910 pool 90 TB (12.2%), F600 pool 60 TB (32.6%). Two "
                    "pools, one namespace, paths unchanged."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_FACE,
            trace_cursor=6,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="powerscale-f910-tour",
        title="A denser node joins a running cluster",
        intro=L(
            novice=(
                "A guided walk through a storage cluster as a newer, denser "
                "kind of node is added to it, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through a cluster gaining a second node "
                "pool. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated second-pool expansion. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ClusterAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
