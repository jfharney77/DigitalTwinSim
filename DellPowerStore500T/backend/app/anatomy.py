"""Two arrays drawn one above the other: their fronts, and what stands behind each.

The slots line up, so the four at the right end of the upper front stand straight
above the last four of the lower one.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_BATTERY = dict(novice="A small battery inside the node. It can't run the array through a power cut. It lasts just long enough to save the newest writes.",
                standard="The battery of this node. It feeds the node while the newest writes are saved, and nothing longer.", expert="BBU, for cache vaulting only.")
_MODULE = dict(novice="A module about the size of a stick of chewing gum. It keeps what is on it without power. The newest writes are saved here when the power fails.",
               standard="An internal 240 GB module that the node also starts from. On a power failure the newest writes are saved to it.", expert="M.2 boot device, 240 GB, vault target.")
_SUM = dict(novice="Not a part. The bar shows what the data drives at this front hold if each is of the biggest size, before some of it is given up for protection.",
            standard="Drawn here, not a part: the data drives at this front times 15.36 TB, before protection. A full bar is 25 drives.", expert="Raw TB at 15.36 TB a drive.")

REGIONS = [
    _r("big-front", "drives", "1200T, slots 0 to 20: data", (1, 1, 58, 11), dict(
        novice="The front of the larger model. These 21 slots take drives with data. Yellow is a drive, dark is an empty slot.",
        standard="Slots 0 to 20 of the PowerStore 1200T, for data drives. Yellow is filled, dark is empty.", expert="Data slots 0 to 20."), grid=[21, 1]),
    _r("big-reserved", "reserved", "Slots 21 to 24", (60.5, 1, 12, 11), dict(
        novice="Four slots that never take data. The 1200T has special drives for the newest writes in two of them, in blue. The other two stay empty, and a larger model would use them.",
        standard="Reserved for write-cache drives. The 1200T has two of them, in slots 23 and 24, and keeps the other two free.", expert="NVRAM slots: two fitted on the 1200T, four on the 5200T and up."), grid=[4, 1]),
    _r("big-sum", "sum", "Its data drives hold", (79, 1, 20, 11), _SUM, gauge="right"),
    _r("bigger-nodes", "node", "Nodes of a larger model", (1, 16, 25, 8), dict(
        novice="The computers of a larger PowerStore. They can take the place of the 1200T's own, and the drives stay in their slots.",
        standard="The nodes of a 3200T, which can replace those of the 1200T with the drives in place.", expert="Data-in-place upgrade to 3200T.")),
    _r("big-nodes", "node", "The 1200T's two nodes", (31, 16, 41.5, 8), dict(
        novice="Two computers behind the drives. They do the array's work, and each can take over from the other.",
        standard="Two nodes that serve the drives together. Every new write goes through them to the reserved drives.", expert="Dual nodes, writes to DRAM and NVRAM.")),
    _r("big-host", "server", "Servers", (79, 16, 20, 8), dict(
        novice="The computers whose data are kept here. After each write they wait for the word \"done\". They aren't a part of the array.",
        standard="Drawn here, not a part: the servers that write to the 1200T.", expert="Hosts.")),
    _r("small-front", "drives", "500T, slots 0 to 24: data", (1, 29, 71.5, 11), dict(
        novice="The front of the smallest model. All 25 slots take drives with data. Yellow is a drive, dark is an empty slot.",
        standard="Slots 0 to 24 of the PowerStore 500T, all for data drives. Yellow is filled, dark is empty.", expert="Data slots 0 to 24."), grid=[25, 1]),
    _r("small-sum", "sum", "Its data drives hold", (79, 29, 20, 11), {**_SUM, "standard": "Drawn here, not a part: the 500T's data drives times 15.36 TB, before protection. A full bar is 25 drives."}, gauge="right"),
    _r("memory-b", "memory", "Memory of node B", (1, 44, 33.75, 7), dict(
        novice="The working memory of the second computer. Every new write is copied here before the server is told that it is saved.",
        standard="Memory of the second node. It holds a copy of every new write.", expert="Node B DRAM, mirrored write cache.")),
    _r("memory-a", "memory", "Memory of node A", (38.75, 44, 33.75, 7), dict(
        novice="The working memory of the first computer. A new write lands here first. Memory is fast, and it is empty after a power cut unless something keeps it alive.",
        standard="Memory of the first node, where a new write lands. It needs power to remember.", expert="Node A DRAM write cache.")),
    _r("small-host", "server", "Servers", (79, 44, 20, 7), dict(
        novice="The computers whose data are kept on the 500T. They aren't a part of the array.",
        standard="Drawn here, not a part: the servers that write to the 500T.", expert="Hosts on the 500T.")),
    _r("battery-b", "pack", "Battery B", (1, 55, 14.5, 6), _BATTERY),
    _r("module-b", "module", "Module B", (20.25, 55, 14.5, 6), _MODULE),
    _r("battery-a", "pack", "Battery A", (38.75, 55, 14.5, 6), _BATTERY),
    _r("module-a", "module", "Module A", (58, 55, 14.5, 6), _MODULE),
    _r("shelves", "drives", "Three extra shelves", (79, 55, 20, 6), dict(
        novice="Up to three more boxes, each with 24 drives. They give the 500T more room. They don't make it faster at thinking.",
        standard="Up to three shelves of 24 drives, 97 in all with the front. They add room and no processors.", expert="Up to 3 × ENS24, 97 drives in all.")),
]

ANATOMY = IdeaAnatomy(
    id="powerstore-500t", name="PowerStore 500T", tagline="The smallest PowerStore, with data in all 25 of its front slots",
    height=62, left_caption="Top: a 1200T, to compare. Bottom: the 500T", right_caption="Servers and sums",
    kind_labels={"drives": "drive slots for data", "reserved": "slots for the newest writes", "sum": "a sum, not a part", "node": "nodes, the array's computers", "server": "servers",
                 "memory": "memory of a node", "pack": "batteries", "module": "internal modules"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A storage array is a box of drives that many servers share. When a server saves something, the array answers \"done\" before the data are in their final place, so until "
               "then they must be safe from a power cut. Larger PowerStore models have special drives for that, and those take four of the 25 slots at the front. The "
               "500T keeps the newest writes in the memory of both its computers, with a battery for each. So all its slots hold data. In return it is the one model for which "
               "Dell lists no change to a bigger one with the drives in place.",
        plain="The smallest PowerStore uses all 25 front slots for data. Larger ones give four slots to special drives for the newest writes. The 500T keeps those in memory, with a "
              "battery. The catch is that it can't be turned into a larger model.",
        standard="PowerStore models from 1000 to 9200 reserve slots 21 to 24 for write-cache drives. The 500T has none. A new write lies in the memory of both nodes before it is "
                 "acknowledged, and if the power fails, a battery keeps each node up while it saves them to an internal module. That leaves 25 data slots against 21. Dell's paper lists "
                 "no upgrade with the drives in place for the 500.",
        technical="500T: mirrored DRAM write cache, vaulted to a 240 GB M.2 device on battery power. 25 data slots against 21, 97 drives against 93 with three ENS24. No data-in-place path is listed.",
        expert="No NVRAM slots on the 500T: DRAM plus BBU vaulting. +4 data slots, no DIP path."),
    stats=[Stat(label="Front slots for data", value="25 of 25"), Stat(label="A 1200T, to compare", value="21 of 25"), Stat(label="Most drives", value="97, with three shelves"),
           Stat(label="Drive sizes", value="1.92 to 15.36 TB"), Stat(label="Full front", value="384 TB before protection"), Stat(label="Processors", value="one in each of two nodes")],
)
