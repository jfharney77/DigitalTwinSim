"""One floor of an office on the left, the switch with its lists in the middle, the network on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PHONES, SOCKETS, STRANGERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("desks", "people", "40 sockets with one computer", (2, 2, 30, 15.5), dict(
        novice="The computers of 40 colleagues, one to a socket. Green ones are on the network. A blue one belongs here and is shut out all the same.",
        standard="Forty computers, each alone on its socket. Green is in. Blue is shut out though it belongs here.",
        expert="40 single-host access ports."), grid=[10, 4]),
    _r("phones", "people", "8 phones, each with a computer", (2, 20, 30, 13), dict(
        novice="At these eight desks the telephone is plugged into the wall, and the computer is plugged into the telephone. The upper row is the phones, the lower row the computers. Each pair shares one socket.",
        standard="Eight desk phones in the upper row, and in the lower row the computer plugged into each. Two devices share one socket.",
        expert="8 IP phones with daisy-chained PCs: two MACs a port."), grid=[PHONES, 2]),
    _r("strangers", "outsider", "4 strange devices", (2, 37.5, 30, 16.5), dict(
        novice="Four devices that nobody in the office knows, on a small box under somebody's desk. They share the socket with the computer that was there before.",
        standard="Four unknown devices on a small unmanaged switch under a desk, at a socket whose own computer had already been heard.",
        expert="Four rogue hosts behind an unmanaged switch on an occupied port."), grid=[STRANGERS, 1]),
    _r("sockets", "lists", "48 sockets of the switch", (45, 2, 23, 35), dict(
        novice="The switch that all the wall sockets lead to, one cell for each. When port security is on, each socket has a short list of the numbers it lets in. The lowest two rows belong partly to the phones.",
        standard="The 48 ports of a PowerSwitch. With port security on, every port learns addresses up to its limit and drops packets from all others.",
        expert="48 access ports with per-port secure MAC tables."), grid=[8, 6]),
    _r("rule", "rule", "The rule", (45, 41, 23, 13), dict(
        novice="What the office has told the switch: how many names fit on each list, or that every device has to prove who it is. Dell's own number is one, and it can be raised up to 4,097.",
        standard="The setting on the ports. One address is Dell's default once it is on, and up to 4,097 can be allowed. The last step uses another check, 802.1X.",
        expert="port-security maximum 1 to 4097, violation protect; 802.1X in the last step.")),
    _r("network", "inside", "The office network", (81, 2, 17, 15), dict(
        novice="Everything behind the switch: files, printers, mail. Whoever is here can talk to the rest. The number says how many devices are in.",
        standard="What lies behind the switch. The number counts every device that gets through, whoever it is.",
        expert="Forwarding hosts past the access layer.")),
    _r("known", "paper", "Names the switch knows", (81, 21, 17, 16), dict(
        novice="A count of all the numbers on all the lists. It can look perfect while one of the numbers is used by the wrong device.",
        standard="How many addresses the switch has learned. It says nothing about who is using them.",
        expert="Secure MAC entries across all ports.")),
    _r("log", "paper", "The log", (81, 41, 17, 13), dict(
        novice="A sheet on which the switch writes a line whenever somebody was refused. If nobody is refused, it writes nothing.",
        standard="The switch writes an entry here for each violation. What the switch takes for right leaves no entry.",
        expert="Port MAC security violation messages.")),
]

ANATOMY = IdeaAnatomy(
    id="port-security", name="PowerSwitch port security", tagline="A list of device addresses at every socket of a network switch",
    height=56, left_caption="Who is plugged in", right_caption="What the switch sees",
    kind_labels={"people": "devices that belong here", "outsider": "devices that don't", "lists": "the switch", "rule": "a setting", "inside": "the network", "paper": "what is written down"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A network switch joins all the computers of an office. Normally it lets in whatever is plugged into the wall. With port security it keeps a short list at every socket. The first device that speaks is written down, and "
               "when the list is full, nobody else is heard. It is cheap, it is built in, and it stops the box that somebody brought from home. But it knows a device only by the number the device says. Whoever says the right number "
               "at the right socket is let in.",
        plain="A switch can remember which device belongs to each wall socket and ignore all others. That stops most strangers. It can't stop one who copies the address of a device that is allowed.",
        standard="Port security is a function of Dell's PowerSwitch network switches. Each port learns a set number of device addresses, one by default, and drops packets from all others. It shuts out devices nobody expected, and also "
                 "computers behind telephones and people who change desks, until the numbers are right. It can't tell a device from another that uses the same address.",
        technical="Per-port secure MAC learning with a limit of 1 to 4,097, off by default on SONiC, with drop and log at the limit. On OS10 a learned address on another secured port is a violation too, and sticky entries survive a "
                  "restart when saved. A spoofed address on its owner's port passes.",
        expert="Port security by MAC count, default 1. Good against rogue switches and stray hosts, blind to spoofing. Use 802.1X for identity."),
    stats=[Stat(label="As delivered", value="off"), Stat(label="Names on a list", value="1 by default, 4,097 at most (SONiC)"), Stat(label="When the list is full", value="others are dropped and logged"),
           Stat(label="Knows a device by", value="the address it says"), Stat(label="On this floor", value=f"{SOCKETS} sockets, {SOCKETS + PHONES} devices, {STRANGERS} strangers")],
)
