"""The front of a switch with eight ports, and what hangs on them.

Blue lanes go to other switches, yellow ones to small devices, orange ones are blocked.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, LANES, PORTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_PORT = dict(
    novice="One large socket of the switch, with its four lanes. Blue lanes go to other switches, yellow ones to a small device. Orange lanes are blocked: the sleeve shuts them in.",
    standard="A 100 Gb/s port, four lanes of 25 Gb/s. Blue: a link to another switch. Yellow: a small device. Orange: blocked by a sleeve. Empty: free.",
    expert="QSFP28 port, 4 × 25G. Blue uplink, yellow host, orange stranded.")
_DEVICE = dict(
    novice="A device with a small plug that needs one lane. It is nearby, in the same rack.",
    standard="A device in the same rack with a small 25 Gb/s plug, called SFP28. One lane is all it needs.",
    expert="In-rack 25G host, SFP28.")

REGIONS = [
    _r("switch", "chassis", "Front of the switch", (1, 1, 98, 18), dict(
        novice="The box that joins everything together. Real switches have more ports than this one. Eight are enough to see the problem.",
        standard="A small switch, drawn with eight ports. The number is chosen for the story.",
        expert="Illustrative 8 × 100G switch.")),
    *[_r(f"port-{i + 1}", "gate", f"Port {i + 1}", (2.4 + 12.1 * i, 4.6, 10.5, 13), _PORT, grid=[LANES, 1], parent="switch") for i in range(PORTS)],
    _r("other-switches", "peer", "Other switches", (2.4, 24, 46.8, 9.5), dict(
        novice="The rest of the network. Each link to it uses a whole port, all four lanes.",
        standard="Links of 100 Gb/s to other switches. They use every lane of their ports.",
        expert="Uplinks at full port rate.")),
    _r("between", "sleeve", "Between port and device", (50.8, 24, 46.8, 9.5), dict(
        novice="What makes a small plug fit. It is either a sleeve for each device, or one cable with a thick plug and four small ends.",
        standard="Sleeves, $265 each and one to a port, or a split cable at $459 that serves four devices from one port.",
        expert="QSA adapters or a 4x25G breakout cable.")),
    _r("inside", "cutaway", "Inside a sleeve", (2.4, 39, 14.5, 14), dict(
        novice="A look inside a sleeve. Four lanes come in from the port. The yellow one goes through to the small plug. The three orange ones end at a wall.",
        standard="A sleeve cut open. Lane 1 is wired through to the small plug, and the other three are connected to nothing.",
        expert="QSA internals: lane 1 routed, lanes 2 to 4 not connected."), grid=[LANES, 1]),
    _r("ninth", "arrival", "A ninth cable: a new fast server", (18.6, 39, 14.5, 14), dict(
        novice="A new server with a large plug that wants a port of its own. It stands here to show the day when there is none left.",
        standard="A new 100 Gb/s server that needs a whole port.",
        expert="The next 100G host.")),
    _r("ports-free", "count", "Ports still free", (34.8, 39, 14.4, 14), dict(
        novice="Not a part. It counts the ports into which something can still be plugged. A port with a sleeve in it isn't free, even if three of its lanes do nothing.",
        standard="A count, not a part. A port with a sleeve is taken, whatever its lanes do.",
        expert="Free port count."), gauge="right"),
    _r("firewall", "gadget", "Firewall", (50.8, 39, 8.2, 14), dict(
        novice="A box that checks who may enter the network. It is older than the switch and has a small plug.",
        standard="An older firewall with a small 25 Gb/s plug.", expert="Legacy firewall, SFP28.")),
    _r("old-storage", "gadget", "Old storage", (60.45, 39, 8.2, 14), _DEVICE),
    _r("backup-server", "gadget", "Backup server", (70.1, 39, 8.2, 14), _DEVICE),
    _r("test-server", "gadget", "Test server", (79.75, 39, 8.2, 14), _DEVICE),
    _r("far-building", "distant", "Across the road", (89.4, 39, 8.2, 14), dict(
        novice="Another building, much too far away for a split cable. A small module that sends light down a glass fiber can reach it.",
        standard="A building out of reach of any split cable. It needs a small optical module, and so a sleeve.",
        expert="Long-reach 25G endpoint over fiber.")),
]

ANATOMY = IdeaAnatomy(
    id="qsa-adapter", name="Dell QSA adapter", tagline="A sleeve that lets a small network plug into a large port",
    height=54.5, left_caption="Links to other switches", right_caption="Small devices",
    kind_labels={"chassis": "the switch", "gate": "ports, four lanes each", "peer": "other switches", "sleeve": "sleeves or a split cable", "cutaway": "a look inside",
                 "arrival": "waiting for a port", "count": "a count, not a part", "gadget": "small devices nearby", "distant": "a small device far away"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="New network switches have large sockets, and plenty of older devices have small plugs. For 265 dollars Dell sells a metal sleeve that goes into the large socket and takes the small "
               "plug. The device works. What is easy to miss is the other side. A large socket is four lanes side by side. The sleeve uses one and blocks three, and the switch counts the "
               "socket as full. Do that four times on a small switch and half of it is gone, for as much traffic as a single socket could carry.",
        plain="A metal sleeve that makes a small network plug fit a large socket. The socket has four lanes, and the sleeve uses one. The other three can't be used by anything else while it is in.",
        standard="The QSA adapter is a sleeve for the 100 Gb/s ports of a switch. It takes a small plug of 25 Gb/s or less and passes it one of the port's four lanes. The other three stay dark, and "
                 "the port is taken. One old device is worth that. For four devices in one rack, a cable that splits one port into four does the same job and leaves three ports free.",
        technical="A passive QSFP28-to-SFP28 adapter wires lane 1 only. The port is set to a 4x mode, 75 of its 100 Gb/s are stranded, and on some switches a neighboring port goes with it. A 4x25G "
                  "breakout carries four hosts on the same port.",
        expert="QSA28: 1 of 4 lanes, port consumed in 4x mode, neighbor lost on paired port groups. Use breakout for in-rack fours, QSA for single long-reach or odd links."),
    stats=[Stat(label="Price", value="$265"), Stat(label="Lanes used", value="1 of 4"), Stat(label="Speeds it takes", value="25 Gb/s and below"),
           Stat(label="Dell switches listed", value="14"), Stat(label="Split cable, for comparison", value="$459, 2 m, four devices")],
)
