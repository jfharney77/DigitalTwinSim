"""A server with four partitions, the two sides of one cable, and the switch at its other end."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PARTITIONS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_TRAFFIC = {
    "move": ("Moving a guest", dict(
        novice="A guest is a whole computer that runs inside a server as a program. It can be moved to another server while it works. Then everything in its memory has to go through the cable, as fast as it will go.",
        standard="A virtual machine on its way from one server to another. Its whole memory crosses the cable, in many streams, and it takes as much as it gets. The number is Gb/s.",
        expert="vMotion or live migration, multi-stream.")),
    "disks": ("The disks", dict(
        novice="The server keeps its data in a storage box somewhere else in the building, so reading and writing go through the cable too. Everything in the server waits for it. Orange means that it gets too little.",
        standard="Storage over the network. It needs 1 Gb/s here, and everything on the server waits when it gets less. Orange means too little. The number is Gb/s.",
        expert="iSCSI or NFS. 1 Gb/s demand.")),
    "guests": ("The guests' own work", dict(
        novice="What the computers inside this server say to the people who use them: web pages, mail, orders.",
        standard="The ordinary traffic of the virtual machines with their users. It needs 1 Gb/s here.",
        expert="VM traffic, 1 Gb/s.")),
    "care": ("Care of the server", dict(
        novice="What the people who look after the server do from afar, along with updates and nightly copies.",
        standard="Management, updates and backups. It needs 1 Gb/s here.",
        expert="Management and backup, 1 Gb/s.")),
}
_GATE = dict(novice="One of the four network cards that the real card pretends to be. It has two numbers, what it may always have and what it may have at most. It is a gate for what goes out. What comes in passes it without being "
                    "asked anything.",
             standard="One of the card's four partitions. To the operating system it is a network card of its own. The reading shows its guaranteed share and its upper limit, and both count for sending.",
             expert="PCI function with min and max TX bandwidth.")

REGIONS = [
    *[_r(k, "traffic", label, (2, 2 + 13 * i, 15, 11), desc) for i, (k, (label, desc)) in enumerate(_TRAFFIC.items())],
    *[_r(f"gate-{i + 1}", "gate", f"Partition {i + 1}", (21.5, 2 + 13 * i, 14, 11), _GATE) for i in range(PARTITIONS)],
    _r("plug", "plug", "The one plug", (40, 2, 6, 50), dict(
        novice="The only socket of the network card that is used here. All four partitions go through it, so they also share its bad days. If somebody pulls this cable, all four are gone at once.",
        standard="The one physical port behind the four partitions. Whatever happens to its cable happens to all four, so two of them must not be joined as a spare for each other.",
        expert="Physical port. Shared fate for all partitions: never team two of them.")),
    _r("road-out", "road", "Going out, 10 Gb/s", (50.5, 2, 21.5, 24), dict(
        novice="One side of the cable, for everything that leaves our server. Twenty squares, each worth half a gigabit in every second. Yellow is the move, blue the three others, dark is unused.",
        standard="The sending side of the cable: twenty squares of 0.5 Gb/s. Yellow is the move, blue the three others together, dark is unused.",
        expert="TX, 20 × 0.5 Gb/s."), grid=[5, 4]),
    _r("road-in", "road", "Coming in, 10 Gb/s", (50.5, 28, 21.5, 24), dict(
        novice="The other side of the same cable, for everything that arrives. It is just as wide. Our card has no gate at its beginning, because its beginning is at the switch.",
        standard="The receiving side of the same cable, also 10 Gb/s. It begins at the switch, so only the switch, or whoever sends, can decide what gets onto it.",
        expert="RX, 20 × 0.5 Gb/s. Shaped by the far end or not at all."), grid=[5, 4]),
    _r("switch-in", "far-end", "Switch, from our server", (76.5, 2, 9, 24), dict(
        novice="The switch is the box at the other end of the cable. Here it takes what our server sends and passes it on.",
        standard="The switch port at the other end of the cable, in the direction that leaves our server.",
        expert="ToR port, ingress.")),
    _r("switch-out", "far-end", "Switch, to our server", (76.5, 28, 9, 24), dict(
        novice="Here begins the side of the cable that leads to us. This is the place for a gate that protects our disks. As long as nobody sets a rule here, everything goes through as it comes.",
        standard="The same switch port in the other direction. A limit for what comes to our server has its place here. Unless somebody sets one, there is none.",
        expert="ToR port, egress queue: where inbound limits belong.")),
    _r("other-server", "neighbor", "Another server", (90, 2, 8, 50), dict(
        novice="A server like ours. Guests are moved to it, and it moves guests to us. It has rules of its own on its own card.",
        standard="Another server of the same kind. Until Thursday guests go there, and on Friday one comes from there. A limit on its card would also protect us.",
        expert="Peer host. Its max TX is the alternative control.")),
]

ANATOMY = IdeaAnatomy(
    id="nic-partitioning", name="PowerEdge NIC partitioning", tagline="A network card that pretends to be four, with a share of the cable for each",
    height=53, left_caption="Our server", right_caption="The other end of the cable",
    kind_labels={"traffic": "what wants to use the cable", "gate": "the card's partitions", "plug": "the real port", "road": "the two sides of one cable", "far-end": "the switch", "neighbor": "another server"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server sends many things through one network cable, and a large one can push the small ones aside. So some network cards can be divided. The server then sees four cards, and each has a share of the cable that nobody "
               "can take from it. It works well, and it is easy to believe that the cable has now been divided. But a card can only hold back what it sends itself. What another server sends here has already been sent when it "
               "arrives, and then the disks have to wait as if there had never been a rule. That rule would have to stand in the switch at the other end, or at the server that sends.",
        plain="A network card can pretend to be four and give each a share of the cable, so that a large job can't push the small ones aside. The shares hold for what the server sends. For what it receives, only the switch or the "
              "sender can make a rule.",
        standard="NIC partitioning divides one port of a server into four partitions, each with a guaranteed share and an upper limit. Moving a large guest away then no longer takes the disks' part of the cable. Both numbers are "
                 "rules for sending. When another server moves a guest here, 9 of the 10 Gb/s are taken again in this example, and the limit that would help has its place in the switch or at the sender.",
        technical="NPAR presents a port as several PCI functions with minimum and maximum transmit bandwidth. Minimums add to 100%, maximums are independent, and unused share is lent if the maximum allows. Receive bandwidth isn't "
                  "shaped. Inbound contention is handled at the switch's egress queue or by maximums on the sending hosts.",
        expert="Per-function min and max TX on one port. RX unshaped: put the inbound limit on the ToR or on every sender."),
    stats=[Stat(label="Partitions on a port", value="up to 4 here, depending on the card"), Stat(label="Guaranteed shares", value="1 to 97% each, 100% together"), Stat(label="Upper limits", value="each for itself"),
           Stat(label="Direction", value="sending only"), Stat(label="Teams", value="not between partitions of one port"), Stat(label="In this story", value="10 Gb/s, four kinds of traffic")],
)
