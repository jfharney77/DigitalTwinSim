"""The PowerEdge R360 as a menu, asked one question: what does each choice
do to the room the server may live in?

Processor, slot, card, supply and class entries are generated from
``rules.py``, so a verdict quoted here is the rule's, not a second copy.
Categories map to anatomy regions via ``region_ids``.
"""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .rules import (
    A3A4_CPU_MAX_W,
    CARD_LABEL,
    CARDS,
    CPUS,
    PSU_LABEL,
    PSU_TYPES,
    SLOT_FANS,
    SLOT_LABEL,
    SLOTS,
)


def _cpu(c) -> CatalogOption:
    hot = c.tdp_watts > A3A4_CPU_MAX_W
    sink = "1U Performance" if hot else "1U STD"
    return CatalogOption(
        id=f"cpu-{c.model.lower()}",
        name=f"{c.family} {c.model}",
        summary=f"{c.cores} cores, {c.tdp_watts} W: " + ("A2 rooms only." if hot else "allowed in A2, A3 and A4."),
        details=(
            f"Dell's US product page lists the {c.model} at {c.tdp_watts} W. The manual's Table 3 "
            f"puts it under the {sink} heat sink, rated to 35 °C. "
            + ("The A3/A4 list reads \"CPU TDP greater than 80 W is not supported\", so a build with "
               "it may not live in a room warmer than 35 °C."
               if hot else "It is inside the A3/A4 list's 80 W limit.")
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=L(
            novice=(
                "One processor, picked from eighteen. The four 95 watt ones are the fastest, and "
                "the only ones Dell's manual keeps out of rooms warmer than 35 °C."
            ),
            standard="One of eighteen processors from 35 W to 95 W; the 95 W parts are A2 only.",
            expert="18 SKUs; TDP > 80 W is A2 only.",
        ),
        limits="A3/A4: CPU TDP greater than 80 W is not supported (manual, ASHRAE A3/A4 environment).",
        region_ids=["cpu", "heatsink"],
        options=[_cpu(c) for c in CPUS],
    ),
    CatalogCategory(
        id="slot",
        name="Riser or boot module",
        blurb="What fills the back of the board decides the fans (Table 3), and the BOSS-N1 decides the room.",
        limits="A3/A4: BOSS-N1 (M.2) module is not supported. With an A2 GPU, Config 3 is not supported (Table 4).",
        region_ids=["riser", "boss", "fans"],
        options=[
            CatalogOption(
                id=f"slot-{s}", name=SLOT_LABEL[s],
                summary=f"{SLOT_FANS[s]} fans." + (" A2 rooms only." if s == "boss" else ""),
                details=(
                    f"Table 3 of the manual gives this configuration {SLOT_FANS[s]} fans at up to 35 °C. "
                    + ("The A3/A4 list refuses the BOSS-N1, so a mirrored boot pair costs the warm room."
                       if s == "boss" else "Nothing in the A3/A4 list refuses it.")
                ),
            )
            for s in SLOTS
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="GPU",
        blurb="The NVIDIA A2: 60 W, low profile, and A2 rooms only.",
        limits="A3/A4: A2 GPU card is not supported. Table 4: not with neither riser nor BOSS-N1; slot 2 filled or blanked.",
        region_ids=["gpu"],
        options=[
            CatalogOption(id="gpu-none", name="No GPU", summary="Nothing to refuse.",
                          details="Without the A2 the GPU rules do not bind."),
            CatalogOption(
                id="gpu-a2", name="NVIDIA A2", summary="60 W, single-wide, low profile: A2 rooms only.",
                details=(
                    "The product page lists the NVIDIA Ampere A2 (60 W, 16 GB, passive, low profile). "
                    "Table 4 allows it with the riser or the BOSS-N1, and the A3/A4 list refuses it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="card",
        name="Peripheral cards",
        blurb="A card is fine in an A2 room; in A3 or A4 it must be Dell-qualified and 25 W or less.",
        limits="A3/A4: non-Dell qualified peripheral cards and/or peripheral cards greater than 25 W are not supported.",
        region_ids=["riser"],
        options=[
            CatalogOption(id=f"card-{c}", name=CARD_LABEL[c],
                          summary="A2 rooms only." if c == "over25" else "Allowed in every class.",
                          details=("The A3/A4 list refuses it." if c == "over25"
                                   else "Nothing in the A3/A4 list refuses it."))
            for c in CARDS
        ],
    ),
    CatalogCategory(
        id="psu",
        name="Power supplies",
        blurb="The outlet decides the supply, and a warm room wants two of them.",
        limits=(
            "700 W Titanium: \"200-240V ONLY, not for 100-120V outlet\" (product page). "
            "A3/A4: two PSUs are required in redundant mode."
        ),
        region_ids=["psus"],
        options=[
            CatalogOption(
                id=f"psu-{p}", name=PSU_LABEL[p],
                summary="Any outlet from 100 to 240 V." if p == "600-platinum" else "200 to 240 V only.",
                details=(
                    "The supply a 120 V closet outlet takes."
                    if p == "600-platinum"
                    else "The more efficient supply, and the one an ordinary US closet outlet refuses."
                ),
            )
            for p in PSU_TYPES
        ],
    ),
    CatalogCategory(
        id="room",
        name="Room (ASHRAE class)",
        blurb="The class is not ordered separately from the parts: the parts decide it.",
        limits="Manual Tables 1 to 3, each less 1 °C per 300 m above 900 m; maximum altitude 3,048 m (Table 4).",
        region_ids=["drives", "fans"],
        options=[
            CatalogOption(id="room-a2", name="A2, 10 to 35 °C", summary="Every build Table 3 lists.",
                          details="The ordinary data center class, and the only one the 95 W parts, the BOSS-N1 and the A2 GPU allow."),
            CatalogOption(id="room-a3", name="A3, 5 to 40 °C", summary="Sold as \"ASHRAE A3, 40C ambient environment\".",
                          details="Needs a processor of 80 W or less, no BOSS-N1, no A2 GPU, cards of 25 W or less and two supplies."),
            CatalogOption(id="room-a4", name="A4, 5 to 45 °C", summary="Sold as \"ASHRAE A4, 45C ambient environment\".",
                          details="The same list as A3. Under the manual's slopes it stays 10 °C above A2 at every altitude."),
        ],
    ),
]
