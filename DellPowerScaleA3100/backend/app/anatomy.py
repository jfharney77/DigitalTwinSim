"""The A3100 from above: a column is a drawer, a row is a group, and the rows run through all four nodes."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DRAWERS, FACTS, GROUPS, NODES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_NODE = dict(
    novice="One of four small computers in the box, with its twenty disks. Each column is a drawer with four disks, seen from above. Blue is a disk that works, dark is one that is out, orange is dead.",
    standard="One of four nodes with 20 disks in five drawers. A column is a drawer, a row is a group. Blue works, dark is out with its drawer, orange has failed.",
    expert="Node: 5 sleds (columns) × 4 drives. Rows are disk pools.")
_CPU = dict(
    novice="The computer of this node, at the back of the box. It works together with its neighbor: each keeps a copy of what the other has just been given to store.",
    standard="The node's computer: one processor with 8 cores and one or two SSDs. Nodes 1 and 2 are a pair, and so are 3 and 4. The two of a pair keep a copy of each other's newest writes.",
    expert="8-core Xeon, 1 to 2 cache SSDs, journal mirrored to the pair partner.")
_GROUP = dict(
    novice="A group of twenty disks, drawn as a row through all four nodes. A file lives in one group with all of its pieces. A group can do without any two of its disks.",
    standard="One of four groups of 20 disks, five in each node. Every file stays inside one group. A group withstands two missing disks, or everything it has in one node.",
    expert="Disk pool, 20 drives, 5 per node, +2d:1n.")

TOP, HIGH = 11.0, 34.3
_ROW = (HIGH - 0.9 - 2.6 - 2.8) / GROUPS
_X = [19 + 15.5 * n for n in range(NODES)]

REGIONS = [
    *[_r(f"computer-{n + 1}", "compute", f"Computer {n + 1}", (_X[n] + 1.5 * (n % 2), 2, 12, 6), _CPU) for n in range(NODES)],
    *[_r(f"group-{g + 1}", "volume", f"Group {'ABCD'[g]}", (2, TOP + 2.9 + _ROW * g + 0.25, 14, _ROW - 0.5), _GROUP, gauge="right") for g in range(GROUPS)],
    *[_r(f"node-{n + 1}", "drive", f"Node {n + 1}", (_X[n], TOP, 13.5, HIGH), _NODE, grid=[DRAWERS, GROUPS]) for n in range(NODES)],
    _r("open-drawer", "drawer", "The open drawer", (83, TOP, 15, HIGH), dict(
        novice="What the technician has in their hands: a drawer with four disks, one behind the other. Each lies level with the row it belongs to. Yellow is healthy, orange is dead.",
        standard="The drawer that is pulled out, drawn a second time beside the box. Its four disks stand level with their groups. Yellow is healthy, orange is the dead one.",
        expert="The pulled sled, drives aligned with their pools."), grid=[1, GROUPS]),
    _r("meter", "ledger", "The worst group misses", (2, 48.5, 46, 8), dict(
        novice="Not a part of the box. It shows how many disks the row that is worst off is missing. Two are allowed, wherever they are.",
        standard="Drawn here, not a part. The largest number of disks that any one group is missing. Two are always allowed. More are allowed only if all of them are in one node. A dead disk counts until it is changed, even if its content has been written again by then.",
        expert="Max drives missing per pool. Limit: 2, or 1 node."), gauge="right"),
    _r("files", "files", "The files", (52, 48.5, 46, 8), dict(
        novice="What the people in the company notice: whether they can open their files.",
        standard="Whether the files in all four groups can be read at this moment.",
        expert="Pool availability.")),
]

ANATOMY = IdeaAnatomy(
    id="a3100", name="PowerScale A3100", tagline="Eighty large disks in one box, for files that are kept for years",
    height=58.5, left_caption="The box from above. A column is a drawer, a row is a group", right_caption="The drawers come out at the bottom",
    kind_labels={"compute": "the nodes' computers", "volume": "groups of disks", "drive": "disks of a node", "drawer": "the drawer in your hands", "ledger": "a count, not a part", "files": "what people notice"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This box stores files for a whole company on eighty big disks. So many disks only fit if they lie in drawers, four to a drawer. When one disk dies, somebody has to pull the drawer, and three healthy "
               "disks go off with it. That sounds dangerous, because the store can only do without two. The trick is in how the disks are sorted. They form four groups, every file lives in one group, "
               "and each drawer holds one disk of each. So an open drawer takes one disk from every group, and one is easy to bear.",
        plain="Eighty disks lie in drawers of four. To change one, you pull all four out. Each of the four belongs to another group, and a group can do without two. So the files stay readable while the drawer is open.",
        standard="The PowerScale A3100 holds four nodes and 80 disks in four rack units. The disks lie in drawers of four, and a dead one is reached by pulling out its drawer. No two disks of a drawer belong to the "
                 "same group, so an open drawer costs each group one disk, and each can bear two. The price is patience: one drawer at a time.",
        technical="4U, 4 nodes, 20 drives per node in 5 sleds. Each drive of a sled is in a different disk pool, so a pulled sled degrades every pool by one drive under +2d:1n and leaves one drive of margin.",
        expert="80 LFF in 4U. One drive per pool per sled: sled out = −1 everywhere, not −4 somewhere."),
    stats=[Stat(label="Height", value="4U, for four nodes"), Stat(label="Disks", value="80, up to 24 TB each"), Stat(label="Holds", value="up to 1.9 PB before protection"), Stat(label="Drawers", value="5 to a node, 4 disks in each"),
           Stat(label="Groups", value="4, with 20 disks each"), Stat(label="A group withstands", value="2 disks, or 1 node"), Stat(label="Smallest cluster", value="4 nodes, one box")],
)
