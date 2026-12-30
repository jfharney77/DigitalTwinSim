"""The hub between a charger and a laptop, with every watt as a square on both sides."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("charger", "supply-side", "Charger: 1 square, 1 W", (2, 2, 22, 56), dict(
        novice="The box you plug into the wall. Each square is one watt it can give. Yellow goes on to the laptop, blue is kept back by the hub, and dark squares inside its rating are more than the hub can pass on.",
        standard="The charger's rating, one square to a watt. Yellow: offered to the laptop. Blue: kept back by the hub. Dark: not there, or more than the hub passes on.",
        expert="PD source rating at 1 W per cell. Yellow delivered, blue reserved."), grid=[10, 13]),
    _r("hub", "case", "The hub, opened", (28, 2, 44, 46.5), dict(
        novice="A round box, 2.80 inches across, drawn here as a square so that everything inside has room. The parts inside can't be seen on the real one.",
        standard="The DA326: 2.80 inches across, 1.03 high, 3.30 ounces. Drawn square and opened. The sockets are Dell's list; the parts inside are drawn by what they do.",
        expert="DA326 enclosure, schematic. Internals are functional blocks, not a teardown.")),
    _r("hdmi", "video", "HDMI", (29.5, 6, 12.7, 8), dict(
        novice="A socket for a screen or a projector.", standard="HDMI 2.1 for one screen up to 6K at 60 Hz.", expert="HDMI 2.1, 6K60."), parent="hub"),
    _r("displayport", "video", "DisplayPort", (43.65, 6, 12.7, 8), dict(
        novice="Another socket for a screen. Two screens at once can be 4K each.", standard="DisplayPort 1.4. One 6K screen or two 4K screens in all.", expert="DP 1.4. 1 × 6K or 2 × 4K total."), parent="hub"),
    _r("network", "wired", "Network", (57.8, 6, 12.7, 8), dict(
        novice="A socket for a network cable, for rooms with poor wireless.", standard="Wired network at 2.5 Gb/s.", expert="2.5GbE."), parent="hub"),
    _r("chips", "own-chips", "Its own chips", (29.5, 16, 41, 5), dict(
        novice="The small chips that split one cable into seven sockets. They need power as soon as the hub is connected.",
        standard="The chips that share out the data and drive the screens and the network. They run on part of the 15 W.",
        expert="USB hub, MST/video and NIC silicon. Part of the reserve."), parent="hub"),
    _r("charger-port", "power-in", "Charger's socket", (29.5, 25.5, 10.5, 10), dict(
        novice="The one USB-C socket that takes the charger.", standard="USB-C for the charger, up to 130 W in.", expert="USB-C PD in, up to 130 W."), parent="hub"),
    _r("controller", "power-in", "Power controller", (44, 25.5, 12, 10), dict(
        novice="The part this page is about. It asks the charger what it can give, puts some aside for the hub, and tells the laptop what is left.",
        standard="It makes the deal with the charger on one side and the laptop on the other. It holds back 15 W and offers the rest, up to 100. Dell says that it also shifts power as the devices use it.",
        expert="PD controller: sink to the charger, source to the laptop. 15 W reserve, 100 W ceiling, rebalances under load."), parent="hub"),
    _r("tail", "power-in", "Laptop cable", (60, 25.5, 10.5, 10), dict(
        novice="The hub's only cable. It carries pictures, data and power, and winds into the case.", standard="The built-in USB-C cable, 9.76 inches, for data, pictures and power.", expert="Captive USB-C, 248 mm, retracting."),
       parent="hub"),
    _r("usb-a-slow", "usb-sockets", "USB-A", (29.5, 39.5, 12.7, 8), dict(
        novice="An ordinary USB socket, for a mouse or a keyboard.", standard="USB-A at 5 Gb/s. Whatever is plugged in lives on the hub's share.", expert="USB-A 5G."), parent="hub"),
    _r("usb-a-fast", "usb-sockets", "USB-A, fast", (43.65, 39.5, 12.7, 8), dict(
        novice="An ordinary USB socket, twice as fast, for a disk.", standard="USB-A at 10 Gb/s. A portable disk is the hungriest thing most people plug in.", expert="USB-A 10G."), parent="hub"),
    _r("usb-c-data", "usb-sockets", "USB-C", (57.8, 39.5, 12.7, 8), dict(
        novice="A second USB-C socket, for things and not for the charger.", standard="USB-C at 10 Gb/s for devices.", expert="USB-C 10G, downstream."), parent="hub"),
    _r("direct", "bypass", "No hub: the charger's own cable", (28, 51.5, 44, 6.5), dict(
        novice="The simple way: the charger straight into the laptop, with the hub in the bag.", standard="The charger plugged straight into the laptop. Nothing is kept back.", expert="Direct connection, no reserve.")),
    _r("laptop", "laptop-side", "Offered to the laptop", (76, 13.5, 22, 44.5), dict(
        novice="The watts the laptop is told it may take. Yellow squares are there. Orange ones are missing before it can charge at full speed.",
        standard="The offer, one square to a watt. Yellow: offered. Orange: missing to the 60 W under which this laptop charges more slowly.",
        expert="PD contract at the sink. Orange is the shortfall to 60 W."), grid=[10, 10]),
    _r("charging", "laptop-side", "The laptop charges", (76, 2, 22, 9), dict(
        novice="How fast this laptop charges with that offer. Under 60 watts it is slower.", standard="A Dell Pro 7 14 2-in-1: full speed from 60 W, slower below, and at least 27 W to charge at all.",
        expert="Full from 60 W, slow to 27 W, none below.")),
]

ANATOMY = IdeaAnatomy(
    id="da326", name="Dell Pro 7-in-1 Travel Hub DA326", tagline="Seven sockets on one cable, fed by the laptop's charger",
    height=60, left_caption="From the wall", right_caption="To the laptop",
    kind_labels={"supply-side": "the charger", "case": "the hub", "video": "sockets for screens", "wired": "socket for a network cable", "own-chips": "the hub's own chips", "power-in": "the way of the power",
                 "usb-sockets": "USB sockets", "bypass": "the way without the hub", "laptop-side": "the laptop"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a small round box for people who travel with a laptop. It plugs into one socket and gives you seven. You can plug the laptop's charger into it as well, and then a single cable does "
               "everything. But the box has no plug of its own for the wall, so it lives on that charger. Before the laptop is asked, it puts some power aside. Of a 100 watt charger, the laptop is offered 85. With a "
               "big charger you won't notice. With the small one you packed, it may be the reason why the battery fills so slowly.",
        plain="A pocket hub with seven sockets. It has no power supply, so it takes a share of the charger that you plug into it. A 100 watt charger becomes an 85 watt one. With a small charger the laptop may charge "
              "slowly.",
        standard="The DA326 stands between charger and laptop. By Dell's figures it passes on up to 100 W of a 130 W Dell charger and up to 85 W of a 100 W one of another make. The 15 W in between are set aside for the "
                 "hub and its sockets. If a 65 W charger loses the same 15, which Dell doesn't state, 50 are left, and a laptop that wants 60 charges more slowly.",
        technical="USB-C PD pass-through hub. 130 W in, 100 out; 100 in, 85 out. 15 W reserve, documented by Dell for the older DA310 and inferred here for smaller chargers. Load rebalancing may lower the offer further.",
        expert="PD pass-through minus a 15 W reserve, 100 W ceiling. The reserve bites at 65 W in."),
    stats=[Stat(label="Sockets", value="7"), Stat(label="From 130 W, Dell's", value="up to 100 W to the laptop"), Stat(label="From 100 W, another make", value="up to 85 W to the laptop"),
           Stat(label="From 65 W", value="50 W, inferred"), Stat(label="Screens", value="one 6K or two 4K"), Stat(label="Network", value="2.5 Gb/s"),
           Stat(label="Size", value="2.80 inches across, 3.30 ounces"), Stat(label="Price", value="$109.99 in December 2026")],
)
