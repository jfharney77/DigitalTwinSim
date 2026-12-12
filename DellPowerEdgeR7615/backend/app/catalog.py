"""The R7615's options, grouped the way the configurator groups them, with
what Dell's pages say about each. Prose only; the rules live in rules.py."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Twelve memory slots, one per channel, and a speed the processor decides, whatever the label says.",
            standard="12 DDR5 RDIMM slots at one DIMM per channel; every label runs at 4800 MT/s on this processor.",
            expert="12 x DDR5 RDIMM, 1 DPC, 4800 MT/s.",
        ),
        limits="All DIMMs the same type and capacity; 3,072 GB maximum with 256 GB DIMMs.",
        region_ids=[f"dimm-{c}" for c in "abcdefghijkl"],
        options=[
            CatalogOption(id="dimm-5600", name="64 GB RDIMM, 5600 MT/s, dual rank", summary="The page's default; runs at 4800.",
                          details="Twelve of these give 768 GB and 460.8 GB/s peak, the same as 4800 MT/s DIMMs."),
            CatalogOption(id="dimm-6400", name="RDIMM, 6400 MT/s", summary="Offered on the page; runs at 4800.",
                          details="The manual: \"The speed of 6400 MT/s will be clocked down to match the system CPU max DDR frequency (1 DPC) at 4800 MT/s.\""),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            novice="One 4th-generation AMD EPYC chip; more cores share the same memory.",
            standard="One 4th-gen EPYC, 16 to 128 cores; the memory bandwidth does not grow with the cores.",
            expert="1S EPYC 9004-class, 16-128C.",
        ),
        limits="4th generation only on the page and manual read for this twin.",
        region_ids=["cpu"],
        options=[
            CatalogOption(id="9124", name="AMD EPYC 9124", summary="16 cores, 200 W, DDR5-4800: the page default.", details="28.8 GB/s of peak bandwidth per core."),
            CatalogOption(id="128c", name="128-core 4th-gen EPYC", summary="The page's largest option.", details="3.6 GB/s of peak bandwidth per core. The model and TDP were not recorded from the page."),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="GPUs and the GPU kit",
        blurb=L(
            novice="Graphics cards come with a list of rules: chassis, count, slots, fans and heat sink.",
            standard="Two double-width or eight single-width GPUs, with HPR Gold fans and the L-type heat sink, never with 12 x 3.5-inch or rear drives.",
            expert="<= 2 DW (R1P/R4P) or <= 8 SW; HPR Gold; L-type HSK; no 12 x 3.5/rear.",
        ),
        limits="The NVIDIA A2 is the only GPU on the product page; the kit's cable table names the A30, A40, A16, A100 and H100.",
        region_ids=["riser1", "riser4", "fans", "cpu"],
        options=[
            CatalogOption(id="a2", name="NVIDIA A2", summary="Half length; no power cable.", details="The only GPU on the configurator page. The twin treats it as single width."),
            CatalogOption(id="a40", name="NVIDIA A40", summary="Double width; a 2 x 4 power cable.", details="The kit's cable table: 2 x 4 (8-position), one per GPU riser."),
            CatalogOption(id="h100", name="NVIDIA H100", summary="Double width; a 2 x 6 + 1 x 4 cable.", details="The kit's cable table: 2 x 6 + 1 x 4 (12-position + 4-sideband), one per GPU riser."),
            CatalogOption(id="hpr-gold", name="Six HPR Gold (VHP) fans", summary="Required with GPUs.", details="The GPU kit replaces the standard or HPR fans with High performance Gold fans."),
            CatalogOption(id="l-type", name="L-type heat sink and GPU shroud", summary="Required with any GPU.", details="\"All GPU cards require L-type heat sink and GPU shroud, irrespective of the length.\""),
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Chassis and risers",
        blurb=L(
            novice="The drive layout at the front and the card risers at the back decide where a graphics card can go.",
            standard="Six front chassis; riser configurations 2 (default), 3-2, 5-2 and 10-2.",
            expert="Chassis x6; RC2, RC3-2, RC5-2, RC10-2.",
        ),
        limits="No GPU in 12 x 3.5-inch or with rear drives; double-width only in R1P and R4P (RC 3-2), slot 7 (RC 5-2), slot 2 (RC 10-2).",
        region_ids=["drives", "riser1", "riser2", "riser3", "riser4"],
        options=[
            CatalogOption(id="16x25", name="16 x 2.5-inch", summary="The page default; takes GPUs.", details="SAS/SATA with a front PERC 11 by default."),
            CatalogOption(id="12x35", name="12 x 3.5-inch", summary="No GPUs.", details="\"12 x 3.5-inch and rear drive configuration systems do not support GPU card.\""),
            CatalogOption(id="rc3-2", name="Riser RC 3-2", summary="Two double-width positions: R1P and R4P.", details="R1P (FL) + R2A (HL) + R3B (HL) + R4P (FL)."),
            CatalogOption(id="rc2", name="Riser Config 2", summary="The page default; not in the GPU kit's table.", details="6 x8 FH (4x Gen5) + 2 x8 LP."),
        ],
    ),
]
