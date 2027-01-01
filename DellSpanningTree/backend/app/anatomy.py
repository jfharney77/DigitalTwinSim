"""A triangle of three switches, drawn as a ring of six blocks, with the count of the cables in its middle."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _switch(name: str, number: int, place: str, box: tuple[float, float, float, float]) -> IdeaRegion:
    return _r(f"switch-{name.lower()}", "box", f"Switch {name}", box, dict(
        novice=f"One of the three switches. Its number from the factory is shortened to {number} here. {place}",
        standard=f"Switch {name}, with the address shortened to {number} and the priority as delivered. {place}",
        expert=f"Bridge {name}, MAC abbreviated to {number}."))


def _cable(ends: str, box: tuple[float, float, float, float]) -> IdeaRegion:
    a, b = ends
    return _r(f"cable-{ends.lower()}", "wire", f"Cable from {a} to {b}", box, dict(
        novice=f"The thick cable between switch {a} and switch {b}. Yellow: messages cross it. Blue: it is whole and plugged in, and nothing may cross it. Orange: it is torn, or full of messages that go round and round.",
        standard=f"The 100 Gb/s cable between {a} and {b}. Yellow carries traffic, blue is held back though it is whole, orange is torn or flooded.",
        expert=f"100G link {a} to {b}: forwarding, blocking, or down/storming."))


REGIONS = [
    _cable("AB", (2, 2, 20, 11)),
    _switch("A", 20, "It has the lowest number of the three.", (30, 2, 18, 11)),
    _cable("AC", (56, 2, 20, 11)),
    _switch("B", 40, "It has the highest number, so nobody would ever elect it.", (2, 39, 20, 11)),
    _cable("BC", (30, 39, 18, 11)),
    _switch("C", 30, "The old switch is plugged in here later.", (56, 39, 20, 11)),
    _r("old-switch", "box", "Old switch", (84, 39, 14, 11), dict(
        novice="A switch that lay in the storeroom. Somebody plugs it in to try something out. Its number is 10, the lowest of all. Neither its age nor its speed plays a part in the election, only this number.",
        standard="A switch from the storeroom with the address shortened to 10, lower than the others. Only the number counts in the election, not speed or age.",
        expert="Rogue bridge, lowest MAC (10), default priority.")),
    _r("paid", "count", "The 300 Gb/s that were paid for", (20, 18, 38, 16), dict(
        novice="Not a part. Each square is 10 gigabits a second, and each row is one cable. Yellow squares are in use, blue ones are held back, orange ones are lost.",
        standard="Drawn here, not a part: one square for each 10 Gb/s, a row for each cable. Yellow is in use, blue held back, orange lost.",
        expert="Aggregate link capacity by state, 10 Gb/s per cell."), grid=[10, 3]),
    _r("way", "count", "The way from A to B", (74, 18, 24, 16), dict(
        novice="How many cables a message has to take from switch A to switch B. One is the direct way. Two means that it goes through C, and then C's cables carry it as well.",
        standard="Drawn here, not a part: the number of cables between A and B. Two means that the traffic goes through C.",
        expert="Hop count A to B in the active tree.")),
    _r("question", "count", "A question to everybody", (80, 2, 18, 11), dict(
        novice="Some messages are meant for every computer, for example the question who has a certain address. With a tree each computer hears it once. Without one it goes round for ever.",
        standard="A broadcast: a message that every switch passes on by all its other cables. It shows whether the ring is broken.",
        expert="Broadcast frame fate: delivered once, or looping.")),
]

ANATOMY = IdeaAnatomy(
    id="spanning-tree", name="PowerSwitch spanning tree", tagline="A rule by which switches hold one good cable back so that no message goes in circles",
    height=52, left_caption="Three switches in a triangle", right_caption="What comes of it",
    kind_labels={"box": "switches", "wire": "cables", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Three network switches are joined in a ring, so that one cable may break. In a ring, though, a message to everybody would go round for ever. So the switches choose a head among themselves, and each keeps only its shortest "
               "way to the head. The cable that is on nobody's way is held back. It is plugged in and lit and carries nothing, until another one breaks. If nobody has said who should be the head, the lowest number from the factory "
               "decides, and that may belong to an old box that somebody plugged in to try something out.",
        plain="Switches joined in a ring hold one good cable back so that messages don't circle for ever. It opens when another cable breaks. Who is the head decides which cable it is, and unless a person chooses, the lowest factory "
              "number wins.",
        standard="A spanning tree keeps a network of switches free of rings. The switch with the lowest number is elected head, every other one keeps its shortest way there, and the remaining cables are held back until they are needed. On "
                 "Dell's OS10 it is on unless somebody changes it, with a tree for each VLAN. Choose the head yourself, or the factory's numbers will.",
        technical="Root election by lowest bridge ID, priority 32768 by default, then MAC. Non-root bridges keep a root port, each segment a designated port, and the rest block. OS10 defaults to RPVST+. Rapid reconvergence takes "
                  "milliseconds to 6 s.",
        expert="RPVST+ by default on OS10. Lowest bridge ID wins, surplus links block. Pin the root, guard the edges."),
    stats=[Stat(label="On by default", value="yes on OS10, as RPVST+"), Stat(label="Head", value="lowest priority, then lowest address"), Stat(label="Priority as delivered", value="32768"),
           Stat(label="After a clear failure", value="milliseconds"), Stat(label="After other changes", value="up to 6 seconds"), Stat(label="The first version", value="30 to 50 seconds"), Stat(label="To look", value="show spanning-tree active")],
)
