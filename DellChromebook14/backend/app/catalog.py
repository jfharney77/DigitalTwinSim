"""Configuration catalog: what Dell's page lists for the Chromebook 14, and
the cart choices the twin adds (which are no vendor's)."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .profiles import CONFLICTS, FACTS, NOT_PUBLISHED


def _option(id, name, summary, details):
    return CatalogOption(id=id, name=name, summary=summary, details=details)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="build",
        name="Build",
        blurb="One processor, five builds on Dell's page.",
        limits="Where Dell's page disagrees with itself. " + " ".join(CONFLICTS),
        region_ids=["soc", "memory", "storage", "panel"],
        options=[
            _option("base", "4 GB, 64 GB eMMC", "The base build, $570.00 on the page when read.", L(
                standard=(
                    f"{FACTS['processor']}. 4GB LPDDR5 at up to 6400 MT/s, "
                    "integrated. 14-inch FHD+ TN, non-touch."
                ),
                novice=(
                    "The basic laptop: a small 6 watt processor, 4 gigabytes "
                    "of working memory, 64 gigabytes of storage and a "
                    "14-inch screen that is not a touch screen."
                ),
                expert="N150, 4 GB LPDDR5, 64 GB eMMC, TN non-touch.",
            )),
            _option("mem-8", "8 GB, 64 GB eMMC", "$100.00 more.", L(
                standard="The same laptop with 8 GB of memory; Dell also lists it with a touch panel at the same $100.00.",
                novice=(
                    "Twice the working memory, for 100 dollars more. Dell "
                    "lists a touch-screen version at the same extra price."
                ),
                expert="8 GB; touch variant same +$100.",
            )),
            _option("ufs-128", "8 GB, 128 GB UFS", "$190.00 more.", L(
                standard="8 GB of memory and 128 GB of UFS storage; also listed with touch at the same $190.00.",
                novice=(
                    "More memory and twice the storage, of a faster kind, "
                    "for 190 dollars more. A touch-screen version costs the "
                    "same."
                ),
                expert="8 GB, 128 GB UFS; touch variant same +$190.",
            )),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery",
        blurb="One pack size, and an option Dell names without describing.",
        limits="Not published: " + "; ".join(NOT_PUBLISHED[:3]) + ".",
        region_ids=["battery", "charger"],
        options=[
            _option("pack-45", "3-cell, 45 Wh", "ExpressCharge and ExpressCharge Boost capable.", L(
                standard=(
                    "The only pack size. On the twin's estimated school day "
                    "it ends at 38 percent new and 22.5 percent at 80 "
                    "percent health."
                ),
                novice=(
                    "The battery every version has. On this twin's guessed "
                    "school day it finishes with more than a third left "
                    "when new, and about a fifth left once it has aged."
                ),
                expert="45 Wh: 38% left new, 22.5% at SOH 80 (estimated day).",
            )),
            _option("long-life", "Long lifecycle battery", "$20.00 more, with a 3-year limited hardware warranty.", L(
                standard=(
                    "Dell's page gives the name, the price and the "
                    "warranty, and nothing about capacity, chemistry or "
                    "cycle life. The twin models no difference; pack health "
                    "is an input instead."
                ),
                novice=(
                    "A battery meant to wear out more slowly, for 20 "
                    "dollars more, with a three-year guarantee. Dell does "
                    "not say how it differs, so this twin does not pretend "
                    "to know."
                ),
                expert="+$20, 3-year warranty; no terms published, none modelled.",
            )),
        ],
    ),
    CatalogCategory(
        id="charge-mode",
        name="Charge mode",
        blurb="How fast one pack fills, and so how much the cart asks of the wall.",
        limits=(
            "Dell's page says the pack is capable of both fast modes and "
            "gives no watts. The two figures are Dell's from a support "
            "article quoted by another twin and not re-read; the standard "
            "rate is the twin's estimate."
        ),
        region_ids=["charger", "adapter", "usbc"],
        options=[
            _option("standard", "Standard", "An estimated 18 W into the pack, 21.1 W at the wall.", L(
                standard="The twin's estimate of an ordinary charge: 40 percent of the pack an hour. 30 units draw 632 W.",
                novice=(
                    "Ordinary, gentle charging. The speed is this twin's "
                    "guess. Thirty laptops take 632 watts, less than half "
                    "of what the socket can carry."
                ),
                expert="0.4C estimate; 30 units 632 W.",
            )),
            _option("express", "ExpressCharge", "80 percent in about an hour: 36 W into the pack, 42.1 W at the wall.", L(
                standard="30 units draw 1,263 W of the circuit's 1,440 W. Up to 34 fit.",
                novice=(
                    "Dell's fast charging. Thirty laptops take 1,263 watts "
                    "and the socket can carry 1,440, so the whole class "
                    "charges together."
                ),
                expert="30 units 1,263 W; 34 max.",
            )),
            _option("boost", "ExpressCharge Boost", "35 percent in about 20 minutes: 47.25 W into the pack, 55.3 W at the wall.", L(
                standard=(
                    "30 units draw 1,658 W, over 1,440 W for up to 20 "
                    "minutes; 26 fit. It runs only below 35 percent and "
                    "saves about six minutes."
                ),
                novice=(
                    "Dell's fastest charging, for a nearly empty battery. "
                    "Thirty laptops on it take more than the socket should "
                    "carry steadily, for up to twenty minutes. Only 26 fit."
                ),
                expert="30 units 1,658 W; 26 max; below 35% only.",
            )),
        ],
    ),
    CatalogCategory(
        id="cart",
        name="Cart and circuit",
        blurb="The room's half of the question. None of this is a Dell product.",
        limits=(
            "The cart is generic and the circuit is an input: 120 V, 15 A, "
            "held to 80 percent, as US practice does. Other countries' "
            "circuits differ; the calculator takes other values."
        ),
        region_ids=["outlet", "cart-strip", "bank-a", "bank-b"],
        options=[
            _option("all-at-once", "All 30 at once", "Every outlet live.", L(
                standard="The fastest plan on ExpressCharge: every pack full in about 90 minutes after an ordinary day.",
                novice=(
                    "Every laptop charges at the same time. With Dell's "
                    "ordinary fast charging this fits the socket and is the "
                    "quickest way to fill the class."
                ),
                expert="30 at once; ~90 min on Express.",
            )),
            _option("two-banks", "Two banks of 15", "One bank after the other.", L(
                standard="Halves the cart's peak and doubles the time to the last full pack.",
                novice=(
                    "Half the laptops charge, then the other half. The "
                    "socket is asked for half as much, and the class takes "
                    "twice as long to charge."
                ),
                expert="Half the peak, twice the time.",
            )),
        ],
    ),
]
