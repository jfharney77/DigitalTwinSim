"""Server-anatomy data: the Dell PowerEdge R7715 as a block map.

A plan view with the front at the LEFT: the drive bays, the fan wall, the one
processor between two banks of DIMM slots, the processor's cooling, the PCIe
risers, the OCP slots and the power supplies. A logical drawing, not
millimetres; the placement on the map is the twin's.
"""

from __future__ import annotations

from .engine import crossovers
from .leveling import L
from .menu import (
    AMD_SERIES_URL,
    DEFAULT_HEATSINK_LIMIT_W,
    DEFAULT_HEATSINK_QUOTE,
    DIMM_SLOTS_QUOTED,
    ISM_URL,
    LIQUID_COOLING_USD,
    MENU,
    PRODUCT_URL,
    STARTING_PRICE_USD,
    fits_default_heatsink,
)
from .models import Assumptions, ServerAnatomy, ServerRegion, SourceLink, Stat

__all__ = ["ANATOMY", "LICENCE_INTRO", "LICENCE_INTRO_TITLE"]

_X1, _X2, _X3 = (c.licence_per_core_year for c in crossovers(Assumptions()))
_FIT = [c for c in MENU if fits_default_heatsink(c)]
_OVER = [c for c in MENU if not fits_default_heatsink(c)]
_FIT_NAMES = ", ".join(c.model.removeprefix("EPYC ") for c in _FIT)


def _bank(letter: str, y: float, side: str) -> ServerRegion:
    half = DIMM_SLOTS_QUOTED // 2
    return ServerRegion(
        id=f"dimms-{letter}", kind="dimm", label=f"{half} DIMM slots", x=30, y=y, w=26, h=12,
        description=L(
            novice=(
                f"Twelve memory slots {side} the processor. Dell's page sells memory sticks for them "
                f"from 16 to 128 gigabytes, all labelled 6400 MT/s. The twin's cost model does not "
                f"change the memory between builds, so it plays no part in which processor wins."
            ),
            plain=(
                f"Twelve DDR5 slots {side} the processor. The page offers 6400 MT/s RDIMMs from 16 GB "
                f"to 128 GB. Memory is held the same in every build the twin compares."
            ),
            standard=(
                f"Twelve of the {DIMM_SLOTS_QUOTED} DDR5 RDIMM slots, {side} the socket. The page lists "
                f"6400 MT/s RDIMMs at 16, 32, 64, 96 and 128 GB. The slot count is the manual's, quoted "
                f"and not re-read; the cost model holds memory constant."
            ),
            technical=f"12 of {DIMM_SLOTS_QUOTED} DDR5 RDIMM slots (count quoted, not re-read); 6400 MT/s, 16-128 GB on the page.",
            expert=f"12 x DDR5 RDIMM, {side} the socket.",
        ),
    )


ANATOMY = ServerAnatomy(
    id="poweredge-r7715",
    name="Dell PowerEdge R7715",
    vendor="Dell Technologies",
    form_factor="2U one-socket server",
    generation="AMD EPYC 9005, which AMD launched on 10/10/2024",
    year=2024,
    width=100,
    height=44,
    regions=[
        ServerRegion(
            id="drives", kind="storage", label="Front drive bays", x=1, y=1, w=12, h=42,
            description=L(
                novice=(
                    "The drive bays at the front. Dell's page offers sixteen layouts, from two small "
                    "fast drives up to forty, or twelve large 3.5-inch disks. The layout does not "
                    "change which processor is cheapest in this twin."
                ),
                plain=(
                    "Front drive bays. The page lists sixteen chassis, from two NVMe drives to forty "
                    "E3.S NVMe drives, and one with twelve 3.5-inch disks."
                ),
                standard=(
                    "Sixteen chassis on the page: 2.5-inch with 2 NVMe, 8 universal, 16 or 24 "
                    "SAS4/SATA; 3.5-inch with 12 SAS3/SATA; E3.S NVMe with 8, 16, 32 or 40 drives."
                ),
                technical="16 chassis options: 2/8/16/24 x 2.5-inch, 12 x 3.5-inch, 8/16/32/40 x E3.S.",
                expert="2.5-inch x2-24, 3.5-inch x12, E3.S x8-40.",
            ),
        ),
        ServerRegion(
            id="fans", kind="cooling", label="Fans", x=15, y=1, w=5, h=42,
            description=L(
                novice=(
                    "The fans that pull air through the server. Dell sells three strengths for this "
                    "box, called Silver, Gold and Platinum; Silver is the default. Which processor "
                    "needs which strength is in a Dell table this twin could not read."
                ),
                plain=(
                    "The fan wall. The page offers High Performance Silver (the default), Gold and "
                    "Platinum fans. Dell's table of which processor needs which was not read."
                ),
                standard=(
                    "Three fan tiers on the page: 2U High Performance Silver (default), Gold "
                    "(+$65.05) and Platinum (+$105.71). The thermal restriction table that ties a "
                    "processor to a tier is in the technical guide, which refuses automated readers."
                ),
                technical="HPR Silver / Gold (+$65.05) / Platinum (+$105.71); per-CPU tier unpublished here (guide not read).",
                expert="Silver, Gold, Platinum; tier per CPU not read.",
            ),
        ),
        _bank("a", 1, "above"),
        ServerRegion(
            id="cpu", kind="cpu", label="EPYC 9005", x=30, y=15, w=16, h=14,
            description=L(
                novice=(
                    f"The one processor. Dell's page offers eighteen choices for this socket, from 8 "
                    f"cores to 160. The work each can do, and how many per-core licences it needs, is "
                    f"what this twin compares."
                ),
                plain=(
                    f"One socket for AMD EPYC 9005. The page lists eighteen processors, from the 8-core "
                    f"125 W 9015 to the 160-core 390 W 9845, five of them frequency-optimised F parts."
                ),
                standard=(
                    f"One EPYC 9005 socket. Eighteen parts on the page, 8 to 160 cores and 125 to 400 W; "
                    f"the five F parts (9175F, 9275F, 9375F, 9475F, 9575F) run 320 to 400 W. AMD's "
                    f"all-core boost clocks run from 3.25 GHz (9845) to 4.55 GHz (9175F)."
                ),
                technical="1S EPYC 9005: 18 SKUs, 8-160 C, 125-400 W, all-core 3.25-4.55 GHz (AMD).",
                expert="1S EPYC 9005, 18 SKUs.",
            ),
        ),
        ServerRegion(
            id="heatsink", kind="cooling", label="Processor cooling", x=47, y=15, w=9, h=14,
            description=L(
                novice=(
                    f"What takes the heat off the processor. The default is a heat sink Dell labels "
                    f"for chips of {DEFAULT_HEATSINK_LIMIT_W} watts or less. Only five of the eighteen "
                    f"processors are that cool. The page's other choice is liquid cooling, for "
                    f"${LIQUID_COOLING_USD:,.2f} more. It is drawn beside the processor here; in the "
                    f"real server it sits on top."
                ),
                plain=(
                    f"The processor's cooler. The default heat sink is for {DEFAULT_HEATSINK_LIMIT_W} W "
                    f"or less, which {len(_FIT)} of the 18 parts are ({_FIT_NAMES}). The page's other "
                    f"option is liquid cooling at ${LIQUID_COOLING_USD:,.2f}."
                ),
                standard=(
                    f"Processor thermal configuration: \"{DEFAULT_HEATSINK_QUOTE}\" (default) or "
                    f"\"Liquid Cooling\" (+${LIQUID_COOLING_USD:,.2f}). {len(_FIT)} parts fit the "
                    f"default ({_FIT_NAMES}); {len(_OVER)} are over it. The page lists no other heat "
                    f"sink; drawn beside the socket, it sits on it."
                ),
                technical=(
                    f"Default HSK <= {DEFAULT_HEATSINK_LIMIT_W} W ({len(_FIT)} of 18 SKUs); liquid "
                    f"+${LIQUID_COOLING_USD:,.2f}; no other HSK on the page."
                ),
                expert=f"HSK <= {DEFAULT_HEATSINK_LIMIT_W} W or DLC.",
            ),
        ),
        _bank("b", 31, "below"),
        ServerRegion(
            id="risers", kind="riser", label="PCIe risers", x=62, y=1, w=16, h=30,
            description=L(
                novice=(
                    "The risers hold expansion cards. Dell's page offers several layouts, up to six "
                    "full-size slots. Every slot hangs off the one processor."
                ),
                plain="PCIe risers. The page's riser configurations run from two x16 Gen5 slots (default) to six.",
                standard=(
                    "Riser Config 2 (2 x16 FH Gen5, 2nd OCP; default), 3 (4 x16 FH), 5 (6 x16 FH), "
                    "7 (2 x16 + 6 x8 FH) and 8 (2 x16 LP + 3 x16 double-width FH, with a liquid-cooling "
                    "variant)."
                ),
                technical="RC2 (default) / RC3 / RC5 (6 x16 FH Gen5) / RC7 / RC8 (+DLC variant).",
                expert="RC2-RC8, up to 6 x16 Gen5.",
            ),
        ),
        ServerRegion(
            id="ocp", kind="riser", label="OCP slots", x=62, y=33, w=16, h=10,
            description=L(
                novice="Slots for network cards of the OCP 3.0 shape, at the back of the server.",
                plain="OCP 3.0 network card slots; two of the riser layouts add a second one.",
                standard="OCP 3.0 network adapter slot; Riser Configs 2 and 3 are listed with a \"2nd OCP\".",
                technical="OCP 3.0 NIC; 2nd OCP with RC2/RC3.",
                expert="OCP 3.0, 2nd with RC2/3.",
            ),
        ),
        ServerRegion(
            id="psus", kind="power", label="PSUs", x=82, y=1, w=17, h=42,
            description=L(
                novice=(
                    "The power supplies at the back. Dell's page offers them from 800 watts to 3,200 "
                    "watts, alone or in pairs."
                ),
                plain="Power supplies from 800 W to 3,200 W, single or dual, including a -48 V DC unit.",
                standard=(
                    "Hot-plug supplies on the page: 800, 1,100, 1,500, 2,400 and 3,200 W (Titanium, "
                    "MHS form factor) and 1,400 W at -48 V DC; 1+0, 2+0 or 1+1."
                ),
                technical="MHS PSUs 800/1100/1500/2400/3200 W; 1400 W -48 VDC; 1+0, 2+0, 1+1.",
                expert="PSU 800-3200 W.",
            ),
        ),
    ],
    stats=[
        Stat(label="Form factor", value="2U, one socket"),
        Stat(label="Processors", value="18 AMD EPYC 9005 parts on Dell's page: 8 to 160 cores, 125 to 400 W"),
        Stat(label="Default heat sink", value=f"For {DEFAULT_HEATSINK_LIMIT_W} W or less: {len(_FIT)} of the 18 parts fit it"),
        Stat(label="Liquid cooling", value=f"+${LIQUID_COOLING_USD:,.2f} on Dell's page"),
        Stat(label="Memory", value=f"6400 MT/s DDR5 RDIMMs, 16 GB to 128 GB on the page; {DIMM_SLOTS_QUOTED} slots (manual, quoted, not re-read)"),
        Stat(label="Power supplies", value="800 W to 3,200 W"),
        Stat(label="Availability", value=f"dell.com US, 2026-12-19: Starting at ${STARTING_PRICE_USD:,.2f}"),
    ],
    sources=[
        SourceLink(label="Dell US product page: PowerEdge R7715 Rack Server (configurator), read 2026-12-19", url=PRODUCT_URL),
        SourceLink(label="AMD EPYC 9005 series: each processor's product page, read 2026-12-19", url=AMD_SERIES_URL),
        SourceLink(label="R7715 Installation and Service Manual (not opened: Dell's support site refuses automated readers)", url=ISM_URL),
    ],
    overview=L(
        novice=(
            "The Dell PowerEdge R7715 is a server with one AMD processor, in a box about 9 centimetres "
            "tall. Dell's page lets you pick that processor from eighteen, with anything from 8 cores "
            "to 160. More cores do more work, so why would anyone pay for a 16-core chip that uses "
            "320 watts? The reason is outside the box. A lot of business software, databases above "
            "all, charges a fee for every core, every year. Once that fee is bigger than the price "
            "of the server, the cheapest way to get work done is with fewer, faster cores. This twin "
            "lets you slide the fee up and watch the best processor change."
        ),
        plain=(
            "A 2U server with one AMD EPYC 9005 socket and eighteen processors to choose from. With "
            "free software, the 160-core part does the most work per dollar. Software licensed per "
            "core changes that: as the licence rises, parts with fewer and faster cores become the "
            "cheapest per unit of work. The twin draws one cost line per processor and marks where "
            "the cheapest one changes."
        ),
        standard=(
            "A 2U, one-socket EPYC 9005 server with 18 processors on Dell's menu (8 to 160 cores, 125 "
            "to 400 W). The twin models cost per unit of work as hardware over four years plus a "
            "per-core licence, divided by cores x AMD's all-core boost clock. Each processor is a "
            "straight line against the licence; the 160-core 9845 is lowest at $0, the 96-core 9655P "
            f"from about ${_X1:,.0f}, the 64-core 9575F from about ${_X2:,.0f}, and the 16-core 9175F "
            f"only above about ${round(_X3, -2):,.0f} a core a year. No winner fits the default "
            f"{DEFAULT_HEATSINK_LIMIT_W} W heat sink."
        ),
        technical=(
            "1S 2U EPYC 9005. cost/work = (listed price / 4 y + cores x L) / (cores x all-core GHz): "
            f"18 lines, lower envelope 9845 -> 9655P -> 9575F -> 9175F at L = {_X1:,.2f}, {_X2:,.2f}, "
            f"{_X3:,.2f} $/core/yr. Cache and memory bandwidth are not modelled. All envelope parts "
            f"exceed {DEFAULT_HEATSINK_LIMIT_W} W."
        ),
        expert="1S 2U EPYC 9005; per-core licence envelope 9845/9655P/9575F/9175F; winners > 240 W.",
    ),
)

LICENCE_INTRO_TITLE = L(
    novice="How a fee for every core picks the processor",
    plain="The per-core licence that picks the processor",
    standard="A per-core licence, not the hardware, picks the processor",
    technical="Cost per unit of work against a per-core licence, 18 EPYC 9005 parts",
    expert="R7715: per-core licence vs SKU",
)

LICENCE_INTRO = L(
    novice=(
        "Step through nine licence prices, from free to $15,000 a year for each core. At each price "
        "the twin shows which of Dell's eighteen processors gets a unit of work done most cheaply, "
        "and how much of the yearly bill is software. Then move the licence yourself on the chart "
        "below. The clock speeds are AMD's and the prices are Dell's; counting work as cores times "
        "clock speed is this twin's simplification, not a benchmark."
    ),
    plain=(
        "Nine licence prices from $0 to $15,000 a core a year. Each step names the cheapest "
        "processor per unit of work and the licence's share of the yearly cost. The chart below "
        "takes any licence. Clocks are AMD's, prices Dell's; work as cores times clock is the "
        "twin's model."
    ),
    standard=(
        "Nine steps along the licence axis ($0, 10, 20, 100, 300, 1,000, 2,000, 5,000, 15,000 per "
        "core per year). Work is cores x AMD's all-core boost clock; hardware is Dell's listed "
        "price over four years. The crossovers are computed from the lines. Set your own licence, "
        "years and electricity price below."
    ),
    technical=(
        "Nine points on L; winner, runner-up, licence share and the full 18-row table at each. "
        "Envelope and crossovers computed; POST /api/cost takes other assumptions."
    ),
    expert="Nine L points; envelope computed; own assumptions below.",
)
