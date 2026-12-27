"""The R760xs's options, grouped as Dell's thermal tables treat them. Prose
only; the numbers live in rules.py."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="cage",
        name="Drive cage",
        blurb=L(
            novice="The drive layout at the front decides how much air reaches everything behind it.",
            standard="Eight Table 3 columns; the 3.5-inch cages cost the processors 5 °C and cap the fans at 90 %.",
            expert="8 columns; 3.5-inch: -5 °C, fans 90 %.",
        ),
        limits="12 x 3.5-inch: no A2 GPU, HPR heat sink, no A3/A4. Rear drives only with 12 x 3.5-inch.",
        region_ids=["drives", "rear-drives"],
        options=[
            CatalogOption(id="nobp", name="No backplane", summary="Up to 45 °C.", details="The coolest column: 150 W processors and every DIMM but 96 GB allow 45 °C."),
            CatalogOption(id="12x35", name="12 x 3.5-inch", summary="35 °C at best; 30 with 250 W.", details="The A2 GPU is Not supported here, with or without the rear module."),
            CatalogOption(id="16x25", name="16 x 2.5-inch", summary="40 °C at best.", details="The same 250 W processor allows 35 °C here, 5 more than in 12 x 3.5-inch."),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processors",
        blurb=L(
            novice="Two Xeon processors; the hotter ones allow less warm rooms and need the bigger heat sink.",
            standard="125 to 250 W in the table; 195 W and up cap every column at 35 °C or lower.",
            expert="CPU rows 125-250 W.",
        ),
        limits="HPR heat sink at 185 W and up; above 185 W, no A3/A4.",
        region_ids=["cpu1", "cpu2"],
        options=[
            CatalogOption(id="4514Y", name="Xeon 4514Y, 150 W", summary="45 °C without a backplane.", details="Standard heat sink."),
            CatalogOption(id="5512U", name="Xeon 5512U, 185 W", summary="40 °C in most cages.", details="HPR heat sink; still A3/A4-eligible (not above 185 W)."),
            CatalogOption(id="6548Y+", name="Xeon 6548Y+, 250 W", summary="35 °C; 30 in 12 x 3.5-inch.", details="HPR heat sink; A2 class only."),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Sixteen memory slots; the largest 96 GB sticks are the ones Dell's table holds to cooler rooms.",
            standard="16 RDIMM slots, 8 channels per processor; the 96 GB RDIMM row matches the 250 W processor row.",
            expert="96 GB = 250 W row; others = 150 W row.",
        ),
        limits="Up to 5200 MT/s with 5600-rated DIMMs; 128 GB and larger excluded from A3/A4.",
        region_ids=["dimms1", "dimms2"],
        options=[
            CatalogOption(id="96-5200", name="96 GB RDIMM 5200 (8.1 W)", summary="30 to 35 °C.", details="Ties with the 250 W processor in 12 x 3.5-inch at 30 °C."),
            CatalogOption(id="64-5200", name="64 GB RDIMM 5200 (7.7 W)", summary="35 to 45 °C.", details="Dell lists the 64 GB 4800 RDIMM at 12 W; the twin records both figures and does not explain the difference."),
        ],
    ),
    CatalogCategory(
        id="extras",
        name="GPU, boot card, power",
        blurb=L(
            novice="The small extras: a 75 W graphics card, a boot card and the second power supply can each set the room on their own.",
            standard="A2 GPU 30 to 35 °C (Not supported in 12 x 3.5-inch); BOSS 35 °C everywhere; A3/A4 need two PSUs.",
            expert="A2 30-35/NS; BOSS 35; 2 PSU for A3/A4.",
        ),
        limits="A2 in slots 3, 4 and 6, two at most; BOSS, GPU and rear module put an HPR Gold fan in zone 1.",
        region_ids=["gpu-slots", "boss", "psus", "fan-zone1"],
        options=[
            CatalogOption(id="a2", name="NVIDIA A2", summary="30 or 35 °C.", details="Takes 10 °C off a 185 W build in 8 x 3.5-inch."),
            CatalogOption(id="boss", name="BOSS-N1", summary="35 °C in every cage.", details="Drops a 45 °C build to 35."),
            CatalogOption(id="psu2", name="Second PSU", summary="Required above 35 °C.", details="A3 and A4 need two PSUs in redundant mode."),
        ],
    ),
]
