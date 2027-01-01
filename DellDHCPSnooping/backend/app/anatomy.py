"""Computers and a box from home on the left, the switch with its ports, and the real server on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _office_port(n: int, y: float, where: dict[str, str]) -> IdeaRegion:
    return _r(f"port-{n}", "port", f"Port {n}", (52, y, 13, 13 if n == 47 else 12), dict(
        novice=f"A socket of the switch. {where['novice']} If it is green, somebody has marked it as trusted, and answers that come in here are passed on.",
        standard=f"{where['standard']} Green means marked as trusted: answers of a DHCP server that come in here are let through.",
        expert=f"{where['expert']} Trusted when green."), parent="switch")


REGIONS = [
    _r("computers", "pc", "The 40 computers", (2, 2, 26, 22), dict(
        novice="One square for each computer on the floor. Green has an address that works. Orange has a false one, with which nothing can be reached. Dashed has none.",
        standard="Drawn here, one square for each computer: green has a right address, orange a false one, grey none.",
        expert="Client state: good lease, rogue lease, no lease."), grid=[8, 5]),
    _r("box", "rogue", "A small router from home", (2, 28, 26, 24.5), dict(
        novice="A small router that somebody brought along to get more sockets. At home it hands out addresses, and that is what it does here too. It isn't broken, and it isn't a break-in. It is only in the wrong place.",
        standard="A home router that somebody plugged in for more sockets. It hands out addresses, as it does at home, and is often quicker than the real server.",
        expert="Rogue DHCP server, unintentional here. An attacker's would look the same.")),
    _r("switch", "chassis", "The switch", (34, 2, 33, 34), dict(
        novice="The box that connects everything on this floor. It passes on what comes in. With DHCP snooping turned on, it looks at one kind of message, the answers that hand out addresses, and at the port they come in by. "
               "Everything else goes through as before.",
        standard="A PowerSwitch that all cables run to. With DHCP snooping it drops the answers of DHCP servers that come in by an unmarked port. Other traffic isn't touched by it.",
        expert="PowerSwitch with SONiC or OS10. Snooping filters DHCP server messages on untrusted ports only.")),
    _r("port-pcs", "port", "Ports of the computers", (36, 6, 13, 13), dict(
        novice="The sockets for the 40 computers. Nobody marks them, because no computer should be handing out addresses.",
        standard="The ports of the 40 computers. They stay untrusted, since no DHCP server belongs there.",
        expert="Access ports, untrusted.") , parent="switch"),
    _r("port-17", "port", "Port 17", (36, 22, 13, 12), dict(
        novice="The socket into which somebody plugged the router from home. In blue the switch throws away any answer about addresses that comes in here.",
        standard="The port with the box from home on it. Blue means that the switch drops DHCP answers that come in here.",
        expert="Untrusted access port with the rogue behind it."), parent="switch"),
    _office_port(47, 6, dict(novice="The real server was plugged in here at the start.", standard="The port of the real server at the start.", expert="Original server port.")),
    _office_port(48, 22, dict(novice="The real server moves here on Wednesday night.", standard="The port that the real server moves to.", expert="New server port after the move.")),
    _r("office", "source", "The real DHCP server", (74, 2, 24, 34), dict(
        novice="The server in the basement that is meant to hand out the addresses. It knows which are free and which way leads out. It is a little farther away than the small router, and so it is often second.",
        standard="The DHCP server that the network was planned with. It hands out addresses that work and names the right way out.",
        expert="The legitimate DHCP server: correct scope and gateway.")),
    _r("bin", "waste", "Answers the switch threw away", (34, 40, 33, 12.5), dict(
        novice="One small square for each answer that the switch didn't pass on. Orange ones came from the router from home. Green ones came from the real server and would have been right.",
        standard="Drawn here, one square for each answer dropped. Orange came from the box at home, green from the real server.",
        expert="Dropped DHCP server messages: rogue in orange, legitimate in green."), grid=[22, 3]),
    _r("list", "table", "List of who has which address", (74, 40, 24, 12.5), dict(
        novice="A list that the switch keeps once the function is on: which computer got which address, and by which port. Entries can also be written by hand.",
        standard="The list the switch keeps while the function is on: address, computer and port. Entries can also be made by hand.",
        expert="DHCP snooping binding table: MAC, IP, VLAN, interface.")),
]

ANATOMY = IdeaAnatomy(
    id="dhcp-snooping", name="PowerSwitch DHCP snooping", tagline="A rule in the switch about who may hand out addresses",
    height=54.5, left_caption="The floor", right_caption="The basement",
    kind_labels={"pc": "computers", "rogue": "box from home", "chassis": "switch", "port": "ports of the switch", "source": "real server", "waste": "a count, not a part", "table": "list in the switch"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A computer that joins a network asks for an address and believes whoever answers first. If somebody plugs in a small router from home, it answers as well, and half the floor may end up with an address that leads "
               "nowhere. A switch can't tell a good answer from a bad one. But it knows by which socket an answer came. So somebody marks the socket of the real server, and answers from any other socket are thrown away. If the real "
               "server is moved and the mark isn't, its answers are thrown away too.",
        plain="Computers believe the first answer to their question for an address. The switch can be told to let such answers in by one socket only. That stops false ones, and the right ones too if the mark is on the wrong "
              "socket.",
        standard="DHCP snooping is a function of PowerSwitch switches. Once it is on, answers of DHCP servers pass only if they come in by a port marked as trusted. At the start no port is marked. So a false server on any other "
                 "port is silenced at once, and so is the real one until somebody marks its port, or when it moves to another.",
        technical="Per switch and per VLAN. Server-to-client DHCP messages are dropped on untrusted interfaces, and all interfaces are untrusted by default. The MAC address check is on by default. The binding table can take "
                  "static entries.",
        expert="Trust is a property of the port, not of the server. Enable it after marking the server port, and move the mark with the server."),
    stats=[Stat(label="What is filtered", value="answers of DHCP servers, nothing else"), Stat(label="Trusted at the start", value="no port"), Stat(label="Turned on for", value="the switch and each VLAN"),
           Stat(label="Also checked", value="sender against the address inside"), Stat(label="Kept", value="a list of addresses and ports"), Stat(label="Found on", value="Dell's SONiC and OS10")],
)
