"""The PowerEdge R6715 as a menu: what you choose, what limits the choice,
and why.

The catalog follows the question the twin asks: how many DIMMs, of what
size, on how many channels? Categories map to anatomy regions via
``region_ids``; ``tests/test_catalog.py`` checks every id resolves. Module
sizes, speeds, counts, fan grades, supplies and bays are from Dell's R6715
Installation and Service Manual and product page (see ``anatomy.py``).
Capacities and bandwidth ceilings are computed by ``engine.evaluate``, so a
card cannot disagree with the trace.
"""

from __future__ import annotations

from .engine import (
    CHANNEL_COUNT,
    CHANNEL_SLOTS,
    CHANNELS,
    ONE_DPC_MTS,
    RDIMMS,
    SLOTS_TOTAL,
    evaluate,
    slot_id,
    slots_for,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_FIRST_SLOTS = [slot_id(CHANNEL_SLOTS[ch][0]) for ch in CHANNELS]
_SECOND_SLOTS = [slot_id(CHANNEL_SLOTS[ch][1]) for ch in CHANNELS]


def _module(gb: int) -> CatalogOption:
    dimm = RDIMMS[gb]
    one = evaluate(slots_for(CHANNEL_COUNT), gb)
    two = evaluate(slots_for(SLOTS_TOTAL), gb)
    rank = {"1R": "single-rank", "2R": "dual-rank", "8R": "eight-rank"}[dimm.rank]
    fans = (
        " Dell's thermal matrix lists the high-performance silver fan for "
        "this module in every configuration."
        if dimm.needs_hpr_fans
        else ""
    )
    return CatalogOption(
        id=f"rdimm-{gb}",
        name=f"{gb} GB RDIMM ({dimm.rank})",
        summary=(
            f"{one.capacity_gb:,} GB on twelve channels, {two.capacity_gb:,} GB "
            f"with all 24 slots full."
        ),
        details=(
            f"A {rank} DDR5 registered DIMM, rated 6,400 MT/s. One per channel "
            f"runs at {one.bus_mts:,} MT/s, a ceiling of "
            f"{one.bandwidth_gbps} GB/s across twelve channels. Two per channel "
            f"run at {two.bus_mts:,} MT/s, a ceiling of {two.bandwidth_gbps} "
            f"GB/s.{fans}"
        ),
    )


def _count(count: int, name: str, summary: str, details: str) -> CatalogOption:
    return CatalogOption(id=f"dimms-{count}", name=name, summary=summary, details=details)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory-modules",
        name="Memory modules",
        blurb=L(
            novice=(
                "Memory comes as sticks called DIMMs. Dell lists six sizes for "
                "this server, from 16 to 256 gigabytes, and every slot in one "
                "server must hold the same size. A stick's rank says how its "
                "memory chips are grouped. It matters here because the rank "
                "decides how much speed is lost when two sticks share a "
                "channel, one of the processor's paths to memory."
            ),
            standard=(
                "Dell's supported memory matrix lists six DDR5 RDIMMs. Every "
                "one runs at 5,200 MT/s with one DIMM per channel. Rank "
                "decides the speed at two per channel: 4,400 MT/s for the "
                "single-rank 16 GB module, 4,000 MT/s for the rest."
            ),
            expert="Six RDIMMs. 1DPC 5,200 MT/s; 2DPC 4,400 (1R) or 4,000 (2R, 8R).",
        ),
        limits=(
            "Dell: all DIMMs must be identical. Mixing capacities, or x4 and x8 "
            "widths, is not supported. Only registered DDR5 DIMMs are supported."
        ),
        region_ids=_FIRST_SLOTS + _SECOND_SLOTS,
        options=[_module(gb) for gb in sorted(RDIMMS)],
    ),
    CatalogCategory(
        id="population",
        name="How many DIMMs",
        blurb=L(
            novice=(
                "How many sticks you fit matters as much as how big they are. "
                "The processor has twelve channels to memory. Up to twelve "
                "sticks, each one gets a channel of its own. Past twelve, "
                "sticks have to share channels, and Dell allows only builds "
                "where every channel in use carries the same number."
            ),
            standard=(
                "Dell allows 1, 2, 4, 6, 8, 10 or 12 DIMMs in the white-tab "
                "slots, and 16, 20 or 24 across both slots of each channel. "
                "The count decides how many channels carry memory and at what "
                "speed, and so the bandwidth ceiling."
            ),
            expert="Allowed: 1, 2, 4, 6, 8, 10, 12 at 1DPC; 16, 20, 24 at 2DPC.",
        ),
        limits=(
            "Dell: three DIMMs is not supported, and unbalanced or odd "
            "configurations result in a performance loss. The readings of 16 "
            "and 20 as eight and ten doubled channels are this twin's."
        ),
        region_ids=_FIRST_SLOTS + _SECOND_SLOTS,
        options=[
            _count(
                6, "Six DIMMs",
                "Half the channels populated.",
                "Six channels at 5,200 MT/s. The bandwidth ceiling is half of "
                "the twelve-DIMM build's, whatever the module size. The "
                "cheapest way to add bandwidth to this build is six more of "
                "the same DIMM.",
            ),
            _count(
                12, "Twelve DIMMs, one per channel",
                f"Every channel populated at {ONE_DPC_MTS:,} MT/s: the bandwidth peak.",
                "All twelve white-tab slots. Every channel carries one DIMM at "
                "the highest speed this server runs, so the ceiling is 12 x "
                "5,200 MT/s x 8 bytes, 499.2 GB/s. Capacity stops at twelve "
                "modules: 3 TB with the largest.",
            ),
            _count(
                16, "Sixteen DIMMs",
                "Eight channels with two each, in the twin's reading of Dell's list.",
                "Dell's 16-DIMM list fills both slots of a channel before the "
                "next, so eight channels are doubled and four are empty. More "
                "capacity than twelve DIMMs of the same size and about half "
                "the bandwidth ceiling. Rarely the build you want.",
            ),
            _count(
                24, "Twenty-four DIMMs, two per channel",
                "Every slot full: double the capacity, a slower bus.",
                "All twelve channels carry two DIMMs. Capacity is twice the "
                "twelve-DIMM build's and the bus runs at 4,400 or 4,000 MT/s "
                "by module rank, 15% or 23% under the one-per-channel "
                "ceiling. The only way to Dell's 6 TB maximum.",
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            novice=(
                "The server takes one processor from AMD's EPYC 9005 family. "
                "Whichever one you pick, it has the same twelve channels to "
                "memory. More cores means more work at once, and more cores "
                "sharing the same twelve channels."
            ),
            standard=(
                "One 5th Generation AMD EPYC 9005 processor. Every model has "
                "the same twelve memory channels, so core count changes how "
                "many threads share the bandwidth this twin computes, not the "
                "bandwidth."
            ),
            expert="1x EPYC 9005; 12 channels on every model.",
        ),
        limits=(
            "Dell: maximum DIMM speed depends on the processor model and the "
            "DIMM population. Figures here are from Dell's thermal restriction "
            "matrix for air cooling."
        ),
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="epyc-9845",
                name="EPYC 9845",
                summary="160 cores: the largest processor Dell lists for this server.",
                details=(
                    "Dell's thermal matrix lists it at 390 W with a 400 W "
                    "maximum. At 160 cores, twelve channels are shared by many "
                    "threads, which is when the bandwidth ceiling matters most."
                ),
            ),
            CatalogOption(
                id="epyc-9575f",
                name="EPYC 9575F",
                summary="64 cores at 400 W: fewer, faster cores.",
                details=(
                    "A high-frequency part in Dell's matrix. Fewer cores share "
                    "the same twelve channels, so each thread sees more of the "
                    "memory bandwidth."
                ),
            ),
            CatalogOption(
                id="epyc-9355p",
                name="EPYC 9355P",
                summary="32 cores, 280 W: a single-socket part.",
                details=(
                    "Listed at 280 W with a 300 W maximum. Its twelve "
                    "channels are the same as the 160-core part's, so each "
                    "of its cores sees five times the share of the memory "
                    "bandwidth."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=L(
            novice=(
                "Fans pull air through the server to carry heat away. Dell "
                "sells two strengths of fan for it. Which one you need "
                "depends on what is inside, and the bigger memory sticks "
                "need the stronger fans."
            ),
            standard=(
                "Up to four hot-swap dual-fan modules in two grades. Dell's "
                "thermal restriction matrix sets the grade by processor, "
                "drive configuration and DIMM size."
            ),
            expert="Up to 4 dual-fan modules, STD or HPR Silver; DLC optional.",
        ),
        limits="Dell's matrix is stated for a 35°C ambient; some configurations are limited to 30°C.",
        region_ids=["fans"],
        options=[
            CatalogOption(
                id="fans-standard",
                name="Standard fans",
                summary="Enough for 16, 32 and 64 GB RDIMMs in two of Dell's three drive configurations.",
                details=(
                    "The unlabelled standard fan. Dell's matrix allows it with "
                    "the smaller RDIMMs in two of the three configurations it "
                    "tabulates and asks for the silver fan in the third."
                ),
            ),
            CatalogOption(
                id="fans-hpr-silver",
                name="High-performance silver fans",
                summary="Required with 96, 128 and 256 GB RDIMMs in every configuration.",
                details=(
                    "The HPR Silver fan, marked with a silver label. Choosing "
                    "twelve large DIMMs over twenty-four small ones to keep "
                    "the bus at 5,200 MT/s brings this fan with it."
                ),
            ),
            CatalogOption(
                id="direct-liquid-cooling",
                name="Direct liquid cooling",
                summary="A cold plate on the processor; no processor thermal restriction.",
                details=(
                    "Dell states there is no thermal restriction for any "
                    "processor in a supported liquid-cooled configuration. One "
                    "24-core 400 W part cannot be air cooled at all."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Drives",
        blurb=L(
            novice=(
                "The front of the server holds the drives that store data. "
                "Dell offers several layouts. The operating system starts "
                "from a separate small device at the back, so every front "
                "bay is free for data."
            ),
            standard=(
                "Front bays come in 3.5-inch, 2.5-inch and E3.S layouts, with "
                "an optional pair of E3.S drives at the rear and a BOSS-N1 "
                "boot device."
            ),
            expert="Front 3.5-inch, 2.5-inch or E3.S; rear 2x E3.S; BOSS-N1.",
        ),
        limits="Internal controllers Dell lists: PERC H365i, H965i, H975i.",
        region_ids=["drive-bays", "boss"],
        options=[
            CatalogOption(
                id="e3s-16",
                name="16 x E3.S NVMe",
                summary="The dense NVMe front; Dell also lists a 20-drive layout.",
                details="EDSFF E3.S drives across the front of the 1U chassis.",
            ),
            CatalogOption(
                id="sff-10",
                name="10 x 2.5-inch",
                summary="SAS or SATA, with up to four universal bays.",
                details="The general-purpose front. An 8-bay universal or U.2 layout is also listed.",
            ),
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 DC-MHS",
                summary="The boot device, at the rear.",
                details="Dell's Boot Optimized Storage Solution, on its own PCIe Gen3 x4 slot.",
            ),
        ],
    ),
    CatalogCategory(
        id="power-and-expansion",
        name="Power and expansion",
        blurb=L(
            novice=(
                "Two power supplies sit at the back, one at each end, and "
                "either can run the server alone. Between them are places "
                "for plug-in cards and the network card."
            ),
            standard=(
                "Two redundant hot-plug supplies from 800 W to 1,800 W, up to "
                "three PCIe Gen5 x16 slots, and an OCP NIC 3.0 position."
            ),
            expert="2x PSU 800 W to 1,800 W; up to 3x Gen5 x16; OCP 3.0.",
        ),
        limits="Dell: a 1,500 W supply on 100 to 120 Vac is derated to 1,050 W.",
        region_ids=["psu-1", "psu-2", "pcie-risers", "ocp-nic"],
        options=[
            CatalogOption(
                id="psu-1100-titanium",
                name="1,100 W Titanium supply",
                summary="A mid-range supply; 800 W, 1,500 W and 1,800 W are also listed.",
                details="100 to 240 Vac or 240 Vdc input. Dell also lists Platinum units at 800 W and 1,100 W and a 1,400 W -48 Vdc unit.",
            ),
            CatalogOption(
                id="pcie-gen5-x16",
                name="PCIe Gen5 x16 slot",
                summary="Up to three, full-height or low-profile.",
                details="Dell lists up to three 75 W single-wide accelerators for these slots.",
            ),
            CatalogOption(
                id="ocp-nic-3",
                name="OCP NIC 3.0",
                summary="The network card, at the rear.",
                details="One riser slot can be configured as a second x16 OCP 3.0 position.",
            ),
        ],
    ),
]
