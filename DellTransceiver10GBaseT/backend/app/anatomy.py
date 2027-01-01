"""A hall laid out along its cable tray, to scale from left to right, with the module's reach as bars under it.

Green is a server at full speed, orange one on a cable too long for that. A blue
line is glass, a green or orange one is copper, and a grey line is a cable that
is not in use.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CAGES, FACTS, FREE_PLACE_M, RACKS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: 100 m of tray are 78 units of the map, with a gap of 3 where the module's range ends.
START, SCALE, GAP = 17.0, 0.78, 3.0


def _x(metres: float) -> float:
    return START + SCALE * metres + (GAP if metres > 30 else 0)


def _rack(i: int, metres: int, servers: int) -> IdeaRegion:
    w = 4.9 if metres <= 30 else 7.0
    return _r(f"rack-{i + 1}", "rack", f"{metres} m", (_x(metres) - w / 2, 2, w, 18), dict(
        novice=f"A rack with {servers} servers. The cable from here to the switch is {metres} metres long. Each small square is one server, and the figure below is the speed it can count on.",
        standard=f"{servers} servers with copper sockets on {metres} m of cable. The reading is the speed they can count on, in Gb/s.", expert=f"{servers} hosts at {metres} m."), grid=[1, servers])


REGIONS = [
    _r("switch", "switch", f"{CAGES} cages", (2, 2, 11, 28), dict(
        novice="The box that all the servers are plugged into. Each small square is an opening for one module. Yellow squares hold a module with a copper socket, blue ones a module for glass. Orange means that the cable behind it is too long.",
        standard="A fibre switch with 48 SFP+ cages. Yellow is a copper module, blue one for glass, and orange a copper module whose cable is longer than it is made for.",
        expert="48 × SFP+. Yellow 10GBASE-T, blue SR, orange out of spec."), grid=[4, 12]),
    *[_rack(i, m, n) for i, (m, n) in enumerate(RACKS)],
    _r("free-place", "rack", f"{FREE_PLACE_M} m", (_x(FREE_PLACE_M) - 4, 2, 8, 18), dict(
        novice="An empty place at the far end of the hall. In spring a rack with four servers is moved here.", standard=f"A free rack position, {FREE_PLACE_M} m of cable away. The rack from 7 m ends up here.",
        expert=f"Spare position at {FREE_PLACE_M} m."), grid=[1, RACKS[0][1]]),
    _r("tray-near", "tray", "Cable tray, first 30 m", (START, 25, 30 * SCALE, 5), dict(
        novice="The cables lie in a tray along the hall. This part is the first 30 metres, and at full speed the module is made for exactly that much.",
        standard="The first 30 m of the tray. A cable that ends here is within the module's range at 10 Gb/s.", expert="0 to 30 m: in spec at 10G.")),
    _r("tray-far", "tray", "Cable tray, 30 to 100 m", (START + 30 * SCALE + GAP, 25, 70 * SCALE, 5), dict(
        novice="The rest of the tray, up to 100 metres. A copper socket built into a switch would reach to the end of it at full speed.",
        standard="The tray from 30 to 100 m: beyond the module at 10 Gb/s, and still within reach of a built-in socket.", expert="30 to 100 m: 1G only from the module, 10G from a native port.")),
    _r("reach-module", "reach", "Reach of this module at 10 Gb/s", (START, 34, 81, 5), dict(
        novice="A bar, not a thing in the hall. It shows how far the module carries the full speed, on the same scale as the racks above.",
        standard="Drawn here, to the scale of the hall. By Dell's sheet the module carries 10 Gb/s over 30 m of Cat 6A.", expert="Module reach at 10G, to scale."), gauge="right"),
    _r("reach-slow", "reach", "Reach of this module at 1 Gb/s", (START, 41, 81, 5), dict(
        novice="How far the same module carries a tenth of the speed. That is the whole hall.",
        standard="Drawn here, to scale. At 1 Gb/s the module is good for 100 m.", expert="Module reach at 1G, to scale."), gauge="right"),
    _r("reach-socket", "reach", "Reach of a socket built into a switch, at 10 Gb/s", (START, 48, 81, 5), dict(
        novice="For comparison: the same kind of socket, but built into a switch and not clipped in. It has more room and more power, and carries the full speed to the end of the hall.",
        standard="Drawn here for comparison. A built-in 10GBASE-T socket is made for 100 m of Cat 6A.", expert="Native 10GBASE-T reach, to scale."), gauge="right"),
    _r("modules", "ledger", "Bought", (2, 34, 11, 7), dict(
        novice="How many of these copper modules have been paid for so far.", standard="Drawn here, not a part. Copper modules bought so far, in use or not.", expert="10GBASE-T modules purchased.")),
    _r("spent", "ledger", "Spent", (2, 43, 11, 7), dict(
        novice="What those modules cost together. It turns orange when some of them do nothing.", standard="Drawn here, not a part. The modules at Dell's shop price of $1,019. Orange means that some lie idle.",
        expert="Module spend at list.")),
    _r("watts", "ledger", "Power", (2, 52, 11, 6.5), dict(
        novice="The electricity that the plugged-in copper modules use. It all turns into heat inside the switch.",
        standard="Drawn here, not a part. 2.4 W for each copper module in use, by Dell's sheet.", expert="2.4 W a module, in the cages.")),
    _r("module", "module", "The module itself: as long as a finger, and its socket looks like the one in the wall", (START, 55, 81, 3.5), dict(
        novice="The product. A metal stick as long as a finger, with an ordinary network socket at one end. It slides into a cage of the switch and can be changed while the switch runs.",
        standard="The rate-adaptive SFP+ module 407-BDDF: a copper socket at the front, 10 Gb/s toward the switch, and 10, 5, 2.5, 1 or 0.1 Gb/s on the cable.",
        expert="SFP+ 1/10GBASE-T, rate-adaptive, RJ45, 2.4 W.")),
]

ANATOMY = IdeaAnatomy(
    id="sfp-10gbase-t", name="Dell SFP+ 10GBASE-T Transceiver", tagline="A clip-in module that gives a fibre switch one copper network socket",
    height=60, left_caption="The switch", right_caption="The far end of the hall, 100 m of cable away",
    kind_labels={"switch": "switch", "rack": "rack of servers", "tray": "cable tray", "reach": "a distance, not a part", "ledger": "a count, not a part", "module": "the module"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Computers in a hall are plugged into a box called a switch. Some switches are made for glass cables and have no ordinary network socket. This small module clips into such a switch and gives it one. A server that "
               "knows only copper can then be connected, and nobody has to buy a second switch. There is one catch. The socket looks like any other, but at full speed it is made for 30 metres of cable. The sockets built into "
               "switches are made for 100. Plug in a longer cable and it still clicks, but the full speed is no longer promised.",
        plain="A clip-in module that gives a fibre switch a copper network socket. It carries full speed over 30 metres of cable. A socket built into a switch does it over 100, and the two look the same.",
        standard="A 10GBASE-T transceiver goes into an SFP+ cage and offers a copper socket at the front. It lets servers with copper ports use a fibre switch. At 10 Gb/s it is specified for 30 m of Cat 6A cable. A built-in "
                 "socket does 100 m. Beyond 30 m Dell's sheet promises 1 Gb/s, and nothing on the plug tells the difference.",
        technical="SFP+ 1/10GBASE-T, rate-adaptive, RJ45. 30 m at 10G on Cat 6A, 100 m at 1G, 2.4 W. The number per switch may be limited by power, and the list of supported switches should be checked.",
        expert="SFP+ 10GBASE-T: 30 m at 10G, 100 m at 1G, 2.4 W. Check the switch's support list and module count."),
    stats=[Stat(label="Reach at 10 Gb/s", value="30 m on Cat 6A"), Stat(label="Reach at 1 Gb/s", value="100 m"), Stat(label="Power", value="2.4 W"), Stat(label="Price", value="$1,019"),
           Stat(label="Speeds on the cable", value="10, 5, 2.5, 1 and 0.1 Gb/s"), Stat(label="How many fit in a switch", value="Limited, and Dell gives no number")],
)
