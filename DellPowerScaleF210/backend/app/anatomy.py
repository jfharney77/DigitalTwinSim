"""Eight places for boxes, two by two, with the network between them and the set-aside put together at the side.

Yellow is room set aside for a failure, blue is room for files.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, NODE_TB, PLACES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_BOX = dict(
    novice="One flat computer with four fast drives. Each small square is one terabyte. Yellow squares are set aside for spares, blue ones are for files. The spares are drawn together here. On the real "
           "drives they are scattered.",
    standard="One F210, a box one rack unit high with four NVMe drives, 60 TB here. One square is 1 TB: yellow is set aside, blue is for files. The band is a drawing; the real pieces are spread out.",
    expert="F210 node, 60 TB raw. Yellow: protection share. Blue: data. Layout is illustrative.")
_ASIDE = dict(
    novice="Not a part you can touch. All the yellow from all the boxes, put together in one place. It is just as big as one box.",
    standard="Drawn here, not a part: the set-aside of all boxes put together, in portions of one box's worth.",
    expert="Total protection, in node equivalents.")

REGIONS = [
    _r("share", "tally", "Share set aside", (1, 1, 9.2, 39), dict(
        novice="A count, not a part. How much of what was bought is set aside. It falls with every new box.",
        standard="A count, not a part: the set-aside as a share of the raw room bought.", expert="Protection overhead, percent of raw."), gauge="up"),
    _r("room", "tally", "Room for files", (12.2, 1, 9.2, 39), dict(
        novice="A count, not a part. How much room is left for the company's files. The tank would be full at 480 terabytes, the size of the whole rack.",
        standard="A count, not a part: room left for files, against the 480 TB of a full rack.", expert="Usable TB against 480 raw."), gauge="up"),
    _r("stands", "rule", "What it can stand", (1, 43, 20.4, 12), dict(
        novice="The promise the owner has chosen: how many boxes may die at the same moment without a file being lost.",
        standard="The protection level. The first stands one box or two drives failing, the second stands two whole boxes.", expert="+2d:1n or +2n.")),
    *[_r(f"box-{i + 1}", "node", f"Box {i + 1}", (24 + 35 * (i % 2), 1 + 13.9 * (i // 2), 19, 12.3), _BOX, grid=[15, NODE_TB // 15]) for i in range(PLACES)],
    _r("files", "people", "Files", (46.5, 1, 9, 10), dict(
        novice="The company's files, on their way in or out.", standard="Files being written or read by the people who use the store.", expert="Client I/O.")),
    _r("network", "wire", "Network", (46.5, 16, 9, 39), dict(
        novice="The fast network that joins the boxes. Every file goes through it, because its pieces live in different boxes.",
        standard="The network between the boxes. Every write sends pieces across it to all of them.", expert="Back-end network.")),
    _r("aside-1", "aside", "One box's worth", (82.5, 1, 16.5, 17), _ASIDE, grid=[10, 6]),
    _r("aside-2", "aside", "A second one", (82.5, 21, 16.5, 17), dict(
        novice="A second portion of the same size. It is needed only if two boxes may die at once.",
        standard="A second box's worth, set aside only at the level that stands two failures.", expert="Second node equivalent, +2n only."), grid=[10, 6]),
    _r("bought", "tally", "Boxes bought", (82.5, 43, 16.5, 12), dict(
        novice="How many of the eight places in the rack are filled.", standard="Places filled, of the eight in the story.", expert="Node count.")),
]

ANATOMY = IdeaAnatomy(
    id="powerscale-f210", name="PowerScale F210", tagline="The smallest of Dell's fast boxes for file storage, bought three or more at a time",
    height=56, left_caption="What the owner sees", right_caption="All the yellow, put together",
    kind_labels={"tally": "counts, not parts", "rule": "the level chosen", "node": "boxes, one square for 1 TB", "people": "files in and out", "wire": "network between the boxes",
                 "aside": "the set-aside, added up"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="The F210 is a flat computer with four fast drives that stores files. It is never bought alone. At least three work together and look like one big folder. So that nothing is lost when one of "
               "them dies, room is set aside for spare pieces, as much as one whole box holds. With three boxes that is a third of everything paid for. The surprise comes with the fourth box: the "
               "set-aside doesn't grow, so all of the new box is yours. It is like sharing a taxi. Alone you pay the whole fare.",
        plain="A small storage box that works in groups of three or more. The group always sets one box's worth of room aside in case a box dies. With three boxes that is a third, with eight an eighth.",
        standard="The PowerScale F210 is a file-storage box one rack unit high, with four fast drives. Three are the smallest cluster. At the usual level the cluster stands one box failing, and the room for "
                 "that is one box's worth, whether there are three boxes or nine. So it takes 33% of three, 25% of four and 12.5% of eight. The smallest customers pay the most for each usable terabyte.",
        technical="At +2d:1n a stripe carries two protection units and widens by two units a node up to 16+2. Overhead is therefore one node's worth from 3 to 9 nodes: 33, 25, 20, 17, 14, 12.5 and 11%. "
                  "+2n starts at five nodes with 40%.",
        expert="F210 at +2d:1n: overhead 1/N for N = 3 to 9, flat at 11% beyond. +2n: 2/N from N = 5. Rough guide; small files cost more."),
    stats=[Stat(label="Smallest cluster", value="3 boxes"), Stat(label="Largest cluster", value="252 boxes"), Stat(label="Height", value="1U"), Stat(label="Drives", value="4 NVMe"),
           Stat(label="Room in each box", value="7.7 to 61 TB raw"), Stat(label="Power", value="286 W at most, at 25 °C")],
)
