"""The SN5610 drawn as blocks: its cages, the one buffer behind them, and a walled buffer to compare with.

One small square in a buffer is 1 MB. The two senders, the receiver, the clock and
the walled buffer are drawn for the story and are no parts of the switch.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("sender-1", "server", "Server A", (2, 2, 13, 5.4), dict(
        novice="A server that sends data to server C the whole time, as fast as its cable allows. It stands outside the switch.",
        standard="The first sender, at 800 Gb/s the whole time. Drawn for the story, outside the switch.", expert="Sender 1, 800G. External.")),
    _r("sender-2", "server", "Server B", (2, 8.8, 13, 5.4), dict(
        novice="A second server. When it starts sending to server C as well, twice as much arrives as can leave, and the way out jams.",
        standard="The second sender. Once it aims at the same receiver, 800 Gb/s too much arrives.", expert="Sender 2, 800G. Creates the 2:1 incast.")),
    _r("receiver", "client", "Server C", (2, 15.6, 13, 5.4), dict(
        novice="The server both others send to. Its cable takes 800 gigabits a second and no more, so whatever comes on top has to wait in the switch.",
        standard="The receiver, on one 800 Gb/s port. That port is \"the first jammed port\" in the sums.", expert="Receiver on the first hot egress port.")),
    _r("time-left", "clock", "Time until its share is full", (2, 26, 13, 28), dict(
        novice="A clock drawn for this page. It shows how long the first jammed port can go on storing before its share of the buffer is full. After that, data is thrown away, "
               "or the senders are told to stop.",
        standard="Drawn here, not a part. The first port's share divided by the 100 MB that pile up each millisecond. A full bar would be the whole buffer, 1.6 ms.",
        expert="Q*/(800 Gb/s excess). Full scale 1.6 ms. Not hardware."), gauge="up"),
    _r("cages", "ports", "64 cages of 800 Gb/s", (22, 2, 44, 19), dict(
        novice="The sockets on the front, in two rows of 32. Yellow is the first port that jams, blue are others that jam. The dark ones have no jam.",
        standard="64 OSFP cages in two rows. Yellow is the first jammed port, blue the others. A cage can be split in two or four, up to 256 ports.",
        expert="64 × OSFP 800G, 2× and 4× breakout, 256 ports."), grid=[32, 2]),
    _r("chip", "asic", "Switch chip", (22, 26, 44, 28), dict(
        novice="The one chip all 64 cages lead to. It reads where each parcel of data wants to go, and it holds the store in which parcels wait.",
        standard="One NVIDIA Spectrum-4 chip, 51.2 Tb/s. The buffer is inside it.", expert="Spectrum-4, 51.2 Tb/s, on-chip buffer.")),
    _r("buffer", "buffer", "One buffer for every port, 1 square is 1 MB", (23, 29.5, 42, 23.5), dict(
        novice="The store where data waits when its way out is busy. No part of it belongs to a certain port. Yellow is held by the first jammed port, blue by the others, "
               "and the dark squares are free. The edge is green when the first port has more than a wall would leave it, and orange when it has less.",
        standard="160 MB shared by all 64 ports. Yellow is held by the first jammed port, blue by others, dark is free. A green edge means the first port has more than a "
                 "walled buffer would give it, an orange one means less.",
        expert="160 MB monolithic shared buffer with dynamic thresholds."), parent="chip", grid=[20, 8]),
    _r("control-board", "cpu", "Control board", (70, 2, 13, 8.5), dict(
        novice="A small computer in the switch. It runs the network software and sets the rule for how much a jammed port may hold.",
        standard="The board that runs the network software. It programs the chip, including alpha, the number that says how generous the sharing is.",
        expert="CPU board: NOS, buffer profiles.")),
    _r("side-ports", "mgmt", "Two 25G ports", (70, 12.5, 13, 8.5), dict(
        novice="Two small extra sockets beside the 64, for slow side jobs.", standard="Two SFP28 ports of 25 Gb/s, apart from the 64 cages.", expert="2 × SFP28.")),
    _r("fans", "fan", "Five fans", (85.5, 2, 12.5, 8.5), dict(
        novice="Five fan units at the back. One may fail or be pulled out while the switch runs, and the other four carry on.",
        standard="Five hot-swap fan modules, of which one may be out.", expert="5 fan modules, N+1."), grid=[5, 1]),
    _r("supplies", "power", "Four supplies", (85.5, 12.5, 12.5, 8.5), dict(
        novice="Four power supplies at the back. Any two are enough, so a whole feed from the building can fail.",
        standard="Four hot-swap supplies, 2+2, for 200 to 240 V only.", expert="4 PSUs, 2+2, high line only."), grid=[4, 1]),
    _r("walled", "comparison", "The same 160 MB with a wall", (70, 26, 28, 28), dict(
        novice="This is no part of the switch. It is the same amount of store with a wall down the middle, so that you can see what one shared store gains and what it loses.",
        standard="Drawn to compare, not a part. The same 160 MB cut into two halves of 80, with the first port on the left and all the others on the right.",
        expert="Hypothetical 2 × 80 MB split buffer.")),
    _r("walled-first", "comparison", "First port's", (71, 29.5, 12.5, 23.5), dict(
        novice="The half in which the first jammed port would live. It could never use the other half, and nobody in the other half could take anything from it.",
        standard="80 MB with only the first jammed port in it. By the same rule it holds 40 MB, whatever happens beyond the wall.",
        expert="80 MB, n = 1: 40 MB, constant."), parent="walled", grid=[8, 10]),
    _r("walled-others", "comparison", "The others'", (84.5, 29.5, 12.5, 23.5), dict(
        novice="The half for the other jammed ports. When many of them jam they crowd each other in here, and the first port doesn't notice.",
        standard="80 MB for the other jammed ports. The more there are, the fuller it gets, without touching the left half.",
        expert="80 MB, n − 1 ports."), parent="walled", grid=[8, 10]),
]

ANATOMY = IdeaAnatomy(
    id="sn5610", name="PowerSwitch SN5610", tagline="A 2U network switch with 64 cages of 800 Gb/s and one buffer for all of them",
    height=56, left_caption="Servers on their cables", right_caption="Yellow: the first jammed port. Blue: other jammed ports.",
    kind_labels={"server": "senders", "client": "the receiver", "clock": "a clock, not a part", "ports": "cages", "asic": "switch chip", "buffer": "the buffer",
                 "cpu": "control board", "mgmt": "side ports", "fan": "fans", "power": "power supplies", "comparison": "drawn to compare, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a very fast network switch: a box that servers plug into so that they can talk to each other. When two servers send to a third at the same moment, "
               "some of the data has to wait inside the switch. This one keeps a single waiting room for all of its 64 sockets. If only one socket is jammed, "
               "it may fill half of the room, so a short pile-up is caught and nothing is lost. When many sockets jam together, they crowd each other, and the first one "
               "gets less than if the room had a wall.",
        plain="A network switch with 64 very fast sockets and one shared waiting room for data. One jammed socket may use half of the room. The more sockets are jammed, "
              "the less each of them gets.",
        standard="The PowerSwitch SN5610 is a 2U switch with 64 cages of 800 Gb/s and one buffer of 160 MB for all of them. By the twin's sharing rule a port that jams on "
                 "its own may hold 80 MB, twice what a buffer cut in two could give it. Every further port that jams shrinks that share. With three it is level with the "
                 "cut buffer, and with seven it is half as much.",
        technical="64 × OSFP 800G, 51.2 Tb/s, 160 MB fully shared buffer. Dynamic threshold at α = 1: 80 MB for one hot port, 40 at three, 20 at seven, against a constant 40 "
                  "in an 80 MB half.",
        expert="2U, 64 × 800G, Spectrum-4, 160 MB monolithic. Q* = αB/(1+nα); break-even with a 2 × 80 split at n = 2 + 1/α."),
    stats=[Stat(label="Cages", value="64 × 800 Gb/s, OSFP"), Stat(label="Buffer", value="160 MB, shared by every port"), Stat(label="Speed", value="51.2 Tb/s"),
           Stat(label="Most ports", value="256"), Stat(label="Power", value="900 W with copper, 2.08 kW with optics"), Stat(label="Supplies", value="4, two may fail"),
           Stat(label="Height", value="2U")],
)
