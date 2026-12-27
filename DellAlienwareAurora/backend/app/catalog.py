"""What Dell lists for the Aurora (ACT1250), as data.

Every option is one Dell's product page named on 2026-12-19. The power
figures in the card and processor entries are the engine's: each card's
entry quotes the budget ``engine.builds()`` computes for it, so the catalog
cannot drift from the arithmetic (``tests/test_catalog.py``).
"""

from __future__ import annotations

from .engine import (
    CPU_285K_MAX_TURBO_W,
    CPU_BASE_W,
    CPU_MAX_TURBO_W,
    PSU_RATED_W,
    REST_W,
    VRM_EFFICIENCY,
    builds,
    cpu_rail,
)
from .models import CatalogCategory, CatalogOption

_B = {b.id: b for b in builds()}


def _budget(build_id: str) -> str:
    b = _B[build_id]
    verdict = (
        f"{b.headroom_on_supply_watts} W inside a {PSU_RATED_W} W supply"
        if b.fits_supply else
        f"{-b.headroom_on_supply_watts} W over a {PSU_RATED_W} W supply"
    )
    return (
        f"With the {b.processor} at its limit the twin's budget is "
        f"{b.cpu_rail_watts} + {b.card_watts} + {b.rest_watts} = "
        f"{b.dc_load_watts} W (estimate), {verdict}."
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="graphics",
        name="Graphics card",
        blurb=(
            "The part a gaming desktop is bought for, and the largest single "
            "term in the power budget on two of the three options."
        ),
        limits=(
            "Dell lists three cards. NVIDIA publishes a total graphics power "
            "and a required system power for each; the second is a figure "
            "for any system, footnoted as based on a Ryzen 9 9950X PC."
        ),
        region_ids=["gpu", "vent-side"],
        options=[
            CatalogOption(
                id="rtx-5060-ti",
                name="GeForce RTX 5060 Ti 16 GB",
                summary="180 W card; NVIDIA asks for a 600 W system supply and Dell fits 500 W.",
                details=(
                    "NVIDIA lists 180 W total graphics power and 600 W "
                    "required system power, with one 8-pin cable or a 300 W "
                    "PCIe Gen 5 cable. " + _budget("265f-5060ti") + " This "
                    "is the build the trace plays and the only card whose "
                    "supply Dell's page shows."
                ),
            ),
            CatalogOption(
                id="rtx-5070",
                name="GeForce RTX 5070",
                summary="250 W card; NVIDIA asks for 650 W; Dell's page shows no supply for this build.",
                details=(
                    "NVIDIA lists 250 W total graphics power and 650 W "
                    "required system power. " + _budget("265f-5070") + " "
                    "That margin is smaller than the uncertainty in the "
                    "twin's two estimates, so the sum does not say which "
                    "supply this build has, and Dell's page does not either."
                ),
            ),
            CatalogOption(
                id="rtx-5080",
                name="GeForce RTX 5080",
                summary="360 W card; NVIDIA asks for 850 W; it cannot be on the 500 W supply.",
                details=(
                    "NVIDIA lists 360 W total graphics power and 850 W "
                    "required system power, with three 8-pin cables or one "
                    "450 W PCIe Gen 5 cable. " + _budget("265f-5080") + " "
                    "Dell lists three builds with this card and shows no "
                    "supply for any of them."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "At its limit the processor costs the supply more than the RTX "
            "5060 Ti does, once the board's regulators have taken their share."
        ),
        limits=(
            "Two processors are listed. Power limits are Intel's figures as "
            "tabled on Wikipedia; Intel's own pages returned 403 on the day "
            "this was written."
        ),
        region_ids=["cpu", "vrm"],
        options=[
            CatalogOption(
                id="core-ultra-7-265f",
                name="Intel Core Ultra 7 265F",
                summary=f"20 cores, {CPU_BASE_W} W base power, {CPU_MAX_TURBO_W} W maximum turbo power.",
                details=(
                    f"Dell lists it as 20 cores, 1.8 to 5.3 GHz. At "
                    f"{CPU_MAX_TURBO_W} W, through regulators the twin "
                    f"assumes are {VRM_EFFICIENCY:.0%} efficient, it costs "
                    f"the supply {cpu_rail(CPU_MAX_TURBO_W)} W (estimate). "
                    "The F means no built-in graphics, so the card is always "
                    "in use."
                ),
            ),
            CatalogOption(
                id="core-ultra-9-285k",
                name="Intel Core Ultra 9 285K",
                summary=f"24 cores, 125 W base power, {CPU_285K_MAX_TURBO_W} W maximum turbo power.",
                details=(
                    "Dell lists it with the RTX 5080 only, and says the "
                    "K-series processors are unlocked and can be overclocked. "
                    f"At {CPU_285K_MAX_TURBO_W} W it costs the supply "
                    f"{cpu_rail(CPU_285K_MAX_TURBO_W)} W on the same "
                    "regulator estimate. " + _budget("285k-5080")
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supply",
        name="Power supply",
        blurb="The budget itself. One supply is shown on Dell's page.",
        limits=(
            "Dell's page shows a supply for the RTX 5060 Ti build only. Form "
            "factor, connectors and protection settings are not published."
        ),
        region_ids=["psu", "wall"],
        options=[
            CatalogOption(
                id="psu-500-platinum",
                name="500 W 80 PLUS Platinum",
                summary="Listed with the clear side door on the RTX 5060 Ti build.",
                details=(
                    "500 W continuous. 80 PLUS Platinum certifies at least "
                    "90% efficiency at 20% load, 92% at 50% and 89% at 100% "
                    "on a 115 V input; a real unit does at least that well. "
                    "The twin uses those minimums, joined by straight lines, "
                    "for wall watts and the supply's own heat."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Processor cooling",
        blurb="Dell offers air or liquid cooling for the processor.",
        limits=(
            "No cooler rating, fan count or fan size is published. The twin "
            f"allows 8 W for fans inside its {REST_W} W for everything else "
            "(estimate)."
        ),
        region_ids=["cooler", "vent-top", "intake-front"],
        options=[
            CatalogOption(
                id="air-cooler",
                name="Air cooler",
                summary="What the listed RTX 5060 Ti build has.",
                details=(
                    "Dell's specifications for the listed build say Air "
                    "Cooler under Heatsink. This is what the twin draws."
                ),
            ),
            CatalogOption(
                id="liquid-240",
                name="Liquid cooler, 240 mm heat exchanger",
                summary="Dell's optional processor liquid cooling.",
                details=(
                    "Dell describes a 240 mm heat exchanger available with "
                    "the optional liquid cooling. The page's summary of "
                    "customer reviews mentions liquid-cooled operation while "
                    "the listed build has the air cooler; the twin records "
                    "both and models the air cooler. A pump would add a few "
                    "watts to the budget, which the twin does not estimate."
                ),
            ),
        ],
    ),
]
