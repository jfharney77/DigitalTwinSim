"""A laptop with its bottom cover off, five years above it and the order form beside it.

In the memory grid yellow is in use, green is spare and dark was never bought. Orange is what doesn't fit.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, YEARS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_YEAR = dict(
    novice="One year of the laptop's life. The reading says how much memory the programs want in that year. Green means that there is enough, orange that there isn't.",
    standard="A year of the story and what the programs want in it. Green: it fits. Orange: it is more than the laptop has. The figures are assumed.",
    expert="Assumed working set by year; orange exceeds installed capacity.")

REGIONS = [
    *[_r(f"year-{y}", "calendar", f"Year {y}", (1 + 19.85 * i, 1, 18.6, 10.5), _YEAR, gauge="right") for i, y in enumerate(YEARS)],
    _r("laptop", "chassis", "The laptop, seen from below with its cover off", (1, 15.5, 67, 24.5), dict(
        novice="A thin laptop of 1.4 kilograms whose lid folds round to the back, so that it can be used as a tablet. Six screws hold its bottom cover.",
        standard="The Dell Pro 7 13 2-in-1 from below, with the cover off. A drawing of what matters here, and not of every part.",
        expert="Dell Pro 7 13 2-in-1, base cover removed. Schematic.")),
    _r("usb", "removable", "USB-C ports", (2.5, 19.5, 10.5, 19), dict(
        novice="The oval sockets for the charger and other plugs. They wear out, so Dell made them easy to change: each is held by screws.",
        standard="The USB-C ports. Each is held by Phillips screws and can be replaced by itself.",
        expert="Modular USB-C, screwed."), parent="laptop"),
    _r("processor", "chip", "Processor", (16, 19.5, 11, 19), dict(
        novice="The chip that does the work. It can only work on what is in memory. When something has to come from the drive first, it waits.",
        standard="The processor. It works from memory and waits whenever something has to be fetched from the drive.",
        expert="Core Ultra Series 3 SoC; stalls on page-ins."), parent="laptop"),
    _r("memory", "soldered", "Soldered memory", (31, 19.5, 18.5, 19), dict(
        novice="The laptop's workbench, drawn as squares of one gigabyte. Yellow is in use and green is spare. Dark squares were not ordered, and there is no way to add them later.",
        standard="Memory chips soldered to the main board, one square for each GB. Yellow: in use. Green: spare. Dark: not bought. Nothing can be added.",
        expert="LPDDR5X-8533, soldered. 1 GB per cell; dark cells not populated."), grid=[8, 4], parent="laptop"),
    _r("drive", "removable", "Drive", (53.5, 19.5, 13, 19), dict(
        novice="Where files are kept when the laptop is off. When memory runs short, the laptop also parks work here, in orange. That is slow. A larger drive doesn't make it faster.",
        standard="The drive, which can be replaced. When memory runs out, the system parks part of its work here, orange. It is far slower than memory, whatever its size.",
        expert="M.2 SSD. Orange: paged-out working set."), grid=[4, 2], parent="laptop"),
    _r("technician", "person", "A technician with a screwdriver", (1, 44.5, 67, 10), dict(
        novice="Someone from the IT department. They can change what is held by screws. Drawn here, and not a part of the laptop.",
        standard="Drawn here, not a part. Reaches everything that is held by screws.", expert="Field service.")),
    _r("order", "form", "The order form", (72.5, 15.5, 26.5, 24.5), dict(
        novice="The form that was filled in on the first day. It asks how much memory the laptop should have for the rest of its life.",
        standard="The order form with its three memory sizes and Dell's US prices.", expert="Configurator, memory line.")),
    _r("order-16", "choice", "16 GB", (74, 19.5, 23.5, 5.8), dict(
        novice="Comes with the laptop at no extra cost.", standard="Included in the price of $2,301.", expert="Base."), parent="order"),
    _r("order-32", "choice", "32 GB", (74, 26.1, 23.5, 5.8), dict(
        novice="Twice as much, for 540 dollars more.", standard="$540 on top of the basic price.", expert="+$540."), parent="order"),
    _r("order-64", "choice", "64 GB", (74, 32.7, 23.5, 5.8), dict(
        novice="Four times as much, for 1,610 dollars more. Meant for people who run very large programs.", standard="$1,610 on top of the basic price.", expert="+$1,610."), parent="order"),
    _r("way-out", "cost", "What would help, and its price", (72.5, 44.5, 26.5, 10), dict(
        novice="Not a part. It says what could still be done about the memory at this point, and what that costs.",
        standard="A note, not a part: the remedy that is open at this point, with its price. What a new main board would cost wasn't found.", expert="Remaining remedy and cost.")),
]

ANATOMY = IdeaAnatomy(
    id="pro-7-13-2in1", name="Dell Pro 7 13 2-in-1", tagline="A thin folding laptop for offices, with its memory soldered in place",
    height=55.5, left_caption="Later: what a screwdriver can do", right_caption="The first day: what the form can do",
    kind_labels={"calendar": "the years, and what is wanted", "chassis": "the laptop", "removable": "held by screws", "chip": "processor", "soldered": "soldered on", "person": "a technician",
                 "form": "order form", "choice": "memory sizes on offer", "cost": "a note, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a light laptop whose lid folds right round. To make it thin, Dell melts the memory onto the main board. That makes one small line on the order form very important. It asks how much "
               "memory you want, and your answer holds for as long as you keep the laptop. Sixteen gigabytes are plenty today. If the programs grow, they may be too little in the fourth year, and then "
               "nothing can be added. The odd thing is that the charging sockets of the same laptop come out with a screwdriver.",
        plain="A thin laptop whose memory can't be added to later. What you order on the first day has to last for all its years. Other parts, like the USB-C sockets and the drive, can be changed.",
        standard="The Dell Pro 7 13 2-in-1 has 16, 32 or 64 GB of memory, soldered to the main board. The order form is therefore a forecast. In this twin's story 16 GB are enough for three years and too "
                 "little from the fourth. A larger size costs $540 on the first day. Later only a new laptop from $2,301 is left. If the need doesn't grow, the $540 were spent for nothing.",
        technical="Soldered LPDDR5X-8533 in 16, 32 or 64 GB; M.2 SSD and screwed USB-C ports are replaceable. The trace runs an assumed working set from 12 to 24 GB over five years. At 16 GB the excess is "
                  "paged from year 4.",
        expert="Non-upgradeable LPDDR5X. Capacity is a real option priced at $540 against a $2,301 replacement: worth it above a 23.5% chance of outgrowing 16 GB."),
    stats=[Stat(label="Memory", value="16, 32 or 64 GB, soldered"), Stat(label="Price with 16 GB", value="from $2,301"), Stat(label="For 32 GB", value="$540 more"), Stat(label="For 64 GB", value="$1,610 more"),
           Stat(label="Weight", value="from 1.38 kg"), Stat(label="Battery", value="55.8 Wh")],
)
