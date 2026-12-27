"""The R760xd2's options, grouped the way the configurator groups them, with
the rule each one meets in Dell's tables. Prose only; the rules themselves
live in rules.py."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processors",
        name="Processors",
        blurb=L(
            novice="Two Intel Xeon chips at most, and not the hottest ones Intel makes.",
            standard="Up to two 4th or 5th Gen Xeon Scalable processors, in Table 3's four power rows.",
            expert="2S Xeon SPR/EMR; Table 3 rows 125 to 185 W.",
        ),
        limits="185 W at most; 150 W at most in configuration 1; 185 W barred at A4 (45 °C).",
        region_ids=["cpu1", "cpu2"],
        options=[
            CatalogOption(id="cpu125", name="125 W processors", summary="Supported in every configuration at 35 °C.",
                          details="Table 3: STD fan and 2U standard heat sink, 35 °C (95 °F), all four columns."),
            CatalogOption(id="cpu150", name="150 W processors", summary="The largest configuration 1 takes.",
                          details="Table 3: supported in all four columns at 35 °C. The twin's air puts configuration 1 with four rear disks right at its processor target here."),
            CatalogOption(id="cpu165", name="165 W processors", summary="Configurations 2 and 3 only.",
                          details="Table 3 reads NA in both configuration 1 columns."),
            CatalogOption(id="cpu185", name="185 W processors", summary="Configurations 2 and 3, and never at A4.",
                          details="\"Maximum CPU TDP supported is 185 W in configuration 2 and configuration 3\"; the A4 list: \"CPU TDP equal or greater than 185 W are not supported.\""),
        ],
    ),
    CatalogCategory(
        id="configurations",
        name="Configurations and rear storage",
        blurb=L(
            novice="Every layout has the same 24 disks up front; what changes from one layout to the next is what sits at the back.",
            standard="All three configurations carry 24 x 3.5-inch SAS/SATA at the front; the rear module and the slots differ.",
            expert="cfg 1: 4-bay rear; cfg 2: 2 x 2.5-inch, 5 LP slots; cfg 3: 2 x 2.5-inch, FH/FL riser.",
        ),
        limits="The rear module is not supported in fresh-air, A3 or A4 rooms.",
        region_ids=["drives-front", "drives-mid", "drives-rear"],
        options=[
            CatalogOption(id="cfg1-4x35", name="Configuration 1, rear 4 x 3.5-inch", summary="28 hard disks in all; 150 W processors at most.",
                          details="Four more 3.5-inch disks at the rear, in the processors' exhaust. In the twin a rear disk is what sets the fans in this build at 35 °C."),
            CatalogOption(id="cfg1-4x25", name="Configuration 1, rear 4 x 2.5-inch NVMe", summary="Four NVMe drives in 3.5-inch carriers.",
                          details="The same four-bay cage with NVMe drives in carrier adapters; the same 150 W processor limit in Table 3."),
            CatalogOption(id="cfg2", name="Configuration 2, rear 2 x 2.5-inch", summary="Two rear NVMe drives and five low-profile slots.",
                          details="The smaller rear module; processors up to 185 W. The PERC H965e is restricted to slot 3 here."),
            CatalogOption(id="cfg3", name="Configuration 3, rear 2 x 2.5-inch, full-height riser", summary="The only configuration that takes a GPU.",
                          details="Table 4: GPUs only in configuration 3, at 30 °C; a DDR5 DIMM blank is required."),
        ],
    ),
    CatalogCategory(
        id="drives",
        name="Drives",
        blurb=L(
            novice="Big spinning disks, each with a temperature limit set by its maker, not by Dell.",
            standard="3.5-inch SAS/SATA hard drives up front and in the middle; Dell's largest is 22 TB.",
            expert="3.5-inch 7.2K SAS/SATA; 22 TB max per bay.",
        ),
        limits="Rear 2.5-inch capacity restricted to 7.68 TB per drive (matrix notes).",
        region_ids=["drives-front", "drives-mid", "drives-rear"],
        options=[
            CatalogOption(id="hdd22", name="22 TB 3.5-inch 7,200 rpm SAS", summary="The twin's disk: 10 W busy, 6 W idle, 60 °C maximum.",
                          details="Figures from Oracle's 22 TB LFF SAS-3 specification (one datasheet standing for every maker): 10.0 W maximum workload, 0.41 A at 5 V and 0.33 A at 12 V idle, 0 to 50 °C operating case, 60 °C maximum sustained, AFR derating above 40 °C."),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb=L(
            novice="Sixteen memory slots; the largest sticks need a cooler room.",
            standard="16 DDR5 RDIMM slots, up to 1.5 TB; 96 GB DIMMs need a 30 °C ambient.",
            expert="16 x DDR5 RDIMM; 96 GB at 30 °C.",
        ),
        limits="96 GB DIMMs: 30 °C in every configuration.",
        region_ids=["dimms1", "dimms2"],
        options=[
            CatalogOption(id="dimm64", name="64 GB RDIMM", summary="No room restriction of its own.", details="The twin's default memory."),
            CatalogOption(id="dimm96", name="96 GB RDIMM", summary="Caps the build at 30 °C.", details="\"Need 30C ambient restriction for 96 GB memory\", the matrix notes."),
        ],
    ),
    CatalogCategory(
        id="extras",
        name="GPU, boot and power",
        blurb=L(
            novice="The extras each carry a rule about how warm the room may be.",
            standard="The A2 GPU, the BOSS-N1 boot module and the power supplies each meet a rule in the tables.",
            expert="A2 at 30 °C cfg 3; BOSS barred A3/A4; 2 PSUs at A3/A4.",
        ),
        limits="Fresh-air, A3, A4: no GPU, no BOSS-N1, two redundant PSUs, no card over 25 W, no OCP over 25G.",
        region_ids=["riser", "boss", "psus"],
        options=[
            CatalogOption(id="gpu-a2", name="NVIDIA A2 (low profile)", summary="Configuration 3 only, 30 °C.", details="Table 4. The twin counts it at 60 W, the top of NVIDIA's range for the card (an estimate)."),
            CatalogOption(id="boss-480", name="BOSS-N1, 480 GB", summary="Not supported at A3 or A4.", details="Thermal air restrictions."),
            CatalogOption(id="boss-960", name="BOSS-N1, 960 GB", summary="30 °C in configurations 2 and 3.", details="Matrix notes; also barred at A3 and A4."),
            CatalogOption(id="psu-pair", name="Two PSUs, redundant", summary="Required at A3 and A4.", details="The 1,100 W and 1,400 W mixed-mode units give 1,050 W at 100 to 120 V (PSU specifications)."),
        ],
    ),
]
