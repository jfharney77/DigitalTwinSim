"""The old cupboard on the left, the box's sixteen cores in the middle, the programs on the right.

Each program has one colour: blue for the way to head office, yellow for the firewall,
green for the faster line.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("cupboard", "old", "The old cupboard", (2, 2, 22, 30), dict(
        novice="The cupboard in the back room of the shop, with the devices that were there before. Every one needed a plug, a contract and sometimes a visit.",
        standard="What the shop had before: one device for each job. An example, since Dell names no number of devices that the box replaces.",
        expert="Legacy branch closet, illustrative.")),
    _r("old-way", "old", "Router", (4, 6, 18, 7.6), dict(
        novice="The old device that found the way from the shop to head office.",
        standard="The old router, for the way to head office.",
        expert="Legacy router."), parent="cupboard"),
    _r("old-firewall", "old", "Firewall box", (4, 14.6, 18, 7.6), dict(
        novice="The old device that let known traffic in and kept strangers out.",
        standard="The old firewall, as a device of its own.",
        expert="Legacy firewall appliance."), parent="cupboard"),
    _r("old-faster", "old", "Line speeder", (4, 23.2, 18, 7.6), dict(
        novice="The old device that remembered what had been sent before, so that the slow line had less to carry.",
        standard="The old device that made a slow line seem faster by not sending things twice.",
        expert="Legacy WAN optimiser."), parent="cupboard"),
    _r("cores", "seats", "The box's 16 cores", (32, 2, 32, 30), dict(
        novice="The processor inside the box. A core is the part that does the computing, and this processor has sixteen. Each square is one. Its colour says which program is "
               "using it: blue finds the way, yellow is the firewall, green makes the line faster.",
        standard="The Intel Atom processor's 16 cores, one square each, in the largest model. Blue is the way to head office, yellow the firewall, green the faster line.",
        expert="Atom C3958, 16 cores. Cell colour is the owning VNF."), grid=[4, 4]),
    _r("way", "program", "Way to head office", (74, 2, 24, 8.6), dict(
        novice="A program that does the old router's work. The bar shows how many of the cores that it needs it really has.",
        standard="The routing program, loaded in the factory. The bar shows the cores it has against those it wants.",
        expert="SD-WAN VNF. Gauge: cores granted over demanded."), gauge="right"),
    _r("firewall", "program", "Firewall", (74, 12.7, 24, 8.6), dict(
        novice="A program that checks everything that comes in. On a quiet day six cores are enough. In an attack it wants many more.",
        standard="The firewall program: six cores on a quiet day, ten in the attack of this story.",
        expert="Firewall VNF: 6 cores nominal, 10 under attack."), gauge="right"),
    _r("faster", "program", "Faster line", (74, 23.4, 24, 8.6), dict(
        novice="A program that avoids sending the same thing twice, so that a slow line feels faster.",
        standard="The program that makes the slow line seem faster. It wants four cores.",
        expert="WAN optimisation VNF, 4 cores."), gauge="right"),
    _r("trips", "count", "Trips to the shop", (2, 36, 22, 7.5), dict(
        novice="How often somebody had to drive to the shop since the new box was bought. It is a count and not a part.",
        standard="Site visits since the box was bought. Drawn here, not a part.",
        expert="Truck rolls.")),
    _r("layer", "layer", "How the cores are shared", (32, 36, 32, 7.5), dict(
        novice="A program below the others that hands out the cores. It can give them to whoever needs them most, or keep a fixed number for each.",
        standard="The sharing program beneath the others, such as VMware's or KVM. It shares by need or in fixed parts, as it is told.",
        expert="Hypervisor (ESXi, KVM): shares, or reservations and limits.")),
    _r("asked", "count", "Cores asked for", (74, 36, 24, 7.5), dict(
        novice="How many cores all the programs together would like to have. When it says more than sixteen, somebody has to do with less.",
        standard="The wishes of all loaded programs added up, against the 16 that exist.",
        expert="Aggregate demand against 16."), gauge="right"),
    _r("crowd", "outside", "Strangers outside", (2, 47.5, 22, 7.5), dict(
        novice="Whoever is out there on the internet. Most days nobody cares about the shop. In June somebody attacks it. It isn't part of the box.",
        standard="The internet side, from which the attack comes. Not a part of the box.",
        expert="Untrusted side; attack source.")),
    _r("sockets", "inlet", "Network sockets", (32, 47.5, 32, 7.5), dict(
        novice="The holes for network cables on the back of the box: six ordinary ones and two that are ten times faster. New programs come in here too.",
        standard="Six sockets of 1 Gb/s and two of 10 Gb/s. Data and new programs use the same line.",
        expert="6 x 1GBASE-T, 2 x 10G SFP+.")),
    _r("office", "outside", "Head office", (74, 47.5, 24, 7.5), dict(
        novice="The people who look after all the shops. They send new programs down the line and can see how each box is doing.",
        standard="Head office, which sends programs and settings over the line. It isn't part of the box.",
        expert="Central orchestrator.")),
]

ANATOMY = IdeaAnatomy(
    id="vep1400", name="Virtual Edge Platform 1400", tagline="A small computer that becomes a router or a firewall by loading a program",
    height=57, left_caption="Before, and the outside", right_caption="Programs, and head office",
    kind_labels={"old": "old devices", "seats": "cores", "program": "programs", "count": "counts, not parts", "layer": "sharing the cores", "outside": "outside the box",
                 "inlet": "network sockets"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a small computer for the back room of a shop or a branch office. It has network sockets, and what it is depends on the program that runs on it: one makes it a router, "
               "which finds the way to other places, and another makes it a firewall, which keeps strangers out. It can be several at once. A new one is sent down the line, and nobody has "
               "to drive there. The catch is that all of them share one processor, and when one needs much more the others get less.",
        plain="A small box with network sockets. Load a program and it is a router, load another and it is a firewall as well. New ones come down the line. All of them share the same "
              "sixteen cores, so one can slow down the others.",
        standard="The Virtual Edge Platform 1400 is a small open computer with 4, 8 or 16 cores and up to eight network sockets. Routing, firewall and a faster line run on it as programs, "
                 "and a new one is sent from head office. They share the cores. In an attack the firewall can take from the others, unless each has a fixed share.",
        technical="Open uCPE on Atom C3000, 4 to 16 cores, 8 to 32 GB, up to 6 x 1G and 2 x 10G. It hosts several VNFs on ESXi or KVM. Remote deployment saves visits; the CPU is a "
                  "shared resource, contended or partitioned.",
        expert="uCPE, Atom C3000, up to 16 cores. VNFs over the wire, one truck roll, noisy neighbours unless pinned."),
    stats=[Stat(label="Cores", value="4, 8 or 16"), Stat(label="Memory", value="8 to 32 GB"), Stat(label="Sockets", value="6 x 1 Gb/s and 2 x 10 Gb/s"),
           Stat(label="Power, largest", value="40 W typical, 50 W at most"), Stat(label="Size", value="20.8 x 20.0 x 5.2 cm"), Stat(label="Loaded in the factory", value="Versa FlexVNF"),
           Stat(label="Price", value="on request")],
)
