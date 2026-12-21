"""The Pro Precision 9 T2 as a menu, ordered by what constrains what.

The power supply comes first because it bounds the graphics list: the
processor and every card have to fit under its rating together. Supply,
processor and card options carry the ids, names and watts of ``budget.py``
(``tests/test_catalog.py`` checks they agree), and every sum quoted here is
computed by it, so the catalog's claims about what fits are arithmetic, not
separate prose. Categories map to anatomy regions via ``region_ids``.
"""

from __future__ import annotations

from .budget import (
    CARDS,
    MENU,
    PROCESSORS,
    REST_W,
    SUPPLIES,
    TOP_CPU,
    UNLISTED_DUAL_600,
    build_watts,
    menu_check,
    rest_room,
    smallest_supply,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_ROWS = {r.id: r for r in menu_check()}


def _held_by(rating_w: int) -> str:
    """How many listed graphics options a supply holds beside the 250 W Xeon."""
    n = sum(1 for r in _ROWS.values() if r.total_watts <= rating_w)
    return f"{n} of the {len(_ROWS)} listed graphics options"


def _listed_as(card_id: str) -> str:
    counts = sorted({len(o.cards) for o in MENU if set(o.cards) == {card_id}})
    words = {1: "single", 2: "pair", 3: "triple"}
    if not counts:
        return "Listed only beside another card (with the RTX A1000 for display)."
    names = [words[c] for c in counts]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f"Listed as a {joined}."


def _cpu_option(cpu_id: str) -> CatalogOption:
    cpu = PROCESSORS[cpu_id]
    one = build_watts(cpu_id, ("rtx-pro-6000",))
    two = build_watts(cpu_id, UNLISTED_DUAL_600.cards)
    supply = smallest_supply(two)
    verdict = (
        f"{supply.rating_w - two} W inside the 1,500 W supply, with no margin"
        if supply
        else f"{two - 1500} W over the 1,500 W supply"
    )
    return CatalogOption(
        id=cpu.id,
        name=cpu.name,
        summary=f"{cpu.cores} cores, {cpu.watts} W on Dell's processor list.",
        details=(
            f"Intel {cpu.name}: {cpu.cores} cores, listed by Dell at "
            f"{cpu.watts} W. With one 600 W card and the {REST_W} W allowance "
            f"the sum is {one} W. With the pair of 600 W cards Dell does not "
            f"list it would be {two:,} W, {verdict}; the processor and those "
            f"two cards alone would leave {rest_room(cpu_id, UNLISTED_DUAL_600.cards)} "
            "W for everything else."
        ),
    )


def _card_option(card_id: str) -> CatalogOption:
    card = CARDS[card_id]
    whose = "Dell's listing" if "dell.com" in card.source else ("AMD" if "amd.com" in card.source else "NVIDIA")
    total = build_watts(TOP_CPU, (card_id,))
    supply = smallest_supply(total)
    return CatalogOption(
        id=card.id,
        name=card.name,
        summary=f"{card.watts} W maximum ({whose}). {_listed_as(card_id)}",
        details=(
            f"{card.name}: {card.watts} W maximum power, from {whose}. One of "
            f"these beside the 250 W Xeon 658X and the {REST_W} W allowance "
            f"sums to {total} W, which the {supply.rating_w:,} W supply is the "
            f"smallest to hold. {_listed_as(card_id)}"
        ),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="power-supply",
        name="Power supply",
        blurb=L(
            novice=(
                "Start here. The power supply is the box that feeds every "
                "other part, and each size can deliver only so many watts. "
                "It is picked when the machine is ordered, and it decides "
                "which graphics cards, and how many of them, the machine "
                "can hold."
            ),
            standard=(
                "The first choice, because it bounds the rest. The rating is "
                "the DC power available to the processor, the cards and "
                "everything else together, and it is chosen on the order "
                "form."
            ),
            expert="Rating bounds cpu + cards + rest. Chosen at order.",
        ),
        limits=(
            "Dell lists 500 W, 750 W (default) and 1,500 W. The page does not "
            "say which supply a graphics option needs, so the counts below "
            f"are this twin's sums, with {REST_W} W allowed for everything "
            "but the processor and the cards (an estimate). Efficiency "
            "ratings and connector counts are not on the pages read."
        ),
        region_ids=["psu", "ac-inlet", "rail-12v"],
        options=[
            CatalogOption(
                id="psu-500",
                name=SUPPLIES["psu-500"].name,
                summary="The smallest supply: single small cards and small pairs.",
                details=(
                    f"Beside the 250 W Xeon 658X it holds {_held_by(500)}: "
                    "cards that add up to 110 W or less. Dell's build list "
                    "names a front fan \"for 500W chassis\", so this choice "
                    "changes more than the supply."
                ),
            ),
            CatalogOption(
                id="psu-750",
                name=SUPPLIES["psu-750"].name,
                summary="Dell's default: single cards to 300 W and the smaller pairs.",
                details=(
                    f"Beside the 250 W Xeon 658X it holds {_held_by(750)}: "
                    "cards that add up to 360 W or less. It holds no 600 W "
                    "card with any processor Dell lists, because 150 W plus "
                    "600 W is already 750 W before memory or a fan is "
                    "counted."
                ),
            ),
            CatalogOption(
                id="psu-1500",
                name=SUPPLIES["psu-1500"].name,
                summary="The largest supply: every listed option, and the one the trace plays.",
                details=(
                    f"Beside the 250 W Xeon 658X it holds {_held_by(1500)}, "
                    "the largest of which sum to 990 W, 66% of the rating. "
                    "The pair of 600 W cards Dell does not list would sum to "
                    "1,590 W. On Dell's US page on 2026-12-18 this supply "
                    "was $40.00 more than the 750 W."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "One Intel Xeon 600-series processor. The watts are the figures "
            "Dell prints beside each part, and the twin counts a working "
            "processor at that figure."
        ),
        limits=(
            "Six parts on Dell's list, 150 W to 250 W. Intel's turbo limits "
            "above those figures were not read and are not modelled."
        ),
        region_ids=["cpu", "cpu-cooler"],
        options=[_cpu_option(c) for c in PROCESSORS],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics cards",
        blurb=(
            "Ten cards, sold as singles, pairs and two triples. Dell prints "
            "watts beside two of them, the RTX PRO 6000 (600W) and its Max-Q "
            "version (300W); the rest are their makers' maximum power "
            "figures."
        ),
        limits=(
            "No listed option holds more than 600 W of cards. The 600 W card "
            "is listed as a single only. Which slots a pair or triple "
            "occupies, and how each card is cabled, are not on the pages "
            "read."
        ),
        region_ids=["card-a", "card-b", "gpu-cables"],
        options=[_card_option(c) for c in CARDS],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="DDR5 registered ECC modules, one to four of them.",
        limits=(
            "Listed at up to 5600 or 6400 MT/s. No listed configuration uses "
            "more than four modules; the slot count is not stated on the page."
        ),
        region_ids=["ddr5"],
        options=[
            CatalogOption(
                id="rdimm-128",
                name="128 GB: 4 × 32 GB RDIMM",
                summary="A common render and simulation size.",
                details=(
                    "Four 32 GB DDR5 RDIMM ECC modules, listed at up to 5600 "
                    "or 6400 MT/s. Memory draws from the allowance for the "
                    "rest of the machine, not from a term of its own."
                ),
            ),
            CatalogOption(
                id="rdimm-1tb",
                name="1 TB: 4 × 256 GB RDIMM",
                summary="The largest configuration Dell lists.",
                details=(
                    "Four 256 GB DDR5 RDIMM ECC modules at up to 6400 MT/s. "
                    "Four large modules draw more than one small one, which "
                    f"is one reason the {REST_W} W allowance is an estimate "
                    "and not a measurement."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="NVMe drives on the board, with bays for large SATA disks.",
        limits=(
            "Three internal M.2 2280 Gen5 slots, two internal 3.5-inch SATA "
            "bays, and an optional front bay."
        ),
        region_ids=["nvme"],
        options=[
            CatalogOption(
                id="nvme-gen5",
                name="M.2 2280 NVMe, PCIe Gen5",
                summary="1, 2 or 4 TB self-encrypting drives.",
                details=(
                    "Dell lists 1 TB, 2 TB and 4 TB Gen5 x4 self-encrypting "
                    "drives for the three M.2 slots, and a 512 GB Gen4 drive."
                ),
            ),
            CatalogOption(
                id="sata-hdd",
                name="3.5-inch SATA hard drive",
                summary="4 to 24 TB, 7200 RPM.",
                details=(
                    "Enterprise-class 7200 RPM SATA drives from 4 TB to "
                    "24 TB for the two internal bays or the front bay."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Chassis",
        blurb="One tower, five PCIe slots.",
        limits=(
            "387.0 × 187.7 × 438.0 mm, 11.6 to 21.8 kg. Slots: Gen5 x4, Gen5 "
            "x16, Gen4 x8 (x4 electrical), Gen4 x16, Gen4 x8, all full height."
        ),
        region_ids=["board"],
        options=[
            CatalogOption(
                id="tower-pw9t2260",
                name="Pro Precision 9 T2 tower (PW9T2260)",
                summary="Two x16 slots among five, in the T2 of Dell's T2, T4 and T6 family.",
                details=(
                    "The page shows the T2 beside T4 and T6 towers in the "
                    "same family. Two of its five slots are x16 (Slot 2 at "
                    "Gen5, Slot 4 at Gen4). Dell does not say which slots a "
                    "pair or a triple of cards uses."
                ),
            ),
        ],
    ),
]
