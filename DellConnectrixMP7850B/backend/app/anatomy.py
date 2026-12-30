"""Two cities and the line between them, with the near switch drawn large.

Lines between blocks read from top to bottom in the order in which things are
said: question, ready, data, done.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import CELLS
from .facts import FACTS, FC_PORTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("sender", "sender", "The sender", (2, 2, 13, 36), dict(
        novice="Whoever wants something saved in the other city. In most steps it is a server, a computer that runs a program. In the last step it is a storage array that copies "
               "itself. It waits after every write until it hears that the data is safe.",
        standard="A server, or in the last step a storage array that copies itself. It finishes one write before it starts the next.",
        expert="Initiator, queue depth 1.")),
    _r("near-switch", "switch", "Near switch, MP-7850B", (21, 2, 25, 36), dict(
        novice="The box this page is about, at the sender's end. It is as tall as one shelf of a rack. It turns storage traffic into network traffic for the long line, and it can "
               "answer one question on the far array's behalf.",
        standard="The MP-7850B on the sender's side: one rack unit, 24 Fibre Channel ports, 18 network ports, two power supplies and six fans.",
        expert="Brocade 7850 OEM, 1U, 24 × 64G FC, 16 × 25GbE, 2 × 100GbE.")),
    _r("near-fc", "ports", "24 FC ports", (22.5, 6, 9.5, 30.5), dict(
        novice="Sockets for the storage network inside the building, which is called Fibre Channel. The sender uses one of the 24.",
        standard="24 Fibre Channel ports of up to 64 Gb/s, for senders and arrays in the same building. This story uses one.",
        expert="24 × 64G FC, E/F/M/D/EX."), parent="near-switch", grid=[3, FC_PORTS // 3]),
    _r("answer-desk", "desk", "Answer desk (FastWrite)", (34, 6, 10.5, 15), dict(
        novice="Not a part you can touch. It is a feature called FastWrite. When it is on, the box itself says yes to the question whether data may be sent, so the question need "
               "not travel. It never says that data has been stored.",
        standard="FastWrite, a feature drawn here as a desk. It gives the ready signal in place of the far array. It never gives the done.",
        expert="FCIP FastWrite: local XFER_RDY at the VE_Port. Status is never spoofed."), parent="near-switch"),
    _r("near-ip", "ports", "18 net ports", (34, 24, 10.5, 12.5), dict(
        novice="Sockets for the long line, the same kind of network an office uses, only faster. Two are in use, one for each line to the other city.",
        standard="Sixteen ports of up to 25 GbE and two of 100 GbE. Two of them carry the circuits here.",
        expert="16 × 1/10/25GbE plus 2 × 100GbE."), parent="near-switch", grid=[6, 3]),
    _r("circuit-1", "line", "Circuit 1, 1,000 km", (52, 4, 17, 13), dict(
        novice="One of two rented lines of glass fibre to the other city. The writes in this story travel on it until it is cut.",
        standard="One of the two circuits of the tunnel. The write followed here travels on this one until it is cut.",
        expert="First circuit of the FCIP trunk.")),
    _r("circuit-2", "line", "Circuit 2, 1,000 km", (52, 23, 17, 13), dict(
        novice="The second line. In life the two share the work. Here it carries other people's traffic, so that one write is easy to follow, and it takes over when the first is cut.",
        standard="The second circuit of the same tunnel. Both share the load; this drawing keeps the write you follow on the other one.",
        expert="Second circuit, same trunk; load-balanced in practice.")),
    _r("far-switch", "switch", "Far switch", (75, 2, 9.5, 36), dict(
        novice="The same kind of box at the other end. It takes the traffic off the long line and hands it to the array.",
        standard="A second MP-7850B. The trick needs one at each end, because the far one has to understand what the near one has bundled.",
        expert="Peer 7850, terminates the tunnel.")),
    _r("far-array", "array", "Far array", (89, 2, 9, 36), dict(
        novice="A cabinet of disks in the other city. The data is safe once it is in here, and only this cabinet can know that it is.",
        standard="The storage array that takes the write. It needs about half a millisecond, a value chosen for this twin, and its done is the only one that counts.",
        expert="Target. 0.5 ms service time, assumed.")),
    _r("time-bar", "clock", "The time of one write: each cell is half a millisecond", (2, 43, 96, 9.5), dict(
        novice="Not a part. It shows where the time of one write goes. Yellow is the trip to ask, blue the trip with the data, green the moment the array needs. Dark cells are time "
               "that was not spent.",
        standard="Drawn here, not a part: the 20.5 ms of an unaided write, in cells of half a millisecond. Yellow is asking, blue the data's journey, green the array.",
        expert="Latency budget, 0.5 ms per cell: command RTT, data RTT, service time."), grid=[CELLS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="mp7850b", name="Connectrix MP-7850B", tagline="A switch that carries storage traffic between cities",
    height=54.5, left_caption="This city", right_caption="The other city, 1,000 km away",
    kind_labels={"sender": "who writes", "switch": "MP-7850B switches", "ports": "sockets", "desk": "a feature, not a part", "line": "lines between the cities",
                 "array": "storage", "clock": "time, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This box stands at the end of a long line between two cities and carries storage traffic over it. Saving a piece of data in the other city normally takes two trips "
               "there and back: one to ask whether it may be sent, one to send it. Light needs 10 thousandths of a second for each trip over 1,000 km, and a faster line does not "
               "change that. The box answers the first question itself, on the near side, so one trip is gone. The other has to stay, because only the storage in the other city can "
               "say that the data has arrived.",
        plain="A box at each end of a long line between two cities. Saving something far away takes two trips: ask, then send. The near box answers the question itself, so one trip "
              "is saved. The second stays, because only the far side knows that the data is safe.",
        standard="The Connectrix MP-7850B carries storage traffic over long distances. A write to an array 1,000 km away makes two journeys of 10 ms, one to ask and one with the "
                 "data. With FastWrite the near switch gives the ready signal itself and one journey goes away: 10.5 ms in place of 20.5. The other stays, because the done has to "
                 "come from the far array.",
        technical="An FC extension switch, 24 × 64G FC and 18 Ethernet ports in 1U. FastWrite answers the transfer-ready locally and saves one round trip per SCSI write. Status "
                  "stays end to end. SRDF/S already does this itself.",
        expert="Brocade 7850 OEM. FCIP FastWrite: two RTTs to one. No gain for SRDF/S (SiRT); gain for SRDF/A, adaptive copy and, with OSTP, tape."),
    stats=[Stat(label="Fibre Channel ports", value="24, up to 64 Gb/s"), Stat(label="Network ports", value="16 up to 25 GbE, 2 of 100 GbE"),
           Stat(label="Longest line", value="250 ms there and back"), Stat(label="Power", value="366 W typical, 585 W at most"),
           Stat(label="Supplies and fans", value="2 and 6"), Stat(label="Height", value="1U")],
)
