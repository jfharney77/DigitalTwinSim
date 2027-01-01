"""The box with its lid off, what wants to get in, and the sister that can be doubled."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("model", "work", "The model that is wanted", (2, 2, 21, 34), dict(
        novice="Not a part. It is the language model somebody wants to run, one square for each gigabyte. In orange it is too large and is refused.",
        standard="Drawn here, not a part: the language model that is asked for, one square a gigabyte, up to 150. Orange means refused.",
        expert="Requested weights, 1 GB a cell. Orange: does not fit."), grid=[10, 15]),
    _r("programs", "work", "Windows and open programs", (2, 41, 21, 11), dict(
        novice="Not a part. It is what Windows and the programs you have open need from the memory. The amounts are made up.",
        standard="Drawn here, not a part: what Windows and the open programs take. The amounts are invented.",
        expert="OS and app working set, illustrative."), gauge="right"),
    _r("box", "case", "Creator Edition Desktop, back edge at the top", (30, 2, 42, 50), dict(
        novice="The computer this page is about, seen from above with its lid off. It is 15 centimeters wide and deep.",
        standard="The box from above without its lid, 150 by 150 mm and 51 mm high. It weighs up to 1.34 kg.",
        expert="DM1273, 150 × 150 × 51 mm, 1.22 to 1.34 kg.")),
    _r("fast-sockets", "socket", "Fast sockets", (32, 6, 10, 9), dict(
        novice="A gap, not a part. The sister box has two very fast sockets at its back. This one has none.",
        standard="Not a part but a gap: where the GB10 has two sockets for 200 gigabits, this box has none. Dell's page lists no such socket.",
        expert="No ConnectX-7, no QSFP."), parent="box"),
    _r("network", "socket", "Network", (42.8, 6, 7.5, 9), dict(
        novice="One socket for an ordinary, rather fast network cable.",
        standard="One socket for 10 gigabits, a twentieth of one of the GB10's fast sockets.",
        expert="1 × 10GbE RJ45."), parent="box"),
    _r("hdmi", "socket", "HDMI", (51.1, 6, 5.8, 9), dict(
        novice="A socket for a screen.",
        standard="One HDMI 2.1 socket for a screen.",
        expert="1 × HDMI 2.1a."), parent="box"),
    _r("usb-c", "socket", "USB-C", (57.7, 6, 6.2, 9), dict(
        novice="Three small sockets for screens, drives and everything else.",
        standard="Three USB-C sockets, which can also feed screens.",
        expert="3 × USB-C with DisplayPort."), parent="box"),
    _r("power-in", "socket", "Power", (64.7, 6, 5.7, 9), dict(
        novice="The socket for the power adapter, which lies outside the box.",
        standard="A fourth USB-C socket, for the 280 W adapter.",
        expert="USB-C power in, 280 W."), parent="box"),
    _r("pool", "memory", "The memory, one square a gigabyte", (32, 17, 38.4, 23), dict(
        novice="All the memory there is, 128 squares. Yellow is the language model, blue is Windows and its programs, green is free.",
        standard="128 GB for processor and graphics together. Yellow: the model. Blue: Windows and programs. Green: free.",
        expert="128 GB unified LPDDR5X. Yellow weights, blue OS, green free."), parent="box", grid=[16, 8]),
    _r("share", "setting", "Setting: kept for graphics", (32, 42, 24, 8.5), dict(
        novice="A setting, not a part. It says how much of the memory the graphics part keeps for itself. A large model wants a large share, and Windows then has less.",
        standard="A setting in the NVIDIA App, not a part: how much of the memory is kept for graphics. NVIDIA advises leaving at least 16 GB to Windows. What Dell sets at the factory was not found.",
        expert="GPU carveout. 96 GB reported by an owner; factory default unknown."), parent="box", gauge="right"),
    _r("chip", "chip", "N1X chip", (58, 42, 12.4, 8.5), dict(
        novice="The one chip that does everything. A part of it runs Windows, and another part draws pictures and runs language models.",
        standard="NVIDIA's RTX Spark N1X, 20 Arm cores and 6,144 graphics cores on one memory.",
        expert="N1X: 20 Arm cores, 6,144 CUDA cores."), parent="box"),
    _r("gb10-1", "sister", "Its sister: a Pro Max GB10", (78, 2, 20, 19), dict(
        novice="Another computer, drawn to compare with. It is the same size and has the same 128 gigabytes. The level shows how much of the model it would hold.",
        standard="A Pro Max GB10, drawn for comparison: 128 GB, Linux, two sockets for 200 gigabits. The level is its part of the model.",
        expert="GB10 #1, 128 GB, 2 × 200 Gb/s. Level: its share of the weights."), gauge="up"),
    _r("gb10-2", "sister", "A second GB10", (78, 33, 20, 19), dict(
        novice="A second one. It is joined to the first with one cable when a model is too large for one box.",
        standard="A second GB10, joined by one cable when a model is too large for the first. The two take turns, so they are not faster than one.",
        expert="GB10 #2, layer split over ConnectX-7."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="creator-desktop", name="Creator Edition Desktop", tagline="A small Windows computer with 128 GB of memory for large language models",
    height=54, left_caption="What wants to get in", right_caption="The sister that can be doubled",
    kind_labels={"work": "what has to fit, not a part", "case": "the box", "socket": "sockets", "memory": "memory", "setting": "a setting, not a part", "chip": "chip", "sister": "another product"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a small Windows computer with a great deal of memory. That lets it run a large language model on your own desk, while your picture editor and mail stay open beside it. Everything shares the same 128 gigabytes, so if your "
               "programs need more, the model has to shrink. A relative of this box, which runs Linux, has fast sockets that let a second box be joined when a model gets too large. This one has none. So the size of the model you will want in two years is "
               "something to think about before you buy.",
        plain="A small Windows computer whose 128 GB are shared by a language model and all other programs. A very large model fits beside ordinary work. Memory can't be added, and there is no fast socket for a second box, as its Linux sister has.",
        standard="The Creator Edition Desktop puts Windows and a language model of up to about 100 GB in one box of 15 by 15 cm. Both draw on the same 128 GB. What the programs take, the model loses. Its Linux sister, the Pro Max GB10, can be joined to a second "
                 "one through 200-gigabit sockets. This box has only a 10-gigabit network socket, so a model above 128 GB doesn't run on it.",
        technical="N1X, 128 GB unified, adjustable GPU carveout, Windows 11 on Arm, 10GbE. 200B at 4 bits (100 GB) coexists with 24 GB of OS and apps. No ConnectX-7, so no fast pairing; splitting over 10GbE is untested here.",
        expert="GB10-class capacity with Windows and without ConnectX. 128 GB is the ceiling, about 200B at 4 bits in practice."),
    stats=[Stat(label="Memory", value="128 GB, one size"), Stat(label="Largest model Dell names", value="200 billion parameters"), Stat(label="Network", value="1 × 10 gigabits"), Stat(label="System", value="Windows 11 Pro"),
           Stat(label="Size", value="150 × 150 × 51 mm"), Stat(label="Price", value="$7,590 with 2 TB on 2026-12-29")],
)
