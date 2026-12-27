"""Component catalog: what is chosen when F910 nodes are added to a cluster.

Categories map to map regions in ``anatomy.py`` via ``region_ids``, and
``tests/test_catalog.py`` checks that every id resolves. The order is the
order the decisions are made in: how many nodes (because of the pool
minimum), which pool they can join, which drives, which network speed, and
then the policy that puts data on them.

Options are ones a Dell page read for this build states. Where an entry goes
beyond that, the text says so.
"""

from __future__ import annotations

from .engine import BAYS, F910_NODES
from .leveling import L
from .models import CatalogCategory, CatalogOption


def _drive(option_id: str, name: str, tb: float, cell: str, node_tb: float) -> CatalogOption:
    return CatalogOption(
        id=option_id,
        name=name,
        summary=f"24 bays of {tb} TB {cell} NVMe: {node_tb} TB raw per node.",
        details=L(
            novice=(
                f"Every one of the 24 bays holds a {tb} terabyte drive, so one "
                f"node holds {node_tb} terabytes before any space is set aside "
                f"for protection. The drive is {cell} flash. TLC and QLC name "
                "how many bits each memory cell stores, three or four: QLC "
                "packs more data into a drive, and TLC is the kind used for "
                "the smaller sizes here. Dell's product page lists this size. "
                "The per-node figure is 24 multiplied by the drive size."
            ),
            standard=(
                f"{tb} TB {cell} NVMe SSDs in all 24 bays, {node_tb} TB raw per "
                "node (bays times drive size). Listed on Dell's F910 product "
                "page. Usable space depends on the pool's protection level "
                "and on inline data reduction, neither of which this figure "
                "includes."
            ),
            expert=(
                f"24 x {tb} TB {cell} NVMe, {node_tb} TB raw per node."
            ),
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="node-count",
        name="How many nodes",
        blurb=(
            "The first decision, because a pool has a minimum. Nodes that "
            "cannot join an existing pool have to arrive in a group large "
            "enough to form one."
        ),
        limits="3 nodes minimum to create a node pool; 3 to 252 nodes in a cluster",
        region_ids=["pool-f910", *F910_NODES],
        options=[
            CatalogOption(
                id="three-nodes",
                name="Three nodes: a new pool",
                summary="The smallest purchase that forms a pool of F910s.",
                details=L(
                    novice=(
                        "Three F910 nodes are the fewest that can become a "
                        "pool. Dell's rule is that at least three nodes are "
                        "needed to create a new node pool for this model. "
                        "The reason is protection: OneFS keeps a file safe by "
                        "spreading its pieces over several nodes, and it "
                        "needs enough nodes in the group to survive losing "
                        "one. This is what the main trace buys."
                    ),
                    standard=(
                        "Dell: a minimum of 3 nodes is required to create a "
                        "new node pool for the F210, F710 and F910. Three "
                        "F910s added to a cluster with no compatible pool "
                        "are provisioned as a pool of their own. The main "
                        "trace does this."
                    ),
                    expert=(
                        "Minimum to create a node pool. Provisioned as a new "
                        "pool where no compatible pool exists."
                    ),
                ),
            ),
            CatalogOption(
                id="one-node",
                name="One node: unprovisioned",
                summary="A single F910 in a cluster with no compatible pool adds no capacity.",
                details=L(
                    novice=(
                        "One F910 added to a cluster of F600 nodes joins the "
                        "cluster but cannot join the F600 pool and cannot "
                        "make a pool alone. It stays unprovisioned: switched "
                        "on, but in no pool, and nothing can be written to "
                        "it. Its space is not counted until two more nodes "
                        "like it arrive. The one-node scenario on the main "
                        "page plays this out."
                    ),
                    standard=(
                        "Below the minimum. Dell's SmartPools paper: nodes "
                        "are not provisioned, not associated with each other "
                        "and not writable, until at least three nodes are "
                        "assigned, and a node remains unprovisioned until "
                        "the minimum membership for like nodes is met. The "
                        "one-node scenario shows the result: capacity "
                        "unchanged."
                    ),
                    expert=(
                        "Below the pool minimum: unprovisioned, not "
                        "writable, capacity uncounted."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="pool-membership",
        name="Which pool the nodes join",
        blurb=(
            "Not a setting. OneFS provisions like nodes into pools by their "
            "physical attributes; what you choose is which cluster the nodes "
            "go into."
        ),
        limits="The F910 is node pool compatible with the F900",
        region_ids=["pool-f910", "pool-f600"],
        options=[
            CatalogOption(
                id="own-pool",
                name="A new F910 pool",
                summary="In a cluster with no F900 pool, the F910s form their own.",
                details=L(
                    novice=(
                        "If the cluster has no pool the F910 is compatible "
                        "with, the new nodes become a pool by themselves. "
                        "The cluster then has two pools under one file "
                        "system, and a rule decides which files live on "
                        "which. This is the case the twin shows, with F600 "
                        "nodes in the old pool. Dell does not list the F600 "
                        "as compatible with the F910. It does say outright "
                        "that the F600 and the F710 cannot share a pool."
                    ),
                    standard=(
                        "With no compatible pool present, the nodes are "
                        "provisioned as a new one. Dell states the F710 "
                        "case directly: clusters that have F600s are not "
                        "node pool compatible with the F710, requiring a "
                        "separate pool with a minimum of 3 nodes. For the "
                        "F910 it names only the F900 as compatible, and "
                        "this twin reads that as excluding the F600."
                    ),
                    expert=(
                        "No compatible pool: a new pool. Dell names only the "
                        "F900 for the F910; the F600 exclusion is this "
                        "twin's reading."
                    ),
                ),
            ),
            CatalogOption(
                id="f900-pool",
                name="An existing F900 pool",
                summary="In a cluster that has F900 nodes, the F910 is pool-compatible with them.",
                details=L(
                    novice=(
                        "The F900 is the older model the F910 follows. Dell "
                        "says the two are node pool compatible, which means "
                        "F910 nodes can sit in the same pool as F900 nodes. "
                        "The twin does not play this case, and the Dell page "
                        "read for it gives no conditions, such as matching "
                        "drive sizes, so none are stated here."
                    ),
                    standard=(
                        "Dell: the F910 is node pool compatible with the "
                        "F900. The trace does not model this case. The "
                        "article read for this build attaches no conditions "
                        "to the pairing; none are claimed here."
                    ),
                    expert=(
                        "F910 is pool-compatible with F900. Not modelled; "
                        "conditions not stated in the source read."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives",
        blurb=(
            "All 24 bays take NVMe solid-state drives. The size chosen sets "
            "the node's raw capacity."
        ),
        limits="24 NVMe SSD bays per node",
        region_ids=list(BAYS),
        options=[
            _drive("nvme-3-84", "3.84 TB TLC", 3.84, "TLC", 92.16),
            _drive("nvme-7-68", "7.68 TB TLC", 7.68, "TLC", 184.32),
            _drive("nvme-15-36", "15.36 TB QLC", 15.36, "QLC", 368.64),
            _drive("nvme-30-72", "30.72 TB QLC", 30.72, "QLC", 737.28),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb=(
            "Two cards: one faces the clients and has a choice of speed, one "
            "faces the other nodes."
        ),
        limits="Front end 2 x 100 GbE or 25 GbE; back end 2 x 100 GbE",
        region_ids=["nic-front", "nic-back", "backend"],
        options=[
            CatalogOption(
                id="front-100",
                name="Front end at 100 GbE",
                summary="Two 100 GbE client-facing ports.",
                details=L(
                    novice=(
                        "The card that clients connect to, at the faster of "
                        "its two speeds: two ports at 100 gigabits per "
                        "second. Dell names the part as a ConnectX-6 Dx. "
                        "This is the choice for work that reads a great deal "
                        "of data quickly, such as training a model."
                    ),
                    standard=(
                        "ConnectX-6 Dx dual-port 100 GbE. The option for "
                        "throughput-bound clients such as GPU servers "
                        "reading a training set."
                    ),
                    expert="ConnectX-6 Dx, 2 x 100 GbE.",
                ),
            ),
            CatalogOption(
                id="front-25",
                name="Front end at 25 GbE",
                summary="Two 25 GbE client-facing ports.",
                details=L(
                    novice=(
                        "The same client-facing card at the lower speed: two "
                        "ports at 25 gigabits per second. Dell names the "
                        "part as a ConnectX-6 Lx. It suits a data centre "
                        "whose switches run at that speed."
                    ),
                    standard=(
                        "ConnectX-6 Lx dual-port 25 GbE, for a front-end "
                        "network built at that speed."
                    ),
                    expert="ConnectX-6 Lx, 2 x 25 GbE.",
                ),
            ),
            CatalogOption(
                id="back-100",
                name="Back end at 100 GbE",
                summary="Two 100 GbE ports to the other nodes.",
                details=L(
                    novice=(
                        "The card that connects a node to the rest of the "
                        "cluster: two ports at 100 gigabits per second. "
                        "Everything the nodes send each other goes through "
                        "it, including data that a rule is moving from one "
                        "pool to another."
                    ),
                    standard=(
                        "Infrastructure networking, two 100 GbE ports. "
                        "Stripes, parity and inter-pool moves all cross the "
                        "back end."
                    ),
                    expert="2 x 100 GbE infrastructure ports.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="placement",
        name="Data placement",
        blurb=(
            "A second pool holds nothing until a file pool policy names it. "
            "The policy is where the tiering decision is made."
        ),
        limits="SmartPools file pool policies; the SmartPools job runs daily at 10 p.m. by default",
        region_ids=["smartpools", "namespace"],
        options=[
            CatalogOption(
                id="path-policy",
                name="Path-based file pool policy",
                summary="Everything under a directory belongs on a named pool.",
                details=L(
                    novice=(
                        "A rule that picks files by the folder they are in. "
                        "The trace uses one: everything under "
                        "/ifs/ai/training belongs on the F910 pool. A new "
                        "file saved in that folder is written straight to "
                        "the right pool. Files already there are moved by a "
                        "background job, and they stay usable while it "
                        "works. The folder is not renamed."
                    ),
                    standard=(
                        "Dell: when a file is created in a directory with an "
                        "associated path-based file pool policy, it is "
                        "automatically written to the node pool specified "
                        "in that policy, and that does not require a "
                        "SmartPools job to run. Existing data moves when "
                        "the job next runs. The trace's policy is this "
                        "kind."
                    ),
                    expert=(
                        "Path-based: new writes go straight to the named "
                        "pool; existing data moves at the next job run."
                    ),
                ),
            ),
            CatalogOption(
                id="age-policy",
                name="Age-based file pool policy",
                summary="Files move to another pool once they reach a given age.",
                details=L(
                    novice=(
                        "A rule that picks files by how old they are. Dell's "
                        "own example sends data to one kind of node when it "
                        "is written and moves it to another kind when it is "
                        "more than 30 days old. With an F910 pool beside an "
                        "older pool, a rule like this could keep fresh data "
                        "on one and older data on the other. The trace does "
                        "not use it."
                    ),
                    standard=(
                        "Dell's example: data written to a path goes to one "
                        "node pool, then moves to another when the data is "
                        "older than 30 days. Such files move when the next "
                        "scheduled SmartPools job runs. Not used in the "
                        "trace."
                    ),
                    expert=(
                        "Age criteria: files move at the next scheduled job "
                        "run. Not modelled."
                    ),
                ),
            ),
            CatalogOption(
                id="smartpools-job",
                name="The SmartPools job",
                summary="The background job that applies file pool policies to existing data.",
                details=L(
                    novice=(
                        "The background job that does the moving. It runs on "
                        "a schedule, every day at ten in the evening unless "
                        "the administrator changes it, and it can also be "
                        "started by hand. It uses several nodes at once to "
                        "finish sooner. Dell states that all data stays "
                        "available to people and programs while it runs. In "
                        "the trace it is the longest stage."
                    ),
                    standard=(
                        "Dell: the SmartPools job runs on a schedule and "
                        "applies changes that have occurred through file "
                        "pool policy configurations; the schedule defaults "
                        "to daily at 10 p.m.; data movement is parallelized "
                        "across nodes; while a job is in progress all data "
                        "is available. A newer FilePolicy job can take over "
                        "the daily run."
                    ),
                    expert=(
                        "Applies file pool policies to existing data. "
                        "Default daily 22:00, low impact, online."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protection",
        name="Protection",
        blurb=(
            "Each pool protects its own files. The level sets how much of a "
            "pool's raw space is left for data."
        ),
        limits="Default +2d:1n",
        region_ids=["pool-f600", "pool-f910"],
        options=[
            CatalogOption(
                id="default-2d-1n",
                name="+2d:1n, the default",
                summary="Survives two drive failures or one node failure.",
                details=L(
                    novice=(
                        "The protection OneFS applies unless told otherwise. "
                        "It keeps files safe through the loss of two drives "
                        "or of one whole node. Protection costs space, "
                        "because extra data has to be stored. The twin "
                        "works out usable space with a simple rule of its "
                        "own: with this protection a pool of N nodes can "
                        "use at most N minus one parts in N of its raw "
                        "space, so three quarters for four nodes and two "
                        "thirds for three. That is an upper limit worked "
                        "out for this twin. It is not a figure from a Dell "
                        "page."
                    ),
                    standard=(
                        "Dell: disk pools are protected by default at "
                        "+2d:1n. The twin's usable figures use an upper "
                        "bound of (N - 1) / N of raw for an N-node pool, "
                        "derived in the README from two parity units per "
                        "stripe and one node's loss tolerated. It ignores "
                        "metadata, reserve space and data reduction, and it "
                        "is not a Dell figure."
                    ),
                    expert=(
                        "Default +2d:1n. Usable modelled as raw x (N - 1) / "
                        "N, an upper bound derived in the README."
                    ),
                ),
            ),
        ],
    ),
]
