"""Four servers in the middle, a switch on either side, and a cable with one thick plug from each.

Yellow is the cable to switch A, blue the cable to switch B, orange whatever is broken or pulled.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import ENDS, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_WIRE = dict(
    novice="One of the four thin wires with the thin plug at its end. It carries one server's data and nobody else's. It can't be taken off the thick plug.",
    standard="One of the cable's four thin ends, a plug called SFP28, with its wire. It carries 25 Gb/s for one server and is fixed to the thick plug.",
    expert="One SFP28 leg, 25G. Not separable from the QSFP28 end.")
_SERVER = dict(
    novice="A server, a computer that works for others. It is on the network as long as at least one of its two sockets has a working link.",
    standard="A server with a network card of two 25 Gb/s sockets. One working link is enough to keep it on the network.",
    expert="Host with a dual-port 25G NIC.")
_PLUG = dict(
    novice="The thick plug at the switch. All four wires end in it. Pull it and four links are gone together.",
    standard="The thick end of the cable, a plug called QSFP28, in one 100 Gb/s port. All four links pass through it.",
    expert="QSFP28 end: the shared failure point of four links.")


def _column(prefix: str, kind: str, name: str, x: float, w: float, desc: dict[str, str]) -> list[IdeaRegion]:
    return [_r(f"{prefix}{i + 1}", kind, f"{name}{i + 1}", (x, round(3.8 + 9 * i, 2), w, 7.4), desc) for i in range(ENDS)]


REGIONS = [
    _r("switch-a", "exchange", "Switch A", (2, 2, 11, 38), dict(
        novice="The box that joins the servers to one another and to the rest of the building. Its big port has been told to act as four small ones.",
        standard="A network switch with a 100 Gb/s port that is set to work as four ports of 25 Gb/s, each with a name of its own.",
        expert="ToR switch A, port in 4x25G mode.")),
    _r("plug-a", "plug", "Thick plug A", (17, 2, 8, 38), _PLUG),
    *_column("wire-a", "strand", "Wire A", 29, 12, _WIRE),
    *_column("server-", "machine", "Server ", 45, 10, _SERVER),
    *_column("wire-b", "strand", "Wire B", 59, 12, _WIRE),
    _r("plug-b", "plug", "Thick plug B", (75, 2, 8, 38), _PLUG),
    _r("switch-b", "exchange", "Switch B", (87, 2, 11, 38), dict(
        novice="A second switch. It isn't there at first. Its only purpose here is that the servers have another way out.",
        standard="A second switch, added later, so that no server depends on one plug or one switch.",
        expert="ToR switch B, for dual homing.")),
    _r("shelf", "shelf", "Spare cable", (2, 44, 23, 9.5), dict(
        novice="A new cable of the same kind, ready for the day when one is needed. The wires can't be repaired, so the only repair is a new cable.",
        standard="A whole spare cable. Single wires can't be replaced.",
        expert="Spare assembly; no per-leg repair.")),
    _r("online", "count", "Servers on the network", (29, 44, 42, 9.5), dict(
        novice="How many of the four servers can be reached. This is a count and not a part.",
        standard="The servers that have at least one working link. A count, drawn here.",
        expert="Hosts with one or more links up."), gauge="right"),
    _r("blameless", "count", "Off with nothing wrong", (75, 44, 23, 9.5), dict(
        novice="Servers that can't be reached although their own wire was fine. They are off only because they share a plug with the damaged one. A count, not a part.",
        standard="Servers that are off although their own link was sound. This count is what the shared plug costs.",
        expert="Collateral outages.")),
]

ANATOMY = IdeaAnatomy(
    id="breakout-100-25", name="Dell 100GbE to 4x25GbE breakout cable", tagline="A cable with one thick plug for a switch and four thin ones for four servers",
    height=55.5, left_caption="First switch", right_caption="Second switch",
    kind_labels={"exchange": "switches", "plug": "thick plugs", "strand": "wires with thin plugs", "machine": "servers", "shelf": "spare cable", "count": "counts, not parts"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a cable for a rack of servers. At one end is a thick plug for the network switch, the box that joins the servers. At the other end are four thin plugs, one for each of "
               "four servers. Every server gets a link of its own and notices nothing of the others. It saves sockets, plugs and money. But the four wires are fixed to the thick plug. If one is "
               "damaged the whole cable must be changed, and for that time all four servers are cut off.",
        plain="One thick plug at the switch, four thin ones at four servers. Each server has its own link. If one wire breaks, the whole cable has to be changed, and all four servers lose "
              "their link.",
        standard="This cable splits one 100 Gb/s switch port into four links of 25 Gb/s. Each has its own name and settings, and no speed is lost. What the four share is the plug. One damaged wire "
                 "means a new cable, and four servers are off while it is changed. A second cable to a second switch prevents that, at twice the cost.",
        technical="QSFP28 to 4 x SFP28, passive copper at 2 or 3 m or active optical at 10 m. The logical ports are independent, but the assembly is one replaceable part, so a fault on one leg "
                  "takes four links in the repair. Dual-home to a second switch.",
        expert="4 x 25G breakout: independent interfaces, one FRU. Repair blast radius of four; dual-home it."),
    stats=[Stat(label="Ends", value="1 of 100 Gb/s, 4 of 25 Gb/s"), Stat(label="Copper", value="2 m, $459.00"), Stat(label="Optical", value="10 m, $1,407.60"),
           Stat(label="For each server", value="$114.75 in copper"), Stat(label="Port setting", value="4x25G, one speed for all"), Stat(label="Repair", value="the whole cable")],
)
