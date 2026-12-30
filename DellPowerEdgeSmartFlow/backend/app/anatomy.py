"""An R660 from above with its front at the bottom, and the few things around it that decide the story."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_DRIVES = dict(novice="Four places for drives. A drive slides in from the front and nearly fills its place, so only a little air gets past it.",
               standard="Four of the 2.5-inch places. Air comes in only through the gaps around the drives.",
               expert="4 × 2.5-inch, high impedance.")
_CPU = dict(novice="One of two processors, the parts that do the computing. All the power it uses turns into heat, and the air has to carry that away. The number is what it uses.",
            standard="One of two processors under its heat sink. The figure is the power it draws, all of which becomes heat.",
            expert="CPU and heat sink; figure is TDP.")
_MEMORY = dict(novice="Memory, where the server keeps what it is working on. It stands in the same stream of air as the processors.",
               standard="Memory modules in the same stream of air. The server has 32 slots, drawn here as three groups.",
               expert="DDR5 RDIMMs, 32 slots, grouped.")
_PSU = dict(novice="One of two power supplies. If one fails, the other carries on.", standard="One of two power supplies that cover for each other.", expert="Hot-swap PSU, 1+1.")

REGIONS = [
    # the server, rear at the top
    _r("psu-1", "power", "Supply 1", (17, 1.5, 14, 7), _PSU),
    _r("cards", "cards", "Card slots, or room for two drives", (34, 1.5, 32, 7), dict(
        novice="The back of the server has slots for extra cards. Some of that room can be used for two more drives instead.",
        standard="Up to three card slots. With a cage for two 2.5-inch drives at the back, there are fewer.",
        expert="3 × LP risers, or fewer plus 2 × 2.5-inch rear.")),
    _r("psu-2", "power", "Supply 2", (69, 1.5, 14, 7), _PSU),
    _r("memory-1", "memory", "Memory", (17, 12, 7, 12.5), _MEMORY),
    _r("cpu-1", "cpu", "Processor 1", (26, 12, 17, 12.5), _CPU),
    _r("memory-2", "memory", "Memory", (45, 12, 10, 12.5), _MEMORY),
    _r("cpu-2", "cpu", "Processor 2", (57, 12, 17, 12.5), _CPU),
    _r("memory-3", "memory", "Memory", (76, 12, 7, 12.5), _MEMORY),
    _r("fans", "fan", "Four sets of fans", (17, 29.5, 66, 5), dict(
        novice="Four sets of fans across the whole server. They pull cold air in through the front and push it over the processors.",
        standard="Up to four sets of hot-swap fans. The blue lines below are the air that reaches them, the lines above what they send on.",
        expert="4 × dual fan modules, hot-swap.")),
    _r("drives-left", "drives", "Four places on the left", (17, 40, 25, 12.5), _DRIVES, grid=[4, 1]),
    _r("middle", "drives", "The middle two", (43.5, 40, 13, 12.5), dict(
        novice="The two places this story is about. They can hold drives, be closed with covers, or be replaced by a grille that lets air straight through to the processors.",
        standard="The two middle places. Drives, covers, or the Smart Flow grille with an open path behind it. Blue stands for air.",
        expert="Middle two bays, or the central inlet."), grid=[2, 1]),
    _r("drives-right", "drives", "Four places on the right", (58, 40, 25, 12.5), _DRIVES, grid=[4, 1]),
    # around it
    _r("order", "around", "The order system", (1.5, 1.5, 12, 23), dict(
        novice="The web page on which the server is put together before it is built. It looks at the processors and chooses the front by itself. It isn't a part of the server.",
        standard="Dell's order system, drawn here although it isn't a part. It chooses the Smart Flow front from the rest of the order.",
        expert="Configurator; selects the chassis.")),
    _r("room", "around", "The room", (1.5, 29.5, 12, 23), dict(
        novice="A thermometer for the room the server stands in. The air that goes in at the front is never cooler than this.",
        standard="The temperature of the air at the front. Dell's limits are given for 30, 35 and 40 °C.",
        expert="Inlet ambient."), gauge="up"),
    _r("liquid", "around", "Liquid cooling", (86.5, 1.5, 12, 12), dict(
        novice="Pipes that carry the heat away in a liquid. They cool more than air does, but the building has to have them.",
        standard="The other way to cool a hot processor: cold plates and pipes, and a building that can take the heat from them.",
        expert="DLC, the alternative.")),
    _r("limit", "around", "Air can cool, each", (86.5, 16, 12, 18.5), dict(
        novice="Not a part. It shows how many watts Dell allows for each processor when only air cools it, with this front and in this room.",
        standard="Drawn here, not a part: the most a processor may draw on air, from Dell's table for this front and this room.",
        expert="Air-cooled TDP ceiling, from Dell's matrix."), gauge="up"),
    _r("table", "around", "Spare drives", (86.5, 37.5, 12, 15), dict(
        novice="A table beside the server. Drives that have no place in it lie here.",
        standard="Drives that are wanted and have no place in the front.", expert="Drives without a bay."), grid=[2, 1]),
]

ANATOMY = IdeaAnatomy(
    id="smartflow", name="PowerEdge Smart Flow", tagline="A server front with a hole in the middle, on purpose",
    height=54, left_caption="The front is at the bottom, where cold air comes in", right_caption="The rear is at the top",
    kind_labels={"power": "power supplies", "cards": "cards", "cpu": "processors", "memory": "memory", "fan": "fans", "drives": "places at the front",
                 "around": "around the server"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A flat server takes in cold air at the front, and that is also where its drives sit. If the processors are very hot, the air that gets past the drives is not enough. Dell sells a "
               "second kind of front for this. In the middle, where two drives would be, there is a grille and an open path to the processors. The server holds two drives fewer, and it can cool processors that "
               "would otherwise need pipes with liquid. Leaving two drives out is not enough. The place has to be open.",
        plain="A server front with a grille where two drives would be. The air that comes in there lets the hottest processors run without liquid cooling. The price is two drives.",
        standard="Smart Flow is a front for air-cooled PowerEdge servers. On the R660 a grille takes two of ten drive places. Behind the ordinary front Dell allows 300 W for each processor in a room of 30 °C, and "
                 "behind this one 350. At 35 °C it is 270 against 300.",
        technical="Central air inlet in place of the middle bays: two of ten on the R660, eight of 24 on the R760. R660 air limits: 300/270/185 W with ten bays, 350/300/205 W with eight and the inlet, at "
                  "30/35/40 °C.",
        expert="8 × 2.5-inch plus central inlet. Buys 50 W per socket at 30 °C, 30 W at 35 °C. Costs two bays."),
    stats=[Stat(label="Given up on the R660", value="2 of 10 drive places"), Stat(label="Given up on the R760", value="8 of 24 drive places"),
           Stat(label="On air at 30 °C", value="350 W each, not 300"), Stat(label="On air at 35 °C", value="300 W each, not 270"),
           Stat(label="Servers", value="R660, R760, R6625, R7625"), Stat(label="Who chooses it", value="the order system")],
)
