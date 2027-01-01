"""The PowerEdge R9815 from above with the lid off, front on the left, and the job's data below it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SLOTS = dict(
    novice="Eight of the sixteen memory slots. Each small square is one slot with one module in it. Yellow squares are the big, slower kind. Blue squares are the small, "
           "faster kind. All sixteen have to be the same.",
    standard="Eight of the sixteen slots, one to a memory channel. Yellow is the big kind (RDIMM, 8,000 million transfers a second), blue is the fast "
             "kind (MRDIMM, 12,800). Dell's manual allows no mixing of any sort.",
    expert="8 of 16 channels, 1DPC. Yellow RDIMM-8000, blue MRDIMM-12800. No mixing.")
_FANS = dict(novice="Fans behind the drives. They pull cool air in at the front and push it across the processor and the memory.",
             standard="Two of the up to four fans, which can be changed while the server runs. The server can also be ordered with liquid cooling for the processor.",
             expert="Hot-swap fans, up to 4. DLC optional.")
_PSU = dict(novice="One of two power supplies at the back. If one fails, the other keeps the server running, as long as it was bought large enough.",
            standard="One of two supplies that can be changed while the server runs, sold in sizes from 800 to 3,200 W.", expert="1+1 hot-swap PSU, 800 to 3,200 W.")

REGIONS = [
    _r("drives", "drive", "Drives", (2, 2, 13, 36), dict(
        novice="The drives at the front, where data stays when the power is off. They hold far more than memory does, and reading from them is many times slower. "
               "In this story they give 100 gigabytes a second together.",
        standard="Up to 16 flash drives in this front; Dell also lists a front with 24. The twin assumes 100 GB/s for all of them together, about a tenth of the slower memory.",
        expert="16 × E3.S Gen6 (24-bay front also listed). 100 GB/s aggregate assumed."), grid=[2, 8]),
    _r("fans-a", "fan", "Fans", (19, 2, 9, 12), _FANS),
    _r("fans-b", "fan", "Fans", (19, 26, 9, 12), _FANS),
    _r("slots-a", "memory", "Memory slots 1 to 8", (33, 2, 32, 11), _SLOTS, grid=[8, 1]),
    _r("processor", "cpu", "The processor", (33, 17, 32, 7), dict(
        novice="The one processor. It can do nothing with data until the data has reached it, so when the memory runs out of what it needs, it waits for the drives.",
        standard="One 6th generation AMD EPYC with up to 256 cores. All sixteen memory channels end here, so the speed shown is what the cores share.",
        expert="Single EPYC 9006, up to 256c. 4.0 or 6.4 GB/s a core.")),
    _r("slots-b", "memory", "Memory slots 9 to 16", (33, 28, 32, 10), _SLOTS, grid=[8, 1]),
    _r("cards", "card", "Slots for cards", (70, 2, 14, 17), dict(
        novice="Places for extra cards, such as the one that connects the server to the network.",
        standard="Up to four wide card slots of the sixth PCIe generation, or three wide and two narrow. Data that comes over the network arrives here.",
        expert="4 × Gen6 x16, or 3 × x16 + 2 × x8.")),
    _r("boot-card", "card", "Start-up drives", (70, 22, 14, 16), dict(
        novice="Two small drives that hold only the operating system, so that the big drives are free for the data.",
        standard="A card with two small mirrored drives for the operating system, apart from the data drives.", expert="BOSS, 2 × M.2 RAID 1.")),
    _r("supply-1", "power", "Supply 1", (87, 2, 11, 17), _PSU),
    _r("supply-2", "power", "Supply 2", (87, 22, 11, 16), _PSU),
    _r("job-data", "ledger", "The job's data, a quarter TB to a square", (2, 42, 60, 12), dict(
        novice="Not a part of the server. It is the program's data, drawn as twelve squares. Green squares are in memory and in use. Orange squares are in use and have to be "
               "fetched from the drives. Grey squares are not needed just now.",
        standard="Drawn here, not a part. Green is data in memory that the work reads, orange is data the work reads from the drives, and grey is data nobody is asking for.",
        expert="Not hardware. Green: working set in DRAM. Orange: working set on flash. Grey: cold."), grid=[12, 1]),
    _r("pass-clock", "ledger", "One pass over the work", (66, 42, 32, 12), dict(
        novice="A stopwatch, drawn here and not a part. It shows how long the program needs to read once through everything it is working on. The full bar is 12 seconds.",
        standard="A stopwatch drawn here, not a part: the seconds to read the busy data once, at the best speed each source can give. A full bar is 12 seconds.",
        expert="Not hardware. Best-case scan time; full scale 12 s."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="r9815", name="PowerEdge R9815", tagline="A 2U server with one processor and sixteen memory slots",
    height=56, left_caption="Front: drives", right_caption="Rear: cards and power",
    kind_labels={"drive": "drives", "fan": "fans", "memory": "memory slots", "cpu": "processor", "card": "cards", "power": "power supplies",
                 "ledger": "a measure, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a server, a computer that runs in a rack and works for many people at once. It has one very large processor and sixteen slots for memory. Memory is where "
               "the data being worked on is kept, because it is much quicker than a drive. Two kinds of module fit into the slots. One kind is big, and one kind is "
               "fast. All sixteen have to be the same, so a buyer gets a lot of memory or fast memory, and has to know beforehand how much data the work really uses.",
        plain="A server with one big processor and sixteen memory slots. Fill them with big modules for 4 terabytes, or with fast ones for 2. The fast ones are better "
              "only if the work fits into 2 terabytes. If it doesn't, the server keeps waiting for its drives.",
        standard="The PowerEdge R9815 is a 2U server with one processor of up to 256 cores and sixteen memory slots. The slots take 4 TB of ordinary modules, or 2 TB of modules "
                 "that are 1.6 times as fast, and the two can't be mixed. Work that fits into 2 TB runs faster on the fast ones. Work that is only a little larger runs "
                 "slower on them, because the rest comes from the drives.",
        technical="One EPYC 9006, 16 channels at one DIMM each. 4 TB of RDIMM at 8,000 MT/s (1,024 GB/s) or 2 TB of MRDIMM at 12,800 (1,638 GB/s). With 100 GB/s of drives the "
                  "crossover is a working set of 2.08 TB.",
        expert="1S 2U, 16 × 1DPC. RDIMM-8000 to 4 TB, MRDIMM-12800 to 2 TB, no mixing. Size the working set first."),
    stats=[Stat(label="Processor", value="one, up to 256 cores"), Stat(label="Memory slots", value="16, one to a channel"),
           Stat(label="Big modules", value="4 TB, up to 1,024 GB/s"), Stat(label="Fast modules", value="2 TB, up to 1,638 GB/s"),
           Stat(label="Mixing them", value="not supported"), Stat(label="Height", value="2U")],
)
