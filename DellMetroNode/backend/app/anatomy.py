"""Servers on the left, two storage arrays on the right, and the metro node across the way between them."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SERVER = dict(novice="One of the computers that do the company's work. It needs its data all the time.",
               standard="One of the servers. It sees a disk and doesn't ask what is behind it.",
               expert="Host with FC access to the volume.")
_MACHINE = dict(novice="One of the two machines that make up the metro node. If it fails, the other one does the work of both.",
                standard="One of the two machines. Every request goes through one of them, and either can carry on alone.",
                expert="Director; active-active with its partner.")

REGIONS = [
    _r("servers", "server", "Servers", (2, 2, 17, 50), dict(
        novice="The computers whose work must not stop.",
        standard="The servers that use the storage. Three stand for as many as there are.",
        expert="Hosts.")),
    *[_r(f"server-{i + 1}", "server", f"Server {i + 1}", (4, 6 + 15.2 * i, 13, 13.6), _SERVER, parent="servers") for i in range(3)],
    _r("stops-with", "count", "Interruptions so far", (26, 2, 21, 7.5), dict(
        novice="Not a part. It counts how often the servers have had to stop since the story began.",
        standard="Drawn here, not a part: how often the servers have been interrupted so far.",
        expert="Outages taken, with metro node.")),
    _r("stops-without", "count", "Without metro node", (50, 2, 21, 7.5), dict(
        novice="Not a part. It counts how often they would have had to stop if the array had been replaced in the usual way.",
        standard="Drawn here, not a part: the interruptions of an ordinary renewal, for comparison.",
        expert="Outages in the conventional refresh.")),
    _r("metro-node", "node", "Metro node", (26, 17, 45, 35), dict(
        novice="The pair of machines this page is about. It stands between the servers and the arrays, and there is no way round it.",
        standard="The metro node, model mn-216, two machines in 6U. All requests to the storage go through it.",
        expert="mn-216, 2-node, 6U, in-band.")),
    _r("virtual-disk", "volume", "The disk the servers see", (28, 21, 14, 29), dict(
        novice="The disk that the metro node shows to the servers. It keeps its name and its size, whatever happens behind it.",
        standard="The disk that the servers are shown. Its name and size never change while the data behind it move.",
        expert="Virtual volume; identity is stable across migrations."), parent="metro-node"),
    _r("machine-a", "machine", "Machine A", (44.5, 21, 9.5, 13.7), _MACHINE, parent="metro-node"),
    _r("machine-b", "machine", "Machine B", (44.5, 36.3, 9.5, 13.7), _MACHINE, parent="metro-node"),
    _r("leg-old", "copy", "Link to the old array", (56.5, 21, 12.5, 13.7), dict(
        novice="The metro node's link to the copy on the old array. When the new copy is complete, this link is cut.",
        standard="The half of the mirror on the old array. It is let go when the other half is complete.",
        expert="Source leg."), parent="metro-node", gauge="right"),
    _r("leg-new", "copy", "Link to the new array", (56.5, 36.3, 12.5, 13.7), dict(
        novice="The metro node's link to the copy on the new array. The bar shows how much has been copied.",
        standard="The half of the mirror on the new array. The bar shows how much of it is filled.",
        expert="Target leg, percent synchronized."), parent="metro-node", gauge="right"),
    _r("old-array", "cabinet", "The old array", (78, 2, 20, 23), dict(
        novice="The big box of drives that has done its years. Yellow squares lie only here, green ones on both arrays.",
        standard="The storage array that has to go, one square a terabyte. Yellow: only here. Green: on both.",
        expert="Legacy array. Yellow unique, green mirrored."), grid=[10, 10]),
    _r("new-array", "cabinet", "The new array", (78, 29, 20, 23), dict(
        novice="The new box of drives. It may come from a different maker, since the two arrays never have to talk to each other.",
        standard="Its successor, one square a terabyte. It may come from another maker, because only the metro node talks to both.",
        expert="Replacement array, any supported vendor."), grid=[10, 10]),
]

ANATOMY = IdeaAnatomy(
    id="metro-node", name="Dell metro node", tagline="Two machines between the servers and their storage",
    height=54, left_caption="Those who need the data", right_caption="Where the data really are",
    kind_labels={"server": "servers", "count": "a count, not a part", "node": "the metro node", "volume": "the disk it shows", "machine": "its two machines", "copy": "links to the copies", "cabinet": "storage arrays"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many servers in a company share one large box of drives, a storage array. Every few years it is replaced, and usually all the servers have to stop while the data move. The metro node is a pair of machines that stands in between. The servers "
               "only see a disk that it shows them. Behind that disk it can copy everything to a new array and let go of the old one, in the middle of a working day. There is a price. To put the metro node in, the servers have to stop one "
               "last time, and from then on everything they read or write goes through it.",
        plain="Two machines between the servers and their storage. They show the servers a disk that never changes, and behind it an old array can be swapped for a new one while everyone works. Putting them in costs one last interruption, and every "
              "request goes through them afterwards.",
        standard="The metro node stands in the way between servers and storage arrays and shows the servers a disk of its own. Behind it, data are mirrored from an old array to a new one, even from another maker, and the old one is let go without an "
                 "interruption. Putting it in takes one interruption, so a single renewal gains nothing. The gain starts with the second, and every request goes through its two machines for as long as it stands.",
        technical="In-band block virtualization, mn-216, 2 nodes in 6U or 4 in 14U, 8 + 8 ports of 32 Gb FC with two nodes. Device migration is a temporary RAID-1 with a commit. Encapsulating existing LUNs changes their identity, hence one host outage. "
                  "The same mechanism keeps two sites equal within 5 ms round trip.",
        expert="VPLEX lineage. Non-disruptive heterogeneous migration for one insertion outage and a permanent hop."),
    stats=[Stat(label="Smallest version", value="2 machines, 6U"), Stat(label="Ports with two machines", value="8 to servers, 8 to arrays, 32 Gb/s"), Stat(label="Storage volumes", value="up to 12,000, 64 TB each"),
           Stat(label="Interruptions", value="1, to put it in"), Stat(label="Between two sites", value="5 ms there and back at most"), Stat(label="Model", value="mn-216")],
)
