"""The R7715's options, grouped the way Dell's configurator groups them, with
what the page says about each. Prose only; the figures are menu.py's."""

from __future__ import annotations

from .leveling import L
from .menu import (
    DEFAULT_HEATSINK_LIMIT_W,
    DEFAULT_HEATSINK_QUOTE,
    DIMM_SLOTS_QUOTED,
    LIQUID_COOLING_USD,
    MENU,
    fits_default_heatsink,
)
from .models import CatalogCategory, CatalogOption


def _cpu_option(c) -> CatalogOption:
    cooler = "fits the default heat sink" if fits_default_heatsink(c) else f"over the default heat sink's {DEFAULT_HEATSINK_LIMIT_W} W"
    return CatalogOption(
        id=c.id,
        name=f"AMD {c.model}",
        summary=f"{c.cores} cores, {c.tdp_w} W, {c.base_ghz:g} GHz base, {c.l3_mb} MB L3 (Dell's page).",
        details=(
            f"Dell lists it at +${c.price_delta_usd:,.2f} over the default EPYC 9015. AMD gives an all-core "
            f"boost of {c.all_core_ghz:g} GHz, a maximum boost of {c.max_ghz:g} GHz and a 1kU price of "
            f"${c.amd_1ku_usd:,}. At {c.tdp_w} W it is {cooler}."
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            novice="One AMD EPYC 9005 chip, chosen from eighteen: more cores, or fewer and faster ones.",
            plain="Eighteen EPYC 9005 parts for the one socket, from 8 cores at 125 W to 160 cores at 390 W.",
            standard="18 EPYC 9005 parts, 8 to 160 cores, 125 to 400 W; five frequency-optimised F parts at 320 to 400 W.",
            technical="18 SKUs: 8-160 C, 125-400 W, all-core 3.25-4.55 GHz; F parts 9175F/9275F/9375F/9475F/9575F.",
            expert="EPYC 9005 x18, 8-160 C.",
        ),
        limits="Cores, TDP, base clock, cache and price are Dell's page; boost clocks and 1kU prices are AMD's. Both read 2026-12-19.",
        region_ids=["cpu"],
        options=[_cpu_option(c) for c in MENU],
    ),
    CatalogCategory(
        id="cooling",
        name="Processor cooling and fans",
        blurb=L(
            novice="A heat sink for the cooler chips or liquid cooling, and three strengths of fan.",
            plain=f"The default heat sink is for {DEFAULT_HEATSINK_LIMIT_W} W or less; the page's other choice is liquid cooling. Three fan tiers.",
            standard=f"Default heat sink for CPUs of {DEFAULT_HEATSINK_LIMIT_W} W or less, or liquid cooling at +${LIQUID_COOLING_USD:,.2f}; Silver, Gold or Platinum fans.",
            technical=f"HSK <= {DEFAULT_HEATSINK_LIMIT_W} W or DLC (+${LIQUID_COOLING_USD:,.2f}); HPR Silver/Gold/Platinum.",
            expert="HSK <= 240 W or DLC; three fan tiers.",
        ),
        limits=(
            "Which processor needs which heat sink and fan tier is in Dell's thermal restriction tables, "
            "which this twin could not read (HTTP 403). It uses only the 240 W on the heat sink's own label."
        ),
        region_ids=["heatsink", "fans"],
        options=[
            CatalogOption(id="default-heatsink", name="Default heat sink", summary=f"For processors of {DEFAULT_HEATSINK_LIMIT_W} W or less.",
                          details=f"The page's wording: \"{DEFAULT_HEATSINK_QUOTE}\". Five of the eighteen processors are within it."),
            CatalogOption(id="liquid", name="Liquid cooling", summary=f"+${LIQUID_COOLING_USD:,.2f} on Dell's page.",
                          details="The only other processor thermal option the page lists. Riser Config 8 has its own liquid-cooling variant."),
            CatalogOption(id="fans-silver", name="2U High Performance Silver fans", summary="The page's default.", details="Listed as selected."),
            CatalogOption(id="fans-gold", name="2U High Performance Gold fans", summary="+$65.05.", details="The middle tier."),
            CatalogOption(id="fans-platinum", name="2U High Performance Platinum fans", summary="+$105.71.", details="The top tier."),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Memory sticks from 16 to 128 gigabytes; the twin keeps them the same in every build it compares.",
            plain="6400 MT/s DDR5 RDIMMs from 16 GB to 128 GB. Held constant across the cost comparison.",
            standard=f"6400 MT/s RDIMMs at 16, 32, 64, 96 and 128 GB; {DIMM_SLOTS_QUOTED} slots per the manual (quoted, not re-read).",
            technical=f"DDR5-6400 RDIMM 16-128 GB; {DIMM_SLOTS_QUOTED} slots (quoted).",
            expert="DDR5-6400 RDIMM, 16-128 GB.",
        ),
        limits="The cost model does not vary memory, so memory per core and memory bandwidth are outside it.",
        region_ids=["dimms-a", "dimms-b"],
        options=[
            CatalogOption(id="dimm-16", name="16 GB RDIMM, 6400 MT/s, single rank", summary="The page's default, one fitted.", details="The starting price includes one."),
            CatalogOption(id="dimm-64", name="64 GB RDIMM, 6400 MT/s, dual rank", summary="A mid-size option.", details="Listed on the page."),
            CatalogOption(id="dimm-128", name="128 GB RDIMM, 6400 MT/s, dual rank", summary="The largest on the page.", details="Listed on the page."),
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Chassis, risers and power",
        blurb=L(
            novice="The drive layout at the front, the card slots at the back and the power supplies.",
            plain="Sixteen drive chassis, five riser layouts and supplies from 800 W to 3,200 W.",
            standard="16 chassis (2 NVMe to 40 E3.S, or 12 x 3.5-inch); Riser Configs 2, 3, 5, 7, 8; PSUs 800 to 3,200 W.",
            technical="Chassis x16; RC2/3/5/7/8, up to 6 x16 FH Gen5; PSU 800-3200 W, 1400 W -48 VDC.",
            expert="16 chassis; RC2-8; PSU 800-3200 W.",
        ),
        limits="None of these changes the cost comparison; they are here so the map is complete.",
        region_ids=["drives", "risers", "ocp", "psus"],
        options=[
            CatalogOption(id="e3s-40", name="Chassis with up to 40 E3.S NVMe direct drives", summary="The largest drive count.", details="+$481.41 on the page."),
            CatalogOption(id="lff-12", name="3.5-inch chassis with up to 12 SAS3/SATA drives", summary="The large-disk chassis.", details="With an adapter PERC 12."),
            CatalogOption(id="rc2", name="Riser Config 2", summary="2 x16 full-height Gen5 slots and a second OCP: the default.", details="Listed as selected."),
            CatalogOption(id="rc5", name="Riser Config 5", summary="6 x16 full-height Gen5 slots.", details="+$396.47 on the page."),
            CatalogOption(id="psu-800", name="800 W power supply", summary="The smallest rating.", details="Single or dual, mixed mode."),
            CatalogOption(id="psu-3200", name="3,200 W power supply", summary="The largest rating.", details="Dual, for 200 to 240 V AC or 277 V AC / 260 to 400 V DC."),
        ],
    ),
]
