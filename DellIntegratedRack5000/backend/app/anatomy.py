"""Two racks from the front, and what is pushed into them.

One stripe of a rack is one unit. Both racks are drawn with their heights and
widths in proportion. The three graphics servers are drawn larger, all at 20 mm
to a map unit, so their heights can be compared with each other.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import AIR_MM, FACTS, UNITS, WATER_MM, WIDE_MM, WIDE_RACK_UNITS
from .leveling import L

MM = 20.0     #: millimetres to a map unit, for the three servers


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_WATER, _AIR, _FLAT = (round(v / MM, 2) for v in (WATER_MM, AIR_MM, WIDE_MM))

REGIONS = [
    _r("water-server", "gpu-server", "Water-cooled server", (2, 2, 19, _WATER), dict(
        novice="A computer with eight large graphics cards, 174 mm tall. Water runs through it to take the heat away. Its model name is XE9680L.",
        standard="XE9680L: eight B200 cards, water-cooled, 4 units or 174.3 mm. The XE9685L has the same height. Dell sells both in this rack only.",
        expert="XE9680L or XE9685L, 8 x B200, 4U, 174.3 mm, liquid-cooled, IR5000 only.")),
    _r("air-server", "gpu-server", "Air-cooled server", (2, 13.7, 19, _AIR), dict(
        novice="A computer with eight of the newer graphics cards. It is cooled by fans, and air needs far more room than water, so the box is 440 mm tall. Its model name is XE9780.",
        standard="XE9780: eight B300 cards, air-cooled, 10 units or 439.5 mm. Dell's overview names no rack for it.",
        expert="XE9780, 8 x B300, 10U, 439.5 mm, air-cooled.")),
    _r("network", "everyday", "Switches, cooling", (2, 38.7, 19, 6.8), dict(
        novice="The machines that connect the servers with each other, and the pump that keeps the water moving. They have the usual width.",
        standard="Network switches and the unit that pumps the cooling water, nine units together in the first example.",
        expert="Fabric switches and in-rack CDU, 9U assumed.")),
    _r("ordinary", "everyday", "Storage, old servers", (2, 48, 19, 6), dict(
        novice="Everything else a firm already owns: disks in a box, and computers for mail, files and web pages. All of it is 19 inches wide.",
        standard="A storage shelf and general servers, all of the usual width.",
        expert="Existing EIA 19-inch gear.")),
    _r("rack", "this-rack", "IR5000, 19 inches wide", (27, 2, 23, 52), dict(
        novice="The rack this page is about, seen from the front. Every stripe is one place, and there are 48. Yellow stripes hold graphics servers, blue ones hold other machines, and dark ones are empty.",
        standard="The IR5000 with 48 rack units, one to a stripe. Yellow is taken by graphics servers, blue by everything else, dark is empty.",
        expert="IR5000, 48U drawn. Yellow GPU servers, blue other gear, dark free."), grid=[1, UNITS]),
    _r("cards", "count", "Cards in this rack", (55, 2, 13, 27), dict(
        novice="A count and not a part: how many graphics cards are in the rack. The block would be full at 96.",
        standard="A count, not a part. It is full at 96 cards, which is twelve water-cooled servers and nothing else.",
        expert="GPUs in the IR5000, full scale 96."), gauge="up"),
    _r("flat-server", "gpu-server", "Flat server", (55, 33, 13, _FLAT), dict(
        novice="The same kind of computer, made for the wider rack. The eight cards have more room beside each other, so it is only 140 mm tall. Its model name is XE9780L.",
        standard="XE9780L: eight B300 cards, water-cooled, 140.5 mm. Dell sells it in the 21-inch rack only.",
        expert="XE9780L, 8 x B300, 3 OU, 140.5 mm, IR7000 only.")),
    _r("adapter", "everyday", "An ordinary server", (55, 45, 13, 9), dict(
        novice="An ordinary server that somebody wants to put into the wider rack. It is two inches too narrow, so it needs a frame around it.",
        standard="19-inch equipment in a 21-inch rack. It is two inches narrower and needs an adapter.",
        expert="EIA gear in an ORv3 rack: adapter required.")),
    _r("wide-rack", "wide-rack", "IR7000, 21 inches wide", (73, 2, 25, 52), dict(
        novice="Dell's other rack, two inches wider and made for AI machines. It is here for comparison. Its places are a little taller than usual, and it has 44 of them.",
        standard="The IR7000 for comparison, 21 inches wide, drawn with 44 units of 48 mm. It is made with 50 as well.",
        expert="IR7000, ORv3, 44 OU drawn."), grid=[1, WIDE_RACK_UNITS]),
]

ANATOMY = IdeaAnatomy(
    id="ir5000", name="Dell Integrated Rack 5000", tagline="A rack for graphics servers that keeps the usual width of 19 inches",
    height=56, left_caption="What goes in", right_caption="The wider rack, for comparison",
    kind_labels={"gpu-server": "servers with eight graphics cards", "everyday": "machines of the usual width", "this-rack": "this rack", "count": "a count, not a part", "wide-rack": "the wide rack"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Computers in a data hall stand in racks, which are tall steel frames. Nearly all racks are 19 inches wide, and so is nearly everything that goes into them. For AI there are now computers with eight "
               "huge graphics cards. In a wider rack such a computer can be flatter, so more of them fit. This rack keeps the old width all the same. It holds fewer cards, and the newest ones come late or in large "
               "boxes. In return every switch, every disk shelf and every ordinary server fits beside them, now and in ten years.",
        plain="A 19-inch rack for AI servers. Eight cards stand 174 mm tall in it, and 140 mm in Dell's 21-inch rack. In return all ordinary machines fit in the same rack without an adapter.",
        standard="The IR5000 is Dell's 19-inch rack for graphics servers, with 48 or 52 units. A water-cooled server with eight cards takes 4 units or 174.3 mm, against 140.5 mm in the 21-inch IR7000. The price is "
                 "height, and that the newer B300 cards with water cooling are sold for the wide rack only. The gain is that switches, storage and ordinary servers go into the same rack as they are.",
        technical="EIA 19-inch, 48U or 52U, 64 or 72 GPUs with XE9680L, up to 96 by Dell's claim. 21.8 mm of height per GPU against 17.6 in the IR7000. B300 is available in 10U air-cooled servers here, in 3 OU liquid-cooled "
                  "ones there.",
        expert="EIA rack for 4U HGX B200 liquid nodes. 24% more height per GPU than at 21 inches, no B300 liquid node, but native fit for all other gear."),
    stats=[Stat(label="Width", value="19 inches"), Stat(label="Height", value="48 or 52 units"), Stat(label="Eight cards with water", value="4 units, 174.3 mm"), Stat(label="Eight newer cards with air", value="10 units, 439.5 mm"),
           Stat(label="Laid out for", value="64 or 72 cards"), Stat(label="Most, by Dell's claim", value="96 cards")],
)
