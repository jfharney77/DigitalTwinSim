"""Configuration catalog for the Pro Rugged 12 Tablet twin. Categories map
onto the heat map through ``region_ids``. Dell figures are from the UK
product page read on 2026-12-10; review figures name the review; watts the
twin uses are labelled illustrative or estimated."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "Intel Core Ultra 200V (Lunar Lake). In the sun, the processor's "
            "watts are the ones the screen-first policy gives back."
        ),
        limits="Chosen at purchase",
        region_ids=["soc"],
        options=[
            CatalogOption(
                id="ultra5-236v",
                name="Intel Core Ultra 5 236V vPro",
                summary="8 cores, up to 4.7 GHz, 40 TOPS NPU (Dell).",
                details=L(
                    novice=(
                        "The processor Dell's UK page shows by default. Intel rates "
                        "it at 17 watts for steady work and up to 37 watts in short "
                        "bursts, and promises at least 8 watts. In the twin it asks "
                        "for 12 watts, and in direct sun it may get less."
                    ),
                    standard=(
                        "Intel lists 17 W processor base power, 37 W maximum turbo "
                        "power and 8 W minimum assured power. The twin's field "
                        "application asks for 12 W (illustrative) and is never cut "
                        "below the 8 W floor."
                    ),
                    expert="17 W PBP, 37 W MTP, 8 W min assured; twin asks 12 W.",
                ),
            ),
            CatalogOption(
                id="ultra7-266v",
                name="Intel Core Ultra 7 266V",
                summary="The higher option on Dell's page, listed at 17 W.",
                details=(
                    "Dell's page lists the Core Ultra 7 266V with a 17 W figure. In "
                    "a sealed shell a faster chip does not raise the ceiling: in "
                    "direct sun the shell, not the silicon, sets the watts."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb="12-inch FHD+ touch, 1,200 nits, anti-glare, with a stylus (Dell).",
        limits="One panel; brightness is what the twin trades",
        region_ids=["panel", "face"],
        options=[
            CatalogOption(
                id="panel-1200",
                name="12-inch FHD+ touch, 1,200 nits",
                summary="Readable in direct sun only near full brightness.",
                details=(
                    "At 100,000 lux of sun the twin's estimated 1.8% reflectance "
                    "puts about 573 nits of glare on the glass; an ambient contrast "
                    "ratio of 3 then needs about 1,149 nits, nearly all of the "
                    "1,200. The backlight turns those nits into about 6.9 W of heat "
                    "inside the shell (estimated efficacy)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="batteries",
        name="Batteries",
        blurb="2-cell 35.6 Wh, with a second 35.6 Wh pack as an option (Dell).",
        limits="One or two packs; reviews describe both as hot-swappable",
        region_ids=["pack-main", "pack-second"],
        options=[
            CatalogOption(
                id="one-pack",
                name="One 35.6 Wh battery, second bay covered",
                summary="Dell's default: a battery airbay cover in the second position.",
                details=(
                    "The twin's afternoon draws about 58 Wh, more than one pack. On "
                    "one pack the shift would end before the truck."
                ),
            ),
            CatalogOption(
                id="two-packs",
                name="Two 35.6 Wh batteries, 71.2 Wh",
                summary="The secondary battery option; the twin's shift uses both.",
                details=(
                    "71.2 Wh in all. StorageReview measured 13 h 14 min in PCMark 10 "
                    "Modern Office with both; the twin's shift is a harder load and "
                    "quotes only its own arithmetic."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="bays",
        name="Ports and bays",
        blurb=(
            "Two Thunderbolt 4, one USB 3.2 Gen 1 with PowerShare, a headset "
            "jack, and optional top and side bays (Dell)."
        ),
        limits="Every opening is sealed; none admits cooling air",
        region_ids=["edge-left", "edge-right"],
        options=[
            CatalogOption(
                id="top-bay",
                name="Top I/O bay",
                summary="RJ45, Fischer USB, USB 3.2 Gen 1, 1D/2D barcode scanner, or blank.",
                details="Options listed on Dell's UK page; the blank is the default.",
            ),
            CatalogOption(
                id="side-bay",
                name="Side I/O bay",
                summary="HDMI 2.1 (TMDS) or USB 3.2 Gen 1.",
                details="Options listed on Dell's UK page.",
            ),
        ],
    ),
]
