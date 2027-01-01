"""Two rooms and the twelve fibres between them, drawn as blocks.

A row in the middle is one fibre, cut into two squares so that it can show two
colours of light at once. Six ports of each switch are drawn, as many as the
bundle can serve.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, FIBRES
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SWITCH = dict(novice="A network switch: a box that the computers of a room are plugged into. Six of its ports are drawn here, one below the other.",
               standard="The network switch of this room, with six of its 100 Gb/s ports. The transceivers go into the ports.",
               expert="Switch with QSFP28 ports; six are drawn.")
_PORT = dict(novice="A port of the switch. The word in it says which transceiver is plugged in. Both ends of a link must have the same kind.",
             standard="A port with its transceiver. It turns data into light and light into data, and it has to match the one at the other end.",
             expert="QSFP28 port and its optic.")
_PANEL = dict(novice="Where the bundle comes out of the wall. It can end in one broad plug for all twelve fibres, or in a small panel with six pairs of sockets.",
              standard="The end of the bundle in this room. One broad plug takes all twelve fibres at once. A panel in its place splits them into six pairs for small plugs.",
              expert="MPO-12 end, or an MPO to 6 × LC duplex cassette.")

REGIONS = [
    _r("switch-a", "switch", "Switch in room A", (2, 2, 17, 37), _SWITCH),
    *[_r(f"port-a{i}", "optic", f"Port {i}", (3.5, 5 + 5.6 * (i - 1), 14, 5), _PORT, parent="switch-a") for i in range(1, 7)],
    _r("panel-a", "panel", "End of the bundle", (25, 2, 11, 37), _PANEL),
    _r("fibres", "fibre", "Twelve fibres", (42, 2, 16, 37), dict(
        novice="The twelve glass fibres. A row is one fibre. Yellow is light to the right, blue is light to the left. A row with both has light in both directions. Orange rows are dark, and "
               "nobody can use them. Empty rows are free.",
        standard="One row is one fibre. Yellow runs to the right, blue to the left, and a row in two colours carries both at once. Orange is dark and blocked, empty is free.",
        expert="12 multimode fibres. Two-tone rows are bidirectional, orange is stranded."), grid=[2, FIBRES]),
    _r("panel-b", "panel", "End of the bundle", (64, 2, 11, 37), _PANEL),
    _r("switch-b", "switch", "Switch in room B", (81, 2, 17, 37), _SWITCH),
    *[_r(f"port-b{i}", "optic", f"Port {i}", (82.5, 5 + 5.6 * (i - 1), 14, 5), _PORT, parent="switch-b") for i in range(1, 7)],
    _r("spare", "drawer", "Spare from the drawer", (2, 44, 28, 9), dict(
        novice="A transceiver kept for the day one fails. Three kinds look nearly alike, and only one of them is right.",
        standard="A spare transceiver. An SR1.2 needs an SR1.2. The BiDi has the same size, the same plug and nearly the same colours of light, and doesn't work with it.",
        expert="Spare optic. SR1.2 pairs with SR1.2 or 400G-SR4.2, never with 100G-BiDi.")),
    _r("links", "ledger", "Links that run", (36, 44, 28, 9), dict(
        novice="Not a part. It counts the links between the two rooms and what they carry together.",
        standard="Drawn here, not a part. Links that run, 100 Gb/s each. The bar is full at six.",
        expert="Working 100G links out of six. A count."), gauge="right"),
    _r("ceiling", "building", "A new cable instead", (70, 44, 28, 9), dict(
        novice="The other way to get more links: open the ceiling and lay another bundle. In some buildings that takes weeks and a permit.",
        standard="Laying a second bundle. It solves the same problem, and what it costs depends on the building.",
        expert="Pulling another trunk. Cost is site-specific.")),
]

ANATOMY = IdeaAnatomy(
    id="sr12", name="Dell 100GbE SR1.2 transceiver", tagline="A module that sends light both ways through each of two fibres",
    height=55, left_caption="Room A", right_caption="Room B",
    kind_labels={"switch": "switches", "optic": "ports with a transceiver", "panel": "ends of the bundle", "fibre": "glass fibres", "drawer": "a spare", "ledger": "a count, not a part",
                 "building": "the building"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Between two rooms of a building lie twelve glass fibres. Data travels through them as light. A small module at each end, the transceiver, makes the light. The usual kind needs eight "
               "fibres for one link, and its broad plug covers all twelve. The SR1.2 sends light in both directions through the same fibre, in two colours, and needs only two. So six links fit "
               "where one did, and nobody has to open the ceiling. Both ends must have the same kind, though, and there is another one that looks just like it.",
        plain="A module for network switches that sends light both ways through one glass fibre. Twelve fibres in a wall then carry six links and not one. It only works with its own kind at the other "
              "end.",
        standard="The SR1.2 is a 100 Gb/s transceiver for short distances. It uses two fibres, each with light in both directions, where the usual SR4 uses eight and blocks twelve. A bundle that is "
                 "already in the building then carries six links. It costs $282 more apiece than the SR4, and works only with another SR1.2.",
        technical="QSFP28, duplex LC, 850 and 908 nm, 70, 100 and 150 m on OM3, OM4 and OM5, 3.5 W. Six links to a 12-fibre trunk against one with SR4 on MPO-12. No interoperation with 100G-BiDi, and "
                  "no breakout listed.",
        expert="100G-SR1.2: duplex, bidirectional, 6 per 12-fibre trunk. Pairs with SR1.2 or 400G-SR4.2 only."),
    stats=[Stat(label="Speed", value="100 Gb/s"), Stat(label="Fibres for a link", value="2, against 8 of 12 with the SR4"), Stat(label="Light", value="850 and 908 nanometres"),
           Stat(label="Reach", value="70 m on OM3, 100 m on OM4, 150 m on OM5"), Stat(label="Power", value="3.5 W"), Stat(label="Plug", value="duplex LC, two fibres"),
           Stat(label="Price", value="$1,782 apiece, two for a link")],
)
