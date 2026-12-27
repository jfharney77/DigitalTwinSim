"""Server-anatomy data: the Dell PowerEdge R6615 as a block map.

A plan view with the front at the LEFT: the drive bays, the four fans, the
one processor with its twelve DIMM slots (six on each side, one per channel),
the three PCIe slots and the two power supplies. A logical drawing, not
millimetres: Dell's pages read for this twin give counts, not positions.
"""

from __future__ import annotations

from .engine import DIMMS, ceiling_gbs
from .leveling import L
from .models import ServerAnatomy, ServerRegion, SourceLink, Stat
from .product import BUS_MTS, CHANNELS, MAX_CAPACITY_GB, SHOP_URL, SLOTS, SPEC_URL

__all__ = ["ANATOMY", "INTRO", "INTRO_TITLE"]

ONE = ceiling_gbs(1)
FULL = ceiling_gbs(CHANNELS)


def _dimm(n: int) -> ServerRegion:
    i = n - 1
    y = 1 + i * 2.2 if i < 6 else 30 + (i - 6) * 2.2
    side = "above" if i < 6 else "below"
    return ServerRegion(
        id=DIMMS[i], kind="dimm", label=f"DIMM A{n}", x=32, y=round(y, 1), w=28, h=2,
        description=L(
            novice=(
                f"Memory slot A{n}, drawn {side} the processor. It is the only slot on its channel, the "
                f"processor's private path to this stick. A stick of any size here adds {ONE:g} GB a second "
                f"to what the server can read."
            ),
            standard=(
                f"Slot A{n}: the only DDR5 RDIMM slot on its channel. A module here adds {ONE:g} GB/s of "
                f"ceiling whatever its size, at {BUS_MTS} MT/s."
            ),
            expert=f"A{n}: 1 DPC, {BUS_MTS} MT/s, {ONE:g} GB/s.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r6615",
    name="Dell PowerEdge R6615",
    vendor="Dell Technologies",
    form_factor="1U one-socket server",
    generation="4th generation AMD EPYC",
    year=2023,
    width=100,
    height=44,
    regions=[
        ServerRegion(
            id="drives", kind="storage", label="Front drive bays", x=1, y=1, w=13, h=42,
            description=L(
                novice=(
                    "The drives, at the front of the server. You choose one layout when you order: four "
                    "large 3.5-inch disks, eight or ten small 2.5-inch drives, or up to sixteen of the "
                    "newer, thinner E3.S flash drives. Two more drives can go at the back."
                ),
                standard=(
                    "Front: up to 4 x 3.5-inch, 8 x 2.5-inch NVMe, 10 x 2.5-inch, 14 x E3.S or 16 x E3.S. "
                    "Rear: up to 2 x 2.5-inch or 2 x E3.S. The cage does not change the memory."
                ),
                expert="4 x 3.5 / 8 or 10 x 2.5 / 14 or 16 x E3.S; rear 2 x 2.5 or 2 x E3.S.",
            ),
        ),
        *[
            ServerRegion(
                id=f"fan{n}", kind="cooling", label=f"Fan {n}", x=17, y=1 + (n - 1) * 10.75, w=9, h=9.75,
                description=L(
                    novice=(
                        f"Fan {n} of four. They pull air in over the drives and push it across the memory and "
                        f"the processor. You can replace one without switching the server off."
                    ),
                    standard=(
                        f"Fan {n} of up to four hot-plug fans. The US shop page lists one choice, \"4 Very "
                        f"High Performance Fan for 1 CPU\"."
                    ),
                    expert=f"Fan {n} of 4, hot plug, VHP.",
                ),
            )
            for n in (1, 2, 3, 4)
        ],
        ServerRegion(
            id="cpu", kind="cpu", label="EPYC 9004 (one socket)", x=32, y=15.5, w=28, h=13,
            description=L(
                novice=(
                    "The one processor, a 4th-generation AMD EPYC with 16 to 128 cores on Dell's page. All "
                    f"its memory hangs off twelve channels. It runs them at {BUS_MTS} million transfers a "
                    f"second, so {FULL:g} GB a second is the most it can read, shared by every core."
                ),
                standard=(
                    f"One 4th-generation EPYC, 16 to 128 cores and 200 to 400 W on the US shop page, every "
                    f"line marked DDR5-4800. Twelve channels at one module each: {FULL:g} GB/s at most. Up to "
                    f"240 W the page allows a smaller heat sink; above that only the High Performance "
                    f"Heatsink, V2."
                ),
                expert=f"1S EPYC 9004, 16-128C, 200-400 W; 12 ch at 1 DPC, {FULL:g} GB/s.",
            ),
        ),
        *[_dimm(n) for n in range(1, SLOTS + 1)],
        *[
            ServerRegion(
                id=f"slot{n}", kind="riser", label=f"PCIe slot {n}", x=66, y=1 + (n - 1) * 14.33, w=15, h=13.3,
                description=L(
                    novice=(
                        f"Expansion slot {n} of up to three, for network or storage cards. How many slots you "
                        f"get, and how fast each one is, depends on the riser you order."
                    ),
                    standard=(
                        f"Slot {n} of up to three, x16 connector, Gen5 or Gen4 by riser. The shop page's "
                        f"selected riser is Config 1: 2 x8 LP + 1 x16 LP."
                    ),
                    expert=f"Slot {n}: up to x16 Gen5, by riser.",
                ),
            )
            for n in (1, 2, 3)
        ],
        *[
            ServerRegion(
                id=f"psu{n}", kind="power", label=f"Power supply {n}", x=85, y=1 + (n - 1) * 21.5, w=14, h=20.5,
                description=L(
                    novice=(
                        f"Power supply {n} of two. With both fitted, either one can fail or be unplugged and "
                        f"the server keeps running. Dell's page selects only one by default."
                    ),
                    standard=(
                        f"Supply {n} of two bays: 700, 800, 1,100, 1,400 or 1,800 W, hot swap, 1+0 or 1+1. The US "
                        f"page's selected build is a single 800 W unit, which is not redundant."
                    ),
                    expert=f"PSU {n}: 700-1800 W; default 1+0 at 800 W.",
                ),
            )
            for n in (1, 2)
        ],
    ],
    stats=[
        Stat(label="Form factor", value="1U, one socket; 42.8 x 482 x 772.11 mm with bezel; 20.4 kg at most"),
        Stat(label="Processor", value="One 4th generation AMD EPYC 9004, up to 128 cores"),
        Stat(label="Memory", value=f"{SLOTS} DDR5 RDIMM slots, one per channel; 3 TB ({MAX_CAPACITY_GB:,} GB) at most"),
        Stat(label="Memory speed", value=f"Up to {BUS_MTS} MT/s; sold with 5600 or 6400 MT/s modules"),
        Stat(label="Bandwidth ceiling", value=f"12 x 4.8 GT/s x 8 B = {FULL:g} GB/s at every full build; arithmetic, not measured"),
        Stat(label="PCIe", value="Up to three slots with x16 connectors, Gen5 or Gen4"),
        Stat(label="Cooling", value="Up to four hot-plug fans; Dell's India page names a direct liquid cooling configuration"),
        Stat(label="Availability", value="On Dell's US shop page with an Add to Cart button, read 2026-12-19"),
    ],
    sources=[
        SourceLink(label="Dell US shop page: PowerEdge R6615 (configurator)", url=SHOP_URL),
        SourceLink(label="Dell India shop page: PowerEdge R6615 (full specification)", url=SPEC_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge R6615 is a slim server, about 4 centimetres tall, with one AMD processor. Its "
            "memory has an unusually simple rule. The processor has twelve paths to memory and the board has "
            "twelve slots, one at the end of each path. Fill all twelve and the server reads memory as fast "
            "as it ever will, whether the sticks are tiny or huge. So there is only one thing to choose: how "
            "big each stick is. The catch comes later. A full board has no empty slot, so making it bigger "
            "means taking every stick out."
        ),
        plain=(
            "A slim one-processor AMD server with twelve memory slots on twelve memory channels. Fill them "
            "all and the speed limit is the same for every stick size, so size is the only choice. A full "
            "board has no spare slot, so growing it means replacing every stick."
        ),
        standard=(
            f"A 1U, one-socket server for 4th-generation AMD EPYC with twelve DIMM slots, one per memory "
            f"channel. Every full build has the same {FULL:g} GB/s ceiling, from 192 GB to 3 TB, so module "
            f"size is the only capacity choice. The price is growth: a full board has no slot to add to, so "
            f"doubling it replaces all twelve modules."
        ),
        technical=(
            f"1U 1S EPYC 9004, 12 channels at 1 DPC, {BUS_MTS} MT/s: {FULL:g} GB/s from 192 to 3,072 GB. No "
            f"2 DPC trade, and no in-place growth once all channels are populated."
        ),
        expert=f"1U 1S EPYC 9004, 12 x 1 DPC: {FULL:g} GB/s at any size; growth means 12 out, 12 in.",
    ),
)

INTRO_TITLE = L(
    novice="One choice: how big each memory stick is",
    standard="Twelve slots, twelve channels, one choice",
    expert="12 x 1 DPC: size is the only variable",
)

INTRO = L(
    novice=(
        "Watch one server's memory being filled. First one stick, then six, then all twelve, using bigger "
        "and bigger sticks. Two numbers matter: how much the memory holds, and how fast it can be read. The "
        "first keeps growing. The second stops as soon as the twelfth slot is filled. Then pick another "
        "story to see what happens when a full server has to grow."
    ),
    plain=(
        "Fill the board one way, then another, and watch two numbers: how much memory there is and how fast "
        "it can be read. Speed stops rising at the twelfth stick. Size keeps going."
    ),
    standard=(
        f"Eight builds: one module, six, then twelve at 16, 64, 128 and 256 GB. The ceiling reaches {FULL:g} "
        f"GB/s with the twelfth slot and stays there while capacity grows sixteen times. Two more stories "
        f"double a 768 GB server, once from a full board and once from a half-filled one."
    ),
    technical=f"1, 6 and 12 modules, then size only: {FULL:g} GB/s from 192 to 3,072 GB. Two growth scenarios.",
    expert=f"Fill 12; scale size; {FULL:g} GB/s flat.",
)
