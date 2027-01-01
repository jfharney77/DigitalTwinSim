"""The R8815 from above, the rest of its cluster under it, and twenty small boxes to compare.

Every row of the grid in the server is one long drive, cut into tenths. The parts
behind the drives are sorted from front to back by kind; Dell's page has no
drawing of the inside.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_MEM = dict(novice="Eight of the sixteen places for memory, on both sides of the processor.", standard="Eight of 16 memory slots. Up to 4 TB in all.", expert="8 of 16 DDR5 DIMM slots.")
_SLOT = dict(novice="A place for another card. It can take a second fast network card.", standard="A wide PCIe slot of the 6th generation, free for a second network card.", expert="Gen6 x16.")
_FEED = dict(novice="One of two power supplies. Either can carry the box if the other fails.", standard="One of two supplies of 800 to 1,800 W that cover for each other. Twenty drives at work take about 600 W.", expert="1+1 PSU, 800 to 1,800 W.")

REGIONS = [
    _r("server", "server", "PowerEdge R8815, seen from above", (2, 2, 78, 32), dict(
        novice="The server, a flat metal box that slides into a rack like a drawer. It is less than five centimetres high and almost a metre deep.",
        standard="The R8815, 1U high and 95.9 cm deep, with its front on the left. The parts behind the drives are sorted, not placed.",
        expert="R8815, 1U, 959 mm deep. Internal layout schematic.")),
    _r("drives", "drive", "20 long drives, one in each row", (4, 6, 36, 26), dict(
        novice="Twenty drives, lying side by side with their short ends to the front. Each row is one of them, drawn much longer than it is. Together they hold as much as five thousand ordinary laptops.",
        standard="Twenty E3.L drives of 245.76 TB, 4,915 TB in all. Each row is a drive, drawn longer than its 14 cm, and each square a tenth of it.",
        expert="20 × E3.L NVMe, 245.76 TB each."), parent="server", grid=[10, 20]),
    _r("fans", "fan", "Fans", (42, 6, 5.5, 26), dict(
        novice="They pull air through the narrow gaps between the drives and push it over everything behind.",
        standard="A row of fans behind the drives. The whole box is cooled by air.",
        expert="Fan row, air-cooled chassis."), parent="server"),
    _r("memory-1", "memory", "Memory", (49.5, 6, 13.5, 6), _MEM, parent="server"),
    _r("processor", "cpu", "Processor", (49.5, 14, 13.5, 10), dict(
        novice="The one processor. It hands data from the drives to the network and has time to spare.",
        standard="One 6th generation EPYC with up to 256 cores. It has nothing to do with how long the copying takes in this story.",
        expert="1 × 6th Gen EPYC, up to 256 cores."), parent="server"),
    _r("memory-2", "memory", "Memory", (49.5, 26, 13.5, 6), _MEM, parent="server"),
    _r("net-card", "nic", "Network card", (65, 6, 13, 7), dict(
        novice="The way out for all the data. Its cable carries 50 gigabytes a second, and the drives in front could give almost five times that.",
        standard="A 400 Gb/s card in one of the three wide slots. The usual slot for network cards is too narrow for it here, with four lanes of the 4th generation.",
        expert="400 GbE in a Gen6 x16 slot; the OCP slot is Gen4 x4."), parent="server"),
    _r("slot-2", "slot", "Slot 2", (65, 14.5, 13, 3.8), _SLOT, parent="server"),
    _r("slot-3", "slot", "Slot 3", (65, 19.5, 13, 3.8), _SLOT, parent="server"),
    _r("feed-1", "current", "Supply 1", (65, 25, 6, 7), _FEED, parent="server"),
    _r("feed-2", "current", "Supply 2", (72, 25, 6, 7), _FEED, parent="server"),
    _r("small-boxes", "small", "20 small boxes", (84, 2, 14, 13), dict(
        novice="Another way to keep the same data, drawn to compare: twenty boxes, each with a twentieth. One square is one box.",
        standard="For comparison: the same 4,915 TB in twenty boxes of 246 TB. One square is one box.",
        expert="Alternative: 20 nodes of 246 TB."), grid=[5, 4]),
    _r("clock", "count", "Since the fault", (84, 17, 14, 8), dict(
        novice="A clock, drawn here and not a part. It starts when the box dies.",
        standard="Drawn here, not a part: the hours since the box died.",
        expert="Elapsed time since node loss.")),
    _r("done", "count", "Safe again after", (84, 26.5, 14, 7.5), dict(
        novice="Not a part. It says how long the copying takes in all.",
        standard="Drawn here, not a part: the amount to copy divided by the pace of the slowest link in the chain.",
        expert="Time to full replication.")),
    _r("others", "cluster", "The other boxes of the cluster", (2, 39, 96, 19), dict(
        novice="The other servers that belong together with the one at the top. They hold the second home of everything in it, and room for a bad day.",
        standard="The rest of the cluster, drawn as one strip: the second homes on the left, free room on the right, and the network that joins the boxes between them.",
        expert="Surviving nodes: replicas, spare capacity, network.")),
    _r("left", "data", "The other home of the same data", (4, 43, 36, 13.5), dict(
        novice="The second copy of everything that is in the box at the top. Green pieces have two homes. Orange ones have this one only.",
        standard="The other copy of the 4,915 TB. Green: two homes. Orange: this is the only one. 200 squares, about 25 TB each.",
        expert="Peer replicas, 200 cells. Green replicated, orange single."), parent="others", grid=[40, 5]),
    _r("cable", "nic", "Network", (46, 43, 10, 13.5), dict(
        novice="The cable between the boxes. The copies have to pass through it, and it is narrow compared with the drives. In an hour it carries 180 terabytes.",
        standard="The network between the boxes, 400 Gb/s of it for the copying. That is 50 GB/s or 180 TB an hour.",
        expert="400 Gb/s of rebuild bandwidth, 180 TB/h."), parent="others"),
    _r("fresh", "data", "Room for new copies", (62, 43, 34, 13.5), dict(
        novice="Empty space that was kept free for a day like this. It fills up square by square while the copying goes on.",
        standard="Free room on twenty drives in the other boxes. It takes the new second copies.",
        expert="Spare capacity, 20 drives' worth."), parent="others", grid=[40, 5]),
]

ANATOMY = IdeaAnatomy(
    id="r8815", name="PowerEdge R8815", tagline="A flat server with room for almost five petabytes",
    height=60, left_caption="Front: drives", right_caption="Rear: cards and power",
    kind_labels={"server": "the server", "drive": "drives", "fan": "fans", "memory": "memory", "cpu": "processor", "nic": "network", "slot": "free slots", "current": "power supplies", "small": "small boxes, to compare",
                 "count": "a clock, not a part", "cluster": "the other boxes", "data": "copies of the data"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a server for storing things, as flat as a pizza box. Twenty drives fit into it, and with the largest ones it holds almost five petabytes, or five million gigabytes. With drives of four thousand gigabytes it would take more than 1,200 of them. The room it saves is easy to see. The other side shows on the day it breaks "
               "down. Then the other servers have to copy everything that was in it, so that every piece is kept twice again. All of that has to pass through a network cable, and it takes more than a day.",
        plain="A flat server with twenty very large drives, 4.9 petabytes in all. If it breaks down, the others need more than a day to copy everything that was in it. The network cable sets the pace.",
        standard="The PowerEdge R8815 takes twenty E3.L drives of up to 245.76 TB, 4.9 PB in one rack unit. If it dies in a cluster that keeps everything twice, 4,915 TB are down to one copy. At 400 Gb/s the others need 27.3 hours to make the second copies again. Twenty small boxes with the "
                 "same data lose one twentieth and need 1.4 hours.",
        technical="1U, one EPYC, 20 × 245.76 TB E3.L. Re-replication of a lost node at 50 GB/s takes 27.3 h, network-bound; above 560 Gb/s the 3.5 GB/s drive writes take over. Failure domain, not capacity, should size the node.",
        expert="4.9 PB per U, and a 4.9 PB failure domain. 27 h to re-replicate at 400 Gb/s."),
    stats=[Stat(label="Drives", value="20 × 245.76 TB, E3.L"), Stat(label="In all", value="4.91 PB"), Stat(label="Size", value="1U, 95.9 cm deep"), Stat(label="Processor", value="one EPYC, up to 256 cores"),
           Stat(label="Slots", value="3 of the 6th generation"), Stat(label="Price", value="on request")],
)
