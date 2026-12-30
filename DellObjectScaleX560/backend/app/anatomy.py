"""Four buildings that may hold the nodes, what the disks are spent on, and one node opened up."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_BUILDING = dict(
    novice="One of the places where the boxes can stand. Each small square is 12 TB of disk. Blue is data, green is protection against broken disks, yellow is what this building keeps for the others. "
           "Dark squares are floor with no disks on it.",
    standard="A site, with room for all 24 nodes. Each square is 12 TB of disk: blue for data, green for protection inside the building, yellow for the copies or the mix kept for other buildings. "
             "Dark squares are empty floor.",
    expert="A site (VDC). Squares of 12 TB: local data, local EC parity, remote copy or XOR.")

REGIONS = [
    _r("building-a", "site", "Building A", (2, 2, 28, 25), _BUILDING, grid=[16, 12]),
    _r("building-b", "site", "Building B", (37, 2, 28, 25), _BUILDING, grid=[16, 12]),
    _r("building-c", "site", "Building C", (2, 32, 28, 25), _BUILDING, grid=[16, 12]),
    _r("building-d", "site", "Building D", (37, 32, 28, 25), _BUILDING, grid=[16, 12]),
    _r("your-data", "data", "Your data", (70, 2, 28, 7.6), dict(
        novice="A sum drawn for this page, not a part. It is how much of the company's data fits, in all buildings together. This is the bar to watch. After a fire it shows only what can be read straight away.",
        standard="Drawn here, not a part: the data that fits, all buildings together, as a share of the raw disk.",
        expert="Usable capacity across sites, against raw."), gauge="right"),
    _r("inside", "erasure", "Protection inside each building", (70, 11.2, 28, 7.6), dict(
        novice="A sum, not a part. This much disk is spent so that broken disks do no harm.",
        standard="A sum, not a part: the four extra pieces for every twelve, against broken disks and nodes.",
        expert="Local EC parity, 4 of 16."), gauge="right"),
    _r("between", "replication", "Protection between buildings", (70, 20.4, 28, 7.6), dict(
        novice="A sum, not a part. This much disk is spent so that a whole building can burn. With two buildings these are full copies. With three or more they are mixes, which take less room.",
        standard="A sum, not a part: what the buildings keep for each other. Whole copies with two sites, XOR mixes with three or more.",
        expert="Remote copies at two sites, XOR parity from three."), gauge="right"),
    _r("node", "node", "One X560 node, opened", (70, 32, 28, 25), dict(
        novice="One of the 24 boxes. It is as tall as two pizza boxes and slides into a rack.",
        standard="One X560: a 2U server built on Dell's PowerEdge R760xd2.",
        expert="X560, 2U, R760xd2 chassis.")),
    _r("disks", "drive", "24 disks", (71.2, 35.2, 25.6, 10.4), dict(
        novice="The disks that hold the data. A node can have 6, 12 or 24 of them.",
        standard="Hard disks: 6, 12 or 24 to a node, 48 to 576 TB. Here 24 of 4 TB, which makes 96.",
        expert="7,200 rpm SATA HDDs, 6, 12 or 24."), grid=[12, 2], parent="node"),
    _r("cache-drive", "cache", "Cache drive", (71.2, 46.6, 12.4, 4.4), dict(
        novice="One small fast drive that remembers what was asked for lately.",
        standard="One 1.6 TB flash drive that speeds up reading.",
        expert="1.6 TB SSD read cache."), parent="node"),
    _r("processor", "cpu", "Processors", (84.4, 46.6, 12.4, 4.4), dict(
        novice="The part that cuts the data into pieces, and mixes and unmixes it.",
        standard="The processors and 256 GB of memory. They do the cutting, the mixing and the unmixing.",
        expert="Intel x86, 256 GB."), parent="node"),
    _r("network", "nic", "Network", (71.2, 51.8, 12.4, 4.4), dict(
        novice="The sockets through which data comes in, and copies go to the other buildings.",
        standard="25 GbE to the outside and 25 GbE between the nodes.",
        expert="25 GbE front end, 25 GbE back end."), parent="node"),
    _r("supplies", "power", "Two supplies", (84.4, 51.8, 12.4, 4.4), dict(
        novice="Two power supplies. One is enough if the other fails.",
        standard="Two supplies of 1,400 W, one covering for the other.",
        expert="2 × 1,400 W, HA."), parent="node"),
]

ANATOMY = IdeaAnatomy(
    id="objectscalex560", name="ObjectScale X560", tagline="Boxes of disks for very large collections of files, in one building or several",
    height=59, left_caption="Up to four buildings", right_caption="What the disks are spent on, and one box",
    kind_labels={"site": "buildings", "data": "a sum: data", "erasure": "a sum: protection inside", "replication": "a sum: protection between", "node": "one box", "drive": "disks", "cache": "cache drive",
                 "cpu": "processors", "nic": "network", "power": "power supplies"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="These are boxes full of disks for storing very many files. If all of them stand in one building, a fire takes everything. So you use two buildings and keep everything twice. That costs "
               "half of the disks. The surprise is what a third building does. It gets a copy from each of the other two, adds the two together and keeps only the sum. When one building burns, the "
               "sum minus the building that still stands gives back what was lost. So three buildings are as safe as two and hold a third more. The price is that a lost building's files have to be worked "
               "out before anyone can read them.",
        plain="With two buildings, every file is stored twice. With three, each building stores the other two added together, which takes half of that room. So the same disks hold a third more in three "
              "buildings than in two. When a building is lost, its files have to be worked out from the others.",
        standard="The X560 is a 2U node for ObjectScale, Dell's object storage. This page spreads 24 of them over one to four sites. Two sites keep full copies and hold 864 TB. Three hold 1,152 on the same "
                 "disks, because each keeps the other two mixed together (an XOR) in the space of one. It only works if data comes in evenly at every site, and reading a lost site means asking all the "
                 "others.",
        technical="12+4 erasure coding inside each site, and XOR of remote copies from three sites on. Overhead 1.33, 2.67, 2.00 and 1.77 for one to four sites. Needs balanced ingest and Replicate to All Sites off.",
        expert="ObjectScale geo efficiency on 2,304 TB raw: 1,728, 864, 1,152, 1,296 TB usable at one to four sites."),
    stats=[Stat(label="In this story", value="24 nodes, 2,304 TB of raw disk"), Stat(label="One node", value="2U, 48 to 576 TB"), Stat(label="Fewest nodes in a site", value="5"),
           Stat(label="Most sites", value="8"), Stat(label="Inside a site", value="12 pieces and 4 more"), Stat(label="Network", value="25 GbE"), Stat(label="Price", value="by quote")],
)
