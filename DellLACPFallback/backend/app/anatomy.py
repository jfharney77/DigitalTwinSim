"""Two servers drawn large, four ports of the switch, and the shelf with the systems behind it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _server(name: str, title: str, y: float, first: str, second: str, desc: dict[str, str], where: dict[str, str]) -> list[IdeaRegion]:
    """A server with its two sockets, and the two ports of the switch across from them."""
    asks = dict(
        novice=f"The socket by which this server asks for a system. {where['novice']}",
        standard=f"The network port that this server starts from. {where['standard']}",
        expert=f"PXE-enabled NIC port. {where['expert']}")
    quiet = dict(
        novice=f"The other socket of the {name} server. A new server doesn't ask by this one. It is used once the system is there.",
        standard=f"The second network port of the {name} server. It is silent until the system runs.",
        expert=f"Second NIC port, {name} unit; idle until the OS bond is up.")
    ports = {
        "a": dict(novice=f"The port of the {name} server's pair that has the lower number at first. After 15 seconds of silence the switch opens this one. When it turns blue, it is open and nobody uses it.",
                  standard=f"The {name} server's port with the lower priority number at the start. Fallback opens it first. Blue means open and unused.",
                  expert=f"Lowest-priority member of the {name} group: the fallback candidate."),
        "b": dict(novice=f"The other port of the {name} server's pair. It stays shut until the server speaks, or until somebody gives it the lower number.",
                  standard=f"The {name} server's other port. It stays shut until LACP comes, or until it gets the lower number and the links have gone down once.",
                  expert=f"The other member of the {name} group; standby in fallback.")}
    out = [_r(name, "box", title, (2, y, 21, 23), desc)]
    for i, (port, socket) in enumerate((("a", first), ("b", second))):
        out.append(_r(f"{name}-{port}", "socket", socket, (4, y + 4 + 9.5 * i, 17, 8), asks if socket == "Socket 1" else quiet, parent=name))
        out.append(_r(f"{name}-port-{port}", "port", f"Port {port.upper()}", (32, y + 4 + 9.5 * i, 15, 8), ports[port]))
    return out


REGIONS = [
    *_server("planned", "Cabled as planned", 2, "Socket 1", "Socket 2", dict(
        novice="One of the 37 servers whose cables are in the right place. Socket 1 leads to port A.",
        standard="Stands for the 37 servers cabled as planned: socket 1 to port A, socket 2 to port B.",
        expert="Representative of 37: NIC 1 to the elected member."),
        dict(novice="Here it leads to port A, which the switch opens first.", standard="Here it leads to port A.", expert="Cabled to member A.")),
    *_server("swapped", "Cables swapped", 29, "Socket 2", "Socket 1", dict(
        novice="One of the three servers whose cables were plugged in the wrong way round. Socket 1 leads to port B. Nothing is broken, and nobody would notice once the system runs.",
        standard="Stands for the three servers with swapped cables: socket 1 leads to port B. With a system running it makes no difference.",
        expert="Representative of 3: NIC 1 to the non-elected member. Harmless once LACP is up."),
        dict(novice="Here it leads to port B, which stays shut.", standard="Here it leads to port B.", expert="Cabled to member B.")),
    _r("shelf", "library", "The shelf with the systems", (56, 2, 13, 50), dict(
        novice="A computer in the network that has a ready-made system for each new server. It is behind the switch, so a server has to get through the switch to reach it.",
        standard="The install server that hands out systems over the network. It is reached only through the switch.",
        expert="DHCP and PXE install server.")),
    _r("timer", "clock", "The switch's timer", (75, 2, 10.5, 22), dict(
        novice="A clock inside the switch. It starts when the cables come up and runs for 15 seconds. If no LACP has been heard by then, the switch makes its exception.",
        standard="The fallback timer in the switch's software, 15 seconds unless something else is set. It doesn't start again while a cable of the pair is still up.",
        expert="Fallback timeout, default 15 s. Not rearmed until all members go down."), gauge="up"),
    _r("heard", "clock", "LACP heard from", (87.5, 2, 10.5, 22), dict(
        novice="How many of the 40 servers have spoken the language that the switch wants to hear.",
        standard="Drawn here as a counter: how many servers the switch has heard LACP from.",
        expert="Port channels receiving LACPDUs.")),
    _r("all-servers", "room", "All 40 servers", (75, 28, 23, 24), dict(
        novice="One square for each server in the room. Orange has no way in. Yellow is in by one cable. Green is in by both.",
        standard="Drawn here, not a part: one square for each server. Orange has no way in, yellow is in by one cable, green by both.",
        expert="Fleet state: stranded orange, fallback yellow, bundled green."), grid=[8, 5]),
]

ANATOMY = IdeaAnatomy(
    id="lacp-fallback", name="PowerSwitch LACP fallback", tagline="An exception in the switch for servers that have no system yet",
    height=54, left_caption="New servers", right_caption="What the switch knows",
    kind_labels={"box": "servers", "socket": "network sockets of a server", "port": "ports of the switch", "library": "install server", "clock": "inside the switch", "room": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many servers have two cables to the network that work together as one. The switch at the other end opens such a pair only when the server sends the right messages. A new server "
               "can't, because the program for it comes with the operating system, and it wants to fetch that system through the same cable. So the switch waits 15 seconds and then opens one of the "
               "two cables anyway. It takes the one with the lower number, and it takes it only once. If the server is asking by the other cable, it waits until somebody comes.",
        plain="A new server can't yet speak LACP, the language that a switch wants to hear before it opens a joined pair of cables. After 15 seconds the switch opens one of the two anyway. If it is "
              "the wrong one, the server is stuck until somebody helps.",
        standard="A PowerSwitch with OS10 opens a joined pair of cables only when it hears LACP. A server that installs itself over the network can't send any. LACP fallback opens one port of the "
                 "pair after 15 seconds of silence and goes back to the ordinary rule when LACP arrives. The port with the lowest priority number is chosen, once, and the switch doesn't try the other.",
        technical="LACP fallback on OS10: default timeout 15 s, election by lowest port priority, then lowest interface name, in VLT the lower system MAC. No new election until all members have "
                  "been down. Reverts on the first LACPDU. LACP individual, from 10.5.3.0, is the alternative.",
        expert="One member active after 15 s without LACPDUs, elected once per link cycle. Cable the PXE NIC to it, or use LACP individual."),
    stats=[Stat(label="Wait", value="15 seconds, unless set otherwise"), Stat(label="Ports opened", value="one of the group"), Stat(label="Which one", value="lowest priority number, then lowest name"),
           Stat(label="Chosen again", value="when all cables have been down"), Stat(label="Ends", value="with the first LACP message"), Stat(label="Alternative", value="LACP individual, OS10 10.5.3.0 and later")],
)
