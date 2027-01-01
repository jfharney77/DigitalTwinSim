"""Two laptops from above without their covers, and the work that is poured into them.

One small square is one gigabyte everywhere on the map. The fans, the battery and
the drive of the XPS lie as a reviewer described them. The other laptop is a type
and no particular machine, so its parts are only sorted, not placed.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_FAN = dict(novice="One of two fans in the back corners. They blow out the warmth of the one chip between them.",
            standard="One of two fans in the rear corners, joined by a heat pipe over the chip.",
            expert="Rear-corner fan, shared heat pipe.")

REGIONS = [
    _r("ordinary", "laptop", "An ordinary fast laptop", (2, 2, 26, 54), dict(
        novice="A laptop of the usual kind for games and heavy work, drawn to compare with. It has a graphics card with its own small memory, and a larger memory for everything else.",
        standard="The usual kind, drawn for comparison: a graphics card with 12 GB of its own, and 32 GB for the processor.",
        expert="Reference: discrete GPU, 12 GB VRAM, 32 GB system RAM.")),
    _r("card", "chip", "Graphics card", (4, 6, 22, 7), dict(
        novice="The part that draws pictures and runs language models. It works fast on what lies in its own memory, and only there.",
        standard="A card such as the RTX 5070 Ti for laptops. It is fast on what lies in its own memory.",
        expert="Laptop dGPU, RTX 5070 Ti class."), parent="ordinary"),
    _r("card-memory", "memory", "The card's own memory", (4, 14.5, 22, 12), dict(
        novice="Twelve gigabytes that only the card uses. It is more than twice as quick as the memory of the laptop on the right.",
        standard="12 GB at 672 GB/s, for the card alone.",
        expert="12 GB VRAM, 672 GB/s."), parent="ordinary", grid=[6, 2]),
    _r("ram", "memory", "The laptop's memory", (4, 31, 22, 15), dict(
        novice="Thirty-two gigabytes for Windows and all programs. What lies here reaches the graphics card only by a narrow road.",
        standard="32 GB at 89.6 GB/s for the processor. The card reaches it only slowly.",
        expert="32 GB system RAM, 89.6 GB/s; offload target."), parent="ordinary", grid=[8, 4]),
    _r("processor", "chip", "Processor", (4, 47.5, 22, 7), dict(
        novice="The chip that runs Windows and the programs. It has nothing to do with the graphics card's memory.",
        standard="A separate chip that runs Windows and the programs from the lower memory.",
        expert="Host CPU."), parent="ordinary"),
    _r("work", "work", "The work, 77 GB", (34, 2, 22, 29), dict(
        novice="Not a part. It is what the laptop is asked to hold, one square for each gigabyte: 63 of a language model and 14 of Windows and programs. Yellow squares lie where the graphics part "
               "works fastest, orange ones elsewhere in the memory, blue ones are Windows, and black ones have no room.",
        standard="Drawn here, not a part: 63 GB of a language model and 14 GB of Windows. Yellow: in graphics memory. Orange: in the rest of the memory. Blue: Windows. Black: no room.",
        expert="Working set, 1 GB a cell. Yellow resident, orange offloaded, blue OS, black unplaced."), grid=[11, 7]),
    _r("speed", "count", "Graphics reads its memory at", (34, 35, 22, 9.5), dict(
        novice="Not a part. It tells how much the graphics part can read in one second. The full bar is the card on the left.",
        standard="Drawn here, not a part: how fast the graphics part reads its own share. The full bar is the card's 672 GB/s.",
        expert="GPU memory bandwidth, scaled to 672 GB/s."), gauge="right"),
    _r("share", "count", "Kept for graphics", (34, 48.5, 22, 7.5), dict(
        novice="Not a part. It is a setting: how much of the one memory belongs to the graphics part. On the ordinary laptop nobody can change it.",
        standard="A setting, not a part: how much of the one memory is kept for graphics. NVIDIA advises leaving 16 GB to Windows.",
        expert="GPU carveout, set in firmware or the NVIDIA App."), gauge="right"),
    _r("laptop", "laptop", "XPS 16 Creator Edition, from above", (62, 2, 36, 54), dict(
        novice="The laptop this page is about, without its cover, with the hinge at the top. It is 18 millimetres thick and weighs two kilograms.",
        standard="The XPS 16 Creator Edition without its cover, hinge at the top. 17.8 mm thick, 2.02 kg.",
        expert="DX16263, 17.8 mm, 2.02 kg.")),
    _r("fan-left", "fan", "Fan", (64, 6, 7.5, 10), _FAN, parent="laptop"),
    _r("chip", "chip", "One chip: processor and graphics", (73, 6, 14, 10), dict(
        novice="One chip that does both jobs. One side of it runs Windows and the programs, the other draws pictures and runs language models. Both reach the same memory.",
        standard="NVIDIA's RTX Spark N1X: up to 20 Arm cores and a graphics part in one package, on one memory.",
        expert="N1X, 18 or 20 Arm cores, 5,120 or 6,144 CUDA cores."), parent="laptop"),
    _r("fan-right", "fan", "Fan", (88.5, 6, 7.5, 10), _FAN, parent="laptop"),
    _r("memory", "memory", "One memory for everybody", (64, 18, 32, 24), dict(
        novice="The one memory. There are 128 squares, one for each gigabyte of the largest version. Smaller versions fill only the first rows. It sits right beside the chip and nothing can be added. Green squares are free.",
        standard="The shared LPDDR5X, drawn as the 128 GB of the largest version. Smaller ones fill only the first rows. In the machine it lies in one package with the chip, so it cannot be changed. Green: free.",
        expert="On-package LPDDR5X-9400, 32, 64 or 128 GB, about 300 GB/s."), parent="laptop", grid=[16, 8]),
    _r("battery", "cell", "Battery", (64, 44, 21, 10), dict(
        novice="The battery fills the front half, under the hands. It is about the largest that may be taken into an aircraft cabin.",
        standard="99 Wh, in the front half under the palm rest.",
        expert="99 Wh."), parent="laptop"),
    _r("drive", "drive", "Drive", (87, 44, 9, 10), dict(
        novice="Keeps everything while the laptop is off. It is the one part inside that an owner can change for a larger one.",
        standard="An M.2 drive of 512 GB to 2 TB, the only part a buyer can replace later.",
        expert="M.2 SSD, the only upgradable part."), parent="laptop"),
]

ANATOMY = IdeaAnatomy(
    id="xps16-creator", name="XPS 16 Creator Edition", tagline="A 16-inch laptop in which processor and graphics share one memory",
    height=58, left_caption="Two chips, two memories", right_caption="One chip, one memory",
    kind_labels={"laptop": "laptops", "chip": "chips", "memory": "memory, one square a gigabyte", "work": "the work", "count": "a figure, not a part", "fan": "fans", "cell": "battery", "drive": "drive"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a thin, fast laptop with one unusual thing inside. A fast laptop normally has two memories, one for the graphics card and one for the rest. The card can only work quickly on what fits into its own, "
               "and that is small. Here both use one memory, and a setting says how much of it is for graphics. With the largest version, a language model that no other laptop's card could hold fits with room to spare. With "
               "the smallest version, everybody shares very little. The memory is part of the chip's package, so the choice is made once, in the shop.",
        plain="A laptop with one memory for processor and graphics together. At 128 GB it holds a very large language model. At 32 GB there is less room than in an ordinary laptop with a graphics card. Nothing can be added later.",
        standard="The XPS 16 Creator Edition uses NVIDIA's N1X chip, in which processor and graphics share one memory of 32, 64 or 128 GB. A setting divides it. At 128 GB a model of 63 GB lies wholly in the graphics share. "
                 "At 32 GB graphics gets 12 as delivered, and there is no second memory. The shared memory is also slower than a card's own, 300 GB/s against 672, and it cannot be added to.",
        technical="N1X with on-package LPDDR5X-9400, 300 GB/s, and an adjustable GPU carveout (12 of 32 and 32 of 64 as shipped). 128 GB holds 63 GB of weights. A 12 GB, 672 GB/s dGPU wins on anything that fits it.",
        expert="Unified memory: capacity over bandwidth. 128 GB is the version for models, 32 GB loses to 12 + 32. On-package, no upgrade."),
    stats=[Stat(label="Memory", value="32, 64 or 128 GB, one for all"), Stat(label="Kept for graphics", value="12 of 32, 32 of 64 as delivered"), Stat(label="Memory speed", value="up to 300 GB/s"),
           Stat(label="Price", value="$3,799.99 to $6,999.99 on 2026-12-30"), Stat(label="Battery", value="99 Wh"), Stat(label="Weight", value="2.02 kg")],
)
