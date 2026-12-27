"""The PowerEdge R7625 as a menu, asked one question: which socket does each
choice need, and which room does it allow?

Processor, riser and GPU entries are generated from ``rules.py``, so a row
quoted here is the rule's, not a second copy. Categories map to anatomy
regions via ``region_ids``.
"""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .rules import CHASSIS, CPUS, DIMM_SIZES_GB, HOT_ROOM_CPU_MAX_W, HOT_ROOM_DIMM_MAX_GB, RISER_CONFIGS


def _cpu(c) -> CatalogOption:
    hot = c.tdp_watts > HOT_ROOM_CPU_MAX_W
    return CatalogOption(
        id=f"cpu-{c.model.lower()}",
        name=f"EPYC {c.model}",
        summary=f"{c.cores} cores, {c.tdp_watts} W: " + ("A2 rooms only." if hot else "allowed in A2, A3 and A4."),
        details=(
            f"Dell's US product page lists the {c.model} at {c.tdp_watts} W. "
            + ("The A3/A4 list reads \"CPU TDP greater than 200W are not supported\"."
               if hot else "It is inside the A3/A4 list's 200 W limit.")
        ),
    )


def _riser(r) -> CatalogOption:
    return CatalogOption(
        id=f"riser-{r.number}",
        name=f"Config {r.number}",
        summary=(f"{r.risers}; {r.cpus} processor{'s' if r.cpus > 1 else ''}; slots {r.slots_cpu1} / "
                 f"{r.slots_cpu2}; up to {r.a2_max} A2, {r.dw_max} double-wide."),
        details=(
            f"Manual Table 2: x8 / x16 slots on processor 1: {r.x8_cpu1} / {r.x16_cpu1}; on processor 2: "
            f"{r.x8_cpu2} / {r.x16_cpu2}; rear storage {'possible' if r.rear_storage else 'not possible'}. "
            f"GPU rows from {r.table}."
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            novice=(
                "Eighteen AMD EPYC processors. Only two of them, the 9124 and the 9224, use 200 watts "
                "or less, and only those two are allowed in a room warmer than 35 °C."
            ),
            standard="Eighteen EPYC 9004 processors from 200 W to 400 W; two are allowed in A3 and A4.",
            expert="18 SKUs; TDP > 200 W is A2 only (2 pass).",
        ),
        limits="A3/A4: CPU TDP greater than 200W are not supported (manual, thermal air restrictions).",
        region_ids=["cpu1", "cpu2"],
        options=[_cpu(c) for c in CPUS],
    ),
    CatalogCategory(
        id="riser",
        name="Riser configuration",
        blurb=L(
            novice=(
                "Sixteen ways to fit the riser boards that hold expansion cards. Fifteen of them "
                "need both processors, because their slots are wired to the second one."
            ),
            standard="Sixteen configurations in manual Table 2; only Config 9 works with one processor.",
            expert="16 configs; 1P: Cfg 9 only.",
        ),
        limits="Table 2: # of CPUs per configuration; Table 1: each slot's processor.",
        region_ids=["riser1", "riser2", "riser3", "riser4"],
        options=[_riser(r) for r in RISER_CONFIGS],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Twelve DDR5 channels per processor, one DIMM each, 4800 MT/s.",
        limits=f"A3/A4: DIMMs greater than {HOT_ROOM_DIMM_MAX_GB} GB are not supported.",
        region_ids=["dimms-cpu1", "dimms-cpu2"],
        options=[CatalogOption(
            id=f"dimm-{g}", name=f"{g} GB RDIMM",
            summary="A2 rooms only." if g > HOT_ROOM_DIMM_MAX_GB else "Allowed in every class.",
            details=(f"Twelve of them per processor at one DIMM per channel: {12 * g} GB per socket. "
                     + ("The store's default size. " if g == 64 else "")
                     + (f"The A3/A4 list refuses DIMMs over {HOT_ROOM_DIMM_MAX_GB} GB." if g > HOT_ROOM_DIMM_MAX_GB
                        else "Inside the A3/A4 list's limit.")),
        ) for g in DIMM_SIZES_GB],
    ),
    CatalogCategory(
        id="chassis",
        name="Chassis",
        blurb="Six front-storage chassis on the product page; 12 x 3.5-inch is the default.",
        limits="Technical guide (as quoted, not re-read): no GPU on 12 x 3.5-inch or with a rear module.",
        region_ids=["drives", "rear"],
        options=[CatalogOption(id=f"chassis-{c.id}", name=c.label,
                               summary="No GPU (guide, as quoted)." if c.id == "12x35" else "GPUs per the riser's table.",
                               details=("The store default. The technical guide, as DCI-122 quotes it, allows no GPU "
                                        "on it." if c.id == "12x35" else
                                        "Listed on the product page; the GPU rows are the riser configuration's.")) for c in CHASSIS],
    ),
]
