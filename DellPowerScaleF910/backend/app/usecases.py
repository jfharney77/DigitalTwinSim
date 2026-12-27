"""Use cases: two ways F910 nodes are added to a cluster, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` (checked in ``tests/test_catalog.py``). Both are invented
situations, and say so: the hardware facts in them are Dell's, the customers,
the quantities and the outcomes are illustrative. The first is the trace this
twin plays. The second is the purchase that goes wrong, which the one-node
scenario plays.
"""

from __future__ import annotations

from .engine import node_count_table
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="ai-tier-beside-the-old-pool",
        title="A flash tier for training data, added to a cluster that is nearly full",
        summary=(
            "Three F910 nodes join a four-node F600 cluster as a second pool, "
            "and one policy moves the training set onto them."
        ),
        narrative=[
            L(
                novice=(
                    "This is an invented research group, used to show the "
                    "idea. It has a PowerScale cluster of four F600 nodes "
                    "that holds everything the group owns: home folders, "
                    "project files, an archive, and a set of training data "
                    "for artificial intelligence work. The training data is "
                    "the part that grows, and the cluster is 81% full. The "
                    "group wants more room for it and wants the servers that "
                    "train models to read it faster."
                ),
                standard=(
                    "An invented research group runs a four-node F600 "
                    "cluster that holds home directories, project data, an "
                    "archive and an AI training set. The training set is "
                    "what grows, and the pool is at 81%. The group wants "
                    "room for it and a denser, faster tier under it. This "
                    "is the trace the twin plays, and its quantities are "
                    "illustrative."
                ),
                expert=(
                    "Illustrative: a four-node F600 cluster at 81%, with a "
                    "growing AI training set that needs its own tier."
                ),
            ),
            L(
                novice=(
                    "The group buys three F910 nodes. Three, because the new "
                    "model cannot be added to the old nodes' pool and a pool "
                    "needs at least three nodes. The three become a second "
                    "pool. Then the administrator writes one rule: the "
                    "training folder belongs on the new pool. A background "
                    "job moves the 90 terabytes that are already there, "
                    "while the people using the data carry on working. "
                    "Nothing they use changes its name or its address."
                ),
                standard=(
                    "Three F910s are bought, because the F910 does not "
                    "extend an F600 pool and three is the minimum to create "
                    "one. They are provisioned as a second pool. One "
                    "path-based file pool policy names that pool for "
                    "/ifs/ai/training; new files land there at once and the "
                    "SmartPools job moves the existing 90 TB online. No "
                    "path changes and no client remounts."
                ),
                expert=(
                    "Three F910s form a second pool; a path-based policy "
                    "sends /ifs/ai/training there; the SmartPools job moves "
                    "90 TB online."
                ),
            ),
            L(
                novice=(
                    "Afterwards the old nodes are a third full and hold the "
                    "everyday data, and the new nodes hold the training set "
                    "with a great deal of room to spare. The group did not "
                    "have to copy anything to a new system or tell anyone "
                    "to look somewhere else. The AI factory twins in this "
                    "collection show the other end of this: the GPU servers "
                    "that read data like this."
                ),
                standard=(
                    "Afterwards the F600 pool is at 33% with the general "
                    "data and the F910 pool is at 12% with the training "
                    "set. Nothing was migrated to a second system. The "
                    "consumers of a tier like this are the GPU servers in "
                    "the AI factory twins, DellPowerEdgeXE9680 and "
                    "DellPowerEdgeXE9712."
                ),
                expert=(
                    "Result: F600 pool 33%, F910 pool 12%, one namespace. "
                    "No migration."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="node-count", option_id="three-nodes", qty=1,
                rationale="Three is the minimum to create a pool, and the F910 cannot join the F600 pool.",
            ),
            UseCaseItem(
                category_id="pool-membership", option_id="own-pool", qty=1,
                rationale="The cluster has no F900 pool, so the F910s form their own.",
            ),
            UseCaseItem(
                category_id="drives", option_id="nvme-15-36", qty=72,
                rationale="24 bays in each of three nodes; the size is the one the trace uses.",
            ),
            UseCaseItem(
                category_id="networking", option_id="front-100", qty=3,
                rationale="Training clients are throughput-bound.",
            ),
            UseCaseItem(
                category_id="networking", option_id="back-100", qty=3,
                rationale="The only back-end option, and the path the policy move takes.",
            ),
            UseCaseItem(
                category_id="placement", option_id="path-policy", qty=1,
                rationale="One directory, one pool: /ifs/ai/training to the F910 pool.",
            ),
            UseCaseItem(
                category_id="placement", option_id="smartpools-job", qty=1,
                rationale="Moves the 90 TB that was already in the directory.",
            ),
            UseCaseItem(
                category_id="protection", option_id="default-2d-1n", qty=1,
                rationale="The default, on both pools.",
            ),
        ],
        outcomes=[
            Stat(label="Node pools", value="2, under one namespace"),
            Stat(label="Usable capacity", value="184.32 TB to 921.6 TB (illustrative)"),
            Stat(label="F600 pool", value="81% full to 33%"),
            Stat(label="Paths changed", value="0"),
        ],
        node_table=node_count_table(),
        node_table_note=L(
            novice=(
                "Protection takes the space of one whole node in this pool, "
                "however big the pool is, up to nine nodes. With three nodes "
                "that is a third of everything bought; with six it is a "
                "sixth. So the smallest pool is the most expensive way to own "
                "each terabyte you can use, and a fourth node adds as much "
                "usable space as it holds, about 369 terabytes. That is only "
                "true while each new node makes the stripe (one row of file "
                "pieces and protection pieces) two pieces wider, which stops "
                "at nine nodes. The figures are an upper bound, before "
                "metadata and reserve space, worked out by this twin and not "
                "taken from a Dell table. OneFS may also suggest stronger "
                "protection for nodes this dense, which would leave less."
            ),
            standard=(
                "Upper bound, before metadata and reserve. At +2d:1n the "
                "parity comes to one node's raw space, so three nodes pay "
                "1.5 TB raw per usable TB and four pay 1.33: the fourth node "
                "adds its entire raw size, 368.64 TB. That holds only while "
                "the stripe can widen by two units per node, which this twin "
                "takes to stop at 16+2, nine nodes. The twin derives these "
                "figures; no Dell protection table was read, and OneFS may "
                "suggest a higher protection level for nodes this dense."
            ),
            expert=(
                "Upper bound, before metadata and reserve. +2d:1n: parity is "
                "one node's worth, so N+1 adds a full node's raw while 2N-2+2 "
                "can widen (taken to end at 16+2). Derived, not read from "
                "Dell; suggested protection may differ."
            ),
        ),
    ),
    UseCase(
        id="one-node-bought",
        title="One node bought to save money, and nothing gained",
        summary=(
            "A single F910 added to an F600 cluster joins the cluster, forms "
            "no pool and adds no capacity."
        ),
        narrative=[
            L(
                novice=(
                    "The same invented group, with a smaller budget. One "
                    "F910 node holds more than the whole existing cluster, "
                    "so buying one looks like enough. With the cluster's "
                    "original model it would have been: another F600 would "
                    "simply have joined the F600 pool and made it bigger. "
                    "That is the picture the PowerScale twin in this "
                    "collection draws."
                ),
                standard=(
                    "The same invented group with a smaller budget. One "
                    "F910 has more raw capacity than the whole F600 pool, "
                    "so one looks sufficient. Had it been another F600, it "
                    "would have joined the existing pool, which is the case "
                    "the DellPowerScale twin draws."
                ),
                expert=(
                    "Illustrative: one F910 bought for an F600 cluster on "
                    "the assumption it extends the pool."
                ),
            ),
            L(
                novice=(
                    "It does not work that way for a different model. The "
                    "one F910 joins the cluster, but it cannot go into the "
                    "F600 pool, and one node cannot make a pool. It stays "
                    "unprovisioned: powered on, counted as a member, and "
                    "impossible to write to. The cluster is exactly as full "
                    "as before. The lesson is to count in pools. A new kind "
                    "of node has to be bought at least three at a time."
                ),
                standard=(
                    "The F910 is admitted and stays unprovisioned: it "
                    "cannot extend the F600 pool, and Dell's minimum to "
                    "create a pool is three. Usable capacity and fullness "
                    "are unchanged, and no policy can target a pool that "
                    "does not exist. The one-node scenario on the main page "
                    "plays this. The fix is two more F910s."
                ),
                expert=(
                    "Admitted, unprovisioned, not writable. Capacity "
                    "unchanged. Needs two more like nodes."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="node-count", option_id="one-node", qty=1,
                rationale="Below the three-node minimum for a pool.",
            ),
            UseCaseItem(
                category_id="drives", option_id="nvme-15-36", qty=24,
                rationale="368.64 TB of raw capacity that the cluster cannot use yet.",
            ),
            UseCaseItem(
                category_id="networking", option_id="back-100", qty=1,
                rationale="Cabled and working; the node is a cluster member.",
            ),
        ],
        outcomes=[
            Stat(label="Node pools", value="1, as before"),
            Stat(label="Unprovisioned nodes", value="1"),
            Stat(label="Usable capacity", value="184.32 TB, unchanged (illustrative)"),
            Stat(label="F600 pool", value="still 81% full"),
        ],
    ),
]
