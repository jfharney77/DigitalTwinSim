"""One packet drawn byte by byte, and two switches side by side with their 64 cables as pipes."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import PACKET_COLS, PACKET_ROWS, PIPE_CELLS, PIPES
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _switch(who: str, name: str, y: float, whole: dict[str, str], chip: dict[str, str], buffer: tuple[str, dict[str, str]], power: dict[str, str]) -> list[IdeaRegion]:
    return [
        _r(who, "chassis", name, (23, y, 75, 25.5), whole),
        _r(f"{who}-ports", "ports", "64 cables, eight to a row", (24.2, y + 3.6, 34, 20.7), dict(
            novice=f"The cables of the {name}. Each row stands for eight of them. Green is full of packets, dark is empty. All rows are alike, because every cable is equally busy.",
            standard=f"The 64 ports of the {name} as pipes, a row for eight cables. The green part carries packets and their gaps, the dark part is empty.",
            expert=f"{name}: 64 × 400G, share of line rate per port."), parent=who, grid=[PIPE_CELLS, PIPES]),
        _r(f"{who}-chip", "asic", "Packets looked at, in a second", (63.5, y + 3.6, 20, 20.7), chip, parent=who, gauge="up"),
        _r(f"{who}-buffer", "buffer", buffer[0], (85.7, y + 3.6, 11.1, 9.8), buffer[1], parent=who),
        _r(f"{who}-power", "fan", "Fans and supplies", (85.7, y + 14.5, 11.1, 9.8), power, parent=who),
    ]


REGIONS = [
    _r("packet", "packet", "One packet", (2, 2, 16, 41), dict(
        novice="One parcel of data on its way through a cable, drawn four bytes to a square. Yellow is the packet. The five blue squares are the gap that every packet needs behind it, whatever its size.",
        standard="One packet on the cable, four bytes to a square. Yellow is the packet, blue the 20 bytes that each one needs besides. Not a part of a switch.",
        expert="Frame in yellow, preamble and inter-frame gap in blue; 4 bytes a cell."), grid=[PACKET_COLS, PACKET_ROWS]),
    _r("needed", "count", "To fill 64 cables in a second", (2, 45.5, 16, 11), dict(
        novice="How many packets of this size it takes to fill all the cables for one second. The smaller the packets, the more it takes.",
        standard="A count, not a part: packets a second that would fill 25,600 Gb/s at this size.",
        expert="Line-rate Bpps at this frame size.")),
    *_switch("sn", "PowerSwitch SN5400", 2, dict(
        novice="The first switch, a box two shelves high in a rack. Its chip comes from NVIDIA.",
        standard="The SN5400: 2U, 64 ports of 400 Gb/s, with a chip from NVIDIA. This twin is about its second number, 33.3 billion packets a second.",
        expert="SN5400, 2U, Spectrum-4."), dict(
        novice="The chip that reads the address on every packet. The level shows how much of its strength is in use. At the top it is reading as fast as it can, 33.3 billion a second.",
        standard="The switch chip as a gate that counts packets. Its limit is 33.3 billion a second. The gauge shows the share of that in use.",
        expert="Spectrum-4, 33.3 Bpps."), ("Buffer, 160 MB", dict(
        novice="A waiting room for packets when too many arrive at once.",
        standard="160 MB of packet buffer, used when several ports send to one. It doesn't raise either limit.",
        expert="160 MB, shared.")), dict(
        novice="Four fans and two power supplies at the back. One of each may fail.",
        standard="Four fans, one to spare, and two supplies that cover for each other, for 200 V and more. About 670 W with short copper cables.",
        expert="3+1 fans, 1+1 PSUs, 200 to 264 V, 670 W typical.")),
    *_switch("z", "PowerSwitch Z9664F-ON", 31, dict(
        novice="The second switch. It has the same sockets and costs its owner nothing in speed, as long as packets are large.",
        standard="The Z9664F-ON: also 64 ports of 400 Gb/s and 25.6 Tb/s. It is here to compare with.",
        expert="Z9664F-ON, 64 × 400G, for comparison."), dict(
        novice="The chip of the second switch. It reads 10.2 billion addresses a second, less than a third of the first.",
        standard="The switch chip as a gate that counts packets. Its limit is 10.2 billion a second.",
        expert="10.2 Bpps."), ("Buffer, 114 MB", dict(
        novice="The waiting room of the second switch, a little smaller.",
        standard="114 MB of packet buffer.", expert="114 MB.")), dict(
        novice="The fans and power supplies of the second switch. They play no part here.",
        standard="Fans and supplies of the Z9664F-ON, drawn for completeness.",
        expert="Cooling and PSUs.")),
]

ANATOMY = IdeaAnatomy(
    id="sn5400", name="PowerSwitch SN5400", tagline="A 2U network switch with 64 ports of 400 Gb/s and a fast reader of addresses",
    height=58.5, left_caption="What is sent", right_caption="Two switches with the same ports",
    kind_labels={"packet": "one packet", "count": "a count, not a part", "chassis": "a switch", "ports": "cables", "asic": "switch chip", "buffer": "packet buffer", "fan": "fans and supplies"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a network switch, a box that passes data between computers. Data travels in parcels, called packets. A switch has to read the address on each one, and a small parcel takes as long to read as a large one. So there are two "
               "limits: how much the cables hold, and how many parcels can be read in a second. Dell sells two switches with the same cables. This one reads three times as many parcels. You notice it only when the parcels are small.",
        plain="A network switch with 64 fast ports that can read 33.3 billion packet addresses a second. Another switch with the same ports reads 10.2 billion. With small packets the other one leaves half its cables empty. With large ones "
              "there is no difference.",
        standard="The PowerSwitch SN5400 has 64 ports of 400 Gb/s and looks at 33.3 billion packets a second. The Z9664F-ON has the same ports and looks at 10.2 billion. The first keeps its cables full with packets of 76 bytes and more, the "
                 "second from about 294. At 128 bytes that is the difference between full and 47%. For large packets it is worth nothing.",
        technical="64 × 400G, 25.6 Tb/s, 33.3 Bpps, 160 MB shared buffer, 620 ns. Line rate from 76-byte frames, against 294 for the 10.2 Bpps Z9664F-ON.",
        expert="25.6 Tb/s, 33.3 Bpps: line rate at 76 bytes and up. Z9664F-ON: 294."),
    stats=[Stat(label="Ports", value="64 × 400 Gb/s"), Stat(label="Speed", value="25.6 Tb/s"), Stat(label="Packets a second", value="33.3 billion"), Stat(label="Keeps full from", value="76 bytes a packet"),
           Stat(label="Buffer", value="160 MB"), Stat(label="Delay", value="620 ns"), Stat(label="Power", value="about 670 W with copper cables"), Stat(label="Height", value="2U")],
)
