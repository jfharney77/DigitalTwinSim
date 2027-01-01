"""The tour: from the box full of drawers to the open one, and to what the layout saves."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-of-each-colour"

_NODES = ["node-1", "node-2", "node-3", "node-4"]
_GROUPS = ["group-1", "group-2", "group-3", "group-4"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a box with eighty disks, to find out how somebody can pull four of them out and nobody notices.",
            standard="Seven stops around the A3100: drawers, groups, one dead disk, and what an open drawer costs.", expert="A3100: sled layout against disk pools."),
    beats=[
        beat("drawers", "A box full of drawers", "Eighty disks, twenty drawers", _NODES, dict(
            novice="This is the box from above. Four small computers share it, and each has twenty disks. The disks lie in drawers, four in a row. Every narrow column is one drawer. The first of each node is yellow, so that you can see one.",
            standard="Four nodes, 80 disks, twenty drawers. A column is a drawer with four disks, one behind the other. The first drawer of each node is marked in yellow.",
            expert="4 nodes × 5 sleds × 4 drives. Columns are sleds."), ms=22_000),
        beat("groups", "A file stays in its row", "Four groups, and a file stays in one", _GROUPS, dict(
            novice="Now look along the rows. A row is a group of twenty disks through all four computers, and the yellow one is group A. Every file is cut up and spread along one row. A row can do without two of its disks.",
            standard="A row is a group of 20 disks across the four nodes. Each file lives in one group. A group stays readable with two disks missing, or with all of its disks in one node missing.",
            expert="Rows are pools: 20 drives, +2d:1n."), whole=True, ms=22_000),
        beat("one-dead", "One disk dies", "One disk dies", ["node-2", "group-2"], dict(
            novice="A disk in the second computer dies, in row B. The store writes its content again somewhere else, and in the morning a technician comes to change it. It lies in the third drawer, with three healthy disks around it.",
            standard="A disk of group B fails in the third drawer of node 2. Its content is written again elsewhere. To change it, the technician has to pull the drawer, and three healthy disks with it.",
            expert="Pool B drive in sled 3, node 2. Replacement means pulling the sled."), whole=True, ms=24_000,
             question=question(L, dict(novice="A group can do without two disks. The technician pulls out a drawer with four. What happens to the files?",
                                       standard="A group withstands the loss of two disks. The drawer that is pulled out holds four. What happens?", expert="+2d per pool, 4 drives pulled. Outcome?"),
                               [(dict(novice="Some files are lost, because four is more than two", standard="Files are lost: four is more than two", expert="Data loss: 4 > 2"), False),
                                (dict(novice="Nothing, everybody goes on working", standard="Nothing, all files can be read", expert="No impact"), True),
                                (dict(novice="The store stops until the drawer is back in", standard="The store pauses until the drawer is back", expert="Stall until reinserted"), False)],
                               dict(novice="The four disks come from four different rows. Each row misses one, and each can do without two.",
                                    standard="No two disks of a drawer belong to the same group, so each group misses one.", expert="One drive per pool per sled: each pool at −1."))),
        beat(SIGNATURE_STEP_ID, "One of each", "The drawer is pulled out", ["open-drawer", "node-2", *_GROUPS], dict(
            novice="The drawer is in the technician's hands, on the right. Four disks, and each lies level with its own row: A, B, C, D. In the second computer there is one dark column. Now count along any row. "
                   "Each has lost one square and no more. So four disks are away, and to the files it is four small losses in four separate places. Everybody goes on working.",
            standard="Four disks are out, one from each group. Read along the rows: every group misses one of its 20 disks and could bear another. The drawer cuts across the groups, so what is large for the technician "
                     "is small for the data.",
            expert="Sled orthogonal to pools: 4 drives out, max −1 per pool, 1 drive of margin everywhere."), whole=True, ms=36_000),
        beat("a-second-one", "What the reserve is for", "And now another disk dies", ["node-4", "group-1", "meter"], dict(
            novice="Suppose another disk dies while the drawer is open. Row A now misses two, and that is still allowed. The files can be read, and nobody has to run.",
            standard="A second failure in another node takes group A to two missing, which is the limit. Everything can still be read.",
            expert="Concurrent failure: pool A at −2, still up."), whole=True, ms=20_000),
        beat("careless", "Four of a kind", "The same bad luck in a careless box", ["open-drawer", "group-1", "files"], dict(
            novice="This box doesn't exist. It has four disks of row A in one drawer. The same drawer, the same second accident, and the same number of disks away. Now all of them are missing from one row, and its files can't be opened.",
            standard="An imaginary box with four of one group in a drawer. As many disks are away as before, but five of them are from group A, in two nodes. Its files can't be read until the drawer is back.",
            expert="Counterfactual: pool-aligned sled. A at −5 over two nodes, unavailable."), whole=True, ms=24_000),
        beat("one-at-a-time", "The price: one at a time", "One drawer at a time", ["node-4", "open-drawer", "group-1"], dict(
            novice="The drawer is shut again. A second dead disk is waiting in the fourth computer, and the technician has to let it wait. Two open drawers would take two disks from every row. The box forgives one open drawer at a time.",
            standard="The second disk waits its turn. Two drawers open in different nodes would take every group to its limit at once. Try that under the map on the first page.",
            expert="Two sleds in different nodes puts all pools at −2. Serialize the work."), whole=True, ms=24_000),
    ],
)
