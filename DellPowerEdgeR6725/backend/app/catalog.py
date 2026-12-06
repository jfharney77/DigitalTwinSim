"""The PowerEdge R6725 as a menu: what you choose, what limits the choice,
and why.

The R6725 is built to order. This catalog follows the question the twin
asks: what does each choice do to the cooling? Categories map to anatomy
regions via ``region_ids``; ``tests/test_catalog.py`` checks every id
resolves. Processor, chassis and class entries are generated from
``matrix.py``, so a verdict quoted here is the table's, not a second copy.
Other figures are from Dell's UK store (read 2026-12-05) and the
Installation and Service Manual, Rev. A06, unless a line says otherwise.
"""

from __future__ import annotations

from .engine import DIMM_SIZES_GB, DIMM_SLOTS, memory_gb
from .leveling import L
from .matrix import (
    ASHRAE,
    CHASSIS,
    CPUS,
    DEFAULT_CHASSIS,
    CHASSIS_BY_ID,
    A3_CONDITIONS,
    A4_CONDITIONS,
    cell,
    verdict,
)
from .models import CatalogCategory, CatalogOption

_DEFAULT_LABEL = CHASSIS_BY_ID[DEFAULT_CHASSIS].label


def _says(cpu: str, chassis: str = DEFAULT_CHASSIS) -> str:
    """Table 37's cell for a processor in a chassis, in words."""
    v = verdict(cpu, chassis, "A2")
    if v.kind == "not-listed":
        return "no row in the matrix"
    if v.kind == "dlc-required":
        return "Require DLC"
    return f"{v.fan} fan, inlet up to {v.max_inlet_c} °C"


def _models(group: str) -> list:
    return [c for c in CPUS if c.group == group]


def _bin(option_id: str, name: str, group: str, why: str) -> CatalogOption:
    parts = _models(group)
    listed = ", ".join(f"{c.model} ({c.cores} cores, {c.tdp_watts} W)" for c in parts)
    answers = sorted({_says(c.model) for c in parts})
    dlc_columns = sorted({sum(1 for b in CHASSIS if cell(c.model, b.id) == "D") for c in parts})
    return CatalogOption(
        id=option_id,
        name=name,
        summary=f"In the {_DEFAULT_LABEL} chassis: {'; or '.join(answers)}.",
        details=(
            f"EPYC {listed}. {why} Of the matrix's eight chassis columns, "
            f"{' or '.join(str(n) for n in dlc_columns)} read Require DLC for this bin."
        ),
    )


def _chassis_option(box) -> CatalogOption:
    top = [c for c in CPUS if c.tdp_watts == 500]
    answer = _says(top[0].model, box.id)
    a4 = "not supported" if box.a4_limit is None else f"processors up to {box.a4_limit} W"
    return CatalogOption(
        id=f"chassis-{box.id}",
        name=box.label,
        summary=f"A 500 W processor here: {answer}.",
        details=(
            f"{box.drives} drive bays. "
            + (f"Dell's reference numbers for this column: {box.refs}. " if box.refs else "")
            + f"At ASHRAE A3 the air table supports processors up to {box.a3_limit} W; at A4, {a4}."
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            novice=(
                "The processors do the computing, and you order two of the same "
                "kind. Dell lists twenty for this server. The ones with more "
                "cores, or faster cores, use more power, and all of that power "
                "comes out as heat. Dell's manual sorts them into groups by how "
                "much heat they make, and the group decides what cooling the "
                "server needs. This is the choice that sets everything else on "
                "this page."
            ),
            standard=(
                "Two AMD EPYC 9005 processors of the same model. Dell's UK "
                "store lists twenty, from 125 W to 500 W TDP, and the manual's "
                "thermal restriction matrix sorts eighteen of them into five "
                "groups. The group, with the drive chassis, sets the fan type, "
                "the inlet limit, and whether the box needs liquid."
            ),
            expert=(
                "2x EPYC 9005, 125 to 500 W TDP; twenty on the UK store, "
                "eighteen in Table 37's five groups. Group x chassis sets the "
                "cooling."
            ),
        ),
        limits=(
            "Two store-listed processors, the EPYC 9455 and 9535 (300 W), have no "
            "row in the matrix that was read, and the twin gives no verdict for them."
        ),
        region_ids=["cpu1", "cpu2"],
        options=[
            _bin("bin-125w", "125 W: group C", "C",
                 "The coolest bin, and the only one Dell's air tables support at ASHRAE A4."),
            _bin("bin-200w", "200 W and 210 W: group B", "B",
                 "At or under the 240 W line that Dell's store prints on its heat sink."),
            _bin("bin-280w", "280 W: group A", "A",
                 "The first bin the matrix moves off the Standard fan in every chassis."),
            _bin("bin-320-400w", "320 W to 400 W: group E", "E",
                 "Ten parts, including the high-frequency F models. Most cells for this bin "
                 "name a high-performance fan, and many carry the 30 °C mark."),
            _bin("bin-500w", "500 W: group G", "G",
                 "The two largest parts. No chassis supports them on air above a 30 °C inlet."),
            CatalogOption(
                id="bin-300w-unlisted",
                name="300 W: on the store, not in the matrix",
                summary="EPYC 9455 and 9535: the twin gives no verdict.",
                details=(
                    "Dell's UK store listed the EPYC 9455 (48 cores) and 9535 (64 "
                    "cores), both 300 W, on 2026-12-05. Revision A06 of the manual "
                    "has no matrix row for either. The twin does not interpolate "
                    "between the 280 W and 320 W rows; it reports that the row is "
                    "missing."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="thermal-configuration",
        name="Processor thermal configuration",
        blurb=L(
            novice=(
                "What sits on each processor to take its heat away. There are "
                "two kinds. A heat sink is a block of metal fins that fans blow "
                "air through. A DLC module is a metal plate with liquid running "
                "through it. You do not really choose: Dell's table reads the "
                "processor and the drive layout and tells you which one the "
                "server needs."
            ),
            standard=(
                "A heat sink on each processor, or a direct liquid cooling "
                "(DLC) module. The thermal restriction matrix decides which, "
                "from the processor and the chassis; the manual calls DLC "
                "optional, for the processors and configurations that require "
                "it."
            ),
            expert="Heat sink or DLC module per socket, set by Table 37.",
        ),
        limits=(
            "Dell's UK store shows one heat sink, labelled for processors of 240 W or "
            "less, and no DLC option; the manual lists one T-type heat sink that "
            "supports all TDPs. How a liquid-cooled R6725 is ordered was not read."
        ),
        region_ids=["cooler-cpu1", "cooler-cpu2", "coolant-tubes"],
        options=[
            CatalogOption(
                id="heat-sink",
                name="Heat sink",
                summary="Air cooling: fins on the processor, in the fans' airstream.",
                details=(
                    "The manual's processor and heat sink matrix lists a single "
                    "T-type heat sink that supports all TDPs. The store's entry "
                    "reads Heatsink for 2 CPU Configuration (CPU less than or "
                    "equal to 240W). The twin quotes both and does not reconcile "
                    "them."
                ),
            ),
            CatalogOption(
                id="dlc-module",
                name="DLC module",
                summary="Liquid cooling: a cold plate on the processor, tubes to the rear.",
                details=(
                    "One module per processor, held by captive nuts in a numbered "
                    "order, with a leak sensor cable to the board and tubes routed "
                    "through a bracket to the rear. The manual says never to "
                    "remove it unless replacing the processor or the board. The "
                    "only coolant Dell authorizes is PG25, which is why a "
                    "liquid-filled server must not be stored below -5 °C. Dell "
                    "publishes no figure in what was read for the share of heat "
                    "the module captures."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fans",
        name="Fans",
        blurb=L(
            novice=(
                "The fans move the air. This server has room for four fan "
                "modules, each with two fans in it, and Dell makes them in "
                "three strengths. A stronger fan moves more air through the "
                "same thin box, and costs more power and noise to do it. "
                "Dell's table tells you the weakest type each processor can "
                "use."
            ),
            standard=(
                "Up to four hot-swappable dual-fan modules in one of three "
                "types. The matrix names the type per processor and chassis; "
                "at ASHRAE A3 and A4 the air tables ask for the HPR Silver fan "
                "at least."
            ),
            expert="4 dual-fan modules; STD, HPR Silver or HPR Platinum per Table 37.",
        ),
        limits="Fan speeds, airflow and acoustics are not in what was read; the twin's airflow is its own sizing.",
        region_ids=["fans"],
        options=[
            CatalogOption(
                id="fan-std", name="Standard (STD) fan",
                summary="No label. The matrix's answer for the 125 W and 200 W bins in most chassis.",
                details="The baseline fan. Not on the UK store's list on 2026-12-05, which showed the two high-performance types.",
            ),
            CatalogOption(
                id="fan-hpr-silver", name="High-performance Silver (HPR SLVR) fan",
                summary="Silver label. The store's default, and the fan the hot classes require.",
                details="Listed on the UK store as PowerEdge 1U High Performance Silver Fan.",
            ),
            CatalogOption(
                id="fan-hpr-platinum", name="High-performance Platinum (HPR PLTM) fan",
                summary="Platinum label. The only fan the matrix pairs with a 500 W processor on air.",
                details="Listed on the UK store as PowerEdge 1U High Performance Platinum Fan.",
            ),
        ],
    ),
    CatalogCategory(
        id="ashrae-class",
        name="Ambient class",
        blurb=L(
            novice=(
                "How warm the room is allowed to get. ASHRAE is an engineering "
                "society that sorts data center rooms into classes by the "
                "warmest air the equipment must put up with. A warmer class "
                "saves money on chilling the room, but warm air cools badly, so "
                "the hotter the class, the less the server is allowed to hold."
            ),
            standard=(
                "The ASHRAE class sets the allowed inlet range. Dell's store "
                "offers A2, A3 and A4 at no charge; the price is in the manual's "
                "air tables, which cut the processor wattage, the DIMM size and "
                "the cards a hotter class may carry."
            ),
            expert="A2, A3 or A4; the air tables trade inlet temperature for configuration.",
        ),
        limits="Ranges are for 900 m and below; above that the maximum falls 1 °C per 300 m.",
        region_ids=["fans", "drives"],
        options=[
            CatalogOption(
                id=f"ashrae-{a.id.lower()}",
                name=f"ASHRAE {a.id}, {a.max_c} °C",
                summary=f"Continuous operation from {a.min_c} to {a.max_c} °C.",
                details=(
                    "The class the thermal restriction matrix is written for. Cells "
                    "marked with two asterisks are held to 30 °C instead."
                    if a.id == "A2"
                    else " ".join(A3_CONDITIONS if a.id == "A3" else A4_CONDITIONS)
                    + (" Only the no-backplane and 8 x 2.5-inch chassis are supported at all." if a.id == "A4" else "")
                ),
            )
            for a in ASHRAE
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Drive chassis",
        blurb=L(
            novice=(
                "The layout of drives at the front of the server. It decides "
                "how much storage the server holds, and it also decides how "
                "easily air gets in, because the air has to pass the drives "
                "first. So the same processor can be fine on air behind one "
                "layout and need liquid behind another."
            ),
            standard=(
                "The front drive layout is a column of the thermal restriction "
                "matrix. Each entry below gives that column's answer for a "
                "500 W processor and its limits in the hotter classes."
            ),
            expert="Chassis = matrix column; the 500 W verdict and A3/A4 limits per column.",
        ),
        limits=(
            "The manual splits the 8 x 2.5-inch chassis into two columns by "
            "configuration reference number and does not say which build each number names."
        ),
        region_ids=["drives"],
        options=[_chassis_option(box) for box in CHASSIS],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice=(
                "Memory comes as modules called DIMMs. This server has 24 slots "
                "and each slot takes one module, so the most memory you can "
                "have is 24 times the size of the module you pick. Memory is "
                "always cooled by air, and in hot rooms Dell does not allow the "
                "larger modules."
            ),
            standard=(
                f"{DIMM_SLOTS} DDR5 RDIMM slots at one DIMM per channel, rated "
                f"6,400 MT/s. Capacity is {DIMM_SLOTS} times the module size. At "
                f"ASHRAE A3 and A4 modules of 64 GB or more are not supported."
            ),
            expert=f"{DIMM_SLOTS} slots at 1DPC, DDR5-6400; under 64 GB per DIMM at A3 and A4.",
        ),
        limits=(
            "The manual's capacity table prints 6.14 GB for 24 x 256 GB, which reads "
            "as a typo; the twin computes the product instead of quoting it."
        ),
        region_ids=["dimms-cpu1", "dimms-cpu2"],
        options=[
            CatalogOption(
                id=f"rdimm-{size}gb",
                name=f"{size} GB RDIMM",
                summary=f"{DIMM_SLOTS} of them: {memory_gb(size):,} GB.",
                details=(
                    f"Dual-rank DDR5 RDIMM. {DIMM_SLOTS} x {size} GB = {memory_gb(size):,} GB "
                    f"with every channel populated. "
                    + ("Allowed in every ASHRAE class." if size < 64 else "Not supported at ASHRAE A3 or A4.")
                ),
            )
            for size in DIMM_SIZES_GB
        ],
    ),
    CatalogCategory(
        id="power-supplies",
        name="Power supplies",
        blurb=L(
            novice=(
                "Two power supplies feed the server. Usually they are sized so "
                "that either one alone can run the whole machine, which means a "
                "failed supply changes nothing. Hotter processors need bigger "
                "supplies. Every watt the supplies deliver ends up as heat that "
                "the fans or the liquid must carry away."
            ),
            standard=(
                "Two hot-plug supplies, sold as a redundant pair (1+1) or with "
                "both sharing the load (2+0). The twin picks the smallest "
                "store-listed rating that carries its modelled peak, which is "
                "illustrative."
            ),
            expert="2 hot-plug PSUs, 1+1 or 2+0; the twin's pick follows its illustrative peak.",
        ),
        limits="The manual also lists an 1,800 W unit, marked as not available at launch; the UK store did not list it.",
        region_ids=["psus"],
        options=[
            CatalogOption(
                id="psu-800", name="800 W, 100 to 240 V AC",
                summary="Titanium or Platinum. Enough for the 125 W and 200 W bins in the twin's model.",
                details="Maximum heat dissipation 3,000 BTU/hr per the manual.",
            ),
            CatalogOption(
                id="psu-1100", name="1,100 W, 100 to 240 V AC",
                summary="The store's default, Titanium.",
                details="Maximum heat dissipation 4,100 BTU/hr. Derated to 1,050 W on 100 to 120 V input.",
            ),
            CatalogOption(
                id="psu-1500", name="1,500 W, 100 to 240 V AC",
                summary="Titanium. What a pair of 500 W processors needs in the twin's model.",
                details=(
                    "Maximum heat dissipation 5,625 BTU/hr. Derated to 1,050 W on 100 to "
                    "120 V input. Also sold in a 277 V AC and high-voltage DC version."
                ),
            ),
            CatalogOption(
                id="psu-1400-dc", name="1,400 W, -48 V DC",
                summary="For telecom power plants.",
                details="Input -48 to -60 V DC at 33 A; maximum heat dissipation 5,310 BTU/hr.",
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Risers, GPUs and network",
        blurb=L(
            novice=(
                "Slots at the back for plug-in cards: more network ports, or a "
                "small graphics processor for AI work. Cards sit where the air "
                "has already been warmed by the processors, so they are the "
                "first thing a hot room takes away."
            ),
            standard=(
                "Up to three PCIe Gen5 x16 slots on risers, an OCP NIC 3.0 "
                "card, and up to three 75 W single-width GPUs. At ASHRAE A3 "
                "and A4 the air tables allow no GPU and no card over 25 W."
            ),
            expert="3x PCIe Gen5 x16, OCP 3.0, up to 3x 75 W GPUs; none of the last at A3 or A4.",
        ),
        limits="Do not install a card Dell has not validated: the manual says damage from one voids the warranty.",
        region_ids=["risers", "ocp-nic"],
        options=[
            CatalogOption(
                id="riser-2-slots", name="Riser config 2: two x16 low-profile slots",
                summary="The store's default.",
                details="Listed on the UK store as Riser Config 2, 2 x16 LP Slots (Gen5).",
            ),
            CatalogOption(
                id="riser-3-slots", name="Riser config 4: three x16 low-profile slots",
                summary="The most slots the chassis offers.",
                details="Listed on the UK store as Riser Config 4, 3 x16 LP Slots (Gen5).",
            ),
            CatalogOption(
                id="gpu-l4", name="NVIDIA L4",
                summary="72 W, 24 GB, single-width low-profile: the store's GPU for this server.",
                details=(
                    "The manual supports up to three 75 W single-width GPUs and "
                    "recommends 1.5 to 2 times the GPU's memory in system memory: "
                    "36 to 48 GB for one L4."
                ),
            ),
            CatalogOption(
                id="ocp-nic-3", name="OCP NIC 3.0 card",
                summary="The rear network card.",
                details="Needs 85 °C active optics or DAC cables at ASHRAE A3; not supported at A4.",
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=L(
            novice=(
                "A small computer inside the server, called iDRAC, that lets an "
                "administrator watch and control the machine from far away, "
                "even when it is switched off. It is where you would read the "
                "temperatures and fan speeds this twin talks about."
            ),
            standard=(
                "iDRAC10 on the DC-SCM card, with a dedicated management port. "
                "Dell's store sells it in three license tiers."
            ),
            expert="iDRAC10 on DC-SCM; Core, Enterprise or Datacenter.",
        ),
        limits="What each tier reports about a DLC module was not read.",
        region_ids=["idrac"],
        options=[
            CatalogOption(id="idrac-core", name="iDRAC10 Core", summary="The no-charge tier.",
                          details="Listed on the UK store as iDRAC10, Core 17G."),
            CatalogOption(id="idrac-enterprise", name="iDRAC10 Enterprise", summary="The store's default.",
                          details="Listed on the UK store as iDRAC10, Enterprise 17G."),
            CatalogOption(id="idrac-datacenter", name="iDRAC10 Datacenter", summary="The top tier.",
                          details="Listed on the UK store as iDRAC10, Datacenter 17G."),
        ],
    ),
]
