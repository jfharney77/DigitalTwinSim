"""Servers, storage and the register between them, drawn as blocks.

The data runs along the top, through the switch. The questions run below it, to
the register. The two ways never meet, and that is the point of the drawing.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("servers", "server", "60 servers", (2, 2, 24, 37), dict(
        novice="Sixty computers, one square each. Blue ones have been told by hand about all the storage they need, yellow ones by the register. Green ones run databases, and "
               "orange ones are looking for their disks in vain.",
        standard="One square for each server. Blue: joined by typed entries. Yellow: joined by the register. Green: the database servers. Orange: asking without an answer. "
                 "Grey: an address is missing.",
        expert="60 hosts. Blue manual, yellow via CDC, green DB zone, orange no log page, grey incomplete."), grid=[6, 10]),
    _r("switch", "switch", "Ordinary network switch", (38, 2, 24, 15), dict(
        novice="The box all the network cables lead to. It passes data on to the right address. It doesn't know which address is a server and which is storage.",
        standard="Ethernet between servers and storage. All data goes this way. The switch knows addresses and nothing about storage.",
        expert="Ethernet SAN fabric, unaware of NVMe.")),
    _r("storage", "storage", "8 storage systems", (74, 2, 24, 37), dict(
        novice="Eight boxes full of drives, one square each. The servers keep their data here. The two green ones will be kept for the databases.",
        standard="One square for each storage system, for example a PowerStore. A system signs in at the register too, so that servers can hear of it.",
        expert="8 NVMe/TCP subsystems, registered with the CDC."), grid=[2, 4]),
    _r("register", "register", "The register", (36, 22, 28, 17), dict(
        novice="A program that works like a reception desk. Everybody who arrives says who they are, and whoever asks is told where to find the others. It runs in a virtual "
               "machine, a computer made of software, and no data passes through it.",
        standard="A program in a virtual machine at the side of the data path. It keeps the names, answers each server with a list, and calls when the list changes.",
        expert="SFSS instance as centralized discovery controller, out of band.")),
    _r("signed-in", "card-index", "Signed in", (37, 26, 8, 12), dict(
        novice="The card index at the desk, with one card for every server and every storage system that has said hello.",
        standard="Every server and system that has signed in. The base licence allows 48.",
        expert="Registered end points; base licence 48."), parent="register"),
    _r("groups", "card-index", "Groups", (46, 26, 8, 12), dict(
        novice="Notes on who should hear about what. A server is only told about storage that is in a group with it.",
        standard="Which servers are told of which systems. Dell calls a group a zone. It decides what is said and stops nobody.",
        expert="Zone groups, soft zoning."), parent="register"),
    _r("calls", "card-index", "Calls", (55, 26, 8, 12), dict(
        novice="When something new arrives, the register calls the servers it concerns, and they come and ask for a new list.",
        standard="A notice to servers and storage that something has changed. The server then fetches its list again.",
        expert="Asynchronous event notifications."), parent="register"),
    _r("one-list", "paper", "One ordinary server's list", (2, 43, 24, 10), dict(
        novice="The list that one of the ordinary servers holds, with room for eight addresses. A coloured square is an address it has been told.",
        standard="What one ordinary server knows: eight places, coloured where it has the address.",
        expert="Discovery log of one non-DB host."), grid=[8, 1]),
    _r("typed", "paper", "Entries typed by hand", (30, 43, 18, 10), dict(
        novice="A count kept for this drawing and no part of the product. It fills up as a person types one address after another, 480 if every server is to know every system.",
        standard="Drawn here to keep count, and no part of the product: one entry for each server and each system, 480 in all.",
        expert="Counter: manual discovery entries, 480 max."), gauge="right"),
    _r("second-register", "spare", "The other network's register", (52, 43, 18, 10), dict(
        novice="Careful companies build two separate networks, so that one can fail. Each has a register of its own. The two don't know each other, and neither can take over for "
               "the other.",
        standard="The second network has its own register. Dell's guide says the two are not kept in step and do not stand in for each other.",
        expert="SAN B instance: no sync, no failover.")),
    _r("guest-list", "lock", "Storage's own guest list", (74, 43, 24, 10), dict(
        novice="Each storage system keeps a list of the servers it lets in. This is the real lock on the door, and somebody still has to keep it up to date.",
        standard="Each storage system decides for itself which servers may use its disks. This is the only lock in the picture, and it is kept on the storage system.",
        expert="Host access on the array, the actual access control.")),
]

ANATOMY = IdeaAnatomy(
    id="sfss", name="SmartFabric Storage Software", tagline="A register that tells servers on an ordinary network where their storage is",
    height=55, left_caption="Those who ask", right_caption="Those who are asked for",
    kind_labels={"server": "servers", "switch": "network", "storage": "storage systems", "register": "the register", "card-index": "what it keeps", "paper": "lists and entries",
                 "spare": "second network", "lock": "the lock"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many servers keep their data in a separate box, a storage system, and reach it over the ordinary network. To do that a server must know the box's address, and the "
               "network can't tell it. Somebody has to type each address into each server. With sixty servers and eight boxes that is 480 times. This program is a "
               "reception desk for them all. Everyone signs in once, and every server asks the desk for its own list. The desk only gives out addresses. The lock is still on "
               "the storage system's door.",
        plain="A program that works like a reception desk for servers and storage on an ordinary network. Everyone signs in, and each server gets a list of the storage meant for it. "
              "That replaces 480 typed entries in this example. It gives out addresses and locks no doors.",
        standard="SmartFabric Storage Software is a register for storage over Ethernet. Servers and storage systems find it and sign in, and each server asks once and gets the "
                 "addresses meant for it. Sixty servers and eight systems need 480 typed entries without it. It hides systems from servers and does not guard them, and while it "
                 "is off a server that starts has nobody to ask.",
        technical="Centralized discovery controller for NVMe/TCP. Registration, per-host log pages and change notices replace host-by-subsystem entries. Zoning is soft, instances for "
                  "SAN A and B are independent, and the data path does not include it.",
        expert="SFSS, a CDC for NVMe/TCP: mDNS, registration, soft zoning, AENs, out of band. One instance per SAN, no failover."),
    stats=[Stat(label="What it is", value="A program in a virtual machine"), Stat(label="Systems told to one server", value="Up to 16"),
           Stat(label="Servers on one storage port", value="Up to 64"), Stat(label="Base licence", value="48 end points"),
           Stat(label="Registers", value="One for each network"), Stat(label="Data through it", value="None")],
)
