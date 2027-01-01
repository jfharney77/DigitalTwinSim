"""Two racks side by side, one switch at the top of the left one, and an empty place in the right one."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("rack-left", "cabinet", "Left rack", (2, 2, 33, 52), dict(
        novice="A tall steel cabinet full of servers. The switch is mounted at the top, so that the cables are short.",
        standard="A rack with 20 servers and the S5296F-ON at its top.", expert="Rack A, switch at the top.")),
    _r("fast-ports", "uplink", "8 fast ports, the way out", (4, 6, 29, 8.5), dict(
        novice="Eight larger sockets on the switch. Whatever goes from these racks to the rest of the company or to the internet goes through them.",
        standard="Eight ports of 100 Gb/s. They lead to the rest of the network, and on a pair some of them tie the two switches together.",
        expert="8 × 100GbE QSFP28: uplinks, and the peer link on a VLT pair."), parent="rack-left", grid=[8, 1]),
    _r("ports", "ports", "The switch's 96 ports", (4, 16.5, 29, 14.5), dict(
        novice="The sockets that servers are plugged into. Yellow ones carry a cable to the left rack, blue ones a cable to the right rack, and dark ones carry nothing.",
        standard="96 ports of 25 Gb/s. Yellow is in use by the left rack, blue by the right one, dark is silent. When the switch restarts, all of them are.",
        expert="96 × 25GbE SFP28. Yellow rack A, blue rack B."), parent="rack-left", grid=[24, 4]),
    _r("servers-left", "machines", "20 servers", (4, 37, 29, 15), dict(
        novice="The computers of the left rack. Each has two network cables. If both end in the same switch, that switch can still take the server off the network by itself.",
        standard="20 servers with two 25 Gb/s cables each. Orange means that a server can't be reached.",
        expert="20 dual-attached hosts, rack A."), parent="rack-left", grid=[10, 2]),
    _r("outside", "beyond", "The rest of the network", (41, 6, 18, 8.5), dict(
        novice="Everything that isn't in these two racks: other halls, offices, the internet.",
        standard="The next layer of switches and whatever lies behind it.", expert="Spine or core.")),
    _r("over-the-top", "cables", "Cables over the top", (41, 19.5, 18, 8.5), dict(
        novice="A bundle of cables that runs from one rack to the other, above the servers. Without it the switch could serve only its own rack.",
        standard="The cables between the racks. With one switch, both cables of every server on the right run through here. With a pair, one cable of every server crosses over.",
        expert="Inter-rack cabling: DAC if short enough, AOC or optics otherwise.")),
    _r("software", "event", "New software", (41, 36, 18, 7.5), dict(
        novice="A switch is a computer too, and now and then its software has to be renewed. It then restarts and does nothing for some minutes. This block is an event and no part.",
        standard="Not a part. It stands for the moment when the switch has to restart for a new version, which happens to every switch some time.",
        expert="NOS upgrade and reload. An event, not hardware.")),
    _r("way-out", "meter", "Gb/s that get out", (41, 46, 18, 8), dict(
        novice="A gauge that is drawn here and is no part. It shows how much of what the servers would like to send fits through the fast sockets.",
        standard="Drawn here, not a part: the traffic that fits through the fast ports, out of what all servers could send at once.",
        expert="Offered against carried, north-south."), gauge="right"),
    _r("rack-right", "cabinet", "Right rack", (65, 2, 33, 52), dict(
        novice="The cabinet next door, with 20 servers of its own.", standard="A second rack with 20 servers. In the first four steps it has no switch.", expert="Rack B.")),
    _r("second-switch", "ports", "Place for a second switch", (67, 6, 29, 25), dict(
        novice="The top of the right rack. As long as one switch serves both racks, this place stays empty. Later a second switch of the same kind goes in here.",
        standard="Empty while one switch serves both racks. Later it holds a second S5296F-ON with 96 ports of its own.",
        expert="Vacant, later the VLT peer."), parent="rack-right", grid=[24, 4]),
    _r("servers-right", "machines", "20 servers next door", (67, 37, 29, 15), dict(
        novice="The computers of the right rack. Nobody works on them in this story, and they lose their network all the same.",
        standard="20 servers that depend on a switch in another rack.", expert="20 dual-attached hosts, rack B."), parent="rack-right", grid=[10, 2]),
]

ANATOMY = IdeaAnatomy(
    id="s5296f", name="PowerSwitch S5296F-ON", tagline="A 2U network switch with 96 ports, enough for two racks of servers",
    height=56, left_caption="The rack with the switch", right_caption="The rack next door",
    kind_labels={"cabinet": "a rack", "uplink": "fast ports", "ports": "ports for servers", "machines": "servers", "beyond": "outside", "cables": "cables between racks",
                 "event": "an event, not a part", "meter": "a gauge, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A network switch is the box that connects the servers in a cabinet with each other and with the world. Most of them have 48 sockets, enough for one cabinet. This one "
               "has 96, so it can serve the cabinet next door too, with cables laid over the top. One box is cheaper to buy and easier to look after than two. But when that one box "
               "restarts, which every switch must do now and then, both cabinets lose their network at the same moment.",
        plain="A network switch with 96 sockets, twice the usual number. It can serve two racks of servers from one box. When it restarts for new software, both racks are cut off. A second "
              "switch, with one cable from every server to each, solves that.",
        standard="The PowerSwitch S5296F-ON is a 2U switch with 96 ports of 25 Gb/s and eight of 100 Gb/s. One of them can serve two racks. The price is a single restart that takes 40 "
                 "servers off the network, and 800 Gb/s for everything that leaves. A pair, with one cable from each server to each switch, restarts without anybody noticing.",
        technical="96 × 25GbE and 8 × 100GbE in 2U, 3:1 when full. One box across two racks makes one failure domain of 40 hosts. A VLT pair, with every host attached to both, "
                  "restarts one at a time.",
        expert="2U, 96 × SFP28 + 8 × QSFP28. Buy two and dual-home both racks, or accept a two-rack failure domain."),
    stats=[Stat(label="Ports for servers", value="96 × 25 Gb/s"), Stat(label="Fast ports", value="8 × 100 Gb/s"), Stat(label="Height", value="2U"),
           Stat(label="Power", value="457 W typical, 893 W at most"), Stat(label="Supplies", value="2 × 1,100 W"), Stat(label="Fans", value="4 modules")],
)
