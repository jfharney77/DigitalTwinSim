"""The R6615's options as Dell's two shop pages list them (read 2026-12-19)."""

from __future__ import annotations

from .engine import DIMMS
from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory", name="Memory",
        blurb=L(
            novice="Twelve slots and one real decision: how big each memory stick is. Fill all twelve for full speed.",
            standard="Twelve DDR5 RDIMM slots, one per channel. Fill all twelve, then choose a size: every full build has the same ceiling.",
            expert="12 x RDIMM, 1 DPC, 460.8 GB/s at any size.",
        ),
        limits="3 TB at most. All modules the same size. 5600 and 6400 MT/s modules both run at 4800.",
        region_ids=DIMMS,
        options=[
            CatalogOption(id="16", name="16 GB RDIMM, single rank", summary="192 GB with twelve.", details="The smallest full board. It already has the server's maximum bandwidth."),
            CatalogOption(id="32", name="32 GB RDIMM, dual rank", summary="384 GB with twelve.", details="The same capacity as six 64 GB modules, with twice the ceiling."),
            CatalogOption(id="64", name="64 GB RDIMM, dual rank", summary="768 GB with twelve. The US page's selected module.", details="Doubling this board later means replacing all twelve."),
            CatalogOption(id="128", name="128 GB RDIMM", summary="1,536 GB with twelve, or 768 GB with six.", details="Quoted from Dell's manual in this twin's specification; it was not among the modules read on the shop page."),
            CatalogOption(id="256", name="256 GB RDIMM", summary="3,072 GB with twelve, Dell's 3 TB maximum.", details="The size follows from 3 TB over twelve slots. Reading it all once takes 6.67 seconds at the ceiling."),
        ],
    ),
    CatalogCategory(
        id="processor", name="Processor",
        blurb=L(
            novice="One AMD chip with 16 to 128 cores. The cores share one fixed memory speed, so more cores means less for each.",
            standard="One 4th-generation EPYC, 16 to 128 cores. The ceiling is fixed, so the core count sets each core's share.",
            expert="1S EPYC 9004, 16-128C, 200-400 W.",
        ),
        limits="The US page listed 21 processors, two of them no longer available, and a \"more\" link that may hide others.",
        region_ids=["cpu"],
        options=[
            CatalogOption(id="9174F", name="EPYC 9174F", summary="16 cores, 320 W.", details="28.8 GB/s of ceiling per core, the most on the page. Needs the High Performance Heatsink, V2."),
            CatalogOption(id="9224", name="EPYC 9224", summary="24 cores, 200 W. The page's selected processor.", details="19.2 GB/s per core. At 200 W it may use the smaller heat sink."),
            CatalogOption(id="9654", name="EPYC 9654", summary="96 cores, 360 W.", details="4.8 GB/s per core."),
            CatalogOption(id="9754", name="EPYC 9754", summary="128 cores, 360 W.", details="3.6 GB/s per core. The manual's thermal matrix lists it in its 400 W rows, a higher configurable limit, and asks for liquid cooling in the cages that take it."),
        ],
    ),
    CatalogCategory(
        id="cooling", name="Cooling",
        blurb=L(
            novice="Four fans and a choice of two metal coolers for the processor. The bigger one is needed for hotter chips.",
            standard="Four fans and one of two heat sinks. The shop page ties the smaller one to processors of 240 W or less.",
            expert="4 x VHP; HPR HSK up to 240 W, V2 above.",
        ),
        limits="Dell's thermal restriction matrix sets the room temperature by processor and drive cage, and asks for liquid cooling for some 400 W parts. It is on the first page, under the board.",
        region_ids=["fan1", "fan2", "fan3", "fan4", "cpu"],
        options=[
            CatalogOption(id="hs-v2", name="High Performance Heatsink, V2", summary="The page's selected heat sink; any processor.", details="The only one listed for processors above 240 W."),
            CatalogOption(id="hs", name="High Performance Heatsink", summary="\"CPU less than or equal to 240W\".", details="Of the processors read, only the EPYC 9224, 9254 and 9334 qualify."),
            CatalogOption(id="fans", name="4 Very High Performance Fan for 1 CPU", summary="The only fan choice shown.", details="Hot plug."),
        ],
    ),
    CatalogCategory(
        id="storage", name="Drive bays",
        blurb=L(
            novice="Pick one front layout: a few large disks, or more small fast ones.",
            standard="One front cage, from 4 x 3.5-inch to 16 x E3.S, and an optional rear pair.",
            expert="4 x 3.5 / 8, 10 x 2.5 / 14, 16 x E3.S; rear x2.",
        ),
        limits="No mid bay. The India page's maximum is 153.6 TB, with ten 2.5-inch drives.",
        region_ids=["drives"],
        options=[
            CatalogOption(id="8x25", name="8 x 2.5-inch", summary="The US page's selected chassis, with universal slots.", details="Up to 122.88 TB of NVMe."),
            CatalogOption(id="10x25", name="10 x 2.5-inch", summary="SAS, SATA or NVMe.", details="Up to 153.6 TB."),
            CatalogOption(id="4x35", name="4 x 3.5-inch", summary="SAS or SATA.", details="Up to 80 TB."),
            CatalogOption(id="16xe3", name="16 x E3.S", summary="NVMe direct.", details="Up to 122.88 TB."),
        ],
    ),
    CatalogCategory(
        id="power", name="Power supplies",
        blurb=L(
            novice="One supply or two. With two, the server survives losing either.",
            standard="One or two hot-swap supplies, 700 to 1,800 W. The selected build has one.",
            expert="1+0 or 1+1, 700-1800 W.",
        ),
        limits="The 700 W and 1,800 W units need a 200 to 240 V circuit.",
        region_ids=["psu1", "psu2"],
        options=[
            CatalogOption(id="800x1", name="One 800 W supply", summary="The US page's selected build.", details="Non-redundant: a failed supply or a pulled cord stops the server."),
            CatalogOption(id="800x2", name="Two 800 W supplies", summary="1+1, fully redundant.", details="100 to 240 V."),
            CatalogOption(id="1800x2", name="Two 1,800 W supplies", summary="1+1, the largest offered.", details="200 to 240 V only, with a C16 connector."),
        ],
    ),
]
