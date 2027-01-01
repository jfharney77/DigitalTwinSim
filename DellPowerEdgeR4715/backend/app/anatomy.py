"""The R4715 seen from above, front at the left, with its processor drawn as four blocks of eight cores.

Outlines were traced by eye on Dell's picture on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import BLOCK, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_FANS = dict(novice="Four of the eight fans. They pull cool air in over the drives and push it across the memory and the processor. There is no water in this server.",
             standard="Four of eight fan modules. The server is cooled by air alone.", expert="Four of eight fan modules. Air only.")
_MEMORY = dict(novice="Twelve of the 24 slots for memory. Memory is where a database wants its data, because it is far quicker than any drive.",
               standard="Twelve of 24 memory slots. The test machine had 384 GB in all, and the server takes up to 1.5 TB.", expert="12 of 24 DDR5 RDIMM slots. 384 GB as tested, 1.5 TB max.")
_PSU = dict(novice="One of two power supplies. If one stops, the other can carry the server.", standard="One of two supplies, of 800 or 1,100 W, exchangeable while the server runs.",
            expert="Hot-plug PSU, 800 or 1,100 W, 1+1.")
_WHAT = {1: "first", 2: "second", 3: "third", 4: "last"}


def _cores(i: int) -> dict[str, str]:
    first, last = (i - 1) * BLOCK + 1, i * BLOCK
    return dict(
        novice=f"The {_WHAT[i]} eight cores, one square for each. The number under them is how many thousand orders a minute they added when they were there. Grey means this processor doesn't have them.",
        standard=f"Cores {first} to {last}. The reading is what this block of eight added, in thousands of orders a minute. Grey blocks are not in the processor.",
        expert=f"Cores {first} to {last}; reading is the marginal NOPM.")


REGIONS = [
    _r("drives", "drive", "8 drives", (2, 2, 10, 54), dict(
        novice="The drives at the front, where the data is kept for good. When the memory is too small for the database, it has to fetch from here, and that takes longer.",
        standard="Eight NVMe drives, as in the test. The server can also be bought with eight 2.5-inch SAS bays or four 3.5-inch ones.", expert="8 × U.2 NVMe as tested; 8 × 2.5-inch or 4 × 3.5-inch otherwise."),
       grid=[1, 8]),
    _r("fans-1", "fan", "Fans 1 to 4", (15, 2, 7, 22.5), _FANS),
    _r("fans-2", "fan", "Fans 5 to 8", (15, 33.5, 7, 22.5), _FANS),
    _r("memory-1", "memory", "Memory, one side of the processor", (26, 2, 45, 9.5), _MEMORY, grid=[12, 1]),
    _r("processor", "cpu", "The processor, in blocks of eight cores", (26, 14.5, 45, 29), dict(
        novice="The part that does the work. This server has one, and it can have 8, 16, 24 or 32 cores. All four kinds fit the same socket.",
        standard="One AMD EPYC 9005 processor with at most 32 cores. Four models fit, and they were all tested in this server.", expert="1 × EPYC 9005, 32 cores at most.")),
    *[_r(f"cores-{i}", "core", f"{(i - 1) * BLOCK + 1} to {i * BLOCK}", (27 + 8.8 * (i - 1), 18, 8.2, 24.5), _cores(i), parent="processor", grid=[2, 4]) for i in (1, 2, 3, 4)],
    _r("cache", "cache", "Cache", (62.4, 18, 7.6, 24.5), dict(
        novice="A small and very fast store on the processor itself. What is found here doesn't have to be fetched from memory. It is twice as large on the two bigger processors.",
        standard="The processor's level 3 cache: 64 MB with 8 or 16 cores, 128 MB with 24 or 32.", expert="L3: 64 MB (9015, 9135), 128 MB (9255, 9335)."), parent="processor", gauge="up"),
    _r("memory-2", "memory", "Memory, the other side", (26, 46.5, 45, 9.5), _MEMORY, grid=[12, 1]),
    _r("result", "count", "Orders a minute", (76, 14.5, 10, 29), dict(
        novice="Not a part of the server. It is what the test counted: new orders taken in one minute. A full bar means as many as the 32-core manages on the same work.",
        standard="Drawn here, not a part. New orders a minute, against what 32 cores do on the same work.", expert="NOPM, scaled to the 32c result of the same profile. Not hardware."), gauge="up"),
    _r("riser", "card", "Card slots", (76, 2, 10, 9.5), dict(
        novice="Places for extra cards, up to three. Graphics cards are not among them.", standard="Up to three slots for cards. The server takes no graphics cards.", expert="Up to 3 × PCIe Gen5 x16. No GPUs.")),
    _r("boot", "card", "Boot module", (76, 46.5, 10, 9.5), dict(
        novice="A small part with two drives of its own, only for starting up. So the eight at the front are free for data.", standard="The BOSS-N1 module, which holds the operating system on two small mirrored drives.",
        expert="BOSS-N1 DC-MHS, RAID 1.")),
    _r("psu-1", "power", "Supply 1", (89, 2, 9, 12), _PSU),
    _r("network", "card", "Network card", (89, 17, 9, 11), dict(
        novice="The socket through which the shops send their orders and get their answers.", standard="The network card, on an OCP 3.0 slot at the rear.", expert="OCP 3.0 NIC.")),
    _r("management", "card", "Control card", (89, 31, 9, 10), dict(
        novice="A small computer that looks after the server, and that can be reached even when the server is off.", standard="The management card, which carries the remote controller.", expert="DC-SCM: iDRAC, TPM.")),
    _r("psu-2", "power", "Supply 2", (89, 44, 9, 12), _PSU),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_F = (421, 0, 1019, 813)

LIVE_PICTURES = [
    LivePicture(
        id="inside", label="Inside, from above",
        image_url="https://dl.dell.com/content/guides/public/Html/r4715_ism/images/GUID-95428770-F671-40E5-B2E9-7F052DC91949-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/poweredge-r4715/r4715_ism/inside-the-system?guid=guid-fff3b41f-fdb8-4981-9d57-25ad3353da81&lang=en-us",
        page_label="Inside the system, Dell PowerEdge R4715 Installation and Service Manual",
        width=1236, height=1679, front="bottom", credit="Dell Technologies, shown from dell.com",
        caption="The R4715 with its lid off and no card slots fitted. The front is at the bottom, and one processor sits between two banks of memory.",
        hotspots=[outline("processor", (624, 321, 709, 429), _F, 10, "CPU"),
                  outline("memory-1", (537, 309, 620, 441), _F, 3, "Memory module slots"),
                  outline("memory-2", (710, 309, 793, 441), _F, 3, "Memory module slots"),
                  outline("fans-1", (552, 490, 720, 572), _F, 2, "Cooling fans"),
                  outline("fans-2", (722, 490, 890, 572), _F, 2, "Cooling fans"),
                  outline("drives", (505, 656, 936, 767), _F, None, None, "Dell numbers the backplane behind the drive bays, 1 and 11, and not the bays."),
                  outline("boot", (678, 85, 757, 181), _F, 4, "BOSS-N1 DC-MHS"),
                  outline("network", (607, 84, 676, 171), _F, 5, "OCP 3.0 NIC card"),
                  outline("management", (758, 86, 836, 181), _F, 7, "DC-SCM card"),
                  outline("psu-1", (531, 70, 593, 247), _F, 6, "Power supplies"),
                  outline("psu-2", (845, 70, 907, 247), _F, 6, "Power supplies")]),
]

ANATOMY = IdeaAnatomy(
    id="r4715", name="PowerEdge R4715", tagline="A 1U server with one processor of at most 32 cores",
    height=58, left_caption="Front: drives", right_caption="Rear: network and power",
    kind_labels={"drive": "drives", "fan": "fans", "memory": "memory", "cpu": "processor", "core": "blocks of eight cores", "cache": "cache", "count": "a count, not a part",
                 "card": "cards", "power": "power supplies"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a small server, the kind a company of a few hundred people might run its orders on. It has one processor, and four sizes of it fit: 8, 16, 24 or 32 cores. A core is a part that "
               "can work on something of its own. A reviewer ran the same database on all four. With 24 cores it did nine tenths of what it did with 32. The last eight cores are a quarter of the "
               "processor and brought a tenth of the work. When the data was mostly on the drives, though, they brought almost a fifth.",
        plain="A small server with one processor. Tested with 8, 16, 24 and 32 cores on the same database, 24 did nine tenths of the work of 32. The largest pays off when the data doesn't fit in memory.",
        standard="The PowerEdge R4715 is a 1U server with one AMD processor of at most 32 cores. In a test on Dell's site one MariaDB database took 1,017,429 new orders a minute with 24 cores and "
                 "1,133,714 with 32: the last quarter of the cores brought a tenth of the work. When the drives did more of the work, the last eight cores were worth nearly twice that share.",
        technical="1U, 1S EPYC 9005 up to 32 cores, 24 DIMM slots. MariaDB TPC-C at 8, 16, 24 and 32 cores: 481k, 737k, 1,017k, 1,134k NOPM CPU-bound; 296k, 493k, 741k, 910k I/O-bound.",
        expert="24c reaches 89.7% of 32c CPU-bound, 81.4% I/O-bound. L3 doubles at 24c."),
    stats=[Stat(label="Processor", value="one, 8 to 32 cores"), Stat(label="Best result, data in memory", value="1,133,714 orders a minute"), Stat(label="The same with 24 cores", value="1,017,429"),
           Stat(label="Cache", value="64 MB, or 128 from 24 cores up"), Stat(label="Memory", value="24 slots, 1.5 TB at most"), Stat(label="Processor's power", value="125 to 210 W"), Stat(label="Height", value="1U")],
)
