"""The PowerEdge HS5610 as a menu: the choices that decide where a
technician stands, and the ones that do not.

Categories map to anatomy regions via ``region_ids``
(``tests/test_catalog.py``). Product figures are from Dell's HS5610 product
page; the rail facts from Dell's InfoHub article on the blind-mate rail kit;
the OSM sentence from Dell's Open Server Manager documentation (all read
2026-12-10, see ``sources.json``). Hot-aisle counts come from the engine.
"""

from __future__ import annotations

from .engine import SENTENCE_BLIND_MATE, SENTENCE_CMA, simulate
from .leveling import L
from .models import CatalogCategory, CatalogOption

_END = simulate()[-1]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="service-build",
        name="Which side you service it from",
        blurb=L(
            novice=(
                "The choice this twin is about. The ordinary build has its "
                "power plugged in at the back. The cold-aisle build carries "
                "power through its rails, so a repair can be done from the "
                "front."
            ),
            standard=(
                "Rear-I/O, or the cold-aisle-service configuration on "
                "blind-mate power rails. The choice decides how many walks "
                "into the hot aisle a repair costs."
            ),
            expert="Rear-I/O vs cold-aisle-service (blind-mate power rails).",
        ),
        limits=(
            "Dell: the blind-mate rails are for \"the HS5610 cold-aisle-service "
            f"configuration only\". {SENTENCE_CMA} {SENTENCE_BLIND_MATE}"
        ),
        region_ids=["hot-aisle", "cold-aisle", "rail-bracket-1", "rail-bracket-2", "psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="rear-io",
                name="Rear-I/O build",
                summary=(
                    f"{_END.rear.hot_aisle_entries} hot-aisle entries over the "
                    f"twin's story; every repair like it adds two."
                ),
                details=(
                    "Power cords plug into the PSUs at the back. To take the "
                    "server out they come out at the back, and they go back "
                    "in at the back. The procedure is the twin's, for an "
                    "ordinary rear-cabled server without a cable arm."
                ),
            ),
            CatalogOption(
                id="cold-aisle",
                name="Cold-aisle-service build, blind-mate power rails",
                summary=(
                    f"{_END.cold.hot_aisle_entries} hot-aisle entry over the "
                    f"story, and it is Dell's install step 3."
                ),
                details=(
                    "Static rails with power pass-through brackets. PSU "
                    "pigtails are plugged in at chassis assembly and "
                    "external power into the outer bracket, so the chassis "
                    "connects and disconnects its power as it slides. Dell "
                    "says the rails do not allow hot-swapping of internal "
                    "components or in-rack serviceability: the server comes "
                    "out to be worked on."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management controller firmware",
        blurb=L(
            novice=(
                "The small computer inside that lets an operator look after "
                "the server remotely can run Dell's own software or an "
                "open-source one."
            ),
            standard=(
                "Dell lists iDRAC9 and Open Server Manager built on OpenBMC "
                "for this server. The twin states only what Dell's pages say."
            ),
            expert="iDRAC9 or OSM (OpenBMC).",
        ),
        limits="The twin models no feature difference between the two.",
        region_ids=["bmc"],
        options=[
            CatalogOption(
                id="idrac9",
                name="iDRAC9",
                summary="Dell's own BMC firmware.",
                details="Listed under management on Dell's HS5610 product page.",
            ),
            CatalogOption(
                id="osm",
                name="Open Server Manager built on OpenBMC",
                summary="Dell's build of the open-source OpenBMC firmware.",
                details=(
                    "Dell's documentation calls it \"a Dell implementation of "
                    "OpenBMC for PowerEdge servers\", designed, tested and "
                    "validated to run securely on select PowerEdge platforms."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute",
        name="Processors and memory",
        blurb=L(
            novice="Two processors and sixteen memory slots. None of this changes where you stand.",
            standard=(
                "Two 4th or 5th Gen Intel Xeon Scalable processors, up to "
                "32 cores each; 16 DDR5 RDIMM slots, up to 5,600 MT/s, 2 TB."
            ),
            expert="2S Xeon Scalable 4th/5th Gen <=32C; 16 DIMMs, 2 TB.",
        ),
        limits="A DIMM is not hot-swappable: the server is powered down to replace one in either build.",
        region_ids=["cpu-1", "cpu-2", "dimm-a1"],
        options=[
            CatalogOption(
                id="xeon-5th-gen",
                name="5th Gen Intel Xeon Scalable",
                summary="Up to 32 cores per processor.",
                details="Dell's product page: \"Up to 2 x 5th generation Intel Xeon Scalable processors with up to 32 cores\".",
            ),
            CatalogOption(
                id="xeon-4th-gen",
                name="4th Gen Intel Xeon Scalable",
                summary="Up to 32 cores per processor.",
                details="Also listed on Dell's product page.",
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power supplies",
        blurb=L(
            novice="Two power supplies at the back. Where their leads plug in is the whole story.",
            standard="Two hot-swap PSU bays; Dell lists 700 W to 1,800 W units, including -48 VDC.",
            expert="2 PSUs, 700-1,800 W options, incl. 1,100 W LVDC.",
        ),
        limits="The twin does not model PSU redundancy modes: the sources read do not state them for the blind-mate build.",
        region_ids=["psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="psu-1800",
                name="1,800 W Titanium",
                summary="The largest unit Dell lists.",
                details="From Dell's HS5610 product page.",
            ),
            CatalogOption(
                id="psu-1100-lvdc",
                name="1,100 W LVDC, -48 to -60 VDC",
                summary="For DC-powered rows.",
                details="From Dell's HS5610 product page.",
            ),
            CatalogOption(
                id="psu-700",
                name="700 W",
                summary="The smallest unit Dell lists.",
                details="From Dell's HS5610 product page.",
            ),
        ],
    ),
]
