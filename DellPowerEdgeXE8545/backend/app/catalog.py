"""The XE8545's options, grouped by what they decide. Prose only; the numbers
live in rules.py and every one is read there from Dell's Technical Guide."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="gpu",
        name="GPU module",
        blurb=L(
            novice=(
                "The one choice that sets the room: four A100s either way, with 40 GB of "
                "memory each at 400 W, or 80 GB each at 500 W."
            ),
            standard="Four A100 SXM4 either way; the module sets GPU memory, GPU heat and the room (Table 33).",
            expert="4x A100 SXM4: 40 GB/400 W or 80 GB/500 W.",
        ),
        limits="The 80 GB, 500 W module is not supported within ASHRAE A2; maximum ambient 28 °C.",
        region_ids=["gpu1", "gpu2", "gpu3", "gpu4", "nvlink"],
        options=[
            CatalogOption(id="40", name="A100 40 GB, 400 W", summary="160 GB in all; ASHRAE A2, 35 °C.",
                          details="Supported in every column of Table 33; iDRAC warns at its normal 38 °C."),
            CatalogOption(id="80", name="A100 80 GB, 500 W", summary="320 GB in all; 28 °C.",
                          details="400 W more GPU heat for the server. iDRAC's warning moves to 28 °C, and Dell says the GPUs may lower their power from there."),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processors",
        blurb=L(
            novice="Two AMD EPYC processors. Dell's table supports all of them in the normal room range, so they never set the room.",
            standard="Two EPYC 7003, 180 to 280 W (Table 7); Table 32 supports them all, so none binds.",
            expert="EPYC 7003 x2; none binds.",
        ),
        limits="CPU TDP above 280 W is not supported; the 2U HPR (Silver) heat sink supports all TDP.",
        region_ids=["cpu1", "cpu2", "dimms1", "dimms2"],
        options=[
            CatalogOption(id="7763", name="EPYC 7763", summary="64 cores, 280 W.", details="The part ServeTheHome tested; the twin's story uses it."),
            CatalogOption(id="7713", name="EPYC 7713", summary="64 cores, 225 W.", details="The same cores for 110 W less across two sockets."),
            CatalogOption(id="75F3", name="EPYC 75F3", summary="32 cores, 280 W.", details="Fewer, faster cores."),
            CatalogOption(id="7413", name="EPYC 7413", summary="24 cores, 180 W.", details="The lowest-power part in Table 7."),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            novice="Four 2,400 W supplies. A loaded XE8545 uses more than one of them can give.",
            standard="4 x 2,400 W Platinum; not redundant, PSU redundant or A/B grid redundant (Table 1).",
            expert="4 x 2400 W; three policies.",
        ),
        limits="ServeTheHome measured over 2.5 kW with 400 W GPUs: more than one supply carries.",
        region_ids=["psus"],
        options=[
            CatalogOption(id="ab-grid", name="A/B grid redundant", summary="Two supplies on each feed.",
                          details="ServeTheHome's advice: two for an A side and two for a B side."),
            CatalogOption(id="psu-redundant", name="PSU redundant", summary="Survives one supply.",
                          details="ServeTheHome notes a 3+1 split loads the feeds unevenly when one fails; Dell's guide gives no count."),
        ],
    ),
    CatalogCategory(
        id="room",
        name="The room",
        blurb=L(
            novice="Air is the coolant here, so the room's temperature and height above sea level are part of the build.",
            standard="ASHRAE A2, 10 to 35 °C, minus 1 °C per 300 m above 900 m (Table 28); 3,048 m at most.",
            expert="A2 10-35 °C; -1 °C/300 m > 900 m; 3048 m max.",
        ),
        limits="Dell prints the altitude slope for A2 only; the twin applies it to the 28 °C limit too and says so.",
        region_ids=["gpu-fans", "cpu-fans"],
        options=[
            CatalogOption(id="a2", name="ASHRAE A2 room", summary="Up to 35 °C.", details="The 40 GB build's ceiling."),
            CatalogOption(id="cool", name="A 28 °C room", summary="The 80 GB build's ceiling.", details="iDRAC warns from 28 °C with the 80 GB GPUs."),
        ],
    ),
]
