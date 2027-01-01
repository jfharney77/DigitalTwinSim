"""A corridor cut open: the cabinet at the left, the small switch in the middle, its devices at the right.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_FEED = dict(novice="One of the two sockets on the side of the network. A cable from the cabinet goes in here, and it brings data and power at once.",
             standard="One of two network ports that take power. Each accepts a feed of 60 W from the switch above.",
             expert="Uplink port, 1GbE, PD side, 60 W.")

REGIONS = [
    _r("wall-power", "feed", "Mains power", (2, 2, 17, 8), dict(
        novice="The wall socket in the cabinet. Everything on this page lives off it in the end.",
        standard="The mains supply of the cabinet. All the power on the map comes from here.", expert="Cabinet mains. Single point of failure for the edge.")),
    _r("big-switch", "switch", "The big switch in the cabinet", (2, 15, 17, 42), dict(
        novice="The main switch of the building. It sends data down its cables, and on some of its sockets also power. For this it has to be one with strong sockets, of 60 watts each.",
        standard="The switch above. It has to give 60 W on a port, twice what a common PoE+ port gives.", expert="Upstream PSE, 60 W ports. Not the N1108EP-ON itself.")),
    _r("small-switch", "chassis", "N1108EP-ON, on the wall at the end of the corridor", (30, 2, 53, 44), dict(
        novice="The small switch this page is about. It is half as wide as a usual one, has no fan and makes no sound. It has no power cord unless you give it one.",
        standard="The N1108EP-ON: eight ports that give power, two that take it, two slots for fiber, half a rack wide, no fan.", expert="N1108EP-ON, half-width 1U, fanless.")),
    _r("feed-1", "port", "Port 9 takes power", (31.5, 7, 12, 17.5), _FEED, parent="small-switch"),
    _r("feed-2", "port", "Port 10 takes power", (31.5, 27, 12, 17.5), _FEED, parent="small-switch"),
    _r("power", "energy", "Where the watts go", (48, 7, 18, 37.5), dict(
        novice="The watts that reach the switch, stacked in one bar with room for two cables. Yellow runs the switch itself, blue goes on to its devices, green arrives and isn't used. The empty part is what "
               "a second cable could still bring. A dashed box is a device that wants power and gets none.",
        standard="One bar for the 120 W that two cables can bring. Yellow is the switch itself, blue its devices, green arrives and is not handed on. One line shows where the first cable ends, the other how far the "
                 "devices may go. A dashed box is a device that does not fit.",
        expert="Budget bar, 0 to 120 W: base load, PoE load, headroom. Marks: first feed, PoE budget. Dashed: denied load."), parent="small-switch"),
    _r("outlets", "outlet", "8 outlets", (70.5, 7, 11, 37.5), dict(
        novice="Eight sockets for devices. Each can send data and power, as long as there is power left to give.",
        standard="Eight 1 Gb/s ports that give up to 30 W each, within what the feeds leave for them.", expert="8 × 1GbE PoE+, shared budget."), parent="small-switch", grid=[1, 8]),
    _r("radio", "device", "Radio", (88, 2, 10, 13), dict(
        novice="A box on the ceiling that makes the wireless network for telephones and laptops. It takes 18 watts here.",
        standard="A wireless access point, 18 W in this example.", expert="AP, 18 W, illustrative.")),
    _r("phone", "device", "Telephone", (88, 17.5, 10, 13), dict(
        novice="A telephone that gets its power through the network cable, 7 watts here. When the switch is dark, it is dead.",
        standard="A desk telephone, 7 W in this example.", expert="VoIP phone, 7 W, illustrative.")),
    _r("camera", "device", "Camera", (88, 33, 10, 13), dict(
        novice="A camera on the ceiling. It takes 12 watts here, and with one cable there is nothing left for it.",
        standard="A camera, 12 W in this example. It is the third device, and the one that doesn't fit on one feed.", expert="IP camera, 12 W, illustrative.")),
    _r("adapter", "adapter", "Its own power adapter", (30, 49.5, 25, 7.5), dict(
        novice="A power brick like that of a laptop. The switch can use it wherever there is a wall socket. Then it has far more to give, and it goes on when the cabinet fails.",
        standard="The external 280 W adapter. With it the switch hands on up to 137 W by the spec sheets, or 123 by the setup guide, and it covers for the cables.",
        expert="280 W external PSU, 54 V. 137 W budget (setup guide: 123). Redundant with PoE feed.")),
    _r("socket", "feed", "Wall socket out here", (58, 49.5, 25, 7.5), dict(
        novice="There isn't one at this end of the corridor. That is the reason for buying this switch.",
        standard="No socket at this end. With one, the adapter would be the simpler way.", expert="No mains at the edge.")),
]

ANATOMY = IdeaAnatomy(
    id="n1108ep", name="PowerSwitch N1108EP-ON", tagline="A small network switch that can live off its network cable",
    height=59, left_caption="The cabinet", right_caption="The far end of the corridor",
    kind_labels={"feed": "wall sockets", "switch": "the big switch", "chassis": "the small switch", "port": "ports that take power", "energy": "the watts",
                 "outlet": "ports that give power", "device": "devices", "adapter": "power adapter"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a small network switch: a box that lets several devices share one connection. A usual one needs a wall socket. This one can take its power out of the network cable "
               "that comes down from the big switch in the cabinet, and then pass some of it on to a telephone, a radio or a camera. So it can hang where there is no socket at all. "
               "It needs a good part of the power for itself, though, and when the cabinet goes dark, so does everything that hangs on it.",
        plain="A small switch that needs no wall socket. It takes power from its network cable and passes some on to other devices. If the big switch goes dark, everything behind it does too.",
        standard="The PowerSwitch N1108EP-ON is a switch with eight ports, and it can run without a power cord. A cable from the switch above brings 60 W. It uses 19.5 W itself and hands on 25. A "
                 "second cable lifts that to 75 W. The price is that it lives and dies with the switch above, unless its own adapter is plugged in.",
        technical="8 × 1GbE PoE+, 2 × 1GbE uplinks that act as PD at 60 W each, 2 × SFP. Device budget 25, 75 or 137 W with one feed, two feeds or the 280 W adapter. Base load 19.51 W.",
        expert="PoE pass-through edge switch: 25/75/137 W budget, 19.5 W base, fate shared with the upstream PSE."),
    stats=[Stat(label="Ports for devices", value="8 at 1 Gb/s, up to 30 W each"), Stat(label="Ports that take power", value="2, of 60 W each"), Stat(label="Uses itself", value="up to 19.51 W"),
           Stat(label="For devices, one cable", value="25 W"), Stat(label="For devices, two cables", value="75 W"), Stat(label="With the adapter", value="137 W, or 123 in the setup guide"),
           Stat(label="Fans", value="none")],
)
