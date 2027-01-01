"""A switch as a hall with ten doors, a counter at each, and a small switch on a desk with the wrong cable in it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import EXAMPLE_LIMIT, FACTS, PORTS, QUESTIONS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_PORT = dict(novice="One door of the hall: a socket of the switch with a computer behind it. The ten cells are the ten honest questions that it asks in this second. Green ones are answered, orange ones drown in the noise, and dark ones were "
                    "thrown away by the counter. The number says how many calls the door has let in.",
             standard="One port with a device behind it. Its ten cells are its honest questions of one second: green answered, orange drowned, dark thrown away by the counter. The number is all the calls it let in.",
             expert="Switch port: ten legitimate broadcasts, plus the pps admitted.")
_LAST = dict(novice="The tenth door. Behind it is no computer but a small switch on a desk, and that is where the wrong cable will be. Its cells mean the same as at the other doors.",
             standard="The tenth port, with a small desk switch behind it. This is where the storm comes in. Its cells mean the same as at the other ports.",
             expert="Port to an unmanaged switch, the storm's ingress.")

REGIONS = [
    _r("hall", "hall", "Inside the switch, where every port hears it", (2, 2, 96, 9), dict(
        novice="The middle of the switch. A question that comes in at one door is heard at all the others. The bar shows how loud it is: full means a million calls a second. Every computer has to listen to each of them.",
        standard="What the switch passes on to every port. The bar is full at a million calls a second, and every device has to look at each of them.",
        expert="Flooded broadcast traffic, full scale 1 Mpps."), gauge="right"),
    *[_r(f"port-{p}", "doorway", f"Port {p}", (round(2 + 96 * p / 11 - 3.9, 3), 16, 7.8, 14), _LAST if p == PORTS else _PORT, grid=[5, 2]) for p in range(1, PORTS + 1)],
    _r("limit", "counter", "Storm control at each port", (2, 35, 24, 9), dict(
        novice="The counter at each door, and the number at which it shuts the door for the rest of the second. It only counts. It doesn't know who is calling or why.",
        standard="The limit for each port. What comes in above it within a second is dropped, whoever sent it.",
        expert="storm-control broadcast rate in pps, per interface.")),
    _r("dropped", "counter", "Calls dropped in this second", (29, 35, 24, 9), dict(
        novice="A count of what the counters have thrown away in this second, noise and honest questions together.",
        standard="What the counters have dropped in this second, storm and honest calls together.",
        expert="Packets over threshold, all ports.")),
    _r("spanning-tree", "first-net", "Spanning tree", (56, 35, 18, 9), dict(
        novice="Another function, and the one that is meant to prevent such circles. The switches talk to each other and close one of two ways. A small desk switch often doesn't join in, and then the circle isn't seen. Storm control is the net below "
               "this one.",
        standard="The function that is meant to prevent loops: switches agree to close one of two ways. In this story it doesn't see the loop in the desk switch. Storm control is the second net.",
        expert="STP, the primary loop prevention, blind here to a loop on an unmanaged switch.")),
    _r("desk-switch", "desk", "Small switch on a desk", (80, 35, 18, 9), dict(
        novice="A little box with a few sockets that somebody bought because one socket in the wall wasn't enough. It passes on everything, and it can't notice a circle.",
        standard="A cheap switch under somebody's screen. It repeats everything and has no protection against a loop.",
        expert="Unmanaged switch, no STP.")),
    _r("questions", "count", "Honest questions answered", (2, 49, 72, 9), dict(
        novice="A count, not a part. A hundred honest questions are asked in this second. The bar shows how many of them get an answer.",
        standard="Drawn here, not a part: how many of the hundred honest questions of this second are answered.",
        expert="Legitimate broadcasts served, of 100."), gauge="right"),
    _r("wrong-cable", "desk", "The wrong cable", (80, 49, 18, 9), dict(
        novice="A cable with both ends in the same small switch. What goes out at one end comes in at the other. Nothing on this page takes it out. Somebody has to go there.",
        standard="A cable with both ends in the same switch, which makes the loop. Storm control doesn't find it and doesn't close it.",
        expert="The loop. Persists until someone removes it.")),
]

ANATOMY = IdeaAnatomy(
    id="storm-control", name="PowerSwitch storm control", tagline="A counter at every port of a network switch that stops a flood of calls to everybody",
    height=60, left_caption="Nine quiet desks", right_caption="The desk with the wrong cable",
    kind_labels={"hall": "inside the switch", "doorway": "ports", "counter": "storm control", "first-net": "loop prevention", "desk": "on a desk", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="In a network a computer now and then asks a question to everybody, and the switch passes it to all. If somebody plugs a cable in wrongly, one question can run in a circle and turn into a million a second, and then nobody hears anything "
               "else. Storm control stands at each door with a counter. It lets a set number of calls through each second and drops the rest. So the network lives. But it doesn't know honest questions from repeated ones, it doesn't find the "
               "cable, and a number that is too low does harm on a quiet day.",
        plain="A counter at every port of a switch. When too many calls to everybody come in within a second, it drops the rest. That keeps the network alive when a cable is plugged in wrongly. It doesn't find the cable, and it can't tell which calls "
              "were honest.",
        standard="Storm control limits how many broadcasts per second a port of a switch lets in. A loop can turn one call into a million a second. With a limit of 1,000, Dell's own example, nine of ten ports carry on as if nothing had happened, and "
                 "only the port with the loop loses its honest calls. It neither finds the loop nor hears who is calling, and a limit below the normal day drops honest calls with no storm at all.",
        technical="On OS10, broadcast, multicast and unknown unicast are each limited in packets per second for each interface, and excess is dropped over a one-second window. It is off by default. It contains a loop's damage to the port where it comes in, and "
                  "doesn't detect or break the loop.",
        expert="OS10 storm-control: per-interface pps thresholds for BUM traffic, default off. Limits blast radius, not a loop fix; set it above baseline."),
    stats=[Stat(label="As delivered", value="off on every port"), Stat(label="Counts", value="calls to everybody, a second at a time"), Stat(label="Dell's example", value=f"{EXAMPLE_LIMIT:,} a second at a port"),
           Stat(label="On the N series", value="can also turn the port off"), Stat(label="In this story", value=f"{PORTS} ports, {QUESTIONS} honest questions each")],
)
