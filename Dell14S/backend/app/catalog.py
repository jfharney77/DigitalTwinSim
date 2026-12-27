"""Configuration catalog: what Dell's pages list for the two machines."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .profiles import CONFLICTS, NOT_PUBLISHED, PROFILES


def _option(id, name, summary, details):
    return CatalogOption(id=id, name=name, summary=summary, details=details)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="machine",
        name="Which size",
        blurb="One family, two sizes, one battery.",
        limits="Where Dell's pages differ. " + " ".join(CONFLICTS),
        region_ids=["panel", "battery"],
        options=[
            _option(key, f"{m['name']} ({m['model']})", m["panels"], L(
                standard=f"{m['weight']}. Processors: {m['processors']}. Price: {m['price']}.",
                novice=(
                    f"Size and weight: {m['weight']}. It can be bought with "
                    f"these processors: {m['processors']}. What it cost: "
                    f"{m['price']}."
                ),
                expert=f"{m['weight']}; {m['processors']}; {m['price']}.",
            ))
            for key, m in PROFILES.items()
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor in the battery tests",
        blurb="The three chips Dell's footnotes name.",
        limits="Dell does not publish the power limits it sets; none are shown.",
        region_ids=["soc"],
        options=[
            _option("cu5-322", "Core Ultra 5 322", "6 cores, 46 TOPS NPU, up to 4.4 GHz.", L(
                standard="Behind the 16S's 14-hour productivity claim.",
                novice=(
                    "The smallest of the three. Dell used it in the 16-inch "
                    "laptop for its office-work battery time of 14 hours."
                ),
                expert="16S productivity claim.",
            )),
            _option("cu7-355", "Core Ultra 7 355", "8 cores, 49 TOPS NPU, up to 4.7 GHz.", L(
                standard="Behind both streaming claims and both local-video claims.",
                novice=(
                    "The middle one. Dell used it for the film tests on both "
                    "laptops, both streaming and saved."
                ),
                expert="Streaming and local-video claims, both sizes.",
            )),
            _option("cu9-386h", "Core Ultra 9 386H", "16 cores.", L(
                standard=(
                    "Behind the 14S's 24-hour productivity claim, although the "
                    "14S page did not offer it when read."
                ),
                novice=(
                    "The largest one. Dell used it for the 14-inch laptop's "
                    "office-work time of 24 hours, but the shop page did not "
                    "list it for that laptop when this was read."
                ),
                expert="14S productivity claim; absent from the 14S page as read.",
            )),
        ],
    ),
    CatalogCategory(
        id="panel",
        name="Screen",
        blurb="The part of the draw a buyer chooses.",
        limits="No panel power is published: " + "; ".join(NOT_PUBLISHED) + ".",
        region_ids=["panel"],
        options=[
            _option("lcd", "LCD", "Backlit: draw follows area and brightness.", L(
                standard=(
                    "FHD+ up to 400 nits, QHD+ up to 120 Hz and 500 nits "
                    "(Dell's blog). The twin estimates its draw from area and "
                    "brightness."
                ),
                novice=(
                    "A screen with a light behind it. Turning it up costs "
                    "power; what is on the screen does not change it much."
                ),
                expert="Area x nits, estimated coefficient.",
            )),
            _option("oled", "OLED", "Each dot makes its own light: draw follows the picture.", L(
                standard=(
                    "100 percent DCI-P3 (Dell's blog). A white document costs "
                    "more than a dark film at the same brightness setting; "
                    "the twin's picture levels are estimates."
                ),
                novice=(
                    "A screen with no lamp behind it. Dark pictures save "
                    "power and white pages use more."
                ),
                expert="Area x nits x picture level, estimated.",
            )),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery and charging",
        blurb="The same pack in both sizes.",
        limits="3-cell, 70 Wh. Adapter wattage is not listed on either page.",
        region_ids=["battery", "ports-thunderbolt"],
        options=[
            _option("pack-70", "70 Wh, ExpressCharge", "3-cell, ExpressCharge and ExpressCharge Boost capable.", L(
                standard=(
                    "Dell's footnotes warn that the watt-hour rating is not an "
                    "indication of battery life. It is the other half of one: "
                    "hours are watt-hours divided by watts."
                ),
                novice=(
                    "The battery's size tells you how much energy it holds, "
                    "not how long it lasts. To know that you also need to "
                    "know how fast it is used."
                ),
                expert="Wh is half the figure; W is the other.",
            )),
        ],
    ),
]
