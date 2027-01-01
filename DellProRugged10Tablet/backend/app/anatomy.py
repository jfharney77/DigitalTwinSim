"""The small rugged tablet seen from the front, the five modules above its bay, and a week of work."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_BATTERY = dict(novice="One of two batteries. Either can be pulled out and replaced while the tablet goes on running from the other.",
                standard="One of two 18 Wh batteries, changed one at a time while the tablet runs.",
                expert="18 Wh, hot-swap, one of two.")

REGIONS = [
    _r("weather", "weather", "The weather", (2, 2, 24, 10), dict(
        novice="Not a part of the tablet. When it rains, the covers at the side have to be shut.",
        standard="Drawn here, not a part. Rain decides whether the covers at the side may be open.",
        expert="Environment, not a component.")),
    _r("week", "work", "A week of 100 tasks", (2, 16, 24, 36), dict(
        novice="Not a part. Each square is one task. Yellow is done with what is in the bay, blue with an adapter at the side, and dark can't be done.",
        standard="Drawn here, not a part: an invented week, one square a task. Yellow: done from the bay. Blue: done with an adapter at the side. Dark: not possible.",
        expert="Illustrative demand. Yellow bay, blue adapter, dark unserved."), grid=[10, 10]),
    _r("module-scanner", "module", "Barcode scanner", (32, 2, 11.6, 7), dict(
        novice="Reads the striped or square codes on boxes and shelves. It looks out through the top edge, so you point the tablet at the box.",
        standard="A scanner for one- and two-dimensional codes. Dell calls it a longer-range version than the one before.",
        expert="1D/2D imager, extended range.")),
    _r("module-blank", "module", "Blank plate", (45.6, 2, 11.6, 7), dict(
        novice="A plate that closes the bay and does nothing else. For people who need none of the others.",
        standard="Closes the bay. Dell mentions it can also make room for a custom module.",
        expert="Blank or custom module.")),
    _r("module-headset", "module", "Headset socket", (59.2, 2, 11.6, 7), dict(
        novice="A round socket for a headset with a wire.",
        standard="A headset socket for wired headsets.",
        expert="Global headset jack.")),
    _r("module-usb", "module", "USB socket", (72.8, 2, 11.6, 7), dict(
        novice="One more ordinary USB socket, at the top edge. Nothing in this week's work needs it.",
        standard="A second USB-A socket. The invented week has no task for it.",
        expert="USB 3.2 Gen 1 Type-A.")),
    _r("module-network", "module", "Network socket", (86.4, 2, 11.6, 7), dict(
        novice="A socket for a network cable. Technicians need it to talk to equipment that has no radio.",
        standard="A network socket for 1 gigabit, for work at switch cabinets and machines.",
        expert="RJ45, 1 GbE.")),
    _r("bay", "bay", "The bay in the top edge", (33, 14, 29, 7), dict(
        novice="The one opening that takes a module. What is in here works in any weather. On the tablet before this one, only a service technician could change it.",
        standard="The one bay. Its module is chosen on the order form. In the 10-inch tablet before this one, taking it out meant taking off the back cover, and Dell left that to technicians.",
        expert="Top expansion bay, one module. FRU on the predecessor.")),
    _r("tablet", "tablet", "The tablet", (31, 21.4, 33, 30.6), dict(
        novice="The Pro Rugged 10, seen from the front. It weighs a little more than a liter of water.",
        standard="The Pro Rugged 10, front on. 10.1 inches, from 1.04 kg.",
        expert="RA00260, from 1.04 kg.")),
    _r("screen", "screen", "10.1-inch screen", (33, 25.4, 17, 15.6), dict(
        novice="Bright enough to read in sunlight, and it can be used with gloves on.",
        standard="1,000 nits, made to be read in direct sun and touched with gloves.",
        expert="1,000 nits, glove touch."), parent="tablet"),
    _r("battery-1", "cell", "Battery", (33, 43, 7.5, 7), _BATTERY, parent="tablet"),
    _r("battery-2", "cell", "Battery", (42.5, 43, 7.5, 7), _BATTERY, parent="tablet"),
    _r("sockets", "socket", "Sockets under covers", (52, 25.4, 10, 24.6), dict(
        novice="Two USB-C sockets and one ordinary USB socket. With an adapter they can do almost anything, as long as the covers are open. With the covers open, water can get in.",
        standard="Two USB-C sockets and one USB-A, under covers with seals. An adapter needs an open cover, and the seal only works shut.",
        expert="2 × USB-C, 1 × USB-A under gasketed doors."), parent="tablet"),
    _r("bay-2", "bay", "Its bay", (71, 14, 25, 7), dict(
        novice="The bay of the second tablet. It too takes one thing.",
        standard="The second tablet's bay, again for one module.",
        expert="Second unit's bay.")),
    _r("tablet-2", "tablet", "A second tablet", (69, 21.4, 29, 30.6), dict(
        novice="The same tablet once more. It is bought when the first one's single bay turns out to be too few.",
        standard="A second Pro Rugged 10, bought in step 4 of the story because the first has no room for a second module.",
        expert="Second unit, bought for its bay.")),
    _r("screen-2", "screen", "Screen", (71, 25.4, 13, 24.6), dict(
        novice="The same screen as on the first tablet.",
        standard="The same screen. What sets the two tablets apart is in the bay.",
        expert="As on the first unit."), parent="tablet-2"),
    _r("sockets-2", "socket", "Sockets under covers", (86, 25.4, 10, 24.6), dict(
        novice="The second tablet's side sockets. They have to be shut in the rain as well.",
        standard="The second tablet's sockets, under the same covers and the same rule.",
        expert="As on the first unit; same constraint."), parent="tablet-2"),
]

ANATOMY = IdeaAnatomy(
    id="rugged10", name="Pro Rugged 10 Tablet", tagline="A small tablet for work in rain and dust, with one bay for one module",
    height=54, left_caption="The work and the weather", right_caption="The tablet, and a second one",
    kind_labels={"weather": "the weather, not a part", "work": "tasks, not a part", "module": "modules for the bay", "bay": "the bay", "tablet": "tablets", "screen": "screens", "cell": "batteries",
                 "socket": "sockets under covers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a tablet for people who work outside. It is built to keep out water and dust, so it has very few openings. One of them is a bay in the top edge, and when you order the tablet you choose one thing to put "
               "in it: a barcode scanner, a network socket, a USB socket, a headset socket or nothing. There are more sockets at the side, under covers, and with adapters they can do nearly everything else. But in the "
               "rain the covers have to stay shut. Then the tablet can do what is in the bay, and that is all.",
        plain="A tablet for bad weather with one bay for one module, chosen when it is ordered. The other sockets are under covers at the side. In dry weather adapters fill the gaps. In the rain the covers stay shut, and only what is in the "
              "bay still works.",
        standard="The Pro Rugged 10 is a 10-inch tablet sealed to IP66. Its top edge has one bay for a scanner, a network socket, a USB socket, a headset socket or a blank, chosen on the order form. Two USB-C and one USB-A socket sit at the "
                 "side under covers. Adapters work there in the dry. In the rain the covers have to be shut, so the tablet does what is in its bay and no more.",
        technical="IP66, 10.1-inch, 1,000 nits, 2 × 18 Wh hot-swap. One top bay (1 GbE, USB-A, headset, 1D/2D scanner, blank). Side I/O is behind gasketed covers, which rules out adapters while the rating is needed. The 12-inch model adds a side "
                  "bay for HDMI only.",
        expert="Single modular bay, order-time choice. Wet-weather capability equals the bay; side I/O needs open covers."),
    stats=[Stat(label="Bay", value="1, for one of five modules"), Stat(label="Side sockets", value="2 × USB-C, 1 × USB-A"), Stat(label="Sealed to", value="IP66"), Stat(label="Batteries", value="2 × 18 Wh"),
           Stat(label="Weight", value="from 1.04 kg"), Stat(label="Price", value="from $3,134.09, read in a review")],
)
