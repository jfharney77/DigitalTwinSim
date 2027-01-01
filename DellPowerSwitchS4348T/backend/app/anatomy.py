"""The cables in the walls above, the copper switch below them, and the fibre switch it is weighed against at the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import COPPER_MAX_W, COPPER_W, EXTRA_KWH_A_YEAR, EXTRA_W, FACTS, FIBRE_MAX_W, FIBRE_W
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("cat6a", "copper", "In the walls: Cat 6A", (2, 2, 32, 24), dict(
        novice="Thirty thick copper cables of a very good kind. One square is one cable, and it ends at a desk or a machine. Green means full speed, blue means slower, dark means that nothing is plugged in.",
        standard="Thirty runs of Cat 6A, one square each. This grade carries ten gigabits over 100 m, which is as long as a cable in a building is allowed to be.",
        expert="30 × Cat 6A, 10GBASE-T to 100 m."), grid=[10, 3]),
    _r("cat6", "copper", "Cat 6", (37, 2, 17, 24), dict(
        novice="Twelve cables of a middling kind. The full speed gets about half as far on them, so the six short ones are fast enough and the six long ones aren't.",
        standard="Twelve runs of Cat 6. Ten gigabits reach 55 m on it. Six of these are shorter and six longer.",
        expert="12 × Cat 6, 10GBASE-T to 55 m: 6 within, 6 beyond."), grid=[4, 3]),
    _r("cat5e", "copper", "Cat 5e", (57, 2, 13, 24), dict(
        novice="Six old cables. Nobody promises the full speed on these. They still work, only slower.",
        standard="Six runs of Cat 5e, a grade that isn't made for ten gigabits. The ports fall back to a lower speed.",
        expert="6 × Cat 5e: no 10GBASE-T, fallback only."), grid=[2, 3]),
    _r("new-cables", "fresh", "New cables to pull", (76, 2, 22, 24), dict(
        novice="Every orange square is a cable that somebody has to pull through a wall. That means dust, drilling and a bill.",
        standard="Places that get a new cable, one orange square each. For the fibre switch it is fibre, and for the copper switch it is good copper.",
        expert="New runs, fibre or Cat 6A."), grid=[8, 6]),
    _r("copper-switch", "box", "PowerSwitch S4348T-ON, for copper", (2, 32, 68, 23), dict(
        novice="The switch this page is about. It is a flat box in a cupboard, into which all the cables of the building are plugged, so that every computer can talk to every other.",
        standard="A one-unit switch with 48 copper ports of ten gigabits and six of a hundred for the way up. It has five fan modules and two power supplies.",
        expert="S4348T-ON, 1U: 48 × RJ45, 6 × QSFP28, five fan trays, 1+1 PSUs.")),
    _r("plugs", "sockets", "48 plugs for ordinary network cable", (3, 36, 34, 9), dict(
        novice="The sockets for the plug with the little clip, the same one that is on the back of a home router.",
        standard="48 RJ45 ports, coloured like the cable that is plugged in: green at full speed, blue slower, orange on a new cable.",
        expert="48 × RJ45, 10GBASE-T."), parent="copper-switch", grid=[24, 2]),
    _r("uplinks", "sockets", "6 of 100 Gb/s", (38, 36, 13, 9), dict(
        novice="Six very fast sockets, for the cables that lead to the next switch. These aren't for the copper in the walls.",
        standard="Six 100 Gb/s ports for links to other switches. They take short copper or fibre modules.",
        expert="6 × QSFP28 uplinks."), parent="copper-switch", grid=[6, 1]),
    _r("chips", "listener", "A chip behind every plug", (3, 46, 48, 8), dict(
        novice="These chips pick the signal out of its own echoes. They are the reason why the old cables are good enough, and also the reason why the switch gets warm.",
        standard="The transceiver chips that make ten gigabits over copper possible. By a cable maker's figures each takes 1.5 to 4 W, more for a longer cable.",
        expert="10GBASE-T PHYs, 1.5 to 4 W a port by reach."), parent="copper-switch"),
    _r("copper-meter", "meter", "Its meter", (52, 36, 17, 18), dict(
        novice=f"What the copper switch takes from the wall socket in ordinary use. A full bar would be {COPPER_MAX_W} watts, the most it can take.",
        standard=f"Drawn here, not a part. {COPPER_W} W in ordinary use, by Dell's sheet, on a scale up to the {COPPER_MAX_W} W it can reach.",
        expert=f"Typical {COPPER_W} W, max {COPPER_MAX_W} W."), parent="copper-switch", gauge="up"),
    _r("fibre-switch", "box", "S4348F-ON, for fibre", (76, 32, 22, 10), dict(
        novice="The sister of the copper switch. It is the same in all but the sockets, which are for glass fibre.",
        standard="The same switch with 48 fibre-type ports. It needs no such chips, and it can't use any of the cables in the walls.",
        expert="S4348F-ON: 48 × SFP+, 6 × QSFP28.")),
    _r("fibre-meter", "meter", "Its meter, same scale", (76, 45, 22, 10), dict(
        novice="What the fibre switch takes from the wall socket in ordinary use. Compare it with the other meter. While the switch isn't bought, the figure is grey.",
        standard=f"Drawn here, not a part. {FIBRE_W} W in ordinary use, on the same scale as the other. At the very most the two are closer, {FIBRE_MAX_W} and {COPPER_MAX_W} W.",
        expert=f"Typical {FIBRE_W} W, max {FIBRE_MAX_W} W."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="s4348t", name="PowerSwitch S4348T-ON", tagline="A network switch that gets ten gigabits out of ordinary copper cable",
    height=57, left_caption="The building as it is", right_caption="The other way: fibre",
    kind_labels={"copper": "cables in the walls", "fresh": "new cables", "box": "the two switches", "sockets": "ports", "listener": "copper chips", "meter": "watts, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="An office that wants a faster network is usually told to buy glass fibre. Then every wall has to be opened for new cables. This switch goes another way. It pushes ten gigabits a second, ten times the usual speed, "
               "through the copper cables that are in the walls already. That is hard work, and a chip behind each of the 48 plugs does it all day long. So the switch needs nearly twice as much electricity as its sister for "
               "fibre. How well it goes depends on the cables: good ones carry the full speed to the end of the corridor, middling ones half as far, and old ones not at all.",
        plain="A network switch with 48 sockets for ordinary copper cable, each ten times as fast as the usual ones. Most good cables in the walls can stay. In return the switch uses nearly twice the electricity of the fibre model.",
        standard=f"The PowerSwitch S4348T-ON has 48 copper ports of 10 Gb/s and six of 100 Gb/s in one rack unit. It uses the cables that are already in a building: Cat 6A over 100 m, Cat 6 over about 55 m, and older ones at a lower speed. In "
                 f"ordinary use it draws {COPPER_W} W, and the fibre model {FIBRE_W} W. The difference is a little over 2 W for each port, around the clock.",
        technical=f"48 × 10GBASE-T, 6 × QSFP28, 1U. Typical draw {COPPER_W} W against {FIBRE_W} W for the SFP+ sibling, max {COPPER_MAX_W} against {FIBRE_MAX_W} W. The PHYs also add about 2 µs a link. The return is the installed Cat 6A and short Cat 6 plant.",
        expert=f"1U 48 × 10GBASE-T + 6 × 100G. +{EXTRA_W} W typical over SFP+, about 2.6 µs a link, no re-cabling on Cat 6A or Cat 6 under 55 m."),
    stats=[Stat(label="Copper ports", value="48 × 10 Gb/s"), Stat(label="Uplinks", value="6 × 100 Gb/s"), Stat(label="In ordinary use", value=f"{COPPER_W} W; the fibre model {FIBRE_W} W"),
           Stat(label="At most", value=f"{COPPER_MAX_W} W; the fibre model {FIBRE_MAX_W} W"), Stat(label="Extra in a year", value=f"about {round(EXTRA_KWH_A_YEAR, -1):.0f} kWh"),
           Stat(label="Reach at full speed", value="100 m on Cat 6A, 55 m on Cat 6"), Stat(label="Height", value="1U")],
)
