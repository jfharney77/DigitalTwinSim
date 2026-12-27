"""Configuration catalog for the Pro Max Micro twin. Dell figures are from the
US product page read on 2026-12-10; Intel and NVIDIA figures name their
pages; every other watt is the twin's labelled estimate."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="adapter",
        name="Adapter",
        blurb="The machine's only power supply, outside the box.",
        limits="One adapter; its rating bounds all six loads",
        region_ids=["adapter", "dc-in"],
        options=[
            CatalogOption(
                id="adapter-280",
                name="280 W 7.4 mm AC adapter",
                summary="Dell's default.",
                details=L(
                    novice=(
                        "The standard brick. In the twin's render it never runs short: even "
                        "with the processor sprinting and the card at full power the machine "
                        "asks about 215 watts, so 65 are left over."
                    ),
                    standard=(
                        "The default. Under the twin's render the ledger peaks at about "
                        "215.5 W during the processor's burst, so over budget stays 0 on "
                        "every step."
                    ),
                    expert="Default. Peak 215.5 W; over budget 0.",
                ),
            ),
            CatalogOption(
                id="adapter-180",
                name="180 W 7.4 mm, 19.5 V AC adapter",
                summary="An option on Dell's page.",
                details=(
                    "Dell's page does not say which graphics options it is sold with. In the "
                    "twin's what-if with the RTX PRO 4000 SFF the burst asks 35.5 W beyond "
                    "it, and the sharing rule decides who gives that back."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb="Intel Core Ultra 200S desktop parts, all listed at 65 W.",
        limits="Chosen at purchase",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="ultra5-235",
                name="Intel Core Ultra 5 235",
                summary="14 cores, 2.9 to 5.0 GHz, 65 W (Dell); the default.",
                details="Intel lists 65 W processor base power and 121 W maximum turbo power.",
            ),
            CatalogOption(
                id="ultra9-285",
                name="Intel Core Ultra 9 285",
                summary="24 cores, 1.9 to 5.6 GHz, 65 W (Dell).",
                details=(
                    "The twin models the default 235. Intel's maximum turbo figure for the "
                    "285 was not read for this twin, so it is not quoted."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics",
        blurb="Integrated by default; workstation cards as options.",
        limits="One card; Dell states a power figure only for the two RTX PRO cards",
        region_ids=["gpu"],
        options=[
            CatalogOption(
                id="rtx-pro-4000-sff",
                name="NVIDIA RTX PRO 4000 Blackwell SFF Edition, 24 GB GDDR7",
                summary="70 W (Dell and NVIDIA). The card the twin models.",
                details=(
                    "Dual-slot, half-height, active cooling (NVIDIA). A 70 W card has no burst "
                    "to give back, which is why the twin's cpu-first rule cuts the processor first."
                ),
            ),
            CatalogOption(
                id="rtx-pro-2000",
                name="NVIDIA RTX PRO 2000 Blackwell, 16 GB GDDR7",
                summary="70 W (Dell).",
                details="The same 70 W line in the ledger as the 4000 SFF.",
            ),
            CatalogOption(
                id="integrated",
                name="Intel integrated graphics",
                summary="Dell's default; no card in the ledger.",
                details="Without a card the machine is the burst-only story: one heat source.",
            ),
        ],
    ),
    CatalogCategory(
        id="memory-storage",
        name="Memory and storage",
        blurb="Up to 96 GB DDR5 CSoDIMM; one Gen4 and one Gen5 M.2 2280 slot.",
        limits="Two memory slots, two M.2 slots",
        region_ids=["memory", "storage-a", "storage-b"],
        options=[
            CatalogOption(
                id="mem-96",
                name="96 GB: 2 x 48 GB DDR5-6400 CSoDIMM",
                summary="The largest memory option listed (Dell).",
                details="Held at 6 W in the ledger (estimate).",
            ),
            CatalogOption(
                id="ssd-gen5-4tb",
                name="4 TB M.2 2280 Gen5 SED",
                summary="The largest SSD listed (Dell).",
                details="Two SSDs together are held at 8 W (estimate).",
            ),
        ],
    ),
]
