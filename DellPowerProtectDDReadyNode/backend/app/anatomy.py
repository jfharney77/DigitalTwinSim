"""Two boxes that cannot ask each other anything, and one that grows.

A square in a store is 2 TB on all three systems. Yellow is a block's first copy,
orange a copy of something the other box holds, dark is free.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CACHE_DRIVES, DATA_DRIVES, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _box(n: int, y: float) -> list[IdeaRegion]:
    first = n == 1
    which = "first" if first else "second"
    return [
        _r(f"box-{n}", "appliance", f"Ready Node {n}: 220 TB, and never more", (2, y, 54, 26), dict(
            novice=f"The {which} backup box. It is an ordinary server, as tall as two shelves of a rack, and it is delivered with every drive already in it.",
            standard=f"The {which} Ready Node: a PowerEdge R760 with Data Domain software, 2U, in the one size it is sold in.",
            expert=f"Ready Node {n}: R760, DDOS on ESXi 8, 220 TBu.")),
        _r(f"store-{n}", "chunk", "Its store, 2 TB to a square", (3.2, y + 3.6, 31, 21.2), dict(
            novice=f"What is on the drives of the {which} box. Yellow squares are blocks that no other box has. Orange ones are copies of something the other box holds "
                   "as well. Dark squares are free.",
            standard=f"The usable space of the {which} box, 110 squares of 2 TB. Yellow is held for the first time, orange is held by the other box too, dark is free.",
            expert=f"Node {n} active tier, 220 TBu. Orange: duplicated across nodes."), grid=[22, 5], parent=f"box-{n}"),
        _r(f"bays-{n}", "drive", "24 places for drives", (36.2, y + 3.6, 18.6, 9.6), dict(
            novice=f"The front of the {which} server, where drives slide in. Twenty hold backups, in blue, and four are there for speed, in green. No place is left over.",
            standard=f"The 24 front bays of the {which} box: {DATA_DRIVES} data drives in blue, {CACHE_DRIVES} cache drives in green, none empty.",
            expert=f"Node {n}: 20 × 15.36 TB data, 4 × 3.84 TB cache."), grid=[24, 1], parent=f"box-{n}"),
        _r(f"index-{n}", "index", "Its list of known blocks", (36.2, y + 15.2, 18.6, 9.6), dict(
            novice=f"The list the {which} box keeps of every block it holds. It looks here before it stores anything. It has no way to look into another box's list.",
            standard=f"The index of the {which} box. A block found here costs only a reference. It covers this box alone.",
            expert=f"Node {n} fingerprint index, local scope."), parent=f"box-{n}"),
    ]


REGIONS = [
    *_box(1, 2),
    *_box(2, 30),
    _r("jobs-a", "jobs", "Backup jobs, first half", (61, 2, 12, 26), dict(
        novice="Half of the company's computers, each sending its copy every night. They stay with the first box all through the story. They are drawn here and are not "
               "part of the machine.",
        standard="The half of the backup jobs that always writes to box 1. Drawn here, not a part.", expert="Client group A, pinned to node 1.")),
    _r("jobs-b", "jobs", "Backup jobs, second half", (61, 30, 12, 26), dict(
        novice="The other half of the company's computers. When the second box comes, somebody decides which of them go there. That decision settles how much is stored "
               "twice. Drawn here, not a part of the machine.",
        standard="The half that is moved to box 2 when it arrives. Which jobs these are decides how much is stored twice. Drawn here, not a part.",
        expert="Client group B, repointed to node 2.")),
    _r("grower", "appliance", "DD6410, 256 TB", (78, 2, 20, 54), dict(
        novice="A different backup machine from the same family. You can start with 12 terabytes and add shelves of drives until there are 256. It uses spinning hard drives, "
               "which are slower than the flash drives on the left.",
        standard="A DD6410 grown to its full 256 TB, 2 TB to a square like the others. One system from 12 TB up, on hard drives.",
        expert="DD6410 at max active tier, HDD, one dedupe domain."), grid=[8, 16]),
]

ANATOMY = IdeaAnatomy(
    id="dd-ready-node", name="Data Domain All-Flash Ready Node", tagline="A backup store on an ordinary 2U server, in one size",
    height=58, left_caption="The box that comes in one size", right_caption="One that grows",
    kind_labels={"appliance": "backup systems", "chunk": "stored blocks", "drive": "drive bays", "index": "lists of known blocks", "jobs": "backup jobs, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a box for backups. It saves room by keeping every block of data only once, however many backups contain it. It is sold in a single size, 220 "
               "terabytes, with every drive place already filled. When a company needs more, it has to buy a second box. The second one starts with an empty memory. "
               "Whatever both boxes are sent is stored in both. How much that is depends on which computers are sent to which box, so it is worth thinking about before "
               "the second one is switched on.",
        plain="A backup box that keeps each block of data once. It comes in one size, 220 terabytes. A second box does not know what the first one has, so blocks sent to "
              "both are stored twice. Sorting the backup jobs keeps that small.",
        standard="The Data Domain All-Flash Ready Node is a PowerEdge R760 with 24 flash drives and Data Domain software. It stores each block once and holds 220 TB. There is "
                 "no larger one, no empty bay and no expansion shelf. Growing means a second box with an index of its own, and blocks that both meet are stored twice. "
                 "How many depends on which jobs go where.",
        technical="R760 with 20 × 15.36 TB data and 4 × 3.84 TB cache SSDs, DDOS on ESXi 8, fixed at 220 TBu. Each node is its own dedupe domain, so a second node "
                  "duplicates every segment common to both client groups. Affinity by data type keeps the overlap down.",
        expert="Fixed 220 TBu, no shelves, per-node dedupe. Scale-out cost is the overlap between client groups."),
    stats=[Stat(label="Usable space", value="220 TB, one size"), Stat(label="Data drives", value="20 × 15.36 TB flash"), Stat(label="Cache drives", value="4 × 3.84 TB flash"),
           Stat(label="Expansion shelves", value="none"), Stat(label="Streams at once", value="400 mixed"), Stat(label="Power", value="1,260 W"),
           Stat(label="Height", value="2U")],
)
